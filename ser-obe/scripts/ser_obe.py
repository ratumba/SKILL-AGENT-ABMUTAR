# /// script
# requires-python = ">=3.10"
# dependencies = ["openpyxl", "python-docx", "matplotlib"]
# ///
"""SER-OBE builder: raw grades -> LO attainment workbook with charts -> Word report on the SER template.

  uv run ser_obe.py init-mapping OLD_SER.xlsx mapping.xlsx [--docx OLD_SER.docx]
  uv run ser_obe.py compile mapping.xlsx OUT_DIR RAW.xlsx [RAW2.csv ...] [--columns term=Periode,code=Kode]
  uv run ser_obe.py report OUT_DIR/results.json OUT.docx [--template T.docx] [--analysis analysis.json]
  uv run ser_obe.py selftest

LO attainment = sum(avg score x weight) / sum(weight) over the assessments marked for that LO.
"""
import copy
import csv
import json
import pathlib
import re
import sys
from collections import defaultdict

import openpyxl
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_TEMPLATE = HERE.parent / "assets" / "template_ser.docx"
DEFAULT_LIMIT = 65.0
MAX_LO = 8


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


def num(v):
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).strip().replace(",", "."))
    except ValueError:
        return None


def term_str(v):
    f = num(v)
    return str(int(f)) if f is not None else str(v or "").strip()


def parity(term):
    return {"1": "Odd", "2": "Even"}.get(term[-2:-1], "") if len(term) >= 2 else ""


def binusian_year(v):
    s = term_str(v)
    return "20" + s if len(s) == 2 and s.isdigit() else s


def marked(v):
    return str(v or "").strip().lower() not in ("", "-", "0", "none", "false")


# ---------------------------------------------------------------- mapping file
COURSE_COLS = ["Term", "Binusian", "Course Code", "Course Name", "Related SO", "Limit",
               "Course Owner Department"] + [f"LO{i}" for i in range(1, MAX_LO + 1)]
ASSESS_COLS = ["Term", "Course Code", "Raw Component", "Label", "Weight"] + [f"LO{i}" for i in range(1, MAX_LO + 1)]
REPORT_KEYS = [("study_program", "Visual Communication Design Bandung"), ("faculty", ""),
               ("academic_year", ""), ("curriculum_version", "02"), ("default_limit", DEFAULT_LIMIT),
               ("course_owner_department", "Visual Communication Design")]


def _sheet_rows(ws):
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    head = [str(h).strip() if h is not None else "" for h in rows[0]]
    return [dict(zip(head, r)) for r in rows[1:] if any(v not in (None, "") for v in r)]


def load_mapping(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    report = dict(REPORT_KEYS)
    if "report" in wb.sheetnames:
        for r in wb["report"].iter_rows(min_row=2, values_only=True):
            if r and r[0]:
                report[str(r[0]).strip()] = r[1] if r[1] is not None else ""
    courses, assess = {}, defaultdict(list)
    for r in _sheet_rows(wb["courses"]):
        courses[(term_str(r.get("Term")), str(r["Course Code"]).strip())] = r
    for r in _sheet_rows(wb["assessments"]):
        assess[(term_str(r.get("Term")), str(r["Course Code"]).strip())].append(r)
    return report, courses, assess


def lookup(table, term, code):
    """Exact term first, then a row with blank Term (applies to every term)."""
    return table.get((term, code)) or table.get(("", code))


def write_mapping(path, courses, assess, report=None):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "courses"
    ws.append(COURSE_COLS)
    for c in courses:
        ws.append([c.get(k) for k in COURSE_COLS])
    wa = wb.create_sheet("assessments")
    wa.append(ASSESS_COLS)
    for a in assess:
        wa.append([a.get(k) for k in ASSESS_COLS])
    wr = wb.create_sheet("report")
    wr.append(["key", "value"])
    for k, v in (report or dict(REPORT_KEYS)).items():
        wr.append([k, v])
    for w in wb.worksheets:
        for cell in w[1]:
            cell.font = Font(bold=True)
        w.freeze_panes = "A2"
        for i, col in enumerate(w.columns, 1):
            w.column_dimensions[get_column_letter(i)].width = min(60, max(10, max(len(str(c.value or "")) for c in col) + 2))
    wb.save(path)


def init_mapping(old_xlsx, out, docx_path=None):
    """Read course blocks (Assessment Activity table, V marks, weights, limit) from an earlier SER workbook."""
    wb_f = openpyxl.load_workbook(old_xlsx)
    wb_v = openpyxl.load_workbook(old_xlsx, data_only=True)
    lo_text, so_text = {}, {}
    if docx_path:
        lo_text, so_text = _docx_lo(docx_path)
    courses, assess = [], []
    for ws in wb_f.worksheets:
        term = term_str(ws.title)
        head = {c.column_letter: str(c.value).strip() for c in ws[1] if c.value}
        binusian = {}
        for r in range(2, ws.max_row + 1):
            code = ws.cell(r, 4).value
            if not code or str(code) == "Course Code":
                break
            binusian[str(code).strip()] = binusian_year(ws.cell(r, 3).value)
        r = 2
        while r <= ws.max_row:
            if ws.cell(r, 4).value == "Course Code" and ws.cell(r + 1, 4).value:
                code, name = str(ws.cell(r + 1, 4).value).strip(), str(ws.cell(r + 1, 5).value or "").strip()
                h = r + 2
                while h <= ws.max_row and ws.cell(h, 4).value != "Assessment Activity":
                    h += 1
                lo_cols = [c for c in range(7, 7 + MAX_LO) if str(ws.cell(h, c).value or "").upper().startswith("LO")]
                a = h + 1
                while ws.cell(a, 4).value:
                    ref = str(ws.cell(a, 5).value or "")
                    m = re.match(r"=\$?([A-Z]+)\$?\d+$", ref)
                    raw = head.get(m.group(1)) if m else None
                    row = {"Term": term, "Course Code": code, "Raw Component": raw or str(ws.cell(a, 4).value).strip(),
                           "Label": " ".join(str(ws.cell(a, 4).value).split()), "Weight": num(ws.cell(a, 6).value)}
                    for i, c in enumerate(lo_cols, 1):
                        row[f"LO{i}"] = "V" if marked(ws.cell(a, c).value) else None
                    assess.append(row)
                    a += 1
                limit = None
                for k in range(a, a + 6):
                    if ws.cell(k, 6).value == "Limit":
                        limit = num(wb_v[ws.title].cell(k + 1, 6).value)
                        break
                crs = {"Term": term, "Binusian": binusian.get(code, ""), "Course Code": code, "Course Name": name,
                       "Related SO": so_text.get(code, ""), "Limit": limit or DEFAULT_LIMIT}
                for i in range(1, len(lo_cols) + 1):
                    crs[f"LO{i}"] = lo_text.get(code, {}).get(i, "")
                courses.append(crs)
                r = a
            r += 1
    write_mapping(out, courses, assess)
    print(f"mapping: {len(courses)} course-terms, {len(assess)} assessment rows -> {out}")
    missing = sorted({c['Course Code'] for c in courses if not any(c.get(f'LO{i}') for i in range(1, MAX_LO + 1))})
    if missing:
        print("LO descriptions missing (fill in sheet 'courses'):", ", ".join(missing))


def _docx_lo(path):
    import docx
    d = docx.Document(path)
    lo, so = {}, {}
    for t in d.tables:
        if not t.rows[0].cells[0].text.strip().startswith("Assessed Course"):
            continue
        for row in t.rows[2:]:
            cells = row.cells
            m = re.match(r"([A-Z]{3,5}\d{4,})", cells[0].text.strip())
            if not m:
                continue
            code = m.group(1)
            so[code] = cells[3].text.strip()
            for line in cells[4].text.splitlines():
                mm = re.match(r"\s*LO\s*(\d+)\s*[:.]\s*(.+)", line)
                if mm:
                    lo.setdefault(code, {})[int(mm.group(1))] = mm.group(2).strip()
    return lo, so


# ---------------------------------------------------------------- raw grades
SYN = {
    "term": ["term", "periode", "period", "academic period", "semester", "strm", "acad term"],
    "binusian": ["binusian", "angkatan", "batch", "binusian year"],
    "code": ["course code", "kode mk", "kode matakuliah", "kode mata kuliah", "crse code", "course id", "kode"],
    "name": ["course name", "nama mk", "nama matakuliah", "nama mata kuliah", "course title", "course"],
    "student": ["nim", "student id", "studentid", "student number", "id mahasiswa", "binusian id", "emplid"],
    "student_name": ["student name", "nama mahasiswa", "nama", "name"],
    "component": ["component", "komponen", "assessment", "assessment type", "assessment component",
                  "score type", "activity", "assessment activity", "assignment", "lam", "item"],
    "score": ["score", "nilai", "mark", "marks", "value", "nilai angka"],
    "class": ["class", "kelas", "class section", "section"],
}


def read_table(path):
    p = pathlib.Path(path)
    if p.suffix.lower() == ".csv":
        txt = p.read_text(encoding="utf-8-sig", errors="replace")
        dialect = csv.Sniffer().sniff(txt[:4096], delimiters=",;\t")
        yield p.name, list(csv.reader(txt.splitlines(), dialect))
        return
    wb = openpyxl.load_workbook(p, data_only=True, read_only=True)
    for ws in wb.worksheets:
        yield f"{p.name}:{ws.title}", [list(r) for r in ws.iter_rows(values_only=True)]


def detect_columns(rows, override):
    for hi, row in enumerate(rows[:15]):
        heads = [norm(h) for h in row]
        cols = {}
        for key, names in SYN.items():
            if key in override:
                o = norm(override[key])
                if o in heads:
                    cols[key] = heads.index(o)
                continue
            for n in names:
                if n in heads and heads.index(n) not in cols.values():
                    cols[key] = heads.index(n)
                    break
        if "code" in cols and len(cols) >= 3:
            return hi, cols
    return None, None


def load_raw(paths, override):
    """-> {(term, code): {"name", "binusian", "scores": {component: [values]}}}"""
    data = defaultdict(lambda: {"name": "", "binusian": "", "scores": defaultdict(list), "students": set()})
    for path in paths:
        for label, rows in read_table(path):
            hi, cols = detect_columns(rows, override)
            if hi is None:
                print(f"  skip {label}: no header with a course code column")
                continue
            head = rows[hi]
            long_fmt = "component" in cols and "score" in cols
            id_cols = set(cols.values())
            comp_cols = [] if long_fmt else [
                i for i, h in enumerate(head) if i not in id_cols and h not in (None, "")
                and sum(num(r[i]) is not None for r in rows[hi + 1:] if i < len(r)) > 0]
            n = 0
            for r in rows[hi + 1:]:
                if not r or len(r) <= cols["code"] or not r[cols["code"]]:
                    continue
                g = lambda k: r[cols[k]] if k in cols and cols[k] < len(r) else None
                term = term_str(g("term")) if "term" in cols else term_str(override.get("term_value", ""))
                key = (term, str(g("code")).strip())
                d = data[key]
                d["name"] = d["name"] or str(g("name") or "").strip()
                d["binusian"] = d["binusian"] or binusian_year(g("binusian"))
                if g("student") is not None:
                    d["students"].add(str(g("student")))
                if long_fmt:
                    v = num(g("score"))
                    if v is not None and g("component"):
                        d["scores"][" ".join(str(g("component")).split())].append(v)
                        n += 1
                else:
                    for i in comp_cols:
                        v = num(r[i]) if i < len(r) else None
                        if v is not None:
                            d["scores"][" ".join(str(head[i]).split())].append(v)
                            n += 1
            print(f"  read {label}: {'long' if long_fmt else 'wide'} layout, {n} scores")
    return data


# ---------------------------------------------------------------- compile
THIN = Side(style="thin", color="999999")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEAD_FILL = PatternFill("solid", fgColor="D9E1F2")


def _hdr(ws, row, col, values):
    for i, v in enumerate(values):
        c = ws.cell(row, col + i, v)
        c.font, c.fill, c.border = Font(bold=True), HEAD_FILL, BOX
        c.alignment = Alignment(wrap_text=True, vertical="center")


def compile_all(mapping_path, out_dir, raw_paths, override):
    report, courses, assess = load_mapping(mapping_path)
    default_limit = num(report.get("default_limit")) or DEFAULT_LIMIT
    data = load_raw(raw_paths, override)
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    results, problems = [], []
    by_term = defaultdict(list)
    for (term, code), d in sorted(data.items()):
        by_term[term].append((code, d))

    wb = openpyxl.Workbook()
    summ = wb.active
    summ.title = "Summary"
    _hdr(summ, 1, 1, ["Term", "Course Code", "Course Name", "LO", "Attainment", "Limit", "Status"])
    for term, items in by_term.items():
        ws = wb.create_sheet(term or "Term")
        comps = sorted({c for _, d in items for c in d["scores"]})
        _hdr(ws, 1, 1, ["No", "Term", "Binusian", "Course Code", "Course Name"] + comps)
        avg_cell = {}
        for i, (code, d) in enumerate(items, 2):
            ws.cell(i, 1, i - 1), ws.cell(i, 2, term), ws.cell(i, 3, d["binusian"]), ws.cell(i, 4, code), ws.cell(i, 5, d["name"])
            for j, comp in enumerate(comps, 6):
                vals = d["scores"].get(comp)
                if vals:
                    c = ws.cell(i, j, sum(vals) / len(vals))
                    c.number_format = "0.00"
                    avg_cell[(code, comp)] = (c.coordinate, c.value)
        for col, w in zip("ABCDE", (5, 8, 10, 14, 34)):
            ws.column_dimensions[col].width = w
        for j in range(6, 6 + len(comps)):
            ws.column_dimensions[get_column_letter(j)].width = 14
        row = len(items) + 5
        for code, d in items:
            rows = lookup(assess, term, code)
            crs = lookup(courses, term, code) or {}
            if not rows:
                problems.append(f"{term} {code} {d['name']}: no rows in sheet 'assessments' (course skipped)")
                continue
            limit = num(crs.get("Limit")) or default_limit
            n_lo = max([i for i in range(1, MAX_LO + 1) if any(marked(a.get(f"LO{i}")) for a in rows)
                        or crs.get(f"LO{i}")] or [0])
            ws.cell(row, 4, "Course Code").font = Font(bold=True)
            ws.cell(row, 5, "Course Name").font = Font(bold=True)
            ws.cell(row + 1, 4, code), ws.cell(row + 1, 5, crs.get("Course Name") or d["name"])
            h = row + 3
            _hdr(ws, h, 4, ["Assessment Activity", "Average Score", "Weight"] + [f"LO{i}" for i in range(1, n_lo + 1)])
            arows = []
            for k, a in enumerate(rows, h + 1):
                comp = " ".join(str(a.get("Raw Component") or "").split())
                ref = avg_cell.get((code, comp))
                if not ref:  # tolerate spacing/case differences between mapping and raw headers
                    ref = next((v for (cc, cp), v in avg_cell.items() if cc == code and norm(cp) == norm(comp)), None)
                w = num(a.get("Weight")) or 0
                w = w / 100 if w > 1 else w
                ws.cell(k, 4, a.get("Label") or comp).border = BOX
                c = ws.cell(k, 5, f"={ref[0]}" if ref else None)
                c.number_format, c.border = "0.00", BOX
                ws.cell(k, 6, w).border = BOX
                for i in range(1, n_lo + 1):
                    m = ws.cell(k, 6 + i, "V" if marked(a.get(f"LO{i}")) else None)
                    m.alignment, m.border = Alignment(horizontal="center"), BOX
                if not ref:
                    problems.append(f"{term} {code}: component '{comp}' not found in raw data")
                arows.append((k, ref[1] if ref else None, w, [marked(a.get(f"LO{i}")) for i in range(1, n_lo + 1)], a.get("Label") or comp))
            t = h + len(rows) + 2
            title = crs.get("Course Name") or d["name"]
            _hdr(ws, t, 4, [title, "Attainment", "Limit"])
            los = []
            for i in range(1, n_lo + 1):
                use = [(k, v, w) for k, v, w, m, _ in arows if m[i - 1] and v is not None and w > 0]
                r = t + i
                ws.cell(r, 4, f"LO{i}").border = BOX
                c = ws.cell(r, 5, "=(" + "+".join(f"E{k}*F{k}" for k, _, _ in use) + ")/(" + "+".join(f"F{k}" for k, _, _ in use) + ")" if use else None)
                c.number_format, c.border = "0.00", BOX
                ws.cell(r, 6, limit).border = BOX
                att = sum(v * w for _, v, w in use) / sum(w for _, _, w in use) if use else None
                if att is None:
                    problems.append(f"{term} {code} LO{i}: no assessment with a score is marked for it")
                los.append({"lo": f"LO{i}", "description": crs.get(f"LO{i}") or "", "attainment": att, "limit": limit,
                            "met": att is not None and att >= limit})
                summ.append([term, code, title, f"LO{i}", round(att, 2) if att is not None else None, limit,
                             "Tercapai" if att is not None and att >= limit else "Belum tercapai"])
            ch = BarChart()
            ch.type, ch.grouping, ch.title = "col", "clustered", f"{title} - {term}"
            ch.add_data(Reference(ws, min_col=5, max_col=6, min_row=t, max_row=t + n_lo), titles_from_data=True)
            ch.set_categories(Reference(ws, min_col=4, min_row=t + 1, max_row=t + n_lo))
            ch.y_axis.scaling.min, ch.y_axis.scaling.max = 0, 100
            ch.y_axis.number_format = "0"
            ch.x_axis.delete = ch.y_axis.delete = False
            ch.legend.position = "b"
            for s, color in zip(ch.series, ("4472C4", "ED7D31")):  # Excel's accent1 / accent2, as in the SER workbook
                s.graphicalProperties.solidFill = color
                s.graphicalProperties.line.noFill = True
            ch.width, ch.height = 15, 7.5
            ws.add_chart(ch, ws.cell(row, 11 + n_lo - 4 if n_lo > 4 else 11).coordinate)
            results.append({"term": term, "parity": parity(term), "binusian": crs.get("Binusian") or d["binusian"],
                            "code": code, "name": title, "related_so": crs.get("Related SO") or "",
                            "department": crs.get("Course Owner Department") or report.get("course_owner_department", ""),
                            "students": len(d["students"]),
                            "assessments": [{"label": lbl, "average": v, "weight": w} for _, v, w, _, lbl in arows],
                            "los": los})
            row = max(t + n_lo + 3, row + 17)  # leave room for the 15-row chart
    for (term, code) in {(t, c) for (t, c) in assess} - set(data):
        if term and any(t == term for t, _ in data):
            problems.append(f"{term} {code}: in mapping but no raw data")
    if problems:
        wp = wb.create_sheet("Check")
        wp.append(["Problems to review"])
        for p in problems:
            wp.append([p])
    for col, w in zip("ABCDEFG", (8, 14, 34, 6, 12, 8, 16)):
        summ.column_dimensions[col].width = w
    terms = sorted(by_term)
    xlsx = out / f"SER_OBE_{terms[0]}-{terms[-1]}.xlsx" if terms else out / "SER_OBE.xlsx"
    wb.save(xlsx)
    meta = {k: report.get(k, v) for k, v in REPORT_KEYS}
    (out / "results.json").write_text(json.dumps({"report": meta, "courses": results}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"compiled {len(results)} course-terms -> {xlsx} and results.json")
    for p in problems:
        print("  CHECK:", p)
    return xlsx, results, problems


# ---------------------------------------------------------------- report
def chart_png(course, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    los = course["los"]
    x = range(len(los))
    fig, ax = plt.subplots(figsize=(6, 3.2), dpi=200)
    att = [l["attainment"] or 0 for l in los]
    b1 = ax.bar([i - 0.18 for i in x], att, 0.36, label="Attainment", color="#4472C4")
    ax.bar([i + 0.18 for i in x], [l["limit"] for l in los], 0.36, label="Limit", color="#ED7D31")
    ax.bar_label(b1, labels=[f"{v:.1f}" for v in att], fontsize=7, padding=2)
    ax.set_xticks(list(x), [l["lo"] for l in los])
    ax.set_ylim(0, 100)
    ax.set_title(f"{course['name']} - {course['term']}", fontsize=10, color="#595959")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.yaxis.grid(True, color="#D9D9D9")
    ax.set_axisbelow(True)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.3), ncol=2, frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def default_analysis(c):
    los = [l for l in c["los"] if l["attainment"] is not None]
    if not los:
        return "Data belum tersedia untuk dianalisis.", "Melengkapi data nilai dan pemetaan asesmen terhadap LO."
    lim = los[0]["limit"]
    hi, lo = max(los, key=lambda l: l["attainment"]), min(los, key=lambda l: l["attainment"])
    below = [l for l in los if not l["met"]]
    if not below:
        desc = (f"Data menunjukan ketercapaian seluruh learning outcomes oleh mahasiswa melebihi batas minimum "
                f"ketercapaian ({lim:g}). Ketercapaian tertinggi pada {hi['lo']} ({hi['attainment']:.2f}) dan "
                f"terendah pada {lo['lo']} ({lo['attainment']:.2f}).")
        follow = ("Memaksimalkan monitoring perkuliahan; memastikan soal ujian mengukur ketercapaian LO dan SO; "
                  "memastikan standar penilaian dosen sudah seragam.")
    else:
        names = ", ".join(f"{l['lo']} ({l['attainment']:.2f})" for l in below)
        desc = (f"Data menunjukan {names} berada di bawah batas minimum ketercapaian ({lim:g}); "
                f"learning outcomes lainnya telah tercapai.")
        follow = (f"Mengevaluasi metode pembelajaran dan instrumen asesmen untuk {', '.join(l['lo'] for l in below)}; "
                  "menambah latihan dan umpan balik terstruktur; memastikan soal ujian mengukur ketercapaian LO dan SO; "
                  "memastikan standar penilaian dosen sudah seragam.")
    return desc, follow


def _set_cell(cell, lines):
    """Replace a table cell's text, keeping the first paragraph's and run's formatting."""
    from docx.oxml.ns import qn
    from docx.text.paragraph import Paragraph
    ps = cell.paragraphs
    p0 = ps[0]._p
    r0 = p0.find(qn("w:r"))
    rpr = r0.find(qn("w:rPr")) if r0 is not None else None
    for p in ps[1:]:
        p._p.getparent().remove(p._p)
    for child in list(p0):
        if child.tag != qn("w:pPr"):
            p0.remove(child)
    lines = lines if isinstance(lines, list) else [lines]
    paras = [cell.paragraphs[0]]
    for _ in lines[1:]:
        newp = copy.deepcopy(p0)
        paras[-1]._p.addnext(newp)
        paras.append(Paragraph(newp, cell))
    for p, text in zip(paras, lines):
        run = p.add_run(str(text) if text is not None else "")
        if rpr is not None:
            run._r.insert(0, copy.deepcopy(rpr))
    return paras


def _fill_table(table, items, make_cells, picture=None):
    """Keep header rows up to the numbering row ('1','2',...), clone the first data row per item."""
    rows = list(table.rows)
    start = next((i + 1 for i, r in enumerate(rows) if r.cells[0].text.strip() == "1"), 1)
    proto = copy.deepcopy(rows[start]._tr) if start < len(rows) else copy.deepcopy(rows[-1]._tr)
    for r in rows[start:]:
        r._tr.getparent().remove(r._tr)
    for it in items:
        tr = copy.deepcopy(proto)
        table._tbl.append(tr)
        row = table.rows[-1]
        values = make_cells(it)
        seen = set()
        for i, cell in enumerate(row.cells):
            if id(cell._tc) in seen:  # merged cells repeat
                continue
            seen.add(id(cell._tc))
            paras = _set_cell(cell, values[i] if i < len(values) else "")
            if picture and i == picture[0]:
                from docx.shared import Mm
                paras[0].runs[0].add_picture(picture[1](it), width=Mm(picture[2]))


def build_report(results_json, out_docx, template=None, analysis=None):
    import docx
    res = json.loads(pathlib.Path(results_json).read_text(encoding="utf-8"))
    meta, courses = res["report"], res["courses"]
    ana = json.loads(pathlib.Path(analysis).read_text(encoding="utf-8")) if analysis else {}
    out_docx = pathlib.Path(out_docx)
    chart_dir = out_docx.parent / "charts"
    chart_dir.mkdir(parents=True, exist_ok=True)
    d = docx.Document(str(template or DEFAULT_TEMPLATE))

    labels = {"STUDY PROGRAM": ("STUDY PROGRAM/PROGRAM", "study_program"), "FACULTY": ("FACULTY/SCHOOL OF", "faculty"),
              "ACADEMIC YEAR": ("ACADEMIC YEAR", "academic_year"), "CURRICULUM VERSION": ("CURRICULUM VERSION", "curriculum_version")}
    for p in d.paragraphs[:20]:
        for key, (label, mk) in labels.items():
            val = meta.get(mk)
            if p.text.strip().upper().startswith(key) and val not in (None, ""):
                # the template keeps old values in runs python-docx does not list (fields, content controls)
                from docx.oxml.ns import qn
                ts = p._p.findall(".//" + qn("w:t"))
                if ts:
                    ts[0].text = f"{label}: {val}"
                    for t_el in ts[1:]:
                        t_el.text = ""

    def text_for(c):
        a = ana.get(f"{c['term']}|{c['code']}") or ana.get(c["code"]) or {}
        dd, ff = default_analysis(c)
        return a.get("description") or dd, a.get("follow_up") or ff

    def png(c):
        p = chart_dir / f"{c['term']}_{c['code']}.png"
        chart_png(c, p)
        return str(p)

    def methods(c):
        return ", ".join(dict.fromkeys(a["label"] for a in c["assessments"]))

    for t in d.tables:
        head = t.rows[0].cells[0].text.strip()
        ncol = len(t.columns)
        if head.startswith("Assessed Course"):
            _fill_table(t, courses, lambda c: [
                f"{c['code']} {c['name']}", c["parity"], c["binusian"], c["related_so"],
                [f"{l['lo']} : {l['description']}".rstrip(" :") for l in c["los"]], "", *text_for(c)],
                picture=(5, png, 88))
        elif head.startswith("Term (Odd/Even)") and ncol >= 12:
            _fill_table(t, courses, lambda c: [c["parity"], c["binusian"], c["code"], c["name"], "", "", "", "", "",
                                               c["related_so"], methods(c), c["department"]])
        elif head.startswith("Term (Odd/Even)") and ncol == 7:
            _fill_table(t, courses, lambda c: [c["parity"], c["binusian"], c["code"], c["name"], c["related_so"],
                                               methods(c), c["department"]])
    d.save(str(out_docx))
    print(f"report: {len(courses)} courses -> {out_docx} (charts in {chart_dir})")


# ---------------------------------------------------------------- selftest
def selftest():
    import tempfile
    tmp = pathlib.Path(tempfile.mkdtemp())
    write_mapping(tmp / "m.xlsx",
                  [{"Term": "2410", "Binusian": "2026", "Course Code": "X1", "Course Name": "Test Course",
                    "Related SO": "SO1", "Limit": 65, "LO1": "first", "LO2": "second"}],
                  [{"Term": "", "Course Code": "X1", "Raw Component": "Project", "Label": "PROJECT", "Weight": 50, "LO1": "V", "LO2": "V"},
                   {"Term": "", "Course Code": "X1", "Raw Component": "Final Exam", "Label": "FINAL EXAM", "Weight": 0.5, "LO2": "V"}])
    raw = tmp / "raw.csv"
    raw.write_text("Term;NIM;Course Code;Course Name;Component;Score\n"
                   "2410;1;X1;Test Course;Project;80\n2410;2;X1;Test Course;Project;60\n"
                   "2410;1;X1;Test Course;Final Exam;50\n2410;2;X1;Test Course;Final Exam;50,0\n", encoding="utf-8")
    _, res, probs = compile_all(tmp / "m.xlsx", tmp / "out", [raw], {})
    los = {l["lo"]: l["attainment"] for l in res[0]["los"]}
    assert abs(los["LO1"] - 70) < 1e-9, los          # project only
    assert abs(los["LO2"] - 60) < 1e-9, los          # (70*.5 + 50*.5) / 1
    assert not probs, probs
    assert res[0]["los"][0]["met"] and not res[0]["los"][1]["met"]
    print("selftest ok:", los)


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda name: a[a.index(name) + 1] if name in a else None
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or not a[i - 1].startswith("--"))]
    if not a:
        sys.exit(__doc__)
    if a[0] == "init-mapping" and len(pos) >= 3:
        init_mapping(pos[1], pos[2], opt("--docx"))
    elif a[0] == "compile" and len(pos) >= 4:
        ov = dict(kv.split("=", 1) for kv in (opt("--columns") or "").split(",") if "=" in kv)
        compile_all(pos[1], pos[2], pos[3:], ov)
    elif a[0] == "report" and len(pos) >= 3:
        build_report(pos[1], pos[2], opt("--template"), opt("--analysis"))
    elif a[0] == "selftest":
        selftest()
    else:
        sys.exit(__doc__)
