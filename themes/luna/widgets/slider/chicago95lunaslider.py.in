"""Pixel artwork shared by Luna's Qt and GTK track bars (no toolkit dependency)."""

GROOVE_ROWS = ("#9D9C96",)
THUMB_STOPS = ("#F7F7F4", "#F3F3EF", "#DCDCD9", "#C3C3C0")
THUMB_BORDER_LIGHT, THUMB_BORDER_DARK = "#B5C4CD", "#778892"
THUMB_HOVER_ACCENT = ("#FBCB74", "#FAC158")
THUMB_DISABLED = ("#F5F4EA", "#BFBCAD")
THUMB_SIZE = (11, 21)


def thumb_accent(state):
    return {
        "normal": ("#81DC83", "#49C94B"),
        "hover": THUMB_HOVER_ACCENT,
        "pressed": ("#409D42", "#2D8F30"),
        "disabled": ("#DAD8CD", "#C9C7BA"),
    }[state]


def thumb_stops(state):
    stops = THUMB_DISABLED if state == "disabled" else THUMB_STOPS
    return stops[::-1] if state == "pressed" else stops


def thumb_shades(state, length):
    stops = thumb_stops(state)
    colours = [tuple(bytes.fromhex(colour[1:])) for colour in stops]
    rows = []
    for index in range(length):
        position = index * (len(colours) - 1) / max(length - 1, 1)
        segment = min(int(position), len(colours) - 2)
        weight = position - segment
        rgb = [round(a + (b - a) * weight) for a, b in zip(colours[segment], colours[segment + 1], strict=True)]
        rows.append("#" + bytes(rgb).hex())
    return rows


def thumb_pixels(width, height, horizontal, state, point=None, scale=1):
    """A green-capped rectangle, or a pointer toward a single row of tick marks.

    ``before`` points up/left and ``after`` down/right. Both-sided or unmarked
    ranges use the rectangular thumb. Transparent pixels preserve the track.
    ``scale`` draws at that many device pixels per logical pixel; the pointer's
    taper still steps one device pixel per row so it stays a straight diagonal.
    """
    across, length = (width, height) if horizontal else (height, width)
    shades = thumb_shades(state, length)
    device_across, device_length = across * scale, length * scale
    pixels = [[None] * device_across for _ in range(device_length)]
    accent = thumb_accent(state)
    taper_start = (length - across // 2 - 1) * scale + scale // 2
    for device_y in range(device_length):
        y = device_y // scale
        inset = max(0, device_y - taper_start) if point else 0
        left, right = inset, device_across - 1 - inset
        inner_left, inner_right = left + scale, right - scale
        pixels[device_y][left : right + 1] = [shades[y]] * (right - left + 1)
        pixels[device_y][left:inner_left] = [THUMB_BORDER_LIGHT] * scale
        pixels[device_y][inner_right + 1 : right + 1] = [THUMB_BORDER_DARK] * scale
        if y == 0:
            pixels[device_y][left : inner_right + 1] = [THUMB_BORDER_LIGHT] * (inner_right + 1 - left)
        elif y in (1, 2):
            pixels[device_y][inner_left : inner_right + 1] = [accent[y - 1]] * (inner_right + 1 - inner_left)
        elif inset and inner_right >= inner_left:
            pixels[device_y][inner_left : inner_left + scale] = [accent[0]] * scale
            pixels[device_y][inner_right + 1 - scale : inner_right + 1] = [accent[1]] * scale
        elif not point and y in (length - 3, length - 2):
            pixels[device_y][inner_left : inner_right + 1] = [accent[length - 2 - y]] * (inner_right + 1 - inner_left)
        if y == length - 1:
            pixels[device_y][left : right + 1] = [THUMB_BORDER_DARK] * (right - left + 1)
    if point == "before":
        pixels.reverse()
    return pixels if horizontal else [list(row) for row in zip(*pixels, strict=True)]


# The 120-DPI track bar is its own resource: a four-pixel groove and a 13x26
# thumb that points at the ticks, its accent running along both diagonals of the point.
# Each groove's dark line, the two ends of its two-pixel face, and its bright line.
# The vertical groove is its own resource, not the horizontal one turned.
GROOVE_120 = {
    "horizontal": ("#9c9e9c", ("#f7f5f3", "#f7ede3"), "#ffffff"),
    "vertical": ("#9c9694", ("#ebe7e3", "#fbf7f3"), "#ffffff"),
}
THUMB_120_SIZE = (13, 26)
THUMB_120_BODY_STOPS = (0.14, 0.22, 0.78, 0.864, 0.955)
THUMB_120 = {
    "normal": {
        "border": ("#b7c7ce", "#778a94"),
        "cap": ("#63db63", "#48c946", "#13bb21"),
        "accent": ("#21be21", "#189618"),
        "body": ("#f7f7f7", "#f7f3ef", "#f7f3ef", "#dedfde", "#c6c3c6"),
    },
    "disabled": {
        "border": ("#d6d7c6", "#bdbead"),
        "cap": ("#d6d3c6", "#cecfc6", "#cec7bd"),
        "accent": ("#cec7bd", "#bdb6ad"),
        "body": ("#f7f7ef", "#f7f7ef", "#f7f7ef", "#efebe7", "#e7e3de"),
    },
}


def blend(first, second):
    pair = zip(bytes.fromhex(first[1:]), bytes.fromhex(second[1:]), strict=True)
    return "#" + bytes((a + b) // 2 for a, b in pair).hex()


def thumb_120_colours(state):
    if state in THUMB_120:
        return THUMB_120[state]
    top, bottom = thumb_accent(state)
    return {**THUMB_120["normal"], "cap": (top, blend(top, bottom), bottom), "accent": (top, bottom)}


THUMB_120_OUTLINE = "M1.5 0H11.5Q13 0 13 1.5V19.5L6.5 26L0 19.5V1.5Q0 0 1.5 0Z"
THUMB_120_BODY = "M1 1H12V19.1L6.5 24.6L1 19.1Z"
THUMB_120_POINT = "M1 19.1L6.5 24.6L12 19.1"


def gradient_stops(colours, offsets):
    return "".join(
        f'<stop offset="{at:g}" stop-color="{colour}"/>' for at, colour in zip(offsets, colours, strict=True)
    )


def thumb_120_svg(horizontal, state):
    colours = thumb_120_colours(state)
    definitions = (
        f'<linearGradient id="edge" x2="1" y2="1">{gradient_stops(colours["border"], (0.3, 0.7))}</linearGradient>'
        f'<linearGradient id="body" x2="1" y2="0">{gradient_stops(colours["body"], THUMB_120_BODY_STOPS)}'
        "</linearGradient>"
        f'<linearGradient id="cap" x2="0" y2="1">{gradient_stops(colours["cap"], (0, 0.5, 1))}</linearGradient>'
        f'<linearGradient id="tip" x2="1" y2="0">{gradient_stops(colours["accent"], (0.35, 0.65))}</linearGradient>'
        '<linearGradient id="lit" x2="1" y2="0"><stop offset="0" stop-color="#ffffff" stop-opacity="0.3"/>'
        '<stop offset="0.26" stop-color="#ffffff" stop-opacity="0"/>'
        '<stop offset="0.83" stop-color="#000000" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#000000" stop-opacity="0.25"/></linearGradient>'
        f'<clipPath id="inside"><path d="{THUMB_120_BODY}"/></clipPath>'
    )
    shapes = (
        f'<path d="{THUMB_120_OUTLINE}" fill="url(#edge)"/>'
        f'<g clip-path="url(#inside)"><path d="{THUMB_120_BODY}" fill="url(#body)"/>'
        '<rect x="1" y="1" width="11" height="3" fill="url(#cap)"/>'
        '<rect x="1" y="1" width="11" height="3" fill="url(#lit)"/>'
        f'<path d="{THUMB_120_POINT}" fill="none" stroke="url(#tip)" stroke-width="2.4"/></g>'
    )
    width, height = THUMB_120_SIZE if horizontal else THUMB_120_SIZE[::-1]
    if not horizontal:
        shapes = f'<g transform="matrix(0 1 1 0 0 0)">{shapes}</g>'
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f"<defs>{definitions}</defs>{shapes}</svg>\n"
    )
