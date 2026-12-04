"""Shared pixel format for registered tray observations."""
import subprocess

FIELD_PX = (960, 1200)
PX_PER_MM = 6


def read_frame(path):
    name = str(path.resolve())
    size = subprocess.check_output(["identify", "-ping", "-format", "%wx%h", name], text=True)
    if size != "960x1200":
        raise ValueError(f"{path.name} must be a single rectified 960 × 1200 still.")
    data = subprocess.check_output(["convert", name, "-alpha", "off", "-colorspace", "sRGB",
                                    "-depth", "8", "rgb:-"])
    if len(data) != 3 * FIELD_PX[0] * FIELD_PX[1]:
        raise ValueError("Unexpected frame buffer size.")
    return data


def difference(a, b, offset):
    return max(abs(a[offset + i] - b[offset + i]) for i in range(3))
