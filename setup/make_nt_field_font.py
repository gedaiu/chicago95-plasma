"""Build the 8-point, 120 DPI Tahoma strike Windows XP links into a field, from locally imported Tahoma."""

import argparse
from pathlib import Path

from make_nt_task_font import make_tahoma_strike

FAMILY = "Chicago95 Windows XP Tahoma 120 DPI"


def make_field_font(source, destination):
    return make_tahoma_strike(source, destination, FAMILY, 13, False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    make_field_font(args.source, args.destination)
