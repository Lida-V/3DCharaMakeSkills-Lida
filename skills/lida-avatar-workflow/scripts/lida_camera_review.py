# SPDX-License-Identifier: LicenseRef-Lida-Attribution-1.0
# Copyright Lida
"""Head-relative Studio preview weights and paired landmark measurements.

No Blender dependency or edits on import. Supply a rest-aligned face frame
(+X character left, +Y up, +Z toward the viewer at front) in world space.
"""
import math

REGIONS = ("eyes", "cheeks", "nose", "mouth", "jaw")
STOPS = (0, 30, 45, 60, 90, 120)


def _xyz(values):
    point = tuple(values)
    if len(point) != 3 or not all(math.isfinite(v) for v in point):
        raise ValueError("expected three finite coordinates")
    return point


def view_angles(direction, basis):
    """Project a world-space face-to-camera direction onto three world-space axes."""
    axes = [_xyz(axis) for axis in basis]
    if len(axes) != 3 or any(abs(math.hypot(*a)-1) > 1e-5 for a in axes):
        raise ValueError("use three unit axes without rig scale")
    def dot(a, b):
        return sum(x*y for x, y in zip(a, b))
    if any(abs(dot(a, b)) > 1e-5 for i, a in enumerate(axes) for b in axes[:i]):
        raise ValueError("non-orthogonal face frame")
    d = _xyz(direction)
    x, y, z = (dot(a, d) for a in axes)
    if math.hypot(*d) < 1e-9:
        raise ValueError("camera at pivot")
    return math.degrees(math.atan2(x, z)), math.degrees(math.atan2(y, math.hypot(x, z)))


def weights(yaw, pitch, gain=1.0):
    """Same interpolation as Studio. Include zeros to clear the previous pose."""
    if not (-180 <= yaw <= 180 and -90 <= pitch <= 90 and 0 <= gain <= 1):
        raise ValueError("invalid yaw, pitch or gain")
    def smooth(t):
        t = min(1., max(0., t))
        return t*t*(3-2*t)
    a = abs(yaw)
    out = {}
    for side in ("L", "R"):
        for lo, mid, hi in zip(STOPS, STOPS[1:], STOPS[2:]):
            t = (a-lo)/(mid-lo) if a <= mid else (hi-a)/(hi-mid)
            out[f"AFXF_Design{mid}_{side}"] = gain*smooth(t) if (yaw >= 0) == (side == "L") else 0.
    for sign, key in ((1, "High"), (-1, "Low")):
        out[f"AFXF_{key}25"] = gain*smooth(sign*pitch/25)*(1-smooth((a-60)/45))
    out["AFXF_HighOblique25"] = gain*smooth((pitch-2)/20)*smooth((a-12)/22)*(1-smooth((a-52)/22))
    return out


def sample(index, off, on):
    """Peak mm displacement per region. Match stable landmark IDs in head space."""
    if type(index) is not int or index < 0:
        raise ValueError("invalid frame")
    row = [index]
    for region in REGIONS:
        a, b = off[region], on[region]
        if not a or a.keys() != b.keys():
            raise ValueError(f"missing or mismatched landmarks in {region}")
        row.append(max(math.dist(_xyz(a[k]), _xyz(b[k])) for k in a))
    return row
