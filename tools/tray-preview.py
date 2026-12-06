#!/usr/bin/env python3
"""Write an annotated tray JPEG and report teal/blue candidates and review regions as JSON."""
import argparse
import json
import math
from pathlib import Path
from tray_colour import convert, locate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photo", type=Path)
    parser.add_argument("overlay", type=Path)
    parser.add_argument("--pixels-per-mm", type=float, required=True,
                        help="pixels per millimetre on the original overhead photo")
    parser.add_argument("--roi", nargs=4, type=float, default=[0,0,1,1],
                        metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"),
                        help="tray region in fractions of the frame, excluding ruler and edges")
    args = parser.parse_args()
    left, top, right, bottom = args.roi
    if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
        parser.error("Region must be a rectangle inside the frame.")
    if not math.isfinite(args.pixels_per_mm) or args.pixels_per_mm <= 0:
        parser.error("Provide a positive, finite ruler calibration.")
    if args.overlay.exists() or args.overlay.suffix.lower() not in (".jpg", ".jpeg"):
        parser.error("Choose a new JPEG path for the overlay.")
    src = str(args.photo.resolve())
    w, h = map(int, convert([src, "-format", "%w %h", "info:"]).split())
    width = round(w * 6 / args.pixels_per_mm)
    height = round(h * 6 / args.pixels_per_mm)
    if min(width, height) < 1 or width * height > 8_000_000:
        parser.error("Check calibration or crop the tray to a smaller field.")
    base = [src, "-resize", f"{width}x{height}!", "-alpha", "off", "-colorspace", "sRGB"]
    pixels = convert([*base, "-depth", "8", "rgb:-"])
    candidates, review_regions = locate(pixels, width, height, 6, args.roi)
    drawing = []
    for item in candidates:
        left, top, right, bottom = item["bounds_px"]
        drawing.extend(["-draw", f"rectangle {left-2},{top-2} {right+2},{bottom+2}"])
    review_drawing = []
    for item in review_regions:
        left, top, right, bottom = item["bounds_px"]
        review_drawing.extend([
            "-draw", f"stroke-dasharray 5 3 rectangle {left-2},{top-2} {right+2},{bottom+2}",
        ])
    convert([*base, "-fill", "none", "-stroke", "#ff531c", "-strokewidth", "2", *drawing,
             "-stroke", "#a218a2", *review_drawing, str(args.overlay.resolve())])
    print(json.dumps(dict(photo=args.photo.name, preview_px=[width, height], roi=args.roi,
                          candidates=candidates, review_regions=review_regions), indent=2))


if __name__ == "__main__":
    main()
