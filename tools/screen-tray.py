#!/usr/bin/env python3
"""Prioritise isolated projected package shapes for unpowered manual fit checks."""

import argparse
import base64
from collections import deque
import json
import math
from pathlib import Path
import subprocess

from xml.etree import ElementTree as ET

from tray_colour import locate
from tray_frames import FIELD_PX, PX_PER_MM, difference, read_frame
from tray_package_profiles import is_blue_bead, visible_bead_arms
from tray_silhouettes import inspect


PROFILES = ("axial", "mixed")


def overlaps(a, b):
    return a[0] <= b[2] and a[2] >= b[0] and a[1] <= b[3] and a[3] >= b[1]


def gap(a, b):
    # Occupied pixel cells extend half a pixel on either side of their centres.
    return math.hypot(
        max(0, b[0] - a[2] - 1, a[0] - b[2] - 1), max(0, b[1] - a[3] - 1, a[1] - b[3] - 1)
    )


def visible_arms(empty, loaded, box, body, threshold):
    """Trace connected visible material extending beyond a padded colour box."""
    left, top, right, bottom = box
    if (right - left + 1) * (bottom - top + 1) > 160 * 160:  # Too large for this bench envelope.
        return []
    x0, y0, x1, y1 = [v + delta for v, delta in zip(body, (-4, -4, 4, 4))]
    outside = set()
    for y in range(top, bottom + 1):
        for x in range(left, right + 1):
            if x0 <= x <= x1 and y0 <= y <= y1:
                continue
            if difference(empty, loaded, 3 * (y * FIELD_PX[0] + x)) >= threshold:
                outside.add((x, y))
    offsets = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
    tips = []
    while outside:
        start = outside.pop()
        component = {start}
        queue = deque([start])
        while queue:
            x, y = queue.popleft()
            for dx, dy in offsets:
                p = (x + dx, y + dy)
                if p in outside:
                    outside.remove(p)
                    component.add(p)
                    queue.append(p)
        if len(component) < 9:
            continue
        roots = {p for p in component if x0 - 1 <= p[0] <= x1 + 1 and y0 - 1 <= p[1] <= y1 + 1}
        if not roots:  # Disconnected lead or unrelated material.
            return []
        depth = 0
        frontier = roots
        visited = set(roots)
        while frontier:
            more = {(x + dx, y + dy) for x, y in frontier for dx, dy in offsets}
            more.intersection_update(component)
            more.difference_update(visited)
            if not more:
                break
            visited.update(more)
            frontier = more
            depth += 1
        if depth < PX_PER_MM:
            # Small protrusions may be shadows. A third arm of this size
            # cannot be distinguished reliably, so keep the outline for review.
            return []
        tips.append(
            [
                round(sum(p[0] for p in frontier) / len(frontier)),
                round(sum(p[1] for p in frontier) / len(frontier)),
            ]
        )
    return sorted(tips)


def next_step(result, spread_attempts):
    """Choose one observation to inspect; every physical action invalidates this frame."""
    status = result["status"]
    if status != "observed":
        return {"action": "inspect_scene", "reason": status}
    regions = result["regions"]
    if not regions:
        return {"action": "verify_empty_tray"}
    eligible = [r for r in regions if r["status"] == "inspect_by_hand"]
    if eligible:
        first = max(eligible, key=lambda r: r["lower_bound_visible_gap_mm"])
        return {"action": "inspect_one_by_hand", "region_id": first["id"],
                "visible_gap_mm": first["lower_bound_visible_gap_mm"]}
    if any("insufficient_projected_clearance" in r["reasons"] for r in regions):
        return {"action": "review_remaining", "reason": "insufficient_projected_clearance"}
    return {"action": "review_remaining", "reason": "unresolved_shapes"}


def screen(empty, loaded, threshold, tip_width_mm, profile="axial"):
    if profile not in PROFILES:
        raise ValueError(f"Unknown package profile {profile!r}. Choose axial or mixed.")
    profile_fields = {"profile": profile} if profile == "mixed" else {}
    scan = inspect(empty, loaded, threshold)
    if scan["status"] != "observed":
        return dict(status=scan["status"], regions=[], **profile_fields)
    if len(scan["regions"]) > 300:
        return dict(status="too_many_regions_for_spread", regions=[], **profile_fields)
    w, h = FIELD_PX
    bodies, clusters = locate(loaded, w, h, PX_PER_MM, (0, 0, 1, 1))
    records = []
    outlines = [region["bounds_px"] for region in scan["regions"]]
    for i, box in enumerate(outlines):
        reasons = []
        record = dict(
            id=i + 1,
            bounds_px=box,
            changed_pixels=scan["regions"][i]["changed_pixels"],
            reasons=reasons,
        )
        bodies_here = [body for body in bodies if overlaps(box, body["bounds_px"])]
        if len(bodies_here) != 1 or any(overlaps(box, c["bounds_px"]) for c in clusters):
            reasons.append("unresolved_body_count")
        else:
            body = bodies_here[0]
            length, width = body["visible_color_mm"]
            record.update(body_center_px=body["center_px"], body_size_mm=[length, width])
            if 4.5 <= length <= 8 and 1.3 <= width <= 3.2 and length >= 2.2 * width:
                if profile == "mixed":
                    record["package_profile"] = "axial"
                record["projected_extents_px"] = visible_arms(
                    empty, loaded, box, body["bounds_px"], threshold
                )
            elif profile == "mixed" and is_blue_bead(empty, loaded, box, body, threshold):
                record["package_profile"] = "bead"
                record["projected_extents_px"] = visible_bead_arms(
                    empty, loaded, box, body["bounds_px"], threshold
                )
            elif profile == "mixed":
                reasons.append("outside_mixed_trial_profiles")
            else:
                reasons.append("outside_axial_trial_profile")
            if "projected_extents_px" in record and len(record["projected_extents_px"]) != 2:
                reasons.append("lead_extents_unresolved")
        edge = min(box[0], box[1], w - 1 - box[2], h - 1 - box[3])
        distance = min([edge] + [gap(box, b) for j, b in enumerate(outlines) if i != j])
        record["lower_bound_visible_gap_mm"] = round(distance / PX_PER_MM, 2)
        # Expand the whole outline by half the stated tool footprint + clearance.
        # Deliberately conservative for a tool placed only on the body.
        if distance / PX_PER_MM < tip_width_mm / 2 + 2:
            reasons.append("insufficient_projected_clearance")
        record["status"] = "review" if reasons else "inspect_by_hand"
        records.append(record)
    return dict(status="observed", threshold=threshold, tool_width_mm=tip_width_mm,
                regions=records, **profile_fields)


def write_overlay(path, photo, result):
    if path.suffix.lower() != ".svg":
        raise ValueError("Choose a new SVG path for the overlay.")
    w, h = FIELD_PX
    root = ET.Element(
        "svg",
        xmlns="http://www.w3.org/2000/svg",
        viewBox=f"0 0 {w} {h}",
        width=str(w),
        height=str(h),
    )
    ET.SubElement(root, "title").text = "Projected tray outlines for manual fit inspection"
    jpg = subprocess.check_output(["convert", str(photo.resolve()), "-strip", "jpeg:-"])
    ET.SubElement(
        root,
        "image",
        width=str(w),
        height=str(h),
        href="data:image/jpeg;base64," + base64.b64encode(jpg).decode("ascii"),
    )
    for region in result["regions"]:
        l, t, r, b = region["bounds_px"]
        color = "#006447" if region["status"] == "inspect_by_hand" else "#8c286e"
        g = ET.SubElement(root, "g", stroke=color)
        ET.SubElement(g, "title").text = f"{region['id']}: " + (
            ", ".join(region["reasons"]) or "inspect by hand"
        )
        ET.SubElement(
            g,
            "rect",
            x=str(l),
            y=str(t),
            width=str(r - l + 1),
            height=str(b - t + 1),
            fill="none",
            **{"stroke-width": "2"},
        )
        label = ET.SubElement(
            g,
            "text",
            x=str(l),
            y=str(max(14, t - 3)),
            fill=color,
            stroke="white",
            **{
                "paint-order": "stroke",
                "stroke-width": "3",
                "font-family": "sans-serif",
                "font-size": "15",
                "font-weight": "bold",
            },
        )
        label.text = str(region["id"])
        for x, y in region.get("projected_extents_px", []):
            ET.SubElement(g, "circle", cx=str(x), cy=str(y), r="3", fill="none")
    with path.open("xb") as output:
        ET.ElementTree(root).write(output, encoding="utf-8", xml_declaration=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("empty", type=Path)
    parser.add_argument("loaded", type=Path)
    parser.add_argument(
        "--tool-width-mm",
        type=float,
        required=True,
        help="full width of the intended overhead tool footprint",
    )
    parser.add_argument(
        "--threshold", type=int, choices=range(1, 256), default=32, metavar="1..255"
    )
    parser.add_argument("--profile", choices=PROFILES, default="axial",
                        help="package shapes to screen (default: axial; mixed adds blue beads)")
    parser.add_argument("--overlay", type=Path, help="new standalone SVG with numbered outlines")
    parser.add_argument("--spread-attempts", type=int, default=0,
                        help="legacy retry count accepted for compatibility; crowded regions go to review")
    args = parser.parse_args()
    if args.spread_attempts < 0:
        parser.error("Provide a nonnegative redistribution count.")
    if not math.isfinite(args.tool_width_mm) or args.tool_width_mm <= 0:
        parser.error("Provide a positive finite tool width.")
    try:
        result = screen(
            read_frame(args.empty), read_frame(args.loaded), args.threshold, args.tool_width_mm,
            profile=args.profile,
        )
        result["next_step"] = next_step(result, args.spread_attempts)
        if args.overlay:
            write_overlay(args.overlay, args.loaded, result)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Could not inspect the tray: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
