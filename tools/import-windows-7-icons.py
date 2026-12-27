#!/usr/bin/env python3
"""Import artwork that Windows 7 draws from bitmaps at 100% scale.

Usage: import-windows-7-icons.py category|taskbar|indicators|orb FOLDER OUTPUT [OUTPUT ...]

FOLDER holds the files each kind reads:
  category    imageres.dll: the Control Panel category icons
  taskbar     imageres.dll, wmploc.DLL and iexplore.exe: the 32-pixel program icons
  indicators  aero.msstyles: every state of the 13-pixel check box and radio button
  orb         explorer.exe: the Start orb at rest, under the pointer and held

Explorer multiplies an icon by its alpha, divides it out and multiplies again, rounding down each time. The small
frames are stored with the colours for which Qt's single, rounded multiplication draws the same levels. The 256-pixel
frame is only ever scaled, so it stays as it is in the file. Needs wrestool from icoutils.
"""

import io
import struct
import subprocess
import sys
from itertools import product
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
INDICATOR_STATES = ("normal", "hover", "pressed", "disabled")
INDICATORS = {"check": (508, ("off", "on", "mixed")), "radio": (517, ("off", "on"))}
INDICATOR_SIDE = 13
ORB_BITMAP = 6801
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


def resource(library, kind, name):
    command = ["wrestool", "-x", "--raw", f"-t{kind}", f"-n{name}", str(library)]
    extracted = subprocess.run(command, check=False, capture_output=True).stdout
    if not extracted:
        raise SystemExit(f"{library} holds no {kind} resource {name}")
    return extracted


def from_premultiplied(pixels):
    """Straight colours that premultiply to the same levels: the theme and Explorer store theirs premultiplied."""
    straight = pixels.copy()
    alpha = pixels[..., 3:]
    straight[..., :3] = (2 * pixels[..., :3] * 255 + alpha) // np.maximum(2 * alpha, 1)
    return straight


def import_indicators(folder, output):
    for control, (name, marks) in INDICATORS.items():
        image = Image.open(io.BytesIO(resource(folder / "aero.msstyles", "IMAGE", name)))
        strip = from_premultiplied(np.asarray(image.convert("RGBA")).astype(int))
        for index, (mark, state) in enumerate(product(marks, INDICATOR_STATES)):
            frame = strip[index * INDICATOR_SIDE : (index + 1) * INDICATOR_SIDE]
            save_icon(frame, output / f"{control}-{mark}-{state}.png")


def import_orb(folder, output):
    bitmap = resource(folder / "explorer.exe", "2", ORB_BITMAP)
    header, width, height = struct.unpack_from("<Iii", bitmap)
    rows = np.frombuffer(bitmap, np.uint8, width * height * 4, header).reshape(height, width, 4)
    save_icon(from_premultiplied(rows[::-1, :, [2, 1, 0, 3]].astype(int)), output / "windows7-orb.png")


IMPORTERS = {
    "category": import_category_icons,
    "taskbar": import_taskbar_icons,
    "indicators": import_indicators,
    "orb": import_orb,
}


if __name__ == "__main__":
    if len(sys.argv) < 4 or sys.argv[1] not in IMPORTERS:
        raise SystemExit(__doc__)
    for output in map(Path, sys.argv[3:]):
        output.mkdir(parents=True, exist_ok=True)
        IMPORTERS[sys.argv[1]](Path(sys.argv[2]), output)
