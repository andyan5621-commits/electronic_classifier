#!/usr/bin/env python3
"""Rectify a photo of tray-target.svg to its 160 × 200 mm field at 6 pixels/mm."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys

from tray_checkmarks import check_ticks
from tray_fiducials import TOP_EDGES, detect_markers

FIELD_MM = (160, 200)
DENSITY = 6
MARKS_MM = ((-8, -8), (168, -8), (168, 208), (-8, 208))


def point(text):
    try:
        x, y = map(float, text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError("Use an x,y pixel pair.") from None
    if not (math.isfinite(x) and math.isfinite(y)):
        raise argparse.ArgumentTypeError("Coordinates must be finite.")
    return x, y


def stored_size(photo):
    size = subprocess.check_output(
        ["identify", "-ping", "-format", "%w %h\n", str(photo.resolve())], text=True)
    if len(size.splitlines()) != 1:
        raise ValueError("Choose one still image.")
    return tuple(map(int, size.split()))


def rectify(photo, output, corners, *, top_edge=None, check_marks=False):
    width, height = stored_size(photo)
    if corners is None:
        corners = detect_markers(photo, (width, height), MARKS_MM, top_edge)
    for i, (x, y) in enumerate(corners):
        if not (0 <= x < width and 0 <= y < height):
            raise ValueError("A marker falls outside the stored image.")
        nx, ny = corners[(i + 1) % 4]
        ex, ey = corners[(i + 2) % 4]
        cross = (nx - x) * (ey - ny) - (ny - y) * (ex - nx)
        if cross <= 0:
            raise ValueError("Select the four printed markers clockwise, starting with the target's top left.")
        physical_span = math.dist(MARKS_MM[i], MARKS_MM[(i + 1) % 4])
        if math.dist((x, y), (nx, ny)) < physical_span * 2:
            raise ValueError("The target needs at least 2 source pixels/mm along each edge.")
    controls = []
    for (x, y), (mx, my) in zip(corners, MARKS_MM):
        controls.extend([f"{x},{y}", f"{mx*DENSITY-0.5},{my*DENSITY-0.5}"])
    viewport = f"{FIELD_MM[0]*DENSITY}x{FIELD_MM[1]*DENSITY}+0+0"
    encoded = subprocess.check_output(
        ["convert", str(photo.resolve()), "+repage", "-alpha", "off", "-colorspace", "sRGB",
         "-define", f"distort:viewport={viewport}", "-distort", "Perspective",
         " ".join(controls), "+repage", "-strip", "png:-"])
    report = None
    if check_marks:
        report = dict(corners_px=corners, ticks=check_ticks(photo, (width,height), corners))
    with output.open("xb") as file:
        file.write(encoded)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photo", type=Path)
    parser.add_argument("output", type=Path, help="new PNG file")
    parser.add_argument("corners", nargs="*", type=point, metavar="X,Y",
                        help="stored image coordinates of TL TR BR BL marker centres")
    parser.add_argument("--auto", action="store_true", help="detect the four printed black discs")
    parser.add_argument("--top-edge", choices=TOP_EDGES,
                        help="which edge of the stored image faces the printed heading (required with --auto)")
    parser.add_argument("--check-marks", action="store_true", help="report corner-tick offsets as JSON")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".png":
        parser.error("Choose a PNG output path.")
    if args.auto:
        if args.corners or args.top_edge is None:
            parser.error("Use --auto with --top-edge and omit the manual coordinates.")
    elif len(args.corners) != 4 or args.top_edge is not None:
        parser.error("Supply four manual X,Y pairs or use --auto with --top-edge.")
    try:
        report = rectify(args.photo, args.output, args.corners or None, top_edge=args.top_edge,
                         check_marks=args.check_marks)
        if report is not None:
            print(json.dumps(report,indent=2))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Tray rectification failed: {error}")


if __name__ == "__main__":
    main()
