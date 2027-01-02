"""Freeze Windows XP's 96 DPI caption face from locally imported Trebuchet Bold.

GDI grid-fits a glyph across the pixel as well as up it. FreeType's version 35 interpreter still does, but no toolkit
asks for it: the outlines it fits at 13 pixels become a font of their own.

GDI then smooths with 4 by 4 samples a pixel and a contrast of its own, one for light lettering and one for dark. Each
glyph holds, beside its outline, a box for every pixel that covers just as much of it as GDI would ink. Its program
shows the boxes at 13 pixels and the outline at every other size. Qt runs these programs; GTK does not, and takes the
same pixels from a picture of each glyph at 13 pixels.
"""

import argparse
import ctypes
import os
from ctypes.util import find_library
from itertools import batched, product
from pathlib import Path

from font_strikes import save_font
from fontTools.ttLib import TTFont, TTLibError, newTable
from fontTools.ttLib.tables import E_B_L_C_ as strikes
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.BitmapGlyphMetrics import SmallGlyphMetrics
from fontTools.ttLib.tables.E_B_D_T_ import ebdt_bitmap_format_1
from fontTools.ttLib.tables.ttProgram import Program

FAMILIES = {"caption": "Chicago95 Windows XP Caption 96 DPI", "shadow": "Chicago95 Windows XP Caption Shadow 96 DPI"}
# What GDI inks of a pixel with 0 to 16 samples inside the letter, of 255, read off five guest captures.
INK = {
    "caption": (0, 0, 104, 124, 140, 154, 167, 178, 189, 199, 208, 217, 225, 233, 240, 248, 255),
    "shadow": (0, 0, 14, 23, 31, 39, 48, 57, 65, 77, 89, 100, 114, 132, 151, 179, 255),
}
SAMPLES = 4
PIXELS = 13
GRID = 64
CHARACTERS = (*range(32, 127), *range(160, 384), *range(0x370, 0x530), *range(0x2010, 0x2040), 0x20AC, 0x2122)
LOAD_NO_BITMAP = 8
PIXEL_MODE_MONO = 1
# FreeType ignores sideways moves unless a font declares itself made for smoothing, and runs no program at all where
# this one has fewer than 8 bytes: the last four instructions do nothing.
SIDEWAYS_MOVES_ALLOWED = ["PUSHB[ ] 4 3", "INSTCTRL[ ]", *["PUSHB[ ] 0", "POP[ ]"] * 2]
POINTS_A_PUSH = 100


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
    return freetype, library, face


def sampled_pixels(freetype, library, outline):
    """How many of each pixel's 16 samples the outline covers, by the pixel's lower left corner."""
    points = [outline.points[index] for index in range(outline.point_count)]
    left, bottom = (min(getattr(point, axis) for point in points) // GRID for axis in "xy")
    right, top = (max(getattr(point, axis) for point in points) // GRID + 1 for axis in "xy")
    enlarged = (Vector * len(points))(
        *(Vector((point.x - left * GRID) * SAMPLES, (point.y - bottom * GRID) * SAMPLES) for point in points)
    )
    shape = Outline.from_buffer_copy(outline)
    shape.points = ctypes.cast(enlarged, ctypes.POINTER(Vector))
    width, height = (right - left) * SAMPLES, (top - bottom) * SAMPLES
    pitch = (width + 7) // 8
    buffer = ctypes.create_string_buffer(pitch * height)
    bitmap = Bitmap(height, width, pitch, ctypes.addressof(buffer), 2, PIXEL_MODE_MONO)
    if freetype.FT_Outline_Get_Bitmap(library, ctypes.byref(shape), ctypes.byref(bitmap)):
        raise ValueError("FreeType cannot draw an outline")
    counts = {}
    for row, column in product(range(height), range(width)):
        if buffer.raw[row * pitch + column // 8] >> (7 - column % 8) & 1:
            pixel = left + column // SAMPLES, top - 1 - row // SAMPLES
            counts[pixel] = counts.get(pixel, 0) + 1
    return counts


def box(left, bottom, width, height):
    return [(left, bottom), (left, bottom + height), (left + width, bottom + height), (left + width, bottom)]


def boxes_in_pixel(left, bottom, ink):
    """Boxes that cover as much of a pixel as FreeType needs for this level: whole rows and a part of the next."""
    area = GRID**2 if ink == 255 else (2 * ink + 1) * GRID**2 // 512
    rows, rest = divmod(area, GRID)
    whole, part = box(left, bottom, GRID, rows), box(left, bottom + rows, rest, 1)
    return [whole] * bool(rows) + [part] * bool(rest)


def pixel_boxes(counts, inks):
    return [
        drawn
        for (column, row), samples in sorted(counts.items())
        for drawn in boxes_in_pixel(column * GRID, row * GRID, inks[samples])
        if inks[samples]
    ]


def place_points(places):
    """Instructions that put each numbered point at a place of its own, in 64ths of a pixel."""
    program = []
    for axis, sideways in ((0, 1), (1, 0)):
        program.append(f"SVTCA[{sideways}]")
        for some in batched(places.items(), POINTS_A_PUSH):
            values = [value for point, place in some for value in (point, place[axis])]
            program.append("PUSH[ ] " + " ".join(map(str, values)))
            program += ["SCFS[ ]"] * len(some)
    return program


def caption_glyph(outline, boxes):
    glyph = Glyph()
    glyph.numberOfContours = outline.contour_count
    if not outline.contour_count:
        return glyph
    points = [outline.points[index] for index in range(outline.point_count)]
    shape = [(point.x, point.y) for point in points]
    corners = [corner for drawn in boxes for corner in drawn]
    glyph.numberOfContours += len(boxes)
    # The boxes wait folded up on the outline's first point.
    glyph.coordinates = GlyphCoordinates(shape + [shape[0]] * len(corners))
    glyph.flags = bytearray([*(outline.tags[index] & 1 for index in range(len(shape))), *[1] * len(corners)])
    glyph.endPtsOfContours = [
        *(outline.contours[index] for index in range(outline.contour_count)),
        *range(len(shape) + 3, len(shape) + len(corners), 4),
    ]
    glyph.program = Program()
    folded = corners[0] if corners else shape[0]
    places = dict(enumerate([folded] * len(shape) + corners))
    glyph.program.fromAssembly(["MPPEM[ ]", f"PUSHB[ ] {PIXELS}", "EQ[ ]", "IF[ ]", *place_points(places), "EIF[ ]"])
    return glyph


def allow_programs(font):
    font["prep"] = newTable("prep")
    font["prep"].program = Program()
    font["prep"].program.fromAssembly(SIDEWAYS_MOVES_ALLOWED)
    font["maxp"].maxStackElements = 2 * POINTS_A_PUSH
    glyphs = [font["glyf"][name] for name in font.getGlyphOrder()]
    font["maxp"].maxSizeOfInstructions = max(len(g.program.getBytecode()) for g in glyphs if g.numberOfContours)


def glyph_picture(font, counts, inks, advance):
    """The glyph's pixels from the top row down; a blank one where it has none."""
    pixels = counts or {(0, 0): 0}
    columns, rows = ([place[axis] for place in pixels] for axis in (0, 1))
    left, top = min(columns), max(rows)
    picture = ebdt_bitmap_format_1(b"", font)
    picture.metrics = metrics = SmallGlyphMetrics()
    metrics.width, metrics.height = max(columns) - left + 1, top - min(rows) + 1
    metrics.BearingX, metrics.BearingY, metrics.Advance = left, top + 1, advance // GRID
    picture.imageData = bytes(
        inks[pixels.get((left + column, top - row), 0)]
        for row, column in product(range(metrics.height), range(metrics.width))
    )
    return picture


def line_metrics(font):
    line = strikes.SbitLineMetrics()
    for field in strikes.sstruct.getformat(strikes.sbitLineMetricsFormat)[1]:
        setattr(line, field, 0)
    line.ascender, line.descender = font["hhea"].ascent // GRID, font["hhea"].descent // GRID
    return line


def add_pictures(font, samples, inks):
    names = font.getGlyphOrder()
    pictures = {name: glyph_picture(font, samples[name], inks, font["hmtx"][name][0]) for name in names}
    font["EBDT"], font["EBLC"] = newTable("EBDT"), newTable("EBLC")
    font["EBDT"].version = font["EBLC"].version = 2.0
    font["EBDT"].strikeData = [pictures]
    places = strikes.eblc_index_sub_table_1(b"", font)
    places.names, places.indexFormat, places.imageFormat = names, 1, 1
    strike = strikes.Strike()
    strike.indexSubTables = [places]
    size = strike.bitmapSizeTable
    size.hori = size.vert = line_metrics(font)
    size.hori.widthMax = max(picture.metrics.width for picture in pictures.values())
    size.ppemX = size.ppemY = PIXELS
    size.colorRef, size.bitDepth, size.flags = 0, 8, 1
    font["EBLC"].strikes = [strike]


def make_caption_font(source, destination, shade="caption"):
    with TTFont(source) as font:
        cmap = font.getBestCmap()
        characters = {code: cmap[code] for code in CHARACTERS if code in cmap}
        indices = {name: font.getGlyphID(name) for name in (".notdef", *characters.values())}
        copyright_text = font["name"].getDebugName(0) or ""
        em = font["head"].unitsPerEm
        top, bottom = (round(side * PIXELS / em) * GRID for side in (font["hhea"].ascent, font["hhea"].descent))
    freetype, library, face = open_face(source)
    glyphs, metrics, samples = {}, {}, {}
    for name, index in indices.items():
        if freetype.FT_Load_Glyph(face, index, LOAD_NO_BITMAP):
            raise ValueError(f"FreeType cannot load {name} from {source}")
        slot = face.contents.slot.contents
        outline = slot.outline
        samples[name] = sampled_pixels(freetype, library, outline) if outline.contour_count else {}
        glyphs[name] = caption_glyph(outline, pixel_boxes(samples[name], INK[shade]))
        left = min((x for x, _ in glyphs[name].coordinates), default=0) if outline.contour_count else 0
        metrics[name] = slot.advance.x, left
    family = FAMILIES[shade]
    save_font(destination, family, True, glyphs, characters, metrics, PIXELS * GRID, top, bottom, GRID, copyright_text)
    with TTFont(destination) as font:
        allow_programs(font)
        add_pictures(font, samples, INK[shade])
        font.save(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("shade", nargs="?", choices=INK, default="caption", help="light lettering or its shadow")
    args = parser.parse_args()
    try:
        make_caption_font(args.source, args.destination, args.shade)
    except TTLibError as error:
        parser.error(f"{args.source} is not a font: {error}")
    except (OSError, ValueError) as error:
        parser.error(str(error))
