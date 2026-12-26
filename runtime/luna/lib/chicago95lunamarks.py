"""Geometry and colours of the Blue Luna selection marks in the XP SP3 resources."""

from collections import namedtuple

RADIO_RADIUS = {13: 2.125, 16: 4, 25: 6.5}
# Light position, radius and the three colours of the gloss in each native size.
RADIO_GLOSS = {
    13: (0.23, 0.23, 0.7, ("#59d955", "#3cbc39", "#139211")),
    16: (0.23, 0.21, 0.64, ("#60f062", "#4dd34a", "#29a621")),
    25: (0.43, 0.35, 1.0, ("#6aea66", "#169413", "#0a8c08")),
}
RADIO_DISABLED = "#c0bfb5"
MIXED_OPACITY = 0.615


def native_size(scale):
    dpi = 96 * scale
    return 25 if dpi >= 185 else 16 if dpi >= 118 else 13


def tick_arms(size):
    left, top, short, long, thickness = {
        13: (3, 4.5, 3, 5, 3),
        16: (3, 5.5, 4, 7, 4),
        25: (5, 8.5, 6, 10, 6),
    }[size]
    elbow = left + short
    right = elbow - 1 + long
    middle = top + short
    return (
        ((left, top), (elbow, middle), (elbow, middle + thickness), (left, top + thickness)),
        (
            (elbow - 1, middle),
            (right, middle - long),
            (right, middle - long + thickness),
            (elbow - 1, middle + thickness),
        ),
    )


def tick_svg(size, colour):
    polygons = []
    for arm in tick_arms(size):
        points = " ".join(f"{x:g},{y:g}" for x, y in arm)
        polygons.append(f'<polygon points="{points}" fill="{colour}"/>')
    return "".join(polygons)


def gloss_gradient(gloss):
    x, y, radius, colours = gloss
    stops = "".join(f'<stop offset="{i / 2:g}" stop-color="{colour}"/>' for i, colour in enumerate(colours))
    return f'<radialGradient id="radioMark" cx="{x:g}" cy="{y:g}" r="{radius:g}">{stops}</radialGradient>'


def radio_gradient(size):
    return gloss_gradient(RADIO_GLOSS[size])


def radio_mark_svg(size, state):
    disabled, centre = state == "disabled", size / 2
    fill = RADIO_DISABLED if disabled else "url(#radioMark)"
    mark = f'<circle cx="{centre:g}" cy="{centre:g}" r="{RADIO_RADIUS[size]}" fill="{fill}"/>'
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
        f"<defs>{'' if disabled else radio_gradient(size)}</defs>{mark}</svg>\n"
    )


# XP ships a separate face at each DPI. The centres of their diagonal
# gradients are at 50%. Each entry gives the two end stops and three colours.
RADIO_FACES = {
    13: {
        "normal": (0.246, 0.754, "#e0e0db", "#f1f1ef", "#fdfdfc"),
        "checked": (0.246, 0.754, "#e5e5e1", "#f3f3f1", "#fdfdfd"),
        "pressed": (0.27, 0.71, "#b7b7ad", "#d7d6c9", "#eceadb"),
        "hover": (0.25, 0.71, "#fee09e", "#fbc861", "#f9b93f"),
    },
    16: {
        "normal": (0.25, 0.63, "#ededeb", "#fbfbfb", "#ffffff"),
        "pressed": (0.27, 0.73, "#b3b3aa", "#d4d2c5", "#ebe9da"),
        "hover": (0.23, 0.79, "#fee8b5", "#fcc964", "#f8b639"),
    },
    25: {
        "normal": (0.11, 0.79, "#e2e2de", "#f3f3f1", "#fcfcfb"),
        "checked": (0.17, 0.79, "#e1e1dc", "#f0f0ee", "#fafaf9"),
        "pressed": (0.21, 0.77, "#b4b4ab", "#d8d6c9", "#edecdc"),
        "hover": (0.37, 0.79, "#fff0ce", "#fede99", "#fac457"),
    },
}


def radio_face_paint(size, state):
    """Return the gradient definition, its fill and the hot inner disc of a face."""
    if state == "disabled":
        return "", "none", ""
    centre = size / 2
    face = "normal" if size == 16 and state == "checked" else state
    start, end, dark, middle, light = RADIO_FACES[size][face]
    inner = ""
    if state == "hover":
        inset = {13: 3.2, 16: 3, 25: 5}[size]
        inner_colour = "#ffffff" if size == 16 else "#f1efdf"
        inner = f'<circle cx="{centre}" cy="{centre}" r="{centre - inset:g}" fill="{inner_colour}"/>'
    name = "radioFace" + state.title()
    stops = "".join(f'<stop offset="{at}" stop-color="{c}"/>' for at, c in ((start, dark), (0.5, middle), (end, light)))
    return f'<linearGradient id="{name}" x2="100%" y2="100%">{stops}</linearGradient>', f"url(#{name})", inner


def radio_face(size, state):
    """Return SVG paint definitions and circles in native SP3 resource coordinates."""
    centre = size / 2
    radius = centre - 0.5
    definitions, fill, inner = radio_face_paint(size, state)
    border = "#1c5180"
    if state == "disabled":
        border = RADIO_DISABLED if size == 25 else "#cac8bb"
    # At 96 DPI the SP3 rim tapers at the four cardinal points.
    if size == 13 and state != "disabled":
        outline = '<path d="M6.5 .5q5.5 .5 6 6q-.5 5.5-6 6q-5.5-.5-6-6q.5-5.5 6-6z" stroke-linejoin="round"'
    else:
        outline = f'<circle cx="{centre}" cy="{centre}" r="{radius}"'
    return definitions, f'{outline} stroke="{border}" fill="{fill}"/>{inner}'


def radio_face_svg(size, state, physical):
    definitions, shapes = radio_face(size, state)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{physical}" height="{physical}" '
        f'viewBox="0 0 {size} {size}"><defs>{definitions}</defs>{shapes}</svg>\n'
    )


CHECKBOX_120_TICK = ((3, 5.5), (6.5, 9), (13, 2.5), (13, 6.5), (6.5, 13), (3, 9.5))


def checkbox_120_svg(state, selection, *, include_mark=True, gtk3_2x=False):
    """A 16px Luna face, with continuous diagonal gradients and vector marks."""
    disabled = state == "disabled"
    border = "#cac8bb" if disabled else "#1c5180"
    if disabled:
        fill, definitions = "#ffffff", ""
    else:
        # Continuous diagonal ramps fitted to the native 120-DPI resource.
        # The selected face has a slightly different midtone transition.
        normal = (
            ((0.22, "#dcdcd7"), (0.5, "#eeeeeb"), (0.76, "#fdfdfd"))
            if selection == "off"
            else ((0.17, "#e0e0da"), (0.455, "#f0efeb"), (0.615, "#f8f7f6"), (0.75, "#fefcfc"))
        )
        ramp = {
            "normal": normal,
            "pressed": ((0.14, "#b0b0a7"), (0.5, "#d7d5c8"), (0.86, "#f1efdf")),
            "hover": ((0.14, "#fff0cf"), (0.5, "#fdd889"), (0.86, "#f8b330")),
        }[state]
        stops = "".join(f'<stop offset="{at:g}" stop-color="{colour}"/>' for at, colour in ramp)
        definitions = (
            '<linearGradient id="face" gradientUnits="userSpaceOnUse" x1=".5" y1=".5" x2="15.5" y2="15.5">'
            f"{stops}</linearGradient>"
        )
        fill = "url(#face)"
    shapes = f'<rect width="16" height="16" fill="{border}"/><rect x="1" y="1" width="14" height="14" fill="{fill}"/>'
    if state == "hover":
        shapes += '<rect x="3" y="3" width="10" height="10" fill="#f4f4f2"/>'
    ink = "#cac8bb" if disabled else "#21a121"
    if selection == "on" and include_mark:
        # Split at the shared elbow edge, without overlap. Rasterizing the
        # concave contour as a single SVG polygon fills the elbow's narrow
        # gap in librsvg; adjacent convex arms preserve the same geometry.
        a, b, c, d, e, f = CHECKBOX_120_TICK
        for arm in ((a, b, e, f), (b, c, d, e)):
            points = " ".join(f"{x:g},{y:g}" for x, y in arm)
            shapes += f'<polygon points="{points}" fill="{ink}" shape-rendering="crispEdges"/>'
    elif selection == "mixed":
        if state == "normal":
            # The indeterminate mark is a pale green diagonal ramp, not an
            # opaque dark-green tick or a flat square.
            definitions += (
                '<linearGradient id="mixed" gradientUnits="userSpaceOnUse" x1="3" y1="3" x2="13" y2="13">'
                '<stop offset=".055" stop-color="#9ecd99"/><stop offset=".35" stop-color="#a0d19f"/>'
                '<stop offset=".89" stop-color="#a1d8a5"/></linearGradient>'
            )
            shapes += '<rect x="3" y="3" width="10" height="10" fill="url(#mixed)"/>'
        else:
            mixed_ink = ink if disabled else "#4eb14f"
            shapes += f'<rect x="3" y="3" width="10" height="10" fill="{mixed_ink}" opacity=".48"/>'
    # GTK 3 uses a two-density integer backing store at 125%. A 13-logical-pixel
    # allocation is 26 backing pixels and spans 16.25 device pixels.
    physical, extent = (26, 16.25) if gtk3_2x else (16, 16)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{physical}" height="{physical}" '
        f'viewBox="0 0 {extent:g} {extent:g}"><defs>{definitions}</defs>{shapes}</svg>\n'
    )


# Native 120-DPI progress segments: six pixels of a green highlight on an
# eight-pixel period. The ramp is perpendicular to the direction of travel.
PROGRESS_120_PERIOD = 8
PROGRESS_120_CHUNK = 6
PROGRESS_120_RAMP = (
    (0.04, "#abedac"),
    (0.46, "#35d538"),
    (0.54, "#28d22b"),
    (0.63, "#2ed331"),
    (0.96, "#8fe890"),
)


def progress_120_tile_svg(vertical=False, *, gtk3_2x=False):
    """Repeat five vector segments in a whole logical-size tile at 125%."""
    period = PROGRESS_120_PERIOD
    tile = 5 * period
    width, height = (17, tile) if vertical else (tile, 17)
    direction = 'x2="100%" y2="0%"' if vertical else 'x2="0%" y2="100%"'
    stops = "".join(f'<stop offset="{at:g}" stop-color="{color}"/>' for at, color in PROGRESS_120_RAMP)
    # A 40-device-pixel tile occupies exactly 32 logical pixels. Repeating
    # an individual 6.4-logical-pixel tile introduces cumulative rounding.
    faces = []
    for offset in range(0, tile, period):
        if vertical:
            faces.append(f'<rect y="{offset}" width="{width}" height="2" fill="#f7f7f7"/>')
            faces.append(f'<rect y="{offset + 2}" width="{width}" height="4" fill="url(#chunk)"/>')
        else:
            faces.append(f'<rect x="{offset}" width="{PROGRESS_120_CHUNK}" height="{height}" fill="url(#chunk)"/>')
    # GTK3's 2x backing store uses 64px for the 32-logical-pixel tile.
    physical = ((28, 64) if vertical else (64, 28)) if gtk3_2x else (width, height)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{physical[0]}" height="{physical[1]}" '
        f'viewBox="0 0 {width} {height}" preserveAspectRatio="none">'
        f'<defs><linearGradient id="chunk" {direction}>{stops}</linearGradient></defs>{"".join(faces)}</svg>\n'
    )


# Scrollbar resources at 120 DPI have a 23-pixel cross-axis and 21-pixel
# steppers. Their white rim, blue bevel and dark chevron are distinct shapes.
SCROLL_120_CROSS = 23
SCROLL_120_STEPPER = 21
SCROLL_120_TROUGH = ((0, "#f0f0e8"), (0.4, "#f8f8f3"), (0.75, "#f8fcfe"))
# Each face: its three colours, where the middle one sits and how far the
# gradient leans from top-to-bottom (0) to left-to-right (1).
SCROLL_120_FACES = {
    "normal": (("#d5e7ff", "#c8d3ff", "#abc9f7"), 0.35, 0.55),
    "hover": (("#eff5ff", "#d9e5ff", "#c1d5ff"), 0.5, 0.5),
    "pressed": (("#a7c0ed", "#b5ccf6", "#c4d5ff"), 0.5, 0.5),
    "disabled": (("#f5f5f1", "#efefe7", "#efe7e7"), 0.4, 0.5),
}
SCROLL_120_THUMB_FACE = (("#cad5fd", "#c6d7ff", "#b3cdfb"), 0.5, 0.95)
SCROLL_120_RIMS = {"normal": ("#c2cdf3", "#b5c7f7"), "disabled": ("#e9e9e0", "#e3e3de")}
# A tile casts one shadow a pixel down and to the right: lighter beside it, dark below.
SCROLL_120_SHADOWS = {"normal": ("#9cb6d6", "#7b9ed6"), "disabled": ("#cecfbd", "#c6c7ad")}


def scroll_120_gradient(name, colours, *, diagonal=False, weight=None):
    stops = "".join(f'<stop offset="{at:g}" stop-color="{colour}"/>' for at, colour in colours)
    if weight is None:
        weight = 0.5 if diagonal else 0
    denominator = weight**2 + (1 - weight) ** 2
    x2, y2 = weight / denominator * 100, (1 - weight) / denominator * 100
    return f'<linearGradient id="{name}" x2="{x2:g}%" y2="{y2:g}%">{stops}</linearGradient>'


def scroll_120_svg(length, horizontal, definitions, shapes, *, gtk3_2x=False):
    width, height = (length, SCROLL_120_CROSS) if horizontal else (SCROLL_120_CROSS, length)
    transform = "" if horizontal else ' transform="matrix(0 1 1 0 0 0)"'
    physical = (round(width * 1.6), round(height * 1.6)) if gtk3_2x else (width, height)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{physical[0]}" height="{physical[1]}" '
        f'viewBox="0 0 {width} {height}" preserveAspectRatio="none">'
        f"<defs>{definitions}</defs><g{transform}>{shapes}</g></svg>\n"
    )


def scrollbar_120_trough_svg(horizontal, *, gtk3_2x=False):
    gradient = scroll_120_gradient("trough", SCROLL_120_TROUGH)
    shapes = '<rect width="1" height="23" fill="#eeede7"/><rect y="1" width="1" height="21" fill="url(#trough)"/>'
    return scroll_120_svg(1, horizontal, gradient, shapes, gtk3_2x=gtk3_2x)


def scroll_120_tile(width, height, state, *, thumb=False, square_top=False):
    """Return paint definitions and shapes of a raised tile over its shadow, as drawn in a vertical bar."""
    across, down = width - 1, height - 1
    beside, below = SCROLL_120_SHADOWS.get(state, SCROLL_120_SHADOWS["normal"])
    colours, middle, lean = SCROLL_120_FACES[state]
    if thumb:
        normal_colours, middle, lean = SCROLL_120_THUMB_FACE
        colours = normal_colours if state == "normal" else colours
    definitions = (
        '<linearGradient id="shadow" x1="1" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{beside}"/><stop offset="1" stop-color="{below}"/></linearGradient>'
        + scroll_120_gradient(
            "rim", tuple(zip((0, 1), SCROLL_120_RIMS.get(state, SCROLL_120_RIMS["normal"]), strict=True)), weight=0.5
        )
        + scroll_120_gradient("face", tuple(zip((0, middle, 1), colours, strict=True)), weight=lean)
    )
    highlight = f'<rect width="{across}" height="{down}" rx="2" fill="white"/>'
    if square_top:
        highlight = f'<path d="M0 0H{across}V{down - 2}q0 2 -2 2H2q-2 0 -2 -2Z" fill="white"/>'
    shapes = (
        f'<rect x="1" y="1" width="{across}" height="{down}" rx="2" fill="url(#shadow)"/>'
        f"{highlight}"
        f'<rect x="1" y="1" width="{across - 2}" height="{down - 2}" rx="1.5" fill="url(#rim)"/>'
        f'<rect x="2" y="2" width="{across - 4}" height="{down - 4}" rx="1" fill="url(#face)"/>'
    )
    return definitions, shapes


def scroll_120_tile_svg(width, height, placement, definitions, shapes, *, gtk3_2x=False):
    physical = (round(width * 1.6), round(height * 1.6)) if gtk3_2x else (width, height)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{physical[0]}" height="{physical[1]}" '
        f'viewBox="0 0 {width} {height}" preserveAspectRatio="none">'
        f'<defs>{definitions}</defs><g transform="{placement}">{shapes}</g></svg>\n'
    )


def scrollbar_120_arrow_points(horizontal, forward):
    """The native open chevron: two diagonal arms in length/cross coordinates."""
    points = ((10.5, 7), (12, 8.5), (9, 11.5), (12, 14.5), (10.5, 16), (6, 11.5))
    if forward:
        return tuple((20 - x, y) for x, y in points)
    if not horizontal:
        return tuple((x + 1, y) for x, y in points)
    return points


def scrollbar_120_stepper_svg(horizontal, forward, state, *, include_arrow=True, gtk3_2x=False, square_top=False):
    width, height = (SCROLL_120_STEPPER, SCROLL_120_CROSS) if horizontal else (SCROLL_120_CROSS, SCROLL_120_STEPPER)
    definitions, shapes = scroll_120_tile(width - (not horizontal), height - horizontal, state, square_top=square_top)
    if include_arrow:
        arrow = "#cecbc6" if state == "disabled" else "#4b6083"
        chevron = scrollbar_120_arrow_points(horizontal, forward)
        points = " ".join(f"{x:g},{y - 1:g}" if horizontal else f"{y - 1:g},{x:g}" for x, y in chevron)
        shapes += f'<polygon points="{points}" fill="{arrow}" shape-rendering="crispEdges"/>'
    placement = "translate(0 1)" if horizontal else "translate(1 0)"
    return scroll_120_tile_svg(width, height, placement, definitions, shapes, gtk3_2x=gtk3_2x)


def scrollbar_120_ridges(left, top):
    """Four light ridges of a vertical thumb, each with a dark one a pixel down and to the right."""
    light = f"M{left} {top}h6v7h-6" + "v-1h1v-1h-1" * 3 + "z"
    dark = "".join(f"M{left + 1} {top + row + 0.5}h6" for row in range(1, 8, 2))
    return f'<path d="{light}" fill="#eef4fe"/><path d="{dark}" stroke="#8cb1fe"/>'


def scrollbar_120_thumb_svg(length, horizontal, state, *, include_grip=True, gtk3_2x=False, square_top=False):
    length = max(6, length)
    definitions, shapes = scroll_120_tile(SCROLL_120_CROSS - 1, length, state, thumb=True, square_top=square_top)
    if include_grip and length >= 14:
        shapes += scrollbar_120_ridges(7, (length - 8) // 2)
    if horizontal:
        return scroll_120_tile_svg(
            length, SCROLL_120_CROSS, "matrix(0 1 1 0 0 1)", definitions, shapes, gtk3_2x=gtk3_2x
        )
    return scroll_120_tile_svg(SCROLL_120_CROSS, length, "translate(1 0)", definitions, shapes, gtk3_2x=gtk3_2x)


def scrollbar_120_grip_svg(horizontal, *, gtk3_2x=False):
    width, height = (8, 7) if horizontal else (7, 8)
    placement = "matrix(0 1 1 0 0 0)" if horizontal else "translate(0 0)"
    return scroll_120_tile_svg(width, height, placement, "", scrollbar_120_ridges(0, 0), gtk3_2x=gtk3_2x)


BUTTON_120_NORMAL = (
    (0, "#ffffff"),
    (0.12, "#fffcfc"),
    (0.21, "#f7f7f7"),
    (0.45, "#f7f7f7"),
    (0.49, "#f7f3ef"),
    (0.86, "#f7f3ef"),
    (0.93, "#e7dfd6"),
    (1, "#d0cec0"),
)
BUTTON_120_PRESSED = ((0, "#d3ccc2"), (0.12, "#e7e7de"), (0.2, "#e7e3de"), (0.88, "#e7e3de"), (1, "#f7f3ef"))


def button_120_stops(state, face_span=None):
    if state != "pressed":
        return BUTTON_120_NORMAL
    if face_span is None:
        return BUTTON_120_PRESSED
    span = max(face_span, 8)
    return (
        BUTTON_120_PRESSED[0],
        (3 / span, "#e7e7e7"),
        (5 / span, "#e7e3de"),
        (1 - 2 / span, "#e7e3de"),
        BUTTON_120_PRESSED[-1],
    )


def button_120_svg(width, height, state, *, density=1, region=None, device_bevel=False):
    """Luna's 120-DPI push-button face, with fixed-radius corners and a scalable body."""

    # The original has a one-device-pixel outer bevel and outline. The
    # coloured default/hot rim has two nested contours instead of a shadow.
    def gradient(name, stops, *, face=False):
        body = "".join(f'<stop offset="{offset:g}" stop-color="{colour}"/>' for offset, colour in stops)
        inset = 2.5 if device_bevel and state == "pressed" else 2
        bounds = (
            f' gradientUnits="userSpaceOnUse" x1="0" y1="{inset}" x2="0" y2="{height - inset}"'
            if face
            else ' x2="0" y2="1"'
        )
        return f'<linearGradient id="{name}"{bounds}>{body}</linearGradient>'

    def rect(inset, radius, fill):
        return (
            f'<rect x="{inset}" y="{inset}" width="{width - 2 * inset}" '
            f'height="{height - 2 * inset}" rx="{radius}" fill="{fill}"/>'
        )

    disabled = state == "disabled"
    definitions = gradient("bevel", ((0, "#e7dfce"), (0.15, "#e7dfd6"), (0.85, "#e7dfd6"), (1, "#fff7f7")))
    shapes = "" if disabled else rect(0, 3, "url(#bevel)")
    if device_bevel and not disabled:
        radius = 3
        definitions += gradient(
            "right", ((0, "#e7dfce"), (radius / height, "#f7efe7"), (1 - radius / height, "#f7efe7"), (1, "#fff7f7"))
        )
        shapes += (
            f'<path d="M{width - radius} 0q{radius} 0 {radius} {radius}v{height - 2 * radius}'
            f'q0 {radius} -{radius} {radius}Z" fill="url(#right)"/>'
        )
    shapes += rect(1, 2.75 if disabled else 3, "#cec7bd" if disabled else "#003c73")
    if disabled:
        shapes += rect(2, 2.25, "#f7f7ef")
    else:
        stops = button_120_stops(state, height - 5 if device_bevel else None)
        definitions += gradient("face", stops, face=True)
        shapes += rect(2, 2, "url(#face)")
        if state in ("hover", "default"):
            outer, inner = (
                (("#fff3ce", "#e79600"), ("#ffdb8c", "#ffb231"))
                if state == "hover"
                else (("#cee7ff", "#6b82ef"), ("#bdd7f7", "#8caee7"))
            )
            # The outer rim has bright end caps, but its long sides follow
            # the same gradient as the inner rim.
            cap = 1 / max(2, height - 4)
            definitions += gradient(
                "rim",
                (
                    (0, outer[0]),
                    (cap * 0.55, outer[0]),
                    (cap * 1.5, inner[0]),
                    (1 - cap * 1.5, inner[1]),
                    (1 - cap * 0.55, outer[1]),
                    (1, outer[1]),
                ),
            )
            definitions += gradient("inner", ((0, inner[0]), (1, inner[1])))
            shapes += rect(2, 2, "url(#rim)") + rect(3, 2, "url(#inner)")
            shapes += rect(4, 1, "url(#face)")
    x, y, w, h = region or (0, 0, width, height)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{round(w * density)}" height="{round(h * density)}" '
        f'viewBox="{x} {y} {w} {h}" preserveAspectRatio="none"><defs>{definitions}</defs>{shapes}</svg>\n'
    )


# XP's rims at 96 and 120 DPI are antialiased wider than a one-pixel stroke: each fades in and out along the listed
# (radius, opacity) profile. The green mark has the same feathered edge; its gloss is
# the light's position and reach in the box round the mark, and three colours.
SoftRadio = namedtuple("SoftRadio", "rim rim_colour disabled_rim face_radius mark_radius feather gloss disabled_mark")
SOFT_RADIOS = {
    13: SoftRadio(
        (
            *((4.75, 0), (5.1, 0.3), (5.39, 0.645), (5.66, 0.71), (5.83, 1)),
            *((6, 0.985), (6.08, 0.73), (6.4, 0.29), (6.71, 0.11), (6.95, 0)),
        ),
        "#1f5380",
        "#cac8ba",
        5.9,
        2.25,
        0.35,
        (0.309, 0.309, 0.496, ("#59d955", "#3cbc39", "#139211")),
        RADIO_DISABLED,
    ),
    16: SoftRadio(
        ((6.4, 0), (7.4, 1), (7.45, 1), (8.3, 0)),
        "#245584",
        "#d3d1c4",
        7.7,
        4.05,
        0.65,
        (0.27, 0.29, 0.58, ("#64e46a", "#4dcb46", "#25a625")),
        "#c0bcb5",
    ),
}


def soft_radio_svg(size, definitions, shapes):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
        f"<defs>{definitions}</defs>{shapes}</svg>\n"
    )


def soft_radio_face_svg(state, size=16):
    art, centre = SOFT_RADIOS[size], size / 2
    definitions, fill, inner = radio_face_paint(size, state)
    colour = art.disabled_rim if state == "disabled" else art.rim_colour
    extent = centre + 1
    stops = "".join(
        f'<stop offset="{radius / extent:.4f}" stop-color="{colour}" stop-opacity="{opacity:g}"/>'
        for radius, opacity in art.rim
    )
    circle = f'<circle cx="{centre:g}" cy="{centre:g}"'
    rim = (
        f'<radialGradient id="radioRim" gradientUnits="userSpaceOnUse" cx="{centre:g}" cy="{centre:g}" '
        f'r="{extent:g}">{stops}</radialGradient>'
    )
    disc = "" if fill == "none" else f'{circle} r="{art.face_radius}" fill="{fill}"/>'
    return soft_radio_svg(size, definitions + rim, f'{disc}{inner}{circle} r="{extent:g}" fill="url(#radioRim)"/>')


def soft_radio_mark_svg(state, size=16, extent=None):
    art, centre = SOFT_RADIOS[size], size / 2
    extent = extent or art.mark_radius + art.feather
    solid = (art.mark_radius - art.feather) / extent
    disabled = state == "disabled"
    circle = f'<circle cx="{centre:g}" cy="{centre:g}" r="{extent:g}"'
    definitions = (
        f"{'' if disabled else gloss_gradient(art.gloss)}"
        f'<radialGradient id="radioMarkFeather" gradientUnits="userSpaceOnUse" cx="{centre:g}" cy="{centre:g}" '
        f'r="{extent:g}"><stop offset="{solid:.4f}" stop-color="#fff"/><stop offset="1" stop-color="#000"/>'
        f'</radialGradient><mask id="radioMarkEdge">{circle} fill="url(#radioMarkFeather)"/></mask>'
    )
    fill = art.disabled_mark if disabled else "url(#radioMark)"
    return soft_radio_svg(size, definitions, f'{circle} fill="{fill}" mask="url(#radioMarkEdge)"/>')
