#!/usr/bin/env python3
"""Showcase sheets of our own renders; no reference screenshot is read.

    python3 tests/render_report.py [OUTPUT_DIR [LOOK ...]] [--scale N]

Writes two images per look: consistent boot/login/desktop/taskbar scenes, and native controls grouped by type
and toolkit. Windows 7 (aero) gets one sheet of its glass frames, caption buttons and superbar.
"""

import os
import shutil
import sys
import tempfile
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_SCALE_FACTOR"] = "1"
TESTS = Path(__file__).resolve().parent
sys.path[:0] = [
    str(TESTS),
    str(TESTS / "luna"),
    str(TESTS / "aero"),
    str(TESTS.parent / "lib"),
    str(TESTS.parent),
    str(TESTS.parent / "runtime/luna"),
]

import conftest  # noqa: E402, F401  isolates the settings folder and puts the shipped libraries on the path
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from reference import LOOK_2000_KDEGLOBALS  # noqa: E402

INK, GAP = (0, 0, 0), 12
MENU_SETTINGS = {
    "1995": ("[StartMenu]\nbannerText=Windows95\n", ""),
    "1998": (
        "[StartMenu]\nstyle=1998\nbannerText=Windows98\nbannerTextColor=#FFFFFF\nbannerNumberColor=#FFFFFF\n"
        "bannerBackground=#00007B,#00007B@95,#0000B0@70,#0000F8@45,#0000EE@20,#0000A9@0\n",
        "",
    ),
    "2000": (
        "[StartMenu]\nstyle=2000\nbannerText=Windows 2000 Professional\nbannerTextColor=#FFFFFF\n"
        "bannerNumberColor=#FFFFFF\n"
        "bannerBackground=#000000,#000021@200,#000081@120,#0000B2@70,#0000E3@45,#0000F3@20,#0000FF@0\n",
        LOOK_2000_KDEGLOBALS,
    ),
    "2001": (
        "[StartMenu]\nstyle=2001\nbannerText=Windows XP Professional\nbannerTextColor=#FFFFFF\n"
        "bannerNumberColor=#FFFFFF\n"
        "bannerBackground=#000000,#000021@200,#000081@120,#0000B2@70,#0000E3@45,#0000F3@20,#0000FF@0\n",
        LOOK_2000_KDEGLOBALS,
    ),
}
MENU_EXTRA_TOP = {  # the entries Windows 2000's menu shows above Programs
    "2000": ("Windows Update",),
}
KDEGLOBALS = {  # the colours each look's Setup writes
    "1995": "",
    "1998": "[WM]\nactiveBackground=0,0,128\nactiveBlend=16,132,208\n",
    "2000": LOOK_2000_KDEGLOBALS,
    "2001": LOOK_2000_KDEGLOBALS,
}


def label_font(size=15):
    for path in (
        "/usr/share/fonts/bitstream-vera-sans-fonts/Vera.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/usr/share/fonts/liberation-sans/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


SHOWCASE_WIDTH, SHOWCASE_BACKGROUND, CARD = 1400, (236, 236, 236), (255, 255, 255)
LOOK_NAMES = {
    "1995": "1995 look",
    "1998": "1998 look",
    "2000": "2000 look",
    "2001": "Windows XP Classic",
    "luna": "Windows XP",
}


def compose_showcase(title, panels, path, grouped=False):
    heading, caption = label_font(24), label_font(15)
    # Never shrink: HiDPI captures are checked pixel for pixel, so a wide one widens the sheet instead.
    sheet_width = max([SHOWCASE_WIDTH] + [ours.width + 4 * GAP for _, _, ours in panels])
    inner = sheet_width - 4 * GAP
    laid_out = []
    for component, original_shot, ours in panels:
        sources = [("Chicago95 for Plasma", ours)]
        if original_shot is not None:
            sources.insert(0, ("Reference detail", original_shot))
        width = max(image.width for _, image in sources)
        side_by_side = sum(image.width for _, image in sources) + 2 * GAP <= inner
        zoom = max(1, min(3, (inner - 2 * GAP) // len(sources) // width))
        zoom = max(1, min(zoom, 400 // max(image.height for _, image in sources)))
        images = [image.resize((image.width * zoom, image.height * zoom), Image.NEAREST) for _, image in sources]
        names = [name for name, _ in sources]
        laid_out.append((component, side_by_side, zoom, images, names))
    height = 70
    previous_group = None
    for _component, side_by_side, _zoom, images, _names in laid_out:
        current_group = _component.split(" · ", 1)[0]
        if grouped and current_group != previous_group:
            height += 50
            previous_group = current_group
        body = (
            max(image.height for image in images) + 24
            if side_by_side
            else sum(image.height + 24 for image in images) + GAP
        )
        height += 40 + body + 3 * GAP
    sheet = Image.new("RGB", (sheet_width, height), SHOWCASE_BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    draw.text((2 * GAP, 20), title, fill=INK, font=heading)
    y = 70
    previous_group = None
    for component, side_by_side, zoom, images, names in laid_out:
        card_title = component
        if grouped:
            current_group, card_title = component.split(" · ", 1)
            if current_group != previous_group:
                draw.text((2 * GAP, y + 10), current_group, fill=INK, font=heading)
                y += 50
                previous_group = current_group
        body = (
            max(image.height for image in images) + 24
            if side_by_side
            else sum(image.height + 24 for image in images) + GAP
        )
        draw.rectangle((GAP, y, sheet_width - GAP, y + 40 + body + GAP), fill=CARD)
        draw.text((2 * GAP, y + 10), card_title + (f"  (enlarged x{zoom})" if zoom > 1 else ""), fill=INK, font=caption)
        x, top = 2 * GAP, y + 40
        for name, image in zip(names, images, strict=True):
            draw.text((x, top), name, fill=(90, 90, 90), font=caption)
            sheet.paste(image, (x, top + 20), image if image.mode == "RGBA" else None)
            if side_by_side:
                x += image.width + 2 * GAP
            else:
                top += image.height + 24 + GAP // 2
        y += 40 + body + 3 * GAP
    sheet.save(path, quality=95, subsampling=0)  # no colour subsampling: flat greys stay exact
    print("wrote", path)


AERO = "aero"  # Windows 7: components so far, not yet a look


def aero_desktop():
    """A nested KWin desktop with the Windows 7 superbar (aero_model.reference_session); None without KWin and
    Plasma."""
    from aero_model import reference_session
    from plasma_session import desktop_session, missing_programs, work_folder

    if missing_programs():
        return None
    work = work_folder("aero")
    try:
        return desktop_session("luna", work, **reference_session())
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(output, looks):
    import chicago95ui
    import showcase
    from PySide6.QtQml import QQmlEngine
    from PySide6.QtWidgets import QApplication
    from showcase import aero_panels, controls, scenes, themed

    app = QApplication.instance() or chicago95ui.make_app("chicago95-showcase")
    app.setQuitOnLastWindowClosed(False)
    output.mkdir(parents=True, exist_ok=True)
    missing = showcase.missing_shell_modules(QQmlEngine().importPathList())
    if missing:
        print(f"showcases omitted: QML modules {', '.join(missing)} are not installed")
        return
    if AERO in looks:
        compose_showcase(
            "Chicago95 for KDE Plasma · Windows 7 (Aero glass frames)",
            aero_panels(app, aero_desktop()),
            output / "showcase-aero.jpg",
        )
        looks = [look for look in looks if look != AERO]
    with tempfile.TemporaryDirectory(prefix="chicago95-showcase-") as work:
        for look in looks:
            scratch = Path(work) / look
            scratch.mkdir()
            with themed(app, look):
                compose_showcase(
                    f"Chicago95 for KDE Plasma · {LOOK_NAMES[look]}",
                    scenes(app, look, scratch),
                    output / f"showcase-{look}.jpg",
                )
                compose_showcase(
                    f"{LOOK_NAMES[look]} · Controls by type and toolkit",
                    controls(app, look, scratch),
                    output / f"showcase-controls-{look}.jpg",
                    grouped=True,
                )


def cli(argv):
    import argparse

    parser = argparse.ArgumentParser(description="Render showcase sheets of our own renders.")
    parser.add_argument("output", nargs="?", type=Path, default=Path("report"))
    parser.add_argument("looks", nargs="*", choices=[*LOOK_NAMES, AERO])
    parser.add_argument("--scale", type=int, default=1, help="Device pixels per logical pixel, as on a HiDPI screen")
    args = parser.parse_args(argv)
    os.environ["QT_SCALE_FACTOR"] = str(args.scale)
    main(args.output, args.looks or [*LOOK_NAMES, AERO])


if __name__ == "__main__":
    cli(sys.argv[1:])
