#!/usr/bin/env python3
"""Builds the Chicago95Aero window decoration: the Windows 7 Aero glass frame for KWin's Aurorae engine.

usage: python3 aero/aurorae/make_aero_aurorae.py [--out DIR]

The frame is translucent glass that KWin's blur effect blurs behind (the mask-* elements mark the region), edged with
the lines DWM's atlas draws (aero/palette.py). The caption buttons are vector faces fitted to the atlas
(aero/aurorae/stops.py, written by tests/aero/fit_aero_stops.py).
"""

import base64
import importlib.util
import math
import re
from functools import partial
from pathlib import Path
from typing import NamedTuple
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stops = load("aero_aurorae_stops", HERE / "stops.py")


# Windows 7's own bitmaps for 100% scale (tools/import-windows-7-icons.py captions).
ORIGINALS = HERE / "theme/originals"


def original_image(name, x=0, y=0):
    picture = (ORIGINALS / f"{name}.png").read_bytes()
    width, height = (int.from_bytes(picture[at : at + 4]) for at in (16, 20))
    return (
        f'<image x="{x}" y="{y}" width="{width}" height="{height}" '
        f'href="data:image/png;base64,{base64.b64encode(picture).decode()}"/>'
    )


def number(value):
    return f"{value:g}"


def paint(colour, alpha):
    return f'stop-color="{colour}" stop-opacity="{number(round(alpha / 255, 3))}"'


def gradient_knots(samples, tolerance=4, positions=None):
    """Keep the ends and bends of a piecewise-linear colour ramp."""
    if len(samples) == 1 or all(sample == samples[0] for sample in samples):
        return [0]
    positions = range(len(samples)) if positions is None else positions
    kept = [0]

    def split(start, end):
        if end > start + 1:
            first, last = samples[start], samples[end]
            worst, pivot = 0, start
            for i in range(start + 1, end):
                t = (positions[i] - positions[start]) / (positions[end] - positions[start])
                error = max(abs(v - (a + (b - a) * t)) for a, b, v in zip(first, last, samples[i], strict=True))
                if error > worst:
                    worst, pivot = error, i
            if worst > tolerance:
                split(start, pivot)
                split(pivot, end)
                return
        kept.append(end)

    split(0, len(samples) - 1)
    return kept


def gradient_stops(values, attributes, offset=0, total=None, positions=None, *, keep_anchors=False):
    """Fit ramps through pixel centres, retaining abrupt bevels as hard stops."""
    samples = []
    for value in values:
        if isinstance(value, (float, int)):
            samples.append((value * 255,))
        else:
            colour, alpha = value
            rgb = bytes.fromhex(colour.lstrip("#"))
            samples.append(tuple(v * alpha / 255 for v in rgb) + (alpha,))
    positions = range(len(values)) if positions is None else positions
    indices = range(len(samples)) if keep_anchors else gradient_knots(samples, positions=positions)
    stops = []
    for k, i in enumerate(indices):
        # A large adjacent jump is a painted edge between two surfaces.
        if (
            k
            and positions[i] == positions[indices[k - 1]] + 1
            and max(abs(a - b) for a, b in zip(samples[i - 1], samples[i], strict=True)) > 48
        ):
            stops.extend(((positions[i], values[i - 1]), (positions[i], values[i])))
        stops.append((positions[i] + 0.5, values[i]))
    length = total or positions[-1] + 1
    return "".join(
        f'<stop offset="{number(round((offset + x) / length, 5))}" {attributes(value)}/>' for x, value in stops
    )


def sprite_sheet(width, height, definitions, groups):
    """Share identical paint servers across states while keeping every public element ID."""
    paints, aliases, unique = {}, {}, []
    for paint in ET.fromstring("<defs>" + "".join(definitions) + "</defs>"):
        name = paint.attrib.pop("id")
        shape = ET.tostring(paint, encoding="unicode")
        if shape in paints:
            aliases[name] = paints[shape]
        else:
            paints[shape] = name
            paint.set("id", name)
            unique.append(ET.tostring(paint, encoding="unicode"))
    art = re.sub(r"url\(#([^)]+)\)", lambda match: f"url(#{aliases.get(match[1], match[1])})", "\n".join(groups))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
        f"<defs>{''.join(unique)}</defs>\n{art}\n</svg>\n"
    )


def vertical_gradient(gradient_id, column, positions=None, *, height=None, keep_anchors=False):
    """Fit the fill or border gradient along the vertical axis."""
    units = ' gradientUnits="userSpaceOnUse"' if height is not None else ""
    return (
        f'<linearGradient id="{gradient_id}" x1="0" y1="0" x2="0" y2="{height or 1}"{units}>'
        f"{gradient_stops(column, lambda value: paint(*value), positions=positions, keep_anchors=keep_anchors)}"
        "</linearGradient>"
    )


def shade_gradient(gradient_id, shade):
    stops = gradient_stops(shade, lambda value: f'stop-color="#000000" stop-opacity="{number(value)}"')
    return f'<linearGradient id="{gradient_id}" x1="0" y1="0" x2="1" y2="0">{stops}</linearGradient>'


def face_markup(face, prefix, origin):
    """A button face at its sprite size: the centre column's gradient, the side shading, and the edge columns."""
    width, height = face["size"]
    edge = len(face["left"])
    x0, y0 = origin
    inner = width - 2 * edge
    definitions = [vertical_gradient(f"{prefix}r", face["rows"])]
    shapes = [f'<rect x="{x0 + edge}" y="{y0}" width="{inner}" height="{height}" fill="url(#{prefix}r)"/>']
    for index, band in enumerate(face["bands"]):
        top, bottom = band["rows"]
        if not any(band["shade"]):
            continue
        definitions.append(shade_gradient(f"{prefix}s{index}", band["shade"]))
        shapes.append(
            f'<rect x="{x0 + edge}" y="{y0 + top}" width="{inner}" height="{bottom - top}" '
            f'fill="url(#{prefix}s{index})"/>'
        )
    for side, offset in (("left", 0), ("right", width - edge)):
        for index, column in enumerate(face[side]):
            gradient_id = f"{prefix}{side[0]}{index}"
            definitions.append(vertical_gradient(gradient_id, column))
            shapes.append(
                f'<rect x="{x0 + offset + index}" y="{y0}" width="1" height="{height}" fill="url(#{gradient_id})"/>'
            )
    return "".join(definitions), "".join(shapes)


def face_svg(face):
    width, height = face["size"]
    definitions, shapes = face_markup(face, "f", (0, 0))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
        f"<defs>{definitions}</defs>{shapes}</svg>"
    )


def rect(x, y, width, height):
    return f"M{x},{y}h{width}v{height}h{-width}z"


# Glyph shapes in their 96 DPI sprite's pixel coordinates (BUTTON<KIND>GLYPH96): (box, layers drawn in order), each
# layer an "outline" or "body" path, filled even-odd so a ring is an outer and an inner rectangle.
CLOSE_CROSS = "M1.4 3H4.67L6.5 5.33 8.33 3h3.27L7.67 7l3.93 4H8.33L6.5 8.67 4.67 11H1.4l3.93-4z"
GLYPH_SHAPES = {
    "close": ((13, 14), [("stroke", CLOSE_CROSS), ("body", CLOSE_CROSS)]),
    "minimize": ((14, 14), [("outline", rect(0, 7, 14, 5)), ("body", rect(2, 8, 10, 3))]),
    "maximize": (
        (16, 14),
        [("outline", rect(3, 2, 13, 10) + rect(7, 6, 4, 2)), ("body", rect(4, 3, 10, 8) + rect(6, 5, 6, 4))],
    ),
    "restore": (
        (14, 14),
        [
            ("outline", "M3 0h11v11h-3v3H0V3h3z" + rect(5, 7, 2, 2)),
            ("body", "M4 2h8v8h-1V3H4z"),
            ("body", rect(2, 4, 8, 8) + rect(4, 6, 4, 4)),
        ],
    ),
}
CLOSE_OUTLINE_WIDTH = 2


def chamfered(x, y, width, height, cut):
    right, bottom = x + width, y + height
    return (
        f"M{x + cut:g} {y}H{right - cut:g}L{right} {y + cut:g}V{bottom - cut:g}L{right - cut:g} {bottom}"
        f"H{x + cut:g}L{x} {bottom - cut:g}V{y + cut:g}Z"
    )


def stacked_frames(cut):
    """Restore's two overlapping frames as one outline: the back one from (3, 1), the front one from (1, 3)."""
    near, far = 1 + cut, 13 - cut
    return (
        f"M{3 + cut:g} 1H{far:g}L13 {near:g}V{11 - cut:g}L{far:g} 11H11V{far:g}L{11 - cut:g} 13"
        f"H{near:g}L1 {far:g}V{3 + cut:g}L{near:g} 3H3V{near:g}Z"
    )


# At 96 DPI the native outlines keep part of each corner pixel (BUTTON<KIND>GLYPH96 alpha 189 and 183 of 255 on
# Minimize, 150 on Maximize and Restore): a chamfer that leaves that share of the pixel covered.
MINIMIZE_CORNER_CUT = 0.735
FRAME_CORNER_CUT = 0.907
CLOSE_BODY_96 = "M2 3H4.5L6.5 5l2-2H11v.5L7.5 7l3.5 3.5v.5H8.5l-2-2-2 2H2v-.5L5.5 7 2 3.5Z"
CAPTION_OUTLINES_96 = {
    "close": "M2 2H5l1.5 1.5L8 2h3l1 1v1L9 7l3 3v1l-1 1H8l-1.5-1.5L5 12H2l-1-1v-1l3-3-3-3V3Z",
    "minimize": chamfered(1, 7, 12, 5, MINIMIZE_CORNER_CUT),
    "maximize": chamfered(3, 2, 12, 10, FRAME_CORNER_CUT) + rect(7, 6, 4, 2),
    "restore": stacked_frames(FRAME_CORNER_CUT) + rect(5, 7, 2, 2),
}
SILVER_INK_96 = (3, (255, 255, 255, 240, 232, 227, 222, 218))
CAPTION_INK_96 = {
    "close": SILVER_INK_96,
    "minimize": (8, (255, 238, 228)),
    "maximize": SILVER_INK_96,
    "restore": (2, (255, 255, 255, 255, 243, 234, 229, 225, 221, 217)),
}


def glyph_markup(kind, colours, prefix="g", origin=(0, 0), *, optical=False):
    """A glyph's shapes at origin: dark outline under a white body that darkens towards its foot."""
    (_, height), layers = GLYPH_SHAPES[kind]
    x0, y0 = origin
    outline, outline_alpha = colours["outline"]
    body_id = f"{prefix}{kind}"
    if optical:
        first, shades = CAPTION_INK_96[kind]
        knots = "".join(
            f'<stop offset="{(row + 0.5) / height:g}" stop-color="#{shade:02x}{shade:02x}{shade:02x}"/>'
            for row, shade in enumerate(shades, first)
        )
        start = 0
        body = [("body", CLOSE_BODY_96)] if kind == "close" else layers[1:]
        layers = [("outline", CAPTION_OUTLINES_96[kind]), *body]
    else:
        start = y0
        knots = f'<stop offset="0" {paint(*colours["top"])}/><stop offset="1" {paint(*colours["bottom"])}/>'
    gradient = (
        f'<linearGradient id="{body_id}" x1="0" y1="{start}" x2="0" y2="{start + height}" '
        f'gradientUnits="userSpaceOnUse">{knots}</linearGradient>'
    )
    opacity = number(round(outline_alpha / 255, 3))
    shapes = {
        "outline": lambda path: f'<path d="{path}" fill="{outline}" fill-opacity="{opacity}" fill-rule="evenodd"/>',
        "stroke": lambda path: (
            f'<path d="{path}" fill="none" stroke="{outline}" stroke-opacity="{opacity}" '
            f'stroke-width="{CLOSE_OUTLINE_WIDTH}" stroke-linejoin="round"/>'
        ),
        "body": lambda path: f'<path d="{path}" fill="url(#{body_id})" fill-rule="evenodd"/>',
    }
    drawn = "".join(shapes[layer](path) for layer, path in layers)
    return gradient, f'<g transform="translate({number(x0)},{number(y0)})">{drawn}</g>'


def glyph_svg(kind, colours):
    (width, height), _ = GLYPH_SHAPES[kind]
    gradient, shapes = glyph_markup(kind, colours)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
        f"<defs>{gradient}</defs>{shapes}</svg>"
    )


palette = load("aero_palette", HERE.parent / "palette.py")

SIDE, TOP, MIDDLE = palette.BORDER, palette.TITLE_HEIGHT, 16
FRAME_W, FRAME_H = 2 * SIDE + MIDDLE, TOP + MIDDLE + SIDE
MAX_ROWS = TOP - SIDE  # a maximized window keeps the caption without the border pushed off screen
GAP = 8
PIECES = ("topleft", "top", "topright", "left", "center", "right", "bottomleft", "bottom", "bottomright")


class Frame(NamedTuple):
    """A frame's borders around a stretchable middle, the radii of its outline and, above
    and below, of the lines around the client. The outline's radius shrinks by corner_shrink with each pixel inwards.
    A mitred dark line turns its corners along a diagonal instead of an arc."""

    side: int
    top: int
    top_radius: float
    bottom_radius: float
    client_dark_radii: tuple[float, float] = (0, 0)
    client_light_radii: tuple[float, float] = (0, 0)
    corner_shrink: float = 1
    client_dark_mitred: bool = False

    @property
    def width(self):
        return 2 * self.side + MIDDLE

    @property
    def height(self):
        return self.top + MIDDLE + self.side


RESTORED = Frame(
    SIDE,
    TOP,
    palette.TOP_RADIUS,
    palette.BOTTOM_RADIUS,
    client_dark_radii=(1, 1),
    client_light_radii=(2, 1.65),
    corner_shrink=1.25,
    client_dark_mitred=True,
)
# The 144 DPI guest's frame in device pixels (tests/references/themes/win7/widget-gallery): 7 and 40 rows of glass
# between the same one-pixel lines, with wider corners. The decoration paints these pieces on a 150% output's pixel
# grid.
RESTORED_144 = Frame(11, 44, top_radius=7.5, bottom_radius=7.25, client_dark_radii=(1, 1), client_light_radii=(2, 2))


def piece_boxes(x0, geometry=RESTORED):
    """The nine-slice pieces of a frame drawn at x0, as (name, (left, top, right, bottom))."""
    side, top = geometry.side, geometry.top
    columns = (x0, x0 + side, x0 + side + MIDDLE, x0 + geometry.width)
    rows = (0, top, top + MIDDLE, geometry.height)
    return [
        (PIECES[3 * row + column], (columns[column], rows[row], columns[column + 1], rows[row + 1]))
        for row in range(3)
        for column in range(3)
    ]


def rounded_path(box, radii, mitred=False):
    """A box with its corners (top left, top right, bottom right, bottom left) rounded by radii, or cut straight."""
    left, top, right, bottom = box
    top_left, top_right, bottom_right, bottom_left = radii

    def turn(radius, x, y):
        if not radius:
            return ""
        return f"L{x},{y}" if mitred else f"A{radius},{radius} 0 0 1 {x},{y}"

    return (
        f"M{left},{top + top_left}"
        + turn(top_left, left + top_left, top)
        + f"H{right - top_right}"
        + turn(top_right, right, top + top_right)
        + f"V{bottom - bottom_right}"
        + turn(bottom_right, right - bottom_right, bottom)
        + f"H{left + bottom_left}"
        + turn(bottom_left, left, bottom - bottom_left)
        + "z"
    )


# DWM's glass ends at whole pixels in a rounded corner: how far in each row starts, from the corner on.
CORNER_STEPS = (5, 3, 2, 1, 1, 1)


def stepped_path(box, radii, _mitred=False):
    """A box whose rounded corners are DWM's steps of whole pixels."""
    left, top, right, bottom = box
    top_left, top_right, bottom_right, bottom_left = radii

    def side(x, inwards, upper, lower):
        """One side from the top down."""
        rows = [(top + row, x + inwards * step) for row, step in enumerate(CORNER_STEPS)] if upper else []
        foot = [(bottom - 1 - row, x + inwards * step) for row, step in enumerate(CORNER_STEPS)] if lower else []
        steps = [*rows, (top + len(rows), x), *reversed(foot)]
        ends = [*(row for row, _ in steps[1:]), bottom]
        return [(at, y) for (start, at), end in zip(steps, ends, strict=True) for y in (start, end)]

    outline = [*side(right, -1, top_right, bottom_right), *reversed(side(left, 1, top_left, bottom_left))]
    return "M" + "L".join(f"{x},{y}" for x, y in outline) + "z"


def clipped(shape, piece, outline=rounded_path):
    """The part of a rounded box inside a piece: their overlap, keeping a corner's rounding where the piece holds it."""
    box, radii, *mitred = shape
    left, top = max(box[0], piece[0]), max(box[1], piece[1])
    right, bottom = min(box[2], piece[2]), min(box[3], piece[3])
    if right <= left or bottom <= top:
        return ""
    corners = ((left, top), (right, top), (right, bottom), (left, bottom))
    own = ((box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3]))
    kept = tuple(radius if corner == mine else 0 for corner, mine, radius in zip(corners, own, radii, strict=True))
    return outline((left, top, right, bottom), kept, *mitred)


def inset(x0, distance, geometry=RESTORED):
    """The window outline moved distance pixels inwards, its corner radii shrinking with it."""
    box = (x0 + distance, distance, x0 + geometry.width - distance, geometry.height - distance)
    shrunk = distance * geometry.corner_shrink
    top, bottom = max(geometry.top_radius - shrunk, 0), max(geometry.bottom_radius - shrunk, 0)
    return box, (top, top, bottom, bottom)


def around_client(x0, distance, geometry=RESTORED):
    """The client area grown by distance pixels: the outline of the client, of its dark line, then of its light one."""
    side, top = geometry.side, geometry.top
    above, below = ((0, 0), geometry.client_dark_radii, geometry.client_light_radii)[distance]
    box = (x0 + side - distance, top - distance, x0 + side + MIDDLE + distance, top + MIDDLE + distance)
    return box, (above, above, below, below), geometry.client_dark_mitred and distance == 1


def frame_layers(x0, state, glass, geometry=RESTORED):
    """(fill, opacity, outer shape, inner shape): glass, then the lines DWM draws over it, outside in."""
    lines = palette.FRAME_LINES
    color, opacity = glass
    outline, client = partial(inset, x0, geometry=geometry), partial(around_client, x0, geometry=geometry)
    tint = [(color, opacity, outline(0), client(0))] if opacity else []
    return tint + [
        (*lines["outer"][state], outline(0), outline(1)),
        (*lines["highlight"][state], outline(1), outline(2)),
        (*lines["client_light"][state], client(2), client(1)),
        (*lines["client_dark"][state], client(1), client(0)),
    ]


def ring(fill, alpha, outer, inner, piece, outline=rounded_path):
    if not clipped(outer, piece):
        return ""
    path = clipped(outer, piece, outline) + clipped(inner, piece)
    return f'<path d="{path}" fill="{fill}" fill-opacity="{number(round(alpha / 255, 4))}" fill-rule="evenodd"/>'


CORNER = 8


def original_corner(name, box, state, *, joint):
    """A corner's bitmap, with its own piece of the lines where the client's sides join."""
    left, top, right, bottom = box
    upper, near_left = name.startswith("top"), name.endswith("left")
    markup = original_image(
        f"frame-{name}-{state}", left if near_left else right - CORNER, top if upper else bottom - CORNER
    )
    if not joint:
        return markup
    return markup + original_image(
        f"joint-{name}-{state}", right - 2 if near_left else left, bottom - 2 if upper else top
    )


def original_corner_piece(name, box, x0, state, glass):
    """A corner at 100%: the glass in DWM's steps, the bitmap, and the lines down to the client."""
    left, top, right, bottom = box
    tint, *lines = frame_layers(x0, state, glass) if glass[1] else (None, *frame_layers(x0, state, glass))
    straight = (left, top + CORNER, right, bottom)
    return (
        (ring(*tint, box, stepped_path) if tint else "")
        + ("".join(ring(*line, straight) for line in lines[:2]) if name.startswith("top") else "")
        + original_corner(name, box, state, joint=True)
    )


def piece_group(element_id, box, shapes):
    left, top, right, bottom = box
    bounds = f'<rect x="{left}" y="{top}" width="{right - left}" height="{bottom - top}" fill="none"/>'
    return f'<g id="{element_id}">{bounds}{shapes}</g>'


def frame(prefix, x0, state, *, glass=None, geometry=RESTORED, originals=False):
    glass = palette.FRAME_GLASS[state] if glass is None else glass
    layers = frame_layers(x0, state, glass, geometry)

    def shapes(name, box):
        if originals and name.endswith(("left", "right")) and name not in ("left", "right"):
            return original_corner_piece(name, box, x0, state, glass)
        return "".join(ring(*layer, box) for layer in layers)

    pieces = [piece_group(f"{prefix}{name}", box, shapes(name, box)) for name, box in piece_boxes(x0, geometry)]
    return "\n".join(
        [*pieces, f'<rect id="{prefix}hint-stretch-borders" x="{x0}" y="0" width="1" height="1" fill="none"/>']
    )


def maximized(prefix, x0, state):
    """A maximized window's caption: glass with the client lines along its foot, the same band in every piece."""
    glass, glass_alpha = palette.MAXIMIZED_GLASS[state]
    light, light_alpha = palette.FRAME_LINES["client_light"][state]
    dark, dark_alpha = palette.FRAME_LINES["client_dark"][state]
    band = (
        f'<rect x="{x0}" y="0" width="{FRAME_W}" height="{MAX_ROWS}" fill="{glass}" '
        f'fill-opacity="{number(round(glass_alpha / 255, 4))}"/>'
        f'<rect x="{x0}" y="{MAX_ROWS - 2}" width="{FRAME_W}" height="1" fill="{light}" '
        f'fill-opacity="{number(round(light_alpha / 255, 4))}"/>'
        f'<rect x="{x0}" y="{MAX_ROWS - 1}" width="{FRAME_W}" height="1" fill="{dark}" '
        f'fill-opacity="{number(round(dark_alpha / 255, 4))}"/>'
    )
    return "\n".join(f'<g id="{prefix}{name}">{band}</g>' for name in PIECES)


class Light(NamedTuple):
    color: str
    corner: dict
    side: tuple


def frame_light(state, *, native_glass):
    """The light of a window in this state. The glass effect tints what lies behind the frame; without it, the light is
    painted under the frame's own tint, whose share is made up for."""
    if native_glass:
        share = palette.NATIVE_INACTIVE_GLOW if state == "inactive" else 1
        corner = {part: (lean, faded(stops, share)) for part, (lean, stops) in palette.NATIVE_CORNER_GLOW.items()}
        return Light(palette.NATIVE_LIGHT, corner, palette.NATIVE_SIDE_REFLECTION[state])
    strength = 1 / (1 - palette.FRAME_GLASS[state][1] / 255)
    share = palette.INACTIVE_REFLECTION if state == "inactive" else 1
    stops = faded(palette.CORNER_GLOW[state], strength)
    corner = {part: (lean, stops) for part, lean in palette.CORNER_GLOW_LEAN.items()}
    return Light(palette.LIGHT, corner, faded(palette.SIDE_REFLECTION, share * strength))


def faded(stops, share):
    return [(position, opacity * share) for position, opacity in stops]


def light_stops(color, stops, extent=1):
    return "".join(
        f'<stop offset="{number(round(position / extent, 4))}" stop-color="{color}" '
        f'stop-opacity="{number(round(min(opacity, 1), 4))}"/>'
        for position, opacity in stops
    )


def corner_glow(side, state, x0=0, *, native_glass=False, outline_path=rounded_path, lines_join=False):
    """The light of an upper corner, clear of the frame's outer line and rounded with it: the caption's rows, then
    the side border below them, where the same light reaches further down."""
    size, name, left = palette.CORNER_GLOW_SIZE, f"glow-{side}-{state}", side == "left"
    near = x0 if left else x0 + size
    light = frame_light(state, native_glass=native_glass)
    radius = palette.TOP_RADIUS - RESTORED.corner_shrink
    outline = (x0 + left, 1, x0 + size - (not left), size), (radius, 0, 0, 0) if left else (0, radius, 0, 0)
    drawn = []
    # The client's dark line is opaque: the light stops before it, but reaches the pixel where the client's lines join.
    glass, seam = SIDE - 1, TOP - 1
    joint = (x0 + glass, seam, x0 + SIDE, TOP) if left else (x0 + size - SIDE, seam, x0 + size - glass, TOP)
    border = (x0, seam, x0 + glass, size) if left else (x0 + size - glass, seam, x0 + size, size)
    for part, box in (("caption", (x0, 0, x0 + size, seam)), ("side", border)):
        lean, stops = light.corner[part]
        extent = stops[-1][0]
        reach = extent / (1 + lean**2)
        far = near + (reach if left else -reach)
        lit = [box, joint] if part == "caption" and lines_join else [box]
        path = "".join(clipped(outline, piece, outline_path) for piece in lit)
        drawn.append(
            f'<linearGradient id="{name}-{part}" gradientUnits="userSpaceOnUse" x1="{near}" y1="0" x2="{number(far)}" '
            f'y2="{number(lean * reach)}">{light_stops(light.color, stops, extent)}</linearGradient>'
            f'<path d="{path}" fill="url(#{name}-{part})"/>'
        )
    return f'<g id="{name}"><rect x="{x0}" y="0" width="{size}" height="{size}" fill="none"/>{"".join(drawn)}</g>'


def side_reflection(state, x0=0, *, native_glass=False):
    size, width, name = palette.CORNER_GLOW_SIZE, SIDE - 2, f"reflection-{state}"
    light = frame_light(state, native_glass=native_glass)
    return (
        f'<linearGradient id="{name}-rise" x2="0" y2="1">'
        f"{light_stops(light.color, light.side)}</linearGradient>"
        f'<rect id="{name}" x="{x0}" y="0" width="{width}" height="{size}" fill="url(#{name}-rise)"/>'
    )


def frame_lights(x0, *, native_glass, outline_path=rounded_path):
    step = palette.CORNER_GLOW_SIZE + GAP
    drawings = [
        partial(corner_glow, side, state, outline_path=outline_path, lines_join=outline_path is stepped_path)
        for state in ("active", "inactive")
        for side in ("left", "right")
    ] + [partial(side_reflection, state) for state in ("active", "inactive")]
    return "\n".join(draw(x0 + index * step, native_glass=native_glass) for index, draw in enumerate(drawings))


def light_svgs(outline_path=rounded_path):
    """Each light as a drawing of its own, by name."""
    size = palette.CORNER_GLOW_SIZE

    def drawing(width, markup):
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{size}">{markup}</svg>\n'

    return {
        f"{name}-{state}": drawing(width, markup)
        for state in ("active", "inactive")
        for name, width, markup in (
            ("glow-left", size, corner_glow("left", state, outline_path=outline_path)),
            ("glow-right", size, corner_glow("right", state, outline_path=outline_path)),
            ("reflection", SIDE - 2, side_reflection(state)),
        )
    }


def mask(x0):
    """The window's shape, where KWin blurs behind the glass: the frame's outline with the client inside it."""
    outline = inset(x0, 0)
    return "\n".join(
        f'<path id="mask-{name}" d="{clipped(outline, box)}"/>'
        for name, box in piece_boxes(x0)
        if clipped(outline, box)
    )


def decoration_svg(*, native_glass=False, originals=False):
    step, step_144 = FRAME_W + GAP, RESTORED_144.width + GAP
    left_144 = 5 * step
    # The glass effect tints what lies behind the frame itself.
    glass = ("none", 0) if native_glass else None
    body = "\n".join(
        [
            frame("decoration-", 0, "active", glass=glass, originals=originals),
            frame("decoration-inactive-", step, "inactive", glass=glass, originals=originals),
            maximized("decoration-maximized-", 2 * step, "active"),
            maximized("decoration-maximized-inactive-", 3 * step, "inactive"),
            mask(4 * step),
            frame("decoration-144-", left_144, "active", glass=glass, geometry=RESTORED_144),
            frame(
                "decoration-144-inactive-",
                left_144 + step_144,
                "inactive",
                glass=glass,
                geometry=RESTORED_144,
            ),
            frame_lights(
                left_144 + 2 * step_144,
                native_glass=native_glass,
                outline_path=stepped_path if originals else rounded_path,
            ),
        ]
    )
    width = left_144 + 2 * step_144 + 6 * (palette.CORNER_GLOW_SIZE + GAP)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{palette.CORNER_GLOW_SIZE}">\n'
        f"{body}\n</svg>\n"
    )


# Aurorae's button states, each a (window, Windows 7 state) of the atlas.
AURORAE_STATES = {
    "active": ("active", "normal"),
    "hover": ("active", "hot"),
    "pressed": ("active", "pressed"),
    "deactivated": ("active", "disabled"),
    "inactive": ("inactive", "normal"),
    "hover-inactive": ("inactive", "hot"),
    "pressed-inactive": ("inactive", "pressed"),
    "deactivated-inactive": ("inactive", "disabled"),
}
BUTTON_FACES = {"minimize": "caption-end", "maximize": "caption", "restore": "caption", "close": "close"}


def button_face(face):
    # The atlas surrounds each cell with a copy of its outer pixels for
    # stretching. DWM paints the cell without that ring.
    return {
        **face,
        "size": (face["size"][0] - 2, face["size"][1] - 2),
        "rows": face["rows"][1:-1],
        "left": [column[1:-1] for column in face["left"][1:]],
        "right": [column[1:-1] for column in face["right"][:-1]],
        "bands": [{**band, "rows": (band["rows"][0] - 1, band["rows"][1] - 1)} for band in face["bands"]],
    }


# DWMWindow's caption faces keep this many rows at the top and at the bottom (aero.msstyles SIZINGMARGINS).
CAPTION_MARGIN_ROWS = (6, 8)


def premultiplied(value):
    colour, alpha = value
    return [*(channel * alpha / 255 for channel in bytes.fromhex(colour[1:])), alpha]


def unpremultiplied(sample):
    *channels, alpha = sample
    if not alpha:
        return "#000000", 0
    return "#{:02X}{:02X}{:02X}".format(*(min(255, round(channel * 255 / alpha)) for channel in channels)), round(alpha)


def dwm_stretched(column):
    """A cell column as DWM draws it: the margin rows as they are, the ones between them sampled bilinearly from a
    span half a texel short at each end."""
    top, bottom = CAPTION_MARGIN_ROWS
    last = len(column) - bottom
    count = last - top
    samples = [premultiplied(value) for value in column]

    def sampled(row):
        position = top + (row - top + 0.5) * (count - 1) / count
        above = int(position)
        share = position - above
        return unpremultiplied([a + (b - a) * share for a, b in zip(samples[above], samples[above + 1], strict=True)])

    return [sampled(row) if top <= row < last else value for row, value in enumerate(column)]


def stretched_face(face):
    return {
        **face,
        "rows": dwm_stretched(face["rows"]),
        "left": [dwm_stretched(column) for column in face["left"]],
        "right": [dwm_stretched(column) for column in face["right"]],
    }


# The outline, rim and inner highlight turn about one centre at the rounded
# ends of the 96-DPI group: columns in from the end, and the row it sits on.
CAPTION_TURN = (5, 15)


def squeezed(stops, count):
    """DWM keeps a cell's columns at both ends and drops the rest from its middle."""
    return [*stops[: (count + 1) // 2], *stops[len(stops) - count // 2 :]]


def squeezed_columns(count, width):
    """Where the columns of a squeezed cell start: whole pixels in from each of its ends."""
    return [*range((count + 1) // 2), *(width - column for column in range(count // 2, 0, -1))]


def caption_glow(kind, width, prefix):
    """DWM's hover glow where it overlaps the cell: the ring around the hollow that leaves the face clear."""
    glow = palette.CLOSE_GLOW if kind == "close" else palette.CAPTION_GLOW
    left, bottom, radius = (palette.GLOW_HOLLOW[name] for name in ("left", "bottom", "radius"))
    right = width - glow["hollow_right"]
    reach = glow["reach"] + 0.5
    ramp = "".join(
        f'<stop offset="{number(round(x / width, 5))}" stop-color="{glow["colour"]}" stop-opacity="{glow[level]}"/>'
        for x, level in ((0.5, "ends"), (reach, "peak"), (width - reach, "peak"), (width - 0.5, "ends"))
    )
    hollow = (
        f"M{left} 0V{number(bottom - radius)}a{radius} {radius} 0 0 0 {radius} {radius}"
        f"H{right - radius}a{radius} {radius} 0 0 0 {radius} -{radius}V0Z"
    )
    return (
        f'<linearGradient id="{prefix}Glow" x1="0" y1="0" x2="1" y2="0">{ramp}</linearGradient>',
        f'<path d="{rect(0, 0, width, palette.BUTTON_HEIGHT)}{hollow}" fill="url(#{prefix}Glow)" fill-rule="evenodd"/>',
    )


def caption_cell(kind, face, width, prefix, *, hot=False):
    """A 96-DPI cell as DWM draws it: straight seams where cells join, three lines turning at the group's ends."""
    height = palette.BUTTON_HEIGHT
    face = stretched_face(face)
    rows = face["rows"]
    lines = len(face["left"])
    centre, turn = CAPTION_TURN
    inner = centre - lines
    definitions = [vertical_gradient(f"{prefix}Gloss", rows, height=height)]
    # No tint over an opaque highlight or lip reaches the colours of its ends: such a row takes the atlas' own,
    # column by column, which only a cell of whole pixels has.
    own_rows = {
        row: name
        for row, name in ((height - 3, "highlight"), (height - 2, "lip"))
        if rows[row][1] == 255 and float(width).is_integer()
    }
    shapes = []

    def column(name, x, profile):
        definitions.append(vertical_gradient(f"{prefix}{name}", profile, height=height))
        shapes.append(f'<path d="{rect(x, 0, 1, height)}" fill="url(#{prefix}{name})"/>')

    def turned_gradient(gradient_id, depth, profile, foot, direction):
        foot_row = height - depth - 1
        if depth and foot_row in own_rows:
            # An arc joins its own row at its tangent, where that row still has its edge colour.
            tangent = inner if direction > 0 else -inner - 1
            return vertical_gradient(
                gradient_id,
                [*profile[: turn + 1], face[own_rows[foot_row]][tangent]],
                positions=[*range(turn + 1), foot_row],
                height=height,
            )
        return vertical_gradient(gradient_id, [*profile[:turn], *[foot] * (height - turn)], height=height)

    def turned(name, depth, profile, foot, end, direction):
        # A filled band keeps the element's bounds on the cell: a stroke's would reach half a pixel above it.
        outer, radius = end + direction * depth, centre - depth
        sweep = int(direction < 0)
        definitions.append(turned_gradient(f"{prefix}{name}", depth, profile, foot, direction))
        shapes.append(
            f'<path d="M{outer} 0V{turn}a{radius} {radius} 0 0 {sweep} {direction * radius} {radius}v-1'
            f'a{radius - 1} {radius - 1} 0 0 {1 - sweep} {-direction * (radius - 1)} {1 - radius}V0Z" '
            f'fill="url(#{prefix}{name})"/>'
        )

    feet = rows[-1], rows[-2], rows[-3]
    if kind == "minimize":
        body = f"M{lines} 0V{turn}a{inner} {inner} 0 0 0 {inner} {inner}V{height}"
        for index, (profile, foot) in enumerate(zip(face["left"], feet, strict=True)):
            turned(f"Left{index}", index, profile, foot, 0, 1)
    else:
        body = f"M{lines - 1} 0V{height}"
        for index, profile in enumerate(face["left"][:-1]):
            column(f"Left{index}", index, profile)
    if kind == "close":
        body += f"H{width - centre}V{turn + inner}a{inner} {inner} 0 0 0 {inner} -{inner}V0Z"
        for index, (profile, foot) in enumerate(zip(reversed(face["right"]), feet, strict=True)):
            turned(f"Right{index}", index, profile, foot, width, -1)
    else:
        body += f"H{width - 1}V0Z"
        column("Right", width - 1, face["right"][-1])
    shapes.insert(0, f'<path d="{body}" fill="url(#{prefix}Gloss)"/>')
    columns = round(width)
    edges = [*squeezed_columns(columns, width), width]
    body_span = lines - (kind != "minimize"), columns - (lines if kind == "close" else 1)

    def row_span(name):
        corner_inset = lines if name == "highlight" else centre
        return corner_inset if kind == "minimize" else lines - 1, columns - (corner_inset if kind == "close" else 1)

    for row, name in own_rows.items():
        across = [
            face["left"][-1][row],
            *squeezed(face[name], int(width) - 2 * lines),
            *(line[row] for line in face["right"][:-1]),
        ]
        ramp = gradient_stops(across, lambda value: paint(*value), offset=lines - 1, total=width)
        definitions.append(
            f'<linearGradient id="{prefix}{name}" x1="0" y1="0" x2="{width}" y2="0" '
            f'gradientUnits="userSpaceOnUse">{ramp}</linearGradient>'
        )
        first, last = row_span(name)
        shapes.append(f'<path d="{rect(first, row, edges[last] - first, 1)}" fill="url(#{prefix}{name})"/>')
    for index, tint in enumerate(face["tints"]):
        top, bottom = tint["rows"]
        if top in own_rows or not any(tint["cover"]):
            continue
        # The lip's tint stops where the lip turns up into the rounded end, as the lip's own row does.
        first, last = row_span("lip") if top == height - 2 else body_span
        ramp = gradient_stops(
            squeezed(tint["cover"], columns)[first:last],
            lambda value, colour=tint["colour"]: f'stop-color="{colour}" stop-opacity="{number(value)}"',
            total=width,
            positions=edges[first:last],
        )
        definitions.append(
            f'<linearGradient id="{prefix}Sides{index}" x1="0" y1="0" x2="{number(width)}" y2="0" '
            f'gradientUnits="userSpaceOnUse">{ramp}</linearGradient>'
        )
        span = rect(first, top, edges[last] - first, bottom - top)
        shapes.append(f'<path d="{span}" fill="url(#{prefix}Sides{index})"/>')
    if hot:
        glow, ring = caption_glow(kind, width, prefix)
        definitions.append(glow)
        shapes.append(ring)
    return "".join(definitions), "".join(shapes)


# Optical masters in the guest's 144-DPI button coordinates. The high-DPI
# maximize ring and X have heavier strokes than a scaled 96-DPI glyph.
LARGE_CAPTION_PATHS = {
    "minimize": rect(15, 17, 16, 4),
    "maximize": rect(11, 7, 18, 14) + rect(15, 10, 10, 8),
    "close": "M28.5 7h5l3.5 3.5 3.5-3.5h5l-7 7 7 7h-5L37 17.5 33.5 21h-5l7-7z",
    "restore": ("M14,6h15v13h-2V8H14z " + rect(11, 9, 15, 13) + rect(15, 13, 7, 5)),
}


DOUBLE_DENSITY_STRAIGHT_GLYPHS = {
    "minimize": rect(20, 23, 21, 5),
    "maximize": rect(14, 9, 25, 19) + rect(20, 13, 13, 11),
}
# GTK rasterizes this glyph on a 2× grid before the compositor scales it.
GTK_RESTORE_PATH = "M14,6h15v14h-2V8H14z " + rect(11, 9, 15, 13) + rect(15, 13, 7, 5)
GTK_CLOSE_PATH = "M38 9h7l4.5 5L54 9h7l-9 10 9 9h-7l-4.5-5-4.5 5h-7l9-9Z"


def large_caption_glyph(kind, colours, prefix, x0, pixel_density=None, *, crisp=False):
    body = f"g{prefix}LargeGlyph"
    native_restore = kind == "restore" and pixel_density is None
    if colours["top"] == colours["bottom"]:
        stops_markup = f"<stop {paint(*colours['top'])}/>"
    else:
        # The SP1 glyph stays white across the top bevel, then shades to grey.
        if kind == "minimize":
            samples = ((0.125, 255), (0.375, 244), (0.625, 232), (0.875, 225))
        elif native_restore:
            samples = (
                (5.5 / 16, 255),
                (6.5 / 16, 245),
                (7.5 / 16, 239),
                (8.5 / 16, 234),
                (13.5 / 16, 220),
                (15.5 / 16, 216),
            )
        else:
            samples = (
                (4.5 / 14, 255),
                (5.5 / 14, 242),
                (6.5 / 14, 236),
                (7.5 / 14, 232),
                (10.5 / 14, 223),
                (13.5 / 14, 216),
            )
        if crisp and kind == "close" and pixel_density == 2:
            samples = tuple((at, min(255, shade + 2)) for at, shade in samples)
        stops_markup = "".join(
            f'<stop offset="{at}" stop-color="#{shade:02x}{shade:02x}{shade:02x}"/>' for at, shade in samples
        )
    gradient = f'<linearGradient id="{body}" x2="0" y2="1">{stops_markup}</linearGradient>'
    # A GTK HiDPI icon is rasterized at twice the logical size before it is
    # displayed. Keep axis-aligned glyph edges on that source pixel grid.
    double_density = pixel_density == 2 and kind in DOUBLE_DENSITY_STRAIGHT_GLYPHS
    path = DOUBLE_DENSITY_STRAIGHT_GLYPHS[kind] if double_density else LARGE_CAPTION_PATHS[kind]
    if crisp and double_density and kind == "minimize":
        # At 150% GTK 3 downsamples its 2x buffer. Include the two end
        # samples needed by the native sixteen-by-four device-pixel bar.
        path = rect(20, 22, 22, 6)
    if crisp and kind == "close" and pixel_density == 2:
        path = GTK_CLOSE_PATH
        double_density = True
    if kind == "restore" and not native_restore:
        path = GTK_RESTORE_PATH
    scale = ".5" if double_density else "0.66666667"
    # The 40-pixel caption cell is narrower than a simple 1.5× scale of
    # the 27-unit SVG canvas. Keep its square-shouldered glyphs on the device grid.
    transform = f"scale({scale})"
    if kind in ("maximize", "restore") and pixel_density is None:
        transform = f"scale({palette.LARGE_BUTTON_WIDTHS['maximize'] / 40:g} {scale})"
    outline, alpha = colours["outline"]
    rendering = ' shape-rendering="crispEdges"' if crisp else ""
    edges = rendering if kind in ("minimize", "maximize") else ""
    shape = (
        f'<g transform="translate({x0:g} 0) {transform}"{edges}>'
        f'<path d="{path}" stroke="{outline}" stroke-opacity="{number(alpha / 255)}" '
        'stroke-width="2" '
        f'stroke-linejoin="{"round" if kind == "close" else "miter"}" fill="none"/>'
        f'<path d="{path}" fill="url(#{body})" fill-rule="evenodd"{rendering}/></g>'
    )
    return gradient, shape


def caption_rim(left, top, right, bottom, left_radius, right_radius, *, left_edge=True, right_edge=True):
    """The lower corners and two sides of a caption cell."""
    edge = f"M{left:g} {top:g}V{bottom - left_radius:g}" if left_edge else f"M{left + left_radius:g} {bottom:g}"
    if left_radius and left_edge:
        edge += f"a{left_radius} {left_radius} 0 0 0 {left_radius} {left_radius}"
    edge += f"H{right - right_radius:g}"
    if right_radius:
        edge += f"a{right_radius} {right_radius} 0 0 0 {right_radius} -{right_radius}"
    return edge + (f"V{top:g}" if right_edge else "")


# Gradient anchors for the active, resting 144-DPI buttons. Estimate the
# face paint over the adjacent glass in the dark, light and blue VM captures.
# Row indices refer to the 30-pixel native face before scaling.
LARGE_ACTIVE_FACE = {
    "minimize": (
        (0, "#FCFCFC", 255),
        (1, "#F4F4F4", 157),
        (3, "#F4F4F4", 156),
        (6, "#DEDEDF", 133),
        (9, "#D3D3D3", 123),
        (12, "#CFCFCF", 119),
        (13, "#B0B0B0", 99),
        (14, "#7F7F7F", 77),
        (15, "#323132", 58),
        (17, "#1B1A1B", 53),
        (21, "#131319", 52),
        (24, "#52566D", 68),
        (26, "#888FA7", 77),
        (27, "#E5E7EF", 146),
        (28, "#010101", 154),
        (29, "#FDFDFD", 164),
    ),
    "maximize": (
        (0, "#FCFCFC", 255),
        (1, "#F6F6F6", 174),
        (3, "#F5F5F5", 174),
        (7, "#E2E2E2", 153),
        (12, "#DADADA", 145),
        (13, "#C7C7C7", 127),
        (14, "#AAAAAA", 108),
        (15, "#7E7E7E", 89),
        (21, "#6C6D70", 79),
        (23, "#737687", 85),
        (26, "#A8ADBF", 99),
        (27, "#EDEEF2", 160),
        (28, "#262627", 183),
        (29, "#FDFDFD", 177),
    ),
    "close": (
        (0, "#FCFCFC", 255),
        (1, "#FDAFA1", 222),
        (6, "#F08A77", 221),
        (9, "#ED816E", 221),
        (12, "#EC7F6B", 221),
        (15, "#D53418", 221),
        (17, "#D43217", 221),
        (21, "#D3361A", 221),
        (23, "#D44C2E", 221),
        (26, "#E17C5C", 221),
        (27, "#F4B8A6", 221),
        (28, "#582C23", 249),
        (29, "#FEFEFE", 196),
    ),
}

# The straight shared seam uses a dark trailing edge on Minimize and a
# translucent leading highlight on Maximize. Each occupies one 144-DPI pixel.
LARGE_ACTIVE_JOINED_EDGES = {
    "minimize": {
        "right": (
            (0, "#828282", 215),
            (1, "#808080", 210),
            (12, "#616161", 186),
            (15, "#262625", 151),
            (21, "#1C1E1E", 146),
            (27, "#45454A", 157),
            (28, "#232325", 181),
            (29, "#FDFDFD", 175),
        ),
    },
    "maximize": {
        "left": (
            (0, "#FCFCFC", 255),
            (1, "#FDFDFD", 215),
            (12, "#F2F2F2", 200),
            (15, "#DFDEDF", 172),
            (21, "#DDDDDF", 169),
            (27, "#F8F8FA", 208),
            (28, "#232325", 181),
            (29, "#FEFEFE", 175),
        ),
        "right": (
            (0, "#FCFCFC", 255),
            (1, "#FAFBFA", 204),
            (12, "#ECECEC", 190),
            (15, "#CECECF", 159),
            (21, "#CCCBCD", 155),
            (27, "#EEEFF4", 177),
            (28, "#343434", 196),
            (29, "#FEFEFE", 190),
        ),
    },
}

# The dark red divider is straight where Close meets Maximize.
LARGE_CLOSE_DIVIDER = (
    (0, "#946A61", 247),
    (1, "#94675E", 250),
    (6, "#8B4F44", 249),
    (12, "#89473C", 248),
    (15, "#791907", 245),
    (21, "#781807", 245),
    (26, "#7E3023", 246),
    (27, "#883729", 246),
    (28, "#5F2216", 248),
    (29, "#FEFEFE", 190),
)

# The red bevel inside the outer grey rim turns into the dark lower lip.
LARGE_CLOSE_INNER_BEVEL = (
    (0, "#5B4743", 255),
    (1, "#58433E", 253),
    (12, "#492D27", 251),
    (15, "#380D04", 249),
    (21, "#370E05", 249),
    (25, "#491904", 247),
    (28, "#582B23", 249),
    (29, "#582B23", 249),
)

LARGE_CLOSE_INNER_HIGHLIGHTS = (
    (
        (0, "#FCFCFC", 255),
        (1, "#F3D8D3", 221),
        (6, "#EAC4BF", 221),
        (12, "#E7BFB9", 220),
        (15, "#D59A92", 220),
        (21, "#D79992", 219),
        (26, "#E1B9B2", 218),
        (27, "#F0DAD5", 218),
        (28, "#4D1F16", 248),
        (29, "#FDFDFD", 192),
    ),
    (
        (0, "#FCFCFC", 255),
        (1, "#F1CFC9", 223),
        (6, "#E4B7B0", 224),
        (12, "#E0B0A9", 222),
        (15, "#CC8279", 222),
        (21, "#CD8378", 223),
        (26, "#A78E8D", 219),
        (29, "#FFFFFF", 132),
    ),
)

# Active disabled Close at 144 DPI, measured with the caption buttons
# shown and hidden over three solid backgrounds. Each entry is a gradient
# anchor at a physical row, with the glass colour and its opacity separated.
LARGE_DISABLED_CLOSE_FACE = (
    (0, "#FAFBFB", 166),
    (1, "#FBA89A", 121),
    (6, "#EC7E6B", 121),
    (12, "#E87360", 121),
    (15, "#CC2305", 121),
    (19, "#CC2102", 121),
    (21, "#CC2507", 121),
    (26, "#DA714F", 121),
    (27, "#F1B29F", 121),
    (28, "#55271F", 222),
    (29, "#FDFDFD", 170),
)
LARGE_DISABLED_CLOSE_DIVIDER = (
    (0, "#946A61", 224),
    (6, "#8A4E41", 223),
    (12, "#874637", 221),
    (16, "#751101", 217),
    (21, "#761303", 217),
    (27, "#853426", 219),
    (28, "#5D2014", 222),
)
LARGE_DISABLED_CLOSE_BEVEL = (
    (0, "#57423F", 225),
    (6, "#4C2F2B", 225),
    (12, "#472B25", 225),
    (16, "#330900", 222),
    (22, "#340C04", 222),
    (25, "#481D17", 219),
    (28, "#55271F", 222),
)
LARGE_DISABLED_CLOSE_HIGHLIGHTS = (
    (
        (0, "#FBFBFA", 164),
        (1, "#F4D5D1", 120),
        (6, "#EBC1B9", 120),
        (12, "#E5B9B1", 121),
        (16, "#D39289", 121),
        (21, "#D39289", 121),
        (26, "#DEB3AD", 122),
        (27, "#F0D7D3", 121),
    ),
    (
        (0, "#FAFBFB", 166),
        (1, "#F1CAC4", 121),
        (6, "#E4B1A9", 121),
        (12, "#E0A8A0", 120),
        (16, "#C3766C", 121),
        (21, "#C8786E", 121),
        (25, "#CB9E97", 121),
    ),
)


def large_disabled_close_glyph(x, *, crisp=False):
    # The grey outline and translucent white ink are adjacent fills. The
    # disabled X would darken if the two translucent shapes overlapped.
    ink = LARGE_CAPTION_PATHS["close"]
    rendering = ' shape-rendering="crispEdges"' if crisp else ""
    outline = "M29 6h5l3 3 3-3h5q1 0 1 1l-7 7 7 7q0 1-1 1h-5l-3-3-3 3h-5q-1 0-1-1l7-7-7-7q0-1 1-1z"
    return (
        f'<g transform="translate({x:g} 0) scale(0.66666667)" fill-opacity="0.4">'
        f'<path d="{outline} {ink}" fill="#7f7f7f" fill-rule="evenodd"/>'
        f'<path d="{ink}" fill="white"{rendering}/></g>'
    )


def caption_gradient(gradient_id, profile, height, *, keep_anchors=False):
    anchors, colours, alphas = zip(*profile, strict=True)
    return vertical_gradient(
        gradient_id,
        list(zip(colours, alphas, strict=True)),
        anchors,
        height=height,
        keep_anchors=keep_anchors,
    )


# The outer highlight, dark lip and inner highlight on Minimize follow
# nested quarter circles. The measured fills are separate paints over glass.
LARGE_MINIMIZE_BEVEL = (
    ((0, "#FDFDFD", 173), (3, "#FDFDFD", 175), (24, "#FDFDFD", 170), (29, "#FDFDFD", 175)),
    (
        (0, "#0E0E0E", 162),
        (6, "#090909", 159),
        (12, "#050505", 156),
        (21, "#020202", 155),
        (28, "#010101", 154),
        (29, "#010101", 154),
    ),
    (
        (0, "#FCFCFC", 255),
        (1, "#FAFAFA", 198),
        (3, "#FAFAFA", 198),
        (6, "#F2F2F2", 184),
        (12, "#EBEBEB", 176),
        (15, "#CBCBCB", 136),
        (21, "#C5C5C8", 132),
        (26, "#DADEE3", 146),
        (27, "#EBEDF2", 157),
        (28, "#0B0B0A", 159),
        (29, "#FDFDFD", 175),
    ),
)


def large_minimize_surface(width, prefix):
    height = palette.BUTTON_HEIGHT
    pixel = height / 30
    body_right = width - 2 * pixel
    radius = 7.85 * pixel
    borders = [
        caption_rim(
            inset * pixel,
            0,
            body_right if inset == 3 else width - pixel,
            height - inset * pixel,
            radius - inset * pixel,
            0,
        )
        + "Z"
        for inset in range(4)
    ]
    paths = [outer + inner for outer, inner in zip(borders[:-1], borders[1:], strict=True)] + borders[-1:]
    profiles = (*LARGE_MINIMIZE_BEVEL, LARGE_ACTIVE_FACE["minimize"])
    definitions, shapes = [], []
    for index, (path, profile) in enumerate(zip(paths, profiles, strict=True)):
        gradient = f"{prefix}Bevel{index}"
        definitions.append(caption_gradient(gradient, profile, height, keep_anchors=index == len(borders) - 1))
        shapes.append(f'<path d="{path}" fill="url(#{gradient})" fill-rule="evenodd"/>')
    # The body brightens towards the shared seam, modulating the opacity as well
    # as the colour. The horizontal highlight sits inside the inner bevel.
    split = height / 2
    for name, strength, path in (
        ("Upper", ".14", rect(3 * pixel, 0, body_right - 3 * pixel, split)),
        ("Lower", ".08", caption_rim(3 * pixel, split, body_right, height - 3 * pixel, radius - 3 * pixel, 0) + "Z"),
    ):
        sheen = f"{prefix}{name}Sheen"
        definitions.append(
            f'<linearGradient id="{sheen}" x2="1" y2="0">'
            '<stop offset=".04" stop-color="white" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="white" stop-opacity="{strength}"/></linearGradient>'
        )
        shapes.append(f'<path d="{path}" fill="url(#{sheen})"/>')
    edge = f"{prefix}Right"
    definitions.append(caption_gradient(edge, LARGE_ACTIVE_JOINED_EDGES["minimize"]["right"], height))
    shapes.append(f'<path d="{rect(width - pixel, 0, pixel, height)}" fill="url(#{edge})"/>')
    return "".join(definitions), "".join(shapes)


def large_maximize_sheen(width, prefix):
    """The glass brightens from left to right, most strongly below the split."""
    height = palette.BUTTON_HEIGHT
    pixel = height / 30
    definitions, shapes = [], []
    for name, top, bottom, shadow, shine, colour in (
        ("Upper", pixel, height / 2, 0.008, 0.075, "#FFFFFF"),
        ("Lower", height / 2, height - pixel, 0.025, 0.137, "#E4E5E3"),
    ):
        gradient = f"{prefix}{name}Sheen"
        definitions.append(
            f'<linearGradient id="{gradient}" x2="1" y2="0">'
            f'<stop stop-opacity="{shadow}"/><stop offset=".22" stop-opacity="0"/>'
            f'<stop offset=".22" stop-color="{colour}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{colour}" stop-opacity="{shine}"/></linearGradient>'
        )
        shapes.append(f'<path d="{rect(pixel, top, width - 2 * pixel, bottom - top)}" fill="url(#{gradient})"/>')
    rim = f"{prefix}RimSheen"
    definitions.append(
        f'<linearGradient id="{rim}" x2="1" y2="0">'
        '<stop stop-color="white" stop-opacity=".069"/>'
        '<stop offset="1" stop-color="white" stop-opacity=".24"/></linearGradient>'
    )
    shapes.append(f'<path d="{rect(pixel, height - pixel, width - 2 * pixel, pixel)}" fill="url(#{rim})"/>')
    return "".join(definitions), "".join(shapes)


def large_interaction_shading(kind, look, width, prefix, inset, corners):
    """Separate the pale upper bevel from the coloured glass below it."""
    if look == "pressed":
        upper = ("#542C1F", 0.36) if kind == "close" else ("#22456F", 0.35)
    else:
        upper = ("#66423A", 0.25) if kind == "close" else ("#406687", 0.21)
    if kind == "close":
        lower = ("#350600", 0.32 if look == "hot" else 0.80)
        fade = 0.38
    else:
        lower = ("#005A96", 0.80) if look == "hot" else ("#000A2D", 0.82)
        fade = 0.29
    definitions, shapes = [], []
    gloss_edge = palette.BUTTON_HEIGHT / 2
    light_limit = palette.BUTTON_HEIGHT - 3 * inset
    top = inset
    for name, (colour, strength), bottom, radius in (
        ("Upper", upper, gloss_edge, (0, 0)),
        ("Lower", lower, light_limit, corners),
    ):
        gradient = f"{prefix}{name}Shade"
        # The contrast falls away faster next to the seam than near the centre.
        points = ((0, 1), (fade / 3, 0.46), (fade * 2 / 3, 0.12), (fade, 0))
        reflected = tuple((1 - x, alpha) for x, alpha in reversed(points))
        stops = "".join(
            f'<stop offset="{x:g}" stop-color="{colour}" stop-opacity="{alpha * strength:.3f}"/>'
            for x, alpha in (*points, *reflected)
        )
        definitions.append(f'<linearGradient id="{gradient}" x2="1" y2="0">{stops}</linearGradient>')
        path = caption_rim(inset, top, width - inset, bottom, *radius) + "Z"
        shapes.append(f'<path d="{path}" fill="url(#{gradient})"/>')
        top = bottom
    # The top reflection spans the interior in a single opaque device row.
    start = 0 if kind == "maximize" else 2 * inset
    end = width if kind == "maximize" else width - (2 * inset if kind == "close" else inset)
    shapes.append(f'<rect x="{start:g}" width="{end - start:g}" height="{inset:g}" fill="#fcfcfc"/>')
    return "".join(definitions), "".join(shapes)


# The 40-pixel Maximize cell has the same bottom highlight on hover and press.
# Anchor the horizontal color ramp at the native pixel centers.
LARGE_MAXIMIZE_RIM = (
    "84CDF0 81CDF1 7ECEF2 7BCEF4 78CEF5 76CEF6 73CEF7 71CFF7 6ECFF8 6CCFF7 "
    "6ACDF8 69CFF8 69CFF9 68CEF9 68CEF9 68CEF9 68CEF9 66CEF9 66CEF9 68CEF9 "
    "68CEF9 67CEF9 66CFF9 68CFF9 68CEF9 68CEF9 69D0F9 6ACFF9 6ACEF8 6DD0F8 "
    "6FD0F8 72D0F7 74D0F8 78D0F7 7BD0F6 7ED1F5 82D0F3 85D0F2 89D0F2 8DD2F1"
).split()


# Gradient anchors along the two straight, translucent bands of the 75px Close face.
LARGE_CLOSE_BANDS = {
    "hot": {
        27: (
            (7, "#F1B779"),
            (9, "#F2C178"),
            (16, "#F6D775"),
            (18, "#F5D774"),
            (20, "#F6DB74"),
            (29, "#F6DB74"),
            (36, "#F6D774"),
            (45, "#F6D675"),
            (50, "#F6DB74"),
            (56, "#F6D875"),
            (61, "#F5CD76"),
            (66, "#F1BA7A"),
        ),
        28: (
            (7, "#B55F41"),
            (13, "#C86D48"),
            (17, "#CC6F4A"),
            (22, "#CE714A"),
            (49, "#CD714A"),
            (50, "#CD6F4A"),
            (55, "#CB704B"),
            (58, "#C96F47"),
            (61, "#C36B45"),
            (63, "#BC6644"),
            (66, "#B25E3E"),
        ),
    },
    "pressed": {
        27: (
            (7, "#CDA163"),
            (8, "#D1A662"),
            (10, "#D8AB5C"),
            (13, "#E3B350"),
            (16, "#ECBA3D"),
            (20, "#F3C029"),
            (24, "#F4C225"),
            (28, "#F4C225"),
            (33, "#F1BF2E"),
            (45, "#EDBB3D"),
            (46, "#EDBB3C"),
            (50, "#F4C226"),
            (51, "#F2C127"),
            (54, "#F0BF2C"),
            (59, "#E8B74A"),
            (63, "#D9AC5D"),
            (66, "#CEA464"),
        ),
        28: (
            (7, "#AC6247"),
            (8, "#AF6447"),
            (10, "#BB6849"),
            (13, "#C66D49"),
            (17, "#CF7048"),
            (18, "#CE7249"),
            (20, "#D27449"),
            (22, "#D27648"),
            (23, "#D17448"),
            (43, "#D0734A"),
            (50, "#D17348"),
            (56, "#CE7349"),
            (58, "#CA7048"),
            (61, "#C16D48"),
            (66, "#A96144"),
        ),
    },
}


def large_interaction_reflections(kind, look, width, prefix, pixel, radii):
    """The lower reflection and lip in the Windows 7 hover/held glass."""
    # The lip stays slightly transparent so the local backdrop still affects it.
    # These are colour ramps along the bevels, which follow the shape of the face.
    if kind == "close":
        warm_rim = (
            (0, "#DEB0AB"),
            (0.09, "#E6A398"),
            (0.24, "#EF9885"),
            (0.32, "#F09783"),
            (0.60, "#F09783"),
            (0.72, "#F09785"),
            (0.88, "#E8A699"),
            (1, "#E1B1A8"),
        )
        reflections = [(29, 0, warm_rim, "1")]
        for row, alpha in ((27, "0.98"), (28, "0.97")):
            stops = tuple(((column + 0.5) / 75, colour) for column, colour in LARGE_CLOSE_BANDS[look][row])
            reflections.append((row, 2, stops, alpha))
    else:
        lip = ("#458CB3", "#59C4E7", "#4089AD")
        core = ("#8CD4EF", "#17F9FF", "#8CD8F0")
        if look == "pressed":
            lip = ("#3D8DB1", "#56CBF1", "#3E88BB")
            core = ("#84CBE0", "#17F8FE", "#85CDE1")
        reflections = (
            (27, 2, core, "0.97"),
            (28, 1, lip, "0.95"),
            (29, 0, ("#74C6ED", "#67CEF9", "#82CDF1"), "0.97"),
        )
    definitions, shapes = [], []
    for row, inset, colours, alpha in reflections:
        gradient = f"{prefix}Reflection{row}"
        margin = (inset + 0.5) * pixel
        # Only the horizontal part receives the reflected colour. The
        # existing curved rim retains its glass at the corner.
        start, end = max(margin, radii[0]), width - max(margin, radii[1])
        # Keep the gradient in face coordinates as the outer corners grow.
        # The rounded rim clips its ends without moving the central highlight.
        gradient_start, gradient_end = start, end
        opacity = alpha
        if kind == "close":
            gradient_start, gradient_end = 0, width
            stops = colours
        elif kind == "maximize" and row == 29:
            gradient_start, gradient_end = 0, width
            stops = tuple(((i + 0.5) / len(LARGE_MAXIMIZE_RIM), f"#{rgb}") for i, rgb in enumerate(LARGE_MAXIMIZE_RIM))
            opacity = "1"
        else:
            left, centre, right = colours
            stops = ((0, left), (0.26, centre), (0.74, centre), (1, right))
        definitions.append(
            f'<linearGradient id="{gradient}" gradientUnits="userSpaceOnUse" '
            f'x1="{gradient_start:g}" x2="{gradient_end:g}" y1="0" y2="0">'
            + "".join(f'<stop offset="{x:g}" stop-color="{colour}" stop-opacity="{opacity}"/>' for x, colour in stops)
            + "</linearGradient>"
        )
        path = f"M{start:g} {(row + 0.5) * pixel:g}H{end:g}"
        if kind == "maximize" and row == 29:
            shapes.append(f'<path d="{rect(0, row * pixel, width, pixel)}" fill="url(#{gradient})"/>')
        else:
            shapes.append(f'<path d="{path}" stroke="url(#{gradient})" stroke-width="{pixel:g}"/>')
    return "".join(definitions), "".join(shapes)


def large_interaction_seams(kind, look, width, prefix, pixel):
    """Preserve the thin bevels at the joins independently of the glass fill."""
    pressed = look == "pressed"
    cool_inset = (
        ("#B8CBDA", "#98AEC4", "#5C738A", "#6A8096") if pressed else ("#CCDFF0", "#B8D4E7", "#629FCA", "#73ACD0")
    )
    if kind == "minimize":
        dark = ("#3C4851", "#172A39", "#05111D", "#0A1D2C") if pressed else ("#405564", "#274355", "#032942", "#0D304B")
        seams = (
            (0, ("#94D6F4", "#86D4F6", "#86D1F7", "#8ED3F6"), 244),
            (1, dark, 250),
            (2, cool_inset, 248),
            (-2, cool_inset, 241),
            (-1, ("#68B1D0", "#62BAE2", "#58B0DA", "#4D9FC6"), 246),
        )
    elif kind == "maximize":
        seams = ((0, cool_inset, 248), (-1, cool_inset, 240))
    else:
        divider = (
            ("#9A6554", "#A96551", "#8C4330", "#7C3D2A") if pressed else ("#8C4C3D", "#9E503E", "#984230", "#893C29")
        )
        warm_inset = (
            ("#E0C7BA", "#D3B1A1", "#AD897D", "#B28C7F") if pressed else ("#F8CBC4", "#EFB5A9", "#D98E82", "#E39F8D")
        )
        dark = ("#48392D", "#381A0F", "#240805", "#291108") if pressed else ("#65413B", "#5F2C25", "#480D06", "#551D0E")
        seams = (
            (0, divider, 248),
            (1, warm_inset, 249),
            (-3, warm_inset, 243),
            (-2, dark, 251),
            (-1, ("#E3BAB7", "#E8AFA7", "#E7AEA7", "#E2B9B6"), 249),
        )
    definitions, shapes = [], []
    for index, (column, colours, alpha) in enumerate(seams):
        gradient = f"{prefix}Seam{index}"
        profile = tuple((row, colour, alpha) for row, colour in zip((1, 11, 16, 24), colours, strict=True))
        definitions.append(caption_gradient(gradient, profile, palette.BUTTON_HEIGHT))
        x = pixel * column + (width if column < 0 else 0)
        shapes.append(
            f'<rect x="{x:g}" y="{pixel:g}" width="{pixel:g}" height="{24 * pixel:g}" fill="url(#{gradient})"/>'
        )
    return "".join(definitions), "".join(shapes)


def caption_corner_radii(kind, pixel, optical_close=False):
    # The optical Close face joins Maximize with a straight left edge.
    left = 3 + 2 * pixel if kind in ("minimize", "close") and not optical_close else 0
    # The 75px face turns its outer rim within the last four physical pixels.
    close_right = 2 + pixel if optical_close else 4 + 2 * pixel
    right = close_right if kind == "close" else 0
    return left, right


def caption_surface(
    kind,
    face,
    width,
    prefix,
    large,
    *,
    optical_face=(),
    resting=False,
    disabled_close=False,
    interaction=None,
):
    """Paint the glass face and bevels with independently translucent gradients."""
    if kind == "minimize" and optical_face:
        return large_minimize_surface(width, prefix)
    height = palette.BUTTON_HEIGHT
    large_close = kind == "close" and bool(optical_face)
    active_large_close = large_close and not disabled_close
    stroke = 2 / 3 if large else 1
    left_radius, right_radius = caption_corner_radii(kind, stroke, large_close)
    half = stroke / 2
    bottom, right = height - half, width - half
    face_kind = "maximize" if kind == "restore" else kind
    joined = LARGE_ACTIVE_JOINED_EDGES.get(face_kind, {}) if optical_face else {}
    edge = caption_rim(
        stroke + half if active_large_close else half,
        half,
        right,
        bottom,
        left_radius,
        right_radius,
        left_edge="left" not in joined and not large_close,
        right_edge="right" not in joined,
    )
    # Keep the body inside the stroke. The two translucent paints should not
    # stack on straight edges and make the lower highlight opaque.
    surface = (
        caption_rim(stroke, 0, width - stroke, height - stroke, max(0, left_radius - half), max(0, right_radius - half))
        + "Z"
    )
    body = f"{prefix}Gloss"
    shade = f"{prefix}Sides"
    rows = face["rows"]
    # At 144 DPI the bevel and dark lip each occupy one physical row. The
    # central colour bands absorb the additional height of the optical master.
    positions = (0, 1, 2, 3, 4, 5, 6, 7, 12, 15, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29) if large else None
    if optical_face:
        # Qt interpolates the colour and opacity separately. Retain the
        # authored stops where both change across the centre of the face.
        definitions = caption_gradient(body, optical_face, height, keep_anchors=large and not disabled_close)
    else:
        definitions = vertical_gradient(body, rows, positions, height=height)
    directional_sheen = large and face_kind == "maximize" and bool(optical_face)
    if not interaction and not directional_sheen:
        if active_large_close:
            strength, shade_colour, inner_stop, outer_stop = 0.19, ' stop-color="#702D30"', ".22", ".78"
        elif disabled_close:
            strength, shade_colour, inner_stop, outer_stop = 0.105, ' stop-color="#53595b"', ".19", ".81"
        else:
            side_samples = [band["shade"][1] for band in face["bands"] if len(band["shade"]) > 1]
            strength = sum(side_samples) / len(side_samples) if side_samples else 0
            shade_colour, inner_stop, outer_stop = "", ".4", ".6"
        definitions += (
            f'<linearGradient id="{shade}" x2="1" y2="0">'
            f'<stop{shade_colour} stop-opacity="{strength:.3f}"/>'
            f'<stop offset="{inner_stop}"{shade_colour} stop-opacity="0"/>'
            f'<stop offset="{outer_stop}"{shade_colour} stop-opacity="0"/>'
            f'<stop offset="1"{shade_colour} stop-opacity="{strength:.3f}"/></linearGradient>'
        )
    # The atlas repeats the outside highlights for nine-slice stretching.
    # Follow the circular rim with a single stroke and keep the shaded seam
    # on the inside. The next cell supplies the divider on joined edges.
    light, alpha = rows[-1]
    if disabled_close:
        _, light, alpha = LARGE_DISABLED_CLOSE_FACE[-1]
    rim_paint = f'stroke="{light}" stroke-opacity="{alpha / 255:.3f}"'
    if active_large_close:
        # Fit the vertical rim independently of the bottom reflection.
        # The same neutral stroke continues through the rounded corners.
        rim = f"{prefix}Rim"
        definitions += caption_gradient(rim, ((0, "#FDFDFD", 201), (28, "#FDFDFD", 201), optical_face[-1]), height)
        rim_paint = f'stroke="url(#{rim})"'
    left_column = face["left"][1 if kind == "minimize" else 0]
    left_seam = f"{prefix}Left"
    bevels = []
    if disabled_close:
        definitions += caption_gradient(left_seam, LARGE_DISABLED_CLOSE_DIVIDER, height)
        divider = f"M0 0h{stroke:g}v{height - 2 * stroke:g}q0 {stroke:g} -{stroke:g} {stroke:g}Z"
        bevels.append(f'<path d="{divider}" fill="url(#{left_seam})"/>')
    elif active_large_close:
        definitions += caption_gradient(left_seam, LARGE_CLOSE_DIVIDER, height, keep_anchors=True)
        bevels.append(f'<path d="{rect(0, 0, stroke, height)}" fill="url(#{left_seam})"/>')
    elif "left" not in joined:
        definitions += vertical_gradient(left_seam, left_column, positions, height=height)
        bevels.append(
            f'<rect x="0" y="{stroke:g}" width="{stroke:g}" height="{bottom - left_radius - stroke:g}" '
            f'fill="url(#{left_seam})"/>'
        )
    for side, profile in joined.items():
        gradient = f"{prefix}{side.title()}"
        definitions += caption_gradient(gradient, profile, height)
        x = 0 if side == "left" else width - stroke
        bevels.append(
            f'<rect x="{x:g}" y="0" width="{stroke:g}" height="{height - stroke:g}" fill="url(#{gradient})"/>'
        )
    if large_close:
        inner = f"{prefix}InnerBevel"
        profile = LARGE_DISABLED_CLOSE_BEVEL if disabled_close else LARGE_CLOSE_INNER_BEVEL
        definitions += caption_gradient(inner, profile, height)
        radius = right_radius - stroke
        x, y = right - stroke, bottom - stroke
        inner_edge = f"M{x:g} {half:g}V{y - radius:g}a{radius:g} {radius:g} 0 0 1 -{radius:g} {radius:g}"
        bevels.append(
            f'<path d="{inner_edge}" stroke-width="{stroke:g}" stroke="url(#{inner})" '
            'stroke-linecap="square" fill="none"/>'
        )
        # Paint each highlight in a cutout in the glass face so its alpha
        # stays independent of the main fill.
        highlights = LARGE_DISABLED_CLOSE_HIGHLIGHTS if disabled_close else LARGE_CLOSE_INNER_HIGHLIGHTS
        for index, (x, profile) in enumerate(zip((stroke, width - 3 * stroke), highlights, strict=True)):
            highlight = f"{prefix}InnerHighlight{index}"
            definitions += caption_gradient(highlight, profile, height)
            path = rect(x, 0, stroke, height - (stroke if active_large_close and index == 0 else 4 * stroke))
            surface += path
            bevels.append(f'<path d="{path}" fill="url(#{highlight})"/>')
    fill_rule = ' fill-rule="evenodd"' if large_close else ""
    shaded_surface = surface
    if active_large_close:
        # Keep the side tint below the solid top highlight. The bevels paint
        # the two narrow cutouts over the tint.
        shaded_surface = (
            caption_rim(
                stroke,
                stroke,
                width - stroke,
                height - stroke,
                0,
                right_radius - half,
            )
            + "Z"
        )
    if interaction:
        shading, shaded_face = large_interaction_shading(
            kind,
            interaction,
            width,
            prefix,
            stroke,
            (max(0, left_radius - stroke), max(0, right_radius - stroke)),
        )
        definitions += shading
        reflection, highlight = large_interaction_reflections(
            kind,
            interaction,
            width,
            prefix,
            stroke,
            (left_radius, right_radius),
        )
        seams, joint = large_interaction_seams(kind, interaction, width, prefix, stroke)
        definitions += reflection + seams
        bevels.extend((highlight, joint))
    elif directional_sheen:
        sheen, shaded_face = large_maximize_sheen(width, prefix)
        definitions += sheen
    else:
        shaded_face = f'<path d="{shaded_surface}" fill="url(#{shade})"{fill_rule}/>'
    return definitions, (
        f'<path d="{surface}" fill="url(#{body})"{fill_rule}/>'
        + shaded_face
        + f'<path d="{edge}" {rim_paint} stroke-width="{stroke:g}" '
        'stroke-linecap="square" fill="none"/>' + "".join(bevels)
    )


def button_state(
    kind,
    window,
    look,
    prefix,
    x0=0,
    large=False,
    *,
    cell_width=None,
    pixel_density=None,
    crisp_glyph=False,
):
    face_name = BUTTON_FACES[kind]
    original_width = button_width(kind, large)
    width = original_width if cell_width is None else cell_width
    height = palette.BUTTON_HEIGHT
    glyph_width, glyph_height = GLYPH_SHAPES[kind][0]
    left, right, top, bottom = palette.BUTTON_CONTENT[face_name]
    # DWM centres the glyph in the content box and rounds a half pixel towards Close.
    glyph_x = math.floor((width - glyph_width + left - right) / 2 + 0.5)
    glyph_y = round((height - glyph_height + top - bottom) / 2)
    face = button_face(stops.FACES[face_name][window][look])
    resting = (window, look) == ("active", "normal")
    disabled_close = large and kind == "close" and (window, look) == ("active", "disabled")
    face_kind = "maximize" if kind == "restore" else kind
    # Maximize and Restore use the same 144-DPI glass. Disabling Maximize
    # changes the glyph instead of dimming the face.
    optical_face = (
        LARGE_ACTIVE_FACE.get(face_kind, ())
        if large and window == "active" and (resting or (kind == "maximize" and look == "disabled"))
        else ()
    )
    if disabled_close:
        optical_face = LARGE_DISABLED_CLOSE_FACE
    interaction = look if large and window == "active" and look in ("hot", "pressed") and kind != "restore" else None
    if large:
        face_definitions, face_shapes = caption_surface(
            kind,
            face,
            width,
            f"f{prefix}",
            large,
            optical_face=optical_face,
            resting=resting,
            disabled_close=disabled_close,
            interaction=interaction,
        )
    else:
        face_definitions, face_shapes = caption_cell(kind, face, width, f"f{prefix}", hot=look == "hot")
    face_shapes = f'<g transform="translate({x0} 0)">{face_shapes}</g>'
    if disabled_close:
        ink = large_disabled_close_glyph(x0 + (width - original_width) / 2, crisp=crisp_glyph)
        return face_definitions, face_shapes + ink
    if large:
        glyph_gradient, glyph_shapes = large_caption_glyph(
            kind,
            stops.GLYPHS[kind][look],
            prefix,
            x0 + (width - original_width) / 2,
            pixel_density,
            crisp=crisp_glyph,
        )
    else:
        glyph_gradient, glyph_shapes = glyph_markup(
            kind,
            stops.GLYPHS[kind][look],
            f"g{prefix}",
            (x0 + glyph_x, glyph_y),
            optical=kind in CAPTION_INK_96 and look != "disabled",
        )
    return face_definitions + glyph_gradient, face_shapes + glyph_shapes


# Optional KWin decoration commands share the Windows caption face. Their
# symbols also remain visible when a custom button group uses stock Aurorae.
EXTRA_CAPTION_GLYPHS = {
    "help": (
        "M9 6q0-4 4.5-4t4.5 3.5q0 2-2.4 3.5-1.6 1-1.6 2.6h-2.5q0-2.7 2.1-4.1"
        "Q15.7 6 15.7 5q0-1.1-2.1-1.1T11.5 6z M11.5 13h2.6v2.6h-2.6z"
    ),
    "keepabove": "M7 11l6.5-6 6.5 6-2 2-4.5-4.3L9 13z",
    "keepbelow": "M7 8l2-2 4.5 4.3L18 6l2 2-6.5 6z",
    "shade": "M7 6h13v3H7z",
    "alldesktops": "M10 3h7v2h-1v4l2 2v1h-4v4l-1 1v-5H9v-1l2-2V5h-1z",
}


def extra_caption_svg(kind):
    width = palette.BUTTON_WIDTHS["maximize"]
    definitions, groups = [], []
    for i, (state, (window, look)) in enumerate(AURORAE_STATES.items()):
        face = button_face(stops.FACES["caption"][window][look])
        defs, background = caption_cell("extra", face, width, f"f{i}", hot=look == "hot")
        definitions.append(defs)
        colours = stops.GLYPHS["maximize"][look]
        colour, alpha = colours["top"]
        outline, _ = colours["outline"]
        glyph = (
            f'<path d="{EXTRA_CAPTION_GLYPHS[kind]}" fill="{colour}" stroke="{outline}" '
            f'stroke-width="1" stroke-linejoin="round" opacity="{number(alpha / 255)}"/>'
        )
        groups.append(f'<g id="{state}-center" transform="translate({i * (width + GAP)} 0)">{background}{glyph}</g>')
    return sprite_sheet(len(groups) * (width + GAP), palette.BUTTON_HEIGHT, definitions, groups)


def button_width(kind, large):
    widths = palette.LARGE_BUTTON_WIDTHS if large else palette.BUTTON_WIDTHS
    return widths["maximize" if kind == "restore" else kind]


GLOW_PADDING = 12


def exterior_glow(kind, width):
    """The horizontal spread modulates the falloff above and below the rim."""
    close = kind == "close"
    glow = palette.CLOSE_GLOW if close else palette.CAPTION_GLOW
    reach = 16 if close else 10
    pad, height = GLOW_PADDING, palette.BUTTON_HEIGHT
    span, depth = width + 2 * pad, height + 2 * pad

    def gradient(name, colour, length, axis, samples):
        ramp = "".join(
            f'<stop offset="{position / length:.6f}" stop-color="{colour}" stop-opacity="{alpha:.4f}"/>'
            for position, alpha in samples
        )
        return f'<linearGradient id="{name}" x2="{int(axis == "x")}" y2="{int(axis == "y")}">{ramp}</linearGradient>'

    # Frame 55 minus frame 0, projected onto the glow colour at the ends and centre of tile rows 22..24.
    ends = (0.55, 0.44) if close else (0.58, 0.58)
    horizontal = [
        (0, 0),
        (pad - 3, 0.22),
        (pad + 0.5, ends[0]),
        (pad + reach / 2, 0.88),
        (pad + reach, 1),
        (pad + width - reach, 1),
        (pad + width - reach / 2, 0.86),
        (pad + width - 0.5, ends[1]),
        (span - pad + 3, 0.18),
        (span, 0),
    ]
    peak, decay = (0.66, 0.71) if close else (0.81, 0.75)
    top = 0.85 if close else 0.94
    vertical = [
        (0, 0),
        (pad - 5.5, top * decay**5),
        (pad - 1.5, 0.71 if close else 0.91),
        (pad - 0.5, top),
        (pad + height - 0.5, top),
    ]
    vertical.extend((pad + height + 0.5 + d, peak * decay**d) for d in (0, 1, 2, 4, 7))
    vertical.append((depth, 0))
    defs = gradient("spread", "white", span, "x", horizontal) + gradient(
        "falloff", glow["colour"], depth, "y", vertical
    )
    defs += (
        f'<mask id="spreadMask" maskUnits="userSpaceOnUse" x="0" y="0" width="{span}" height="{depth}">'
        f'<rect width="{span}" height="{depth}" fill="url(#spread)"/></mask>'
    )
    ring = rect(0, 0, span, depth) + rect(pad, pad, width, height)
    return (
        defs,
        f'<path id="hover-glow" d="{ring}" fill-rule="evenodd" fill="url(#falloff)" mask="url(#spreadMask)"/>',
    )


def button_svg(kind, large=False):
    width = button_width(kind, large)
    height = palette.BUTTON_HEIGHT
    definitions, groups = [], []
    for index, (state, (window, look)) in enumerate(AURORAE_STATES.items()):
        defs, shapes = button_state(kind, window, look, index, index * (width + GAP), large)
        definitions.append(defs)
        groups.append(f'<g id="{state}-center">{shapes}</g>')
    total = len(AURORAE_STATES) * (width + GAP)
    if large:
        return sprite_sheet(total, height, definitions, groups)
    glow, ring = exterior_glow(kind, width)
    return sprite_sheet(
        total,
        2 * (height + GLOW_PADDING),
        [*definitions, glow],
        [*groups, f'<g transform="translate(0 {height})">{ring}</g>'],
    )


RC = """[General]
ActiveTextColor=0,0,0,255
InactiveTextColor=0,0,0,255
TitleAlignment=Left
TitleVerticalAlignment=Center
Animation=0
Shadow=false

[Layout]
TitleHeight={title}
TitleEdgeTop=1
TitleEdgeBottom=0
TitleEdgeLeft={side}
TitleEdgeRight={right_inset}
TitleEdgeTopMaximized=0
TitleEdgeBottomMaximized=0
TitleEdgeLeftMaximized=2
TitleEdgeRightMaximized=2
TitleBorderLeft=5
TitleBorderRight=4
ButtonHeight={button_height}
ButtonWidth={maximize}
ButtonWidthMenu=16
ButtonWidthMinimize={minimize}
ButtonWidthMaximizeRestore={maximize}
ButtonWidthClose={close}
ButtonSpacing=0
ButtonMarginTop=0
ExplicitButtonSpacer=4
BorderLeft={side}
BorderRight={side}
BorderBottom={side}
PaddingTop=0
PaddingBottom=0
PaddingLeft=0
PaddingRight=0
"""
METADATA = """{
  "KPlugin": {
    "Authors": [{ "Name": "Bending Unit 22" }],
    "Id": "Chicago95Aero",
    "License": "GPL-3.0",
    "Name": "Chicago95 Aero",
    "Description": "Chicago95 Windows 7 Aero glass window decoration",
    "Version": "1.0"
  }
}
"""


def write_theme(out):
    out.mkdir(parents=True, exist_ok=True)
    (out / "decoration.svg").write_text(decoration_svg())
    (out / "decoration-native.svg").write_text(decoration_svg(native_glass=True))
    (out / "decoration-100.svg").write_text(decoration_svg(originals=True))
    (out / "decoration-native-100.svg").write_text(decoration_svg(native_glass=True, originals=True))
    for kind in BUTTON_FACES:
        (out / f"{kind}.svg").write_text(button_svg(kind))
        (out / f"{kind}-large.svg").write_text(button_svg(kind, large=True))
    for kind in EXTRA_CAPTION_GLYPHS:
        (out / f"{kind}.svg").write_text(extra_caption_svg(kind))
    (out / "Chicago95Aerorc").write_text(
        RC.format(
            title=palette.TITLE_HEIGHT - 1,
            side=palette.BORDER,
            right_inset=palette.BUTTON_RIGHT_INSET,
            button_height=palette.BUTTON_HEIGHT,
            **palette.BUTTON_WIDTHS,
        )
    )
    (out / "metadata.json").write_text(METADATA)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=HERE / "theme")
    destination = parser.parse_args().out
    write_theme(destination)
    print("wrote", destination)
