"""Shared geometry for the Windows 95 trackbar thumb."""

OUTLINE = ((0, 0), (11, 0), (11, 15.75), (5.5, 21.25), (0, 15.75))
SHADE = ((9, 1), (10, 1), (10, 15.75), (5.75, 20), (4.75, 20), (9, 15.75))
HIGHLIGHT = ((0, 0), (10, 0), (10, 1), (1, 1), (1, 15.75), (5.25, 20), (4.25, 20), (0, 15.75))
LIGHT_DOWN = ((1, 1), (9, 1), (9, 2), (2, 2), (2, 15.75), (5, 18.75), (4, 18.75), (1, 15.75))
LIGHT_RIGHT = ((1, 1), (9, 1), (9, 2), (2, 2), (2, 16), (1, 16))
LIGHT_TIP = ((0, 16), (0.75, 16), (5.75, 21), (4.75, 21))
FACE_DOWN = ((2, 2), (9, 2), (9, 15.75), (5.5, 19.25), (2, 15.75))
FACE_RIGHT = ((2, 2), (9, 2), (9, 15.75), (5.5, 19.25), (4.5, 19.25), (1, 15.75), (2, 15.75))


def win95_thumb_layers(horizontal):
    """Return the ordered bevel and face polygons in downward-pointing coordinates."""
    bevel = (OUTLINE, SHADE, HIGHLIGHT)
    if horizontal:
        return (*bevel, LIGHT_DOWN, FACE_DOWN)
    return (*bevel, LIGHT_RIGHT, LIGHT_TIP, FACE_RIGHT)


def win95_thumb_svg(horizontal, disabled):
    """Draw the pointed thumb as a face and three bevel bands."""
    size = 'width="11" height="21"' if horizontal else 'width="21" height="11"'
    transform = "" if horizontal else ' transform="matrix(0 1 1 0 0 0)"'
    face = "url(#dither)" if disabled else "#c0c0c0"
    dither = (
        '<defs><pattern id="dither" width="2" height="2" patternUnits="userSpaceOnUse">'
        '<rect width="2" height="2" fill="#c0c0c0"/>'
        '<path d="M0 0h1v1H0zM1 1h1v1H1z" fill="#ffffff"/></pattern></defs>'
        if disabled else ""
    )
    light = ["#dfdfdf"] if horizontal else ["#dfdfdf", "#dfdfdf"]
    fills = ("#000000", "#808080", "#ffffff", *light, face)
    polygons = []
    for color, layer in zip(fills, win95_thumb_layers(horizontal), strict=True):
        points = " ".join(f"{x},{y}" for x, y in layer)
        polygons.append(f'<polygon points="{points}" fill="{color}"/>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" {size} shape-rendering="crispEdges">'
        f'{dither}<g{transform}>' + "".join(polygons) + '</g></svg>\n'
    )
