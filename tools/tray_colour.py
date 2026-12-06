"""Colour and shape observations for blue through-hole packages."""
from collections import deque
import math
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
