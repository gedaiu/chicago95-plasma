"""Builds the Luna window decoration (Aurorae SVG theme) as vector shapes with the colours of luna/palette.py.

    make_luna_aurorae.py [--out DIR] [--dpi DPI]

Sizes and colours are fitted to the luna.msstyles bitmaps (tests/luna/luna_sprites.py), the palette's title columns to
tests/references/xpnotepad.png, the lossless xpdisplayprop-1x.png and xpmycomputer.png (maximized title): a 4px frame,
a 26px title under 4px of rim, 21x21 caption buttons 2px apart. Gradients are the fitted stops of stops.py. Every
nine-slice piece is simple geometry with a gradient fill: a title corner is the stair-cornered fill plus one horizontal
overlay that darkens it towards the window's edge, an edge is a box, the mask is the same shapes in black. A caption
button is a rounded rectangle (the ring), the face inset by one pixel filled with a vertical gradient, radial glows, one
shade, an inner rim and a glyph of one element, each state with its own values in stops.BUTTON_ART.

Fitted geometry:
  window corner  The top corners of the window region are a hard stair (first opaque column 5, 3, 2, 1, 1, 0 on rows
                 0..5, the transparent corner of Window.Caption), drawn as a polygon so that every pixel is either
                 opaque or transparent as in the bitmap.
  caption button The eight states of CaptionButton.bmp and CloseButton.bmp: states 5 and 6 are the hover and pressed
                 faces again (and the close button's state 7 the disabled one), so they are drawn with <use>.
"""

import argparse
import itertools
import math
import sys
from base64 import b64encode
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import stops  # noqa: E402
from luna_geometry import (  # noqa: E402
    Box,
    box_gradient,
    box_path,
    gradient,
    inset,
    linear_gradient,
    linked_svg,
    number,
    plain_rect,
    radial_gradient,
    region,
    reused_gradient,
    rounded_rect,
    row_stops,
    shape_of,
)
from palette import PALETTE, install_artwork  # noqa: E402

BORDER, TITLE_H, TOP_H = 4, 26, 30
BORDER_120 = 4 / 1.25
CORNER_STAIR = [(0, 5), (1, 5), (1, 3), (2, 3), (2, 2), (3, 2), (3, 1), (5, 1), (5, 0)]
CORNER_W, RIGHT_W, MIDDLE_W, EDGE_LEN, EDGE_LEN_BOTTOM = 28, 35, 48, 31, 4
FRAME_W, FRAME_H = CORNER_W + MIDDLE_W + RIGHT_W, TOP_H + EDGE_LEN + EDGE_LEN_BOTTOM
MAX_EDGE, MAX_CENTER = 4, 16
MAX_W = 2 * MAX_EDGE + MAX_CENTER
MAX_ROWS = 26
GAP = 8
BUTTON = 21
BUTTON_CELL = BUTTON + 3
# KWin centres the 16px menu icon in the button height: an even height sets it on whole pixels, as Windows does.
BUTTON_LEAD = 1
ANY_LENGTH = 9999
MAXIMIZED_BUTTON_TOP = 2
ORIGINALS = HERE / "originals"
INACTIVE_BORDER_BLEND = 0.5
WHITE = "#FFFFFF"
DIGITS = 2
BORDER_DIGITS = 3


def rescaled_to_maximized(title_stops):
    """The inactive title's stops on the 26 row maximized band, which shows rows 1..28 of the 30 row title."""
    last = TOP_H - 2
    return [(min(MAX_ROWS - 1, (row - 1) * (MAX_ROWS - 1) / last), colour) for row, colour in title_stops if row > 0]


class FrameStyle:
    def __init__(self, title, side_overlay, border_left, border_right, border_bottom, corner_rims):
        self.title = title
        self.corner_rims = corner_rims
        self.side_overlay = side_overlay
        self.border_left = border_left
        self.border_right = border_right
        self.border_bottom = border_bottom


ACTIVE = FrameStyle(
    stops.TITLE["active"],
    stops.SIDE_OVERLAY,
    PALETTE["border_left"],
    PALETTE["border_bottom"],
    PALETTE["border_bottom"],
    stops.CORNER_RIMS["active"],
)
INACTIVE = FrameStyle(
    stops.TITLE["inactive"],
    stops.INACTIVE_SIDE_OVERLAY,
    stops.INACTIVE_BORDER_LEFT,
    stops.INACTIVE_BORDER_BOTTOM,
    stops.INACTIVE_BORDER_BOTTOM,
    stops.CORNER_RIMS["inactive"],
)


GRADIENT_TOKENS = {
    "decoration-": "a",
    "decoration-inactive-": "i",
    "decoration-maximized-": "m",
    "decoration-maximized-inactive-": "n",
}


def url(gradient_id):
    return f"url(#{gradient_id})"


def gradient_id(prefix, name):
    return GRADIENT_TOKENS[prefix] + name


def piece(piece_id, elements, bounds=None):
    """A nine-slice piece: its only element carries the id, several are grouped, and a piece that its elements do
    not span gets an invisible rectangle of the right size."""
    if bounds is not None and not elements:
        return box_path(*bounds, "none", piece_id)
    if bounds is not None:
        elements = [box_path(*bounds, "none", f"{piece_id}-bounds"), *elements]
    if len(elements) == 1:
        return elements[0].replace(" ", f' id="{piece_id}" ', 1)
    return f'<g id="{piece_id}">{"".join(elements)}</g>'


def stretch_hint(prefix, x0):
    return box_path(x0, 0, 1, 1, "none", f"{prefix}hint-stretch-borders")


def stair_path(corner_x, right):
    """The window region's top corner piece as a polygon: the stair of CORNER_STAIR at the outer edge."""

    def mirrored(x):
        return corner_x + RIGHT_W - x if right else corner_x + x

    far_x = corner_x if right else corner_x + CORNER_W
    points = [(mirrored(0), TOP_H), *((mirrored(x), y) for x, y in CORNER_STAIR), (far_x, 0), (far_x, TOP_H)]
    moves = [
        f"V{number(y)}" if x == previous_x else f"H{number(x)}"
        for (previous_x, _), (x, y) in itertools.pairwise(points)
    ]
    return f"M{number(points[0][0])},{number(points[0][1])}" + "".join(moves) + "z"


def stair_fill(corner_x, right, paint):
    fill = "" if paint is None else f' fill="{paint}"'
    return f'<path d="{stair_path(corner_x, right)}"{fill}/>'


def corner_rim(corner_x, right, colour):
    """The dark line that follows the window region's outer edge around the corner."""
    outer = [(row, x) for row, x in enumerate((5, 3, 2, 1, 1, 0))]
    runs = [(row, x, 8 if row == 0 else max(x + 1, outer[row - 1][1])) for row, x in outer]
    places = ((row, corner_x + RIGHT_W - end if right else corner_x + start, end - start) for row, start, end in runs)
    path = "".join(f"M{x},{row}h{width}v1h{-width}z" for row, x, width in places)
    return f'<path d="{path}" fill="{colour}"/>'


def side_overlay_gradient(overlay_id, overlay, direction, width):
    fractions = [(distance / width, colour, opacity) for distance, colour, opacity in overlay]
    return box_gradient(overlay_id, fractions, direction, DIGITS)


def frame_definitions(prefix, style, title, title_rows):
    border_bottom = row_stops(BORDER, list(enumerate(style.border_bottom)))
    return "".join(
        [
            box_gradient(gradient_id(prefix, "t"), row_stops(title_rows, title), "down", DIGITS),
            side_overlay_gradient(gradient_id(prefix, "ol"), style.side_overlay["left"], "right", CORNER_W),
            side_overlay_gradient(gradient_id(prefix, "or"), style.side_overlay["right"], "left", RIGHT_W),
            box_gradient(
                gradient_id(prefix, "bl"), row_stops(BORDER, list(enumerate(style.border_left))), digits=BORDER_DIGITS
            ),
            box_gradient(gradient_id(prefix, "bb"), border_bottom, "down", BORDER_DIGITS),
            reused_gradient(gradient_id(prefix, "br"), gradient_id(prefix, "bb")),
        ]
    )


def corner_columns(x0, right):
    """Where a side's pieces start, and how wide they are."""
    return (x0 + FRAME_W - RIGHT_W, RIGHT_W) if right else (x0, CORNER_W)


def corner_piece(prefix, x0, right, rim):
    side = "right" if right else "left"
    corner_x, _ = corner_columns(x0, right)
    elements = [
        stair_fill(corner_x, right, url(gradient_id(prefix, "t"))),
        stair_fill(corner_x, right, url(gradient_id(prefix, "o" + side[0]))),
        corner_rim(corner_x, right, rim),
    ]
    return piece(f"{prefix}top{side}", elements)


def side_piece(prefix, x0, right, edge):
    side = "right" if right else "left"
    corner_x, width = corner_columns(x0, right)
    border_x = corner_x + width - edge if right else corner_x
    border = box_path(border_x, TOP_H, edge, EDGE_LEN, url(gradient_id(prefix, "b" + side[0])))
    return piece(f"{prefix}{side}", [border], bounds=(corner_x, TOP_H, width, EDGE_LEN))


def bottom_corner_piece(prefix, x0, right, edge):
    side = "right" if right else "left"
    corner_x, width = corner_columns(x0, right)
    bottom_y = TOP_H + EDGE_LEN
    outer, inner = (corner_x + width, corner_x + width - edge) if right else (corner_x, corner_x + edge)
    mitre_path = f"M{outer},{bottom_y} H{number(inner)} L{outer},{number(bottom_y + edge)} Z"
    elements = [
        box_path(corner_x, bottom_y, width, edge, url(gradient_id(prefix, "bb"))),
        f'<path d="{mitre_path}" fill="{url(gradient_id(prefix, "b" + side[0]))}"/>',
    ]
    return piece(f"{prefix}bottom{side}", elements)


def frame_pieces(prefix, x0, edge, rims):
    middle, bottom_y = x0 + CORNER_W, TOP_H + EDGE_LEN
    top = box_path(middle, 0, MIDDLE_W, TOP_H, url(gradient_id(prefix, "t")))
    bottom = box_path(middle, bottom_y, MIDDLE_W, edge, url(gradient_id(prefix, "bb")))
    return "\n".join(
        [
            corner_piece(prefix, x0, False, rims[0]),
            piece(f"{prefix}top", [top]),
            corner_piece(prefix, x0, True, rims[1]),
            side_piece(prefix, x0, False, edge),
            side_piece(prefix, x0, True, edge),
            bottom_corner_piece(prefix, x0, False, edge),
            piece(f"{prefix}bottom", [bottom]),
            bottom_corner_piece(prefix, x0, True, edge),
            piece(f"{prefix}center", [], bounds=(middle, TOP_H, MIDDLE_W, EDGE_LEN)),
            stretch_hint(prefix, x0),
        ]
    )


def maximized_pieces(prefix, x0):
    """KWin draws a maximized window's title from the centre piece alone, so every piece is the band itself."""
    fill = url(gradient_id(prefix, "t"))
    rows = MAX_ROWS
    layout = {
        "topleft": (0, 0, MAX_EDGE, MAX_EDGE),
        "top": (MAX_EDGE, 0, MAX_CENTER, MAX_EDGE),
        "topright": (MAX_EDGE + MAX_CENTER, 0, MAX_EDGE, MAX_EDGE),
        "left": (0, MAX_EDGE, MAX_EDGE, rows - 2 * MAX_EDGE),
        "right": (MAX_EDGE + MAX_CENTER, MAX_EDGE, MAX_EDGE, rows - 2 * MAX_EDGE),
        "bottomleft": (0, rows - MAX_EDGE, MAX_EDGE, MAX_EDGE),
        "bottom": (MAX_EDGE, rows - MAX_EDGE, MAX_CENTER, MAX_EDGE),
        "bottomright": (MAX_EDGE + MAX_CENTER, rows - MAX_EDGE, MAX_EDGE, MAX_EDGE),
        "center": (MAX_EDGE, 0, MAX_CENTER, rows),
    }
    pieces = [piece(f"{prefix}{name}", [box_path(x0 + x, y, w, h, fill)]) for name, (x, y, w, h) in layout.items()]
    return "\n".join(pieces)


def mask_pieces(x0, edge):
    """The window's shape: opaque black where the frame is drawn, the same stairs at the top corners."""
    middle, right_x, bottom_y = x0 + CORNER_W, x0 + FRAME_W - RIGHT_W, TOP_H + EDGE_LEN
    areas = {
        "mask-topleft": Box(x0, 0, CORNER_W, TOP_H),
        "mask-top": Box(middle, 0, MIDDLE_W, TOP_H),
        "mask-topright": Box(right_x, 0, RIGHT_W, TOP_H),
        "mask-left": Box(x0, TOP_H, CORNER_W, EDGE_LEN),
        "mask-right": Box(right_x, TOP_H, RIGHT_W, EDGE_LEN),
        "mask-bottomleft": Box(x0, bottom_y, CORNER_W, edge),
        "mask-bottom": Box(middle, bottom_y, MIDDLE_W, edge),
        "mask-bottomright": Box(right_x, bottom_y, RIGHT_W, edge),
        "mask-center": Box(middle, TOP_H, MIDDLE_W, EDGE_LEN),
    }
    stairs = {"mask-topleft": (areas["mask-topleft"].x, False), "mask-topright": (areas["mask-topright"].x, True)}
    return "\n".join(
        piece(name, [stair_fill(*stairs[name], None) if name in stairs else box_path(*area)])
        for name, area in areas.items()
    )


FRAME_STYLES = {"active": ("decoration-", ACTIVE), "inactive": ("decoration-inactive-", INACTIVE)}


def maximized_title_svg(state, density):
    title = stops.TITLE["maximized"] if state == "active" else rescaled_to_maximized(stops.TITLE["inactive"])
    band = f"<defs>{gradient('t', title, 0, MAX_ROWS, DIGITS)}</defs>{box_path(0, 0, MAX_CENTER, MAX_ROWS, url('t'))}"
    return linked_svg(MAX_CENTER, MAX_ROWS, band, intrinsic_size=(density * MAX_CENTER, density * MAX_ROWS))


def frame_piece_svg(state, name, density):
    """One piece of the drawn frame as a file of its own, sized for a display with that many pixels to the dot."""
    if name.startswith("maximized"):
        return maximized_title_svg(state, density)
    prefix, style = FRAME_STYLES[state]
    pieces = {
        "topleft": lambda: corner_piece(prefix, 0, False, style.corner_rims[0]),
        "top": lambda: box_path(CORNER_W, 0, MIDDLE_W, TOP_H, url(gradient_id(prefix, "t"))),
        "topright": lambda: corner_piece(prefix, 0, True, style.corner_rims[1]),
        "left": lambda: side_piece(prefix, 0, False, BORDER),
        "right": lambda: side_piece(prefix, 0, True, BORDER),
        "bottomleft": lambda: bottom_corner_piece(prefix, 0, False, BORDER),
        "bottom": lambda: box_path(CORNER_W, TOP_H + EDGE_LEN, MIDDLE_W, BORDER, url(gradient_id(prefix, "bb"))),
        "bottomright": lambda: bottom_corner_piece(prefix, 0, True, BORDER),
    }
    x, width = (CORNER_W, MIDDLE_W) if name in ("top", "bottom") else corner_columns(0, name.endswith("right"))
    y = 0 if name.startswith("top") else TOP_H if name in ("left", "right") else TOP_H + EDGE_LEN
    height = {0: TOP_H, TOP_H: EDGE_LEN}.get(y, BORDER)
    if name in ("left", "right"):
        x, width = (0, BORDER) if name == "left" else (FRAME_W - BORDER, BORDER)
    definitions = frame_definitions(prefix, style, style.title, TOP_H)
    body = f'<defs>{definitions}</defs><g transform="translate({-x},{-y})">{pieces[name]()}</g>'
    return linked_svg(width, height, body, intrinsic_size=(density * width, density * height))


def frame_originals(step):
    """Windows' own frame for 100%, each piece named after the largest size KSvg takes it for: any length along the
    window, no more than its own thickness across."""
    for index, (state, (prefix, _)) in enumerate(FRAME_STYLES.items()):
        columns = (("left", 0, CORNER_W, 0), ("", CORNER_W, MIDDLE_W, 0))
        columns += (("right", CORNER_W + MIDDLE_W, RIGHT_W, RIGHT_W - BORDER),)
        rows = (("top", 0, TOP_H), ("", TOP_H, EDGE_LEN), ("bottom", TOP_H + EDGE_LEN, BORDER))
        for (side, x, width, border_x), (edge, y, height) in itertools.product(columns, rows):
            piece = edge + side
            if not piece:
                continue
            size = (width, height) if edge else (BORDER, height)
            place = f"translate({index * step + x},{FRAME_H + GAP + y})"
            image = picture(f"frame-{state}-{piece}", size, x=0 if edge else border_x)
            across, down = width if side else ANY_LENGTH, height if edge else ANY_LENGTH
            yield (
                f'<g id="{across}-{down}-{prefix}{piece}" '
                f'transform="{place} scale({across / width:.8g},{down / height:.8g})">'
                f'<rect width="{width}" height="{height}" fill="none"/>{image}</g>'
            )


def maximized_originals(step):
    """KWin draws a maximized window's title from the centre piece alone."""
    y = 2 * (FRAME_H + GAP)
    for index, state in enumerate(FRAME_STYLES):
        prefix = "decoration-maximized-" if state == "active" else "decoration-maximized-inactive-"
        image = picture(f"frame-{state}-maximized", (MIDDLE_W, MAX_ROWS))
        yield (
            f'<g id="{ANY_LENGTH}-{MAX_ROWS}-{prefix}center" '
            f'transform="translate({index * step},{y}) scale({ANY_LENGTH / MIDDLE_W:.8g},1)">'
            f'<rect width="{MIDDLE_W}" height="{MAX_ROWS}" fill="none"/>{image}</g>'
        )


def decoration_svg(at_120_dpi=False):
    edge = BORDER_120 if at_120_dpi else BORDER
    title_rows = math.ceil(TOP_H * 1.25) if at_120_dpi else TOP_H
    active_title = stops.TITLE_120["active"] if at_120_dpi else ACTIVE.title
    inactive_title = stops.TITLE_120["inactive"] if at_120_dpi else INACTIVE.title
    step = FRAME_W + GAP
    max_step = MAX_W + GAP
    max_x = 2 * step
    maximized_inactive_title = rescaled_to_maximized(stops.TITLE["inactive"])
    definitions = "".join(
        [
            frame_definitions("decoration-", ACTIVE, active_title, title_rows),
            frame_definitions("decoration-inactive-", INACTIVE, inactive_title, title_rows),
            gradient(gradient_id("decoration-maximized-", "t"), stops.TITLE["maximized"], 0, MAX_ROWS, DIGITS),
            gradient(gradient_id("decoration-maximized-inactive-", "t"), maximized_inactive_title, 0, MAX_ROWS, DIGITS),
        ]
    )
    body = "\n".join(
        [
            f"<defs>{definitions}</defs>",
            frame_pieces("decoration-", 0, edge, ACTIVE.corner_rims),
            frame_pieces("decoration-inactive-", step, edge, INACTIVE.corner_rims),
            maximized_pieces("decoration-maximized-", max_x),
            maximized_pieces("decoration-maximized-inactive-", max_x + max_step),
            mask_pieces(max_x + 2 * max_step, edge),
            *(() if at_120_dpi else (*frame_originals(step), *maximized_originals(step))),
        ]
    )
    height = FRAME_H if at_120_dpi else 2 * (FRAME_H + GAP) + MAX_ROWS
    return linked_svg(max_x + 2 * max_step + FRAME_W, height, body)


def close_glyph(ink):
    start, end, width = stops.BUTTON_CLOSE_STROKE
    mirrored_start, mirrored_end = round(BUTTON - start, 2), round(BUTTON - end, 2)
    strokes = f"M{start},{start} L{end},{end} M{mirrored_start},{start} L{mirrored_end},{end}"
    return f'<path d="{strokes}" fill="none" stroke="{ink}" stroke-width="{width}"/>'


def glyph_markup(kind, ink):
    return {
        "minimize": plain_rect(5, 13, 7, 3, ink),
        "maximize": f'<path d="M5,5 H16 V16 H5 Z M6,8 V15 H15 V8 Z" fill="{ink}" fill-rule="evenodd"/>',
        "restore": (
            f'<path d="M8,5 H15 V12 H13 V11 H14 V7 H8 Z M5,8 H12 V15 H5 Z M6,10 V14 H11 V10 Z" '
            f'fill="{ink}" fill-rule="evenodd"/>'
        ),
        "close": close_glyph(ink),
        "help": (
            f'<path d="M7,7.5 Q7,4.5 10.5,4.5 Q14,4.5 14,7.5 Q14,9.5 10.5,10.5 V12.5" fill="none" '
            f'stroke="{ink}" stroke-width="2.2"/>{plain_rect(9.5, 14.5, 2, 2, ink)}'
        ),
        "alldesktops": (
            f'<circle cx="10.5" cy="8" r="3.5" fill="{ink}"/>'
            f"{plain_rect(5, 11, 11, 2, ink)}{plain_rect(9.75, 12, 1.5, 5, ink)}"
        ),
        "keepabove": f'<path d="M5,10 L10.5,4.5 L16,10 Z M5,13 H16 V15 H5 Z" fill="{ink}"/>',
        "keepbelow": f'<path d="M5,11 L10.5,16.5 L16,11 Z M5,6 H16 V8 H5 Z" fill="{ink}"/>',
        "shade": f"{plain_rect(5, 5, 11, 4, ink)}{plain_rect(5, 11, 11, 2, ink)}",
    }[kind]


STATE_NAMES = [
    "active",
    "hover",
    "pressed",
    "deactivated",
    "inactive",
    "hover-inactive",
    "pressed-inactive",
    "deactivated-inactive",
]
REUSED_STATES = {5: 1, 6: 2}
FACE_FIT_STATE = {"blue": {7: 7}, "red": {7: 3}}


def own_art_state(color, index):
    return FACE_FIT_STATE[color].get(index, index)


def face_use(paint, shape="r"):
    return f'<use xlink:href="#{shape}" fill="{paint}"/>'


def face_definitions(prefix, art):
    glows = art["glows"]
    shade = art["shade"]
    face_stops = [(y / BUTTON, colour) for y, colour in art["face"]]
    definitions = [linear_gradient(f"{prefix}f", (0, 0), (0, BUTTON), face_stops, 3)]
    definitions += [
        radial_gradient(
            f"{prefix}g{index}",
            glow["centre"],
            glow["radii"],
            [(offset, glow["colour"], opacity) for offset, opacity in glow["stops"]],
            3,
        )
        for index, glow in enumerate(glows)
    ]
    definitions.append(
        linear_gradient(
            f"{prefix}s",
            shade["from"],
            shade["to"],
            [(offset, shade["colour"], opacity) for offset, opacity in shade["stops"]],
            3,
        )
    )
    if rim_stops := art.get("rim_stops"):
        definitions.append(linear_gradient(f"{prefix}rim", (0, 0), (BUTTON, 0), rim_stops))
    return "".join(definitions)


def rim_stroke(rim):
    colour, opacity = rim
    radius = number(stops.BUTTON_RING_RADIUS - 1.5)
    return (
        f'<rect x="1.5" y="1.5" width="{BUTTON - 3}" height="{BUTTON - 3}" rx="{radius}" '
        f'fill="none" stroke="{colour}" stroke-opacity="{opacity}"/>'
    )


def face_art(prefix, art):
    ring = rounded_rect(0, 0, BUTTON, BUTTON, stops.BUTTON_RING_RADIUS, art["ring"])
    rim = [rim_stroke(art["rim"])] if "rim" in art else []
    return ring + "".join(face_use(paint) for paint in face_paints(prefix, art)) + "".join(rim)


def face_paints(prefix, art):
    ids = [f"{prefix}f", *(f"{prefix}g{index}" for index in range(len(art["glows"]))), f"{prefix}s"]
    return [url(paint) for paint in ids]


def face_inset():
    span, radius = BUTTON - 2, number(stops.BUTTON_RING_RADIUS - 1)
    return f'<rect id="r" x="1" y="1" width="{span}" height="{span}" rx="{radius}"/>'


def caption_art_index(kind, index):
    color = "red" if kind == "close" else "blue"
    return own_art_state(color, REUSED_STATES.get(index, index))


LARGE_CAPTION = 27
LARGE_CAPTION_DPI = 120
LARGE_CAPTION_SCALE = LARGE_CAPTION / BUTTON
CAPTION_SLICE_MARGIN = 5
ORIGINAL_KINDS = ("minimize", "maximize", "close", "restore", "help")
DPI_CAPTION_KINDS = ("minimize", "maximize", "close", "restore")
LARGE_CLOSE_INK = {2: "#DF9A87", 3: "#9598CC"}


def large_face_tiles():
    # Luna's SizingMargins fix the corners and outer five pixels on each side.
    # Map the same rounded shape and paint coordinates into the nine regions.
    margin = CAPTION_SLICE_MARGIN
    middle = BUTTON - 2 * margin
    stretch = (LARGE_CAPTION - 2 * margin) / middle
    spans = (
        (0, margin, 0, 1),
        (margin, middle, margin, stretch),
        (BUTTON - margin, margin, LARGE_CAPTION - margin, 1),
    )
    outer = shape_of(0, 0, BUTTON, BUTTON, (stops.BUTTON_RING_RADIUS,) * 4)
    face = inset(outer, 1)
    inside_rim = inset(face, 1)
    definitions, tiles = [], []
    for index, (horizontal, vertical) in enumerate(itertools.product(spans, repeat=2)):
        x, width, left, sx = horizontal
        y, height, top, sy = vertical
        # Extend each piece under the following ones. Their opaque base fill
        # covers this overlap at the join and keeps the rounded outline out.
        box = Box(x, y, width + 1 / sx, height + 1 / sy)
        name = f"tile{index}"
        path = region(face, box)
        definitions.append(f'<path id="{name}" d="{path}"/>')
        transform = f"translate({left},{top}) scale({sx:.8g},{sy:.8g}) translate({-x},{-y})"
        tiles.append((name, transform, f"{path} {region(inside_rim, box)}"))
    return "".join(definitions), tiles


def large_face_art(prefix, art, tiles):
    radius = art.get("ring_radius", stops.BUTTON_RING_RADIUS)
    border = rounded_rect(0, 0, LARGE_CAPTION, LARGE_CAPTION, radius, art["ring"])
    paints = face_paints(prefix, art)
    layers = [border]
    for name, transform, rim in tiles:
        body = "".join(face_use(paint, name) for paint in paints)
        if "rim" in art:
            colour, opacity = (f"url(#{prefix}rim)", 1) if "rim_stops" in art else art["rim"]
            body += f'<path d="{rim}" fill="{colour}" fill-rule="evenodd" opacity="{opacity}"/>'
        layers.append(f'<g transform="{transform}">{body}</g>')
    return "".join(layers)


def large_glyph_markup(kind, ink, index):
    """Luna selects the 23px glyph family for a 27px face at 120 DPI."""
    if kind == "close":
        ink = LARGE_CLOSE_INK.get(index, ink)
        width = 4.02 if index == 3 else 4.06
        return (
            '<path d="M4.94,4.94 L22.18,22.18 M22.07,4.94 L4.8,22.21" '
            f'fill="none" stroke="{ink}" stroke-width="{width}"/>'
        )
    if kind == "minimize":
        return plain_rect(5, 19, 11, 4, ink)
    outline = {
        "maximize": "M4,4 H23 V23 H4 Z M6,8 H21 V21 H6 Z",
        "restore": "M9,3 H23 V17 H19 V15 H21 V7 H9 Z M4,9 H18 V23 H4 Z M6,13 H16 V21 H6 Z",
    }[kind]
    return f'<path d="{outline}" fill="{ink}" fill-rule="evenodd"/>'


def caption_art(color, index, large):
    art = stops.BUTTON_ART[color][index]
    if large and (colours := stops.BUTTON_FACE_120.get((color, index))):
        face = [(y, colour) for (y, _old), colour in zip(art["face"], colours, strict=True)]
        art = {**art, "face": face}
        if color == "red" and index == 3:
            # The large disabled face has a directional blue rim and its
            # diagonal shade begins one master pixel farther to the right.
            shade = art["shade"]
            art["shade"] = {**shade, "from": (6.6, 10.7), "to": (26.3, -3.9)}
            art["ring_radius"] = 3.1
            art["rim_stops"] = [(0.12, "#50195A", 0.06), (0.88, "#0041A3", 0.07)]
    return art


def caption_face_svg(kind, index, large=False, *, intrinsic_size=None, padding=0, offset_y=0):
    color = "red" if kind == "close" else "blue"
    index = caption_art_index(kind, index)
    art = caption_art(color, index, large)
    if large:
        geometry, tiles = large_face_tiles()
        definitions = geometry + face_definitions("s", art)
        body = large_face_art("s", art, tiles) + large_glyph_markup(kind, art["glyph"], index)
        if padding:
            body = f'<g transform="translate({padding} {padding + offset_y})">{body}</g>'
        canvas = LARGE_CAPTION + 2 * padding
        return linked_svg(canvas, canvas, f"<defs>{definitions}</defs>\n{body}", intrinsic_size=intrinsic_size)
    definitions = face_inset() + face_definitions("s", art)
    body = face_art("s", art) + glyph_markup(kind, art["glyph"])
    return linked_svg(BUTTON, BUTTON, f"<defs>{definitions}</defs>\n{body}", intrinsic_size=intrinsic_size)


def button_svg(kind, large=False, *, device_canvas=False, lead=0, originals=()):
    color = "red" if kind == "close" else "blue"
    large = large or device_canvas
    geometry, tiles = large_face_tiles() if large else (face_inset(), ())
    definitions = [geometry]
    groups = []
    # At 125%, KSvg's integer logical sizes give 26 or 28 device pixels.
    # Keep the 27px face at its authored size inside the 28px canvas.
    size = LARGE_CAPTION + 1 if device_canvas else BUTTON
    cell = size + BUTTON_CELL - BUTTON
    for index, name in enumerate(STATE_NAMES):
        element_id = f"{name}-center"
        offset = index * cell
        placement = "" if index == 0 else f' transform="translate({offset},0)"'
        if index in REUSED_STATES:
            source = REUSED_STATES[index]
            shift = -source * cell
            groups.append(
                f'<g id="{element_id}"{placement}><use xlink:href="#{STATE_NAMES[source]}-center" '
                f'transform="translate({shift},0)"/></g>'
            )
            continue
        art_index = own_art_state(color, index)
        art = caption_art(color, art_index, large)
        prefix = f"s{index}"
        definitions.append(face_definitions(prefix, art))
        if large:
            face = large_face_art(prefix, art, tiles)
            glyph = large_glyph_markup(kind, art["glyph"], art_index)
            if device_canvas:
                body = f'<rect width="{size}" height="{size}" fill="none"/>{face}{glyph}'
            else:
                body = f'<g transform="scale({1 / LARGE_CAPTION_SCALE:.8f})">{face}{glyph}</g>'
        else:
            body = face_art(prefix, art) + glyph_markup(kind, art["glyph"])
        if lead:
            clear = f'<rect width="{size}" height="{size + lead}" fill="none"/>'
            body = f'{clear}<g transform="translate(0,{lead})">{body}</g>'
        groups.append(f'<g id="{element_id}"{placement}>{body}</g>')
    body = "\n".join([f"<defs>{''.join(definitions)}</defs>", *groups, *originals])
    height = 2 * (size + lead) + 3 if originals else size + lead
    return linked_svg(len(STATE_NAMES) * cell, height, body)


def picture(name, size=(BUTTON, BUTTON), *, x=0, y=0):
    """Windows' own bitmap as part of a drawing."""
    data = b64encode((ORIGINALS / f"{name}.png").read_bytes()).decode()
    width, height = size
    return (
        f'<image x="{x}" y="{y}" width="{width}" height="{height}" image-rendering="optimizeSpeed" '
        f'xlink:href="data:image/png;base64,{data}"/>'
    )


def button_originals(kind):
    """The bitmaps for 100%: KSvg takes an element named after a size only for as many device pixels or fewer."""
    height = BUTTON + BUTTON_LEAD
    return [
        f'<g id="{BUTTON}-{height}-{state}-center" transform="translate({index * BUTTON_CELL},{height + 3})">'
        f'<rect width="{BUTTON}" height="{height}" fill="none"/>{picture(f"{kind}-{state}", y=BUTTON_LEAD)}</g>'
        for index, state in enumerate(STATE_NAMES)
    ]


RC = """[General]
ActiveTextColor=255,255,255,255
InactiveTextColor=216,228,248,255
TitleAlignment=Left
TitleVerticalAlignment=Center
Animation=0
Shadow=false
UseTextShadow=true
ActiveTextShadowColor=10,24,131,255
InactiveTextShadowColor=0,0,0,0
TextShadowOffsetX=1
TextShadowOffsetY=1
HaloActive=false
HaloInactive=false

[Layout]
TitleHeight={title_h}
TitleEdgeTop={border}
TitleEdgeBottom=0
TitleEdgeLeft=6
TitleEdgeRight=6
TitleEdgeTopMaximized=0
TitleEdgeBottomMaximized=0
TitleEdgeLeftMaximized=3
TitleEdgeRightMaximized=3
TitleBorderLeft={border}
TitleBorderRight={border}
ButtonHeight={button_height}
ButtonWidth={button}
ButtonWidthMenu=16
ButtonWidthClose={button}
ButtonSpacing=2
ButtonMarginTop={button_top}
ButtonMarginTopMaximized={button_top_maximized}
ExplicitButtonSpacer=4
BorderLeft={border}
BorderRight={border}
BorderBottom={border}
PaddingTop=0
PaddingBottom=0
PaddingLeft=0
PaddingRight=0
"""

METADATA = """{
  "KPlugin": {
    "Authors": [{ "Name": "Bending Unit 22" }],
    "Id": "Chicago95Luna",
    "License": "GPL-3.0",
    "Name": "Chicago95 Luna",
    "Description": "Chicago95 Windows XP Luna window decoration",
    "Version": "1.0"
  }
}
"""


def write_theme(out, dpi=96):
    out.mkdir(parents=True, exist_ok=True)
    lead = BUTTON_LEAD if dpi < LARGE_CAPTION_DPI else 0
    (out / "decoration.svg").write_text(decoration_svg())
    (out / "decoration-120.svg").write_text(decoration_svg(at_120_dpi=True))
    for kind in (*DPI_CAPTION_KINDS, "help", "alldesktops", "keepabove", "keepbelow", "shade"):
        large = kind in DPI_CAPTION_KINDS and dpi >= LARGE_CAPTION_DPI
        originals = button_originals(kind) if lead and kind in ORIGINAL_KINDS else ()
        (out / f"{kind}.svg").write_text(button_svg(kind, large, lead=lead, originals=originals))
        if kind in DPI_CAPTION_KINDS:
            (out / f"{kind}-120.svg").write_text(button_svg(kind, device_canvas=True))
    layout = {
        "title_h": TITLE_H,
        "border": BORDER,
        "button": BUTTON,
        "button_height": BUTTON + lead,
        "button_top": 2 - lead,
        "button_top_maximized": MAXIMIZED_BUTTON_TOP - lead if lead else 0,
    }
    (out / "Chicago95Lunarc").write_text(RC.format(**layout))
    (out / "metadata.json").write_text(METADATA)
    install_artwork(out, "aurorae/theme")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=HERE / "theme")
    parser.add_argument("--dpi", type=int, default=96)
    options = parser.parse_args()
    destination = options.out
    write_theme(destination, options.dpi)
    print("wrote", sorted(path.name for path in destination.iterdir()))
