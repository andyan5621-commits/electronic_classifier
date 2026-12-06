"""Locate the four 6 mm black discs on the printed tray target."""

from dataclasses import dataclass
from itertools import combinations
import math
import re
import subprocess

TOP_EDGES = {"top": (0, -1), "right": (1, 0), "bottom": (0, 1), "left": (-1, 0)}
DISC_RADIUS_MM = 3
MAX_IMAGE_SIDE = 1600
MAX_CANDIDATES = 32
THRESHOLDS = ("30%", "48%")
COMPONENT = re.compile(
    r"\s*\d+:\s+(\d+)x(\d+)\+(\d+)\+(\d+)\s+([\d.]+),([\d.]+)\s+(\d+)\s+gray\(0\)"
)
RING = tuple((math.cos(i * math.tau / 16), math.sin(i * math.tau / 16)) for i in range(16))


@dataclass(frozen=True)
class Disc:
    center: tuple[float, float]
    width: int
    height: int


def dark_components(gray, size, threshold):
    width, height = size
    report = subprocess.check_output(
        ["convert", "-size", f"{width}x{height}", "-depth", "8", "gray:-", "-threshold", threshold,
         "-define", "connected-components:verbose=true", "-connected-components", "8", "null:"],
        input=gray,
    )
    for line in report.decode("ascii").splitlines():
        match = COMPONENT.fullmatch(line)
        if match is None:
            continue
        w, h, x, y = map(int, match.groups()[:4])
        cx, cy = map(float, match.groups()[4:6])
        area = int(match[7])
        if min(w, h) < 7 or max(w, h) > 2.5 * min(w, h):
            continue
        if x == 0 or y == 0 or x + w == width or y + h == height:
            continue
        # A loose ellipse check removes most text and parts before the search.
        if 0.48 <= area / (w * h) <= 0.90 and has_disc_contrast(
            gray, size, lambda u, v: (cx + u * w / 2, cy + v * h / 2), 0.65, 1.35
        ):
            yield Disc((cx, cy), w, h)


def clockwise(discs):
    cx = sum(disc.center[0] for disc in discs) / 4
    cy = sum(disc.center[1] for disc in discs) / 4
    return tuple(sorted(discs, key=lambda disc: math.atan2(disc.center[1] - cy, disc.center[0] - cx)))


def target_projection(corners, spans):
    """Return the projective map from marker-relative millimetres to image pixels."""
    x0, y0 = corners[0]
    x1, y1 = corners[1]
    x2, y2 = corners[2]
    x3, y3 = corners[3]
    dx1, dy1 = x1 - x2, y1 - y2
    dx2, dy2 = x3 - x2, y3 - y2
    dx3, dy3 = x0 - x1 + x2 - x3, y0 - y1 + y2 - y3
    det = dx1 * dy2 - dx2 * dy1
    if det >= 0:
        return None
    g = (dx3 * dy2 - dx2 * dy3) / det
    h = (dx1 * dy3 - dx3 * dy1) / det
    denominators = (1, 1 + g, 1 + h, 1 + g + h)
    if min(denominators) < 0.25 * max(denominators):
        return None
    a, b = x1 * (1 + g) - x0, x3 * (1 + h) - x0
    d, e = y1 * (1 + g) - y0, y3 * (1 + h) - y0

    def project(x, y):
        u, v = x / spans[0], y / spans[1]
        scale = 1 + g * u + h * v
        return (a * u + b * v + x0) / scale, (d * u + e * v + y0) / scale

    return project


def sample(gray, size, point):
    width, height = size
    x, y = point
    if not (0 <= x < width - 1 and 0 <= y < height - 1):
        return None
    ix, iy = int(x), int(y)
    fx, fy = x - ix, y - iy
    i = iy * width + ix
    top = gray[i] * (1 - fx) + gray[i + 1] * fx
    bottom = gray[i + width] * (1 - fx) + gray[i + width + 1] * fx
    return top * (1 - fy) + bottom * fy


def has_disc_contrast(gray, size, project, inner, outer):
    inside, outside = (
        [sample(gray, size, project(radius * u, radius * v)) for u, v in RING]
        for radius in (inner, outer)
    )
    return None not in inside and None not in outside and min(outside) - max(inside) >= 40


def matches_print(discs, spans, gray, size):
    project = target_projection(tuple(disc.center for disc in discs), spans)
    if project is None:
        return False
    w, h = spans
    positions = ((0, 0), (w, 0), (w, h), (0, h))
    for disc, (x, y) in zip(discs, positions):
        # A four-point warp fits any quadrilateral. Verify the size of the
        # printed discs under that warp to reject unrelated dark objects.
        outline = [project(x + DISC_RADIUS_MM * u, y + DISC_RADIUS_MM * v) for u, v in RING]
        for axis, observed in enumerate((disc.width, disc.height)):
            values = [point[axis] for point in outline]
            expected = max(values) - min(values)
            if abs(observed - expected) > max(1.5, 0.16 * expected):
                return False
    for x, y in positions:
        # Check the dark interior and the light paper immediately around it.
        if not has_disc_contrast(gray, size,
                                 lambda u, v: project(x + DISC_RADIUS_MM * u, y + DISC_RADIUS_MM * v),
                                 0.75, 1.24):
            return False
    return True


def matching_layouts(candidates, spans, gray, size):
    for group in combinations(candidates, 4):
        discs = clockwise(group)
        centers = tuple(disc.center for disc in discs)
        edges = tuple((nx - x, ny - y) for (x, y), (nx, ny) in zip(centers, centers[1:] + centers[:1]))
        if any(dx * ey - dy * ex <= 0 for (dx, dy), (ex, ey) in zip(edges, edges[1:] + edges[:1])):
            continue
        for order in (discs, discs[1:] + discs[:1]):
            if matches_print(order, spans, gray, size):
                yield order
                break


def orient(discs, edge):
    centers = tuple(disc.center for disc in discs)
    ux, uy = TOP_EDGES[edge]
    alignments = []
    for (x, y), (nx, ny) in zip(centers, centers[1:] + centers[:1]):
        dx, dy = nx - x, ny - y
        alignments.append((ux * dy - uy * dx) / math.hypot(dx, dy))
    best, second = sorted(alignments, reverse=True)[:2]
    if best < 0.75 or best - second < 0.15:
        raise ValueError("The printed top edge is unclear in this view. Use manual coordinates.")
    start = alignments.index(best)
    return discs[start:] + discs[:start]


def detect_markers(photo, stored_size, marks_mm, top_edge):
    scale = min(1, MAX_IMAGE_SIDE / max(stored_size))
    size = tuple(max(1, round(length * scale)) for length in stored_size)
    width, height = size
    gray = subprocess.check_output(
        ["convert", str(photo.resolve()), "+repage", "-alpha", "off", "-colorspace", "Gray",
         "-resize", f"{width}x{height}!", "-depth", "8", "gray:-"],
    )
    if len(gray) != width * height:
        raise ValueError("Unexpected grayscale frame size.")

    spans = (math.dist(marks_mm[0], marks_mm[1]), math.dist(marks_mm[1], marks_mm[2]))
    layout = None
    for threshold in THRESHOLDS:
        candidates = tuple(dark_components(gray, size, threshold))
        if len(candidates) > MAX_CANDIDATES:
            raise ValueError("Too many dark marker candidates. Use manual coordinates or retake the photo.")
        for found in matching_layouts(candidates, spans, gray, size):
            if layout is None:
                layout = found
            elif any(all(math.dist(disc.center, old.center) > 2 for old in layout) for disc in found):
                raise ValueError("Ambiguous fiducial layouts. Use manual coordinates or retake the photo.")
    if layout is None:
        raise ValueError("Could not find four complete printed fiducials. Use manual coordinates or retake the photo.")

    ordered = orient(layout, top_edge)
    if not matches_print(ordered, spans, gray, size):
        raise ValueError("--top-edge must face the heading across a short side of the printed target.")
    return tuple(((x + 0.5) * stored_size[0] / width - 0.5,
                  (y + 0.5) * stored_size[1] / height - 0.5) for x, y in (disc.center for disc in ordered))
