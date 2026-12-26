"""The blue tiles of XP Luna's 96-DPI controls as vector art, for the GTK theme and the Qt style.

A scroll bar's steppers and thumb, a drop-down's button and a spin box's two halves are one design: a rim lit from its
top left corner round a face that darkens downwards and to the right. The colours are fitted to luna.msstyles: a rim
runs along the tile's diagonal, a face is a vertical gradient under a translucent horizontal one.
"""

TILES = {
    "tile": {
        "normal": {
            "rim": (
                (0, "#ddeeff"),
                (0.12, "#c8d6f8"),
                (0.3, "#b2c7f6"),
                (0.55, "#b7c8f2"),
                (0.8, "#b7caf4"),
                (1, "#aac0f1"),
            ),
            "down": ((0, "#e7edfe"), (0.33, "#ccd8fc"), (0.66, "#c5d7fc"), (1, "#b3caf9")),
            "across": ((0, "#c7d9fe", 0.0), (0.33, "#c5d5fc", 0.6), (0.66, "#b1ccfc", 0.66), (1, "#a8c4f9", 0.63)),
        },
        "hover": {
            "rim": (
                (0, "#c5daf2"),
                (0.12, "#a9bbe7"),
                (0.3, "#8faae4"),
                (0.55, "#95a9df"),
                (0.8, "#95aee1"),
                (1, "#85a1dd"),
            ),
            "down": ((0, "#ffffff"), (0.33, "#dbedfd"), (0.66, "#d1e9fc"), (1, "#b7d7fb")),
            "across": ((0, "#f9ffff", 0.13), (0.33, "#dcf0fe", 0.58), (0.66, "#c5e5fd", 0.7), (1, "#b7d9fb", 0.62)),
        },
        "pressed": {
            "rim": (
                (0, "#adb7d9"),
                (0.12, "#9aa4de"),
                (0.3, "#707cd5"),
                (0.55, "#adbcee"),
                (0.8, "#bacef6"),
                (1, "#a6bcef"),
            ),
            "down": ((0, "#7492ed"), (0.33, "#9cb4ee"), (0.66, "#acb8f0"), (1, "#d8e1e6")),
            "across": ((0, "#6788f4", 0.6), (0.33, "#83a2f2", 0.7), (0.66, "#9badf1", 0.64), (1, "#a6b5f7", 0.0)),
        },
        "disabled": {
            "rim": (
                (0, "#f7f7f2"),
                (0.12, "#edede6"),
                (0.3, "#e6e6dd"),
                (0.55, "#e5e5dc"),
                (0.8, "#e7e7dd"),
                (1, "#e1e1d5"),
            ),
            "down": ((0, "#f1f1ee"), (0.33, "#d6d6c8"), (0.66, "#d1d1c2"), (1, "#babaa0")),
            "across": ((0, "#fafaf8", 0.73), (0.33, "#f2f2ed", 0.89), (0.66, "#efefe9", 0.88), (1, "#edede6", 0.87)),
        },
    },
    "thumb": {
        "normal": {
            "rim": (
                (0, "#dfedff"),
                (0.12, "#bdcef6"),
                (0.3, "#b7caf6"),
                (0.55, "#b7c9f3"),
                (0.8, "#b8caf3"),
                (1, "#b3c7f3"),
            ),
            "down": ((0, "#d8e2fd"), (0.12, "#c2d3fc"), (0.9, "#c4d4fc"), (1, "#c4d3fc")),
            "across": ((0, "#ffffff", 0.08), (0.33, "#ffffff", 0.07), (0.66, "#8ec4ff", 0.05), (1, "#b8cbf9", 0.81)),
        },
        "hover": {
            "rim": (
                (0, "#dfebff"),
                (0.12, "#b2d1ff"),
                (0.3, "#accdff"),
                (0.55, "#a9ccff"),
                (0.8, "#aaccff"),
                (1, "#a5c9ff"),
            ),
            "down": ((0, "#e5efff"), (0.12, "#d6e7ff"), (0.9, "#d6e7ff"), (1, "#d7e7ff")),
            "across": ((0, "#ffffff", 0.06), (0.33, "#ffffff", 0.04), (0.66, "#a7caff", 0.04), (1, "#c9dfff", 0.64)),
        },
        "pressed": {
            "rim": (
                (0, "#8ba1cc"),
                (0.12, "#839ad2"),
                (0.3, "#7d94cc"),
                (0.55, "#8da5e1"),
                (0.8, "#97b1f0"),
                (1, "#8ca8e9"),
            ),
            "down": ((0, "#8c9ac6"), (0.12, "#a4bbf9"), (0.9, "#a6befb"), (1, "#a7bcfb")),
            "across": ((0, "#8ea2d6", 0.54), (0.33, "#cadcff", 0.07), (0.66, "#87b7fb", 0.25), (1, "#0068ef", 0.11)),
        },
        "disabled": {
            "rim": (
                (0, "#f7f7f3"),
                (0.12, "#e9e9e1"),
                (0.3, "#e8e8df"),
                (0.55, "#e7e7dd"),
                (0.8, "#e6e6dd"),
                (1, "#e5e5db"),
            ),
            "down": ((0, "#f7f7f4"), (0.12, "#efefe9"), (0.9, "#efefe9"), (1, "#efefe9")),
            "across": ((0, "#f8f8f0", 0.0), (0.33, "#f0f0ea", 0.52), (0.66, "#ecece3", 0.56), (1, "#deded1", 0.3)),
        },
    },
    "spin-up": {
        "normal": {
            "rim": (
                (0, "#e2f0ff"),
                (0.12, "#c8d6f8"),
                (0.3, "#b6c9f6"),
                (0.55, "#b7c9f4"),
                (0.8, "#baccf3"),
                (1, "#b7caf3"),
            ),
            "down": ((0, "#fffcff"), (0.33, "#bcccfa"), (0.66, "#b4c9f7"), (1, "#b7caf8")),
            "across": ((0, "#d5e1fd", 0.58), (0.33, "#c8d7fc", 0.76), (0.66, "#b7cffc", 0.71), (1, "#b6cdfb", 0.91)),
        },
        "hover": {
            "rim": (
                (0, "#c7dcf2"),
                (0.12, "#aabce8"),
                (0.3, "#90aae4"),
                (0.55, "#93a9e0"),
                (0.8, "#93ade1"),
                (1, "#879fda"),
            ),
            "down": ((0, "#fdffff"), (0.33, "#dbeafc"), (0.66, "#e0f8ff"), (1, "#90a0dc")),
            "across": ((0, "#cbffff", 0.0), (0.33, "#c5e5ff", 0.2), (0.66, "#97d7ff", 0.25), (1, "#86bdf8", 0.32)),
        },
        "pressed": {
            "rim": (
                (0, "#afb9d7"),
                (0.12, "#9ba4de"),
                (0.3, "#7480d6"),
                (0.55, "#9eade9"),
                (0.8, "#bed4f7"),
                (1, "#9eb2ed"),
            ),
            "down": ((0, "#5377e8"), (0.33, "#8ca8f2"), (0.66, "#b4b8e5"), (1, "#f6fff2")),
            "across": ((0, "#7291f4", 0.58), (0.33, "#8ba9f4", 0.63), (0.66, "#a1b4f2", 0.71), (1, "#afc1f2", 0.5)),
        },
        "disabled": {
            "rim": (
                (0, "#f9f9f5"),
                (0.12, "#edede6"),
                (0.3, "#e8e8df"),
                (0.55, "#e6e6dc"),
                (0.8, "#e7e7de"),
                (1, "#e7e7dd"),
            ),
            "down": ((0, "#f9f9f8"), (0.33, "#eaeae1"), (0.66, "#e9e9e0"), (1, "#e8e8de")),
            "across": ((0, "#f7f7f3", 0.51), (0.33, "#f1f1eb", 0.87), (0.66, "#ecece5", 0.52), (1, "#ebebe3", 0.95)),
        },
    },
    "spin-down": {
        "normal": {
            "rim": (
                (0, "#acc4f7"),
                (0.12, "#bbccf4"),
                (0.3, "#b0c6f6"),
                (0.55, "#b8c8f2"),
                (0.8, "#b6c9f5"),
                (1, "#abc2f1"),
            ),
            "down": ((0, "#a7b4fa"), (0.33, "#9eacf5"), (0.66, "#9eb0fa"), (1, "#7692f0")),
            "across": ((0, "#ecfaff", 0.51), (0.33, "#d0e0fc", 0.76), (0.66, "#b5cefb", 1.0), (1, "#bfd9fc", 0.7)),
        },
        "hover": {
            "rim": (
                (0, "#b9d3f0"),
                (0.12, "#b3c3e9"),
                (0.3, "#8ca7e4"),
                (0.55, "#96aadf"),
                (0.8, "#95ade1"),
                (1, "#85a2de"),
            ),
            "down": ((0, "#667fd3"), (0.33, "#f4ffff"), (0.66, "#b5d7fa"), (1, "#aed2fa")),
            "across": ((0, "#f9ffff", 0.53), (0.33, "#f2ffff", 0.45), (0.66, "#cfecff", 0.52), (1, "#c0e0fc", 0.44)),
        },
        "pressed": {
            "rim": (
                (0, "#98a7d1"),
                (0.12, "#a5aedf"),
                (0.3, "#6c79d4"),
                (0.55, "#b6c5f1"),
                (0.8, "#b7cbf5"),
                (1, "#a9c0f0"),
            ),
            "down": ((0, "#7679ca"), (0.33, "#8caef6"), (0.66, "#aab8f0"), (1, "#dae6ea")),
            "across": ((0, "#7d98ef", 0.85), (0.33, "#83a1f1", 0.64), (0.66, "#96a8f0", 0.51), (1, "#99a7f7", 0.04)),
        },
        "disabled": {
            "rim": (
                (0, "#eaeae0"),
                (0.12, "#e6e6de"),
                (0.3, "#e6e6dc"),
                (0.55, "#e5e5dc"),
                (0.8, "#e6e6dc"),
                (1, "#e1e1d5"),
            ),
            "down": ((0, "#ddddcf"), (0.33, "#dbdbce"), (0.66, "#dcdcce"), (1, "#cdcdb9")),
            "across": ((0, "#ffffff", 0.55), (0.33, "#f5f5f0", 0.77), (0.66, "#edede6", 0.89), (1, "#f3f3ef", 0.61)),
        },
    },
}

TILE_INKS = {"normal": "#4D6185", "hover": "#4D6185", "pressed": "#4D6185", "disabled": "#C9C9C2"}
TILE_RADIUS = 1.5

# A chevron of XP's 96-DPI arrows, pointing down in a box nine by six pixels, and the thinner one of a spin box in a
# box seven by four.
# Each chevron's box and its shapes: rasterisers fill the notch of a wide one drawn as a single outline.
CHEVRONS = {
    "wide": ((9, 6), (((1.5, 0), (6, 4.5), (4.5, 6), (0, 1.5)), ((7.5, 0), (9, 1.5), (4.5, 6), (3, 4.5)))),
    "narrow": ((7, 4), (((0, 0), (3, 0), (3.5, 1), (4, 0), (7, 0), (7, 0.25), (3.5, 3.75), (0, 0.25)),)),
}

SCROLL_CROSS = 17
SCROLL_GRIPPED_LENGTH = 17
SCROLL_TROUGH_EDGE = "#EEEDE5"
SCROLL_TROUGH = ((0, "#F3F1EC"), (0.33, "#F7F6F1"), (0.6, "#FBFBF8"), (1, "#FEFEFB"))
SCROLL_SHADOWS = {"normal": ("#9FB5D2", "#7C9FD3"), "disabled": ("#CCCCB9", "#C4C4AF")}
SCROLL_GRIPS = {
    "normal": ("#EEF4FE", "#8CB0F8"),
    "hover": ("#FCFDFF", "#9CC5FF"),
    "pressed": ("#CFDDFD", "#839ED8"),
}


def gradient(name, colours, vector, kind="linear"):
    stops = "".join(
        f'<stop offset="{stop[0]:g}" stop-color="{stop[1]}"'
        + (f' stop-opacity="{stop[2]:g}"/>' if len(stop) == 3 else "/>")
        for stop in colours
    )
    return f'<{kind}Gradient id="{name}" {vector}>{stops}</{kind}Gradient>'


def document(width, height, definitions, shapes, scale=1):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width * scale:g}" height="{height * scale:g}" '
        f'viewBox="0 0 {width:g} {height:g}" preserveAspectRatio="none"><defs>{definitions}</defs>{shapes}</svg>\n'
    )


def tile_definitions(kind, state):
    tile = TILES[kind][state]
    return (
        gradient("rim", tile["rim"], 'x1="0" y1="0" x2="1" y2="1"')
        + gradient("down", tile["down"], 'x1="0" y1="0" x2="0" y2="1"')
        + gradient("across", tile["across"], 'x1="0" y1="0" x2="1" y2="0"')
    )


def outline(left, top, right, bottom, radius, square=""):
    """A rounded box whose square side, "top" or "bottom", keeps its corners."""
    above, below = (0 if square == side else radius for side in ("top", "bottom"))
    return (
        f"M{left} {top + above:g}q0 {-above:g} {above:g} {-above:g}H{right - above:g}q{above:g} 0 {above:g} {above:g}"
        f"V{bottom - below:g}q0 {below:g} {-below:g} {below:g}H{left + below:g}q{-below:g} 0 {-below:g} {-below:g}Z"
    )


def tile_shapes(kind, width, height):
    """The rim and the face of a tile; the halves of a spin box are open towards each other."""
    joined = {"spin-up": "bottom", "spin-down": "top"}.get(kind, "")
    top, bottom = int(joined != "top"), height - (joined != "bottom")
    face = f'x="1" y="{top}" width="{width - 2}" height="{bottom - top}"'
    return (
        f'<path d="{outline(0, 0, width, height, TILE_RADIUS, joined)}" fill="url(#rim)"/>'
        f'<rect {face} fill="url(#down)"/><rect {face} fill="url(#across)"/>'
    )


def chevron_polygons(kind, direction, left, top):
    """The chevron's shapes with its box at left, top; left and right ones are the downward one lying down."""
    (_, height), shapes = CHEVRONS[kind]

    def place(x, y):
        if direction in ("up", "left"):
            y = height - y
        if direction in ("left", "right"):
            x, y = y, x
        return left + x, top + y

    return [[place(*point) for point in points] for points in shapes]


def chevron_shape(kind, direction, left, top, ink):
    outlines = (" ".join(f"{x:g},{y:g}" for x, y in points) for points in chevron_polygons(kind, direction, left, top))
    return "".join(f'<polygon points="{outline}" fill="{ink}" shape-rendering="crispEdges"/>' for outline in outlines)


def tile_svg(kind, state, width, height, *, chevron="", scale=1):
    return document(
        width, height, tile_definitions(kind, state), tile_shapes(kind, width, height) + chevron, scale=scale
    )


def drop_chevron(width, height):
    return "wide", "down", (width - 9) / 2, (height - 5) // 2


def spin_chevron(kind, width, height):
    return "narrow", "up" if kind == "spin-up" else "down", (width - 7) / 2, (height - 4) // 2


def drop_svg(state, width=15, height=17, scale=1):
    chevron = chevron_shape(*drop_chevron(width, height), TILE_INKS[state])
    return tile_svg("tile", state, width, height, chevron=chevron, scale=scale)


def spin_svg(kind, state, width=15, height=10, scale=1):
    chevron = chevron_shape(*spin_chevron(kind, width, height), TILE_INKS[state])
    return tile_svg(kind, state, width, height, chevron=chevron, scale=scale)


def scroll_document(cross, length, horizontal, definitions, shapes, scale):
    """Art of a vertical bar; a horizontal one is its mirror image on the diagonal."""
    width, height = (length, cross) if horizontal else (cross, length)
    placement = ' transform="matrix(0 1 1 0 0 0)"' if horizontal else ""
    return document(width, height, definitions, f"<g{placement}>{shapes}</g>", scale)


def scroll_trough_svg(horizontal, *, cross=SCROLL_CROSS, length=1, scale=1):
    shapes = (
        f'<rect width="{cross}" height="{length}" fill="{SCROLL_TROUGH_EDGE}"/>'
        f'<rect x="1" width="{cross - 2}" height="{length}" fill="url(#trough)"/>'
    )
    trough = gradient("trough", SCROLL_TROUGH, 'x1="0" y1="0" x2="1" y2="0"')
    return scroll_document(cross, length, horizontal, trough, shapes, scale)


def raised_tile(kind, state, width, height):
    """A tile inside its white edge, over the shadow it casts a pixel down and to the right."""
    beside, below = SCROLL_SHADOWS.get(state, SCROLL_SHADOWS["normal"])
    right, bottom = width - 1, height - 1
    ends = ((0, SCROLL_TROUGH_EDGE), (0.35, beside), (0.8, beside), (1, SCROLL_TROUGH_EDGE))
    definitions = (
        tile_definitions(kind, state)
        + gradient("beside", ends, 'x1="0" y1="0" x2="0" y2="1"')
        + gradient("below", ((0, SCROLL_TROUGH_EDGE), (0.3, below), (0.8, below), (1, SCROLL_TROUGH_EDGE)), 'x2="1"')
    )
    shapes = (
        f'<rect x="{right - 1}" width="2" height="{height}" fill="url(#beside)"/>'
        f'<rect y="{bottom - 1}" width="{right}" height="2" fill="url(#below)"/>'
        f'<path d="{outline(0, 0, right, bottom, TILE_RADIUS, "top")}" fill="#FFFFFF"/>'
        f'<g transform="translate(1 1)">{tile_shapes(kind, right - 2, bottom - 2)}</g>'
    )
    return definitions, shapes


def scroll_chevron(cross, horizontal, forward):
    """Where a stepper's chevron stands: its kind, its direction and the corner of its box."""
    direction = {(True, True): "right", (True, False): "left", (False, True): "down", (False, False): "up"}
    along, across = 4 + 2 * forward if horizontal else 5 + forward, (cross - 9) // 2
    return "wide", direction[horizontal, forward], *((along, across) if horizontal else (across, along))


def scroll_stepper_svg(horizontal, forward, state, *, cross=SCROLL_CROSS, include_chevron=True, scale=1):
    """XP lights a stepper from the same corner in both directions: only its place in the bar differs."""
    width, height = (SCROLL_CROSS, cross - 1) if horizontal else (cross - 1, SCROLL_CROSS)
    definitions, shapes = raised_tile("tile", state, width, height)
    shapes = f'<g transform="translate({"0 1" if horizontal else "1 0"})">{shapes}</g>'
    if include_chevron:
        shapes += chevron_shape(*scroll_chevron(cross, horizontal, forward), TILE_INKS[state])
    return document(width + (not horizontal), height + horizontal, definitions, shapes, scale)


def scroll_grip(left, top, state):
    """Four light ridges, each over a dark one a pixel down and to the right."""
    return "".join(
        '<path d="{}" stroke="{}" fill="none"/>'.format(
            "".join(f"M{left + offset} {top + 0.5 + offset + 2 * ridge:g}h6" for ridge in range(4)), ink
        )
        for offset, ink in enumerate(SCROLL_GRIPS[state])
    )


def scroll_thumb_svg(horizontal, length, state, *, cross=SCROLL_CROSS, include_grip=True, scale=1):
    definitions, shapes = raised_tile("thumb", state, cross - 1, length)
    if include_grip and length >= SCROLL_GRIPPED_LENGTH:
        shapes += scroll_grip((cross - 9) // 2 + horizontal, (length - 8) // 2, state)
    return scroll_document(cross, length, horizontal, definitions, f'<g transform="translate(1 0)">{shapes}</g>', scale)


def scroll_grip_svg(horizontal, state, scale=1):
    return scroll_document(7, 8, horizontal, "", scroll_grip(0, 0, state), scale)
