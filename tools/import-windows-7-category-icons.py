#!/usr/bin/env python3
"""Import the Control Panel category icons from a Windows 7 imageres.dll.

Usage: import-windows-7-category-icons.py /path/to/imageres.dll OUTPUT [OUTPUT ...]

Explorer multiplies an icon by its alpha, divides it out and multiplies again, rounding down each time. The small
frames are stored with the colours for which Qt's single, rounded multiplication draws the same levels. The 256-pixel
frame is only ever scaled, so it stays as it is in the file. Needs wrestool from icoutils.
"""

import io
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ICON_GROUPS = {
    "appearance-and-personalization": 197,
    "clock-language-and-region": 144,
    "ease-of-access": 86,
    "hardware-and-sound": 196,
    "network-and-internet": 120,
    "programs": 161,
    "system-and-security": 195,
    "user-accounts-and-family-safety": 88,
}
SIZE_SUFFIXES = {16: "-16px", 24: "-24px", 32: "-32px", 48: "", 256: "-256px"}
PNG_SIGNATURE = b"\x89PNG"


def windows_premultiplied(colour, alpha):
    divisor = np.maximum(alpha, 1)
    multiplied = ((colour + (colour >> 7)) * alpha) >> 8
    return (multiplied * 255 // divisor) * alpha // 255


def stored_colour(colour, alpha):
    divisor = np.maximum(alpha, 1)
    return (2 * windows_premultiplied(colour, alpha) * 255 + divisor) // (2 * divisor)


def frame_pixels(data, side):
    if data.startswith(PNG_SIGNATURE):
        return np.asarray(Image.open(io.BytesIO(data)).convert("RGBA")).astype(int)
    header = struct.unpack_from("<I", data)[0]
    rows = np.frombuffer(data, np.uint8, side * side * 4, header).reshape(side, side, 4)
    return rows[::-1, :, [2, 1, 0, 3]].astype(int)


def icon_frames(library, group):
    """The 32-bit frames of an icon group by their size."""
    command = ["wrestool", "-x", "-t14", f"-n{group}", str(library)]
    extracted = subprocess.run(command, check=False, capture_output=True).stdout
    if not extracted:
        raise SystemExit(f"{library} holds no icon group {group}")
    frames = {}
    for index in range(struct.unpack_from("<H", extracted, 4)[0]):
        entry = struct.unpack_from("<BBBBHHII", extracted, 6 + 16 * index)
        side, depth, length, offset = entry[0] or 256, entry[5], entry[6], entry[7]
        if depth == 32:
            frames[side] = frame_pixels(extracted[offset : offset + length], side)
    return frames


def import_icons(library, output):
    output.mkdir(parents=True, exist_ok=True)
    for name, group in ICON_GROUPS.items():
        for side, pixels in icon_frames(library, group).items():
            if side not in SIZE_SUFFIXES:
                continue
            stored = pixels.copy()
            if side != 256:
                stored[..., :3] = stored_colour(pixels[..., :3], pixels[..., 3:])
            Image.fromarray(stored.astype(np.uint8), "RGBA").save(
                output / f"{name}{SIZE_SUFFIXES[side]}.png", optimize=True
            )


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    for folder in sys.argv[2:]:
        import_icons(Path(sys.argv[1]), Path(folder))
