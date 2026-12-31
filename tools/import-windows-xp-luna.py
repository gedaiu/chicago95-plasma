#!/usr/bin/env python3
"""Import the bitmaps Windows XP's Luna draws its window frames, controls and own pictures from at 100% scale.

Usage: import-windows-xp-luna.py KIND FOLDER OUTPUT

FOLDER holds the images of luna.msstyles as BLUE_<NAME>_BMP.png, as the QuickXP project extracts them
(github.com/freitagdavid/QuickXP, themes/luna).

The kinds:
  captions  the window buttons with their symbols, in eight states
  frames    the window frame in eight pieces, active and inactive: the title 30 rows high, the borders 4 pixels wide,
            and the title of a maximized window in three, 26 rows high
  controls  every state of the buttons, check boxes, fields, scroll bars, progress bars, track bars, tabs, status
            bar and window frame, one strip each as in the theme, its rows unfiltered for aero_originals
  panels    the Start menu's panels and lines, the frame around its user picture, its green arrow (at rest and lit),
            and the band behind a folder window's menu and tools, unfiltered too
  task-buttons  the taskbar's window buttons, each as high as the 30-row taskbar shows it
  start     the face of the Start button at rest, under the pointer and held, as the 30-row taskbar shows it

For the pictures below FOLDER holds files of WINDOWS and WINDOWS/system32 instead (7z e reads them from the guest's
disk), and wrestool from icoutils unpacks them:
  start-flag      explorer.exe: the flag on the Start button
  explorer-flag   shell32.dll: the flag in the corner of a folder window
  shut-down-flag  msgina.dll: the flag with its trademark on Turn off computer
  monitor         themeui.dll: the monitor of Display Properties
  wallpaper-icons shell32.dll and shimgvw.dll: the 16-pixel icons of its list of wallpapers
  recycle-bin     shell32.dll: the 32-pixel full bin of its Themes page
  shut-down-panel msgina.dll: the blue face of Turn off computer
  welcome         logonui.exe: the Turn Off picture of the Welcome screen
  task-headers    shellstyle.dll of Resources/Themes/Luna/Shell/NormalColor: the headers of a folder's task pane and
                  their arrows (open, open under the pointer, folded, folded under the pointer), unfiltered too
  watermark       shellstyle.dll: the picture behind Control Panel's categories

Magenta is transparent, red in the status bar, and the corner's own colour in a track bar's thumb. Windows multiplies a
colour by its alpha rounding down, then rounds the blend: a picture holds the colours for which a single, rounded
multiplication draws the same levels.
"""

import importlib.util
import io
import struct
import subprocess
import sys
import zlib
from functools import cache
from pathlib import Path

import numpy as np
from PIL import Image

BITMAP_RESOURCE = 2
START_STATES = ("normal", "hover", "pressed")
START_ROWS, START_ROW_LEFT_OUT = 30, 16
FLAG_SIDE = 22
PANELS = {
    "start-user": "STARTUSERPANEL",
    "start-programs": "STARTPANELMFUBACKGROUND",
    "start-places": "STARTPANELPLACESBACKGROUND",
    "start-more": "STARTPANELMOREPROGBACKGROUND",
    "start-log-off": "STARTPANELLOGOFFBACKGROUND",
    "start-programs-line": "STARTPROGRAMSSEPARATOR",
    "start-places-line": "STARTPLACESSEPARATOR",
    "user-frame": "USERTILEBACKGROUND",
    "tool-band": "TOOLBARBACKGROUND",
    "tool-button": "TOOLBARBUTTONS",
    "tool-split-button": "TOOLBARBUTTONSSPLIT",
    "tool-split-arrow": "TOOLBARBUTTONSSPLITDROPDOWN",
}
MORE_ARROWS = ("STARTPANELMOREPROGARROW", "STARTPANELMOREPROGARROWHOT")
TASK_BUTTON_STATES = {"normal": 0, "hover": 1, "active": 4, "active-hover": 5}
TASK_BUTTON_FRAMES, TASK_BUTTON_TOP, TASK_BUTTON_BOTTOM = 6, 15, 8
TASK_HEADERS = {"primary": (110, 104), "secondary": (112, 100)}
TASK_ARROW_STATES = 4
WALLPAPER_ICONS = {"none": ("shell32.dll", 200), "bitmap": ("shimgvw.dll", 2), "picture": ("shimgvw.dll", 4)}
FULL_RECYCLE_BIN = 33

MAGENTA, RED = (255, 0, 255), (255, 0, 0)
STATES = (
    "active",
    "hover",
    "pressed",
    "deactivated",
    "inactive",
    "hover-inactive",
    "pressed-inactive",
    "deactivated-inactive",
)
# Windows never clears a button before it paints the next state, so the soft corners of the earlier ones show through.
PAINTED_OVER = {
    "hover": ("active",),
    "pressed": ("active", "hover"),
    "hover-inactive": ("inactive",),
    "pressed-inactive": ("inactive", "hover-inactive"),
}
GLYPH_PLACE = 4
# Where the buttons stand on a restored window's title.
BUTTON_ROW, BUTTON_COLUMNS = 6, {"minimize": 407, "maximize": 430, "close": 453}
# How near half a level the title's share of a soft pixel may come: every renderer rounds it the same way there.
CLEAR_OF_HALF = 0.3
CAPTIONS = {
    "minimize": "CAPTIONBUTTON",
    "maximize": "CAPTIONBUTTON",
    "restore": "CAPTIONBUTTON",
    "help": "CAPTIONBUTTON",
    "close": "CLOSEBUTTON",
}
FRAME_STATES = ("active", "inactive")
TITLE_ROWS, MAXIMIZED_ROWS, BORDER = 30, 26, 4
LEFT_CORNER, RIGHT_CORNER = 28, 35
# Windows stretches the strips between the corners to the window. They are stored as long as on the reference window.
WINDOW_WIDTH, SIDE_ROWS = 480, 320

# These name no transparent colour: Windows takes the one in their corner.
CORNER_KEYED = "TRACKBAR"
CONTROLS = {
    "button": "BUTTON",
    "check": "CHECKBOX13",
    "radio": "RADIOBUTTON13",
    "combo-button": "COMBOBUTTON",
    "combo-arrow": "COMBOBUTTONGLYPH",
    "spin-up": "SPINBUTTONBACKGROUNDUP",
    "spin-down": "SPINBUTTONBACKGROUNDDOWN",
    "spin-up-arrow": "SPINUPGLYPH",
    "spin-down-arrow": "SPINDOWNGLYPH",
    "scroll-button": "SCROLLARROWS",
    "scroll-arrow": "SCROLLARROWGLYPHS",
    "scroll-track": "SCROLLSHAFTHORIZONTAL",
    "scroll-track-upright": "SCROLLSHAFTVERTICAL",
    "scroll-thumb": "SCROLLTHUMBHORIZONTAL",
    "scroll-thumb-upright": "SCROLLTHUMBVERTICAL",
    "scroll-grip": "SCROLLTHUMBGRIPPERHORIZONTAL",
    "scroll-grip-upright": "SCROLLTHUMBGRIPPERVERTICAL",
    "progress-trough": "PROGRESSTRACK",
    "progress-trough-upright": "PROGRESSTRACKVERT",
    "progress-chunk": "PROGRESSCHUNK",
    "progress-chunk-upright": "PROGRESSCHUNKVERT",
    "group": "GROUPBOX",
    "slider-track": "SLIDERTRACK",
    "slider-thumb": "TRACKBARDOWN13",
    "slider-thumb-before": "TRACKBARUP13",
    "slider-thumb-both": "TRACKBARHORIZONTAL",
    "slider-thumb-upright": "TRACKBARRIGHT13",
    "slider-thumb-upright-before": "TRACKBARLEFT13",
    "slider-thumb-upright-both": "TRACKBARVERTICAL",
    "tree-expander": "TREEEXPANDCOLLAPSE",
    "tab": "TABITEM",
    "tab-first": "TABITEMLEFT",
    "tab-last": "TABITEMRIGHT",
    "tab-lone": "TABITEMBOTH",
    "tab-page": "TABPANEEDGE",
    "tab-body": "TABBACKGROUND",
    "status-bar": "STATUSBACKGROUND",
    "status-pane": "STATUSPANE",
    "frame-title": "FRAMECAPTION",
    "frame-left": "FRAMELEFT",
    "frame-right": "FRAMERIGHT",
    "frame-bottom": "FRAMEBOTTOM",
}


def bitmap(folder, name):
    path = folder / f"BLUE_{name}_BMP.png"
    if not path.is_file():
        raise SystemExit(f"{folder} holds no {path.name}")
    with Image.open(path) as image:
        pixels = np.asarray(image.convert("RGBA")).astype(int)
    clear = RED if name.startswith("STATUS") else MAGENTA
    if name.startswith(CORNER_KEYED):
        clear = tuple(pixels[0, 0, :3])
    pixels[(pixels[..., :3] == clear).all(axis=2)] = 0
    pixels[..., :3] = pixels[..., :3] * pixels[..., 3:] // 255
    return pixels


def over(base, layer):
    """Both premultiplied, as AlphaBlend draws them."""
    return layer + np.rint(base * (255 - layer[..., 3:]) / 255).astype(int)


def straight(pixels):
    alpha = np.maximum(pixels[..., 3:], 1)
    colours = np.minimum((2 * pixels[..., :3] * 255 + alpha) // (2 * alpha), 255)
    return np.concatenate([colours, pixels[..., 3:]], axis=2)


def save(pixels, path):
    Image.fromarray(straight(pixels).astype(np.uint8), "RGBA").save(path, optimize=True)


def save_unfiltered(pixels, path):
    height, width = pixels.shape[:2]
    rows = b"".join(b"\0" + row.tobytes() for row in straight(pixels).astype(np.uint8))
    chunks = (
        (b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)),
        (b"IDAT", zlib.compress(rows, 9)),
        (b"IEND", b""),
    )
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + b"".join(
            struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
            for kind, body in chunks
        )
    )


def as_shown(state, faces, under=None):
    shown = np.zeros_like(faces[state]) if under is None else under
    for earlier in (*PAINTED_OVER.get(state, ()), state):
        shown = over(shown, faces[earlier])
    return shown


def settled(shown, on_screen, title):
    """The soft pixels Windows blends onto the title in several rounded steps, changed so that one gives the same."""
    fitted = shown.copy()
    alphas = np.arange(1, 255)
    for place in zip(*np.nonzero((shown[..., 3] > 0) & (shown[..., 3] < 255)), strict=True):
        through = title[place] * (255 - alphas[:, None]) / 255
        colours = on_screen[place] - np.rint(through).astype(int)
        clear = np.abs(through - np.rint(through)).max(axis=1) <= CLEAR_OF_HALF
        usable = clear & (colours >= 0).all(axis=1) & (colours <= alphas[:, None]).all(axis=1)
        if usable.any():
            nearest = np.where(usable, np.abs(alphas - shown[place][3]), 255).argmin()
            fitted[place] = (*colours[nearest], alphas[nearest])
    return fitted


@cache
def titles(folder):
    return [whole_title(half, TITLE_ROWS) for half in np.split(bitmap(folder, "FRAMECAPTION"), len(FRAME_STATES))]


def on_title(kind, state, faces, title):
    shown = as_shown(state, faces)
    if kind not in BUTTON_COLUMNS or state not in PAINTED_OVER:
        return shown
    height, width = shown.shape[:2]
    under = title[BUTTON_ROW:, BUTTON_COLUMNS[kind] :][:height, :width]
    return settled(shown, as_shown(state, faces, under)[..., :3], under[..., :3])


def import_captions(folder, output):
    for kind, face in CAPTIONS.items():
        strip, glyphs = bitmap(folder, face), bitmap(folder, f"{kind.upper()}GLYPH")
        height, side = strip.shape[0] // len(STATES), glyphs.shape[1]
        faces = {}
        for index, state in enumerate(STATES):
            shown = faces[state] = strip[index * height : (index + 1) * height]
            place = np.s_[GLYPH_PLACE : GLYPH_PLACE + side, GLYPH_PLACE : GLYPH_PLACE + side]
            shown[place] = over(shown[place], glyphs[index * side : (index + 1) * side])
        for state in STATES:
            title = titles(folder)["inactive" in state]
            save(on_title(kind, state, faces, title), output / f"{kind}-{state}.png")


def stretched(length, near, far, wanted, *, tie=0):
    """Which source line each wanted one shows: the ends stay, the middle repeats its nearest one. A pixel's centre
    between two source rows shows the earlier; between two columns, with tie=1, the later."""
    middle, room = length - near - far, wanted - near - far
    repeated = near + ((np.arange(room) * 2 + 1) * middle - 1 + tie) // (2 * room)
    return np.concatenate([np.arange(near), repeated, np.arange(length - far, length)])


def whole_title(title, rows):
    title = title[stretched(len(title), 9, 17, rows)]
    return title[:, stretched(title.shape[1], LEFT_CORNER, RIGHT_CORNER, WINDOW_WIDTH, tie=1)]


def frame_pieces(title, left, right, bottom, maximized):
    title, maximized = whole_title(title, TITLE_ROWS), whole_title(maximized, MAXIMIZED_ROWS)
    bottom = bottom[stretched(len(bottom), 2, 2, BORDER)]
    bottom = bottom[:, stretched(bottom.shape[1], 5, 5, WINDOW_WIDTH, tie=1)]
    left, right = (side[stretched(len(side), 0, 0, SIDE_ROWS)] for side in (left, right))
    return {
        "topleft": title[:, :LEFT_CORNER],
        "top": title[:, LEFT_CORNER:-RIGHT_CORNER],
        "topright": title[:, -RIGHT_CORNER:],
        "left": left[:, stretched(left.shape[1], 2, 2, BORDER, tie=1)],
        "right": right[:, stretched(right.shape[1], 2, 2, BORDER, tie=1)],
        "bottomleft": bottom[:, :LEFT_CORNER],
        "bottom": bottom[:, LEFT_CORNER:-RIGHT_CORNER],
        "bottomright": bottom[:, -RIGHT_CORNER:],
        "maximizedleft": maximized[:, :LEFT_CORNER],
        "maximized": maximized[:, LEFT_CORNER:-RIGHT_CORNER],
        "maximizedright": maximized[:, -RIGHT_CORNER:],
    }


def import_frames(folder, output):
    strips = [bitmap(folder, f"FRAME{part}") for part in ("CAPTION", "LEFT", "RIGHT", "BOTTOM", "MAXIMIZED")]
    for index, state in enumerate(FRAME_STATES):
        halves = [np.split(strip, len(FRAME_STATES))[index] for strip in strips]
        for piece, pixels in frame_pieces(*halves).items():
            save(pixels, output / f"frame-{state}-{piece}.png")


def import_controls(folder, output):
    for name, source in CONTROLS.items():
        save_unfiltered(bitmap(folder, source), output / f"{name}.png")


def import_panels(folder, output):
    for name, source in PANELS.items():
        save_unfiltered(bitmap(folder, source), output / f"{name}.png")
    arrows = np.concatenate([bitmap(folder, source) for source in MORE_ARROWS])
    save_unfiltered(arrows, output / "start-more-arrow.png")


def import_task_buttons(folder, output):
    frames = np.split(bitmap(folder, "TASKBANDBUTTON"), TASK_BUTTON_FRAMES)
    rows = stretched(len(frames[0]), TASK_BUTTON_TOP, TASK_BUTTON_BOTTOM, START_ROWS)
    for state, number in TASK_BUTTON_STATES.items():
        save(frames[number][rows], output / f"windows-xp-task-button-{state}.png")


def start_rows():
    """Windows makes the bitmap one row shorter than it is and shows what fits on the taskbar."""
    return np.delete(np.arange(START_ROWS + 1), START_ROW_LEFT_OUT)


def import_start(folder, output):
    strips = np.split(bitmap(folder, "STARTBUTTON"), len(START_STATES))
    for state, strip in zip(START_STATES, strips, strict=True):
        save(strip[start_rows()], output / f"windows-xp-start-{state}.png")


def resource(folder, file_name, number):
    """A bitmap resource as rows of straight RGBA; only one of 32 bits has an alpha of its own."""
    path = folder / file_name
    if not path.is_file():
        raise SystemExit(f"{folder} holds no {file_name}")
    command = ["wrestool", "-x", f"--type={BITMAP_RESOURCE}", f"--name={number}", str(path)]
    data = subprocess.run(command, check=False, capture_output=True).stdout
    if not data:
        raise SystemExit(f"{path} holds no bitmap {number}")
    start = struct.unpack_from("<I", data, 10)[0]
    width, height, _, depth = struct.unpack_from("<iiHH", data, 18)
    if depth == 32:
        rows = np.frombuffer(data, np.uint8, width * height * 4, start).reshape(height, width, 4)
        return rows[::-1][..., [2, 1, 0, 3]].astype(int)
    with Image.open(io.BytesIO(data)) as image:
        return np.asarray(image.convert("RGBA")).astype(int)


def keyed(picture):
    picture[(picture[..., :3] == MAGENTA).all(axis=2)] = 0
    return picture


def as_blended(picture, solid_lift=1):
    """The levels Windows adds to what is under a soft picture: rounded in 256ths, and one higher wherever it has any
    ink (not in the bright solid levels of the picture viewer's icons). A level above its alpha cannot be stored, so
    the alpha follows it."""
    alpha = picture[..., 3:]
    lift = np.where((alpha == 255) & (picture[..., :3] > 129), solid_lift, 1)
    drawn = np.where(alpha, (picture[..., :3] * alpha + 128 >> 8) + lift, 0)
    return np.concatenate([drawn, np.maximum(alpha, drawn.max(axis=2, keepdims=True))], axis=2)


def as_composed(picture):
    """The levels AlphaBlend adds: rounded down."""
    alpha = picture[..., 3:]
    return np.concatenate([picture[..., :3] * alpha // 255, alpha], axis=2)


def icon(folder, file_name, group, side):
    path = folder / file_name
    if not path.is_file():
        raise SystemExit(f"{folder} holds no {file_name}")
    spec = importlib.util.spec_from_file_location("icon_reader", Path(__file__).with_name("import-windows-7-icons.py"))
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    return np.asarray(reader.icon_frames(path, group)[side], dtype=int)


def import_wallpaper_icons(folder, output):
    for name, (file_name, group) in WALLPAPER_ICONS.items():
        solid_lift = 0 if file_name == "shimgvw.dll" else 1
        save(as_blended(icon(folder, file_name, group, 16), solid_lift), output / f"wallpaper-{name}-16px.png")


def import_recycle_bin(folder, output):
    save(as_composed(icon(folder, "shell32.dll", FULL_RECYCLE_BIN, 32)), output / "winxp-recycle-bin.png")


def import_start_flag(folder, output):
    save(as_blended(resource(folder, "explorer.exe", 143)), output / "windows-xp-start-flag.png")


def import_explorer_flag(folder, output):
    save(resource(folder, "shell32.dll", 240)[:FLAG_SIDE], output / "windows-xp-explorer-flag.png")


def import_shut_down_flag(folder, output):
    save(resource(folder, "msgina.dll", 20143), output / "windows-xp-shut-down-flag.png")


def import_monitor(folder, output):
    save(keyed(resource(folder, "themeui.dll", 126)), output / "monitor.png")


def import_shut_down_panel(folder, output):
    save(resource(folder, "msgina.dll", 20142), output / "windows-xp-shut-down-panel.png")


def import_welcome(folder, output):
    save(keyed(resource(folder, "logonui.exe", 107)), output / "windows-xp-welcome-turn-off.png")


def import_task_headers(folder, output):
    for name, (header, first_arrow) in TASK_HEADERS.items():
        arrows = [resource(folder, "shellstyle.dll", first_arrow + state) for state in range(TASK_ARROW_STATES)]
        save_unfiltered(keyed(resource(folder, "shellstyle.dll", header)), output / f"task-header-{name}.png")
        save_unfiltered(as_composed(np.concatenate(arrows)), output / f"task-arrow-{name}.png")


def import_watermark(folder, output):
    save(resource(folder, "shellstyle.dll", 26), output / "category-watermark.png")


IMPORTERS = {
    "captions": import_captions,
    "frames": import_frames,
    "controls": import_controls,
    "panels": import_panels,
    "task-buttons": import_task_buttons,
    "start": import_start,
    "start-flag": import_start_flag,
    "explorer-flag": import_explorer_flag,
    "shut-down-flag": import_shut_down_flag,
    "monitor": import_monitor,
    "wallpaper-icons": import_wallpaper_icons,
    "recycle-bin": import_recycle_bin,
    "shut-down-panel": import_shut_down_panel,
    "welcome": import_welcome,
    "task-headers": import_task_headers,
    "watermark": import_watermark,
}


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in IMPORTERS:
        raise SystemExit(__doc__)
    destination = Path(sys.argv[3])
    destination.mkdir(parents=True, exist_ok=True)
    IMPORTERS[sys.argv[1]](Path(sys.argv[2]), destination)
