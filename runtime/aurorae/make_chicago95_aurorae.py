"""Builds the Chicago95 window decoration (Aurorae SVG theme).

    make_chicago95_aurorae.py [--out DIR] [--active "#000080,#1084D0"] [--inactive "#808080,#C0C0C0"]
                              [--inactive-text "#C0C0C0"] [--face C] [--light C] [--shadow C] [--dark C]

A title colour is one colour (solid, like the 1995 desktop) or two separated by a comma
(a left-to-right gradient, like 1998). The bevel colours default to the 1995 and 1998 greys; the 2000
look passes its own (light = the face, #808080 and #404040 shadows). chicago95-sync-colors runs this
with the colour scheme's colours.

The sizes are the originals' (tests/test_window_reference.py): a 4px frame, an 18px title, 16x14
caption buttons 2px below its top, minimize and maximize side by side, close 2px further right and 2px
in from the title's end, the window icon 16px square 1px below the title's top.
"""

import argparse
from pathlib import Path

from bevel import (
    CAPTION_120_GLYPHS,
    artwork_writer,
    caption_face,
    caption_glyph,
    disabled_caption_glyph,
    native_caption_button_120,
    rect,
    ring_color,
    run_length_rows,
    svg,
)

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("--out", type=Path, default=Path.home() / ".local/share/aurorae/themes/Chicago95")
parser.add_argument("--active", default="#000080", help="active title colour, or start,end for a gradient")
parser.add_argument("--inactive", default="#808080", help="inactive title colour, or start,end for a gradient")
parser.add_argument("--inactive-text", default="#C0C0C0", help="inactive title text colour")
parser.add_argument("--face", default="#C0C0C0")
parser.add_argument("--light", default="#DFDFDF", help="the outer light line (the face itself on 2000)")
parser.add_argument("--shadow", default="#808080")
parser.add_argument("--dark", default="#000000", help="the outer shadow line (#404040 on 2000)")
parser.add_argument("--dpi", type=int, choices=(96, 120), default=96)
parser.add_argument(
    "--title-bottom-gap", type=int, choices=(0, 1), default=0, help="gap below the normal title band in pixels"
)
parser.add_argument(
    "--gradient-margins",
    default="0,0",
    help=("LEFT,RIGHT: pixels at each end of the title that keep the end colours (2000: the icon and the buttons)"),
)
args = parser.parse_args()

OUT = args.out
write_artwork = artwork_writer(OUT)
OUT.mkdir(parents=True, exist_ok=True)

FACE, LIGHT, SHADOW, DARK, HILIGHT = args.face, args.light, args.shadow, args.dark, "#FFFFFF"
GLYPH = "#000000"  # black on every look, even where the frame's outer shadow is #404040
FRAME_RINGS = [(LIGHT, DARK), (HILIGHT, SHADOW), (FACE, FACE), (FACE, FACE)]
ACTIVE_TITLE, INACTIVE_TITLE = args.active.split(","), args.inactive.split(",")
TITLE_FILL = "TITLE-FILL"
BORDER = 3 if args.dpi == 120 else 4
TITLE_H = 18
# At 125% three logical pixels yield the original four-pixel window edge.
# Keep the client and the caption controls at the same vertical positions.
TOP_H = 4 + TITLE_H + args.title_bottom_gap
# A button is 16 wide and 16 tall, like the window icon beside it, with the 14px face drawn 1px down.
BTN_W, BTN_H, FACE_H = 16, 16, 14
FRAME = 64


# The title stretches with the window, so a gradient's end margins are placed for a typical title
# (TYPICAL_TITLE pixels wide); within a few colour levels of exact for other widths.
TYPICAL_TITLE = 472
MARGIN_LEFT, MARGIN_RIGHT = (int(value) for value in args.gradient_margins.split(","))


def channels(color):
    return [int(color[index : index + 2], 16) for index in (1, 3, 5)]


def truncation_shift(colors, span):
    """Pixels half a colour level takes: GDI truncates each level where Qt rounds it, so it changes that much later."""
    ends = zip(channels(colors[0]), channels(colors[-1]), strict=True)
    levels = sum(abs(end - start) for start, end in ends) / 3
    return span / (2 * levels) if levels else 0


def title_paint(prefix, colors):
    """(defs, fill) for the title band: a plain colour, or a gradient across the band."""
    if len(colors) == 1:
        return "", colors[0]
    gradient_id = f"{prefix}title-gradient"
    shift = truncation_shift(colors, TYPICAL_TITLE - MARGIN_LEFT - MARGIN_RIGHT)
    start, end = (MARGIN_LEFT + shift) / TYPICAL_TITLE, 1 - (MARGIN_RIGHT - shift) / TYPICAL_TITLE
    stops = "".join(
        f'<stop offset="{start + (end - start) * index / (len(colors) - 1):g}" stop-color="{color}"/>'
        for index, color in enumerate(colors)
    )
    return (
        f'<defs><linearGradient id="{gradient_id}" x1="0" y1="0" x2="1" y2="0">{stops}</linearGradient></defs>',
        f"url(#{gradient_id})",
    )


def frame_pieces(prefix, title_colors, x0, border=BORDER, title_height=TITLE_H, top_height=TOP_H):
    defs, title_fill = title_paint(prefix, title_colors)

    def color(px, py):
        def interior(ix, iy):
            return TITLE_FILL if border <= iy < border + title_height else FACE

        return ring_color(px, py, FRAME, FRAME_RINGS[:border], interior)

    def piece(name, fx, fy, w, h):
        body = run_length_rows(x0 + fx, fy, w, h, lambda cx, cy: color(fx + cx, fy + cy))
        return f'<g id="{prefix}{name}">{body.replace(TITLE_FILL, title_fill)}</g>'

    b, s = border, FRAME
    return defs + "\n".join(
        [
            piece("topleft", 0, 0, b, top_height),
            piece("top", b, 0, s - 2 * b, top_height),
            piece("topright", s - b, 0, b, top_height),
            piece("left", 0, top_height, b, s - top_height - b),
            piece("right", s - b, top_height, b, s - top_height - b),
            piece("bottomleft", 0, s - b, b, b),
            piece("bottom", b, s - b, s - 2 * b, b),
            piece("bottomright", s - b, s - b, b, b),
            piece("center", b, top_height, s - 2 * b, s - top_height - b),
            # KWin repeats the edges at their own size unless told to stretch them: the title's gradient
            # must run once across the whole band.
            f'<rect id="{prefix}hint-stretch-borders" x="{x0}" y="0" width="1" height="1" fill="none"/>',
        ]
    )


def maximized_pieces(prefix, title_colors, x0):
    """A maximized window's decoration: KWin draws its title bar from the centre piece alone (no borders), so
    every piece, the centre above all, is the title band itself; the gradient runs once across it."""
    defs, title_fill = title_paint(prefix, title_colors)
    b, s = BORDER, FRAME

    def piece(name, fx, fy, w, h):
        return f'<g id="{prefix}{name}">{rect(x0 + fx, fy, w, h, title_fill)}</g>'

    return defs + "\n".join(
        [
            piece("topleft", 0, 0, b, b),
            piece("top", b, 0, s - 2 * b, b),
            piece("topright", s - b, 0, b, b),
            piece("left", 0, b, b, s - 2 * b),
            piece("right", s - b, b, b, s - 2 * b),
            piece("bottomleft", 0, s - b, b, b),
            piece("bottom", b, s - b, s - 2 * b, b),
            piece("bottomright", s - b, s - b, b, b),
            piece("center", b, b, s - 2 * b, s - 2 * b),
            f'<rect id="{prefix}hint-stretch-borders" x="{x0}" y="0" width="1" height="1" fill="none"/>',
        ]
    )


# The decoration paints this title's gradient itself at 100%, a column at a time.
GDI_RAMP_HINT = '<rect id="gdi-title-ramp" x="0" y="0" width="1" height="1" fill="none"/>'

write_artwork(
    "decoration.svg",
    svg(
        4 * (FRAME + 8),
        FRAME,
        "\n".join(
            [
                frame_pieces("decoration-", ACTIVE_TITLE, 0),
                frame_pieces("decoration-inactive-", INACTIVE_TITLE, FRAME + 8),
                maximized_pieces("decoration-maximized-", ACTIVE_TITLE, 2 * (FRAME + 8)),
                maximized_pieces("decoration-maximized-inactive-", INACTIVE_TITLE, 3 * (FRAME + 8)),
                *([GDI_RAMP_HINT] if MARGIN_LEFT or MARGIN_RIGHT else []),
            ]
        ),
    ),
)


# At 125% KSvg scales the frame's pieces off the output's pixel grid. The decoration paints these instead: the
# four-pixel bevel, the 23-row title and the face row under it, one unit to a device pixel.
DEVICE_FRAME_120 = dict(border=4, title_height=23, top_height=28)
write_artwork(
    "decoration-120.svg",
    svg(
        2 * (FRAME + 8),
        FRAME,
        "\n".join(
            [
                frame_pieces("decoration-", ACTIVE_TITLE, 0, **DEVICE_FRAME_120),
                frame_pieces("decoration-inactive-", INACTIVE_TITLE, FRAME + 8, **DEVICE_FRAME_120),
            ]
        ),
    ),
)


def button_face(pressed):
    return caption_face(0, BTN_H - FACE_H - 1, (FACE, LIGHT, SHADOW, DARK), pressed)


def glyph(kind, color, dx=0, dy=0):
    return caption_glyph(kind, color, dx, BTN_H - FACE_H - 1 + dy)


CLOSE_GAP = 2
# KSvg rasterises whole logical pixels: 20x16 of them make this canvas at 125%, one unit to a device pixel.
CAPTION_CANVAS_120 = (25, 20)
# The canvas starts with the 20-pixel icon box, a row above the buttons.
CAPTION_INSET_120 = 1


def button_svg(kind, high_dpi=False):
    gap = CLOSE_GAP if kind == "close" else 0
    width, height = CAPTION_CANVAS_120 if high_dpi else (gap + BTN_W, BTN_H)
    states = {
        "active-center": (False, GLYPH, 0),
        "hover-center": (False, GLYPH, 0),
        "pressed-center": (True, GLYPH, 1),
        "deactivated-center": (False, SHADOW, 0),
        "inactive-center": (False, GLYPH, 0),
        "hover-inactive-center": (False, GLYPH, 0),
        "pressed-inactive-center": (True, GLYPH, 1),
        "deactivated-inactive-center": (False, SHADOW, 0),
    }
    groups = []
    for idx, (element_id, (pressed, color, shift)) in enumerate(states.items()):
        if high_dpi:
            disabled = element_id.startswith("deactivated")
            body = native_caption_button_120(kind, (FACE, LIGHT, SHADOW, DARK), pressed, disabled)
        elif color == SHADOW:
            body = button_face(pressed)
            body += disabled_caption_glyph(kind, color, 0, BTN_H - FACE_H - 1)
        else:
            body = button_face(pressed) + glyph(kind, color, shift, shift)
        cell = width + 4
        inset = CAPTION_INSET_120 if high_dpi else 0
        groups.append(
            f'<g id="{element_id}" transform="translate({idx * cell},0)">'
            f'{rect(0, 0, width, height, "none")}<g transform="translate({gap},{inset})">{body}</g></g>'
        )
    return svg(len(states) * (width + 4), height, "\n".join(groups))


for name in ["close", "minimize", "maximize", "restore", "help", "alldesktops", "keepabove", "keepbelow", "shade"]:
    write_artwork(f"{name}.svg", button_svg(name))
    if name in CAPTION_120_GLYPHS:
        write_artwork(f"{name}-120.svg", button_svg(name, high_dpi=True))

# KWin centres the caption in a box TitleEdgeTop down and TitleHeight tall: a pixel lower and shorter
# than the title band puts it on the originals' rows, with the buttons where they were (TitleEdgeTop +
# ButtonMarginTop). It starts a pixel after the icon's gap (TitleBorderLeft), where the originals' font
# begins most capitals; tests/test_plasma_window_reference.py.
(OUT / "Chicago95rc").write_text(f"""[General]
ActiveTextColor=255,255,255,255
InactiveTextColor={",".join(str(int(args.inactive_text.lstrip("#")[i : i + 2], 16)) for i in (0, 2, 4))},255
TitleAlignment=Left
TitleVerticalAlignment=Center
Animation=0
Shadow=false
UseTextShadow=false
HaloActive=false
HaloInactive=false

[Layout]
TitleHeight={TITLE_H - 1}
TitleEdgeTop=5
TitleEdgeBottom={args.title_bottom_gap}
TitleEdgeLeft=6
TitleEdgeRight=6
TitleEdgeTopMaximized=0
TitleEdgeBottomMaximized=0
TitleEdgeLeftMaximized=0
TitleEdgeRightMaximized=0
TitleBorderLeft=3
TitleBorderRight=2
ButtonHeight={BTN_H}
ButtonWidth={BTN_W}
ButtonWidthMenu={BTN_W}
ButtonWidthClose={BTN_W + CLOSE_GAP}
ButtonSpacing=0
ButtonMarginTop=0
ExplicitButtonSpacer=4
BorderLeft={BORDER}
BorderRight={BORDER}
BorderBottom={BORDER}
PaddingTop=0
PaddingBottom=0
PaddingLeft=0
PaddingRight=0
""")

(OUT / "metadata.json").write_text("""{
  "KPlugin": {
    "Authors": [{"Name": "Bending Unit 22"}],
    "Id": "Chicago95",
    "License": "GPL-3.0",
    "Name": "Chicago95",
    "Description": "Chicago95 window decoration",
    "Version": "1.0"
  }
}
""")
print("wrote", sorted(p.name for p in OUT.iterdir()))
