"""Build the 8-point, 120 DPI unlock dialog fonts from locally imported Windows Tahoma."""

import argparse
import hashlib
import json
import os
from pathlib import Path

from fontTools.ttLib import TTFont
from make_nt_task_font import make_tahoma_strike


def make_dialog_fonts(destination, edition):
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    directory = data / "fonts/Chicago95" / f"Windows{edition}"
    sources = (directory / "tahoma.ttf", directory / "tahomabd.ttf")
    if not all(source.is_file() for source in sources):
        return False
    family = f"Chicago95 Windows {edition} Unlock Dialog"
    for source, style in zip(sources, ("Regular", "Bold")):
        # The GINA resource requests 8 pt text. The system caption uses the 14 px bold strike.
        bold = style == "Bold"
        if not make_tahoma_strike(
            source, destination / f"Dialog120-{style}.ttf", family, 14 if bold else 13, bold, dialog=True
        ):
            return False
    # MessageBox uses the system message font (14 px), independently of the dialog template.
    # Native GetGlyphOutlineW(GGO_BITMAP) strikes for glyphs where FreeType and
    # the GDI monochrome rasterizer differ. Apply only to the measured font version.
    strikes = json.loads(Path(__file__).with_name("tahoma-message-strikes.json").read_text())
    with TTFont(sources[0]) as font:
        key = hashlib.sha256(b"".join(font.getTableData(tag) for tag in ("glyf", "prep", "fpgm", "hdmx"))).hexdigest()
    return make_tahoma_strike(
        sources[0], destination / "Dialog120-Message.ttf", f"Chicago95 Windows {edition} Message Unlock Dialog",
        14, False, dialog=True, native_glyphs=strikes.get(key),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition", choices=("2000", "XP"))
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    make_dialog_fonts(args.destination, args.edition)
