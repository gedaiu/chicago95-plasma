"""Build the 120 DPI taskbar title face from the user's imported Tahoma Bold."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from font_strikes import save_font, strike_glyph
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from PIL import ImageFont


def make_tahoma_strike(source, destination, family, size, bold, *, dialog=False, native_glyphs=None, dpi=120):
    # GDI uses Tahoma's pixel-specific advances from hdmx and its monochrome glyphs.
    grid = 64
    em = 11 * dpi * grid // 96
    raster = ImageFont.truetype(str(source), size)
    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    metrics = {".notdef": (em, 0)}
    characters = {}
    with TTFont(source) as font:
        widths = font["hdmx"].hdmx.get(size) if "hdmx" in font else None
        if widths is None:
            return False
        cmap = font.getBestCmap()
        copyright_text = font["name"].getDebugName(0) or ""
        for code in (*range(32, 127), *range(160, 256), 0x2026, 0x25CF):
            name = cmap.get(code)
            if name is None:
                continue
            characters[code] = name
            if name in glyphs:
                continue
            mask, (left, top) = raster.getmask2(chr(code), mode="1", anchor="ls")
            # GDI preserves nonnegative design bearings when grid fitting a glyph.
            if dialog and font["hmtx"][name][1] >= 0:
                left = max(left, 0)
            width, height = mask.size
            pixels = {(left + x, -top - y - 1) for y in range(height) for x in range(width) if mask[y * width + x]}
            advance = widths[name]
            native = (native_glyphs or {}).get(f"{code:04X}")
            if native:
                width, left, top, advance, rows = native
                pixels = {
                    (left + x, top - y - 1)
                    for y, row in enumerate(rows)
                    for x in range(width)
                    if row & (1 << (width - x - 1))
                }
            glyphs[name], metrics[name] = strike_glyph(pixels, advance, grid)
    with TemporaryDirectory(dir=destination.parent) as scratch:
        path = Path(scratch) / destination.name
        descent = 3 if dpi == 120 else 2
        save_font(
            path, family, bold, glyphs, characters, metrics, em, size * grid, -descent * grid, grid, copyright_text
        )
        path.replace(destination)
    return True


def native_strike(source, table):
    """Match measured GDI monochrome glyphs to the imported font's outlines and hinting."""
    tables = ("glyf", "prep", "fpgm", "hdmx")
    with TTFont(source) as font:
        if not all(tag in font for tag in tables):
            return {}
        digest = hashlib.sha256(b"".join(font.getTableData(tag) for tag in tables))
    return json.loads(Path(__file__).with_name(table).read_text()).get(digest.hexdigest(), {})


def make_task_font(source, destination, edition):
    return make_tahoma_strike(
        source,
        destination,
        f"Chicago95 Windows {edition} Taskbar 120 DPI",
        14,
        True,
        native_glyphs=native_strike(source, "tahoma-bold-taskbar-strikes.json"),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("edition", choices=("2000", "XP"))
    args = parser.parse_args()
    make_task_font(args.source, args.destination, args.edition)
