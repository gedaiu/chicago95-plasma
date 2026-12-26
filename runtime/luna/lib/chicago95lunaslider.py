"""The artwork of Luna's track bars, shared by Qt and GTK (no toolkit dependency).

XP keeps a track bar for 96 DPI and one for 120 DPI: a four-pixel groove and a thumb with a green cap that points at the
tick marks, its accent running along both diagonals of the point. A thumb between marks on both sides is a box with a
cap at either end.
"""

from collections import namedtuple

THUMB_SIZE = (11, 21)
THUMB_120_SIZE = (13, 26)
ThumbShape = namedtuple("ThumbShape", "size outline body point box_outline box_body")
THUMB_SHAPES = {
    THUMB_SIZE: ThumbShape(
        THUMB_SIZE,
        "M1.5 0H9.5Q11 0 11 1.5V15.6L5.5 21.1L0 15.6V1.5Q0 0 1.5 0Z",
        "M1 1H10V15L5.5 19.5L1 15Z",
        "M1 13.5L5.5 18L10 13.5V15L5.5 19.5L1 15Z",
        "M1.5 0H9.5Q11 0 11 1.5V19.5Q11 21 9.5 21H1.5Q0 21 0 19.5V1.5Q0 0 1.5 0Z",
        "M1 1H10V20H1Z",
    ),
    THUMB_120_SIZE: ThumbShape(
        THUMB_120_SIZE,
        "M1.5 0H11.5Q13 0 13 1.5V20L6.5 26.5L0 20V1.5Q0 0 1.5 0Z",
        "M1 1H12V19L6.5 24.5L1 19Z",
        "M1 17.5L6.5 23L12 17.5V19L6.5 24.5L1 19Z",
        "M1.5 0H11.5Q13 0 13 1.5V24.5Q13 26 11.5 26H1.5Q0 26 0 24.5V1.5Q0 0 1.5 0Z",
        "M1 1H12V25H1Z",
    ),
}
THUMB_BODY_STOPS = (0.055, 0.25, 0.72, 0.833, 0.944)
THUMB_BODY = ("#f7f7f4", "#f3f3ef", "#f3f3ef", "#dcdcd9", "#c3c3c0")
THUMB_EDGE = ("#b5c4cd", "#778892")
THUMB_COLOURS = {
    "normal": {
        "border": THUMB_EDGE,
        "cap": ("#66ce64", "#47c446", "#21b81f"),
        "accent": ("#21b81f", "#1a9118"),
        "body": THUMB_BODY,
    },
    "hover": {
        "border": THUMB_EDGE,
        "cap": ("#fbcb74", "#fac158", "#f9b435"),
        "accent": ("#f9b435", "#c48e2a"),
        "body": THUMB_BODY,
    },
    "pressed": {
        "border": THUMB_EDGE,
        "cap": ("#66b65b", "#48a73b", "#229512"),
        "accent": ("#229512", "#1b750e"),
        "body": THUMB_BODY,
    },
    "disabled": {
        "border": ("#d6d4c6", "#bfbcad"),
        "cap": ("#d2d0c6", "#d0cec3", "#ceccc0"),
        "accent": ("#cac7ba", "#b9b6a9"),
        "body": ("#f7f6ee", "#f5f4ea", "#f5f4ea", "#ecebe2", "#e3e2d9"),
    },
}
# Each groove's dark line, the two rows of its face and its bright line. The vertical groove is its own resource, not
# the horizontal one turned.
GROOVE_ROWS = 4
GROOVES = {
    "horizontal": ("#9d9c99", ("#f2f1e9", "#f0ede0"), "#ffffff"),
    "vertical": ("#989794", ("#ecebe4", "#f3f2ea"), "#fefefe"),
}
GROOVE_END_GLINT = "#faf9f5"
# How far the groove stands in from the ends of its track bar, and how far down the thumb starts, by thumb.
TRACK_INSETS = {THUMB_SIZE: (8, 2), THUMB_120_SIZE: (10, 3)}


def gradient_stops(colours, offsets):
    return "".join(
        f'<stop offset="{at:g}" stop-color="{colour}"/>' for at, colour in zip(offsets, colours, strict=True)
    )


def thumb_svg(horizontal, state, point="after", *, size=THUMB_SIZE, scale=1):
    """The thumb pointing "after" (down or right) or "before", or a box when there is no point."""
    shape, colours = THUMB_SHAPES[size], THUMB_COLOURS[state]
    across, along = size
    outline, body = (shape.outline, shape.body) if point else (shape.box_outline, shape.box_body)
    definitions = (
        f'<linearGradient id="edge" x2="1" y2="0.5">{gradient_stops(colours["border"], (0.58, 0.8))}</linearGradient>'
        f'<linearGradient id="body" x2="1" y2="0">{gradient_stops(colours["body"], THUMB_BODY_STOPS)}</linearGradient>'
        f'<linearGradient id="cap" x2="0" y2="1">{gradient_stops(colours["cap"], (0.16, 0.5, 0.84))}</linearGradient>'
        f'<linearGradient id="tip" x2="1" y2="0">{gradient_stops(colours["accent"], (0.35, 0.65))}</linearGradient>'
        '<linearGradient id="lit" x2="1" y2="0"><stop offset="0" stop-color="#ffffff" stop-opacity="0.3"/>'
        '<stop offset="0.26" stop-color="#ffffff" stop-opacity="0"/>'
        '<stop offset="0.76" stop-color="#000000" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#000000" stop-opacity="0.25"/></linearGradient>'
    )
    cap = f'width="{across - 2}" height="3"'
    capped = f'<rect x="1" y="1" {cap} fill="url(#cap)"/><rect x="1" y="1" {cap} fill="url(#lit)"/>'
    end = (
        f'<path d="{shape.point}" fill="url(#tip)"/>'
        if point
        else f'<g transform="translate(0 {along}) scale(1 -1)">{capped}</g>'
    )
    shapes = f'<path d="{outline}" fill="url(#edge)"/><path d="{body}" fill="url(#body)"/>{capped}{end}'
    if point == "before":
        shapes = f'<g transform="translate(0 {along}) scale(1 -1)">{shapes}</g>'
    if not horizontal:
        shapes = f'<g transform="matrix(0 1 1 0 0 0)">{shapes}</g>'
    width, height = (across, along) if horizontal else (along, across)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width * scale}" height="{height * scale}" '
        f'viewBox="0 0 {width} {height}"><defs>{definitions}</defs>{shapes}</svg>\n'
    )
