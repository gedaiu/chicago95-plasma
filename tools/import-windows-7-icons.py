#!/usr/bin/env python3
"""Import artwork that Windows 7 draws from bitmaps at 100% scale.

Usage: import-windows-7-icons.py KIND FOLDER OUTPUT [OUTPUT ...]

The kinds, and the files each reads from FOLDER:
  category    imageres.dll: the Control Panel category icons
  taskbar     imageres.dll, wmploc.DLL and iexplore.exe: the 32-pixel program icons
  run         shell32.dll: the 32-pixel icon of the Run dialog
  indicators  aero.msstyles: every state of the 13-pixel check box and radio button
  controls    aero.msstyles: buttons, fields, lists, sliders, scroll bars, progress bars and tree expanders
  captions    aero.msstyles: the window buttons in every state, the light around the one under the pointer, and the
              corners of the window frame
  task-button aero.msstyles: the superbar's button in its ten states
  orb         explorer.exe: the Start orb at rest, under the pointer and held
  navigation  ExplorerFrame.dll: Back and Forward in every state, and the four states of the recess behind them
  details     imageres.dll, ExplorerFrame.dll and Display.dll: Control Panel's 16-pixel administrator shield, address,
              refresh, search and Windows key pictures
  monitor     Display.dll: the selected monitor of Screen Resolution, its start menu and its window

Explorer multiplies an icon by its alpha, divides it out and multiplies again, rounding down each time. The small
frames are stored with the colours for which Qt's single, rounded multiplication draws the same levels. The 256-pixel
frame is only ever scaled, so it stays as it is in the file. The Run dialog and Control Panel's details multiply only
once.
Needs wrestool from icoutils.
"""

import io
import struct
import subprocess
import sys
import zlib
from itertools import product
from pathlib import Path
from typing import NamedTuple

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
RUN_GROUP = 160
INDICATOR_STATES = ("normal", "hover", "pressed", "disabled")
INDICATORS = {"check": (508, ("off", "on", "mixed")), "radio": (517, ("off", "on"))}
INDICATOR_SIDE = 13
CONTROL_IMAGES = {
    "button": 516,
    "field": 529,
    "list": 527,
    "slider-track": 924,
    "slider-thumb": 911,
    "slider-thumb-upright": 917,
    "scroll-button": 717,
    "scroll-arrow": 718,
    "scroll-track": 727,
    "scroll-track-upright": 728,
    "scroll-thumb": 732,
    "scroll-thumb-upright": 733,
    "scroll-grip": 721,
    "scroll-grip-upright": 724,
    "progress-trough": 652,
    "progress-trough-upright": 654,
    "progress-fill": 656,
    "progress-fill-upright": 660,
    "tree-expander": 925,
}
TASK_BUTTON_IMAGE = 1014
DWM_ATLAS = 971
CAPTION_STATES = {
    "active": ("active", "hover", "pressed", "deactivated"),
    "inactive": ("inactive", "hover-inactive", "pressed-inactive", "deactivated-inactive"),
}
# The atlas repeats the outer pixels of a cell around it for stretching; Windows draws the cell without them.
RING = 1
ATLAS_CELL_ROWS = 22


class CaptionButton(NamedTuple):
    """A window button in DWMWindow's atlas: the left and top of its four active and four inactive cells and of its
    four symbols, and where the symbol stands in the ringed cell."""

    active: tuple[int, int]
    inactive: tuple[int, int]
    cell_width: int
    side_margin: int
    width: int
    symbol: tuple[int, int, int]
    symbol_at: tuple[int, int]
    glow: str


CAPTION_BUTTONS = {
    "minimize": CaptionButton((83, 88), (83, 264), 31, 12, 31, (0, 596, 14), (10, 3), "caption"),
    "maximize": CaptionButton((83, 352), (83, 176), 31, 12, 29, (15, 60, 16), (6, 3), "caption"),
    "restore": CaptionButton((83, 352), (83, 176), 31, 12, 29, (0, 540, 14), (7, 3), "caption"),
    "close": CaptionButton((83, 568), (134, 0), 51, 20, 51, (0, 484, 13), (19, 3), "close"),
}
SYMBOL_ROWS = 14
CAPTION_MARGIN_ROWS = (7, 9)
# A glow's box in the atlas and its margins (left, right, top, bottom), each with the ring. It starts ten pixels to the
# left of the button and nine above it.
CAPTION_GLOWS = {"caption": ((83, 440, 132, 480), (10, 10, 9, 8)), "close": ((261, 0, 327, 40), (10, 9, 9, 8))}
CAPTION_GLOW_EXTRA = {"caption": 20, "close": 19}
CAPTION_GLOW_ROWS = 37


class FrameCorners(NamedTuple):
    """TOPFRAME or BOTTOMFRAME in DWMWindow's atlas: the rows of its two states, the ones Windows keeps for an
    eight-pixel corner, and the ones where the client's lines join."""

    left: int
    top: int
    rows: int
    outline_rows: list[int]
    joint_rows: list[int]


FRAME_COLUMNS = 21
FRAME_KEPT_COLUMNS = [1, 2, 3, 4, 5, 6, 8, 9]
TOP_CORNERS = FrameCorners(36, 216, 27, [1, 2, 3, 4, 5, 6, 7, 8], [24, 25])
BOTTOM_CORNERS = FrameCorners(15, 720, 11, [1, 2, 4, 5, 6, 7, 8, 9], [1, 2])
FRAME_CORNERS = {
    "topleft": TOP_CORNERS,
    "topright": TOP_CORNERS,
    "bottomleft": BOTTOM_CORNERS,
    "bottomright": BOTTOM_CORNERS,
}
ORB_BITMAP = 6801
NAVIGATION_BITMAPS = {"well": 280, "normal": 577, "hover": 578, "disabled": 579, "pressed": 581}
MONITOR_BITMAPS = {"start-menu": 119, "window": 121}
DETAIL_ICONS = {"shield": ("imageres.dll", 78), "address": ("imageres.dll", 27), "windows-key": ("Display.dll", 2)}
DETAIL_BITMAPS = {"refresh": (288, 2), "search": (34560, 0)}  # the bitmap and which of its square frames
DETAIL_SIDE = 16
# Where each part of the selected monitor stands in one picture: the desktop, the edges, then the corners over them.
MONITOR_SIZE = (106, 83)
MONITOR_PARTS = {
    116: (5, 5),
    103: (12, 0),
    107: (0, 12),
    109: (101, 12),
    113: (12, 78),
    101: (0, 0),
    105: (94, 0),
    111: (0, 71),
    115: (94, 71),
}
SIZE_SUFFIXES = {16: "-16px", 24: "-24px", 32: "-32px", 48: "", 256: "-256px"}
PNG_SIGNATURE = b"\x89PNG"


def windows_premultiplied(colour, alpha):
    divisor = np.maximum(alpha, 1)
    multiplied = ((colour + (colour >> 7)) * alpha) >> 8
    return (multiplied * 255 // divisor) * alpha // 255


def premultiplied_once(pixels):
    level = pixels.copy()
    level[..., :3] = pixels[..., :3] * pixels[..., 3:] // 255
    return level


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


def save_unfiltered(pixels, path):
    """A PNG whose rows aero_originals reads without an image library: every row is stored as it is."""
    height, width = pixels.shape[:2]
    rows = b"".join(b"\0" + row.astype(np.uint8).tobytes() for row in pixels)
    chunks = (
        (b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)),
        (b"IDAT", zlib.compress(rows, 9)),
        (b"IEND", b""),
    )
    path.write_bytes(
        PNG_SIGNATURE
        + b"\r\n\x1a\n"
        + b"".join(
            struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
            for kind, body in chunks
        )
    )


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


def import_run_icon(folder, output):
    levels = premultiplied_once(icon_frames(folder / "shell32.dll", RUN_GROUP)[32])
    save_icon(from_premultiplied(levels), output / "run-32px.png")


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


def import_controls(folder, output):
    for name, image in CONTROL_IMAGES.items():
        strip = Image.open(io.BytesIO(resource(folder / "aero.msstyles", "IMAGE", image)))
        save_unfiltered(from_premultiplied(np.asarray(strip.convert("RGBA")).astype(int)), output / f"{name}.png")


def import_task_button(folder, output):
    strip = Image.open(io.BytesIO(resource(folder / "aero.msstyles", "IMAGE", TASK_BUTTON_IMAGE)))
    pixels = from_premultiplied(np.asarray(strip.convert("RGBA")).astype(int))
    save_icon(pixels, output / "windows7-task-button.png")


def premultiplied(pixels):
    return np.dstack([pixels[..., :3] * (pixels[..., 3:] / 255), pixels[..., 3:]])


def straight(pixels):
    colours = pixels[..., :3] * 255 / np.maximum(pixels[..., 3:], 1e-9)
    return np.dstack([colours, pixels[..., 3:]]).round().clip(0, 255)


def squeezed(cell, width, margin):
    """The cell's columns at another width: the margins as they are, the middle by its nearest pixels."""
    middle = cell.shape[1] - 2 * margin
    inner = width - 2 * margin
    kept = [margin + int((column + 0.5) * middle / inner) for column in range(inner)]
    return cell[:, [*range(margin), *kept, *range(cell.shape[1] - margin, cell.shape[1])]]


def stretched(rows, count, near, far):
    """Rows as DWM draws them at another count: the margins as they are, the rest blended between their neighbours."""
    middle, inner = len(rows) - near - far, count - near - far
    position = near + (np.arange(inner) + 0.5) * (middle - 1) / inner
    above = position.astype(int)
    share = (position - above)[:, None, None]
    return np.concatenate([rows[:near], rows[above] * (1 - share) + rows[above + 1] * share, rows[len(rows) - far :]])


def caption_face(atlas, button, window, state):
    left, top = getattr(button, window)
    top += state * ATLAS_CELL_ROWS
    cell = premultiplied(atlas[top : top + ATLAS_CELL_ROWS, left : left + button.cell_width])
    face = stretched(squeezed(cell, button.width, button.side_margin), ATLAS_CELL_ROWS, *CAPTION_MARGIN_ROWS)
    left, top, width = button.symbol
    top += state * SYMBOL_ROWS
    symbol = premultiplied(atlas[top + RING : top + SYMBOL_ROWS - RING, left + RING : left + width - RING])
    x, y = (at + RING for at in button.symbol_at)
    below = face[y : y + symbol.shape[0], x : x + symbol.shape[1]]
    below[:] = symbol + below * (1 - symbol[..., 3:] / 255)
    return face[RING:-RING, RING:-RING]


def caption_glow(atlas, name, face_width):
    (left, top, right, bottom), (near, far, above, below) = CAPTION_GLOWS[name]
    rows = stretched(premultiplied(atlas[top:bottom, left:right]), CAPTION_GLOW_ROWS, above, below)
    columns = stretched(rows.transpose(1, 0, 2), face_width + CAPTION_GLOW_EXTRA[name], near, far)
    return columns.transpose(1, 0, 2)


def import_frame_corners(atlas, output):
    for corner, part in FRAME_CORNERS.items():
        for index, state in enumerate(CAPTION_STATES):
            top = part.top + index * part.rows
            picture = atlas[top : top + part.rows, part.left : part.left + FRAME_COLUMNS]
            columns = FRAME_KEPT_COLUMNS
            if corner.endswith("right"):
                columns = [FRAME_COLUMNS - 1 - column for column in reversed(columns)]
            outline = picture[part.outline_rows][:, columns].copy()
            joint_columns = slice(-2, None) if corner.endswith("left") else slice(None, 2)
            save_icon(picture[part.joint_rows][:, columns][:, joint_columns], output / f"joint-{corner}-{state}.png")
            if part.joint_rows[0] in part.outline_rows:
                outline[: len(part.joint_rows), joint_columns] = 0
            save_icon(outline, output / f"frame-{corner}-{state}.png")


def import_captions(folder, output):
    image = Image.open(io.BytesIO(resource(folder / "aero.msstyles", "STREAM", DWM_ATLAS)))
    atlas = np.asarray(image.convert("RGBA")).astype(float)
    for kind, button in CAPTION_BUTTONS.items():
        for window, names in CAPTION_STATES.items():
            for state, name in enumerate(names):
                save_icon(straight(caption_face(atlas, button, window, state)), output / f"{kind}-{name}.png")
        glow = caption_glow(atlas, button.glow, button.width - 2 * RING)
        save_icon(straight(glow), output / f"{kind}-glow.png")
    import_frame_corners(atlas, output)


def bitmap_pixels(library, name):
    bitmap = resource(library, "2", name)
    header, width, height = struct.unpack_from("<Iii", bitmap)
    rows = np.frombuffer(bitmap, np.uint8, width * height * 4, header).reshape(height, width, 4)
    return rows[::-1, :, [2, 1, 0, 3]].astype(int)


def import_orb(folder, output):
    save_icon(from_premultiplied(bitmap_pixels(folder / "explorer.exe", ORB_BITMAP)), output / "windows7-orb.png")


def import_navigation(folder, output):
    for name, bitmap in NAVIGATION_BITMAPS.items():
        save_icon(bitmap_pixels(folder / "ExplorerFrame.dll", bitmap), output / f"navigation-{name}.png")


def import_details(folder, output):
    pictures = {
        name: icon_frames(folder / library, group)[DETAIL_SIDE] for name, (library, group) in DETAIL_ICONS.items()
    }
    for name, (bitmap, frame) in DETAIL_BITMAPS.items():
        strip = bitmap_pixels(folder / "ExplorerFrame.dll", bitmap)
        pictures[name] = strip[:, frame * DETAIL_SIDE : (frame + 1) * DETAIL_SIDE]
    for name, pixels in pictures.items():
        save_icon(from_premultiplied(premultiplied_once(pixels)), output / f"{name}.png")


def import_monitor(folder, output):
    library = folder / "Display.dll"
    monitor = Image.new("RGBA", MONITOR_SIZE)
    for name, place in MONITOR_PARTS.items():
        part = Image.fromarray(bitmap_pixels(library, name).astype(np.uint8), "RGBA")
        monitor.paste(part, place, part.getchannel("A").point(lambda alpha: 255 if alpha else 0))
    monitor.save(output / "monitor.png", optimize=True)
    for name, bitmap in MONITOR_BITMAPS.items():
        save_icon(bitmap_pixels(library, bitmap), output / f"monitor-{name}.png")


IMPORTERS = {
    "category": import_category_icons,
    "taskbar": import_taskbar_icons,
    "run": import_run_icon,
    "indicators": import_indicators,
    "controls": import_controls,
    "captions": import_captions,
    "task-button": import_task_button,
    "orb": import_orb,
    "navigation": import_navigation,
    "details": import_details,
    "monitor": import_monitor,
}


if __name__ == "__main__":
    if len(sys.argv) < 4 or sys.argv[1] not in IMPORTERS:
        raise SystemExit(__doc__)
    for output in map(Path, sys.argv[3:]):
        output.mkdir(parents=True, exist_ok=True)
        IMPORTERS[sys.argv[1]](Path(sys.argv[2]), output)
