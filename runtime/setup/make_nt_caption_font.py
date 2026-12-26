"""Freeze Windows XP's 96 DPI caption face from locally imported Trebuchet Bold.

GDI grid-fits a glyph across the pixel as well as up it. FreeType's version 35 interpreter still does, but no toolkit
asks for it: the outlines it fits at 13 pixels become a font of their own, drawn without further hinting.
"""

import argparse
import ctypes
import os
from ctypes.util import find_library
from pathlib import Path

from font_strikes import save_font
from fontTools.ttLib import TTFont, TTLibError
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program

FAMILY = "Chicago95 Windows XP Caption 96 DPI"
PIXELS = 13
GRID = 64
CHARACTERS = (*range(32, 127), *range(160, 384), *range(0x370, 0x530), *range(0x2010, 0x2040), 0x20AC, 0x2122)
LOAD_NO_BITMAP = 8


class Vector(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class Outline(ctypes.Structure):
    _fields_ = [
        ("contour_count", ctypes.c_ushort),
        ("point_count", ctypes.c_ushort),
        ("points", ctypes.POINTER(Vector)),
        ("tags", ctypes.POINTER(ctypes.c_ubyte)),
        ("contours", ctypes.POINTER(ctypes.c_ushort)),
        ("flags", ctypes.c_int),
    ]


class Bitmap(ctypes.Structure):
    _fields_ = [
        ("rows", ctypes.c_uint),
        ("width", ctypes.c_uint),
        ("pitch", ctypes.c_int),
        ("buffer", ctypes.c_void_p),
        ("grays", ctypes.c_ushort),
        ("pixel_mode", ctypes.c_ubyte),
        ("palette_mode", ctypes.c_ubyte),
        ("palette", ctypes.c_void_p),
    ]


class Slot(ctypes.Structure):
    _fields_ = [
        ("library", ctypes.c_void_p),
        ("face", ctypes.c_void_p),
        ("next", ctypes.c_void_p),
        ("glyph_index", ctypes.c_uint),
        ("generic", ctypes.c_void_p * 2),
        ("metrics", ctypes.c_long * 8),
        ("linear_advances", ctypes.c_long * 2),
        ("advance", Vector),
        ("format", ctypes.c_int),
        ("bitmap", Bitmap),
        ("bitmap_left", ctypes.c_int),
        ("bitmap_top", ctypes.c_int),
        ("outline", Outline),
    ]


class Face(ctypes.Structure):
    _fields_ = [
        ("counts", ctypes.c_long * 5),
        ("names", ctypes.c_void_p * 2),
        ("size_count", ctypes.c_int),
        ("sizes", ctypes.c_void_p),
        ("charmap_count", ctypes.c_int),
        ("charmaps", ctypes.c_void_p),
        ("generic", ctypes.c_void_p * 2),
        ("bounds", ctypes.c_long * 4),
        ("design", ctypes.c_short * 8),
        ("slot", ctypes.POINTER(Slot)),
    ]


def open_face(source):
    os.environ["FREETYPE_PROPERTIES"] = "truetype:interpreter-version=35"
    freetype = ctypes.CDLL(find_library("freetype") or "libfreetype.so.6")
    library, face = ctypes.c_void_p(), ctypes.POINTER(Face)()
    failed = (
        freetype.FT_Init_FreeType(ctypes.byref(library))
        or freetype.FT_New_Face(library, os.fsencode(source), ctypes.c_long(0), ctypes.byref(face))
        or freetype.FT_Set_Pixel_Sizes(face, 0, PIXELS)
    )
    if failed:
        raise ValueError(f"FreeType cannot open {source}")
    return freetype, face


def frozen_glyph(outline):
    glyph = Glyph()
    glyph.numberOfContours = outline.contour_count
    if not outline.contour_count:
        return glyph
    points = [outline.points[index] for index in range(outline.point_count)]
    glyph.coordinates = GlyphCoordinates([(point.x, point.y) for point in points])
    glyph.flags = bytearray(outline.tags[index] & 1 for index in range(outline.point_count))
    glyph.endPtsOfContours = [outline.contours[index] for index in range(outline.contour_count)]
    glyph.program = Program()
    glyph.program.fromBytecode(b"")
    return glyph


def make_caption_font(source, destination):
    with TTFont(source) as font:
        cmap = font.getBestCmap()
        characters = {code: cmap[code] for code in CHARACTERS if code in cmap}
        indices = {name: font.getGlyphID(name) for name in (".notdef", *characters.values())}
        copyright_text = font["name"].getDebugName(0) or ""
        em = font["head"].unitsPerEm
        top, bottom = (round(side * PIXELS / em) * GRID for side in (font["hhea"].ascent, font["hhea"].descent))
    freetype, face = open_face(source)
    glyphs, metrics = {}, {}
    for name, index in indices.items():
        if freetype.FT_Load_Glyph(face, index, LOAD_NO_BITMAP):
            raise ValueError(f"FreeType cannot load {name} from {source}")
        slot = face.contents.slot.contents
        glyphs[name] = frozen_glyph(slot.outline)
        left = min((x for x, _ in glyphs[name].coordinates), default=0) if slot.outline.contour_count else 0
        metrics[name] = slot.advance.x, left
    save_font(destination, FAMILY, True, glyphs, characters, metrics, PIXELS * GRID, top, bottom, GRID, copyright_text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        make_caption_font(args.source, args.destination)
    except TTLibError as error:
        parser.error(f"{args.source} is not a font: {error}")
    except (OSError, ValueError) as error:
        parser.error(str(error))
