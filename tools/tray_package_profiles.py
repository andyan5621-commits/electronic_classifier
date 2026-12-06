"""Conservative projected geometry checks for the blue bead trial profile."""

import math

from tray_frames import FIELD_PX, PX_PER_MM, difference


NEIGHBORS = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
MIN_COMPONENT_PIXELS = 9  # Same contrast-island cutoff as the tray silhouette scan.


def is_blue_bead(empty, loaded, box, body, threshold):
    short, long = sorted(body["visible_color_mm"])
    if not (2 <= short <= long <= 5.5 and long <= 1.5 * short):
        return False
    left, top, right, bottom = body["bounds_px"]
    if not (box[0] <= left <= right <= box[2] and box[1] <= top <= bottom <= box[3]):
        return False
    blue = 0
    for y in range(top, bottom + 1):
        for x in range(left, right + 1):
            i = 3 * (y * FIELD_PX[0] + x)
            r, g, b = loaded[i:i + 3]
            if b > g and b - r >= 25 and difference(empty, loaded, i) >= threshold:
                blue += 1
    fill = blue / ((right - left + 1) * (bottom - top + 1))
    return 0.55 <= fill <= 0.9


def neighbors(points):
    return {(x + dx, y + dy) for x, y in points for dx, dy in NEIGHBORS}


def outside_components(foreground, body_box, padding):
    left, top, right, bottom = body_box
    inside = {
        (x, y) for x, y in foreground
        if left - padding <= x <= right + padding and top - padding <= y <= bottom + padding
    }
    adjacent = neighbors(inside)
    remaining = foreground - inside
    while remaining:
        frontier = {remaining.pop()}
        component = set(frontier)
        while frontier:
            frontier = neighbors(frontier) & remaining
            remaining.difference_update(frontier)
            component.update(frontier)
        if len(component) >= MIN_COMPONENT_PIXELS:
            yield component, component & adjacent


def arm_end(component, roots):
    """Follow a narrow contrast trace from its attachment to its deepest pixels."""
    frontier = roots
    remaining = component - roots
    depth = 0
    while frontier:
        xs, ys = zip(*frontier)
        # A broad band or a widely forked trace can be another piece of material.
        if max(len(frontier), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1) > 2 * PX_PER_MM:
            return None
        more = neighbors(frontier) & remaining
        if not more:
            if depth >= PX_PER_MM:
                return [round(sum(xs) / len(xs)), round(sum(ys) / len(ys))]
            return None
        remaining.difference_update(more)
        frontier = more
        depth += 1
    return None


def visible_bead_arms(empty, loaded, box, body_box, threshold):
    left, top, right, bottom = box
    if max(right - left + 1, bottom - top + 1) > 20 * PX_PER_MM:
        return []
    foreground = {
        (x, y) for y in range(top, bottom + 1) for x in range(left, right + 1)
        if difference(empty, loaded, 3 * (y * FIELD_PX[0] + x)) >= threshold
    }
    # Check separate exits close to the colour box, then allow for a short body
    # shadow before measuring the two outward traces.
    exits = list(outside_components(foreground, body_box, 1))
    if len(exits) != 2 or not all(roots for _, roots in exits):
        return []
    if min(math.dist(a, b) for a in exits[0][1] for b in exits[1][1]) < PX_PER_MM / 2:
        return []

    arms = list(outside_components(foreground, body_box, PX_PER_MM))
    if len(arms) != 2:
        return []
    tips = []
    for pixels, _ in exits:
        matching = [(component, roots) for component, roots in arms if component <= pixels]
        if len(matching) != 1:
            return []
        tip = arm_end(*matching[0])
        if tip is None:
            return []
        tips.append(tip)
    return sorted(tips) if math.dist(*tips) >= PX_PER_MM else []
