#!/usr/bin/env python3
"""Draws one 8x8 tile of a desktop pattern: set bits black, the rest in the background colour.

python3 setup/background_pattern.py diagonal "#008080" pattern.png
"""

import sys

from PySide6.QtGui import QColor, QImage

TILE_SIZE = 8
# Windows 95's own patterns, as CONTROL.INI lists them: 98 ships the same nineteen.
WINDOWS_PATTERNS = {
    "bricks": [187, 95, 174, 93, 186, 117, 234, 245],
    "buttons": [170, 125, 198, 71, 198, 127, 190, 85],
    "cargo-net": [120, 49, 19, 135, 225, 200, 140, 30],
    "circuits": [82, 41, 132, 66, 148, 41, 66, 132],
    "cobblestones": [40, 68, 146, 171, 214, 108, 56, 16],
    "colosseum": [130, 1, 1, 1, 171, 85, 170, 85],
    "daisies": [30, 140, 216, 253, 191, 27, 49, 120],
    "dizzy": [62, 7, 225, 7, 62, 112, 195, 112],
    "field-effect": [86, 89, 166, 154, 101, 149, 106, 169],
    "key": [254, 2, 250, 138, 186, 162, 190, 128],
    "live-wire": [239, 239, 14, 254, 254, 254, 224, 239],
    "plaid": [240, 240, 240, 240, 170, 85, 170, 85],
    "rounder": [215, 147, 40, 215, 40, 147, 213, 215],
    "scales": [225, 42, 37, 146, 85, 152, 62, 247],
    "stone": [174, 77, 239, 255, 8, 77, 174, 77],
    "thatches": [248, 116, 34, 71, 143, 23, 34, 113],
    "tile": [69, 130, 1, 0, 1, 130, 69, 170],
    "triangles": [135, 7, 6, 4, 0, 247, 231, 199],
    "waffles-revenge": [77, 154, 8, 85, 239, 154, 77, 154],
}
PATTERNS = {
    **WINDOWS_PATTERNS,
    "checks": [0xF0, 0xF0, 0xF0, 0xF0, 0x0F, 0x0F, 0x0F, 0x0F],
    "diagonal": [0x80, 0x40, 0x20, 0x10, 0x08, 0x04, 0x02, 0x01],
    "grid": [0xFF, 0x80, 0x80, 0x80, 0x80, 0x80, 0x80, 0x80],
    "dots": [0xAA, 0x00, 0xAA, 0x00, 0xAA, 0x00, 0xAA, 0x00],
}


def pattern_png(rows, colour, path):
    tile = QImage(TILE_SIZE, TILE_SIZE, QImage.Format_RGB32)
    tile.fill(QColor(colour))
    for y, row in enumerate(rows):
        for x in range(TILE_SIZE):
            if row & (0x80 >> x):
                tile.setPixelColor(x, y, QColor("black"))
    if not tile.save(str(path)):
        raise SystemExit(f"cannot write {path}")


if __name__ == "__main__":
    pattern_png(PATTERNS.get(sys.argv[1], PATTERNS["checks"]), sys.argv[2], sys.argv[3])
