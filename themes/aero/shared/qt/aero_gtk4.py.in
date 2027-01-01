"""Windows 7 controls for GTK 4 at 144 DPI, drawn on the device pixel grid.

GTK 4 lays out in whole logical pixels, which at 150% are one and a half device pixels: a one-pixel Aero line
is two thirds of a logical pixel, and a control an odd number of device pixels long ends inside its box. Every
line here is a background layer measured in device pixels, and the far edges stop at the overhang, the part of
the box past its last whole device pixel, which whoever knows the control's size declares.
"""

import re
from base64 import b64decode, b64encode
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path

ACROSS = "var(--device-overhang-x, 0px)"
DOWN = "var(--device-overhang-y, 0px)"


@dataclass(frozen=True)
class Grid:
    """Device pixels per inch, and what a box declares past its last whole one."""

    dpi: int
    overhang: dict


SCALED = Grid(144, {"x": ACROSS, "y": DOWN})
STANDARD = Grid(96, {})
_grid = ContextVar("aero_device_grid", default=SCALED)


@contextmanager
def on_grid(grid):
    token = _grid.set(grid)
    try:
        yield
    finally:
        _grid.reset(token)


def device(pixels):
    """Device pixels as a CSS length."""
    return f"{pixels * 96 / _grid.get().dpi:.6g}px" if pixels else "0"


def far(axis, inset=0):
    """The position of a layer that ends inset device pixels before the painted far edge."""
    terms = [device(inset)] if inset else []
    terms += [_grid.get().overhang[axis]] if axis in _grid.get().overhang else []
    return f"calc({' - '.join(['100%', *terms])})" if terms else "100%"


def span(axis, removed=0):
    """A length covering the painted box except removed device pixels."""
    return far(axis, removed)


def solid(colour):
    return f"linear-gradient({colour}, {colour})"


def vertical(top, bottom):
    return solid(top) if top == bottom else f"linear-gradient(to bottom, {top}, {bottom})"


def svg_image(width, height, body, view=None):
    view = view or (0, 0, width, height)
    document = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height:g}" '
        f'viewBox="{" ".join(f"{value:g}" for value in view)}">{body}</svg>'
    )
    return f'url("data:image/svg+xml;base64,{b64encode(document.encode()).decode()}")'


EMBEDDED_DRAWING = r'url\("data:image/svg\+xml;base64,([^"]+)"\)'
# The second choice of a -gtk-scaled, or a drawing that stands by itself.
SHOWN_ABOVE_100_PERCENT = re.compile(rf", {EMBEDDED_DRAWING}\)|{EMBEDDED_DRAWING}")


def at_double_density(sheet):
    """GTK rasterises an SVG at the size it names and stretches that: one shown above 100% names twice its own."""

    def doubled(match):
        picked, alone = match.groups()
        drawing = b64decode(picked or alone).decode()
        end = drawing.index(">")
        larger = re.sub(
            r'(?<= )(width|height)="([\d.]+)"',
            lambda side: f'{side[1]}="{2 * float(side[2]):g}"',
            drawing[:end],
        )
        image = f'url("data:image/svg+xml;base64,{b64encode((larger + drawing[end:]).encode()).decode()}")'
        return f", {image})" if picked else f"-gtk-scaled({match[0]}, {image})"

    return SHOWN_ABOVE_100_PERCENT.sub(doubled, sheet)


def layers_css(layers):
    """Background properties for (image, position, size) layers, the first one on top."""
    return {
        "background-color": "transparent",
        "background-image": ", ".join(image for image, _, _ in layers),
        "background-position": ", ".join(position for _, position, _ in layers),
        "background-size": ", ".join(size for _, _, size in layers),
        "background-repeat": "no-repeat",
        "background-origin": "border-box",
        "background-clip": "border-box",
    }


def rule(selector, properties):
    body = "".join(f"  {name}: {value};\n" for name, value in properties.items())
    return f"{selector} {{\n{body}}}\n"


# The stock theme animates every property: a node measured in the middle of one is placed off the grid.
BARE = {"border": "none", "border-radius": "0", "box-shadow": "none", "outline": "none", "transition": "none"}


def rounded(inset, extent, radius):
    """The outline of a square box inset on every side, as an SVG subpath."""
    near, far_side, turn = inset, extent - inset, max(radius, 0)
    if not turn:
        return f"M{near} {near}H{far_side}V{far_side}H{near}z"
    arc = f"A{turn:g} {turn:g} 0 0 1"
    return (
        f"M{near + turn:g} {near}H{far_side - turn:g}{arc} {far_side} {near + turn:g}"
        f"V{far_side - turn:g}{arc} {far_side - turn:g} {far_side}"
        f"H{near + turn:g}{arc} {near} {far_side - turn:g}V{near + turn:g}{arc} {near + turn:g} {near}z"
    )


def ring_corner(rings, radius, corner, side, end):
    """One corner of nested one-pixel rings: side and end pick the left or right, top or bottom one.

    Each ring's outline turns half a pixel tighter than the one around it, as the Windows corners do.
    """
    extent = 4 * corner
    bands = "".join(
        f'<path d="{rounded(index, extent, radius - index / 2)}{rounded(index + 1, extent, radius - (index + 1) / 2)}" '
        f'fill="{colours[end]}" fill-rule="evenodd"/>'
        for index, colours in enumerate(rings)
    )
    origin = (side * (extent - corner), end * (extent - corner))
    return svg_image(corner, corner, bands, (*origin, corner, corner))


def ringed_box(rings, face, radius, *, inset=0):
    """A rounded box of one-device-pixel rings around a face, inset device pixels inside the painted box.

    rings are (top, bottom) colours from the outside in; face is a CSS image.
    """
    count = len(rings)
    corner = max(count, round(radius + 0.5))
    near, edge = device(inset), device(corner)
    layers = [
        (ring_corner(rings, radius, corner, side, end), f"{x} {y}", f"{edge} {edge}")
        for end, y in ((0, near), (1, far("y", inset)))
        for side, x in ((0, near), (1, far("x", inset)))
    ]
    between = 2 * (inset + corner)
    for index, (top, bottom) in enumerate(rings):
        depth = inset + index
        along = f"{span('x', between)} {device(1)}"
        upright = f"{device(1)} {span('y', between)}"
        start = device(inset + corner)
        layers += [
            (solid(top), f"{start} {device(depth)}", along),
            (solid(bottom), f"{start} {far('y', depth)}", along),
            (vertical(top, bottom), f"{device(depth)} {start}", upright),
            (vertical(top, bottom), f"{far('x', depth)} {start}", upright),
        ]
    depth = inset + count
    layers.append((face, f"{device(depth)} {device(depth)}", f"{span('x', 2 * depth)} {span('y', 2 * depth)}"))
    return layers_css(layers)


def glossy(top, upper, lower, bottom, shift=-1, hold=0):
    """The two-part Aero face: each part runs between the centres of its first and last pixel rows, and the
    gloss breaks shift device pixels from the middle.

    The part nearer the middle keeps its first colour for hold device pixels, as does the top one.
    """
    middle = f"50% + {device(shift)}" if shift else "50%"
    inner = f"50% + {(shift + hold if shift < 0 else shift - hold) * 96 / _grid.get().dpi:g}px"
    stops = [f"{top} {device(0.5 + hold)}", f"{upper} calc({middle})", f"{lower} calc({middle})"]
    if hold:
        stops.insert(*((3, f"{lower} calc({inner})") if shift < 0 else (1, f"{upper} calc({inner})")))
    return f"linear-gradient(to bottom, {', '.join(stops)}, {bottom} calc(100% - {device(0.5)}))"


PUSH_BUTTON = "button.text-button:not(.flat):not(.titlebutton)"
DEFAULT_BUTTON = ".default:not(:hover):not(:active):not(:checked):not(:disabled)"


def button_states(lift=1, hold=0):
    """Each push button state's rings and face, in lengths of the current grid.

    The gloss breaks lift device pixels above the middle, and as far below it while the button is held;
    see glossy for hold.
    """
    return {
        "": (
            (("#707070",) * 2, ("#fcfcfc", "#f3f3f3")),
            glossy("#f2f2f2", "#ebebeb", "#dddddd", "#cfcfcf", -lift, hold),
        ),
        DEFAULT_BUTTON: (
            (("#3c7fb1",) * 2, ("#40d7fc", "#35cef4"), ("#d2eef6", "#b0d1dc")),
            glossy("#f0f3f5", "#e9eef1", "#d7e1e7", "#c8d5dd", -lift, hold),
        ),
        ":hover": (
            (("#3c7fb1",) * 2, ("#fafdfe", "#e8f5fc")),
            glossy("#eaf6fd", "#d9f0fc", "#bee6fd", "#a7d9f5", -lift, hold),
        ),
        ":active, {}:checked": (
            (("#2c628b",) * 2, ("#9eb0ba", "#68b3db")),
            glossy("#e5f4fc", "#c4e5f6", "#98d1ef", "#6db6dd", lift, hold),
        ),
        ":disabled": ((("#adb2b5",) * 2, ("#fcfcfc",) * 2), solid("#f4f4f4")),
    }


BUTTON_STATES = button_states()


def button_css():
    """A push button keeps the outer device pixel of its box clear, as the Windows one does."""
    rules = []
    for state, (rings, face) in BUTTON_STATES.items():
        selector = PUSH_BUTTON + state.format(PUSH_BUTTON)
        rules.append(rule(selector, {**BARE, **ringed_box(rings, face, 2.5, inset=1)}))
    return "".join(rules)


EDIT_EDGES = {
    "": ("#abadb3", "#dbdfe6", "#e3e9ef", "#e2e3ea"),
    ":hover": ("#5794bf", "#b7d5ea", "#c7e2f1", "#c5daed"),
    ":focus-within": ("#3d7bad", "#a4c9e3", "#b7d9ed", "#b5cfe7"),
    ":disabled": ("#afafaf",) * 4,
}


def edit_corner(edges, side, end):
    """A corner of the field's edge, where two differently coloured sides meet around the white rim."""
    top, right, bottom, left = edges
    upright, level = (left, right)[side], (top, bottom)[end]
    body = (
        '<rect x="0.5" y="0.5" width="7" height="7" rx="1.5" fill="#ffffff"/>'
        f'<path d="M0.5 4V2Q0.5 0.5 2 0.5M7.5 4V2Q7.5 0.5 6 0.5M0.5 4V6Q0.5 7.5 2 7.5M7.5 4V6Q7.5 7.5 6 7.5" '
        f'fill="none" stroke="{upright}"/>'
        f'<path d="M1.5 0.5H6.5M1.5 7.5H6.5" fill="none" stroke="{level}"/>'
    )
    return svg_image(2, 2, body, (side * 6, end * 6, 2, 2))


def edit_frame(edges, fill):
    """The field's one-pixel edge, its white rim, and the fill inside both."""
    top, right, bottom, left = edges
    two = device(2)
    layers = [
        (edit_corner(edges, side, end), f"{x} {y}", f"{two} {two}")
        for end, y in ((0, "0"), (1, far("y")))
        for side, x in ((0, "0"), (1, far("x")))
    ]
    along, upright = f"{span('x', 4)} {device(1)}", f"{device(1)} {span('y', 4)}"
    layers += [
        (solid(top), f"{two} 0", along),
        (solid(bottom), f"{two} {far('y')}", along),
        (solid(left), f"0 {two}", upright),
        (solid(right), f"{far('x')} {two}", upright),
        (solid(fill), f"{two} {two}", f"{span('x', 4)} {span('y', 4)}"),
        (solid("#ffffff"), f"{device(1)} {device(1)}", f"{span('x', 2)} {span('y', 2)}"),
    ]
    return layers_css(layers)


def entry_css():
    rules = []
    for state, edges in EDIT_EDGES.items():
        fill = "#f0f0f0" if state == ":disabled" else "#ffffff"
        rules.append(rule(f"entry{state}", {**BARE, **edit_frame(edges, fill)}))
    rules.append(rule("entry.chicago95-read-only:not(:disabled)", {**BARE, **edit_frame(EDIT_EDGES[""], "#f0f0f0")}))
    return "".join(rules)


# GTK lays a box out with its paddings rounded to whole logical pixels and paints it with the exact ones: a
# fractional near padding would move a control half a device pixel off the grid, so these are whole.
FIELD_TEXT = {"min-height": "0", "padding": "0 2px 7px"}


def text_css():
    """Windows starts a field's text at the top of the field and a button's a pixel above the middle."""
    return (
        rule("entry", FIELD_TEXT)
        + rule(PUSH_BUTTON, {"padding-top": "2px", "padding-bottom": f"calc(2px + {device(2)})"})
        + rule("textview.view > text", {"background": "none"})
    )


def crisp_triangle(width, depth, fill, *, up=False):
    """A triangle whose rows lose a pixel at each end, unantialiased as GDI draws it."""
    flip = f' transform="translate(0 {depth}) scale(1 -1)"' if up else ""
    points = f"-0.25,0 {width + 0.25},0 {width / 2},{width / 2 + 0.25}"
    return f'<polygon points="{points}" fill="{fill}" shape-rendering="crispEdges"{flip}/>'


COMBO = "dropdown > button.toggle"
COMBO_ARROW = (11, 6)
COMBO_STATES = {
    ":not(:hover):not(:active):not(:checked):not(:disabled)": (
        BUTTON_STATES[""][0],
        glossy("#f2f2f2", "#ebebeb", "#dddddd", "#cfcfcf", shift=0),
        "#010101",
    ),
    ":hover": (BUTTON_STATES[":hover"][0], glossy("#eaf6fd", "#d9f0fc", "#bee6fd", "#a7d9f5", shift=0), "#010101"),
    ":active, {}:checked": (
        BUTTON_STATES[":active, {}:checked"][0],
        glossy("#e5f4fc", "#c4e5f6", "#98d1ef", "#6db6dd", shift=0),
        "#010101",
    ),
    ":disabled": (BUTTON_STATES[":disabled"][0], solid("#f4f4f4"), "#707276"),
}


def combo_css():
    """The closed list fills its box, and its arrow sits eight device pixels inside the far edge."""
    width, depth = COMBO_ARROW
    rules = []
    for state, (rings, face, ink) in COMBO_STATES.items():
        box = ringed_box(rings, face, 2.5)
        arrow = svg_image(width, depth, crisp_triangle(width, depth, ink))
        for name, value in (
            ("background-image", arrow),
            ("background-position", f"{far('x', 8)} calc(50% - {DOWN} / 2)"),
            ("background-size", f"{device(width)} {device(depth)}"),
        ):
            box[name] = f"{value}, {box[name]}"
        rules.append(rule(COMBO + state.format(COMBO), {**BARE, **box}))
    rules.append(
        rule(
            f"{COMBO} > box > arrow, dropdown:disabled > button.toggle > box > arrow",
            {"background": "none", "-gtk-icon-source": "none", "min-width": device(19)},
        )
    )
    rules.append(rule(COMBO, {"padding": f"0 0 {device(1)} {device(3)}"}))
    return "".join(rules)


CHECK_SIDE = 20
CHECK_WELLS = {
    # edge, rim, the shade from the near sides inward, the light from the far sides inward, the middle
    "": (
        "#8e8f8f",
        "#f4f4f4",
        ("#aeb3b9", "#ced2d8", "#d5d8dc", "#dddee1", "#e4e5e6"),
        ("#dfdfe0", "#f1f1f1", "#f0f0f0", "#ededed", "#eaeaea"),
        "#e8e8e8",
    ),
    ":disabled": (
        "#adb2b5",
        "#ffffff",
        ("#e1e3e5", "#f0f1f3", "#f3f3f4", "#f6f6f7", "#f8f9f9"),
        ("#f0f0f0", "#fafafa", "#fafafa", "#fbfbfb", "#fbfbfb"),
        "#fafafa",
    ),
}
CHECK_INK = {"": "#485d94", ":disabled": "#c4c4c4"}


def bevel_bands(colours, side, near):
    """Mitred one-pixel bands along two sides of the well, darkest at the edge."""
    bands = []
    for depth, colour in enumerate(colours):
        low, high = depth, side - depth
        if near:
            outline = f"M{low} {low}H{high}L{high - 1} {low + 1}H{low + 1}V{high - 1}L{low} {high}z"
        else:
            outline = f"M{high} {high}H{low}L{low + 1} {high - 1}H{high - 1}V{low + 1}L{high} {low}z"
        bands.append(f'<path d="{outline}" fill="{colour}"/>')
    return "".join(bands)


def check_well(state):
    edge, rim, shade, light, middle = CHECK_WELLS[state]
    inner = CHECK_SIDE - 4
    return (
        f'<rect width="{CHECK_SIDE}" height="{CHECK_SIDE}" fill="{edge}"/>'
        f'<rect x="1" y="1" width="{CHECK_SIDE - 2}" height="{CHECK_SIDE - 2}" fill="{rim}"/>'
        f'<g transform="translate(2 2)"><rect width="{inner}" height="{inner}" fill="{middle}"/>'
        f"{bevel_bands(light, inner, False)}{bevel_bands(shade, inner, True)}</g>"
    )


def check_mark(state):
    return (
        f'<path d="M4.2 9.6 6.9 14.6 14 2.6" fill="none" stroke="{CHECK_INK[state]}" stroke-width="2.6" '
        'stroke-linejoin="miter"/>'
    )


def mixed_mark(state):
    if state:
        return '<rect x="4" y="4" width="12" height="12" fill="#c4c4c4"/>'
    return (
        '<defs><linearGradient id="fill" x2="1" y2="1"><stop stop-color="#30acd9"/>'
        '<stop offset="1" stop-color="#1c668d"/></linearGradient>'
        '<linearGradient id="rim" x2="1" y2="1"><stop stop-color="#82cbe7"/>'
        '<stop offset="1" stop-color="#1d5a8a"/></linearGradient>'
        '<linearGradient id="edge" x2="1" y2="1"><stop stop-color="#2a628e"/>'
        '<stop offset="1" stop-color="#193a55"/></linearGradient></defs>'
        '<rect x="2" y="2" width="16" height="16" fill="url(#edge)"/>'
        '<rect x="3" y="3" width="14" height="14" fill="url(#rim)"/>'
        '<rect x="4" y="4" width="13" height="13" fill="url(#fill)"/>'
    )


INDICATORS = Path(__file__).resolve().parents[1] / "aero/gtk/Chicago95Aero/gtk-4.0/indicators"
RADIO_SIDE = 19
RADIO_STATES = {
    "": "normal",
    ":hover": "hover",
    ":active": "pressed",
    ":disabled": "disabled",
}


def radio_face(name):
    """The theme's radio button, its 12-unit circle fitted to the 19 device pixels of the Windows one."""
    source = (INDICATORS / f"{name}.svg").read_text()
    artwork = source[source.index(">") + 1 : source.rindex("</svg>")]
    half = RADIO_SIDE / 2
    fitted = f'<g transform="translate({half} {half}) scale({half / 6:.6g}) translate(-6 -7)">{artwork}</g>'
    return svg_image(RADIO_SIDE, RADIO_SIDE, fitted)


def indicator_css():
    """The check box is 20 device pixels from its node's corner, the radio button 19 from one pixel below."""
    side, round_side = device(CHECK_SIDE), device(RADIO_SIDE)
    marks = {"": lambda state: "", ":checked": check_mark, ":indeterminate": mixed_mark}
    rules = [
        rule(
            "checkbutton > check, checkbutton > check:checked, checkbutton > check:indeterminate",
            {**BARE, "min-width": "14px", "min-height": "14px", "-gtk-icon-source": "none", "filter": "none"},
        ),
        rule(
            "checkbutton > radio, checkbutton > radio:checked",
            {**BARE, "min-width": "13px", "min-height": "14px", "-gtk-icon-source": "none"},
        ),
    ]
    for state in CHECK_WELLS:
        for mark, draw in marks.items():
            face = svg_image(CHECK_SIDE, CHECK_SIDE, check_well(state) + draw(state))
            rules.append(
                rule(
                    f"checkbutton{state} > check{mark}",
                    {"background": f"{face} 0 0 / {side} {side} no-repeat"},
                )
            )
    for state, name in RADIO_STATES.items():
        for mark, prefix in (("", "radio-"), (":checked", "radio-checked-")):
            rules.append(
                rule(
                    f"checkbutton{state} > radio{mark}",
                    {"background": f"{radio_face(prefix + name)} 0 {device(1)} / {round_side} {round_side} no-repeat"},
                )
            )
    return "".join(rules)


SPIN = "box.chicago95-stacked-spin"
SPIN_BUTTON = f"{SPIN} > box > button"
SPIN_STATES = {
    # edge, rim top and bottom, rim sides, face, arrow from its base to its tip
    "": (
        "#abadb3",
        ("#fcfcfc", "#f3f3f3"),
        "#f9f9f9",
        glossy("#f2f2f2", "#ebebeb", "#d8d8d8", "#d1d1d1", shift=0),
        ("#758bdd", "#48506c"),
    ),
    ":hover": (
        "#3c7fb1",
        ("#fafdfe", "#e8f5fc"),
        "#f3fafd",
        glossy("#eaf6fd", "#d9f0fc", "#bee6fd", "#a7d9f5", shift=0),
        ("#758bdd", "#48506c"),
    ),
    ":active": (
        "#2c628b",
        ("#9eb0ba", "#68b3db"),
        "#8fb5cb",
        glossy("#e5f4fc", "#c4e5f6", "#98d1ef", "#6db6dd", shift=0),
        ("#758bdd", "#48506c"),
    ),
    ":disabled": ("#bfbfbf", ("#eeeeee",) * 2, "#eeeeee", solid("#eeeeee"), ("#c3c3c5", "#7c7e84")),
}
SPIN_ARROW = (9, 5)


def spin_arrow(inks, up):
    width, depth = SPIN_ARROW
    base, tip = inks
    first, last = (tip, base) if up else (base, tip)
    paint = (
        f'<defs><linearGradient id="ink" x2="0" y2="1"><stop stop-color="{first}"/>'
        f'<stop offset="1" stop-color="{last}"/></linearGradient></defs>'
    )
    return svg_image(width, depth, paint + crisp_triangle(width, depth, "url(#ink)", up=up))


def spin_button(state, up):
    """Half of the up-down control: a bordered face one pixel inside the field's own white rim.

    The upper button leaves the field's top edge and rim above it, the lower one the rim and edge below.
    """
    edge, (rim_top, rim_bottom), rim_side, face, inks = SPIN_STATES[state]
    width, depth = SPIN_ARROW
    top, bottom = (2, 0) if up else (0, 2)
    tall = top + bottom
    layers = [
        (
            spin_arrow(inks, up),
            f"calc(50% - {ACROSS} / 2 - {device(0.5)}) {device(top + (5 if up else 5))}",
            f"{device(width)} {device(depth)}",
        ),
        (solid(rim_top), f"{device(2)} {device(top + 1)}", f"{span('x', 5)} {device(1)}"),
        (solid(rim_bottom), f"{device(2)} {far('y', bottom + 1)}", f"{span('x', 5)} {device(1)}"),
        (solid(rim_side), f"{device(2)} {device(top + 1)}", f"{device(1)} {span('y', tall + 2)}"),
        (solid(rim_side), f"{far('x', 3)} {device(top + 1)}", f"{device(1)} {span('y', tall + 2)}"),
        (face, f"{device(2)} {device(top + 1)}", f"{span('x', 5)} {span('y', tall + 2)}"),
        (solid(edge), f"{device(1)} {device(top)}", f"{span('x', 3)} {span('y', tall)}"),
        (solid("#ffffff"), f"0 {device(1 if up else 0)}", f"{span('x', 1)} {span('y', 1)}"),
        (solid("#abadb3"), "0 0", f"{span('x')} {span('y')}"),
    ]
    return layers_css(layers)


def spin_css():
    rules = [
        rule(SPIN, {**BARE, **edit_frame(EDIT_EDGES[""], "#ffffff")}),
        rule(f"{SPIN}:disabled", {**BARE, **edit_frame(EDIT_EDGES[":disabled"], "#f0f0f0")}),
        rule(
            f"{SPIN} > spinbutton:not(.vertical)",
            {**BARE, "background": "none", "min-width": "0", "min-height": "0", "padding": "0", "margin": "0"},
        ),
        rule(
            f"{SPIN} > spinbutton:not(.vertical) > button",
            {
                **BARE,
                "background": "none",
                "-gtk-icon-source": "none",
                "min-width": "0",
                "min-height": "0",
                "padding": "0",
                "margin": "0",
            },
        ),
        rule(
            f"{SPIN} > spinbutton:not(.vertical) > button > image",
            {"-gtk-icon-size": "0", "min-width": "0", "min-height": "0", "opacity": "0"},
        ),
        rule(f"{SPIN} > spinbutton:not(.vertical) > text", FIELD_TEXT),
        rule(
            f"{SPIN_BUTTON}, {SPIN_BUTTON}:hover, {SPIN_BUTTON}:active, {SPIN_BUTTON}:disabled",
            {**BARE, "min-width": "18px", "min-height": "0", "padding": "0", "margin": "0"},
        ),
    ]
    for state in SPIN_STATES:
        for name, up in (("up", True), ("down", False)):
            rules.append(rule(f"{SPIN_BUTTON}.{name}{state}", spin_button(state, up)))
    return "".join(rules)


def square_frame(edge, fill):
    """A one-pixel square edge around a fill."""
    return layers_css(
        [
            (solid(fill), f"{device(1)} {device(1)}", f"{span('x', 2)} {span('y', 2)}"),
            (solid(edge), "0 0", f"{span('x')} {span('y')}"),
        ]
    )


def list_css():
    # Two device pixels of padding on both sides are no whole number of logical pixels: the row holds the last one.
    selected = layers_css([(solid("#3399ff"), "0 0", f"{span('x', 1)} {span('y')}")])
    return (
        rule(
            "list",
            {
                **BARE,
                "padding": "1px",
                **square_frame("#828790", "#ffffff"),
            },
        )
        # The row's painted box starts a third of a logical pixel before its rounded padding: two device pixels in.
        + rule("list > row", {**BARE, "min-height": "0", "padding": f"{device(1)} 0 0 {device(1)}"})
        + rule("list > row:selected", {**selected, "color": "#ffffff"})
        + rule("textview.view", {**BARE, "padding": f"0 {device(3)}", **edit_frame(EDIT_EDGES[""], "#ffffff")})
    )


GROUP_EDGE, GROUP_LIGHT, GROUP_CORNER = "#d5dfe5", "#ffffff", "#fcfcfc"
GROUP_TOP = 10


def group_frame(top):
    """The group box's etched line, top device pixels down, where the caption crosses it."""
    dot = f"{device(1)} {device(1)}"
    level = f"{span('x', 4)} {device(1)}"
    upright = f"{device(1)} {span('y', top + 5)}"
    layers = [
        (solid(GROUP_EDGE), f"{device(2)} {device(top)}", level),
        (solid(GROUP_LIGHT), f"{device(2)} {device(top + 1)}", level),
        (solid(GROUP_EDGE), f"{device(2)} {far('y', 1)}", level),
        (solid(GROUP_LIGHT), f"{device(2)} {far('y')}", level),
        (solid(GROUP_EDGE), f"0 {device(top + 2)}", upright),
        (solid(GROUP_LIGHT), f"{device(1)} {device(top + 2)}", upright),
        (solid(GROUP_LIGHT), f"{far('x', 1)} {device(top + 2)}", upright),
        (solid(GROUP_EDGE), f"{far('x')} {device(top + 2)}", upright),
        (solid(GROUP_EDGE), f"{device(1)} {device(top + 1)}", dot),
        (solid(GROUP_EDGE), f"{far('x', 1)} {device(top + 1)}", dot),
        (solid(GROUP_EDGE), f"{device(1)} {far('y', 2)}", dot),
        (solid(GROUP_EDGE), f"{far('x', 1)} {far('y', 2)}", dot),
        (solid(GROUP_CORNER), f"0 {far('y', 2)}", dot),
        (solid(GROUP_CORNER), f"{device(1)} {far('y', 1)}", dot),
        (solid(GROUP_CORNER), f"{far('x')} {far('y', 2)}", dot),
        (solid(GROUP_CORNER), f"{far('x', 1)} {far('y', 1)}", dot),
    ]
    return layers_css(layers)


def group_css():
    return rule("frame", {**BARE, **group_frame(GROUP_TOP)}) + rule(
        "frame > label",
        {"margin": f"-2px 0 0 {device(7)}", "padding": f"0 {device(3)}", "background-color": "#f0f0f0"},
    )


def stacked(extra, box):
    """Background properties with extra (image, position, size) layers over a box's own."""
    over = layers_css(extra)
    return {
        **box,
        **{
            name: f"{over[name]}, {box[name]}"
            for name in ("background-image", "background-position", "background-size")
        },
    }


def through_centres(colours, direction):
    """A gradient that gives each device pixel of its layer the colour measured for it."""
    stops = ", ".join(f"{colour} {device(index + 0.5)}" for index, colour in enumerate(colours))
    return f"linear-gradient(to {direction}, {stops})"


def glazed(near, middle, far_side, inset, *, level=True, lines=(2, 1)):
    """Aero's glaze: caps of a fixed depth at both sides of a surface, around a flat middle.

    near and far_side hold the colour of each device pixel from the side inward: the first lines of each are
    the bevel's own one-pixel lines, the others a gradient. Level surfaces are glazed from the top, upright ones
    from the left. The layers leave inset device pixels around them.
    """
    across = 2 * inset
    layers = []
    for colours, count, from_far in ((near, lines[0], False), (far_side, lines[1], True)):
        for depth, colour in enumerate(colours[:count]):
            layers.append((solid(colour), depth, 1, from_far))
        layers.append(
            (through_centres(colours[count:], _toward(level, from_far)), count, len(colours) - count, from_far)
        )
    placed = []
    for image, depth, extent, from_far in layers:
        if level:
            y = far("y", inset + depth) if from_far else device(inset + depth)
            placed.append((image, f"{device(inset)} {y}", f"{span('x', across)} {device(extent)}"))
        else:
            x = far("x", inset + depth) if from_far else device(inset + depth)
            placed.append((image, f"{x} {device(inset)}", f"{device(extent)} {span('y', across)}"))
    placed.append((solid(middle), f"{device(inset)} {device(inset)}", f"{span('x', across)} {span('y', across)}"))
    return placed


def _toward(level, from_far):
    return {(True, False): "bottom", (True, True): "top", (False, False): "right", (False, True): "left"}[
        level, from_far
    ]


PROGRESS_TROUGH = (
    ("#f3f3f3", "#fcfcfc", "#efefef", "#e5e5e5", "#dddddd", "#dadada"),
    "#c9c9c9",
    ("#eaeaea", "#d5d5d5", "#d1d1d1", "#cdcdcd", "#cbcbcb"),
)
PROGRESS_FILL = (
    ("#cdffcd", "#cdffcd", "#c5fac9", "#adf4b8", "#a2efaf", "#9ceeac"),
    "#00d328",
    ("#1ce233", "#10de2e", "#0ada2c", "#05d62a", "#01d429"),
)


def progress_css():
    """The horizontal bar: a one-pixel frame, the glazed trough inside it, and the fill one pixel in."""
    from aero_progress import FILL_EDGE, FILL_SHADE, FRAME, TROUGH_EDGE, TROUGH_SHADE, css_gradient, shade_css

    def ends(shade, edge, inset):
        reach, opacity = shade
        cap, column = f"{device(reach)} {span('y', 2 * inset)}", f"{device(1)} {span('y', 2 * inset)}"
        near, top = device(inset), device(inset)
        return [
            (css_gradient(edge, "bottom"), f"{near} {top}", column),
            (css_gradient(edge, "bottom"), f"{far('x', inset)} {top}", column),
            (shade_css(opacity, "right"), f"{near} {top}", cap),
            (shade_css(opacity, "left"), f"{far('x', inset)} {top}", cap),
        ]

    frame = ((FRAME[0][1], FRAME[1][1]),)
    surface = [*ends(TROUGH_SHADE, TROUGH_EDGE, 1), *glazed(*PROGRESS_TROUGH, 1)[:-1]]
    trough = stacked(surface, ringed_box(frame, solid(PROGRESS_TROUGH[1]), 2))
    fill = layers_css([*ends(FILL_SHADE, FILL_EDGE, 0), *glazed(*PROGRESS_FILL, 0)])
    bar = "progressbar.horizontal > trough"
    return (
        rule(bar, {**BARE, "padding": "1px", "min-height": "16px", **trough})
        + rule(f"{bar} > progress", {**BARE, "margin": "0", "min-height": "16px", **fill})
        + rule(f"{bar}.full > progress:not(.pulse)", {"margin": "0"})
    )


SCROLL_TRACKS = {
    "horizontal": (("#f8f8f8", "#e1e1e1", "#e5e5e5", "#eaeaea"), "#ededed", ("#e9e9e9", "#f0f0f0", "#efefef")),
    "vertical": (("#f8f8f8", "#e3e3e3", "#e7e7e7", "#ededed", "#efefef"), "#f0f0f0", ("#eaeaea", "#f2f2f2", "#f1f1f1")),
}
SCROLL_THUMB = (
    (("#949494", "#9e9e9e"), ("#f3f3f3", "#cdcdd0")),
    ((0.024, "#f3f3f3"), (0.214, "#eaeaeb"), (0.238, "#dadadc"), (0.738, "#dadadc"), (0.976, "#bebec1")),
)
SCROLL_ARROWS = {
    "left": "5,9.5 11,4 11,15",
    "right": "13,9.5 7,4 7,15",
    "up": "10.5,5 5,11 16,11",
    "down": "10.5,13 5,7 16,7",
}
GRIP = (14, 12)


def scroll_arrow(direction, disabled):
    first, last = ("#9a9a9a", "#c8c8c8") if disabled else ("#1e1e1e", "#bbbbbb")
    ink = (
        f'<defs><linearGradient id="ink" x2="1" y2="1"><stop stop-color="{first}"/>'
        f'<stop offset="1" stop-color="{last}"/></linearGradient></defs>'
    )
    return svg_image(19, 19, f'{ink}<polygon points="{SCROLL_ARROWS[direction]}" fill="url(#ink)"/>')


def grip(horizontal):
    width, depth = GRIP
    turn = "" if horizontal else ' transform="matrix(0 1 1 0 0 0)"'
    bars = "".join(
        f'<rect x="{start}" width="4" height="{depth - 1}" fill="url(#bar)"/>'
        f'<rect x="{start + 4}" width="1" height="{depth}" fill="#eae9e9" fill-opacity="0.8"/>'
        for start in (0, 5, 10)
    )
    ink = (
        '<defs><linearGradient id="bar" x2="0.6" y2="1"><stop stop-color="#2e2e2e"/>'
        '<stop offset="0.3" stop-color="#8a8989"/><stop offset="1" stop-color="#bfbebe"/></linearGradient></defs>'
    )
    size = (width, depth) if horizontal else (depth, width)
    return svg_image(*size, f"{ink}<g{turn}>{bars}</g>")


def scrollbar_css():
    """The bar fills its box; the thumb keeps one device pixel of track on both of its long sides."""
    from aero_progress import css_gradient

    rings, face = SCROLL_THUMB
    rules = [rule("scrollbar", {**BARE, "padding": "0", "margin": "0", "background": "none"})]
    for axis, directions, across in (
        ("horizontal", ("left", "right"), "bottom"),
        ("vertical", ("up", "down"), "right"),
    ):
        level = axis == "horizontal"
        arrow = f"{device(19)} {device(19)}"
        middle_x, middle_y = f"calc(50% - {ACROSS} / 2)", f"calc(50% - {DOWN} / 2)"
        first = f"{device(4)} {middle_y}" if level else f"{middle_x} {device(6)}"
        second = f"{far('x', 4)} {middle_y}" if level else f"{middle_x} {far('y', 6)}"
        # The horizontal bar's arrow buttons are a shade darker than its track, between the bevel's lines.
        zone = f"{device(27)} {span('y', 3)}"
        shade = solid("rgba(0, 0, 0, 0.0125)")
        button_zones = [(shade, f"0 {device(1)}", zone), (shade, f"{far('x')} {device(1)}", zone)] if level else []
        for state, disabled in (("", False), (":disabled", True)):
            rules.append(
                rule(
                    f"scrollbar.{axis}{state} > range > trough",
                    {
                        **BARE,
                        "padding": "0 18px" if level else "18px 0",
                        **layers_css(
                            [
                                (scroll_arrow(directions[0], disabled), first, arrow),
                                (scroll_arrow(directions[1], disabled), second, arrow),
                                *button_zones,
                                *glazed(*SCROLL_TRACKS[axis], 0, level=level),
                            ]
                        ),
                    },
                )
            )
        thumb = ringed_box(rings, css_gradient(face, across), 2)
        width, depth = GRIP if level else GRIP[::-1]
        mark = [
            (
                grip(level),
                f"calc(50% - {ACROSS} / 2 - {device(0.5)}) calc(50% - {DOWN} / 2 - {device(0.5)})",
                f"{device(width)} {device(depth)}",
            )
        ]
        size = {"min-height": "17px", "min-width": "15px", "margin": "1px 0 0"}
        if not level:
            size = {"min-width": "17px", "min-height": "15px", "margin": "0 0 0 1px"}
        rules.append(rule(f"scrollbar.{axis} slider", {**BARE, **size, **stacked(mark, thumb)}))
    return "".join(rules)


SLIDER_BODY, SLIDER_TIP, SLIDER_WIDTH = 20, 27, 14


def pointer(inset):
    """The trackbar thumb's outline, inset on every side: round shoulders above, a point below."""
    near, wide = inset, SLIDER_WIDTH - inset
    turn = max(2 - inset, 0)
    shoulder, tip = SLIDER_BODY - 0.41 * inset, SLIDER_TIP - 1.41 * inset
    arc = f"A{turn:g} {turn:g} 0 0 1" if turn else "L"
    return (
        f"M{near} {near + turn:g}{arc} {near + turn:g} {near}H{wide - turn:g}{arc} {wide} {near + turn:g}"
        f"V{shoulder:g}L{SLIDER_WIDTH / 2:g} {tip:g}L{near} {shoulder:g}z"
    )


def slider_thumb(horizontal):
    paint = (
        '<defs><linearGradient id="rim" x2="0" y2="1"><stop stop-color="#fcfcfc"/>'
        '<stop offset="1" stop-color="#f3f3f3"/></linearGradient>'
        '<linearGradient id="face" x2="0" y2="1"><stop offset="0.08" stop-color="#f2f2f2"/>'
        '<stop offset="0.33" stop-color="#ebebeb"/><stop offset="0.33" stop-color="#dbdbdb"/>'
        '<stop offset="0.62" stop-color="#dbdbdb"/><stop offset="0.85" stop-color="#d4d4d4"/>'
        '<stop offset="1" stop-color="#d7d7d7"/></linearGradient></defs>'
    )
    shapes = (
        f'<path d="{pointer(0)}" transform="translate(1 0.5)" fill="#000000" fill-opacity="0.2"/>'
        f'<path d="{pointer(0)}" fill="#707070"/><path d="{pointer(1)}" fill="url(#rim)"/>'
        f'<path d="{pointer(2)}" fill="url(#face)"/>'
    )
    size = (SLIDER_WIDTH + 1, SLIDER_TIP + 1)
    if horizontal:
        return svg_image(*size, paint + shapes)
    return svg_image(*size[::-1], f'{paint}<g transform="matrix(0 1 1 0 0 0)">{shapes}</g>')


def slider_css():
    """The trackbar: a sunken six-pixel groove eleven device pixels inside both ends, and the pointer over it."""
    edge, fill, light = "#b0b0b0", "#e7eaea", "#fcfcfc"
    hidden = {**BARE, "background": "none", "min-width": "0", "min-height": "0", "margin": "0"}
    rules = [rule("scale > trough > highlight, scale > trough > fill", hidden)]
    for axis in ("horizontal", "vertical"):
        level = axis == "horizontal"
        # The scale's and the trough's own paddings leave the thumb the travel of the Windows one.
        lead, tail = (4, 11) if level else (2, 11)
        if level:
            groove = [
                (solid(fill), f"{device(lead + 1)} {device(1)}", f"{span('x', lead + tail + 2)} {device(4)}"),
                (solid(edge), f"{device(lead)} 0", f"{span('x', lead + tail)} {device(5)}"),
                (solid(light), f"{device(lead)} 0", f"{span('x', lead + tail)} {device(6)}"),
            ]
            box = {"padding": "0 0 8px 5px"}
            trough = {"padding": "0 1px", "min-height": "4px", "min-width": "0"}
            thumb = {
                "min-width": "10px",
                "min-height": "19px",
                "margin": "-7px 0 -8px",
                "background": f"{slider_thumb(True)} 0 {device(1)} / {device(15)} {device(28)} no-repeat",
            }
        else:
            groove = [
                (solid(fill), f"{device(1)} {device(lead + 1)}", f"{device(4)} {span('y', lead + tail + 2)}"),
                (solid(edge), f"0 {device(lead)}", f"{device(5)} {span('y', lead + tail)}"),
                (solid(light), f"0 {device(lead)}", f"{device(6)} {span('y', lead + tail)}"),
            ]
            box = {"padding": "6px 10px 0 0"}
            trough = {"padding": "1px 0", "min-width": "4px", "min-height": "0"}
            thumb = {
                "min-width": "19px",
                "min-height": "10px",
                "margin": "0 -9px 0 -6px",
                "background": f"{slider_thumb(False)} 0 0 / {device(28)} {device(15)} no-repeat",
            }
        rules += [
            rule(f"scale.{axis}", {"margin": "0", **box}),
            rule(f"scale.{axis} > trough", {**BARE, "margin": "0", **trough, **layers_css(groove)}),
            rule(f"scale.{axis} > trough > slider", {**BARE, "padding": "0", **thumb}),
        ]
    return "".join(rules)


TAB_EDGE = "#898c95"
TAB_STRIP = 27


def notebook_css():
    """The pane starts under a 27-pixel strip of tabs and leaves the control's last two columns and last row
    white; the selected tab reaches one pixel into the pane, over its top edge."""
    strip = device(TAB_STRIP)
    pane = [
        (solid(TAB_EDGE), f"0 {strip}", f"{span('x', 2)} {device(1)}"),
        (solid(TAB_EDGE), f"0 {far('y', 1)}", f"{span('x', 2)} {device(1)}"),
        (solid(TAB_EDGE), f"0 {strip}", f"{device(1)} {span('y', TAB_STRIP + 1)}"),
        (solid(TAB_EDGE), f"{far('x', 2)} {strip}", f"{device(1)} {span('y', TAB_STRIP + 1)}"),
        (solid("#ffffff"), f"0 {strip}", f"{span('x')} {span('y', TAB_STRIP)}"),
    ]
    tab = "notebook > header.top > tabs > tab"
    resting = [
        (solid(TAB_EDGE), f"0 {device(2)}", f"{span('x')} {device(1)}"),
        (solid(TAB_EDGE), f"0 {device(2)}", f"{device(1)} {span('y', 2)}"),
        (solid(TAB_EDGE), f"{far('x')} {device(2)}", f"{device(1)} {span('y', 2)}"),
        (solid("#fcfcfc"), f"{device(1)} {device(3)}", f"{span('x', 2)} {device(1)}"),
        (solid("#fbfbfb"), f"{device(1)} {device(3)}", f"{device(1)} {span('y', 3)}"),
        (solid("#fbfbfb"), f"{far('x', 1)} {device(3)}", f"{device(1)} {span('y', 3)}"),
        (
            glossy("#f2f2f2", "#ebebeb", "#dddddd", "#cfcfcf", shift=0),
            f"{device(2)} {device(4)}",
            f"{span('x', 4)} {span('y', 4)}",
        ),
    ]
    selected = [
        (solid(TAB_EDGE), "0 0", f"{span('x')} {device(1)}"),
        (solid(TAB_EDGE), "0 0", f"{device(1)} {span('y')}"),
        (solid(TAB_EDGE), f"{far('x')} 0", f"{device(1)} {span('y')}"),
        (solid("#ffffff"), f"{device(1)} {device(1)}", f"{span('x', 2)} {span('y', 1)}"),
    ]
    plain = {**BARE, "margin": "0", "min-height": "0", "color": "#000000"}
    return (
        rule("notebook", {**BARE, **layers_css(pane)})
        + rule(
            "notebook > header.top", {**BARE, "background": "none", "margin": "0", "padding": "0", "min-height": "0"}
        )
        + rule("notebook > header.top > tabs", {"margin": "0", "padding": "0"})
        + rule("notebook > stack", {"background": "none"})
        + rule(tab, {**plain, "padding": "1px 3px", **layers_css(resting)})
        + rule(
            f"{tab}:checked",
            {**plain, "padding": "0 6px 2px", "margin-bottom": "-1px", **layers_css(selected)},
        )
        + rule(f"{tab} + tab", {"margin-left": f"-{device(1)}"})
    )


def aero_gtk4_controls_css():
    return "".join(
        section()
        for section in (
            button_css,
            entry_css,
            text_css,
            combo_css,
            indicator_css,
            spin_css,
            list_css,
            group_css,
            progress_css,
            scrollbar_css,
            slider_css,
            notebook_css,
        )
    )
