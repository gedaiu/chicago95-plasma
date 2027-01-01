"""Windows 7 controls for GTK 3 and GTK 4 at 96 DPI, measured on the VM's widget gallery."""

import re
from base64 import b64decode, b64encode
from hashlib import sha256
from pathlib import Path

import aero_originals as originals
from aero_gtk4 import (
    BARE,
    DEFAULT_BUTTON,
    EDIT_EDGES,
    PROGRESS_FILL,
    PROGRESS_TROUGH,
    PUSH_BUTTON,
    SCROLL_TRACKS,
    SPIN,
    STANDARD,
    TAB_EDGE,
    at_double_density,
    button_states,
    crisp_triangle,
    edit_frame,
    far,
    glazed,
    glossy,
    group_frame,
    layers_css,
    on_grid,
    ringed_box,
    rule,
    solid,
    span,
    square_frame,
    stacked,
    svg_image,
)
from aero_gtk4 import COMBO as COMBO_GTK4
from aero_originals import at_100_percent
from aero_progress import css_gradient

EMBEDDED = re.compile(r'url\("data:image/(svg\+xml|png);base64,([^"]+)"\)')
# Starting only after a break keeps the search from crawling through each embedded picture.
SELECTORS = re.compile(r"(?<![^{};])([^{};]+)\{")

INK, DISABLED_INK = "#000000", "#838383"
FIELD = {"min-height": "0", "min-width": "0"}

with on_grid(STANDARD):
    BUTTON_STATES = {
        **button_states(hold=1),
        DEFAULT_BUTTON: (
            (("#3c7fb1",) * 2, ("#30d4ff", "#25cffb"), ("#98e7fd", "#76d6f5")),
            glossy("#ebf6fc", "#e5f3fb", "#cbe8f8", "#b8ddf2"),
        ),
    }
PRESSED = ":active, {}:checked"
# The bitmap each state has among its control's.
ORIGINAL_STATES = {"": 0, ":hover": 1, PRESSED: 2, ":active": 2, ":disabled": 3}


def pressed_sides():
    """The held button's shadow follows its glaze down both sides."""
    side = glossy("#aabcc7", "#9abacb", "#78aac5", "#5592b5", shift=1)
    return [(side, x, f"1px {span('y', 6)}") for x in ("2px 3px", f"{far('x', 2)} 3px")]


def button_box(state, height=None):
    rings, face = BUTTON_STATES[state]
    box = ringed_box(rings, face, 3.25 if state == DEFAULT_BUTTON else 2.75, inset=1)
    if state == DEFAULT_BUTTON:
        return at_100_percent(originals.pulsing_box(originals.STILL_STEP, height), box)
    drawing = stacked(pressed_sides(), box) if state == PRESSED else box
    return at_100_percent(originals.box("button", ORIGINAL_STATES[state], height), drawing)


def resting_default_box():
    """The default button between two pulses; its own state in the sheet is the pulse's height."""
    rings, face = button_states(hold=1)[DEFAULT_BUTTON]
    return at_100_percent(originals.box("button", 4), ringed_box(rings, face, 3.25, inset=1))


def button_css(gtk3):
    height = None if gtk3 else 24
    rules = [
        rule(PUSH_BUTTON + state.format(PUSH_BUTTON), {**BARE, "text-shadow": "none", **button_box(state, height)})
        for state in BUTTON_STATES
    ]
    return "".join(rules) + (
        rule(PUSH_BUTTON, {**FIELD, "color": INK, "padding": "1px 3px 2px"})
        + rule(f"{PUSH_BUTTON}:disabled", {"color": DISABLED_INK})
    )


def field_box(state, fill):
    """A text field's edge, white rim and fill."""
    index = 2 if state == ":focus-within" else ORIGINAL_STATES[state]
    return at_100_percent(originals.field(index, fill), edit_frame(EDIT_EDGES[state], fill))


def entry_css(gtk3):
    """GTK 3 gives a focused entry no focus-within state and highlights its text in Adwaita's blue."""
    rules = [
        rule(
            f"entry{state.replace('-within', '') if gtk3 else state}",
            {**BARE, **field_box(state, "#f0f0f0" if state == ":disabled" else "#ffffff")},
        )
        for state in EDIT_EDGES
    ]
    rules.append(rule("entry.chicago95-read-only:not(:disabled)", {**BARE, **field_box("", "#f0f0f0")}))
    rules.append(rule("entry", {**FIELD, "color": INK, "padding": "2px 3px 5px"}))
    rules.append(rule("entry:disabled", {"color": "#6d6d6d"}))
    if gtk3:
        rules.append(rule("entry selection", {"background-color": "#3399ff", "color": "#ffffff"}))
    return "".join(rules)


RESTING = ":not(:hover):not(:active):not(:checked):not(:disabled)"
with on_grid(STANDARD):
    COMBO_FACES = button_states(lift=0.5, hold=1)
COMBO_STATES = {
    RESTING: (COMBO_FACES[""], INK),
    ":hover": (COMBO_FACES[":hover"], INK),
    PRESSED: (COMBO_FACES[PRESSED], INK),
    ":disabled": (COMBO_FACES[":disabled"], "#afafaf"),
}
COMBO_GTK3 = "combobox > box > button.combo:only-child"


def combo_box(state, drop=0):
    (rings, face), ink = COMBO_STATES[state]
    arrow = (svg_image(7, 4, crisp_triangle(7, 4, ink)), f"{far('x', 5)} calc(50% + {0.5 + drop:g}px)", "7px 4px")
    original = originals.box("list", {RESTING: 0, **ORIGINAL_STATES}[state])
    return stacked([arrow], at_100_percent(original, ringed_box(rings, face, 2.75)))


def combo_css(gtk3):
    combo = COMBO_GTK3 if gtk3 else COMBO_GTK4
    rules = [rule(combo + state.format(combo), {**BARE, **combo_box(state)}) for state in COMBO_STATES]
    rules.append(rule(combo, {**FIELD, "padding": "6px 14px 6px 2px" if gtk3 else "3px 14px 2px 3px", "color": INK}))
    rules.append(rule(f"{combo}:disabled", {"color": DISABLED_INK}))
    arrow = {"background": "none", "-gtk-icon-source": "none", "min-width": "0", "min-height": "0"}
    # The 144 DPI sheet and the shared one both style this node by its disabled state too.
    owner = "combobox" if gtk3 else "dropdown"
    rules.append(rule(f"{combo} > box > arrow, {owner}:disabled > {combo.split(' > ', 1)[1]} > box > arrow", arrow))
    return "".join(rules)


CHECK_SIDE = 13
# Along the light's direction: the well's one-pixel rim, then its face.
CHECK_WELLS = {
    "": (
        "#8e8f8f",
        "#f4f4f4",
        ("#aeb3b9", "#afb4ba", "#c0c1c3", "#dddede", "#edeeee"),
        ("#caced4", "#ced2d7", "#e6e6e6", "#f2f2f2", "#f7f7f7"),
    ),
    ":hover": (
        "#5586a3",
        "#f4f4f4",
        ("#79c6f9", "#86cbfa", "#a5d8fb", "#c6e8fd", "#dcf2fe"),
        ("#b1dffd", "#bce4fd", "#d5effe", "#e5f5ff", "#effaff"),
    ),
    ":active": (
        "#2c628b",
        "#f4f4f4",
        ("#5eb6f7", "#6cbdf8", "#8fccf9", "#b4defb", "#cfebfd"),
        ("#9dd5fc", "#abdbfc", "#c6e8fd", "#d8effe", "#e0f4fe"),
    ),
    ":disabled": ("#b1b1b1", None, ("#efefef", "#f2f2f2", "#f7f7f7", "#fafafa", "#fbfbfb"), None),
}
CHECK_INK = {":disabled": ("#bebebe", 1.02, 1.56)}
CHECK_TICK = "M4.16 7.5 6.12 9.9 9.34 3.18"


def lit(name, colours, near, extent):
    """A gradient crossing a square from its top left at the 60 degrees the Aero wells are lit from."""
    reach = extent * (0.5 + 0.75**0.5) - 0.7
    x, y = near + 0.34, near + 0.59
    stops = "".join(
        f'<stop offset="{index / (len(colours) - 1):g}" stop-color="{colour}"/>' for index, colour in enumerate(colours)
    )
    return (
        f'<linearGradient id="{name}" gradientUnits="userSpaceOnUse" x1="{x:g}" y1="{y:g}" '
        f'x2="{x + reach / 2:.4g}" y2="{y + reach * 0.75**0.5:.4g}">{stops}</linearGradient>'
    )


def square(inset, fill, end=CHECK_SIDE):
    return f'<rect x="{inset}" y="{inset}" width="{end - 2 * inset}" height="{end - 2 * inset}" fill="{fill}"/>'


def check_well(state):
    edge, rim, shade, face = CHECK_WELLS[state]
    if rim is None:
        return f"<defs>{lit('shade', shade, 1, 11)}</defs>" + square(0, edge) + square(1, "url(#shade)")
    defs = f"<defs>{lit('shade', shade, 2, 9)}{lit('face', face, 3, 7)}</defs>"
    return defs + square(0, edge) + square(1, rim) + square(2, "url(#shade)") + square(3, "url(#face)")


def check_tick(state):
    ink, half, halo = CHECK_INK.get(state, ("#495e96", 0.99, 1.96))
    line = f'<path d="{CHECK_TICK}" fill="none" stroke-linecap="round" stroke-linejoin="round" '
    return (
        f'{line}stroke="#ffffff" stroke-opacity="0.62" stroke-width="{2 * halo:g}"/>'
        f'{line}stroke="{ink}" stroke-width="{2 * half:g}"/>'
    )


def check_mixed(state):
    if state == ":disabled":
        return square(4, "#c4c4c4")
    edge = ("#2a638f", "#285f89", "#24557b", "#1b405c", "#183852")
    rim = ("#80c9e5", "#6eb6d7", "#5799bf", "#3c729e", "#245789")
    core = ("#2fa8d6", "#2da1ce", "#2a93be", "#247fa8", "#1e688e")
    return (
        f"<defs>{lit('edge', edge, 2, 9)}{lit('rim', rim, 3, 7)}{lit('core', core, 4, 5)}</defs>"
        + square(2, "url(#edge)")
        + square(3, "url(#rim)")
        + square(4, "url(#core)")
    )


CHECK_MARKS = {"": lambda state: "", ":checked": check_tick, ":indeterminate": check_mixed}


def check_face(state, mark):
    return svg_image(CHECK_SIDE, CHECK_SIDE, check_well(state) + CHECK_MARKS[mark](state))


RADIO_CENTRE = (6, 7)
# The edge, the rim and its radius, the well and its radius: each disc covers the one before it.
RADIO_RINGS = {
    "": ("#888989", ("#f1f0f0", 5.13), (("#a5acb3", "#adb2b7", "#cbcecf", "#f3f4f6"), 3.94)),
    ":hover": ("#4c7f9e", ("#d9f5f8", 5.13), (("#70c2fa", "#6fc2f7", "#8ed4fc", "#e5f7ff"), 3.94)),
    ":active": ("#245980", ("#c3e9f5", 5.11), (("#49a7ed", "#49acf0", "#6bc4f8", "#dbf4ff"), 3.94)),
    ":disabled": ("#8d8d8d", ("#fdfdfd", 5.08), (("#d3d3d3", "#d5d5d5", "#e0e0e0", "#efefef"), 4.07)),
}
# The unmarked face: its radius and colours.
RADIO_FACES = {
    "": (3.06, ("#c6cbd1", "#e5e5e6", "#f9f8f8")),
    ":hover": (3.06, ("#acddfd", "#c2e9fd", "#ecf8fe")),
    ":active": (3.01, ("#8ecefe", "#a8defc", "#e3f6fd")),
    ":disabled": (2.95, ("#f3f3f3", "#f7f7f7", "#fbfbfb")),
}
# The mark: its dark ring and radius, then the ball's radius, light and colours outward from the light.
RADIO_BALLS = {
    "": (("#29475f", "#0d273b"), 3.41, 2.14, (4.32, 4.33, 4.88), ("#ffffff", "#ecffff", "#27a3cb", "#0676bf")),
    ":hover": (("#2a455d", "#0f2537"), 3.41, 2.13, (4.46, 4.68, 4.77), ("#ffffff", "#e3ffff", "#23c2f8", "#078ce4")),
    ":active": (("#253f51", "#162e44"), 3.45, 2.26, (4.6, 4.59, 4.16), ("#ffffff", "#9cdfff", "#1b648a", "#064e7d")),
    ":disabled": (("#959595",) * 2, 3.2, 2.27, (4.61, 4.9, 2.62), ("#ffffff", "#ffffff", "#dedede", "#b3b3b3")),
}


def colour_stops(colours, offsets):
    return "".join(
        f'<stop offset="{at:g}" stop-color="{colour}"/>' for at, colour in zip(offsets, colours, strict=True)
    )


def disc(radius, fill):
    x, y = RADIO_CENTRE
    return f'<circle cx="{x}" cy="{y}" r="{radius:g}" fill="{fill}"/>'


def lit_disc(name, radius, colours, offsets):
    """A disc lit from the same 60 degrees as the check box's well."""
    x, y = RADIO_CENTRE
    dx, dy = radius / 2, radius * 0.75**0.5
    return (
        f'<defs><linearGradient id="{name}" gradientUnits="userSpaceOnUse" x1="{x - dx:g}" y1="{y - dy:.4g}" '
        f'x2="{x + dx:g}" y2="{y + dy:.4g}">{colour_stops(colours, offsets)}</linearGradient></defs>'
        + disc(radius, f"url(#{name})")
    )


def radio_face(state, mark):
    edge, (rim, rim_radius), (well, well_radius) = RADIO_RINGS[state]
    drawing = disc(5.98, edge) + disc(rim_radius, rim) + lit_disc("well", well_radius, well, (0, 0.35, 0.7, 1))
    if mark != ":checked":
        return svg_image(CHECK_SIDE, CHECK_SIDE, drawing + lit_disc("face", *RADIO_FACES[state], (0.1, 0.5, 0.9)))
    ring, ring_radius, ball_radius, (x, y, reach), ball = RADIO_BALLS[state]
    light = (
        f'<defs><radialGradient id="ball" gradientUnits="userSpaceOnUse" cx="{x}" cy="{y}" r="{reach}">'
        f"{colour_stops(ball, (0, 0.3, 0.6, 1))}</radialGradient></defs>"
    )
    drawing += lit_disc("ring", ring_radius, ring, (0, 1)) + light + disc(ball_radius, "url(#ball)")
    return svg_image(CHECK_SIDE, CHECK_SIDE, drawing)


INDICATORS = Path(__file__).with_name("aero-indicators")
INDICATOR_STATES = {"": "normal", ":hover": "hover", ":active": "pressed", ":disabled": "disabled"}
INDICATOR_MARKS = {"": "off", ":checked": "on", ":indeterminate": "mixed"}


def indicator_bitmap(control, state, mark):
    """Windows 7's own picture of a check box or radio button at 96 DPI, as a PNG file's bytes."""
    return (INDICATORS / f"{control}-{INDICATOR_MARKS[mark]}-{INDICATOR_STATES[state]}.png").read_bytes()


def indicator_face(control, state, mark):
    """The bitmap where a CSS pixel is a device pixel; any other scale takes the drawing."""
    drawing = {"check": check_face, "radio": radio_face}[control](state, mark)
    bitmap = b64encode(indicator_bitmap(control, state, mark)).decode()
    return (
        f'-gtk-scaled(url("data:image/png;base64,{bitmap}"), {drawing}) 0 0 / {CHECK_SIDE}px {CHECK_SIDE}px no-repeat'
    )


def indicator_css(gtk3):
    side = f"{CHECK_SIDE}px"
    rules = [
        rule(
            "checkbutton > check, checkbutton > check:checked, checkbutton > check:indeterminate",
            {**BARE, "min-width": side, "min-height": side, "padding": "0", "margin": "0", "-gtk-icon-source": "none"},
        ),
        rule(
            "checkbutton > radio, checkbutton > radio:checked, radiobutton > radio, radiobutton > radio:checked",
            {**BARE, "min-width": side, "min-height": side, "padding": "0", "margin": "0", "-gtk-icon-source": "none"},
        ),
        rule("radiobutton", {"padding": "0"}),
        rule("checkbutton, checkbutton > label:not(:disabled)", {"color": INK}),
        rule("checkbutton", {"padding": "0"} if gtk3 else {"padding": "0", "border-spacing": "2px"}),
        rule("checkbutton > label", {"margin": "0", "padding": "0 0 0 2px" if gtk3 else "0"}),
    ]
    rules += [
        rule(
            f"checkbutton{state} > check{mark}",
            {
                "background": indicator_face("check", state, mark),
                "-gtk-icon-source": "none",
                # The 144 DPI sheet greys one shared drawing; this one has its own disabled artwork.
                **({"filter": "none"} if state == ":disabled" and not gtk3 else {}),
            },
        )
        for state in CHECK_WELLS
        for mark in CHECK_MARKS
    ]
    rules += [
        rule(
            ", ".join(f"{owner}{state} > radio{mark}" for owner in ("checkbutton", "radiobutton")),
            {
                "background": indicator_face("radio", state, mark),
                "-gtk-icon-source": "none",
            },
        )
        for state in RADIO_RINGS
        for mark in ("", ":checked")
    ]
    return "".join(rules)


SPIN_BUTTON = f"{SPIN} > box > button"
ARROW_INKS = ("#7085d1", "#5f6ea5", "#4d5678")
SPIN_STATES = {
    # edge, rim top and bottom, where its sides end, face, arrow from its base to its tip
    "": ("#abadb3", ("#fcfcfc", "#f3f3f3"), "#f9f9f9", ("#f2f2f2", "#e8e8e8", "#d1d1d1"), ARROW_INKS),
    ":hover": ("#3c7fb1", ("#fafdfe", "#e8f5fc"), "#f3fafd", ("#eaf6fd", "#d9f0fc", "#a7d9f5"), ARROW_INKS),
    ":active": ("#2c628b", ("#9eb0ba", "#68b3db"), "#8fb5cb", ("#e5f4fc", "#c4e5f6", "#6db6dd"), ARROW_INKS),
    ":disabled": ("#bfbfbf", ("#eeeeee",) * 2, "#eeeeee", ("#eeeeee",) * 3, ("#c3c3c5", "#9fa0a5", "#7c7e84")),
}
# How far each row of the upper and of the lower half has darkened.
SPIN_SHADES = {True: (0, 0.3, 0.4, 0.6, 1), False: (0, 0.1, 0.3, 0.4, 0.6, 1)}
SPIN_RIM_SHADES = {True: (0, 1 / 3, 1 / 3, 2 / 3, 1), False: (0, 1 / 3, 1 / 3, 1 / 3, 2 / 3, 1)}


ROW_STRIPS = {}


def through_rows(*parts, stretch=False):
    """A smooth fall through the centres of the (colour, rows) runs of each part, broken only between the parts.

    A stretched one keeps the rows' shares of the height instead of their pixels.
    """
    rows = [(*bytes.fromhex(colour[1:]), 255) for part in parts for colour, count in part for _ in range(count)]

    def at(place):
        return f"{100 * place / len(rows):.6g}%" if stretch else f"{place:g}px"

    stops, row = [], 0
    for part in parts:
        stops.append(f"{part[0][0]} {at(row)}")
        for index, (colour, count) in enumerate(part):
            if index or len(part) > 1:
                stops.append(f"{colour} {at(row + 0.5)}")
            row += count
            if count > 1 and index < len(part) - 1:
                stops.append(f"{colour} {at(row - 0.5)}")
        stops.append(f"{part[-1][0]} {at(row)}")
    gradient = f"linear-gradient(to bottom, {', '.join(stops)})"
    ROW_STRIPS[gradient] = f"-gtk-scaled({originals.strip(rows)}, {gradient})"
    return gradient


def with_row_strips(sheet):
    """GTK 4 averages a gradient over each row, a shade off at every bend: at 100% it gets the rows themselves."""
    for gradient, strip in ROW_STRIPS.items():
        sheet = sheet.replace(gradient, strip)
    return sheet


def between(first, last, share):
    pairs = zip(bytes.fromhex(first[1:]), bytes.fromhex(last[1:]), strict=True)
    return "#" + "".join(f"{round(start + (end - start) * share):02x}" for start, end in pairs)


def shaded(first, last, shares):
    """A gradient over a box of any height, this far from the first colour to the last at evenly spaced centres."""
    stops = (
        f"{between(first, last, share)} {100 * (index + 0.5) / len(shares):.6g}%" for index, share in enumerate(shares)
    )
    return f"linear-gradient(to bottom, {', '.join(stops)})"


def spin_arrow(inks, up):
    base, middle, tip = inks
    paint = (
        '<defs><linearGradient id="ink" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="0.5" y2="2.5">'
        f'<stop stop-color="{base}"/><stop offset="0.5" stop-color="{middle}"/>'
        f'<stop offset="1" stop-color="{tip}"/></linearGradient></defs>'
    )
    return svg_image(5, 3, paint + crisp_triangle(5, 3, "url(#ink)", up=up))


def spin_button(state, up):
    """Half of the up-down control: the field's edge and white rim, and a bordered face inside them.

    Only the upper face reaches the gloss's break: the lower one ends a pixel before it.
    """
    edge, (rim_top, rim_bottom), rim_side, (top_face, middle, bottom_face), inks = SPIN_STATES[state]
    top, bottom = (2, 0) if up else (0, 2)
    tall = top + bottom
    layers = [(spin_arrow(inks, up), f"calc(50% - 0.5px) {top + 3}px", "5px 3px")]
    if up:
        layers += [
            (solid(bottom_face), f"3px {far('y', bottom + 2)}", f"{span('x', 7)} 1px"),
            (solid(rim_bottom), f"2px {far('y', bottom + 2)}", f"{span('x', 5)} 1px"),
        ]
    shades = f"{top + 2}px", span("y", tall + (5 if up else 4))
    layers += [
        (shaded(top_face, middle, SPIN_SHADES[up]), f"3px {shades[0]}", f"{span('x', 7)} {shades[1]}"),
        (shaded(rim_top, rim_side, SPIN_RIM_SHADES[up]), f"2px {shades[0]}", f"{span('x', 5)} {shades[1]}"),
        (solid(rim_top), f"2px {top + 1}px", f"{span('x', 5)} 1px"),
        (solid(rim_bottom), f"2px {far('y', bottom + 1)}", f"{span('x', 5)} 1px"),
        (solid(edge), f"1px {top}px", f"{span('x', 3)} {span('y', tall)}"),
        (solid("#ffffff"), f"0 {1 if up else 0}px", f"{span('x', 1)} {span('y', 1)}"),
        (solid("#abadb3"), "0 0", "100% 100%"),
    ]
    return layers_css(layers)


def spin_css(gtk3):
    editor = f"{SPIN} > spinbutton:not(.vertical)"
    bare = {**BARE, **FIELD, "background": "none", "padding": "0", "margin": "0"}
    text = f"{editor} > {'entry' if gtk3 else 'text'}"
    rules = [
        rule(SPIN, {**BARE, **field_box("", "#ffffff")}),
        rule(f"{SPIN}:disabled", {**BARE, **field_box(":disabled", "#f0f0f0")}),
        rule(f"{editor}, {editor}:disabled", {**bare, "color": INK}),
        rule(
            f"{editor} > button, {editor} > button:disabled",
            {**bare, "opacity": "0", "-gtk-icon-source": "none", "-gtk-icon-transform": "scale(0)"},
        ),
        rule(f"{editor} > button > image", {"min-width": "0", "min-height": "0", "opacity": "0"}),
        rule(f"{text}, {text}:disabled", {**bare, "padding": "1px 3px 6px 3px"}),
        rule(f"{editor}:disabled", {"color": "#6d6d6d"}),
        rule(SPIN_BUTTON, {**BARE, "min-width": "18px", "min-height": "0", "padding": "0", "margin": "0"}),
    ]
    rules += [
        rule(f"{SPIN_BUTTON}.{name}{state}", {**BARE, **spin_button(state, up)})
        for state in SPIN_STATES
        for name, up in (("up", True), ("down", False))
    ]
    return "".join(rules)


VIEW_EDGE = "#828790"


def view_css(gtk3):
    row = "list > row"
    text = "textview.view"
    rules = [
        "@define-color border_shade #6d6d6d;\n",
        rule("list", {**BARE, "padding": "2px", **square_frame(VIEW_EDGE, "#ffffff")}),
        rule(row, {**BARE, "min-height": "0", "padding": "0 1px 0 2px", "margin": "0"}),
        rule(f"{row}:selected, {row}.activatable:selected", {"background": "#3399ff", "color": "#ffffff"}),
        rule(text, {**BARE, "padding": "3px 3px", **field_box("", "#ffffff")}),
        rule(
            f"{text}:disabled",
            {**field_box(":disabled", "#f0f0f0"), "color": "#6d6d6d", "opacity": "1"},
        ),
        rule(f"{text} > text", {"background": "none", "color": INK}),
        rule(f"{text} > text:disabled", {"background": "none", "color": "#6d6d6d", "opacity": "1"}),
        rule(
            "scrolledwindow.frame",
            {**BARE, "border": f"1px solid {VIEW_EDGE}", "padding": "1px", "background": "#ffffff"},
        ),
    ]
    return "".join(rules) + (tree_view_css() if gtk3 else list_view_css())


WHITE_ROWS = (("#ffffff", 9),)
HEADER_FACE_END = (("#f5f6f8", 2), ("#f4f5f7", 1), ("#f3f4f6", 2), ("#f2f3f5", 1), ("#f1f2f4", 2))
HEADER_FACE = through_rows(WHITE_ROWS, (("#f7f8fa", 2), ("#f6f7f9", 3), *HEADER_FACE_END))
FILLER_FACE = through_rows(WHITE_ROWS, (("#f6f7f9", 5), *HEADER_FACE_END))
DIVIDER_END = (("#e3e4e6", 2), ("#e1e2e4", 1), ("#e0e1e3", 2), ("#dfe0e2", 1), ("#dedfe1", 2))
HEADER_DIVIDER = through_rows(
    (("#f2f2f2", 3), ("#f1f1f1", 3), ("#f0f0f0", 2), ("#efefef", 1)),
    (("#e7e8ea", 1), ("#e7e8e9", 1), ("#e5e6e7", 2), ("#e4e5e6", 1), *DIVIDER_END),
)
FILLER_DIVIDER = through_rows(
    (("#f2f2f2", 3), ("#f1f1f1", 1), ("#f0f0f0", 2), ("#efefef", 3)),
    (("#e5e6e7", 2), ("#e4e5e6", 1), ("#e5e6e7", 1), ("#e4e5e6", 1), *DIVIDER_END),
)
# A column's light over its face, and the brighter lines before each divider and after the last one.
HEADER_LIGHT = solid("rgba(255, 255, 255, 0.455)")
LIGHT_END = (("#fcfdfd", 2), ("#fcfcfd", 3), ("#fcfcfc", 1), ("#fbfcfc", 2))
TRAILING_LIGHT = through_rows(WHITE_ROWS, (("#fcfcfd", 4), ("#fdfdfd", 1), *LIGHT_END))
FILLER_LIGHT = through_rows(
    (("#ffffff", 7),), (("#fcfcfd", 4), ("#fdfdfd", 1), ("#fcfcfd", 1), ("#fdfdfd", 1), *LIGHT_END)
)
DIVIDER_FOOT = solid("#fafafa")


def header_band(face=HEADER_FACE):
    """The report's header: white over a pale lower half, above a grey line and its light."""
    return [
        (solid("#d5d5d5"), "0 22px", "100% 1px"),
        (solid("#fbfbfb"), "0 23px", "100% 1px"),
        (face, "0 0", "100% 22px"),
    ]


def header_filler():
    """The band after the last column opens with that column's divider and its light."""
    return [
        (FILLER_DIVIDER, "0 0", "1px 22px"),
        (DIVIDER_FOOT, "0 23px", "1px 1px"),
        (FILLER_LIGHT, "1px 0", "1px 22px"),
        *header_band(FILLER_FACE),
    ]


def header_button():
    divided = [
        (HEADER_DIVIDER, "100% 0", "1px 22px"),
        (DIVIDER_FOOT, "100% 23px", "1px 1px"),
        (TRAILING_LIGHT, "calc(100% - 1px) 0", "1px 22px"),
        (HEADER_LIGHT, "0 0", "1px 22px"),
        *header_band(),
    ]
    return {
        **BARE,
        "min-height": "23px",
        "padding": "0 6px 1px",
        "margin": "0",
        "color": INK,
        "font-weight": "normal",
        **layers_css(divided),
    }


def last_header_button():
    """GTK 4 has no button after the last column: that column reaches two pixels into the band to draw its start."""
    divided = [
        (FILLER_DIVIDER, far("x", 1) + " 0", "1px 22px"),
        (HEADER_DIVIDER, far("x", 2) + " 0", "1px 22px"),
        (DIVIDER_FOOT, far("x", 1) + " 23px", "2px 1px"),
        (FILLER_LIGHT, "100% 0", "1px 22px"),
        (TRAILING_LIGHT, far("x", 3) + " 0", "1px 22px"),
        (HEADER_LIGHT, "0 0", "1px 22px"),
        *header_band(),
    ]
    return {"margin-right": "-2px", "padding-right": "8px", **layers_css(divided)}


def tree_view_css():
    header = "treeview.view header button"
    caption = "treeview.view.chicago95-caption-tree"
    return (
        rule(
            "treeview.view",
            {
                "-GtkTreeView-expander-size": "14",
                "-GtkTreeView-vertical-separator": "0",
                "-GtkTreeView-horizontal-separator": "4",
                "color": INK,
            },
        )
        + rule(f"{header}, {header}:not(:active):not(:checked), {header}:hover", header_button())
        + rule(f"{header}.filler:not(:active):not(:checked)", layers_css(header_filler()))
        + rule("treeview.view:selected:not(:focus)", {"background-color": "#f0f0f0", "color": INK})
        + rule(f"{caption}:selected, {caption}:selected:not(:focus)", {"background-color": "#ffffff", "color": INK})
        + rule(
            f"{caption}.expander:checked, {caption}.expander:not(:checked)",
            {"-gtk-icon-source": "none"},
        )
    )


def original_picture(name, state, drawing):
    """The bitmap at 100%, the drawing at any other scale."""
    bitmap, _, _ = originals.whole(name, state, "0 0")
    return f"-gtk-scaled({bitmap}, {drawing})"


def tree_expander(expanded):
    bars = '<rect x="2" y="4" width="5" height="1" fill="#4b63a7"/>'
    if not expanded:
        bars += '<rect x="4" y="2" width="1" height="5" fill="#4b63a7"/>'
    drawing = svg_image(
        9,
        9,
        '<defs><linearGradient id="face" x2="0" y2="1"><stop offset="0.25" stop-color="#fafbfb"/>'
        '<stop offset="0.55" stop-color="#ededec"/><stop offset="0.8" stop-color="#e3e3e3"/></linearGradient></defs>'
        '<rect x="0.5" y="0.5" width="8" height="8" rx="0.8" fill="url(#face)" stroke="#919191"/>'
        f"{bars}",
    )
    return original_picture("tree-expander", int(expanded), drawing)


def list_view_css():
    """The tree's branch guides are part of its rows; a selection without the focus greys the caption alone."""
    view = ":not(columnview) > listview.view:not(.navigation-sidebar)"
    tree = f"{view} > row > treeexpander"
    dots = "repeating-linear-gradient(to {}, #6d6d6d 0 1px, transparent 1px 2px)"
    node = {**FIELD, "min-width": "19px", "margin": "0", "padding": "0", "border": "none", "-gtk-icon-source": "none"}
    expander = f"{tree} > expander"
    elbow = f"{tree} > indent:not(:first-child):nth-last-child(2)"
    level, upright = dots.format("right"), dots.format("bottom")

    def marked(expanded):
        return {
            "background-image": f"{tree_expander(expanded)}, {level}",
            "background-size": "9px 9px, 3px 1px",
            "background-position": "5px 4px, 15px 8px",
            "background-repeat": "no-repeat",
        }

    table = "columnview.view:not(.navigation-sidebar)"
    return (
        rule(
            f"{view}, {table}",
            {**BARE, "background": "#ffffff", "border": f"1px solid {VIEW_EDGE}", "padding": "1px"},
        )
        + rule(f"popover {view.split(' > ')[1]}", {"border": "none", "padding": "0"})
        + rule(view, {"padding": "1px 1px 1px 4px"})
        + rule(f"{view} > row", {**BARE, "min-height": "16px", "padding": "0", "margin": "0"})
        + rule(f"{view} > row:selected", {"color": INK, "background": "none"})
        + rule(tree, {"border-spacing": "0"})
        + rule(f"{tree} > label", {"padding": "0 2px", "min-height": "16px"})
        + rule(f"{view} > row:selected > treeexpander > label", {"background-color": "#3399ff", "color": "#ffffff"})
        + rule(
            f"{view}:not(:focus-within) > row:selected > treeexpander > label",
            {"background-color": "#f0f0f0", "color": INK},
        )
        + rule(f"{tree} > indent, {expander}", node)
        + rule(expander, marked(False))
        + rule(f"{expander}:checked", marked(True))
        + rule(
            elbow,
            {
                "background-image": f"{level}, {upright}",
                "background-size": "9px 1px, 1px 9px",
                "background-position": "9px 8px, 9px 0",
                "background-repeat": "no-repeat",
            },
        )
        + rule(
            table,
            layers_css(
                [
                    (image, f"2px {2 + int(y.split()[1].rstrip('px'))}px", f"{span('x', 4)} {size.split()[1]}")
                    for image, y, size in header_band(FILLER_FACE)
                ]
                + [(solid("#ffffff"), "0 0", "100% 100%")]
            ),
        )
        + rule(f"{table} > header", {**BARE, **FIELD, "padding": "0", **layers_css(header_band(FILLER_FACE))})
        + rule(f"{table} > header > button", header_button())
        + rule(f"{table} > header > button:last-child", last_header_button())
        + rule(f"{table} > header > button label", {"margin": "0", "padding": "0", "font-weight": "normal"})
        + rule(f"{table} > listview", {**BARE, "padding": "0", "background": "none"})
        + rule(f"{table} > listview > row", {**BARE, "min-height": "17px", "padding": "0"})
        + rule(f"{table} > listview > row > cell", {**BARE, "min-height": "0", "padding": "0 6px"})
    )


def separator_css():
    line = [
        (solid("#ffffff"), "100% 0", "1px 100%"),
        (solid("#a0a0a0"), "0 0", "100% 1px"),
        (solid("#ffffff"), "0 0", "100% 100%"),
    ]
    return rule(
        ":not(menu):not(popover):not(paned) > separator.horizontal",
        {**BARE, "min-height": "2px", "margin": "0", **layers_css(line)},
    )


def group_css():
    return (
        rule("frame", {**BARE, **group_frame(6)})
        + rule("frame > border", {"border": "none"})
        + rule(
            "frame > label, frame > label:disabled",
            {"color": INK, "margin": "0 0 0 7px", "padding": "0 2px", "background-color": "#f0f0f0"},
        )
    )


PROGRESS_FRAME = (("#b2b2b2", "#8c8c8c"),)


def tint(colour, stops):
    """A colour fading along a bar: its opacity at the centre of each of the first pixels."""
    return ", ".join(f"rgba({colour}, {opacity:g}) {pixel + 0.5:g}px" for pixel, opacity in stops)


def eased(stops, shares):
    """The black shade over (start, stop) rows, weakened to each one's share towards the bar's outer edge."""
    return tuple(
        (start, stop, tint("0, 0, 0", tuple((pixel, opacity * share) for pixel, opacity in stops)))
        for start, stop, share in shares
    )


# Both ends of a bar darken inside one lighter line, faintly above the gloss's break and strongly below it: the
# rows each shade covers from the glaze's own sides, and its opacity along the bar.
TROUGH_ENDS = (
    (2, None, tint("255, 255, 255", ((0, 0.12), (1, 0)))),
    (2, 6, tint("0, 0, 0", ((0, 0), (1, 0.035), (9, 0)))),
    (6, None, tint("0, 0, 0", ((0, 0), (1, 0.07), (9, 0)))),
)
FILL_ENDS = (
    (0, 6, tint("0, 255, 0", ((0, 0.3), (1, 0.2), (2, 0.127), (3, 0.063), (4, 0.063), (5, 0.024), (6, 0)))),
    (6, None, tint("130, 255, 140", ((0, 0.28), (1, 0.09), (2, 0.04), (3, 0.02), (5, 0)))),
    *eased(((0, 0.05), (6, 0.055), (18, 0)), ((2, 3, 0.25), (3, 6, 1))),
    *eased(((0, 0.13), (6, 0.17), (12, 0.1), (19, 0)), ((6, 13, 1), (13, 14, 0.85), (14, 15, 0.7), (15, None, 0.5))),
)
REACH = 20

# The upright bar breaks its gloss at another column than the level one, and its fill ends in shorter shades.
VERTICAL_TROUGH = (
    ("#f3f3f3", "#fcfcfc", "#efefef", "#e5e5e5", "#dedede", "#dadada"),
    PROGRESS_TROUGH[1],
    PROGRESS_TROUGH[2],
)
VERTICAL_TROUGH_ENDS = (
    (2, None, tint("255, 255, 255", ((0, 0.12), (1, 0)))),
    (2, 10, tint("0, 0, 0", ((0, 0), (1, 0.04), (9, 0)))),
    (10, None, tint("0, 0, 0", ((0, 0), (1, 0.07), (9, 0)))),
)
VERTICAL_FILL_ENDS = (
    (0, 9, tint("0, 255, 0", ((0, 0.28), (1, 0.06), (2, 0)))),
    (9, None, tint("130, 255, 140", ((0, 0.28), (1, 0.03), (2, 0)))),
    *eased(((0, 0.05), (1, 0.06), (2, 0.06), (4, 0.025), (7, 0)), ((2, 3, 0.25), (3, 4, 0.7), (4, 9, 1))),
    *eased(
        ((0, 0.13), (1, 0.155), (2, 0.17), (3, 0.128), (4, 0.075), (5, 0.04), (7, 0)),
        ((9, 12, 1), (12, 13, 0.85), (13, 14, 0.7), (14, None, 0.5)),
    ),
)


def upright_bar(surface, ends, inset, light, width):
    """A bar standing up: its lighter part keeps a fixed width beside the flat rest."""
    return [
        *shaded_ends(ends, inset, False),
        *glazed(*surface, inset, level=False)[:-1],
        (solid(light), f"{inset}px {inset}px", f"{width}px {span('y', 2 * inset)}"),
        (solid(surface[1]), f"{inset}px {inset}px", f"{span('x', 2 * inset)} {span('y', 2 * inset)}"),
    ]


def upright_trough():
    edge = f"linear-gradient(to right, {PROGRESS_FRAME[0][0]}, {PROGRESS_FRAME[0][1]})"
    frame = [
        (solid(PROGRESS_FRAME[0][0]), "0 2px", f"1px {span('y', 4)}"),
        (solid(PROGRESS_FRAME[0][1]), "100% 2px", f"1px {span('y', 4)}"),
        (edge, "2px 0", f"{span('x', 4)} 1px"),
        (edge, "2px 100%", f"{span('x', 4)} 1px"),
    ]
    surface = upright_bar(VERTICAL_TROUGH, VERTICAL_TROUGH_ENDS, 1, "#dadada", 10)
    return stacked([*frame, *surface[:-1]], ringed_box((("#9f9f9f",) * 2,), solid(VERTICAL_TROUGH[1]), 2.75))


def shaded_ends(ends, inset, level):
    layers = []
    for start, stop, stops in ends:
        near = inset + start
        across = f"{stop - start}px" if stop else span("y" if level else "x", near + inset)
        for side in ("right", "left") if level else ("bottom", "top"):
            along = f"{inset}px" if side in ("right", "bottom") else far("x" if level else "y", inset)
            position = f"{along} {near}px" if level else f"{near}px {along}"
            size = f"{REACH}px {across}" if level else f"{across} {REACH}px"
            layers.append((f"linear-gradient(to {side}, {stops})", position, size))
    return layers


def progress_boxes(level, gtk3=False):
    """The trough and the fill of a bar."""
    trough, fill = drawn_progress_boxes(level)
    trough = at_100_percent(originals.box("progress-trough" if level else "progress-trough-upright", 0), trough)
    if level:
        return trough, at_100_percent(originals.box("progress-fill", 0), fill)
    return trough, at_100_percent(originals.gtk3_squeezed_fill() if gtk3 else originals.gtk4_squeezed_fill(), fill)


def drawn_progress_boxes(level):
    if not level:
        return upright_trough(), layers_css(upright_bar(PROGRESS_FILL, VERTICAL_FILL_ENDS, 0, "#9ceeac", 9))
    trough = stacked(
        [*shaded_ends(TROUGH_ENDS, 1, True), *glazed(*PROGRESS_TROUGH, 1)[:-1]],
        ringed_box(PROGRESS_FRAME, solid(PROGRESS_TROUGH[1]), 2.75),
    )
    return trough, layers_css([*shaded_ends(FILL_ENDS, 0, True), *glazed(*PROGRESS_FILL, 0)])


def progress_css(gtk3):
    rules = []
    for axis, level in (("horizontal", True), ("vertical", False)):
        bar = f"progressbar.{axis} > trough"
        cross = {"min-height": "16px", "min-width": "0"} if level else {"min-width": "16px", "min-height": "0"}
        trough, fill = progress_boxes(level, gtk3)
        # Windows floors a half-filled bar one pixel short of the middle.
        padding = "1px 2px 1px 1px" if level else "1px"
        rules += [
            rule(bar, {**BARE, **cross, "padding": padding, "margin": "0", **trough}),
            rule(
                f"{bar} > progress", {**BARE, **cross, "padding": "0", "margin": "0" if level else "0 0 -1px", **fill}
            ),
            rule(f"{bar}.full > progress:not(.pulse)", {"margin": "0 -1px 0 0" if level else "0 0 -1px"}),
        ]
    return "".join(rules)


SCROLL_BUTTON = 17
SCROLL_THUMB_RINGS = {
    "horizontal": (("#949494", "#9e9e9e"), ("#f4f4f4", "#cdcdd0")),
    "vertical": (("#999999", "#969696"), ("#ececed", "#dcdcde")),
}
SCROLL_THUMB_EDGE = solid("#979797")
SCROLL_THUMB_FACE = (
    (0, "#f3f3f4"),
    (0.42, "#e9e9eb"),
    (0.42, "#dadadd"),
    (0.5, "#d9dadc"),
    (0.86, "#c5c5c9"),
    (1, "#bebec1"),
)
SCROLL_ARROWS = {
    "left": "6,8.5 10,4.6 10,12.4",
    "right": "11,8.5 7,4.6 7,12.4",
    "up": "9.5,7 5.6,11 13.4,11",
    "down": "9.5,11 5.6,7 13.4,7",
}
GRIP = (9, 8)
# The horizontal bar's near button face is this much darker than its track.
LEAD_SHADE = solid("rgba(0, 0, 0, 0.017)")


def scroll_arrow(direction, disabled):
    halo, stops = (
        ("#eaeaea", ((0.33, "#727272"), (0.53, "#a2a2a2"), (0.79, "#c2c2c2")))
        if disabled
        else ("#f4f4f4", ((0.3, "#1f1f1f"), (0.5, "#5e5e5e"), (0.59, "#a6a6a6")))
    )
    shades = "".join(f'<stop offset="{at}" stop-color="{colour}"/>' for at, colour in stops)
    ink = f'<defs><linearGradient id="ink" x2="1" y2="1">{shades}</linearGradient></defs>'
    points = f'<polygon points="{SCROLL_ARROWS[direction]}" '
    return svg_image(
        17,
        17,
        f'{ink}{points}fill="{halo}" stroke="{halo}" stroke-width="2.2" stroke-linejoin="round"/>'
        f'{points}fill="url(#ink)"/>',
    )


def grip(level):
    width, depth = GRIP
    turn = "" if level else ' transform="matrix(0 1 1 0 0 0)"'
    bars = "".join(
        f'<rect x="{start}" width="3" height="{depth}" fill="#ffffff" fill-opacity="0.35"/>'
        f'<rect x="{start}" width="1.6" height="7" fill="url(#bar)"/>'
        for start in (0, 3, 6)
    )
    ink = (
        '<defs><linearGradient id="bar" x2="0" y2="1"><stop stop-color="#303030"/>'
        '<stop offset="0.45" stop-color="#777777"/><stop offset="1" stop-color="#b8b8b8"/></linearGradient></defs>'
    )
    return svg_image(*(GRIP if level else GRIP[::-1]), f"{ink}<g{turn}>{bars}</g>")


def shown_when_long(level, width, depth):
    """Windows leaves the grip off a thumb shorter than its margins and the grip together."""
    if level:
        return f"clamp(0px, (100% - 16px) * 100, {width}px)", f"{depth}px"
    return f"{width}px", f"clamp(0px, (100% - 16px) * 100, {depth}px)"


def grip_cover(level, across):
    """GTK 3 cannot clamp a length: the face of the shortest thumb, 15 pixels long, hides the grip instead."""
    along = "calc((16px - 100%) * 11)"
    size = f"{along} {span('y', 4)}" if level else f"{span('x', 4)} {along}"
    return css_gradient(SCROLL_THUMB_FACE, across), "2px 2px", size


def end_glow(level):
    """The far button's outer pixels fade into the light at the end of the bar."""
    direction = "right" if level else "bottom"
    glow = f"linear-gradient(to {direction}, rgba(244, 244, 244, 0), #f4f4f4 5px, #f4f4f4 6px, #eaeaea 6px)"
    if level:
        return glow, f"{far('x')} 2px", f"7px {span('y', 3)}"
    return glow, f"2px {far('y')}", f"{span('x', 3)} 7px"


def scroll_thumb_sides(level):
    """The thumb's edge keeps one grey down its sides, and its light follows the face across the thumb."""
    edges = [(SCROLL_THUMB_EDGE, f"{x} 2px", f"1px {span('y', 4)}") for x in ("0", "100%")]
    if level:
        light = "linear-gradient(to bottom, #f5f5f5, #f2f2f3 45%, #e9e9ea 45%, #dcdcde)"
        return edges + [(light, f"{x} 2px", f"1px {span('y', 4)}") for x in ("1px", far("x", 1))]
    ends = (
        ("1px", "linear-gradient(to right, #f6f6f6, #efefef 45%, #ededed 45%, #e0e0e1)"),
        (far("y", 1), "linear-gradient(to right, #f1f1f1, #eaeaeb 45%, #ddddde 45%, #d4d4d6)"),
    )
    return [
        *edges,
        (solid("#f5f5f5"), "1px 2px", f"1px {span('y', 4)}"),
        (solid("#cfcfd1"), f"{far('x', 1)} 2px", f"1px {span('y', 4)}"),
        *((light, f"2px {y}", f"{span('x', 4)} 1px") for y, light in ends),
    ]


def scroll_thumb(level, gripped=()):
    """The thumb's face under the grip's (width, depth) lengths."""
    face = css_gradient(SCROLL_THUMB_FACE, "bottom" if level else "right")
    rings = SCROLL_THUMB_RINGS["horizontal" if level else "vertical"]
    mark = [(grip(level), "calc(50% + 0.5px) calc(50% + 0.5px)", " ".join(gripped))] if gripped else []
    return stacked([*mark, *scroll_thumb_sides(level)], ringed_box(rings, face, 2))


def scroll_thumb_original(level, grip_length="", *, covered=False):
    """The thumb's bitmap, a pixel larger than the drawing on every side, with a grip of this length if any."""
    marks = [originals.scroll_grip(level, grip_length)] if grip_length else []
    if covered:
        marks.insert(0, originals.scroll_grip_cover(level))
    return stacked(marks, originals.box("scroll-thumb" if level else "scroll-thumb-upright", 0))


def scroll_thumb_box(level, gtk3):
    """The bitmap over the slider and its padding, or the drawing within the padding."""
    width, depth = GRIP if level else GRIP[::-1]
    if gtk3:
        cover = grip_cover(level, "bottom" if level else "right")
        drawing = stacked([cover], scroll_thumb(level, (f"{width}px", f"{depth}px")))
        original = scroll_thumb_original(level, "10px", covered=True)
    else:
        drawing = scroll_thumb(level, shown_when_long(level, width, depth))
        original = scroll_thumb_original(level, "clamp(0px, (100% - 18px) * 100, 10px)")
    count = len(originals.split(drawing["background-image"], ","))
    # GTK 3 keeps the bitmap's bands at every scale: the track hides their rim around the drawing.
    rim = glazed(*SCROLL_TRACKS["horizontal" if level else "vertical"], 0, level=level) if gtk3 else []
    names = ("background-image", "background-position", "background-size")
    under = zip(*(originals.split(drawing[name], ",") for name in names), strict=True)
    box = at_100_percent(original, layers_css([*under, *rim]))
    total = len(originals.split(box["background-image"], ","))
    return {**box, "background-origin": ", ".join(["content-box"] * count + ["padding-box"] * (total - count))}


def scroll_track(level):
    axis = "horizontal" if level else "vertical"
    original = originals.box("scroll-track" if level else "scroll-track-upright", 0)
    return at_100_percent(original, layers_css(glazed(*SCROLL_TRACKS[axis], 0, level=level)))


def scrollbar_css(gtk3):
    rules = [rule("scrollbar, scrollbar > contents", {**BARE, "padding": "0", "margin": "0", "background": "none"})]
    if gtk3:
        steppers = {
            "-GtkScrollbar-has-backward-stepper": "true",
            "-GtkScrollbar-has-forward-stepper": "true",
        }
        rules[0] += rule("scrollbar", steppers)
    for axis, directions in (("horizontal", ("left", "right")), ("vertical", ("up", "down"))):
        level = axis == "horizontal"
        track = glazed(*SCROLL_TRACKS[axis], 0, level=level)
        size = f"{SCROLL_BUTTON}px {SCROLL_BUTTON}px"
        for state, disabled in (("", False), (":disabled", True)):
            arrows = [scroll_arrow(direction, disabled) for direction in directions]
            lead = [(LEAD_SHADE, "0 1px", f"{SCROLL_BUTTON}px {span('y', 1)}")] if level and not disabled else []
            if gtk3:
                rules.append(rule(f"scrollbar.{axis}{state} trough", {**BARE, "margin": "0", **scroll_track(level)}))
                for button, direction, image, glow in zip(
                    ("up", "down"), directions, arrows, (lead, [end_glow(level)]), strict=True
                ):
                    box = {
                        **BARE,
                        "min-width": f"{SCROLL_BUTTON}px",
                        "min-height": f"{SCROLL_BUTTON}px",
                        "padding": "0",
                        "margin": "0",
                        "-gtk-icon-source": "none",
                    }
                    rules.append(
                        rule(
                            f"scrollbar.{axis} > contents > button.{button}{state}",
                            {
                                **box,
                                **at_100_percent(
                                    layers_css(originals.scroll_button(direction, 3 if disabled else 0)),
                                    layers_css([(image, "0 0", size), *glow, *track]),
                                ),
                            },
                        )
                    )
                continue
            original = stacked(
                [
                    layer
                    for direction in directions
                    for layer in originals.scroll_button(direction, 3 if disabled else 0)
                ],
                originals.box("scroll-track" if level else "scroll-track-upright", 0),
            )
            near, end = ("0 0", f"{far('x')} 0") if level else ("0 0", f"0 {far('y')}")
            rules.append(
                rule(
                    f"scrollbar.{axis}{state} > range > trough",
                    {
                        **BARE,
                        "margin": "0",
                        "padding": f"0 {SCROLL_BUTTON}px" if level else f"{SCROLL_BUTTON}px 0",
                        **at_100_percent(
                            original,
                            layers_css(
                                [(arrows[0], near, size), (arrows[1], end, size), *lead, end_glow(level), *track]
                            ),
                        ),
                    },
                )
            )
        box = (
            {"min-height": "16px", "min-width": "15px", "margin": "0"}
            if level
            else {"min-width": "16px", "min-height": "15px", "margin": "0 0 -2px"}
        )
        rules.append(
            rule(f"scrollbar.{axis} slider", {**BARE, "padding": "1px", **box, **scroll_thumb_box(level, gtk3)})
        )
        rules.append(
            rule(
                f"scrollbar.{axis}:disabled slider, scrollbar.{axis} slider:disabled",
                {"opacity": "0", "background": "none"},
            )
        )
    return "".join(rules)


THUMB_WIDTH, THUMB_SHOULDER, THUMB_TIP = 10, 13.45, 18.35
THUMB_STATES = {
    "": ("#707070", ("#fcfcfc", "#f3f3f3"), ("#f2f2f2", "#ebebeb", "#dbdbdb", "#d4d4d4")),
    ":hover": ("#3c7fb1", ("#fafdfe", "#e8f5fc"), ("#eaf6fd", "#d9f0fc", "#bee6fd", "#a7d9f5")),
    ":active": ("#2c628b", ("#9eb0ba", "#68b3db"), ("#e5f4fc", "#c4e5f6", "#98d1ef", "#6db6dd")),
    ":disabled": ("#adb2b5", ("#fcfcfc",) * 2, ("#f4f4f4",) * 4),
}


def pointer(inset):
    """The trackbar thumb's outline, inset on every side: round shoulders above, a point below."""
    near, wide, turn = inset, THUMB_WIDTH - inset, max(2 - inset, 0.3)
    shoulder, tip = THUMB_SHOULDER - 0.41 * inset, THUMB_TIP - 1.41 * inset
    arc = f"A{turn:g} {turn:g} 0 0 1"
    return (
        f"M{near} {near + turn:g}{arc} {near + turn:g} {near}H{wide - turn:g}{arc} {wide} {near + turn:g}"
        f"V{shoulder:g}L{THUMB_WIDTH / 2:g} {tip:g}L{near} {shoulder:g}z"
    )


def slider_thumb(state, level):
    name = "slider-thumb" if level else "slider-thumb-upright"
    return original_picture(name, {**ORIGINAL_STATES, ":disabled": 4}[state], drawn_slider_thumb(state, level))


def drawn_slider_thumb(state, level):
    edge, (rim_top, rim_bottom), (top, upper, lower, bottom) = THUMB_STATES[state]
    axis = 'x2="0" y2="1"' if level else 'x2="1" y2="0"'
    # The gloss breaks nine rows down, seven into the face.
    split = f"{7 / (THUMB_TIP - 4.82):.3f}"
    paint = (
        f'<defs><linearGradient id="rim" {axis}><stop stop-color="{rim_top}"/>'
        f'<stop offset="1" stop-color="{rim_bottom}"/></linearGradient>'
        f'<linearGradient id="face" {axis}><stop stop-color="{top}"/><stop offset="{split}" stop-color="{upper}"/>'
        f'<stop offset="{split}" stop-color="{lower}"/><stop offset="1" stop-color="{bottom}"/></linearGradient></defs>'
    )
    shadow = "0.1" if state == ":disabled" else "0.19"
    shapes = (
        f'<path d="{pointer(0)}" transform="translate(1 0.6)" fill="#000000" fill-opacity="{shadow}"/>'
        f'<path d="{pointer(0)}" fill="{edge}"/><path d="{pointer(1)}" fill="url(#rim)"/>'
        f'<path d="{pointer(2)}" fill="url(#face)"/>'
    )
    if level:
        return svg_image(11, 19, paint + shapes)
    return svg_image(19, 11, f'{paint}<g transform="matrix(0 1 1 0 0 0)">{shapes}</g>')


def slider_groove():
    drawing = layers_css(
        [
            (solid("#e7eaea"), "1px 1px", f"{span('x', 2)} {span('y', 2)}"),
            (solid("#b0b0b0"), "0 0", f"{span('x', 1)} {span('y', 1)}"),
            (solid("#fcfcfc"), "0 0", "100% 100%"),
        ]
    )
    return at_100_percent(originals.box("slider-track", 0), drawing)


def slider_css(gtk3):
    """The trackbar: a sunken four-pixel groove eight pixels inside both ends, and the pointer over it."""
    hidden = {**BARE, "background": "none", "min-width": "0", "min-height": "0", "margin": "0", "padding": "0"}
    rules = [rule("scale > trough > highlight, scale > trough > fill", hidden)]
    if gtk3:
        rules = [rule("scale highlight, scale fill", hidden)]
    child = " " if gtk3 else " > "
    # The box is one pixel longer than the thumb for its shadow. GTK 3 also takes the thumb's allocation off its
    # travel at both ends: half of it lies outside.
    spare = "-6px" if gtk3 else "-1px"
    for axis, level in (("horizontal", True), ("vertical", False)):
        trough = f"scale.{axis}{child}trough"
        cross, along = ("min-height", "min-width") if level else ("min-width", "min-height")
        size = "11px 19px" if level else "19px 11px"
        rules += [
            rule(f"scale.{axis}", {**FIELD, "margin": "0", "padding": "8px 8px 9px" if level else "8px 9px 8px 8px"}),
            rule(trough, {**BARE, "margin": "0", "padding": "0", cross: "4px", along: "0", **slider_groove()}),
        ]
        for state in THUMB_STATES:
            rules.append(
                rule(
                    f"{trough}{state if state == ':disabled' else ''}{child}slider{state}",
                    {
                        **BARE,
                        "padding": "0",
                        cross: "19px",
                        along: "11px",
                        "margin": f"-6px {spare} -9px 0" if level else f"0 -9px {spare} -6px",
                        "background": f"{slider_thumb(state, level)} 0 0 / {size} no-repeat",
                    },
                )
            )
    return "".join(rules)


TAB_STRIP = 20


def tab_pane():
    strip = TAB_STRIP
    return layers_css(
        [
            (solid(TAB_EDGE), f"0 {strip}px", f"{span('x', 2)} 1px"),
            (solid(TAB_EDGE), f"0 {far('y', 1)}", f"{span('x', 2)} 1px"),
            (solid(TAB_EDGE), f"0 {strip}px", f"1px {span('y', strip + 1)}"),
            (solid(TAB_EDGE), f"{far('x', 2)} {strip}px", f"1px {span('y', strip + 1)}"),
            (solid("#ffffff"), f"0 {strip}px", f"100% {span('y', strip)}"),
        ]
    )


TAB_FACE = through_rows(
    (("#f2f2f2", 2), *((colour, 1) for colour in ("#f1f1f1", "#f0f0f0", "#efefef", "#ededed", "#ececec", "#ebebeb"))),
    [(f"#{shade * 3}", 1) for shade in "dd db da d8 d4 d2 d1 cf".split()],
    stretch=True,
)
TAB_RIM = through_rows(
    (("#fcfcfc", 3), ("#fbfbfb", 3), ("#fafafa", 3)),
    (("#f6f6f6", 3), ("#f5f5f5", 1), ("#f4f4f4", 2), ("#f3f3f3", 2)),
    stretch=True,
)


def resting_tab(near, gap):
    """A tab behind the selected one, starting near pixels into its own box and ending gap pixels before its end."""
    return layers_css(
        [
            (solid(TAB_EDGE), f"{near}px 2px", f"{span('x', near + gap)} 1px"),
            (solid(TAB_EDGE), f"{near}px 2px", f"1px {span('y', 2)}"),
            (solid(TAB_EDGE), f"{far('x', gap)} 2px", f"1px {span('y', 2)}"),
            (TAB_FACE, "2px 4px", f"{span('x', gap + 4)} {span('y', 4)}"),
            (TAB_RIM, f"{near + 1}px 3px", f"{span('x', near + gap + 2)} {span('y', 3)}"),
        ]
    )


def selected_tab():
    return layers_css(
        [
            (solid(TAB_EDGE), "0 0", "100% 1px"),
            (solid(TAB_EDGE), "0 0", "1px 100%"),
            (solid(TAB_EDGE), "100% 0", "1px 100%"),
            (solid("#ffffff"), "1px 1px", f"{span('x', 2)} {span('y', 1)}"),
        ]
    )


def notebook_css():
    """Tabs two pixels inside the control; the selected one grows over both neighbours and the pane's edge."""
    tab = "notebook > header.top > tabs > tab"
    plain = {**BARE, **FIELD, "color": INK}
    return (
        rule("notebook, notebook.frame", {**BARE, "padding": "0", **tab_pane()})
        + rule("notebook > header.top", {**BARE, **FIELD, "background": "none", "margin": "0", "padding": "0 0 0 2px"})
        + rule("notebook > header.top > tabs", {"margin": "0", "padding": "0"})
        + rule("notebook > stack, notebook > stack:not(:only-child)", {"background": "none"})
        + rule(tab, {**plain, "margin": "0", "padding": "5px 6px 2px", **resting_tab(0, 0)})
        + rule(f"{tab}:last-child", resting_tab(0, 2))
        + rule(f"{tab}:checked + tab", resting_tab(1, 0))
        + rule(f"{tab}:checked + tab:last-child", resting_tab(1, 2))
        + rule(f"{tab}:checked", {**plain, "margin": "0 -2px -1px", "padding": "3px 8px 5px", **selected_tab()})
        + rule(f"{tab} > label", {"padding": "0", "margin": "0", "min-height": "0", "font-weight": "normal"})
    )


MENU_HEIGHT = 19
MENU_GLAZE = through_rows(
    [(f"#{colour}", 1) for colour in "fefeff fcfdfe f6f8fc f2f5fa eff2f9 e8ecf6 e5eaf5".split()],
    [
        (f"#{colour}", 1)
        for colour in "d4dbed d4dbee d6ddef d7def0 d9dff0 dae0f1 dce2f3 dee3f3 dfe4f4 e0e5f5 e1e6f6".split()
    ],
)
MENU_LIGHT = through_rows(
    [(f"#{colour}", 1) for colour in "fefeff fdfefe fafbfd f8fafc f7f8fc f3f5fa f2f4fa".split()],
    [
        (f"#{colour}", 1)
        for colour in "e9ecf6 e9ecf6 eaedf7 eaeef7 ebeef7 eceff8 edf0f9 eef1f9 eef1f9 eff2fa f0f2fa".split()
    ],
)


def menu_box():
    """The menu bar's glaze, whose first and last columns catch the light."""
    return layers_css(
        [
            (MENU_LIGHT, "0 0", "1px 18px"),
            (MENU_LIGHT, "100% 0", "1px 18px"),
            (solid("#b6bccc"), "0 18px", "100% 1px"),
            (MENU_GLAZE, "0 0", "100% 18px"),
        ]
    )


def bands_css(gtk3):
    """The menu bar, the toolbar and the status bar."""
    item = "menubar > menuitem" if gtk3 else "menubar > item"
    status = [
        (solid("#919191"), "0 0", "100% 1px"),
        (solid("#ffffff"), "0 1px", "100% 1px"),
        (solid("#ffffff"), "0 19px", "100% 1px"),
        (solid("#ffffff"), "0 2px", "1px 17px"),
        (solid("#d7d7d7"), "100% 2px", "1px 17px"),
        (solid("#f1eded"), "0 0", "100% 100%"),
    ]
    pane_end = [(solid("#d7d7d7"), "100% 2px", "1px 17px")]
    # The label class keeps Thunar's own icon buttons out of these.
    button = "toolbar > toolbutton > button.image-button.text-button" if gtk3 else ".toolbar > button.flat.text-below"
    return (
        rule("menubar", {**BARE, "padding": "0 0 1px", "color": INK, **menu_box()})
        + rule(item, {"padding": "1px 7px 0" if gtk3 else "1px 7px"})
        + rule(f"{item} > label", {"color": INK})
        + rule(".statusbar, statusbar > box", layers_css(status))
        + rule("statusbar label", {"color": INK})
        + ("" if gtk3 else rule(".statusbar > .status-pane:not(:last-child)", {**BARE, **layers_css(pane_end)}))
        + rule(button, {"padding": "0 3px" if gtk3 else "3px 2px 0", "margin": "0"})
        + rule(f"{button} label", {"padding": "0", "margin": "-1px 0 1px" if gtk3 else "0"})
        + rule("toolbar, .toolbar", {"padding": "0 0 0 1px" if gtk3 else "0 0 0 2px"})
    )


def window_css():
    return rule("window.background", {"color": INK})


def label_css():
    held = ("button", "checkbutton", "menuitem", "item", "tab", "row", "frame", "entry")
    return rule("label:disabled", {"color": DISABLED_INK, "text-shadow": "1px 1px #ffffff"}) + rule(
        ", ".join(f"{owner} label:disabled" for owner in held), {"text-shadow": "none"}
    )


def with_backdrop_twins(sheet):
    """Windows draws the controls of a background window alike, where GTK 3's own backdrop rules outrank these."""

    def twinned(match):
        selectors = [selector.strip() for selector in match.group(1).split(",")]
        return ", ".join(selectors + [f"{selector}:backdrop" for selector in selectors]) + " {"

    return SELECTORS.sub(twinned, sheet)


def artwork_files(sheet, assets):
    """GTK 3 parses an embedded drawing and paints nothing: each goes to a file of its own."""
    assets.mkdir(parents=True, exist_ok=True)

    def write(match):
        kind, encoded = match.groups()
        drawing = b64decode(encoded)
        path = assets.resolve() / f"{sha256(drawing).hexdigest()[:16]}.{kind.removesuffix('+xml')}"
        path.write_bytes(drawing)
        return f'url("{path.as_uri()}")'

    return EMBEDDED.sub(write, sheet)


def aero_gtk96_controls_css(assets, *, gtk3):
    with on_grid(STANDARD):
        sheet = "".join(
            (
                window_css(),
                label_css(),
                bands_css(gtk3),
                button_css(gtk3),
                entry_css(gtk3),
                combo_css(gtk3),
                indicator_css(gtk3),
                spin_css(gtk3),
                view_css(gtk3),
                group_css(),
                separator_css(),
                progress_css(gtk3),
                scrollbar_css(gtk3),
                slider_css(gtk3),
                notebook_css(),
            )
        )
    sheet = at_double_density(sheet)
    if not gtk3:
        return with_row_strips(sheet)
    return artwork_files(originals.without_gradients_at_100_percent(with_backdrop_twins(sheet)), assets)
