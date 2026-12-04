#!/usr/bin/env python3
"""Write an annotated tray JPEG and report teal/blue candidates and review regions as JSON."""
import argparse
from collections import deque
import json
import math
from pathlib import Path
import subprocess


MAX_CANDIDATE_PIXELS = 1400


def convert(args, data=None):
    return subprocess.run(["convert", *args], input=data, capture_output=True, check=True).stdout


def regions(mask, width, height):
    size = width * height
    for start, present in enumerate(mask):
        if not present:
            continue
        queue = deque([start])
        mask[start] = 0
        points = []
        left = right = start % width
        top = bottom = start // width
        while queue:
            i = queue.popleft()
            x, y = i % width, i // width
            left, right = min(left, x), max(right, x)
            top, bottom = min(top, y), max(bottom, y)
            # Keep draining the component for its full bounds, without storing
            # the coordinates of a region too large for shape measurements.
            if points is not None:
                if len(points) < MAX_CANDIDATE_PIXELS:
                    points.append((x, y))
                else:
                    points = None
            for neighbor in (i - 1 if x else -1, i + 1 if x + 1 < width else -1,
                             i - width, i + width):
                if 0 <= neighbor < size and mask[neighbor]:
                    mask[neighbor] = 0
                    queue.append(neighbor)
        yield [left, top, right, bottom], points


def locate(pixels, width, height, density, roi):
    seeds = bytearray(width * height)
    left, top, right, bottom = roi
    x0, x1 = round(left * width), round(right * width)
    y0, y1 = round(top * height), round(bottom * height)
    for y in range(y0, y1):
        for x in range(x0, x1):
            i = y * width + x
            r, g, b = pixels[i*3:i*3+3]
            if g - r >= 13 and b - r >= 17 and b >= g - 8 and r < 135:
                seeds[i] = 255
    # Bridge narrow bands on a resistor. Adjacent bodies may also merge.
    closed = convert(["-size", f"{width}x{height}", "-depth", "8", "gray:-",
                      "-morphology", "Close", "Disk:3", "-depth", "8", "gray:-"], seeds)
    candidates = []
    review_regions = []
    for bounds, points in regions(bytearray(closed), width, height):
        if bounds[0] <= x0 or bounds[1] <= y0 or bounds[2] >= x1 - 1 or bounds[3] >= y1 - 1:
            continue
        if points is None:
            review_regions.append(dict(bounds_px=bounds, reason="exceeds_candidate_size"))
            continue
        count = len(points)
        if count < 30:
            continue
        xs, ys = zip(*points)
        x, y = sum(xs)/count, sum(ys)/count
        xx = sum((v-x)**2 for v in xs)
        yy = sum((v-y)**2 for v in ys)
        xy = sum((a-x)*(b-y) for a,b in points)
        angle = math.atan2(2*xy, xx-yy)/2
        c, s = math.cos(angle), math.sin(angle)
        along = [a*c + b*s for a,b in points]
        across = [b*c - a*s for a,b in points]
        length = (max(along)-min(along)+1)/density
        breadth = (max(across)-min(across)+1)/density
        if length < 2 or breadth < 0.9:
            continue
        area = count / density**2
        if length > 9 or breadth > 6:
            # Avoid flagging thin strands or sparse colour noise as large bodies.
            if area >= 8:
                review_regions.append(dict(bounds_px=bounds, reason="exceeds_candidate_size"))
            continue
        fill = area / (length * breadth)
        # A broad, sparse footprint can have two arms. Side-by-side bodies
        # can close into a broad, densely filled footprint.
        if area >= 8 and breadth >= 3.5 and (fill < 0.45 or (length >= 5.5 and area >= 17)):
            review_regions.append(dict(bounds_px=bounds, reason="possible_touching_parts"))
        else:
            candidates.append(dict(center_px=[round(x), round(y)], bounds_px=bounds,
                                   visible_color_mm=[round(length, 1), round(breadth, 1)]))
    return candidates, review_regions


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
