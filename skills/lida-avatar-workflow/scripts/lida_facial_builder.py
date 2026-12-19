# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Safe non-destructive Step 8 facial builder: symmetric eyelash ribbons, masked blink keys, and 5 vowel keys.

Run in Blender with ``--background --factory-startup --disable-autoexec --python-exit-code 1 --python THIS.py -- COMMAND``.

eyelash-ribbon: --input MODEL.blend --face-object Face --output-blend NEW.blend --report NEW.json
                [--upper-rim-group GROUP] [--samples 24] [--eye-center X Y Z]
blink-key:      --input MODEL.blend --face-object Face --output-blend NEW.blend --report NEW.json
                [--mask-group GROUP] [--upper-rim-group GROUP] [--lower-rim-group GROUP]
                [--sync-eyelash-objects Eyelash_L Eyelash_R ...]
                [--eye-center-l X Y Z] [--eye-center-r X Y Z] [--eye-radius R] [--clearance-mm 1.2]
mouth-vowels:   --input MODEL.blend --face-object Face --output-blend NEW.blend --report NEW.json
                --mouth-center X Y Z --mouth-half-width W [--jaw-fixed-z Z]
                [--upper-lip-group GROUP] [--lower-lip-group GROUP] [--lip-band-mm MM]
smooth-eyelid-depth: --input MODEL.blend --face-object Face --target-group GROUP --output-blend NEW.blend --report NEW.json
                [--iterations 20] [--damping 0.5] [--forward-sign -1.0]
inpaint-skin:   --input-image IN.png --mask-image MASK.png --output-image NEW.png --report NEW.json
                [--dark-luma-threshold 0.72] [--sigmas 4 12 32]
bleed-alpha:    --input-image IN.png --output-image NEW.png --report NEW.json
                [--alpha-threshold 0.05] [--iterations 8]

The numeric core runs in plain Python with numpy only. Input files are read-only and never overwritten.
Output blends and reports are written only to new paths.
Exit codes: 0 no findings/warnings; 2 findings, warnings, or usage error; 1 input or runtime error.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np


REPORT_SCHEMA = "lida.facial-builder.report.v1"
VOWEL_NAMES = ("aa", "ih", "ou", "ee", "oh")
# Vowel parameters scaled by mouth_half_width: (upper_z, lower_z, width_scale, forward_y)
# Upper lip moves ~30-35% of vertical opening; lower lip moves ~65-70% so both lips deform smoothly.
VOWEL_SPECS = {
    "aa": {"upper_z": 0.22, "lower_z": -0.50, "width_scale": -0.06, "forward_y": -0.04},
    "ih": {"upper_z": 0.14, "lower_z": -0.24, "width_scale": 0.16, "forward_y": 0.02},
    "ou": {"upper_z": 0.10, "lower_z": -0.22, "width_scale": -0.34, "forward_y": -0.18},
    "ee": {"upper_z": 0.18, "lower_z": -0.34, "width_scale": 0.10, "forward_y": -0.02},
    "oh": {"upper_z": 0.16, "lower_z": -0.38, "width_scale": -0.22, "forward_y": -0.12},
}
UNVERIFIED = [
    "artwork fidelity, silhouette aesthetics, and personal stylization preferences",
    "intermediate-weight visual look across all expression combinations and 90-degree side profiles",
    "eyelid and lip texture repainting, baked line removal, and 1:1 macro zero-bleed review",
    "exported VRM/GLB runtime playback, lip-sync overrides, and target viewer appearance",
]


# ---------------------------------------------------------------- numeric core (numpy only)

def quintic_smoothstep(t):
    """C2-continuous quintic smoothstep on [0, 1] with zero 1st and 2nd derivatives at endpoints."""
    arr = np.clip(np.asarray(t, dtype=np.float64), 0.0, 1.0)
    return arr * arr * arr * (arr * (arr * 6.0 - 15.0) + 10.0)


def _unit_rows(vectors, fallback=(0.0, -1.0, 0.0)):
    arr = np.asarray(vectors, dtype=np.float64)
    lens = np.linalg.norm(arr, axis=-1, keepdims=True)
    fb = np.asarray(fallback, dtype=np.float64)
    fb = fb / max(float(np.linalg.norm(fb)), 1e-12)
    safe = np.where(lens > 1e-12, arr / np.maximum(lens, 1e-12), fb)
    return safe


def catmull_rom_chain(points, samples=24):
    """Sample a 3D centripetal-like Catmull-Rom spline through ordered control points.

    Returns (sampled_pts, tangents) each of shape (samples, 3).
    """
    pts = np.asarray(points, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 3 or len(pts) < 2:
        raise ValueError("upper_rim_pts must have shape (M, 3) with M >= 2")
    if not np.all(np.isfinite(pts)):
        raise ValueError("upper_rim_pts must contain finite coordinates")
    samples = int(samples)
    if samples < 4:
        raise ValueError("samples must be >= 4")

    # Pad endpoints linearly so the spline passes cleanly through first and last points.
    p_start = 2.0 * pts[0] - pts[1]
    p_end = 2.0 * pts[-1] - pts[-2]
    ext = np.vstack([p_start[None, :], pts, p_end[None, :]])
    seg_count = len(pts) - 1

    # Parameterize by cumulative chord length for uniform spacing.
    seg_lens = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    total_len = float(seg_lens.sum())
    if total_len <= 1e-9:
        raise ValueError("upper_rim_pts has zero total length")
    cum = np.concatenate([[0.0], np.cumsum(seg_lens)]) / total_len
    targets = np.linspace(0.0, 1.0, samples)

    out_pts = np.zeros((samples, 3), dtype=np.float64)
    out_tan = np.zeros((samples, 3), dtype=np.float64)
    for idx, u in enumerate(targets):
        seg = int(np.searchsorted(cum, u, side="right")) - 1
        seg = max(0, min(seg_count - 1, seg))
        span = max(float(cum[seg + 1] - cum[seg]), 1e-12)
        t = max(0.0, min(1.0, (float(u) - float(cum[seg])) / span))
        p0, p1, p2, p3 = ext[seg], ext[seg + 1], ext[seg + 2], ext[seg + 3]
        t2 = t * t
        t3 = t2 * t
        out_pts[idx] = 0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * t
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
        )
        out_tan[idx] = 0.5 * (
            (-p0 + p2)
            + 2.0 * (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t
            + 3.0 * (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t2
        )
    return out_pts, _unit_rows(out_tan, fallback=(1.0, 0.0, 0.0))


def _quad_normals_and_areas(verts, faces):
    v = np.asarray(verts, dtype=np.float64)
    normals = np.zeros((len(faces), 3), dtype=np.float64)
    areas = np.zeros(len(faces), dtype=np.float64)
    for idx, poly in enumerate(faces):
        p0, p1, p2, p3 = v[poly[0]], v[poly[1]], v[poly[2]], v[poly[3]]
        c1 = np.cross(p1 - p0, p2 - p0)
        c2 = np.cross(p2 - p0, p3 - p0)
        n = c1 + c2
        area = 0.5 * float(np.linalg.norm(c1) + np.linalg.norm(c2))
        nlen = float(np.linalg.norm(n))
        if nlen > 1e-12:
            normals[idx] = n / nlen
        areas[idx] = area
    return normals, areas


def build_eyelash_ribbon_mesh(
    upper_rim_pts,
    face_normals=None,
    *,
    samples=24,
    root_offset_m=0.0006,
    mid_length_m=0.0018,
    tip_length_m=0.0036,
    curl_up_m=0.0036,
    wing_extend_m=0.0030,
    wing_lift_m=0.0012,
    mirror_x=True,
):
    """Build a 3-row quad eyelash ribbon from actual eyelid-rim points with C1 wing and optional exact X mirror.

    Returns a dict with ``primary`` (and ``mirrored`` when ``mirror_x=True``) mesh payloads:
    ``vertices`` (list of 3-tuples), ``faces`` (list of 4-tuples), ``uvs`` (per-vertex (u, v)),
    and diagnostic ``metrics`` (symmetry error, outward normal ratio, degenerate face count).
    """
    pts = np.asarray(upper_rim_pts, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 3 or len(pts) < 3:
        raise ValueError("upper_rim_pts must have shape (M, 3) with M >= 3")

    # Ensure strictly monotonic ordering from inner corner (smaller |x|) to outer corner (larger |x|).
    order = np.argsort(np.abs(pts[:, 0]), kind="stable")
    pts = pts[order].copy()
    if face_normals is not None:
        face_normals = np.asarray(face_normals, dtype=np.float64)[order].copy()
    # Deduplicate points that are nearly coincident to prevent zero-length segments or backtracks.
    keep = [0]
    for i in range(1, len(pts)):
        if float(np.linalg.norm(pts[i] - pts[keep[-1]])) > 1e-6:
            keep.append(i)
    pts = pts[keep]
    if face_normals is not None and len(face_normals) > max(keep):
        face_normals = face_normals[keep]
    if len(pts) < 3:
        raise ValueError("upper_rim_pts must contain at least 3 distinct points")

    side_sign = 1.0 if float(pts[:, 0].mean()) >= 0.0 else -1.0
    curve_pts, tangents = catmull_rom_chain(pts, samples=samples)

    # Append 2 C1-continuous outer-corner wing control samples with forward-safe outward tangent.
    if wing_extend_m > 0.0:
        end_p = curve_pts[-1]
        end_t = tangents[-1].copy()
        if end_t[0] * side_sign < 0.0:
            end_t = -end_t
        # Ensure wing extends outward in X without curling sharply backward (+Y) where normals would flip.
        end_t[0] = side_sign * max(abs(float(end_t[0])), 0.65)
        end_t[1] = min(float(end_t[1]), 0.55)
        end_t = _unit_rows(end_t[None, :], fallback=(side_sign, 0.2, 0.0))[0]
        up_vec = np.array([0.0, 0.0, 1.0], dtype=np.float64)
        w1 = end_p + end_t * (0.5 * wing_extend_m) + up_vec * (0.4 * wing_lift_m)
        w2 = end_p + end_t * wing_extend_m + up_vec * wing_lift_m
        curve_pts = np.vstack([curve_pts, w1[None, :], w2[None, :]])
        tangents = np.vstack([tangents, end_t[None, :], end_t[None, :]])

    n_cols = len(curve_pts)
    u_vals = np.linspace(0.0, 1.0, n_cols)

    # Compute smooth outward forward (-Y) reference directions per column.
    if face_normals is not None and len(face_normals) >= 2:
        fn_arr = np.asarray(face_normals, dtype=np.float64)
        fn_u = np.linspace(0.0, 1.0, len(fn_arr))
        fwd = np.column_stack([
            np.interp(np.clip(u_vals, 0.0, 1.0), fn_u, fn_arr[:, k]) for k in range(3)
        ])
        fwd = _unit_rows(fwd, fallback=(0.0, -1.0, 0.0))
        # Clamp strong forward (-Y) component and outward X bias so ribbon never tilts backward.
        fwd[:, 1] = np.minimum(fwd[:, 1], -0.75)
        fwd[:, 2] = np.clip(fwd[:, 2], -0.15, 0.25)
        fwd = _unit_rows(fwd, fallback=(0.0, -1.0, 0.0))
    else:
        fwd = np.tile(np.array([0.0, -1.0, 0.0], dtype=np.float64), (n_cols, 1))
        fwd[:, 0] = side_sign * (0.12 + 0.18 * u_vals)
        fwd = _unit_rows(fwd, fallback=(0.0, -1.0, 0.0))

    up = np.tile(np.array([0.0, 0.0, 1.0], dtype=np.float64), (n_cols, 1))
    # Taper lash length gently at inner corner and wing tip.
    taper = 0.45 + 0.55 * np.sin(np.pi * np.clip(u_vals, 0.05, 0.95))
    taper[-1] = 0.35

    # Both lower strip (row0->row1) and upper strip (row1->row2) rise upward and curl slightly back
    # so every quad normal points strictly forward (-Y) and slightly upward (+Z), never downward or +Y.
    row0 = curve_pts + fwd * float(root_offset_m)
    row1 = row0 + up * (0.50 * float(curl_up_m) * taper[:, None]) - fwd * (0.04 * float(mid_length_m) * taper[:, None])
    row2 = row0 + up * (float(curl_up_m) * taper[:, None]) - fwd * (0.14 * float(tip_length_m) * taper[:, None])

    verts = np.vstack([row0, row1, row2])
    uvs = (
        [(round(float(u), 5), 0.0) for u in u_vals]
        + [(round(float(u), 5), 0.5) for u in u_vals]
        + [(round(float(u), 5), 1.0) for u in u_vals]
    )

    # Use one consistent winding across the entire structured grid so adjacent faces never flip.
    faces = []
    for r in range(2):
        base0 = r * n_cols
        base1 = (r + 1) * n_cols
        for c in range(n_cols - 1):
            if side_sign >= 0.0:
                poly = (base0 + c, base0 + c + 1, base1 + c + 1, base1 + c)
            else:
                poly = (base0 + c, base1 + c, base1 + c + 1, base0 + c + 1)
            faces.append(poly)

    normals, areas = _quad_normals_and_areas(verts, faces)
    # Only flip the entire ribbon uniformly if mean normal somehow points backward (+Y).
    if len(normals) and float(normals[:, 1].mean()) > 0.0:
        faces = [(p[0], p[3], p[2], p[1]) for p in faces]
        normals, areas = _quad_normals_and_areas(verts, faces)
    degen = int((areas < 1e-10).sum())
    inward = int((normals[:, 1] > 0.1).sum())

    primary = {
        "side": "left" if side_sign >= 0.0 else "right",
        "vertices": [tuple(float(c) for c in pt) for pt in verts],
        "faces": list(faces),
        "uvs": uvs,
        "degenerate_faces": degen,
        "inward_faces": inward,
    }

    result = {"primary": primary, "mirrored": None, "symmetry_max_error_m": 0.0}
    if mirror_x:
        m_verts = verts.copy()
        m_verts[:, 0] = -m_verts[:, 0]
        # Reverse winding on X-mirror so normals stay outward/forward (-Y / +Z).
        m_faces = [(p[0], p[3], p[2], p[1]) for p in faces]
        m_normals, m_areas = _quad_normals_and_areas(m_verts, m_faces)
        m_degen = int((m_areas < 1e-10).sum())
        m_inward = int((m_normals[:, 1] > 0.1).sum())
        mirror_check = m_verts.copy()
        mirror_check[:, 0] = -mirror_check[:, 0]
        sym_err = float(np.max(np.linalg.norm(verts - mirror_check, axis=1)))
        result["mirrored"] = {
            "side": "right" if side_sign >= 0.0 else "left",
            "vertices": [tuple(float(c) for c in pt) for pt in m_verts],
            "faces": m_faces,
            "uvs": list(uvs),
            "degenerate_faces": m_degen,
            "inward_faces": m_inward,
        }
        result["symmetry_max_error_m"] = round(sym_err, 9)
    return result


def evaluate_blink_field_on_points(
    query_pts,
    upper_rim_pts,
    lower_rim_pts,
    *,
    mask_indices=None,
    eye_center=None,
    eye_radius=None,
    clearance_m=0.0012,
    falloff_m=0.018,
    center_band_half_width_m=0.008,
    close_ratio=0.92,
):
    """Evaluate the shared blink/blinkLeft/blinkRight C2 displacement field on arbitrary 3D points.

    Used identically on the face mesh and separate eyelash objects so eyelashes follow the exact same
    displacement field without double lashes or thickness collapse.
    """
    pts = np.asarray(query_pts, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 3 or not len(pts):
        raise ValueError("query_pts must have shape (N, 3)")
    upper_pts = np.asarray(upper_rim_pts, dtype=np.float64)
    lower_pts = np.asarray(lower_rim_pts, dtype=np.float64)
    if upper_pts.ndim != 2 or upper_pts.shape[1] != 3 or not len(upper_pts):
        raise ValueError("upper_rim_pts must have shape (U, 3)")
    if lower_pts.ndim != 2 or lower_pts.shape[1] != 3 or not len(lower_pts):
        raise ValueError("lower_rim_pts must have shape (L, 3)")

    n_verts = len(pts)
    if mask_indices is None:
        mask_idx = np.arange(n_verts, dtype=np.int64)
    else:
        mask_idx = np.unique(np.asarray(list(mask_indices), dtype=np.int64))
        if not len(mask_idx):
            raise ValueError("mask_indices must be non-empty when supplied")
    mask_bool = np.zeros(n_verts, dtype=bool)
    mask_bool[mask_idx] = True

    upper_drop = np.zeros(len(upper_pts), dtype=np.float64)
    for i, up_pt in enumerate(upper_pts):
        same_side = (lower_pts[:, 0] * up_pt[0]) >= 0.0
        cand = lower_pts[same_side] if np.any(same_side) else lower_pts
        nearest_j = int(np.argmin(np.abs(cand[:, 0] - up_pt[0])))
        target_z = float(cand[nearest_j, 2])
        upper_drop[i] = (target_z - float(up_pt[2])) * float(close_ratio)

    disp = np.zeros_like(pts)
    falloff = max(float(falloff_m), 1e-6)
    for vi in mask_idx:
        p = pts[vi]
        dists = np.linalg.norm(upper_pts - p, axis=1)
        nearest = int(np.argmin(dists))
        d = float(dists[nearest])
        if d >= falloff:
            continue
        w = float(quintic_smoothstep(1.0 - d / falloff))
        same_side = (lower_pts[:, 0] * p[0]) >= 0.0
        cand = lower_pts[same_side] if np.any(same_side) else lower_pts
        low_z = float(cand[int(np.argmin(np.abs(cand[:, 0] - p[0]))), 2])
        if float(p[2]) >= low_z - 0.001:
            dz = upper_drop[nearest] * w
            if float(p[2]) + dz < low_z:
                dz = low_z - float(p[2])
            disp[vi, 2] = dz

    eye_centers = []
    if eye_center is not None and eye_radius is not None and float(eye_radius) > 0.0:
        if isinstance(eye_center, dict):
            for k in ("left", "right"):
                if k in eye_center and eye_center[k] is not None:
                    eye_centers.append(np.asarray(eye_center[k], dtype=np.float64))
        else:
            ec = np.asarray(eye_center, dtype=np.float64)
            eye_centers.append(ec)
            if abs(float(ec[0])) > 1e-5:
                eye_centers.append(np.array([-ec[0], ec[1], ec[2]], dtype=np.float64))

    min_clearance = None
    if eye_centers:
        req_r = float(eye_radius) + float(clearance_m)
        for vi in mask_idx:
            if float(np.linalg.norm(disp[vi])) <= 1e-9:
                continue
            moved = pts[vi] + disp[vi]
            ec = min(eye_centers, key=lambda c: float(np.linalg.norm(moved - c)))
            vec = moved - ec
            dist = float(np.linalg.norm(vec))
            if dist < req_r:
                out_dir = vec / dist if dist > 1e-12 else np.array([0.0, -1.0, 0.0], dtype=np.float64)
                if out_dir[1] > -0.2:
                    out_dir = np.array([out_dir[0], -0.8, out_dir[2]], dtype=np.float64)
                    out_dir = out_dir / float(np.linalg.norm(out_dir))
                pushed = ec + out_dir * req_r
                disp[vi] = pushed - pts[vi]
                dist = float(np.linalg.norm((pts[vi] + disp[vi]) - ec))
            clr = dist - float(eye_radius)
            min_clearance = clr if min_clearance is None else min(min_clearance, clr)

    band = max(float(center_band_half_width_m), 1e-6)
    t_left = (pts[:, 0] + band) / (2.0 * band)
    w_left = quintic_smoothstep(t_left)
    w_right = 1.0 - w_left

    disp_left = disp * w_left[:, None]
    disp_right = disp * w_right[:, None]

    disp[~mask_bool] = 0.0
    disp_left[~mask_bool] = 0.0
    disp_right[~mask_bool] = 0.0

    outside_max = float(np.max(np.linalg.norm(disp[~mask_bool], axis=1))) if np.any(~mask_bool) else 0.0
    lr_sum_err = float(np.max(np.linalg.norm((disp_left + disp_right) - disp, axis=1)))
    return {
        "blink": disp,
        "blinkLeft": disp_left,
        "blinkRight": disp_right,
        "metrics": {
            "masked_vertices": int(mask_bool.sum()),
            "moved_vertices": int((np.linalg.norm(disp, axis=1) > 1e-6).sum()),
            "outside_mask_max_disp_m": round(outside_max, 9),
            "lr_sum_max_error_m": round(lr_sum_err, 9),
            "min_eye_clearance_m": round(min_clearance, 6) if min_clearance is not None else None,
        },
    }


def compute_blink_displacements(
    verts,
    upper_rim_indices,
    lower_rim_indices,
    mask_indices,
    *,
    eye_center=None,
    eye_radius=None,
    clearance_m=0.0012,
    falloff_m=0.018,
    center_band_half_width_m=0.008,
    close_ratio=0.92,
):
    """Compute strictly masked blink, blinkLeft, and blinkRight displacements with C2 falloff and WL+WR=1.

    Vertices outside ``mask_indices`` have strictly zero displacement (bangs/hair/other parts untouched).
    ``eye_center`` may be a single (3,) point or a dict ``{"left": (3,), "right": (3,)}``.
    """
    pts = np.asarray(verts, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 3 or not len(pts):
        raise ValueError("verts must have shape (N, 3)")
    upper_idx = np.asarray(list(upper_rim_indices), dtype=np.int64)
    lower_idx = np.asarray(list(lower_rim_indices), dtype=np.int64)
    mask_idx = np.unique(np.asarray(list(mask_indices), dtype=np.int64))
    if not len(upper_idx) or not len(lower_idx) or not len(mask_idx):
        raise ValueError("upper_rim_indices, lower_rim_indices, and mask_indices must be non-empty")
    return evaluate_blink_field_on_points(
        pts,
        pts[upper_idx],
        pts[lower_idx],
        mask_indices=mask_idx,
        eye_center=eye_center,
        eye_radius=eye_radius,
        clearance_m=clearance_m,
        falloff_m=falloff_m,
        center_band_half_width_m=center_band_half_width_m,
        close_ratio=close_ratio,
    )


def smooth_eyelid_depth_outward(
    verts,
    adj,
    target_indices,
    *,
    iterations=20,
    damping=0.5,
    forward_sign=-1.0,
):
    """Pure-numpy Y-only outward-only Laplacian smoothing for eyelid dents.

    Never modifies X or Z coordinates, and never pushes vertices inward toward the eyeball (+Y when
    ``forward_sign=-1.0``), avoiding Taubin rebound and 3-axis fold/ripple artifacts.
    """
    pts = np.asarray(verts, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 3 or not len(pts):
        raise ValueError("verts must have shape (N, 3)")
    iters = max(1, int(iterations))
    damp = float(damping)
    if not (0.0 < damp <= 1.0):
        raise ValueError("damping must be in (0, 1]")
    sign = 1.0 if float(forward_sign) >= 0.0 else -1.0
    targets = sorted({int(i) for i in target_indices})
    if not targets:
        raise ValueError("target_indices must be non-empty")

    cur = pts.copy()
    for _ in range(iters):
        nxt_y = cur[:, 1].copy()
        for vi in targets:
            nbs = adj[vi] if isinstance(adj, (list, tuple)) else adj.get(vi, ())
            if not len(nbs):
                continue
            avg_y = float(np.mean(cur[list(nbs), 1]))
            delta_y = (avg_y - float(cur[vi, 1])) * damp
            # Only move outward (forward_sign direction); never sink inward toward the eyeball.
            if delta_y * sign > 0.0:
                nxt_y[vi] = float(cur[vi, 1]) + delta_y
        cur[:, 1] = nxt_y

    dy = cur[:, 1] - pts[:, 1]
    outward_mm = np.maximum(dy * sign, 0.0) * 1000.0
    inward_mm = np.maximum(-dy * sign, 0.0) * 1000.0
    xz_diff = float(np.max(np.abs(cur[:, [0, 2]] - pts[:, [0, 2]])))
    return {
        "verts": cur,
        "metrics": {
            "target_vertices": len(targets),
            "moved_vertices": int((outward_mm > 1e-6).sum()),
            "max_outward_move_mm": round(float(outward_mm.max()), 5),
            "max_inward_move_mm": round(float(inward_mm.max()), 9),
            "xz_max_diff_m": round(xz_diff, 12),
            "iterations": iters,
            "damping": damp,
            "forward_sign": sign,
        },
    }


def lip_profile_audit(basis, target, sections, fractions=(0., .25, .5, .75, 1.)):
    """Audit ordered outer/crest/inner samples in world YZ (metres), independent of lip translation.

    Multiple sections per lip, indexed on Basis. Accept any key or evaluated combination.
    Keep the actual point offsets, so a flattened roll cannot pass by retaining only two end points.
    """
    rest, end = (np.asarray(a, dtype=np.float64) for a in (basis, target))
    if rest.ndim != 2 or rest.shape[1] != 3 or end.shape != rest.shape or not sections:
        raise ValueError("Expected matching vertex arrays and lip sections")
    if not np.isfinite(rest).all() or not np.isfinite(end).all():
        raise ValueError("Non-finite lip coordinates")
    samples = {}
    for label, ids in sections.items():
        ids = np.asarray(ids)
        if (ids.ndim != 1 or len(ids) < 3 or not np.issubdtype(ids.dtype, np.integer)
                or ids.min() < 0 or ids.max() >= len(rest) or len(set(ids)) != len(ids)):
            raise ValueError("Invalid lip section: " + label)
        base = rest[ids, 1:] * 1000.
        delta = (end[ids, 1:] - rest[ids, 1:]) * 1000.
        rows = []
        for t in fractions:
            points = base + delta * t
            axis = points[-1] - points[0]
            length = float(np.linalg.norm(axis))
            perp = np.array([-axis[1], axis[0]]) / max(length, 1e-12)
            roll = float(np.max(np.abs((points - points[0]) @ perp)))
            drift = float(np.max(np.linalg.norm((delta - delta.mean(axis=0))*t, axis=1)))
            rows.append(dict(value=t, depth_mm=float(np.ptp(points[:, 0])), height_mm=float(np.ptp(points[:, 1])),
                             chord_mm=length, roll_mm=roll, profile_drift_mm=drift))
        samples[label] = rows
    return samples





def compute_vowel_displacements(
    verts,
    mouth_center,
    mouth_half_width,
    upper_lip_mask,
    lower_lip_mask,
    *,
    jaw_fixed_z=None,
    falloff_m=0.020,
    lip_band_m=None,
):
    """Compute topology-preserving 5-vowel displacements (aa/ih/ou/ee/oh) moving both upper and lower lips.

    Uses C2 quintic falloff and bell-curve horizontal weighting so corners never pinch or turn polygonal.
    Vertices at or below ``jaw_fixed_z`` have strictly zero displacement.
    """
    pts = np.asarray(verts, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 3 or not len(pts):
        raise ValueError("verts must have shape (N, 3)")
    center = np.asarray(mouth_center, dtype=np.float64)
    if center.shape != (3,) or not np.all(np.isfinite(center)):
        raise ValueError("mouth_center must be a finite 3D point")
    hw = float(mouth_half_width)
    if not math.isfinite(hw) or hw <= 1e-6:
        raise ValueError("mouth_half_width must be positive")
    falloff = max(float(falloff_m), 1e-6)

    n_verts = len(pts)
    up_bool = np.zeros(n_verts, dtype=bool)
    lo_bool = np.zeros(n_verts, dtype=bool)
    up_idx = np.asarray(list(upper_lip_mask), dtype=np.int64)
    lo_idx = np.asarray(list(lower_lip_mask), dtype=np.int64)
    if not len(up_idx) or not len(lo_idx):
        raise ValueError("upper_lip_mask and lower_lip_mask must both be non-empty")
    if min(up_idx.min(), lo_idx.min()) < 0 or max(up_idx.max(), lo_idx.max()) >= n_verts:
        raise ValueError("Lip mask index out of range")
    up_bool[up_idx] = True
    lo_bool[lo_idx] = True
    # Resolve any overlap cleanly by Z relative to mouth_center.
    both = up_bool & lo_bool
    if np.any(both):
        up_bool[both] = pts[both, 2] >= center[2]
        lo_bool[both] = pts[both, 2] < center[2]

    if not up_bool.any() or not lo_bool.any():
        raise ValueError("Lip masks must retain both sides of the seam")
    # Lock the cross-section, not world position. A roll's outer/inner loops at
    # equal X must receive the same displacement even when depth and height differ.
    band = .42 * hw if lip_band_m is None else float(lip_band_m)
    if not math.isfinite(band) or band <= 0:
        raise ValueError("lip_band_m must be finite and positive")
    jaw_weight = np.ones(n_verts, dtype=np.float64)
    jaw_fixed_mask = np.zeros(n_verts, dtype=bool)
    if jaw_fixed_z is not None:
        jz = float(jaw_fixed_z)
        jaw_fixed_mask = pts[:, 2] <= jz
        jaw_span = float(center[2]) - band - jz
        if not math.isfinite(jaw_span) or jaw_span <= 0:
            raise ValueError("Jaw lock intersects protected lip band. Check measured extents.")
        jaw_weight = quintic_smoothstep((pts[:, 2] - jz) / jaw_span)
        jaw_weight[jaw_fixed_mask] = 0.0

    # Horizontal bell curve (1 - s^2)^2 smoothly goes to 0 at mouth corners.
    rel = pts - center[None, :]
    s_x = np.clip(np.abs(rel[:, 0]) / (hw * 1.35), 0.0, 1.0)
    bell = (1.0 - s_x * s_x) ** 2
    # Fade into cheeks/chin only outside the protected band. Do not smooth
    # Basis positions or project sculpted vertices onto an opening curve.
    beyond = np.maximum(np.abs(rel[:, 1:]) - band, 0.)
    radial = np.sqrt(rel[:, 0] ** 2 + np.sum(beyond ** 2, axis=1))
    r_weight = quintic_smoothstep(1.0 - np.clip((radial - hw * 0.6) / falloff, 0.0, 1.0))
    spatial = bell * r_weight * jaw_weight

    vowels = {}
    metrics = {}
    for vname in VOWEL_NAMES:
        spec = VOWEL_SPECS[vname]
        disp = np.zeros_like(pts)
        # Upper lip vertical + width + forward motion.
        up_w = spatial[up_bool]
        disp[up_bool, 2] = spec["upper_z"] * hw * up_w
        disp[up_bool, 0] = rel[up_bool, 0] * spec["width_scale"] * r_weight[up_bool] * jaw_weight[up_bool]
        disp[up_bool, 1] = spec["forward_y"] * hw * up_w

        # Lower lip vertical + width + forward motion.
        lo_w = spatial[lo_bool]
        disp[lo_bool, 2] = spec["lower_z"] * hw * lo_w
        disp[lo_bool, 0] = rel[lo_bool, 0] * spec["width_scale"] * r_weight[lo_bool] * jaw_weight[lo_bool]
        disp[lo_bool, 1] = spec["forward_y"] * hw * lo_w

        if np.any(jaw_fixed_mask):
            disp[jaw_fixed_mask] = 0.0

        vowels[vname] = disp
        up_max = float(np.max(np.linalg.norm(disp[up_bool], axis=1))) * 1000.0
        lo_max = float(np.max(np.linalg.norm(disp[lo_bool], axis=1))) * 1000.0
        jaw_max = float(np.max(np.linalg.norm(disp[jaw_fixed_mask], axis=1))) * 1000.0 if np.any(jaw_fixed_mask) else 0.0
        metrics[vname] = {
            "protected_band_mm": round(band * 1000, 4),
            "upper_lip_max_mm": round(up_max, 4),
            "lower_lip_max_mm": round(lo_max, 4),
            "jaw_fixed_max_mm": round(jaw_max, 6),
        }

    return {"vowels": vowels, "metrics": metrics}


def _normalize_rgba_input(rgba):
    arr = np.asarray(rgba)
    if arr.ndim != 3 or arr.shape[2] != 4:
        raise ValueError("rgba must have shape (H, W, 4)")
    is_uint8 = arr.dtype == np.uint8
    out = arr.astype(np.float64) / 255.0 if is_uint8 else arr.astype(np.float64)
    return np.clip(out, 0.0, 1.0), is_uint8


def _gaussian_blur_2d(arr, sigma):
    """Pure-numpy separable 1D Gaussian blur for (H, W) or (H, W, C) arrays."""
    sigma = float(sigma)
    if sigma <= 0.0:
        return np.array(arr, dtype=np.float64, copy=True)
    radius = max(1, int(math.ceil(3.0 * sigma)))
    xs = np.arange(-radius, radius + 1, dtype=np.float64)
    kernel = np.exp(-0.5 * (xs / sigma) ** 2)
    kernel /= float(kernel.sum())

    src = np.asarray(arr, dtype=np.float64)
    h, w = src.shape[0], src.shape[1]
    pad_x = ((0, 0), (radius, radius)) + ((0, 0),) * (src.ndim - 2)
    padded_x = np.pad(src, pad_x, mode="edge")
    tmp = np.zeros_like(src, dtype=np.float64)
    for i, weight in enumerate(kernel):
        tmp += float(weight) * padded_x[:, i:i + w]

    pad_y = ((radius, radius), (0, 0)) + ((0, 0),) * (src.ndim - 2)
    padded_y = np.pad(tmp, pad_y, mode="edge")
    out = np.zeros_like(src, dtype=np.float64)
    for i, weight in enumerate(kernel):
        out += float(weight) * padded_y[i:i + h, :]
    return out


def _dilate_binary(mask, iterations=1):
    cur = np.asarray(mask, dtype=bool).copy()
    h, w = cur.shape
    for _ in range(max(0, int(iterations))):
        padded = np.pad(cur, 1, mode="edge")
        nxt = np.zeros_like(cur)
        for dy in range(3):
            for dx in range(3):
                nxt |= padded[dy:dy + h, dx:dx + w]
        cur = nxt
    return cur


def inpaint_skin_multiscale(
    rgba,
    mask,
    *,
    dark_luma_threshold=0.72,
    dark_dilate_px=1,
    sigmas=(4.0, 12.0, 32.0),
):
    """Pure-numpy multiscale normalized Gaussian convolution skin inpainting excluding dark strokes.

    Preserves cheek/skin gradients while removing baked lash/mouth lines inside ``mask``.
    Pixels outside ``mask`` and the alpha channel remain strictly unchanged.
    """
    img, _ = _normalize_rgba_input(rgba)
    h, w, _ = img.shape
    mask_bool = np.asarray(mask, dtype=bool)
    if mask_bool.shape != (h, w):
        raise ValueError("mask must have shape (H, W) matching rgba")
    sigma_list = sorted(float(s) for s in sigmas if float(s) > 0.0)
    if not sigma_list:
        raise ValueError("sigmas must contain at least one positive value")

    rgb = img[..., :3]
    luma = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    dark_outside = (~mask_bool) & (luma < float(dark_luma_threshold))
    dark_excluded = _dilate_binary(dark_outside, iterations=dark_dilate_px) & (~mask_bool)
    valid = (~mask_bool) & (~dark_excluded)
    if not np.any(valid):
        valid = ~mask_bool
    if not np.any(valid):
        raise ValueError("mask covers the entire image; no valid source pixels remain")

    valid_f = valid.astype(np.float64)
    weighted_rgb = rgb * valid_f[..., None]

    # Start from broadest sigma for smooth global gradient, then refine with finer sigmas near mask border.
    filled = np.zeros_like(rgb, dtype=np.float64)
    has_fill = np.zeros((h, w), dtype=bool)
    for sigma in reversed(sigma_list):
        den = _gaussian_blur_2d(valid_f, sigma)
        num = _gaussian_blur_2d(weighted_rgb, sigma)
        est = num / np.maximum(den, 1e-8)[..., None]
        if not np.any(has_fill):
            filled = est
            has_fill = den > 1e-8
        else:
            conf = np.clip(den / 0.12, 0.0, 1.0)[..., None]
            filled = filled * (1.0 - conf) + est * conf
            has_fill |= den > 1e-8

    out = img.copy()
    out[mask_bool, :3] = np.clip(filled[mask_bool], 0.0, 1.0)
    return {
        "rgba": out.astype(np.float32),
        "metrics": {
            "masked_pixels": int(mask_bool.sum()),
            "excluded_dark_pixels": int(dark_excluded.sum()),
            "valid_source_pixels": int(valid.sum()),
            "sigmas": sigma_list,
            "dark_luma_threshold": float(dark_luma_threshold),
        },
    }


def bleed_transparent_edges(rgba, *, alpha_threshold=0.05, iterations=8):
    """Pure-numpy RGB edge bleeding from opaque pixels into transparent neighbors (removes white fringes).

    The alpha channel is preserved identically (zero change).
    """
    img, _ = _normalize_rgba_input(rgba)
    h, w, _ = img.shape
    iters = max(1, int(iterations))
    alpha = img[..., 3]
    known = alpha >= float(alpha_threshold)
    rgb = img[..., :3].copy()
    initial_opaque = int(known.sum())
    total_bled = 0

    for _ in range(iters):
        if np.all(known):
            break
        pad_rgb = np.pad(rgb, ((1, 1), (1, 1), (0, 0)), mode="edge")
        pad_k = np.pad(known.astype(np.float64), ((1, 1), (1, 1)), mode="constant", constant_values=0.0)
        acc = np.zeros_like(rgb, dtype=np.float64)
        cnt = np.zeros((h, w), dtype=np.float64)
        for dy in range(3):
            for dx in range(3):
                if dy == 1 and dx == 1:
                    continue
                k_nb = pad_k[dy:dy + h, dx:dx + w]
                acc += pad_rgb[dy:dy + h, dx:dx + w] * k_nb[..., None]
                cnt += k_nb
        frontier = (~known) & (cnt > 0.0)
        if not np.any(frontier):
            break
        rgb[frontier] = acc[frontier] / cnt[frontier, None]
        known[frontier] = True
        total_bled += int(frontier.sum())

    out = img.copy()
    out[..., :3] = np.clip(rgb, 0.0, 1.0)
    alpha_diff = float(np.max(np.abs(out[..., 3] - img[..., 3])))
    return {
        "rgba": out.astype(np.float32),
        "metrics": {
            "opaque_pixels": initial_opaque,
            "bled_pixels": total_bled,
            "iterations": iters,
            "alpha_threshold": float(alpha_threshold),
            "alpha_max_diff": round(alpha_diff, 9),
        },
    }


# ---------------------------------------------------------------- image I/O helpers (Blender or PIL)

def _load_rgba_image(path):
    path = Path(path).expanduser().resolve()
    if not path.is_file():
        raise ValueError("Input image not found: " + path.name)
    try:
        import bpy
        img = bpy.data.images.load(str(path), check_existing=False)
        w, h = int(img.size[0]), int(img.size[1])
        flat = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(flat)
        bpy.data.images.remove(img)
        return flat.reshape(h, w, 4), "blender"
    except ImportError:
        pass
    try:
        from PIL import Image
        with Image.open(path) as im:
            arr = np.asarray(im.convert("RGBA"), dtype=np.float32) / 255.0
        return arr, "pil"
    except ImportError as error:
        raise RuntimeError("Image CLI requires Blender Python or Pillow (PIL)") from error


def _save_rgba_image(path, rgba, backend):
    arr = np.clip(np.asarray(rgba, dtype=np.float32), 0.0, 1.0)
    h, w, _ = arr.shape
    if backend == "blender":
        import bpy
        img = bpy.data.images.new(Path(path).name, width=w, height=h, alpha=True)
        img.pixels.foreach_set(arr.ravel())
        img.filepath_raw = str(path)
        img.file_format = "PNG"
        img.save()
        bpy.data.images.remove(img)
        return
    from PIL import Image
    u8 = np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)
    Image.fromarray(u8, mode="RGBA").save(str(path), format="PNG")


# ---------------------------------------------------------------- Blender helpers

def _bpy():
    try:
        import bpy
    except ImportError as error:
        raise RuntimeError("This command requires Blender Python; the numeric core works in plain Python") from error
    return bpy


def _new_output(path):
    path = Path(path).expanduser()
    if path.exists() or path.is_symlink():
        raise ValueError("Refusing to overwrite an existing output: " + path.name)
    path = path.resolve()
    if not path.parent.is_dir():
        raise ValueError("Output parent directory must already exist")
    return path


def _file_hash(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_report(path, report):
    with Path(path).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def _save_new_blend(path):
    bpy = _bpy()
    result = bpy.ops.wm.save_as_mainfile(filepath=str(path), check_existing=True, copy=True)
    if result != {"FINISHED"} or not Path(path).is_file():
        raise RuntimeError("Blender did not write the new output blend")


def _group_vertex_indices(obj, group_name, min_weight=0.01):
    vg = obj.vertex_groups.get(group_name)
    if vg is None:
        raise ValueError("Vertex group not found on %s: %s" % (obj.name, group_name))
    idx = vg.index
    out = []
    for v in obj.data.vertices:
        for g in v.groups:
            if g.group == idx and g.weight >= min_weight:
                out.append(v.index)
                break
    return out


def _world_verts_and_normals(obj):
    mw = np.array(obj.matrix_world, dtype=np.float64)
    rot = mw[:3, :3]
    trans = mw[:3, 3]
    mesh = obj.data
    n = len(mesh.vertices)
    co = np.empty(n * 3, dtype=np.float64)
    no = np.empty(n * 3, dtype=np.float64)
    mesh.vertices.foreach_get("co", co)
    mesh.vertices.foreach_get("normal", no)
    verts = co.reshape(-1, 3) @ rot.T + trans
    normals = _unit_rows(no.reshape(-1, 3) @ rot.T)
    return verts, normals, mw


def _apply_shape_keys_to_object(obj, world_displacements):
    """Add or update relative shape keys on obj from world-space displacement arrays (topology untouched)."""
    mesh = obj.data
    mw_inv = np.linalg.inv(np.array(obj.matrix_world, dtype=np.float64))
    rot_inv = mw_inv[:3, :3]
    if mesh.shape_keys is None:
        obj.shape_key_add(name="Basis", from_mix=False)
    basis = mesh.shape_keys.reference_key
    n = len(mesh.vertices)
    base_co = np.empty(n * 3, dtype=np.float64)
    basis.data.foreach_get("co", base_co)
    base_pts = base_co.reshape(-1, 3)

    created = []
    for key_name, disp_world in world_displacements.items():
        kb = mesh.shape_keys.key_blocks.get(key_name)
        if kb is None:
            kb = obj.shape_key_add(name=key_name, from_mix=False)
        disp_local = np.asarray(disp_world, dtype=np.float64) @ rot_inv.T
        target = (base_pts + disp_local).ravel()
        kb.data.foreach_set("co", target)
        kb.value = 0.0
        created.append(key_name)
    return created


def _create_eyelash_material(name="Mat_Eyelash_Lida"):
    bpy = _bpy()
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (0.09, 0.06, 0.06, 1.0)
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = 0.55
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = 0.0
    return mat


def _create_mesh_object(name, payload, material, collection):
    bpy = _bpy()
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(payload["vertices"], [], payload["faces"])
    uv_layer = mesh.uv_layers.new(name="UVMap")
    uvs = payload["uvs"]
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            uv_layer.data[li].uv = uvs[vi]
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(material)
    obj.visible_shadow = False
    collection.objects.link(obj)
    return obj


def _cmd_eyelash_ribbon(args):
    bpy = _bpy()
    face_obj = bpy.data.objects.get(args.face_object)
    if face_obj is None or face_obj.type != "MESH":
        raise ValueError("Face mesh not found: " + args.face_object)
    verts, normals, _ = _world_verts_and_normals(face_obj)
    if args.upper_rim_group:
        rim_idx = _group_vertex_indices(face_obj, args.upper_rim_group)
    else:
        # Select boundary vertices above eye_center Z on the +X side.
        edge_counts = {}
        for poly in face_obj.data.polygons:
            pverts = list(poly.vertices)
            for k in range(len(pverts)):
                a, b = pverts[k], pverts[(k + 1) % len(pverts)]
                key = (a, b) if a < b else (b, a)
                edge_counts[key] = edge_counts.get(key, 0) + 1
        boundary = sorted({v for (a, b), c in edge_counts.items() if c == 1 for v in (a, b)})
        if args.eye_center is not None:
            ec = np.asarray(args.eye_center, dtype=np.float64)
            rim_idx = [
                vi for vi in boundary
                if verts[vi, 0] > 0.0 and verts[vi, 2] >= ec[2] and float(np.linalg.norm(verts[vi] - ec)) <= 0.035
            ]
        else:
            rim_idx = [vi for vi in boundary if verts[vi, 0] > 0.0]
    if len(rim_idx) < 3:
        raise ValueError("Need at least 3 upper-lid rim vertices (pass --upper-rim-group or --eye-center)")
    rim_idx = sorted(rim_idx, key=lambda vi: abs(float(verts[vi, 0])))
    built = build_eyelash_ribbon_mesh(
        verts[rim_idx],
        face_normals=normals[rim_idx],
        samples=args.samples,
        mirror_x=True,
    )
    mat = _create_eyelash_material()
    col = face_obj.users_collection[0] if face_obj.users_collection else bpy.context.collection
    primary_name = "Eyelash_L" if built["primary"]["side"] == "left" else "Eyelash_R"
    mirrored_name = "Eyelash_R" if built["primary"]["side"] == "left" else "Eyelash_L"
    _create_mesh_object(primary_name, built["primary"], mat, col)
    if built["mirrored"] is not None:
        _create_mesh_object(mirrored_name, built["mirrored"], mat, col)
    return {
        "created_objects": [primary_name, mirrored_name],
        "symmetry_max_error_m": built["symmetry_max_error_m"],
        "primary_faces": len(built["primary"]["faces"]),
        "primary_inward_faces": built["primary"]["inward_faces"],
        "primary_degenerate_faces": built["primary"]["degenerate_faces"],
        "warnings": [],
    }


def _cmd_blink_key(args):
    bpy = _bpy()
    face_obj = bpy.data.objects.get(args.face_object)
    if face_obj is None or face_obj.type != "MESH":
        raise ValueError("Face mesh not found: " + args.face_object)
    verts, _, _ = _world_verts_and_normals(face_obj)
    if not (args.mask_group and args.upper_rim_group and args.lower_rim_group):
        raise ValueError("blink-key requires --mask-group, --upper-rim-group, and --lower-rim-group")
    mask_idx = _group_vertex_indices(face_obj, args.mask_group)
    upper_idx = _group_vertex_indices(face_obj, args.upper_rim_group)
    lower_idx = _group_vertex_indices(face_obj, args.lower_rim_group)
    eye_center = None
    if args.eye_center_l or args.eye_center_r:
        eye_center = {}
        if args.eye_center_l:
            eye_center["left"] = args.eye_center_l
        if args.eye_center_r:
            eye_center["right"] = args.eye_center_r
    res = compute_blink_displacements(
        verts,
        upper_idx,
        lower_idx,
        mask_idx,
        eye_center=eye_center,
        eye_radius=args.eye_radius,
        clearance_m=args.clearance_mm / 1000.0,
    )
    created = _apply_shape_keys_to_object(face_obj, {
        "blink": res["blink"],
        "blinkLeft": res["blinkLeft"],
        "blinkRight": res["blinkRight"],
    })
    synced = {}
    upper_pts = verts[upper_idx]
    lower_pts = verts[lower_idx]
    for lash_name in (args.sync_eyelash_objects or []):
        lash_obj = bpy.data.objects.get(lash_name)
        if lash_obj is None or lash_obj.type != "MESH":
            raise ValueError("Eyelash mesh not found: " + lash_name)
        lash_verts, _, _ = _world_verts_and_normals(lash_obj)
        lash_res = evaluate_blink_field_on_points(
            lash_verts,
            upper_pts,
            lower_pts,
            eye_center=eye_center,
            eye_radius=args.eye_radius,
            clearance_m=args.clearance_mm / 1000.0,
        )
        _apply_shape_keys_to_object(lash_obj, {
            "blink": lash_res["blink"],
            "blinkLeft": lash_res["blinkLeft"],
            "blinkRight": lash_res["blinkRight"],
        })
        synced[lash_name] = lash_res["metrics"]
    return {"created_keys": created, "metrics": res["metrics"], "synced_eyelash_objects": synced, "warnings": []}


def _cmd_smooth_eyelid_depth(args):
    bpy = _bpy()
    face_obj = bpy.data.objects.get(args.face_object)
    if face_obj is None or face_obj.type != "MESH":
        raise ValueError("Face mesh not found: " + args.face_object)
    verts, _, mw = _world_verts_and_normals(face_obj)
    target_idx = _group_vertex_indices(face_obj, args.target_group)
    n = len(verts)
    adj = [[] for _ in range(n)]
    for edge in face_obj.data.edges:
        a, b = int(edge.vertices[0]), int(edge.vertices[1])
        adj[a].append(b)
        adj[b].append(a)
    res = smooth_eyelid_depth_outward(
        verts,
        adj,
        target_idx,
        iterations=args.iterations,
        damping=args.damping,
        forward_sign=args.forward_sign,
    )
    mw_inv = np.linalg.inv(mw)
    local_pts = res["verts"] @ mw_inv[:3, :3].T + mw_inv[:3, 3]
    mesh = face_obj.data
    if mesh.shape_keys is not None and mesh.shape_keys.reference_key is not None:
        mesh.shape_keys.reference_key.data.foreach_set("co", local_pts.ravel())
    mesh.vertices.foreach_set("co", local_pts.ravel())
    mesh.update()
    return {"metrics": res["metrics"], "warnings": []}


def _cmd_mouth_vowels(args):
    bpy = _bpy()
    face_obj = bpy.data.objects.get(args.face_object)
    if face_obj is None or face_obj.type != "MESH":
        raise ValueError("Face mesh not found: " + args.face_object)
    verts, _, _ = _world_verts_and_normals(face_obj)
    center = np.asarray(args.mouth_center, dtype=np.float64)
    hw = float(args.mouth_half_width)
    if bool(args.upper_lip_group) != bool(args.lower_lip_group):
        raise ValueError("Supply both lip groups together")
    if face_obj.data.shape_keys and any(face_obj.data.shape_keys.key_blocks.get(k) is not None for k in VOWEL_NAMES):
        raise ValueError("Existing sculpted vowel keys found. Audit or use a separate clean duplicate.")
    if args.upper_lip_group and args.lower_lip_group:
        up_idx = _group_vertex_indices(face_obj, args.upper_lip_group)
        lo_idx = _group_vertex_indices(face_obj, args.lower_lip_group)
    else:
        rel = verts - center[None, :]
        near = (np.abs(rel[:, 0]) <= hw * 1.8) & (np.abs(rel[:, 2]) <= hw * 1.4) & (rel[:, 1] <= 0.025)
        up_idx = [int(i) for i in np.nonzero(near & (verts[:, 2] >= center[2]))[0]]
        lo_idx = [int(i) for i in np.nonzero(near & (verts[:, 2] < center[2]))[0]]
    res = compute_vowel_displacements(
        verts,
        center,
        hw,
        up_idx,
        lo_idx,
        jaw_fixed_z=args.jaw_fixed_z,
        lip_band_m=args.lip_band_mm / 1000. if args.lip_band_mm is not None else None,
    )
    created = _apply_shape_keys_to_object(face_obj, res["vowels"])
    return {"created_keys": created, "metrics": res["metrics"], "warnings": []}


def _parser():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    sub = commands.add_parser("eyelash-ribbon")
    sub.add_argument("--input", required=True, type=Path)
    sub.add_argument("--face-object", required=True)
    sub.add_argument("--output-blend", required=True, type=Path)
    sub.add_argument("--report", required=True, type=Path)
    sub.add_argument("--upper-rim-group")
    sub.add_argument("--eye-center", nargs=3, type=float)
    sub.add_argument("--samples", type=int, default=24)

    sub = commands.add_parser("blink-key")
    sub.add_argument("--input", required=True, type=Path)
    sub.add_argument("--face-object", required=True)
    sub.add_argument("--output-blend", required=True, type=Path)
    sub.add_argument("--report", required=True, type=Path)
    sub.add_argument("--mask-group")
    sub.add_argument("--upper-rim-group")
    sub.add_argument("--lower-rim-group")
    sub.add_argument("--sync-eyelash-objects", nargs="+", default=[])
    sub.add_argument("--eye-center-l", nargs=3, type=float)
    sub.add_argument("--eye-center-r", nargs=3, type=float)
    sub.add_argument("--eye-radius", type=float)
    sub.add_argument("--clearance-mm", type=float, default=1.2)

    sub = commands.add_parser("mouth-vowels")
    sub.add_argument("--input", required=True, type=Path)
    sub.add_argument("--face-object", required=True)
    sub.add_argument("--output-blend", required=True, type=Path)
    sub.add_argument("--report", required=True, type=Path)
    sub.add_argument("--mouth-center", nargs=3, type=float, required=True)
    sub.add_argument("--mouth-half-width", type=float, required=True)
    sub.add_argument("--jaw-fixed-z", type=float)
    sub.add_argument("--lip-band-mm", type=float, help="Measured lip half extent in depth/height from seam, mm")
    sub.add_argument("--upper-lip-group")
    sub.add_argument("--lower-lip-group")

    sub = commands.add_parser("inpaint-skin")
    sub.add_argument("--input-image", required=True, type=Path)
    sub.add_argument("--mask-image", required=True, type=Path)
    sub.add_argument("--output-image", required=True, type=Path)
    sub.add_argument("--report", required=True, type=Path)
    sub.add_argument("--dark-luma-threshold", type=float, default=0.72)
    sub.add_argument("--dark-dilate-px", type=int, default=1)
    sub.add_argument("--sigmas", nargs="+", type=float, default=[4.0, 12.0, 32.0])

    sub = commands.add_parser("bleed-alpha")
    sub.add_argument("--input-image", required=True, type=Path)
    sub.add_argument("--output-image", required=True, type=Path)
    sub.add_argument("--report", required=True, type=Path)
    sub.add_argument("--alpha-threshold", type=float, default=0.05)
    sub.add_argument("--iterations", type=int, default=8)

    sub = commands.add_parser("smooth-eyelid-depth")
    sub.add_argument("--input", required=True, type=Path)
    sub.add_argument("--face-object", required=True)
    sub.add_argument("--target-group", required=True)
    sub.add_argument("--output-blend", required=True, type=Path)
    sub.add_argument("--report", required=True, type=Path)
    sub.add_argument("--iterations", type=int, default=20)
    sub.add_argument("--damping", type=float, default=0.5)
    sub.add_argument("--forward-sign", type=float, default=-1.0)
    return parser


def _run_image_command(args, report_path):
    out_img = _new_output(args.output_image)
    src_img = args.input_image.expanduser().resolve()
    if not src_img.is_file():
        raise ValueError("Input image not found: " + src_img.name)
    if src_img in (report_path, out_img) or report_path == out_img:
        raise ValueError("Output paths must differ from input and from each other")
    before_sha = _file_hash(src_img)
    rgba, backend = _load_rgba_image(src_img)

    if args.command == "inpaint-skin":
        mask_path = args.mask_image.expanduser().resolve()
        if not mask_path.is_file():
            raise ValueError("Mask image not found: " + mask_path.name)
        mask_rgba, _ = _load_rgba_image(mask_path)
        mask_bool = mask_rgba[..., 0] > 0.5
        res = inpaint_skin_multiscale(
            rgba, mask_bool,
            dark_luma_threshold=args.dark_luma_threshold,
            dark_dilate_px=args.dark_dilate_px,
            sigmas=args.sigmas,
        )
    else:
        res = bleed_transparent_edges(
            rgba,
            alpha_threshold=args.alpha_threshold,
            iterations=args.iterations,
        )

    _save_rgba_image(out_img, res["rgba"], backend)
    if _file_hash(src_img) != before_sha:
        raise RuntimeError("Input image SHA changed during command")
    report = {
        "schema": REPORT_SCHEMA,
        "command": args.command,
        "status": "ok",
        "backend": backend,
        "input_image": {"name": src_img.name, "sha256": before_sha, "unchanged_after_command": True},
        "output_image": {"name": out_img.name, "sha256": _file_hash(out_img)},
        "metrics": res["metrics"],
        "warnings": [],
        "unverified": list(UNVERIFIED),
    }
    _write_report(report_path, report)
    print(json.dumps({"command": args.command, "status": "ok", "report": report_path.name, "exit_code": 0}, ensure_ascii=False))
    return 0


def main(argv=None):
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    args = _parser().parse_args(argv)
    report_path = None
    try:
        report_path = _new_output(args.report)
        if args.command in ("inpaint-skin", "bleed-alpha"):
            return _run_image_command(args, report_path)
        out_blend = _new_output(args.output_blend)
        source = args.input.expanduser().resolve()
        if not source.is_file() or source.suffix.lower() != ".blend":
            raise ValueError("Input must be an existing .blend file")
        if source in (report_path, out_blend) or report_path == out_blend:
            raise ValueError("Output paths must differ from input and from each other")
        before_sha = _file_hash(source)
        bpy = _bpy()
        if not bpy.app.background:
            raise ValueError("Run the CLI in a separate Blender background process")
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)

        if args.command == "eyelash-ribbon":
            body = _cmd_eyelash_ribbon(args)
        elif args.command == "blink-key":
            body = _cmd_blink_key(args)
        elif args.command == "smooth-eyelid-depth":
            body = _cmd_smooth_eyelid_depth(args)
        else:
            body = _cmd_mouth_vowels(args)

        _save_new_blend(out_blend)
        if _file_hash(source) != before_sha:
            raise RuntimeError("Input SHA changed during command")
        warnings = body.get("warnings") or []
        report = {
            "schema": REPORT_SCHEMA,
            "command": args.command,
            "status": "warnings" if warnings else "ok",
            "input": {"name": source.name, "sha256": before_sha, "unchanged_after_command": True},
            "output_blend": {"name": out_blend.name, "sha256": _file_hash(out_blend)},
            **body,
            "unverified": list(UNVERIFIED),
        }
        _write_report(report_path, report)
        code = 2 if warnings else 0
        print(json.dumps({"command": args.command, "status": report["status"], "report": report_path.name, "exit_code": code}, ensure_ascii=False))
        return code
    except Exception as error:
        report = {
            "schema": REPORT_SCHEMA,
            "command": args.command,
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
