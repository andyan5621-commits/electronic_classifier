"""Extract all-colour silhouettes from registered empty and loaded tray stills."""
from array import array

from tray_frames import FIELD_PX, difference


def silhouettes(mask, width, height):
    for start, hit in enumerate(mask):
        if not hit:
            continue
        pending = array("I", [start])
        mask[start] = 0
        count = 0
        left = right = start % width
        top = bottom = start // width
        while pending:
            i = pending.pop()
            y, x = divmod(i, width)
            count += 1
            left, right = min(left, x), max(right, x)
            top, bottom = min(top, y), max(bottom, y)
            # Diagonal continuity retains wires that project to one pixel in width.
            for ny in range(max(y - 1, 0), min(y + 2, height)):
                for nx in range(max(x - 1, 0), min(x + 2, width)):
                    j = ny * width + nx
                    if mask[j]:
                        pending.append(j)
                        mask[j] = 0
        if count >= 9:
            yield dict(bounds_px=[left, top, right, bottom], changed_pixels=count,
                       touches_field_edge=(left == 0 or top == 0 or right == width-1 or bottom == height-1))


def inspect(empty, loaded, threshold):
    width, height = FIELD_PX
    mask = bytearray(difference(empty, loaded, 3*i) >= threshold for i in range(width*height))
    changed = sum(mask)
    # A shallow, sparsely spread batch should expose the reference surface.
    if changed > width * height / 3:
        return dict(status="recapture_or_spread_batch", changed_pixels=changed, regions=[])
    return dict(status="observed", changed_pixels=changed, regions=list(silhouettes(mask, width, height)))
