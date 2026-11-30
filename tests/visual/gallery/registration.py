"""Locate the client registration square in a compositor capture without resampling it."""

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def client_origin(image, scale):
    rgb = np.asarray(image.convert("RGB"))
    yy, xx = np.where((rgb[:, :, 0] > 230) & (rgb[:, :, 1] < 25) & (rgb[:, :, 2] > 230))
    assert xx.size >= 4, "Missing client registration square"
    # Fractional compositor filtering can blend the outermost pixel.
    side = math.ceil(5 * scale)
    assert np.ptp(xx) <= side and np.ptp(yy) <= side, "Ambiguous client registration square"
    return int(xx.min()), int(yy.min())


if __name__ == "__main__":
    scale = float(sys.argv[2])
    with Image.open(sys.argv[1]) as image:
        left, top = client_origin(image, scale)
    layout = json.loads(Path(__file__).with_name("controls.json").read_text())
    control = sys.argv[3] if len(sys.argv) > 3 else "button/rest"
    x, y, w, h = layout["controls"][control]
    print(f"{round(left / scale + x + w / 2)},{round(top / scale + y + h / 2)}")
