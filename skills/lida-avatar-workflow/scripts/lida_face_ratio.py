# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Lida
"""Calculate a signed vertical chin adjustment from independently registered frontal views."""
import argparse
import json
import math


def positive(value):
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError("width and height must be finite and positive")
    return value


def estimate(references, model, width_mm, after=None):
    if not references:
        raise ValueError("at least one reference is required")

    def ratio(pair):
        width, height = pair
        return positive(height) / positive(width)

    ratios = [ratio(pair) for pair in references]
    target = sum(ratios) / len(ratios)
    current = ratio(model)
    width_mm = positive(width_mm)
    result = {
        "reference_ratios": ratios,
        "reference_range": [min(ratios), max(ratios)],
        "target_ratio": target,
        "model_ratio": current,
        "target_depth_mm": width_mm * target,
        "chin_down_mm": width_mm * (target - current),
        "unverified": ["landmark placement", "profile depth", "mesh and expression deformation"],
    }
    if after is not None:
        measured = ratio(after)
        result.update(after_ratio=measured, after_minus_target=measured - target)
    if not all(math.isfinite(n) for n in [*ratios, target, current, result["target_depth_mm"],
                                          result["chin_down_mm"], result.get("after_minus_target", 0)]):
        raise ValueError("measurements exceed the numeric range")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", nargs=2, type=float, action="append", required=True,
                        metavar=("WIDTH_PX", "HEIGHT_PX"))
    parser.add_argument("--model", nargs=2, type=float, required=True, metavar=("WIDTH_PX", "HEIGHT_PX"))
    parser.add_argument("--width-mm", type=float, required=True, help="model width on the same mouth line")
    parser.add_argument("--after", nargs=2, type=float, metavar=("WIDTH_PX", "HEIGHT_PX"))
    args = parser.parse_args()
    try:
        result = estimate(args.reference, args.model, args.width_mm, args.after)
    except ValueError as exc:
        parser.exit(1, str(exc) + "\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
