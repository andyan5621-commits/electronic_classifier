#!/usr/bin/env python3
"""Report offline lift diagnostics for three rectified tray stills as JSON."""

import argparse
import json
import math
from pathlib import Path
import subprocess

from lift_diagnostics import diagnose
from tray_frames import FIELD_PX, PX_PER_MM, read_frame


def nonnegative(text):
    value = float(text)
    if not math.isfinite(value) or value < 0:
        raise argparse.ArgumentTypeError("Use a finite, nonnegative number.")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for frame in ("empty", "before", "after"):
        parser.add_argument(frame, type=Path)
    parser.add_argument("--box-mm", required=True, type=float, nargs=4,
                        metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"), help="target exclusion rectangle")
    parser.add_argument("--threshold", type=int, default=32, choices=range(1, 256), metavar="1..255",
                        help="minimum absolute change in any 8-bit RGB channel (default: 32)")
    parser.add_argument("--min-region-pixels", type=int, default=36,
                        help="minimum connected foreground area to match (default: 36)")
    parser.add_argument("--search-mm", type=nonnegative, default=10.0,
                        help="maximum translation per axis in the rectified field (default: 10)")
    parser.add_argument("--large-mm", type=nonnegative, default=1.0,
                        help="distance threshold for reporting large shifts (default: 1)")
    parser.add_argument("--registration-error-mm", type=nonnegative,
                        help="independently established upper bound on inter-frame registration "
                             "error, as a radial distance in the tray plane")
    args = parser.parse_args()
    if not all(math.isfinite(v) and 0 <= v <= FIELD_PX[i % 2] / PX_PER_MM
               for i, v in enumerate(args.box_mm)):
        parser.error("The target box must be within the rectified field.")
    target = tuple(round(v * PX_PER_MM) for v in args.box_mm)
    if not (target[0] < target[2] and target[1] < target[3]):
        parser.error("The target box must enclose at least one rectified pixel.")
    if args.min_region_pixels < 1:
        parser.error("The minimum region area must be positive.")
    if not (2 <= args.search_mm * PX_PER_MM <= max(FIELD_PX)):
        parser.error("The search distance must span at least two pixels and at most 200 mm.")
    radius = math.floor(args.search_mm * PX_PER_MM)
    try:
        frames = [read_frame(p) for p in (args.empty, args.before, args.after)]
        result = diagnose(*frames, FIELD_PX, target, PX_PER_MM, args.threshold,
                          args.min_region_pixels, radius, args.large_mm, args.registration_error_mm)
        print(json.dumps(dict(px_per_mm=PX_PER_MM, field_px=FIELD_PX, box_mm=args.box_mm,
                              box_px=target, threshold=args.threshold, min_region_pixels=args.min_region_pixels,
                              search_radius_px=radius, large_mm=args.large_mm,
                              registration_error_mm=args.registration_error_mm, **result), indent=2))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Could not diagnose lift stills: {error}\n")


if __name__ == "__main__":
    main()
