"""Build a 120 DPI Tahoma strike of Windows XP from locally imported Tahoma: the 8-point one it links into a field,
or its menu font, whose 11 pixel height scales to 14."""

import argparse
from pathlib import Path

from make_nt_task_font import make_tahoma_strike, native_strike

STRIKES = {
    "field": ("Chicago95 Windows XP Tahoma 120 DPI", 13),
    "menu": ("Chicago95 Windows XP Menu 120 DPI", 14),
}


def make_field_font(source, destination, strike="field"):
    family, size = STRIKES[strike]
    if strike != "menu":
        return make_tahoma_strike(source, destination, family, size, False)
    # GDI keeps the bearings of v and y, and closes the bowl of g one pixel later than FreeType.
    measured = native_strike(source, "tahoma-menu-strikes.json")
    return make_tahoma_strike(source, destination, family, size, False, dialog=True, native_glyphs=measured)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("strike", nargs="?", default="field", choices=STRIKES)
    args = parser.parse_args()
    make_field_font(args.source, args.destination, args.strike)
