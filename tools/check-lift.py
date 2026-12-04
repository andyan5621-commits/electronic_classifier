#!/usr/bin/env python3
"""Compare three registered tray stills after a manual lift. Produces observation JSON."""
import argparse
import json
from pathlib import Path
import subprocess

from tray_frames import FIELD_PX, PX_PER_MM, difference, read_frame


def compare(empty, before, after, box, threshold):
    left, top, right, bottom = [round(v * PX_PER_MM) for v in box]
    if not (0 <= left < right <= FIELD_PX[0] and 0 <= top < bottom <= FIELD_PX[1]):
        raise ValueError("The part box must enclose an area within the tray.")
    initial = residual = other_changes = 0
    for y in range(FIELD_PX[1]):
        for x in range(FIELD_PX[0]):
            i = 3 * (y * FIELD_PX[0] + x)
            if top <= y < bottom and left <= x < right:
                initial += difference(before, empty, i) >= threshold
                residual += difference(after, empty, i) >= threshold
            else:
                other_changes += difference(before, after, i) >= threshold
    if initial < 36:  # Less than 1 mm² of visible material or shadow.
        result = "insufficient_initial_contrast"
    elif other_changes >= 9:  # 0.25 mm² over the entire remaining field.
        result = "change_outside_target"
    elif residual >= 9:
        result = "target_area_still_occupied"
    else:
        result = "target_area_resembles_empty_reference"
    return dict(observation=result, initial_pixels=initial, residual_pixels=residual,
                changed_pixels_elsewhere=other_changes, threshold=threshold, box_mm=box)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for frame in ("empty", "before", "after"):
        parser.add_argument(frame, type=Path)
    parser.add_argument("--box-mm", required=True, type=float, nargs=4,
                        metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"))
    parser.add_argument("--threshold", type=int, default=32, choices=range(1, 256),
                        metavar="1..255", help="minimum absolute change in any 8-bit RGB channel")
    args = parser.parse_args()
    try:
        frames = [read_frame(p) for p in (args.empty, args.before, args.after)]
        print(json.dumps(compare(*frames, args.box_mm, args.threshold), indent=2))
    except (ValueError, OverflowError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Could not compare tray stills: {error}\n")


if __name__ == "__main__":
    main()
