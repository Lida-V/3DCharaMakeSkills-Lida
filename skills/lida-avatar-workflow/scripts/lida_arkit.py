# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Array-only audits and candidate deltas for separate, rigid eye surfaces."""
import numpy as np


CHANNELS = tuple("""
eyeBlinkLeft eyeLookDownLeft eyeLookInLeft eyeLookOutLeft
eyeLookUpLeft eyeSquintLeft eyeWideLeft eyeBlinkRight
eyeLookDownRight eyeLookInRight eyeLookOutRight eyeLookUpRight
eyeSquintRight eyeWideRight jawForward jawLeft
jawRight jawOpen mouthClose mouthFunnel
mouthPucker mouthLeft mouthRight mouthSmileLeft
mouthSmileRight mouthFrownLeft mouthFrownRight mouthDimpleLeft
mouthDimpleRight mouthStretchLeft mouthStretchRight mouthRollLower
mouthRollUpper mouthShrugLower mouthShrugUpper mouthPressLeft
mouthPressRight mouthLowerDownLeft mouthLowerDownRight mouthUpperUpLeft
mouthUpperUpRight browDownLeft browDownRight browInnerUp
browOuterUpLeft browOuterUpRight cheekPuff cheekSquintLeft
cheekSquintRight noseSneerLeft noseSneerRight tongueOut
""".split())


def _xyz(values):
    v = np.asarray(values, dtype=float)
    if v.ndim != 2 or v.shape[1] != 3 or not len(v) or not np.isfinite(v).all():
        raise ValueError("Expected non-empty finite N x 3 arrays")
    return v


def audit_channels(meshes, epsilon=1e-8):
    """Input {mesh: {name: relative XYZ offsets}}. Count each moving key once."""
    if not np.isfinite(epsilon) or epsilon < 0:
        raise ValueError("Invalid tolerance")
    seen, moving = set(), set()
    for targets in meshes.values():
        for name in targets.keys() & set(CHANNELS):
            seen.add(name)
            if np.abs(_xyz(targets[name])).max() > epsilon:
                moving.add(name)
    return dict(count=len(moving), missing=sorted(set(CHANNELS) - seen),
                static=sorted(seen - moving))


def gaze_delta(iris, offsets, surface, pivot):
    """Predict offsets in a shared rest frame. Reject non-rigid or ambiguous inputs."""
    center = np.asarray(pivot, dtype=float)
    if center.shape != (3,) or not np.isfinite(center).all():
        raise ValueError("Provide one common 3D pivot")
    a, d = _xyz(iris) - center, _xyz(offsets)
    if a.shape != d.shape or not np.any(d):
        raise ValueError("Check source gaze offsets")
    m, _, rank, singular = np.linalg.lstsq(a, d, rcond=None)
    r = np.eye(3) + m
    if (rank != 3 or singular[-1] < singular[0] * 1e-6 or
            np.linalg.det(r) <= 0 or np.max(abs(r.T @ r - np.eye(3))) > 1e-5 or
            np.max(abs(a @ m - d)) > 1e-5 * np.max(abs(a))):
        raise ValueError("Cannot infer a rigid eye rotation about this pivot")
    return (_xyz(surface) - center) @ m


def gaze_sweep():
    """Paired poses, wearer coordinates. Interpolate between samples at playback."""
    for direction, left, right in (("Left", "Out", "In"), ("Right", "In", "Out"),
                                   ("Up", "Up", "Up"), ("Down", "Down", "Down")):
        for pct in (0, 25, 50, 75, 100):
            yield direction, pct, {"eyeLook" + left + "Left": pct / 100,
                                   "eyeLook" + right + "Right": pct / 100}
