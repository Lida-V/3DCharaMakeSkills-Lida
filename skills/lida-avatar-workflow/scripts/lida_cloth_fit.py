# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Inspect garment clearance, push cloth outside skin, and conform flat accessories to surfaces.

Run in Blender with ``--background --factory-startup --disable-autoexec --python THIS.py -- COMMAND ...``.

inspect:  --input MODEL.blend --target GARMENT --under BODY[,BODY2] --report NEW.json
          [--gap-mm 1.2] [--reach-mm 10.0]
push-out: --input MODEL.blend --out NEW.blend --target GARMENT --under BODY[,BODY2] --report NEW.json
          [--gap-mm 1.2] [--reach-mm 6.0] [--iterations 3] [--copy-name NAME]
conform:  --input MODEL.blend --out NEW.blend --target ACCESSORY --under CLOTH[,CLOTH2] --report NEW.json
          [--gap-mm 0.8] [--front 0,-1,0] [--grid 24] [--smooth-passes 3] [--copy-name NAME]

push-out finds vertices whose signed distance along the under-surface normal is below --gap-mm,
pushes them outward along the normal, shares the shift with neighbours while clamping at or above
each vertex's required shift, unifies split seams at coincident positions, and applies the identical
delta to the mesh vertices and all shape keys on a duplicate copy.

conform casts a grid of rays along --front onto the under-surface, fills missing grid cells from
neighbours, smooths the offset map, and moves vertices on a duplicate copy (and its shape keys)
via bilinear interpolation so the back follows the curved garment at --gap-mm.

The numeric core needs numpy only. Inputs are read only; results go to new paths only.
Exit codes: 0 ok (no vertices below gap after command); 2 vertices remain below gap, usage error,
or warning; 1 invalid input, I/O or execution error.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np


REPORT_SCHEMA = "lida.cloth-fit.report.v1"
MERGE = 0.00005
UNVERIFIED = [
    "whether silhouette, wrinkles, or shading look natural (render front, oblique, side, and back views)",
    "clearance in extreme animated poses outside the current rest shape",
    "export and playback in the target application",
]


# ---------------------------------------------------------------- numeric core

def merge_groups(points, tol=MERGE):
    """Map coincident vertex positions (such as UV seam splits) to the same group index."""
    P = np.asarray(points, float).reshape(-1, 3)
    groups, inverse = {}, np.empty(len(P), int)
    for i, p in enumerate(P):
        key = tuple(np.round(p / tol).astype(int))
        if key not in groups:
            groups[key] = len(groups)
        inverse[i] = groups[key]
    counts = np.bincount(inverse, minlength=len(groups))
    return inverse, counts


def inspect_clearance(points, nearest_locs, nearest_normals, valid_mask, gap):
    """Summarize signed distances s = dot(p - loc, nor) relative to target clearance gap."""
    P = np.asarray(points, float).reshape(-1, 3)
    L = np.asarray(nearest_locs, float).reshape(-1, 3)
    N = np.asarray(nearest_normals, float).reshape(-1, 3)
    V = np.asarray(valid_mask, bool).reshape(-1)
    n_verts = len(P)
    if not V.any():
        return {
            "vertex_count": int(n_verts),
            "measured_count": 0,
            "below_gap_count": 0,
            "penetrating_count": 0,
            "min_gap_mm": None,
            "median_gap_mm": None,
            "max_gap_mm": None,
        }
    s = np.einsum("ij,ij->i", P[V] - L[V], N[V])
    below = int((s < float(gap)).sum())
    pen = int((s < 0.0).sum())
    return {
        "vertex_count": int(n_verts),
        "measured_count": int(V.sum()),
        "below_gap_count": below,
        "penetrating_count": pen,
        "min_gap_mm": round(float(s.min()) * 1000.0, 3),
        "median_gap_mm": round(float(np.median(s)) * 1000.0, 3),
        "max_gap_mm": round(float(s.max()) * 1000.0, 3),
    }


def push_out_displacements(points, nearest_locs, nearest_normals, valid_mask, edges, gap, iterations=3):
    """Compute world-space outward displacements keeping >= need[i] and unifying split seams."""
    P = np.asarray(points, float).reshape(-1, 3)
    L = np.asarray(nearest_locs, float).reshape(-1, 3)
    N = np.asarray(nearest_normals, float).reshape(-1, 3)
    V = np.asarray(valid_mask, bool).reshape(-1)
    E = np.asarray(edges, int).reshape(-1, 2)
    n = len(P)
    disp = np.zeros((n, 3), float)
    need = np.zeros(n, float)
    if V.any():
        s = np.einsum("ij,ij->i", P[V] - L[V], N[V])
        idx_v = np.where(V)[0]
        hit = s < float(gap)
        if hit.any():
            hi = idx_v[hit]
            amt = float(gap) - s[hit]
            need[hi] = amt
            disp[hi] = N[hi] * amt[:, None]

    adj = [[] for _ in range(n)]
    for a, b in E:
        ia, ib = int(a), int(b)
        if 0 <= ia < n and 0 <= ib < n and ia != ib:
            adj[ia].append(ib)
            adj[ib].append(ia)

    for _ in range(max(0, int(iterations))):
        nd = disp.copy()
        for i in range(n):
            nb = adj[i]
            if not nb:
                continue
            cand = 0.5 * disp[i] + 0.5 * disp[nb].mean(axis=0)
            if float(np.linalg.norm(cand)) >= float(need[i]):
                nd[i] = cand
            else:
                nd[i] = disp[i]
        disp = nd

    if n > 0:
        inv, counts = merge_groups(P)
        if (counts > 1).any():
            for cid in np.where(counts > 1)[0]:
                members = np.where(inv == cid)[0]
                mean_d = disp[members].mean(axis=0)
                req = float(need[members].max())
                mag = float(np.linalg.norm(mean_d))
                if req > 0.0 and mag > 1e-12 and mag < req:
                    mean_d = mean_d * (req / mag)
                disp[members] = mean_d
    return disp


def conform_depth_shift(points, ray_sampler, front=(0.0, -1.0, 0.0), gap=0.0008, grid=24, smooth_passes=3):
    """Compute world-space displacements along front via grid raycast surface depth + bilinear fill."""
    P = np.asarray(points, float).reshape(-1, 3)
    if len(P) == 0:
        return np.zeros((0, 3), float), {"min_shift_mm": 0.0, "max_shift_mm": 0.0, "filled_cells": 0}
    f = np.asarray(front, float).reshape(3)
    fnorm = float(np.linalg.norm(f))
    if fnorm < 1e-9:
        raise ValueError("front vector must be non-zero")
    f = f / fnorm
    up = np.array((0.0, 0.0, 1.0)) if abs(float(f[2])) < 0.95 else np.array((0.0, 1.0, 0.0))
    side = np.cross(up, f)
    side = side / float(np.linalg.norm(side))
    up_ortho = np.cross(f, side)

    u = P @ side
    w = P @ up_ortho
    depth = P @ f
    u0, u1 = float(u.min()), float(u.max())
    w0, w1 = float(w.min()), float(w.max())
    g = max(4, int(grid))
    gu = np.linspace(u0, u1, g)
    gw = np.linspace(w0, w1, g)

    back = np.full((g, g), np.nan, float)
    iu = np.clip(np.round((u - u0) / max(u1 - u0, 1e-9) * (g - 1)).astype(int), 0, g - 1)
    iw = np.clip(np.round((w - w0) / max(w1 - w0, 1e-9) * (g - 1)).astype(int), 0, g - 1)
    for k in range(len(P)):
        a, b = int(iu[k]), int(iw[k])
        if np.isnan(back[a, b]) or depth[k] < back[a, b]:
            back[a, b] = depth[k]

    start_depth = float(depth.max()) + 0.05
    uu, ww = np.meshgrid(gu, gw, indexing="ij")
    origins = uu.ravel()[:, None] * side[None, :] + ww.ravel()[:, None] * up_ortho[None, :] + start_depth * f[None, :]
    hit_depths = np.asarray(ray_sampler(origins, -f), float).reshape(g, g)
    d = hit_depths + float(gap) - back

    filled = 0
    for _ in range(g):
        if not np.isnan(d).any():
            break
        nd = d.copy()
        for a in range(g):
            for b in range(g):
                if np.isnan(d[a, b]):
                    nb = [d[x, y] for x, y in ((a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1))
                          if 0 <= x < g and 0 <= y < g and not np.isnan(d[x, y])]
                    if nb:
                        nd[a, b] = float(np.mean(nb))
                        filled += 1
        d = nd
    d = np.nan_to_num(d, nan=0.0)

    for _ in range(max(0, int(smooth_passes))):
        if g >= 3:
            d[1:-1, 1:-1] = (
                d[:-2, 1:-1] + d[2:, 1:-1] + d[1:-1, :-2] + d[1:-1, 2:] + 4.0 * d[1:-1, 1:-1]
            ) / 8.0

    fu = (u - u0) / max(u1 - u0, 1e-9) * (g - 1)
    fw = (w - w0) / max(w1 - w0, 1e-9) * (g - 1)
    a0 = np.clip(np.floor(fu).astype(int), 0, g - 2)
    b0 = np.clip(np.floor(fw).astype(int), 0, g - 2)
    ta = np.clip(fu - a0, 0.0, 1.0)
    tb = np.clip(fw - b0, 0.0, 1.0)
    dv = (
        d[a0, b0] * (1.0 - ta) * (1.0 - tb)
        + d[a0 + 1, b0] * ta * (1.0 - tb)
        + d[a0, b0 + 1] * (1.0 - ta) * tb
        + d[a0 + 1, b0 + 1] * ta * tb
    )
    disp = dv[:, None] * f[None, :]
    if len(P) > 0:
        inv, counts = merge_groups(P)
        if (counts > 1).any():
            for cid in np.where(counts > 1)[0]:
                members = np.where(inv == cid)[0]
                disp[members] = disp[members].mean(axis=0)
    stats = {
        "min_shift_mm": round(float(dv.min()) * 1000.0, 3),
        "max_shift_mm": round(float(dv.max()) * 1000.0, 3),
        "filled_cells": int(filled),
    }
    return disp, stats


# ---------------------------------------------------------------- Blender helpers

def _bpy():
    import bpy
    return bpy


def _file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _new_output(path):
    path = Path(path).expanduser()
    if path.exists():
        raise ValueError("Refusing to overwrite an existing output path: " + path.name)
    if not path.parent.is_dir():
        raise ValueError("Output folder does not exist: " + str(path.parent))
    return path


def _write_report(path, payload):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(payload, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def _save_candidate(bpy, path):
    with tempfile.TemporaryDirectory(prefix="lida_cloth_fit_") as tmpdir:
        cand = Path(tmpdir) / "candidate.blend"
        result = bpy.ops.wm.save_as_mainfile(filepath=str(cand), check_existing=False, compress=True, copy=True)
        if result != {"FINISHED"} or not cand.is_file():
            raise RuntimeError("Blender did not save the candidate")
        with cand.open("rb") as source, path.open("xb") as output:
            shutil.copyfileobj(source, output)


def _mesh_obj(bpy, name):
    obj = bpy.data.objects.get(name)
    if obj is None or obj.type != "MESH":
        raise ValueError("Mesh object not found: " + name)
    return obj


def _build_bvh(bpy, names):
    import bmesh
    from mathutils.bvhtree import BVHTree

    bm = bmesh.new()
    for name in names:
        obj = _mesh_obj(bpy, name)
        t = bmesh.new()
        t.from_mesh(obj.data)
        t.transform(obj.matrix_world)
        me = bpy.data.meshes.new("_lida_cf_tmp")
        t.to_mesh(me)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        t.free()
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


def _world_points(obj):
    me = obj.data
    n = len(me.vertices)
    local = np.empty(n * 3, float)
    me.vertices.foreach_get("co", local)
    local = local.reshape(n, 3)
    M = np.array(obj.matrix_world, float)
    return (M[:3, :3] @ local.T).T + M[:3, 3]


def _query_nearest(bvh, pts, reach):
    n = len(pts)
    locs = np.zeros((n, 3), float)
    nors = np.zeros((n, 3), float)
    valid = np.zeros(n, bool)
    for i in range(n):
        loc, nor, _fi, _dist = bvh.find_nearest(tuple(pts[i]), float(reach))
        if loc is not None and nor is not None:
            locs[i] = tuple(loc)
            nors[i] = tuple(nor)
            valid[i] = True
    return locs, nors, valid


def _duplicate_target(bpy, src, copy_name):
    if copy_name in bpy.data.objects:
        raise ValueError("Target copy name already exists in blend: " + copy_name)
    dup = src.copy()
    dup.data = src.data.copy()
    dup.name = copy_name
    dup.data.name = copy_name + "_mesh"
    for col in src.users_collection:
        col.objects.link(dup)
    if not dup.users_collection:
        bpy.context.scene.collection.objects.link(dup)
    return dup


def _apply_world_delta(obj, world_disp):
    from mathutils import Vector

    me = obj.data
    R3 = obj.matrix_world.inverted().to_3x3()
    blocks = [kb.data for kb in me.shape_keys.key_blocks] if me.shape_keys else []
    moved = 0
    for i, v in enumerate(me.vertices):
        d = world_disp[i]
        if float(np.linalg.norm(d)) <= 1e-9:
            continue
        dl = R3 @ Vector((float(d[0]), float(d[1]), float(d[2])))
        v.co += dl
        for kb in blocks:
            kb[i].co += dl
        moved += 1
    me.update()
    return moved


# ---------------------------------------------------------------- CLI commands

def run_inspect(bpy, args, report):
    target = _mesh_obj(bpy, args.target)
    under_names = [x.strip() for x in args.under.split(",") if x.strip()]
    if not under_names:
        raise ValueError("Give at least one --under mesh")
    bvh = _build_bvh(bpy, under_names)
    pts = _world_points(target)
    reach = float(args.reach_mm) / 1000.0
    gap = float(args.gap_mm) / 1000.0
    locs, nors, valid = _query_nearest(bvh, pts, reach)
    stats = inspect_clearance(pts, locs, nors, valid, gap)
    report.update(
        target=target.name,
        under=under_names,
        gap_mm=float(args.gap_mm),
        reach_mm=float(args.reach_mm),
        summary=stats,
    )
    return 2 if stats["below_gap_count"] > 0 else 0


def run_push_out(bpy, args, report):
    src = _mesh_obj(bpy, args.target)
    under_names = [x.strip() for x in args.under.split(",") if x.strip()]
    if not under_names:
        raise ValueError("Give at least one --under mesh")
    copy_name = args.copy_name or (src.name + "_fit")
    dup = _duplicate_target(bpy, src, copy_name)
    bvh = _build_bvh(bpy, under_names)
    pts = _world_points(dup)
    reach = float(args.reach_mm) / 1000.0
    gap = float(args.gap_mm) / 1000.0
    locs, nors, valid = _query_nearest(bvh, pts, reach)
    before = inspect_clearance(pts, locs, nors, valid, gap)
    edges = np.array([e.vertices[:] for e in dup.data.edges], int).reshape(-1, 2)
    disp = push_out_displacements(pts, locs, nors, valid, edges, gap, iterations=args.iterations)
    moved = _apply_world_delta(dup, disp)
    pts_after = _world_points(dup)
    locs_after, nors_after, valid_after = _query_nearest(bvh, pts_after, max(reach, gap * 2.0))
    after = inspect_clearance(pts_after, locs_after, nors_after, valid_after, gap)
    report.update(
        target=src.name,
        candidate=dup.name,
        under=under_names,
        gap_mm=float(args.gap_mm),
        reach_mm=float(args.reach_mm),
        iterations=int(args.iterations),
        vertices_moved=int(moved),
        max_shift_mm=round(float(np.linalg.norm(disp, axis=1).max()) * 1000.0, 3) if len(disp) else 0.0,
        before=before,
        after=after,
    )
    return 2 if after["below_gap_count"] > 0 else 0


def run_conform(bpy, args, report):
    from mathutils import Vector

    src = _mesh_obj(bpy, args.target)
    under_names = [x.strip() for x in args.under.split(",") if x.strip()]
    if not under_names:
        raise ValueError("Give at least one --under mesh")
    parts = [float(x) for x in args.front.split(",")]
    if len(parts) != 3:
        raise ValueError("--front must have 3 comma-separated floats, e.g. 0,-1,0")
    front_v = np.array(parts, float)
    fn = float(np.linalg.norm(front_v))
    if fn < 1e-9:
        raise ValueError("--front must be non-zero")
    f_unit = front_v / fn

    copy_name = args.copy_name or (src.name + "_conform")
    dup = _duplicate_target(bpy, src, copy_name)
    bvh = _build_bvh(bpy, under_names)
    pts = _world_points(dup)
    gap = float(args.gap_mm) / 1000.0

    def sampler(origins, ray_dir):
        rv = Vector((float(ray_dir[0]), float(ray_dir[1]), float(ray_dir[2])))
        out = np.full(len(origins), np.nan, float)
        for idx, org in enumerate(origins):
            hit = bvh.ray_cast(Vector((float(org[0]), float(org[1]), float(org[2]))), rv, 0.4)
            if hit[0] is not None:
                out[idx] = float(np.dot(np.array(tuple(hit[0]), float), f_unit))
        return out

    disp, stats = conform_depth_shift(
        pts, sampler, front=f_unit, gap=gap, grid=args.grid, smooth_passes=args.smooth_passes
    )
    moved = _apply_world_delta(dup, disp)
    report.update(
        target=src.name,
        candidate=dup.name,
        under=under_names,
        gap_mm=float(args.gap_mm),
        front=parts,
        grid=int(args.grid),
        smooth_passes=int(args.smooth_passes),
        vertices_moved=int(moved),
        shift_stats=stats,
    )
    return 0


def _parser():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    p_ins = commands.add_parser("inspect")
    p_ins.add_argument("--input", required=True, type=Path)
    p_ins.add_argument("--target", required=True)
    p_ins.add_argument("--under", required=True, help="comma-separated base/under meshes")
    p_ins.add_argument("--report", required=True, type=Path)
    p_ins.add_argument("--gap-mm", type=float, default=1.2)
    p_ins.add_argument("--reach-mm", type=float, default=10.0)

    p_push = commands.add_parser("push-out")
    p_push.add_argument("--input", required=True, type=Path)
    p_push.add_argument("--out", required=True, type=Path)
    p_push.add_argument("--target", required=True)
    p_push.add_argument("--under", required=True, help="comma-separated base/under meshes")
    p_push.add_argument("--report", required=True, type=Path)
    p_push.add_argument("--gap-mm", type=float, default=1.2)
    p_push.add_argument("--reach-mm", type=float, default=6.0)
    p_push.add_argument("--iterations", type=int, default=3)
    p_push.add_argument("--copy-name", default=None)

    p_conf = commands.add_parser("conform")
    p_conf.add_argument("--input", required=True, type=Path)
    p_conf.add_argument("--out", required=True, type=Path)
    p_conf.add_argument("--target", required=True)
    p_conf.add_argument("--under", required=True, help="comma-separated base/under meshes")
    p_conf.add_argument("--report", required=True, type=Path)
    p_conf.add_argument("--gap-mm", type=float, default=0.8)
    p_conf.add_argument("--front", default="0,-1,0", help="outward front direction vector x,y,z")
    p_conf.add_argument("--grid", type=int, default=24)
    p_conf.add_argument("--smooth-passes", type=int, default=3)
    p_conf.add_argument("--copy-name", default=None)

    return parser


def _safe_console():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="backslashreplace")
        except Exception:
            pass


def _clean_argv(argv):
    return [text.rstrip("\r\n") if isinstance(text, str) else text for text in argv]


def main(argv=None):
    _safe_console()
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    args = _parser().parse_args(_clean_argv(argv))
    report_path = None
    try:
        report_path = _new_output(args.report)
        out_path = _new_output(args.out) if args.command in ("push-out", "conform") else None
        source = args.input.expanduser().resolve()
        if not source.is_file() or source.suffix.lower() != ".blend":
            raise ValueError("Input must be an existing .blend file")
        before_sha = _file_hash(source)
        bpy = _bpy()
        if not bpy.app.background:
            raise ValueError("Run the CLI in a separate Blender background process")
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
        report = {
            "schema": REPORT_SCHEMA,
            "command": args.command,
            "input": {"name": source.name, "sha256": before_sha},
            "unverified": UNVERIFIED,
        }
        if args.command == "inspect":
            code = run_inspect(bpy, args, report)
        elif args.command == "push-out":
            code = run_push_out(bpy, args, report)
        else:
            code = run_conform(bpy, args, report)
        if out_path is not None:
            _save_candidate(bpy, out_path)
            report["out"] = out_path.name
        if _file_hash(source) != before_sha:
            raise RuntimeError("Input SHA changed during command")
        report["input"]["unchanged_after_command"] = True
        report["status"] = "warning" if code == 2 else "ok"
        report["exit_code"] = code
        _write_report(report_path, report)
        print(json.dumps({"command": args.command, "status": report["status"], "report": report_path.name,
                          "exit_code": code}, ensure_ascii=False))
        return code
    except Exception as error:
        report = {
            "schema": REPORT_SCHEMA,
            "command": getattr(args, "command", None),
            "status": "error",
            "error_type": type(error).__name__,
            "message": str(error),
        }
        if report_path is not None and not report_path.exists():
            try:
                _write_report(report_path, report)
            except OSError:
                pass
        print(json.dumps(report, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
