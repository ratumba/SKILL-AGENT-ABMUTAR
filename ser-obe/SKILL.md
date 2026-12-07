---
name: ser-obe
description: Builds the BINUS UNIVERSITY Self Evaluation Report of Outcome Based Evaluation (SER-OBE) for the Visual Communication Design Bandung study program. Use when the user wants to analyse raw grade exports (per student, per assessment), compile LO / CPMK attainment per course, make the Excel workbook with an assessment chart per course and its lower limit (batas bawah), or write the SER-OBE Word report (Tabel B.2.1 Evaluasi Ketercapaian Student Outcomes, B.1.1 Asesmen, C.2.1 Rencana Asesmen) on the BINUS letterhead. Triggers: "SER OBE", "self evaluation report", "ketercapaian LO", "ketercapaian SO", "grafik LO", "analisa mata kuliah OBE".
---

# SER-OBE (Self Evaluation Report – Outcome Based Evaluation)

Produces, from raw grade exports:

1. **Excel**: one sheet per term (2410, 2420, ...) laid out like the program's SER workbook: course ×
   assessment average table, then per course an *Assessment Activity* block (average, weight, V per LO),
   an *Attainment / Limit* block with live formulas, and a clustered column chart (Attainment vs Limit)
   titled `<Course> - <Term>`. A `Summary` sheet lists every course × LO with Tercapai / Belum tercapai,
   and a `Check` sheet lists anything that needs a human look.
2. **Word**: the SER template (`assets/template_ser.docx`, with the BINUS UNIVERSITY letterhead cover,
   styles and sections A–C), with the cover, **Tabel B.1.1**, **Tabel B.2.1** (one row per course: LOs, chart,
   analysis, follow-up action) and **Tabel C.2.1** filled in. Study program: **Visual Communication
   Design Bandung**.

All commands run with `uv run` (it installs openpyxl, python-docx and matplotlib by itself). Paths
below are relative to this skill's folder; use the absolute path of `scripts/ser_obe.py`.

## The rule that defines everything

For each course and each LO:

```
attainment(LO) = Σ (average score of assessment × weight)  /  Σ weight
                 over the assessments marked V for that LO
limit = 65 (per course in mapping; default in sheet report)
```

The average score of an assessment is the mean over all students of that course in that term. Weights
are fractions (0.3) or percentages (30). Always compute from the V marks: never copy a divisor such as
`/75%` by hand. The 2410–2520 workbook has divisors that do not match its V marks (Computer Graphic II
LO1–LO4, Visual Communication Design I LO2), so its numbers differ from the skill's there.

## Files

| File | What it is | Who edits it |
| --- | --- | --- |
| `assets/template_ser.docx` | SER Word template with the BINUS letterhead (from *Self Evaluation Report of OBE – DKV CURR 2023*) | Replace it when the faculty issues a new template |
| `assets/mapping_dkv.xlsx` | DKV mapping built from *SER OBE DKV 2410 - 2520.xlsx*: 36 course-terms, 132 assessment rows | The program, once per curriculum change |
| `scripts/ser_obe.py` | `init-mapping`, `compile`, `report`, `selftest` | Not normally |

**Mapping workbook** (copy `assets/mapping_dkv.xlsx` into the job folder and edit that copy):

- `courses`: Term, Binusian, Course Code, Course Name, Related SO, Limit, Course Owner Department,
  LO1…LO8 (the LO **descriptions**, shown in Tabel B.2.1).
- `assessments`: Term, Course Code, Raw Component (exactly the assessment name in the raw export),
  Label (shown in the report), Weight, LO1…LO8 (`V` where that assessment measures that LO).
- `report`: study_program, faculty, academic_year, curriculum_version, default_limit, course_owner_department.
- A blank **Term** means the row applies to every term; a row with a term overrides it for that term.

## Workflow

1. **Gather**: the raw grade export(s) (xlsx or csv, one or several files), which terms, the academic year,
   and the faculty name for the cover. Ask for what is missing; do not invent LO descriptions, SO numbers or weights.
2. **Look at the raw data first**: open it and confirm it has, per student and assessment: term, course code,
   course name, student id and score. Two layouts are recognised automatically:
   - *long*: one row per student × assessment (columns like Term, Course Code, Course Name, NIM, Component, Score);
   - *wide*: one row per student with one column per assessment (`THEORY: FINAL EXAM`, `PROJECT I`, ...).
   Column names are matched in English and Indonesian (Periode, Kode MK, Nama MK, NIM, Komponen, Nilai...).
   If a name is not recognised, pass `--columns term=Periode,code=Kode,name=Nama,student=NIM,component=Komponen,score=Nilai`.
   No term column: `--columns term_value=2510`.
3. **Mapping**: copy `assets/mapping_dkv.xlsx` to the job folder. Add or correct rows for new courses or
   changed weights; fill the missing LO descriptions and Related SO (13 DKV courses have none yet). From a
   new SER workbook in the same layout, rebuild it with
   `uv run scripts/ser_obe.py init-mapping OLD.xlsx mapping.xlsx --docx OLD_SER.docx`.
4. **Compile**:
   `uv run scripts/ser_obe.py compile mapping.xlsx OUT_DIR raw1.xlsx [raw2.csv ...]`
   It prints every problem (component in the mapping but not in the raw data, a course without mapping,
   an LO without a scored assessment) and writes them to the `Check` sheet. Fix the mapping and run again
   until the problems are explained. Output: `OUT_DIR/SER_OBE_<first>-<last>.xlsx` and `OUT_DIR/results.json`.
5. **Write the analysis** (the part that needs judgement). Read `results.json` and write
   `OUT_DIR/analysis.json`, one entry per course, keyed `"<term>|<course code>"`:
   ```json
   {"2510|DSGN6919034": {"description": "...", "follow_up": "..."}}
   ```
   - *description* (kolom 7, analisa grafik), in Indonesian, 2–4 sentences: whether every LO is above the
     limit; the highest and lowest LO with values; how far the lowest is from the limit; which assessment
     pulls it down (from `assessments` averages); the trend against the same course in an earlier term when
     the data has it.
   - *follow_up* (kolom 8, rencana tindak lanjut): concrete actions tied to the weak LO and assessment.
     When every LO is met, keep it short (the program's standard line: memaksimalkan monitoring
     perkuliahan; memastikan soal ujian mengukur ketercapaian LO dan SO; memastikan standar penilaian dosen
     sudah seragam), plus anything specific the data suggests.
   Courses left out of `analysis.json` get an automatic text built from the numbers.
6. **Report**:
   `uv run scripts/ser_obe.py report OUT_DIR/results.json OUT_DIR/SER-OBE_DKV_<terms>.docx --analysis OUT_DIR/analysis.json`
   Charts are drawn as PNG (`OUT_DIR/charts/`) in the same blue Attainment / orange Limit style as the
   Excel charts and placed in kolom 6 of Tabel B.2.1.
7. **Check before handing over**: open the Word file (or export it to PDF) and look at the cover and one page
   of Tabel B.2.1; confirm the course count matches the Excel `Summary`. Report: number of courses, how
   many LOs are below the limit (and which), every line left in the `Check` sheet, and what still has to be
   filled in by hand (credits in B.1.1, SO numbers, the sections A and C narratives, budget, signatures).

## What the report keeps from the template

Sections A (General Introduction, Visi/Misi), B.1 (Student Outcomes list), C.3 (Upaya Perbaikan),
C.4 (Usulan Anggaran) and the signature table are kept exactly as in the template: update them by hand or
ask for them to be rewritten. The script only replaces the cover lines and the rows of B.1.1, B.2.1 and C.2.1.

## Checks

- `uv run scripts/ser_obe.py selftest`: computes a two-assessment course by hand and asserts the result.
- Verified against the 2410–2520 workbook: rebuilding raw data from its averages, 133 of 143 LO values match
  to 0.01; the 10 that differ are the divisor errors named above.
