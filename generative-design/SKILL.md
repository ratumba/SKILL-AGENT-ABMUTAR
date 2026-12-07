---
name: generative-design
description: Generative design and topology optimization for parts built in SolidCraft. Use when the user wants a part made lighter for its loads, an organic/optimized bracket or mount, "topology optimization", "generative design", "lightweighting", "remove material where it is not needed", or wants to explore many parametric variants of a SolidCraft design and pick the lightest one that still holds. Runs a bundled 3D SIMP solver (scripts/topopt.py) and brings the result into SolidCraft as a mesh.
---

# Generative design & topology optimization (SolidCraft)

SolidCraft (MCP tools `mcp__solidcraft__*`) models and checks parts but has no solver. This skill
adds one: `scripts/topopt.py`, a 3D SIMP minimum-compliance optimizer on a voxel grid that writes a
closed STL. SolidCraft then imports, measures, converts and exports it.

Two modes. Pick by what the user asks:

| Mode | When | Result |
| --- | --- | --- |
| **A. Topology optimization** | "Make it as light as possible for these loads", organic shapes, a design space plus mounting points | Organic mesh body in SolidCraft |
| **B. Parametric generative design** | "Try sizes/rib counts/thicknesses and pick the best", the shape family is known | Table of variants plus the chosen one built in SolidCraft |

Both are first-pass engineering, not certification: say so when you report.

## Gather first (ask for what is missing, never invent loads)

1. **Design space**: the box (mm) material may occupy. It is the part's bounding box or a larger envelope.
2. **Fixtures**: where it is bolted or held (faces or hole positions).
3. **Loads**: force vectors in **N** (mass in kg × 9.81), and where they act.
4. **Keep-outs**: bolt holes, clearance for other parts, cable paths → `keep_void`.
5. **Keep-ins**: pads around every bolt hole and load point (always add them, or the optimizer may
   leave a load floating in void) → `keep_solid`.
6. **Material** and **target volume fraction** (0.2–0.4 is typical; default 0.3).

From an existing SolidCraft part: `measure {summary:true}` gives the bbox (→ `origin` and `domain`),
and `body_topology {body, faces:"cylinders"}` gives every hole (origin, axis, radius, extent) → a
`keep_void` cylinder for the hole plus a `keep_solid` cylinder about 1.8× the radius as its pad.

## Mode A workflow

1. **Write `problem.json`** in the working folder (world mm, so the result lands on the original):

```json
{
  "origin": [0, 0, 0],
  "domain": [120, 40, 60],
  "voxel": 2.5,
  "volfrac": 0.3,
  "E": 69000, "nu": 0.33,
  "rmin": 1.5, "penal": 3, "iters": 60,
  "fixed": [{"box": [[0, 0, 0], [0, 40, 60]], "dofs": "xyz"}],
  "loads": [{"box": [[120, 15, 55], [120, 25, 60]], "force": [0, 0, -2000]}],
  "keep_solid": [{"box": [[110, 10, 50], [120, 30, 60]]}],
  "keep_void": [{"cylinder": {"p0": [20, 20, 0], "p1": [20, 20, 60], "r": 4.5}}]
}
```

   - `origin` is the world position of the domain's min corner; `domain` is its size. All regions are in world mm.
   - A region is `{"box": [[min], [max]]}` or `{"cylinder": {"p0", "p1", "r"}}`.
   - `fixed`/`loads` select grid **nodes**: put boxes on the boundary planes (a zero-thickness box such as
     x from 0 to 0 is fine). A region that selects nothing stops the run with its name.
   - `dofs` limits a fixture to some axes ("z" = roller), `force` is spread evenly over the selected nodes.
   - Several `loads` act **together** (one load case). For separate cases, run each and union or compare.

2. **Size the grid**: voxels = domain / voxel. Measured on this PC: 18k voxels (62k dofs) ≈ 8–10 s per
   iteration, about 9 minutes for 60 iterations. Start coarse (5–10k voxels) to check the setup, then
   refine. The log prints seconds per iteration, so stop and coarsen if the first one is slow. Keep `rmin` at 1.5 or
   more (voxels). Smallest feature ≈ 2 × rmin × voxel.

3. **Run** (uv fetches numpy, scipy and scikit-image on its own; first run downloads them):

```powershell
uv run "$HOME\.claude\skills\generative-design\scripts\topopt.py" problem.json out
```

   It writes `out/part.stl` (closed, mm, world coordinates), `out/density.npy` and `out/result.json`
   (compliance history, volume fraction, solid volume, max displacement). Run it in the background
   when it will take more than about 2 minutes (set `PYTHONUNBUFFERED=1` and redirect to a log file,
   not a pipe, to watch progress). `--selftest` checks the solver in a few seconds.

4. **Bring it into SolidCraft**. SolidCraft's MCP only reads and writes inside its allowed folders (its
   recovery folder, its `%TEMP%\solidcraft-mcp-*` folder, folders of designs opened this session, and any
   `--allow-path DIR` in its MCP config). On this PC the allowed work folder is
   `D:\OneDrive\Documents\SolidCraft`: put each job there (`...\SolidCraft\<job>\problem.json`, `out`
   beside it). An error "outside the folders this agent may use" lists the allowed ones. Then
   `execute file.insert_mesh {path: "<abs>/part.stl", name: "TopOpt"}`
   (keeps world coordinates), then `measure {summary:true}` and `screenshot {view:"iso"}`. Check that the
   mesh touches every fixture and load pad; if a pad is disconnected, the load path failed: raise
   `volfrac` or add `keep_solid`.

5. **Finish the part** (as needed):
   - `execute mesh.convert {body, tolerance: 0.1}` makes an editable (faceted) solid for booleans.
   - Then cut exact bolt holes (`solid.hole` / cylinder cut) and add exact flat mounting faces, because the
     voxel surface is only within about half a voxel.
   - `export {path: "part.3mf"}` or `.stl` for printing; `.step` after conversion for CAD.

6. **Check strength**: compliance is a stiffness score, not stress. For peak stress and safety factor,
   export STEP and use the `text-to-cad:fea` skill (CalculiX). `max_displacement_mm` from the script is
   linear and voxel-coarse: use it for comparison, not sign-off.

7. **Report**: volume before/after (and % saved), mass (volume × density), max displacement, what was
   assumed (material, loads, single load case, linear static), and the next check (FEA).

## Mode B workflow (parametric variants)

1. Build or open the part with named user parameters (thickness, rib count, fillet, hole spacing).
   Follow `skill_reference {"skill":"solidcraft-modeling"}`: every driving size must be an expression.
2. For each candidate set, `check_parameters {set: {...}, report: ["measure","errors"], summary: true}`.
   It rebuilds once, reports volume and failures, and restores the design. Use
   `inspect.parameter_sweep` to find the range where the model still rebuilds.
3. Rank the passing variants by volume (mass). Check strength for the best 2–3 with `text-to-cad:fea`
   (export each as STEP); keep the lightest that meets the safety factor.
4. Apply the winner with `set_parameter` (or a `batch` with `coalesce_parameters: true`), `measure`, `save`.
5. Report a table: parameters, volume, mass, safety factor/displacement, pass or fail.

Mode A can seed Mode B: read where the topology result puts material (ribs, a truss) and model that
as a clean parametric part, then tune it with Mode B. That gives exact CAD instead of a mesh.

## Materials (E MPa, ν, density g/cm³)

| Material | E | ν | ρ |
| --- | --- | --- | --- |
| Aluminium 6061-T6 | 69000 | 0.33 | 2.70 |
| Steel (structural) | 200000 | 0.29 | 7.85 |
| Stainless 304 | 193000 | 0.29 | 8.00 |
| Titanium Ti-6Al-4V | 114000 | 0.34 | 4.43 |
| PLA (printed) | 3500 | 0.36 | 1.24 |
| PETG (printed) | 2100 | 0.38 | 1.27 |
| Nylon PA12 | 1700 | 0.39 | 1.01 |

The optimized shape barely depends on E for one material; E matters for the displacement number.

## Limits (say them when relevant)

- One linear static load case, minimum compliance (stiffest for the mass), isotropic material.
- No stress constraint, buckling, fatigue, manufacturing constraints (draft, overhang, milling
  direction) or symmetry enforcement: impose symmetry by modelling half and mirroring in SolidCraft.
- AMG-preconditioned CG solver: time grows roughly with voxel count; about 50k voxels (~10 min per
  30 iterations) is the practical ceiling on a desktop. Coarsen the voxel or shrink the domain beyond that.
- The surface comes from marching cubes on the density field, so it is faceted and about half a voxel
  rough; finish mounting faces and holes as exact CAD (step 5).
