#!/usr/bin/env python3
"""Import the Control Panel category icons or the 32-pixel taskbar icons from a Windows 7 installation.

Usage: import-windows-7-icons.py category|taskbar FOLDER OUTPUT [OUTPUT ...]

FOLDER holds imageres.dll, and for the taskbar also wmploc.DLL and iexplore.exe.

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

CATEGORY_GROUPS = {
    "appearance-and-personalization": 197,
    "clock-language-and-region": 144,
    "ease-of-access": 86,
    "hardware-and-sound": 196,
    "network-and-internet": 120,
    "programs": 161,
    "system-and-security": 195,
    "user-accounts-and-family-safety": 88,
}
TASKBAR_ICONS = {
    "org.kde.dolphin": ("imageres.dll", 1023),
    "org.xfce.thunar": ("imageres.dll", 1023),
    "preferences-system": ("imageres.dll", 27),
    "system-file-manager": ("imageres.dll", 1023),
    "web-browser": ("iexplore.exe", 32528),
    "windows-media-player": ("wmploc.DLL", 102),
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


def save_icon(pixels, path):
    Image.fromarray(pixels.astype(np.uint8), "RGBA").save(path, optimize=True)


def for_qt(pixels):
    stored = pixels.copy()
    stored[..., :3] = stored_colour(pixels[..., :3], pixels[..., 3:])
    return stored


def import_category_icons(folder, output):
    for name, group in CATEGORY_GROUPS.items():
        for side, pixels in icon_frames(folder / "imageres.dll", group).items():
            if side in SIZE_SUFFIXES:
                save_icon(pixels if side == 256 else for_qt(pixels), output / f"{name}{SIZE_SUFFIXES[side]}.png")


def import_taskbar_icons(folder, output):
    for name, (library, group) in TASKBAR_ICONS.items():
        save_icon(for_qt(icon_frames(folder / library, group)[32]), output / f"{name}.png")


IMPORTERS = {"category": import_category_icons, "taskbar": import_taskbar_icons}


if __name__ == "__main__":
    if len(sys.argv) < 4 or sys.argv[1] not in IMPORTERS:
        raise SystemExit(__doc__)
    for output in map(Path, sys.argv[3:]):
        output.mkdir(parents=True, exist_ok=True)
        IMPORTERS[sys.argv[1]](Path(sys.argv[2]), output)
