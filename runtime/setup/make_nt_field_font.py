"""Build a Tahoma strike from locally imported Tahoma: the 8-point one Windows XP links into a field, at 120 or
96 DPI, 2000's for its sign-in, the bold one of a 96 DPI caption, or XP's 120 DPI menu font, whose 11 pixel height
scales to 14."""

import argparse
from pathlib import Path

from make_nt_task_font import make_tahoma_strike, native_strike

STRIKES = {
    "field": ("Chicago95 Windows XP Tahoma 120 DPI", 13, 120),
    "field-96": ("Chicago95 Windows XP Tahoma 96 DPI", 11, 96),
    "field-2000": ("Chicago95 Windows 2000 Tahoma 96 DPI", 11, 96),
    "caption-96": ("Chicago95 Windows XP Tahoma 96 DPI", 11, 96),
    "menu": ("Chicago95 Windows XP Menu 120 DPI", 14, 120),
}


def make_field_font(source, destination, strike="field"):
    family, size, dpi = STRIKES[strike]
    if strike != "menu":
        return make_tahoma_strike(source, destination, family, size, strike == "caption-96", dpi=dpi)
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
