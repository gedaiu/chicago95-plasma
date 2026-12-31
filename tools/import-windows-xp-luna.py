#!/usr/bin/env python3
"""Import the bitmaps Windows XP's Luna draws window frames and controls from at 100% scale.

Usage: import-windows-xp-luna.py KIND FOLDER OUTPUT

FOLDER holds the images of luna.msstyles as BLUE_<NAME>_BMP.png, as the QuickXP project extracts them
(github.com/freitagdavid/QuickXP, themes/luna).

The kinds:
  captions  the window buttons with their symbols, in eight states
  frames    the window frame in eight pieces, active and inactive: the title 30 rows high, the borders 4 pixels wide

Magenta is transparent. Windows multiplies a colour by its alpha rounding down, then rounds the blend: a picture holds
the colours for which a single, rounded multiplication draws the same levels.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

MAGENTA = (255, 0, 255)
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
CAPTIONS = {
    "minimize": "CAPTIONBUTTON",
    "maximize": "CAPTIONBUTTON",
    "restore": "CAPTIONBUTTON",
    "help": "CAPTIONBUTTON",
    "close": "CLOSEBUTTON",
}
FRAME_STATES = ("active", "inactive")
TITLE_ROWS, BORDER = 30, 4
LEFT_CORNER, MIDDLE, RIGHT_CORNER = 28, 48, 35
# The bottom border has narrower corners than the title, and stretches between them with the window.
TYPICAL_WINDOW_WIDTH = 480


def bitmap(folder, name):
    path = folder / f"BLUE_{name}_BMP.png"
    if not path.is_file():
        raise SystemExit(f"{folder} holds no {path.name}")
    with Image.open(path) as image:
        pixels = np.asarray(image.convert("RGBA")).astype(int)
    pixels[(pixels[..., :3] == MAGENTA).all(axis=2)] = 0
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


def as_shown(state, faces):
    shown = np.zeros_like(faces[state])
    for earlier in (*PAINTED_OVER.get(state, ()), state):
        shown = over(shown, faces[earlier])
    return shown


def import_captions(folder, output):
    for kind, face in CAPTIONS.items():
        strip, glyphs = bitmap(folder, face), bitmap(folder, f"{kind.upper()}GLYPH")
        height, side = strip.shape[0] // len(STATES), glyphs.shape[1]
        faces = {}
        for index, state in enumerate(STATES):
            face = faces[state] = strip[index * height : (index + 1) * height]
            place = np.s_[GLYPH_PLACE : GLYPH_PLACE + side, GLYPH_PLACE : GLYPH_PLACE + side]
            face[place] = over(face[place], glyphs[index * side : (index + 1) * side])
        for state in STATES:
            save(as_shown(state, faces), output / f"{kind}-{state}.png")


def stretched(length, near, far, wanted):
    """Which source row or column each wanted one shows: the ends stay, the middle repeats its nearest one."""
    middle, room = length - near - far, wanted - near - far
    repeated = near + (np.arange(room) * 2 + 1) * middle // (2 * room)
    return np.concatenate([np.arange(near), repeated, np.arange(length - far, length)])


def frame_pieces(title, left, right, bottom):
    title = title[stretched(len(title), 9, 17, TITLE_ROWS)]
    bottom = bottom[stretched(len(bottom), 2, 2, BORDER)]
    whole_bottom = bottom[:, stretched(bottom.shape[1], 5, 5, TYPICAL_WINDOW_WIDTH)]
    between = np.linspace(LEFT_CORNER, TYPICAL_WINDOW_WIDTH - RIGHT_CORNER - 1, MIDDLE).astype(int)
    return {
        "topleft": title[:, :LEFT_CORNER],
        "top": title[:, stretched(title.shape[1], LEFT_CORNER, RIGHT_CORNER, LEFT_CORNER + MIDDLE + RIGHT_CORNER)][
            :, LEFT_CORNER:-RIGHT_CORNER
        ],
        "topright": title[:, -RIGHT_CORNER:],
        "left": left[:, stretched(left.shape[1], 2, 2, BORDER)],
        "right": right[:, stretched(right.shape[1], 2, 2, BORDER)],
        "bottomleft": whole_bottom[:, :LEFT_CORNER],
        "bottom": whole_bottom[:, between],
        "bottomright": whole_bottom[:, -RIGHT_CORNER:],
    }


def import_frames(folder, output):
    strips = [bitmap(folder, f"FRAME{part}") for part in ("CAPTION", "LEFT", "RIGHT", "BOTTOM")]
    for index, state in enumerate(FRAME_STATES):
        halves = [np.split(strip, len(FRAME_STATES))[index] for strip in strips]
        for piece, pixels in frame_pieces(*halves).items():
            save(pixels, output / f"frame-{state}-{piece}.png")


IMPORTERS = {"captions": import_captions, "frames": import_frames}


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in IMPORTERS:
        raise SystemExit(__doc__)
    destination = Path(sys.argv[3])
    destination.mkdir(parents=True, exist_ok=True)
    IMPORTERS[sys.argv[1]](Path(sys.argv[2]), destination)
