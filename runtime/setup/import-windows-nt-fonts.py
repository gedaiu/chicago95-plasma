#!/usr/bin/env python3
"""Install local UI fonts from a Windows 2000, XP, or 7 Fonts directory."""

import argparse
import os
import shutil
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont

FILES = {
    "2000": ("tahoma.ttf", "tahomabd.ttf"),
    "xp": ("tahoma.ttf", "tahomabd.ttf", "trebuc.ttf", "trebucbd.ttf"),
    "7": ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf"),
}
OPTIONAL = {
    "xp": ("trebucit.ttf", "trebucbi.ttf", "arial.ttf", "arialbi.ttf"),
    "7": ("segoeuil.ttf", "seguisb.ttf"),
}


def rename_family(font, family):
    style = "Bold" if font["OS/2"].usWeightClass >= 700 else "Regular"
    values = {
        1: family,
        3: f"{family} {style}",
        4: f"{family} {style}",
        6: f"{family.replace(' ', '')}-{style}",
        16: family,
        21: family,
    }
    for record in font["name"].names:
        if record.nameID in values:
            record.string = values[record.nameID]


def install_font(source, destination, edition):
    if edition != "2000":
        shutil.copyfile(source, destination)
        return
    # XP ships a different version of Tahoma. Give 2000's face its own
    # family so applications can select it without replacing XP's font.
    with TTFont(source) as font:
        rename_family(font, "Chicago95 Windows 2000 Tahoma")
        font.save(destination)


def space_in_whole_pixels(font, size):
    """Windows' letter widths at one pixel size, which it reads from a table GTK ignores; it does not kern dialogs."""
    pixel = font["head"].unitsPerEm / size
    widths = font["hdmx"].hdmx.get(size, {}) if "hdmx" in font else {}
    for glyph, pixels in widths.items():
        font["hmtx"][glyph] = (round(pixels * pixel), font["hmtx"][glyph][1])
    if "GPOS" in font:
        del font["GPOS"]


def install_stock_font(source, destination):
    """Windows 7's stock dialog font on the 11 and 2 pixels its VDMX table sets for the 11-pixel size, which
    FreeType does not read."""
    with TTFont(source) as font:
        rename_family(font, "Chicago95 Windows 7 MS Sans Serif")
        em = font["head"].unitsPerEm
        font["hhea"].ascent = font["OS/2"].usWinAscent = em
        font["OS/2"].usWinDescent = round(2 * em / 11)
        font["hhea"].descent = -font["OS/2"].usWinDescent
        font["hhea"].lineGap = 0
        space_in_whole_pixels(font, 11)
        font.save(destination)


def move_left(font, units):
    for name in font.getGlyphOrder():
        glyph = font["glyf"][name]
        if glyph.isComposite() or not glyph.numberOfContours:
            continue
        glyph.coordinates.translate((-units, 0))
        glyph.recalcBounds(font["glyf"])
        advance, bearing = font["hmtx"][name]
        font["hmtx"][name] = (advance, bearing - units)


def install_dialog_font(source, destination, family, size, pixels_left=0):
    with TTFont(source) as font:
        rename_family(font, family)
        space_in_whole_pixels(font, size)
        move_left(font, round(pixels_left * font["head"].unitsPerEm / size))
        font.save(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition", choices=FILES)
    parser.add_argument("fonts", type=Path, help="local folder with the original TTF files")
    args = parser.parse_args()
    try:
        sources = {path.name.lower(): path for path in args.fonts.iterdir()}
        required = FILES[args.edition]
        missing = set(required) - sources.keys()
        if missing:
            raise ValueError(f"Missing font files: {', '.join(sorted(missing))}")
        files = (*required, *(name for name in OPTIONAL.get(args.edition, ()) if name in sources))
        data_home = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local/share"))
        destination = data_home / "fonts" / "Chicago95" / f"Windows{args.edition.upper()}"
        destination.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=destination) as scratch:
            for name in files:
                install_font(sources[name], Path(scratch) / name, args.edition)
            if args.edition == "xp" and "sserife.fon" in sources:
                from font_strikes import ansi_strike, write_font

                strike = ansi_strike(sources["sserife.fon"], 96)
                destination_font = Path(scratch) / "ClassicMenu-96.ttf"
                write_font(strike, destination_font, "Chicago95 Windows XP MS Sans Serif", 96, False)
            if args.edition == "7":
                segoe, tahoma = (Path(scratch) / f"{name}-96-Regular.ttf" for name in ("Segoe-UI", "Tahoma"))
                install_dialog_font(sources["segoeui.ttf"], segoe, "Chicago95 Windows 7 Segoe UI", 12)
                if "tahoma.ttf" in sources:
                    install_dialog_font(
                        sources["tahoma.ttf"], tahoma, "Chicago95 Windows 7 Tahoma", 11, pixels_left=0.5
                    )
                if "micross.ttf" in sources:
                    install_stock_font(sources["micross.ttf"], Path(scratch) / "MS-Sans-Serif-96-Regular.ttf")
            if args.edition in ("2000", "xp"):
                from make_nt_task_font import make_task_font

                make_task_font(sources["tahomabd.ttf"], Path(scratch) / "Taskbar-120-Bold.ttf", args.edition.upper())
            if args.edition == "xp":
                from make_nt_field_font import make_field_font

                make_field_font(sources["tahoma.ttf"], Path(scratch) / "Tahoma-120-Regular.ttf")
                make_field_font(sources["tahoma.ttf"], Path(scratch) / "Menu-120-Regular.ttf", "menu")
                from make_nt_caption_font import make_caption_font

                make_caption_font(sources["trebucbd.ttf"], Path(scratch) / "Caption-96-Bold.ttf")
                make_caption_font(sources["trebucbd.ttf"], Path(scratch) / "Caption-Shadow-96-Bold.ttf", "shadow")
            for path in Path(scratch).iterdir():
                path.replace(destination / path.name)
    except (OSError, ValueError, struct.error) as error:
        parser.error(str(error))
    print(destination)


if __name__ == "__main__":
    main()
