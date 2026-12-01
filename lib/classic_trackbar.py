"""Shared bevel colours and geometry for the classic trackbar thumb."""

if __package__:
    from .classic_theme import DEFAULT_BEVEL
else:
    from classic_theme import DEFAULT_BEVEL

OUTLINE = ((0, 0), (11, 0), (11, 15.75), (5.5, 21.25), (0, 15.75))
SHADE = ((9, 1), (10, 1), (10, 15.75), (5.75, 20), (4.75, 20), (9, 15.75))
HIGHLIGHT = ((0, 0), (10, 0), (10, 1), (1, 1), (1, 15.75), (5.25, 20), (4.25, 20), (0, 15.75))
LIGHT_DOWN = ((1, 1), (9, 1), (9, 2), (2, 2), (2, 15.75), (5, 18.75), (4, 18.75), (1, 15.75))
LIGHT_RIGHT = ((1, 1), (9, 1), (9, 2), (2, 2), (2, 16), (1, 16))
LIGHT_TIP = ((0, 16), (0.75, 16), (5.75, 21), (4.75, 21))
FACE_DOWN = ((2, 2), (9, 2), (9, 15.75), (5.5, 19.25), (2, 15.75))
FACE_RIGHT = ((2, 2), (9, 2), (9, 15.75), (5.5, 19.25), (4.5, 19.25), (1, 15.75), (2, 15.75))


THUMB_WIDTH_120 = 13
THUMB_HEIGHT_120 = 26
TRACK_INSET_120 = 9
TRACK_TOP_120 = 12


def stepped_polygon(rows):
    """Trace the perimeter of successive spans, joining straight edges."""
    sides = [[], []]
    for y, left, right in rows:
        for index, edge in enumerate((left, right)):
            side = sides[index]
            if not side or side[-1][0] != edge:
                if side:
                    side.append((side[-1][0], y))
                side.append((edge, y))
    for side in sides:
        side.append((side[-1][0], y + 1))
    return (*sides[0], *reversed(sides[1]))


def thumb_layers_120(horizontal, *, extended_tip):
    """A two-line bevel, straight body and a six-step tip in device pixels."""
    tip = THUMB_HEIGHT_120 - 6

    def layer(start, end, left_inset, right_inset):
        return stepped_polygon(
            (y, max(0, y - tip + 1) + left_inset(y), THUMB_WIDTH_120 - max(0, y - tip + 1) - right_inset(y))
            for y in range(start, end)
        )

    outline = layer(0, THUMB_HEIGHT_120, lambda y: 0, lambda y: 0)
    shade = layer(1, THUMB_HEIGHT_120 - 1, lambda y: 0, lambda y: 1)
    bright = layer(0, THUMB_HEIGHT_120 - 1, lambda y: 0, lambda y: 1 if y == 0 else 2)
    inner = layer(1, THUMB_HEIGHT_120 - 2 if horizontal else tip, lambda y: 1, lambda y: 2)
    face = layer(2, THUMB_HEIGHT_120 - 2, lambda y: 1 if not horizontal and y >= tip else 2, lambda y: 2)
    lights = (inner,)
    if extended_tip:
        lights += (stepped_polygon((y, y - tip, y - tip + 1) for y in range(tip, THUMB_HEIGHT_120)),)
    return (outline, shade, bright, *lights, face)


def win95_thumb_layers(horizontal):
    """Return the ordered bevel and face polygons in downward-pointing coordinates."""
    bevel = (OUTLINE, SHADE, HIGHLIGHT)
    if horizontal:
        return (*bevel, LIGHT_DOWN, FACE_DOWN)
    return (*bevel, LIGHT_RIGHT, LIGHT_TIP, FACE_RIGHT)


def win95_thumb_svg(horizontal, disabled, colours=DEFAULT_BEVEL, *, dpi=96):
    """Draw the pointed thumb as a face and three bevel bands."""
    width, height = (THUMB_WIDTH_120, THUMB_HEIGHT_120) if dpi == 120 else (11, 21)
    extent = (width, height) if horizontal else (height, width)
    size = f'width="{extent[0]}" height="{extent[1]}"'
    if dpi == 120:
        layers = thumb_layers_120(horizontal, extended_tip=not horizontal and colours["light"] != colours["face"])
    else:
        layers = win95_thumb_layers(horizontal)
    transform = "" if horizontal else ' transform="matrix(0 1 1 0 0 0)"'
    face = "url(#dither)" if disabled else colours["face"]
    dither = (
        '<defs><pattern id="dither" width="2" height="2" patternUnits="userSpaceOnUse">'
        f'<rect width="2" height="2" fill="{colours["face"]}"/>'
        '<path d="M0 0h1v1H0zM1 1h1v1H1z" fill="#ffffff"/></pattern></defs>'
        if disabled else ""
    )
    light = (colours["light"],) * (len(layers) - 4)
    fills = (colours["dark"], colours["shadow"], "#ffffff", *light, face)
    polygons = []
    for color, layer in zip(fills, layers, strict=True):
        points = " ".join(f"{x},{y}" for x, y in layer)
        polygons.append(f'<polygon points="{points}" fill="{color}"/>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" {size} shape-rendering="crispEdges">'
        f'{dither}<g{transform}>' + "".join(polygons) + '</g></svg>\n'
    )
