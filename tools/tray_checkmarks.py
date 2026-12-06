"""Measure eight unused printed corner ticks as checks on the fiducial warp."""

import math
from statistics import median
import subprocess

from tray_fiducials import target_projection


def check_ticks(photo, size, corners):
    factor = min(1.0, 2500 / max(size))
    w, h = [round(n * factor) for n in size]
    gray = subprocess.check_output(
        [
            "convert",
            str(photo.resolve()),
            "+repage",
            "-alpha",
            "off",
            "-colorspace",
            "Gray",
            "-resize",
            f"{w}x{h}!",
            "-depth",
            "8",
            "gray:-",
        ]
    )
    project = target_projection(corners, (176, 216))
    if project is None or len(gray) != w * h:
        raise ValueError("Invalid tray geometry or grayscale frame.")
    rows = []
    for x0, y0, sign_x, sign_y in (
        (0, 0, -1, -1),
        (160, 0, 1, -1),
        (160, 200, 1, 1),
        (0, 200, -1, 1),
    ):
        for dx, dy in ((4 * sign_x, 0), (0, 4 * sign_y)):
            x, y = x0 + dx, y0 + dy
            values = []
            for along in range(-32, 33, 2):
                for across in range(-14, 15, 2):
                    a, b = (along, across) if dx else (across, along)
                    sx, sy = project(x + 8 + a / 10, y + 8 + b / 10)
                    px, py = int((sx + 0.5) * w / size[0]), int((sy + 0.5) * h / size[1])
                    if 0 <= px < w and 0 <= py < h:
                        values.append((along / 10, across / 10, gray[py * w + px]))
            tick = {"nominal_mm": [x, y], "status": "unresolved"}
            rows.append(tick)
            if len(values) != 33 * 15:
                continue
            background = median(v for _, _, v in values)
            ink = [(u, v) for u, v, gray_value in values if background - gray_value >= 36]
            if not ink:
                continue
            along, across = zip(*ink)
            # Width and length checks reject text, shadows and cropped strokes.
            if not (3 <= max(along) - min(along) <= 5 and max(across) - min(across) <= 0.8):
                continue
            if max(map(abs, along)) >= 3.2 or max(map(abs, across)) >= 1.4:
                continue
            ca, cb = sum(along) / len(ink), sum(across) / len(ink)
            tx, ty = (ca, cb) if dx else (cb, ca)
            tick.update(
                status="observed",
                offset_mm=[round(tx, 3), round(ty, 3)],
                radial_mm=round(math.hypot(tx, ty), 3),
            )
    return rows
