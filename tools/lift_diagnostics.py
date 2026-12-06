"""Foreground and translation measurements for rectified lift stills."""

from array import array
from collections import Counter
from dataclasses import dataclass
import math
from statistics import median

from tray_frames import difference


MIN_OVERLAP = 0.75
MATCH_MARGIN = 0.08
NEAR_BEST = 0.03
GRID_ALLOWANCE_PX = math.sqrt(2)


@dataclass
class Region:
    id: int
    bounds: tuple
    points: set
    center: tuple
    role: str
    rows: list
    columns: list

    def report(self):
        return dict(id=self.id, bounds_px=self.bounds, pixels=len(self.points),
                    centroid_px=[round(v + 0.5, 3) for v in self.center], role=self.role)


@dataclass
class Fit:
    before: Region
    after: Region
    shift: tuple
    score: float
    plausible: list
    truncated: bool


def intersects(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def inside(x, y, box):
    return box[0] <= x < box[2] and box[1] <= y < box[3]


def delta(a, b):
    return bytes(difference(a, b, i) for i in range(0, len(a), 3))


def components(contrast, size, target, threshold, minimum):
    width, height = size
    mask = bytearray(v >= threshold for v in contrast)
    regions = []
    for start, hit in enumerate(mask):
        if not hit:
            continue
        pending = array("I", [start])
        mask[start] = 0
        points = set()
        y, x = divmod(start, width)
        left = right = x
        top = bottom = y
        sx = sy = 0
        while pending:
            i = pending.pop()
            points.add(i)
            y, x = divmod(i, width)
            sx += x
            sy += y
            left, right = min(left, x), max(right, x)
            top, bottom = min(top, y), max(bottom, y)
            for ny in range(max(y - 1, 0), min(y + 2, height)):
                for nx in range(max(x - 1, 0), min(x + 2, width)):
                    j = ny * width + nx
                    if mask[j]:
                        pending.append(j)
                        mask[j] = 0
        count = len(points)
        if count < minimum:
            continue
        bounds = left, top, right + 1, bottom + 1
        if inside(left, top, target) and inside(right, bottom, target):
            role = "target"
        elif intersects(bounds, target):
            role = "target_boundary"
        elif left == 0 or top == 0 or right == width - 1 or bottom == height - 1:
            role = "field_edge"
        else:
            role = "outside"
        rows = [0] * (bottom - top + 1)
        columns = [0] * (right - left + 1)
        for i in points:
            y, x = divmod(i, width)
            rows[y - top] |= 1 << (x - left)
            columns[x - left] += 1
        regions.append(Region(len(regions) + 1, bounds, points, (sx / count, sy / count),
                              role, rows, columns))
    return regions


def axis_offsets(before, after, origin_delta, radius, minimum_shared):
    """Reject shifts whose projection cannot contain enough overlapping pixels."""
    for shift in range(max(-radius, -origin_delta - len(before) + 1),
                       min(radius, len(after) - origin_delta - 1) + 1):
        relative = origin_delta + shift
        indices = range(max(0, -relative), min(len(before), len(after) - relative))
        if sum(min(before[i], after[i + relative]) for i in indices) >= minimum_shared:
            yield shift, relative, indices


def score_pair(before, after, size, radius):
    areas = len(before.points), len(after.points)
    relevant_iou = MIN_OVERLAP - MATCH_MARGIN
    if min(areas) / max(areas) < relevant_iou:
        return None
    count = sum(areas)
    minimum_shared = math.floor(count * relevant_iou / (1 + relevant_iou))
    left, top, right, bottom = before.bounds
    x_offsets = list(axis_offsets(before.columns, after.columns, left - after.bounds[0],
                                  radius, minimum_shared))
    if not x_offsets:
        return None
    y_offsets = list(axis_offsets([row.bit_count() for row in before.rows],
                                  [row.bit_count() for row in after.rows], top - after.bounds[1],
                                  radius, minimum_shared))
    width, height = size
    scores = []
    for dx, relative_x, _ in x_offsets:
        # Crop to the after region's x origin before intersecting corresponding rows.
        shifted = ([row << relative_x for row in before.rows] if relative_x >= 0
                   else [row >> -relative_x for row in before.rows])
        for dy, relative_y, indices in y_offsets:
            shared = sum((shifted[i] & after.rows[i + relative_y]).bit_count() for i in indices)
            if shared >= minimum_shared:
                scores.append((shared / (count - shared), (dx, dy)))
    if not scores:
        return None
    centroid_shift = tuple(b - a for a, b in zip(before.center, after.center))
    best, shift = max(scores, key=lambda item: (item[0], -math.dist(item[1], centroid_shift)))
    plausible = [xy for score, xy in scores if score >= best - NEAR_BEST]
    truncated = any(max(abs(x), abs(y)) == radius or left + x <= 0 or right + x >= width
                    or top + y <= 0 or bottom + y >= height for x, y in plausible)
    return Fit(before, after, shift, best, plausible, truncated)


def match_regions(before, after, size, radius):
    by_before = {region.id: [] for region in before if region.role == "outside"}
    by_after = {region.id: [] for region in after if region.role == "outside"}
    for source in before:
        if source.id not in by_before:
            continue
        for destination in after:
            if destination.id not in by_after:
                continue
            fit = score_pair(source, destination, size, radius)
            if fit is not None:
                by_before[source.id].append(fit)
                by_after[destination.id].append(fit)
    for source in before:
        if source.id not in by_before:
            continue
        candidates = sorted(by_before[source.id], key=lambda fit: fit.score, reverse=True)
        if not candidates or candidates[0].score < MIN_OVERLAP:
            yield source.id, ("no_strong_match", None, None)
            continue
        best = candidates[0]
        competing = max((fit.score for fit in candidates[1:] + by_after[best.after.id]
                         if fit is not best), default=0.0)
        if best.score - competing < MATCH_MARGIN:
            status = "ambiguous_match"
        elif best.truncated:
            status = "search_boundary"
        else:
            status = "matched"
        yield source.id, (status, best, competing)


def corresponding(region, others):
    # Nested threshold masks should preserve most of both footprints.
    return next((other for other in others if other.role == "outside"
                 and intersects(region.bounds, other.bounds)
                 and len(region.points & other.points) >= 0.70 * max(len(region.points), len(other.points))),
                None)


def displacement(fit, alternatives, density, limit_mm, registration_error_mm):
    offsets = {xy for candidate in [fit, *alternatives] for xy in candidate.plausible}
    sizes = [math.hypot(*xy) for xy in offsets]
    low = max(0.0, (min(sizes) - GRID_ALLOWANCE_PX) / density)
    high = (max(sizes) + GRID_ALLOWANCE_PX) / density

    def interval(low, high):
        comparison = ("above_limit" if low > limit_mm else
                      "at_or_below_limit" if high <= limit_mm else "straddles_limit")
        return dict(interval_mm=[low, high], comparison=comparison)

    conditional = None
    if registration_error_mm is not None:
        conditional = interval(max(0.0, low - registration_error_mm), high + registration_error_mm)
    return dict(shift_px=fit.shift, shift_mm=[round(v / density, 3) for v in fit.shift],
                distance_mm=round(math.hypot(*fit.shift) / density, 3),
                plausible_grid_offsets_px=sorted(offsets), image_plane=interval(low, high),
                with_registration_allowance=conditional)


def raw_summary(before, after, db, da, changes, size, target, threshold):
    width, height = size
    foreground = bytes(a >= threshold or b >= threshold for a, b in zip(db, da))
    counts = dict(both=0, before_only=0, after_only=0, neither=0)
    target_before = target_after = beyond_one = beyond_two = 0
    paper_delta = [Counter() for _ in range(3)]
    paper_change = Counter()
    for i, value in enumerate(changes):
        y, x = divmod(i, width)
        if inside(x, y, target):
            target_before += db[i] >= threshold
            target_after += da[i] >= threshold
            continue
        if not foreground[i]:
            paper_change[value] += 1
            for k, hist in enumerate(paper_delta):
                j = 3 * i + k
                hist[after[j] - before[j]] += 1
        if value < threshold:
            continue
        if foreground[i]:
            key = "both" if db[i] >= threshold and da[i] >= threshold else (
                "before_only" if db[i] >= threshold else "after_only")
            counts[key] += 1
            continue
        counts["neither"] += 1
        for radius in (1, 2):
            if any(any(foreground[ny * width + max(0, x - radius):
                                  ny * width + min(width, x + radius + 1)])
                   for ny in range(max(0, y - radius), min(height, y + radius + 1))):
                break
            if radius == 1:
                beyond_one += 1
            else:
                beyond_two += 1

    def percentile(hist, fraction):
        if not hist:
            return None
        rank = math.ceil(hist.total() * fraction)
        for value, count in sorted(hist.items()):
            rank -= count
            if rank <= 0:
                return value

    return dict(initial_pixels=target_before, residual_pixels=target_after,
                changed_pixels_elsewhere=sum(counts.values()), changed_by_foreground_membership=counts,
                changed_beyond_foreground_1px=beyond_one, changed_beyond_foreground_2px=beyond_two,
                outside_below_both_foreground_thresholds=dict(
                    pixels=paper_change.total(),
                    median_signed_rgb_delta=[percentile(hist, 0.5) for hist in paper_delta],
                    median_max_channel_delta=percentile(paper_change, 0.5),
                    p99_max_channel_delta=percentile(paper_change, 0.99)))


def common_shift_check(shifts, before, after, changes, size, target, threshold):
    if len(shifts) < 3:
        return None
    center = tuple(median(axis) for axis in zip(*shifts))
    nearby = [xy for xy in shifts if math.dist(xy, center) <= 2]
    if len(nearby) <= len(shifts) / 2:
        return None
    offsets = sorted({(0, 0), tuple(map(round, center)), *nearby})
    width, height = size
    dxs, dys = zip(*offsets)
    left, top, right, bottom = target
    exclusions = [(left - dx, top - dy, right - dx, bottom - dy) for dx, dy in offsets]
    counts = dict.fromkeys(offsets, 0)
    compared = 0
    for y in range(-min(dys), height - max(dys)):
        spans = [(l, r) for l, t, r, b in exclusions if t <= y < b]
        for x in range(-min(dxs), width - max(dxs)):
            if any(l <= x < r for l, r in spans):
                continue
            i = y * width + x
            compared += 1
            counts[(0, 0)] += changes[i] >= threshold
            a = 3 * i
            for dx, dy in offsets:
                if dx == dy == 0:
                    continue
                b = a + 3 * (dy * width + dx)
                counts[(dx, dy)] += (abs(before[a] - after[b]) >= threshold
                                     or abs(before[a + 1] - after[b + 1]) >= threshold
                                     or abs(before[a + 2] - after[b + 2]) >= threshold)
    return dict(median_region_shift_px=center, regions_within_2px=len(nearby), measured_regions=len(shifts),
                compared_pixels=compared,
                trials=[dict(shift_px=xy, changed_pixels=counts[xy]) for xy in offsets])


def diagnose(empty, before, after, size, target, density, threshold, minimum, radius,
             limit_mm, registration_error_mm):
    db, da, changes = delta(empty, before), delta(empty, after), delta(before, after)
    raw = raw_summary(before, after, db, da, changes, size, target, threshold)
    thresholds = sorted({max(1, threshold - 8), threshold, min(255, threshold + 8)})
    result = dict(status="observed", raw=raw, foreground_thresholds=thresholds,
                  regions=[], unmatched_after_regions=[], common_shift_check=None)
    levels = {}
    for level in thresholds:
        if any(sum(v >= level for v in data) > len(data) / 3 for data in (db, da)):
            result.update(status="foreground_too_broad", broad_foreground_threshold=level)
            return result
        sources = components(db, size, target, level, minimum)
        destinations = components(da, size, target, level, minimum)
        levels[level] = sources, destinations, dict(match_regions(sources, destinations, size, radius))
    sources, destinations, matches = levels.pop(threshold)
    result["target_regions"] = dict(before=[r.report() for r in sources if r.role == "target"],
                                    after=[r.report() for r in destinations if r.role == "target"])
    shifts, paired = [], set()
    for source in sources:
        if source.role == "target":
            continue
        status, fit, competing = matches.get(source.id, (source.role, None, None))
        width, _ = size
        item = dict(before=source.report(), status=status, displacement=None,
                    raw_changed_in_before_mask=sum(changes[i] >= threshold for i in source.points
                                                   if not inside(i % width, i // width, target)))
        result["regions"].append(item)
        if fit is None:
            continue
        item.update(candidate_after=fit.after.report(), candidate_iou=round(fit.score, 3),
                    competing_iou=round(competing, 3))
        if status != "matched":
            continue
        alternatives = []
        for level, (other_sources, other_destinations, other_matches) in levels.items():
            earlier = corresponding(source, other_sources)
            later = corresponding(fit.after, other_destinations)
            if earlier and later:
                other_status, other_fit, _ = other_matches[earlier.id]
                if other_status == "matched" and other_fit.after.id == later.id:
                    alternatives.append(other_fit)
                    continue
                reason = "different_destination" if other_status == "matched" else other_status
            else:
                reason = "foreground_footprint_changed"
            item.update(status="threshold_sensitive", unstable_threshold=level, threshold_issue=reason)
            break
        else:
            offset = fit.shift[0] + fit.shift[1] * width
            appearance_delta = median(
                max(abs(before[3 * i + k] - after[3 * (i + offset) + k]) for k in range(3))
                for i in source.points if i + offset in fit.after.points)
            item["matched_median_max_channel_delta"] = appearance_delta
            if appearance_delta >= threshold:
                item["status"] = "appearance_changed"
                continue
            item["raw_changed_in_matched_mask_union"] = sum(
                changes[i] >= threshold for i in source.points | fit.after.points)
            item["displacement"] = displacement(fit, alternatives, density, limit_mm, registration_error_mm)
            paired.add(fit.after.id)
            shifts.append(fit.shift)
    result["unmatched_after_regions"] = [r.report() for r in destinations
                                          if r.role != "target" and r.id not in paired]
    result["common_shift_check"] = common_shift_check(shifts, before, after, changes, size, target, threshold)
    return result
