#!/usr/bin/env python3
"""Install local MS Sans Serif strikes from a Windows 95 or 98 Fonts directory."""

import argparse
import os
import shutil
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

from font_strikes import ansi_strike, write_font


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition", choices=("95", "98"))
    parser.add_argument("fonts", type=Path, help="local folder with SSERIFE.FON and SSERIFF.FON from the VM")
    args = parser.parse_args()
    try:
        sources = {file.name.lower(): file for file in args.fonts.iterdir()}
        libraries = {96: sources["sserife.fon"], 120: sources["sseriff.fon"]}
        data_home = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local/share"))
        destination = data_home / "fonts" / "Chicago95" / f"Windows{args.edition}"
        destination.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=destination) as scratch:
            for dpi, source in libraries.items():
                suffix = " 120 DPI" if dpi == 120 else ""
                strike = ansi_strike(source, dpi)
                family = f"Chicago95 Windows {args.edition}{suffix}"
                for bold in (False, True):
                    style = "Bold" if bold else "Regular"
                    file = Path(scratch) / f"MS-Sans-Serif-{dpi}-{style}.ttf"
                    write_font(strike, file, family, dpi, bold)
            desktop = ansi_strike(libraries[96], 96, point_size=10)
            # Keep the 96 DPI glyph grid when Qt renders at 125% scale.
            for dpi, size, suffix in ((96, 13, ""), (120, 11, " 120 DPI")):
                family = f"Chicago95 Windows {args.edition} Desktop{suffix}"
                file = Path(scratch) / f"MS-Sans-Serif-Desktop-{dpi}-Regular.ttf"
                write_font(desktop, file, family, dpi, bold=False, pixel_size=size)
            for dpi, name, suffix in ((96, "vgasys.fon", ""), (120, "8514sys.fon", " 120 DPI")):
                if name in sources:
                    system = ansi_strike(sources[name], dpi, point_size=10, face=b"System")
                    family = f"Chicago95 Windows {args.edition} System{suffix}"
                    file = Path(scratch) / f"System-{dpi}-Regular.ttf"
                    write_font(system, file, family, dpi, bold=False, pixel_size=13)
            # Windows 98's Explorer Web View uses Verdana for the HTML pane.
            if args.edition == "98":
                for name in ("verdana.ttf", "verdanab.ttf"):
                    if name in sources:
                        shutil.copyfile(sources[name], Path(scratch) / name)
            for file in Path(scratch).iterdir():
                file.replace(destination / file.name)
    except (KeyError, OSError, ValueError, struct.error) as error:
        parser.error(str(error))
    print(destination)


if __name__ == "__main__":
    main()
