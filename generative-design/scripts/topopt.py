# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "scikit-image", "pyamg"]
# ///
"""3D SIMP topology optimization on a voxel grid, written out as a closed STL.

    uv run topopt.py problem.json out_dir     # solve
    uv run topopt.py --selftest               # small cantilever, asserts it converges

Units: mm, N, MPa. The design domain is the box [0,0,0]..domain; see SKILL.md for the problem file.
"""
import json
import pathlib
import sys
import time

import numpy as np
from scipy.ndimage import correlate
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import cg
import pyamg

OFFS = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)])


def hex8_ke(h, E, nu):
    """24x24 stiffness of a cube of side h, 2x2x2 Gauss."""
    lam, mu = E * nu / ((1 + nu) * (1 - 2 * nu)), E / (2 * (1 + nu))
    D = np.zeros((6, 6))
    D[:3, :3] = lam
    D[np.arange(3), np.arange(3)] += 2 * mu
    D[3:, 3:] = np.eye(3) * mu
    xi_n = 2 * OFFS - 1
    g = 1 / np.sqrt(3)
    ke = np.zeros((24, 24))
    for p in np.array(np.meshgrid([-g, g], [-g, g], [-g, g])).reshape(3, -1).T:
        # dN/dxi for each node, then to physical (d xi / dx = 2/h)
        dN = np.empty((8, 3))
        for a in range(3):
            o = [b for b in range(3) if b != a]
            dN[:, a] = xi_n[:, a] / 8 * (1 + xi_n[:, o[0]] * p[o[0]]) * (1 + xi_n[:, o[1]] * p[o[1]])
        dN *= 2 / h
        B = np.zeros((6, 24))
        B[0, 0::3], B[1, 1::3], B[2, 2::3] = dN[:, 0], dN[:, 1], dN[:, 2]
        B[3, 0::3], B[3, 1::3] = dN[:, 1], dN[:, 0]
        B[4, 1::3], B[4, 2::3] = dN[:, 2], dN[:, 1]
        B[5, 0::3], B[5, 2::3] = dN[:, 2], dN[:, 0]
        ke += B.T @ D @ B * (h / 2) ** 3
    return ke


def region_mask(spec, pts):
    """Points inside a {"box": [[min],[max]]} or {"cylinder": {"p0","p1","r"}} region."""
    if "box" in spec:
        lo, hi = np.array(spec["box"], float)
        return np.all((pts >= lo - 1e-9) & (pts <= hi + 1e-9), axis=1)
    c = spec["cylinder"]
    p0, p1, r = np.array(c["p0"], float), np.array(c["p1"], float), float(c["r"])
    ax = p1 - p0
    t = np.clip((pts - p0) @ ax / (ax @ ax), 0, 1)
    return np.linalg.norm(pts - (p0 + t[:, None] * ax), axis=1) <= r + 1e-9


def solve(prob, out=None, log=print):
    h = float(prob["voxel"])
    nel = np.maximum(1, np.round(np.array(prob["domain"], float) / h).astype(int))
    nx, ny, nz = nel
    ne, nn = nx * ny * nz, (nx + 1) * (ny + 1) * (nz + 1)
    E, nu = float(prob.get("E", 70000)), float(prob.get("nu", 0.33))
    volfrac, penal = float(prob["volfrac"]), float(prob.get("penal", 3))
    rmin, iters, Emin = float(prob.get("rmin", 1.5)), int(prob.get("iters", 60)), 1e-9 * E
    log(f"grid {nx}x{ny}x{nz} = {ne} voxels, {3 * nn} dofs")

    # element -> 24 dofs; element e = (ix*ny+iy)*nz+iz, node n = (ix*(ny+1)+iy)*(nz+1)+iz
    ix, iy, iz = (a.ravel() for a in np.meshgrid(np.arange(nx), np.arange(ny), np.arange(nz), indexing="ij"))
    nodes = ((ix[:, None] + OFFS[:, 0]) * (ny + 1) + iy[:, None] + OFFS[:, 1]) * (nz + 1) + iz[:, None] + OFFS[:, 2]
    edof = (3 * nodes[:, :, None] + np.arange(3)).reshape(ne, 24)
    iK, jK = np.repeat(edof, 24, axis=1).ravel(), np.tile(edof, (1, 24)).ravel()
    KE = hex8_ke(h, 1.0, nu)

    org = np.array(prob.get("origin", [0, 0, 0]), float)  # world position of the domain's min corner
    npt = np.stack(np.meshgrid(*(np.arange(k + 1) for k in nel), indexing="ij"), -1).reshape(-1, 3) * h + org
    ept = (np.stack([ix, iy, iz], 1) + 0.5) * h + org

    fixed = []
    for f in prob["fixed"]:
        sel = np.flatnonzero(region_mask(f, npt))
        if not len(sel):
            sys.exit(f"fixed region selects no nodes: {f}")
        fixed += [3 * sel + "xyz".index(d) for d in f.get("dofs", "xyz")]
    fixed = np.unique(np.concatenate(fixed))
    F = np.zeros(3 * nn)
    for ld in prob["loads"]:
        sel = np.flatnonzero(region_mask(ld, npt))
        if not len(sel):
            sys.exit(f"load region selects no nodes: {ld}")
        for d in range(3):
            F[3 * sel + d] += ld["force"][d] / len(sel)
    free = np.setdiff1d(np.arange(3 * nn), fixed)

    solid = np.zeros(ne, bool)
    void = np.zeros(ne, bool)
    for s in prob.get("keep_solid", []):
        solid |= region_mask(s, ept)
    for s in prob.get("keep_void", []):
        void |= region_mask(s, ept)
    solid &= ~void

    # density filter as a convolution; the cone kernel is symmetric so H^T is the same correlate
    r = int(np.ceil(rmin)) - 1
    g = np.mgrid[-r:r + 1, -r:r + 1, -r:r + 1]
    kern = np.maximum(0, rmin - np.sqrt((g ** 2).sum(0)))
    filt = lambda a: correlate(a.reshape(nx, ny, nz), kern, mode="constant").ravel()
    Hs = filt(np.ones(ne))

    def physical(x):
        xp = filt(x) / Hs
        xp[solid], xp[void] = 1, 0
        return xp

    x = np.full(ne, volfrac)
    x[solid], x[void] = 1, 0
    xp, hist, U = physical(x), [], np.zeros(3 * nn)
    for it in range(iters):
        t0 = time.time()
        sK = (KE.ravel()[None] * (Emin + xp[:, None] ** penal * (E - Emin))).ravel()
        K = coo_matrix((sK, (iK, jK)), shape=(3 * nn, 3 * nn)).tocsr()
        Kf = K[free][:, free]
        # AMG-preconditioned CG, warm-started from the last iteration's displacements
        M = pyamg.smoothed_aggregation_solver(Kf, B=None).aspreconditioner()
        U[free], info = cg(Kf, F[free], x0=U[free], rtol=1e-8, maxiter=500, M=M)
        if info:
            log(f"  warning: CG did not converge ({info} iterations)")
        ue = U[edof]
        ce = np.einsum("ij,jk,ik->i", ue, KE, ue)
        c = float(((Emin + xp ** penal * (E - Emin)) * ce).sum())
        dc = filt(-penal * xp ** (penal - 1) * (E - Emin) * ce / Hs)
        dv = filt(np.ones(ne) / Hs)
        l1, l2, move = 0.0, 1e9, 0.2
        while (l2 - l1) / (l1 + l2) > 1e-3:
            lm = (l1 + l2) / 2
            xn = np.clip(x * np.sqrt(np.maximum(-dc, 0) / dv / lm), np.maximum(0, x - move), np.minimum(1, x + move))
            xn[solid], xn[void] = 1, 0
            xpn = physical(xn)
            l1, l2 = (lm, l2) if xpn.mean() > volfrac else (l1, lm)
        change = float(np.abs(xn - x).max())
        x, xp = xn, xpn
        hist.append(c)
        log(f"it {it + 1:3d}  compliance {c:.4g} N.mm  vol {xp.mean():.3f}  change {change:.3f}  {time.time() - t0:.1f}s")
        if change < 0.01 and it > 10:
            break

    res = {"grid": nel.tolist(), "voxel_mm": h, "iterations": len(hist), "compliance_Nmm": hist[-1],
           "compliance_history": hist, "volume_fraction": float(xp.mean()),
           "solid_volume_mm3": float((xp > 0.5).sum() * h ** 3),
           "max_displacement_mm": float(np.abs(U.reshape(-1, 3)).max())}
    if out:
        out = pathlib.Path(out)
        out.mkdir(parents=True, exist_ok=True)
        np.save(out / "density.npy", xp.reshape(nx, ny, nz))
        res["triangles"] = write_stl(xp.reshape(nx, ny, nz), h, out / "part.stl", org)
        (out / "result.json").write_text(json.dumps(res, indent=2))
        log(f"wrote {out / 'part.stl'} and result.json")
    return res


def write_stl(rho, h, path, org=(0, 0, 0), iso=0.5):
    from skimage.measure import marching_cubes

    pad = np.pad(rho, 1)  # zero border closes the surface
    v, f, _, _ = marching_cubes(pad, iso, spacing=(h, h, h))
    v += np.asarray(org) - 0.5 * h  # padded index p sits at element centre (p - 0.5) * h
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(f), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri
    with open(path, "wb") as fh:
        fh.write(b"topopt".ljust(80, b" ") + np.uint32(len(f)).tobytes())
        fh.write(rec.tobytes())
    return int(len(f))


def selftest():
    prob = {"domain": [40, 10, 6], "voxel": 2, "volfrac": 0.3, "iters": 40,
            "fixed": [{"box": [[0, 0, 0], [0, 10, 6]]}],
            "loads": [{"box": [[40, 0, 0], [40, 10, 0]], "force": [0, 0, -100]}]}
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        r = solve(prob, d, log=lambda *_: None)
        assert r["compliance_history"][-1] < r["compliance_history"][0], "compliance did not drop"
        assert abs(r["volume_fraction"] - 0.3) < 0.02, r["volume_fraction"]
        assert r["triangles"] > 0 and pathlib.Path(d, "part.stl").stat().st_size == 84 + 50 * r["triangles"]
    print(f"selftest ok: compliance {r['compliance_history'][0]:.4g} -> {r['compliance_history'][-1]:.4g}, "
          f"{r['iterations']} iterations")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    elif len(sys.argv) == 3:
        solve(json.loads(pathlib.Path(sys.argv[1]).read_text()), sys.argv[2])
    else:
        sys.exit(__doc__)
