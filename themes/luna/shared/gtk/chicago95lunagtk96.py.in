"""Windows XP Luna's controls for GTK 3 and GTK 4 at 96 DPI, in the shapes and colours of the Qt style.

A control is one drawing, cut into the parts that keep their size and the parts that stretch between them.
"""

import re
from base64 import b64decode, b64encode

import chicago95luna as luna
import chicago95lunamarks as marks
import chicago95lunaoriginals as originals
import chicago95lunaslider as slider
import chicago95lunatiles as tiles
import chicago95lunawidgets as widgets
from aero_gtk4 import BARE, STANDARD, far, layers_css, on_grid, rule, solid, span, stacked, svg_image
from aero_gtk96 import artwork_files
from aero_originals import NOTHING, nine, picture, without_gradients_at_100_percent

INK, DISABLED_INK = "#000000", "#ACA899"
FACE, SELECTION = "#ECE9D8", "#316AC5"
# Windows draws Tahoma on whole-pixel advances, which the 96 DPI strike has.
TAHOMA_STRIKE = '"Chicago95 Windows XP Tahoma 96 DPI", Tahoma'
EMPTY = {"min-height": "0", "min-width": "0"}
STATES = {"": "normal", ":hover": "hover", ":active": "pressed", ":disabled": "disabled"}
PUSH_BUTTON = "button.text-button:not(.flat):not(.titlebutton)"
SPIN = "box.chicago95-stacked-spin"


def inner_svg(document):
    """The drawing inside an <svg> element, to be placed or cut elsewhere."""
    return document[document.index(">") + 1 : document.rindex("</svg>")]


def ramp(name, stops, vector):
    return tiles.gradient(name, stops, f'gradientUnits="userSpaceOnUse" {vector}')


def down(name, stops, top=0, bottom=1):
    return ramp(name, stops, f'x1="0" y1="{top}" x2="0" y2="{bottom}"')


def along(name, stops, left, right):
    return ramp(name, stops, f'x1="{left}" y1="0" x2="{right}" y2="0"')


def edge_stops(height, top_colours, bottom_colours):
    """Stops that keep each colour at its distance from the top or the bottom edge."""
    rows = [index + 0.5 for index in range(len(top_colours))]
    rows += [height - len(bottom_colours) + index + 0.5 for index in range(len(bottom_colours))]
    return [(row / height, colour) for row, colour in zip(rows, [*top_colours, *bottom_colours], strict=True)]


def spread_stops(colours, first, last, height):
    step = (last - first) / (len(colours) - 1)
    return [((first + index * step) / height, colour) for index, colour in enumerate(colours)]


def edge_fade(name, ink, opacities, edge, *, from_right=False):
    """An edge shade of the Qt style: one opacity a pixel, from the left or the right edge inwards."""
    reach = len(opacities)
    stops = [((index + 0.5) / reach, ink, opacity) for index, opacity in enumerate(opacities)]
    return along(name, stops, edge, edge - reach if from_right else edge + reach)


def css_edge_gradient(height, top_colours, bottom_colours):
    stops = [f"{colour} {index + 0.5:g}px" for index, colour in enumerate(top_colours)]
    stops += [
        f"{colour} calc(100% - {len(bottom_colours) - index - 0.5:g}px)" for index, colour in enumerate(bottom_colours)
    ]
    return f"linear-gradient(to bottom, {', '.join(stops)})"


def cut(body, size, cuts, margin=(0, 0, 0, 0), *, lap=0):
    """The layers of a drawing whose corners keep their size: cuts and margin are left, top, right and bottom.
    GTK 3 blends the ends of a stretched part with nothing: a lap runs them under the parts beside it."""
    width, height = size
    left, top, right, bottom = cuts
    before, above, after, below = margin
    columns = (
        (0, left, f"{before}px", f"{left}px"),
        (left, width - left - right, f"{before + left - lap}px", span("x", before + left + right + after - 2 * lap)),
        (width - right, right, far("x", after), f"{right}px"),
    )
    rows = (
        (0, top, f"{above}px", f"{top}px"),
        (top, height - top - bottom, f"{above + top - lap}px", span("y", above + top + bottom + below - 2 * lap)),
        (height - bottom, bottom, far("y", below), f"{bottom}px"),
    )
    parts = [
        (
            (row == 1) + (column == 1),
            (svg_image(across, tall, body, (x, y, across, tall)), f"{at_x} {at_y}", f"{wide} {high}"),
        )
        for row, (y, tall, at_y, high) in enumerate(rows)
        for column, (x, across, at_x, wide) in enumerate(columns)
        if across and tall
    ]
    return [layer for _, layer in sorted(parts, key=lambda part: part[0])]


def framed(edge, *fills):
    """A one-pixel edge around fills, each a (colour, inset) from the innermost out."""
    layers = [
        (solid(colour), f"{inset}px {inset}px", f"{span('x', 2 * inset)} {span('y', 2 * inset)}")
        for colour, inset in fills
    ]
    return layers_css([*layers, (solid(edge), "0 0", "100% 100%")])


BUTTON_SIZE = (83, 24)


def rim_colour(side, share=1):
    red, green, blue, alpha = luna.BUTTON_HALO[side]
    return f"#{red:02x}{green:02x}{blue:02x}", round(share * alpha / 255, 4)


def button_rim():
    """The translucent rim: a stroke a side and a corner arc in which one side turns into the next."""
    width, height = BUTTON_SIZE
    turn = 3
    sides = {
        "top": f"M{turn} .5H{width - turn}",
        "left": f"M.5 {turn}V{height - turn}",
        "right": f"M{width - 0.5} {turn}V{height - turn}",
        "bottom": f"M{turn} {height - 0.5}H{width - turn}",
    }
    corners = {
        "top left": f"M.5 {turn}Q.5 .5 {turn} .5",
        "top right": f"M{width - turn} .5Q{width - 0.5} .5 {width - 0.5} {turn}",
        "bottom left": f"M.5 {height - turn}Q.5 {height - 0.5} {turn} {height - 0.5}",
        "bottom right": f"M{width - turn} {height - 0.5}Q{width - 0.5} {height - 0.5} {width - 0.5} {height - turn}",
    }
    middles = {
        "top left": (0.5, 0.5, -1),
        "top right": (width - 0.5, 0.5, 1),
        "bottom left": (0.5, height - 0.5, 1),
        "bottom right": (width - 0.5, height - 0.5, -1),
    }
    definitions, shapes = "", ""
    for side, path in sides.items():
        colour, opacity = rim_colour(side)
        shapes += f'<path d="{path}" fill="none" stroke="{colour}" stroke-opacity="{opacity}"/>'
    for name, path in corners.items():
        x, y, sideways = middles[name]
        stops = luna.BUTTON_HALO_TURNS[name]
        first, last = stops[0][0], stops[-1][0]
        colours = [((past - first) / (last - first), *rim_colour(side, share)) for past, side, share in stops]
        key = name.replace(" ", "-")
        start, end = ((x + sideways * past / 2, y + past / 2) for past in (first, last))
        definitions += ramp(key, colours, f'x1="{start[0]}" y1="{start[1]}" x2="{end[0]}" y2="{end[1]}"')
        shapes += f'<path d="{path}" fill="none" stroke="url(#{key})"/>'
    return definitions, shapes


def rows_of(colours, left, top, width):
    return "".join(
        f'<rect x="{left}" y="{top + row}" width="{width}" height="1" fill="{colour}"/>'
        for row, colour in enumerate(colours)
    )


def button_ring(top_rows, bottom_rows, sides):
    """The two-pixel ring of a default or hovered button."""
    width, height = BUTTON_SIZE
    definition = down("sides", sides, 2, height - 2)
    shapes = "".join(
        f'<rect x="{x}" y="2" width="2" height="{height - 4}" fill="url(#sides)"/>' for x in (2, width - 4)
    )
    return definition, shapes + rows_of(top_rows, 2, 2, width - 4) + rows_of(bottom_rows, 2, height - 4, width - 4)


def button_face(state):
    """Definitions and shapes of the face inside the border."""
    width, height = BUTTON_SIZE
    tall, right = height - 4, width - 2
    box = f'<rect x="2" y="2" width="{width - 4}" height="{tall}" fill="{{}}"/>'
    if state == "disabled":
        return "", box.format(luna.BUTTON_FACE_DISABLED)
    if state == "pressed":
        stops = edge_stops(tall, luna.BUTTON_PRESSED_TOP, luna.BUTTON_PRESSED_BOTTOM)
        definitions = (
            down("face", stops, 2, height - 2)
            + edge_fade("shade", *luna.BUTTON_PRESSED_SHADE, 2)
            + edge_fade("light", *luna.BUTTON_PRESSED_LIGHT, right, from_right=True)
        )
        return definitions, "".join(box.format(f"url(#{name})") for name in ("face", "shade", "light"))
    lowest = len(luna.BUTTON_BOTTOM_ROWS)
    stops = spread_stops(luna.BUTTON_GRADIENT, 0.5, tall - lowest - 0.5, tall)
    stops += edge_stops(tall, (), luna.BUTTON_BOTTOM_ROWS)
    definitions = down("face", stops, 2, height - 2) + edge_fade(
        "shade", "#3c2810", (0.055, 0.024, 0.005, 0), right, from_right=True
    )
    shapes = "".join(box.format(f"url(#{name})") for name in ("face", "shade"))
    rings = {
        "default": (
            luna.DEFAULT_RING_TOP,
            luna.DEFAULT_RING_BOTTOM,
            tuple(enumerate(luna.DEFAULT_RING_SIDES)),
        ),
        "hover": (luna.HOVER_RING_LIGHT, luna.HOVER_RING_DARK, luna.HOVER_RING_SIDES),
    }
    if state not in rings:
        return definitions, shapes
    ring, ring_shapes = button_ring(*rings[state])
    return definitions + ring, shapes + ring_shapes


def button_art(state):
    width, height = BUTTON_SIZE
    definitions, face = button_face(state)
    rim_definitions, rim = ("", "") if state == "disabled" else button_rim()
    outline = f'x="1.5" y="1.5" width="{width - 3}" height="{height - 3}" rx="{luna.BUTTON_RADIUS}"'
    border = luna.BUTTON_BORDER_DISABLED if state == "disabled" else luna.BUTTON_BORDER
    return (
        f'<defs>{definitions}{rim_definitions}<clipPath id="body"><rect {outline}/></clipPath></defs>{rim}'
        f'<g clip-path="url(#body)">{face}</g><rect {outline} fill="none" stroke="{border}"/>'
    )


BUTTON_SELECTORS = {
    "normal": "{0}",
    "default": "{0}.default, {0}:focus",
    "hover": "{0}:hover",
    "pressed": "{0}:active, {0}:checked, {0}:active:hover",
    "disabled": "{0}:disabled",
}


def button_css(gtk3):
    def face(state):
        original = originals.box("button", originals.BUTTON_FRAMES[state], height=BUTTON_SIZE[1], gtk3=gtk3)
        return originals.scaled_css(original, cut(button_art(state), BUTTON_SIZE, (6, 6, 6, 6)))

    return "".join(
        rule(selector.format(PUSH_BUTTON), {**BARE, **face(state)}) for state, selector in BUTTON_SELECTORS.items()
    ) + (
        rule(PUSH_BUTTON, {**EMPTY, "color": INK, "padding": "0 4px 1px"})
        + rule(f"{PUSH_BUTTON}:disabled", {"color": luna.DISABLED_TEXT})
    )


TOOL_SIZE = (20, 23)
# Windows shows a button that is held or switched on over one that is only hovered: the later rule wins.
TOOL_SELECTORS = {
    "hover": ":hover",
    "checked": ":checked",
    "checked-hover": ":checked:hover",
    "pressed": ":active",
}


def tool_button_art(state):
    width, height = TOOL_SIZE
    border, top, bottom = widgets.TOOL_FACES[state]
    outline = f'x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="{widgets.TOOL_RADIUS - 0.5}"'
    face = down("face", edge_stops(height - 2, top, bottom), 1, height - 1)
    return f'<defs>{face}</defs><rect {outline} fill="url(#face)" stroke="{border}"/>'


def tool_button_css(gtk3):
    """The face a flat button and a toolbar's button show under the pointer, held down or switched on."""

    def face(state):
        original = originals.box("tool-button", originals.TOOL_FRAMES[state], gtk3=gtk3)
        return originals.scaled_css(original, cut(tool_button_art(state), TOOL_SIZE, (4, 4, 4, 4), lap=1))

    return "".join(
        rule(
            ", ".join(f"{button}:not(.titlebutton){pseudo}" for button in ("button.flat", "toolbar button")),
            {**face(state), "border-color": "transparent", "border-radius": "0", "box-shadow": "none"},
        )
        for state, pseudo in TOOL_SELECTORS.items()
    ) + ("" if gtk3 else breadcrumb_css())


def breadcrumb_css():
    """GNOME Files' address bar keeps the theme's own faces, which this sheet would otherwise cover."""
    crumb = ".nautilus-window .nautilus-pathbar button.flat"
    return "".join(
        rule(f"{crumb}{pseudo}", {"background": face, "box-shadow": ring})
        for pseudo, face, ring in (
            (":checked", "transparent", "none"),
            (":hover", "#eff5fb", "inset 0 0 0 1px #a2bfd9"),
            (":active", "#d2e2f3", "inset 0 0 0 1px #7f9db9"),
        )
    )


def entry_css(gtk3):
    field, plain = framed(luna.FIELD_BORDER, ("#FFFFFF", 1)), framed(luna.FIELD_BORDER, (FACE, 1))
    return (
        (rule("entry", {"-GtkEntry-invisible-char": str(ord("\u25cf"))}) if gtk3 else "")
        + rule("entry", {**BARE, **EMPTY, **field, "color": INK, "padding": "2px 3px 5px"})
        + rule("entry:disabled", {**BARE, **plain, "color": DISABLED_INK})
        + rule("entry.chicago95-read-only:not(:disabled)", {**BARE, **plain})
    )


def drop_tile(state):
    """A drop-down's button: the tile stretches with its box, the chevron stays in the middle."""
    body = inner_svg(tiles.tile_svg("tile", state, 15, 17))
    kind, direction, _, _ = tiles.drop_chevron(15, 17)
    chevron = svg_image(9, 6, tiles.chevron_shape(kind, direction, 0, 0, tiles.TILE_INKS[state]))
    drawing = [
        (chevron, f"{far('x', 5)} calc(50% + 0.5px)", "9px 6px"),
        (svg_image(15, 17, body), f"{far('x', 2)} 2px", f"15px {span('y', 4)}"),
    ]
    index = originals.STATE_FRAMES[state]
    original = [
        originals.whole("combo-arrow", index, f"{far('x', 5)} 50%"),
        originals.fitted("combo-button", index, f"{far('x', 1)} 1px", (17, 19), f"17px {span('y', 2)}"),
    ]
    return originals.scaled(original, drawing)


def combo_box(state):
    if state != "disabled":
        return stacked(drop_tile(state), framed(luna.FIELD_BORDER, ("#FFFFFF", 1)))
    field = [
        (solid(luna.FIELD_DISABLED_FILL), "2px 2px", f"{span('x', 21)} {span('y', 4)}"),
        (solid(luna.FIELD_DISABLED_RING), "1px 1px", f"{span('x', 19)} {span('y', 2)}"),
    ]
    return stacked([*drop_tile(state), *field], framed(luna.FIELD_BORDER_DISABLED, ("#FFFFFF", 1)))


def combo_css(gtk3):
    combo = "combobox > box > button.combo:only-child" if gtk3 else "dropdown > button.toggle"
    rules = [
        rule(
            f"{combo}{state}, {combo}:checked" if state == ":active" else f"{combo}{state}",
            {**BARE, **combo_box(name)},
        )
        for state, name in STATES.items()
    ]
    rules.append(
        rule(
            combo,
            {
                **EMPTY,
                "min-height": "13px",
                "padding": "3px 17px 3px 3px" if gtk3 else "3px 19px 5px 2px",
                "color": INK,
            },
        )
    )
    rules.append(rule(f"{combo}:disabled, {combo}:disabled label, {combo}:disabled cellview", {"color": DISABLED_INK}))
    arrow = {"background": "none", "-gtk-icon-source": "none", "min-width": "0", "min-height": "0"}
    owner = "combobox" if gtk3 else "dropdown"
    rules.append(rule(f"{combo} > box > arrow, {owner}:disabled > {combo.split(' > ', 1)[1]} > box > arrow", arrow))
    return "".join(rules)


def check_face(state, mark):
    side = luna.INDICATOR_SIZE
    disabled = state == "disabled"
    colours = {
        "disabled": (luna.INDICATOR_FILL_DISABLED,) * 2,
        "pressed": luna.INDICATOR_FILL_PRESSED,
    }.get(state, luna.INDICATOR_FILL_SELECTED if mark and state == "normal" else luna.INDICATOR_FILL)
    # The fill runs down the diagonal of the well, one colour a row of the diagonal.
    stops = [(index / (len(colours) - 1), colour) for index, colour in enumerate(colours)]
    border = luna.INDICATOR_BORDER_DISABLED if disabled else luna.INDICATOR_BORDER
    ink = luna.INDICATOR_MARK_DISABLED if disabled else luna.INDICATOR_MARK
    body = (
        f"<defs>{ramp('well', stops, 'x1="2.5" y1="2.5" x2="10.5" y2="10.5"')}</defs>"
        f'<rect width="{side}" height="{side}" fill="{border}"/>'
        f'<rect x="1" y="1" width="{side - 2}" height="{side - 2}" fill="url(#well)"/>'
    )
    if state == "hover":
        glow = [(index / (len(luna.INDICATOR_GLOW) - 1), colour) for index, colour in enumerate(luna.INDICATOR_GLOW)]
        centre = luna.INDICATOR_HOVER_CENTRE_SELECTED if mark else luna.INDICATOR_HOVER_CENTRE
        body += (
            f"<defs>{ramp('glow', glow, 'x1="1.5" y1="1.5" x2="11.5" y2="11.5"')}</defs>"
            f'<rect x="1" y="1" width="{side - 2}" height="{side - 2}" fill="url(#glow)"/>'
        )
        if mark == ":checked":
            reach = luna.INDICATOR_HOVER_LIGHT[-1][0]
            light = [(radius / reach, "#ffffff", opacity) for radius, opacity in luna.INDICATOR_HOVER_LIGHT]
            lit_from = luna.INDICATOR_HOVER_LIT_FROM
            place = f'gradientUnits="userSpaceOnUse" cx="{lit_from}" cy="{lit_from}" r="{reach}"'
            body += (
                f"<defs>{tiles.gradient('light', light, place, kind='radial')}</defs>"
                f'<rect x="1" y="1" width="{side - 2}" height="{side - 2}" fill="url(#light)"/>'
            )
        body += f'<rect x="3" y="3" width="{side - 6}" height="{side - 6}" fill="{centre}"/>'
    if state == "pressed":
        shade = [(at, colour) for at, colour in enumerate(luna.INDICATOR_MARK_PRESSED)]
        body += f"<defs>{ramp('ink', shade, 'x1="3" y1="3" x2="10" y2="10"')}</defs>"
        ink = "url(#ink)"
    if mark == ":checked":
        body += f'<g shape-rendering="crispEdges">{marks.tick_svg(side, ink)}</g>'
    if mark == ":indeterminate":
        opacity = marks.MIXED_OPACITY if state == "normal" else 1
        body += f'<rect x="3" y="3" width="7" height="7" fill="{ink}" fill-opacity="{opacity}"/>'
    return svg_image(side, side, body)


MARK_SELECTIONS = {"": "off", ":checked": "on", ":indeterminate": "mixed"}


def indicator_layers(kind, state, mark, drawing):
    side = luna.INDICATOR_SIZE
    index = originals.SELECTIONS[MARK_SELECTIONS[mark]] + originals.STATE_FRAMES[state]
    original, _, _ = originals.whole(kind, index, "0 0")
    images = [original, *[NOTHING] * (len(drawing) - 1)]
    return ", ".join(
        f"-gtk-scaled({image}, {layer}) 0 0 / {side}px {side}px no-repeat"
        for image, layer in zip(images, drawing, strict=True)
    )


def check_layer(state, mark):
    return indicator_layers("check", state, mark, [check_face(state, mark)])


def radio_face(state, checked):
    side = luna.INDICATOR_SIZE
    face = "checked" if checked and state == "normal" else state
    layers = [svg_image(side, side, inner_svg(marks.soft_radio_face_svg(face, side)))]
    if checked:
        layers.insert(0, svg_image(side, side, inner_svg(marks.soft_radio_mark_svg(state, side))))
    return indicator_layers("radio", state, checked, layers)


def indicator_css(gtk3):
    side = f"{luna.INDICATOR_SIZE}px"
    box = {**BARE, "min-width": side, "min-height": side, "padding": "0", "margin": "0", "-gtk-icon-source": "none"}
    rules = [
        rule("checkbutton", {"padding": "0"} if gtk3 else {"padding": "0", "border-spacing": "3px"}),
        rule("checkbutton > label", {"margin": "0", "padding": "0 0 0 3px" if gtk3 else "0"}),
    ]
    for kind, selections, art in (
        ("check", ("", ":checked", ":indeterminate"), check_layer),
        ("radio", ("", ":checked"), radio_face),
    ):
        owner = f"{'radiobutton' if gtk3 and kind == 'radio' else 'checkbutton'}"
        rules.append(rule(", ".join(f"{owner} > {kind}{mark}" for mark in selections), box))
        rules += [
            rule(
                f"{owner}{pseudo} > {kind}{mark}, {owner} > {kind}{mark}{pseudo}",
                {"background": art(state, mark)},
            )
            for pseudo, state in STATES.items()
            for mark in selections
        ]
    return "".join(rules)


def spin_css(gtk3):
    editor = f"{SPIN} > spinbutton:not(.vertical)"
    button = f"{SPIN} > box > button"
    bare = {**BARE, **EMPTY, "background": "none", "padding": "0", "margin": "0"}
    text = f"{editor} > {'entry' if gtk3 else 'text'}"
    plate = [(solid("#FFFFFF"), f"{far('x', 1)} 1px", f"17px {span('y', 2)}")]
    rules = [
        rule(SPIN, {**BARE, **framed(luna.FIELD_BORDER, ("#FFFFFF", 1))}),
        rule(f"{SPIN}:disabled", {**BARE, **stacked(plate, framed(luna.FIELD_BORDER, (FACE, 1)))}),
        rule(f"{editor}, {editor}:disabled", {**bare, "color": INK}),
        rule(
            f"{editor} > button, {editor} > button:disabled",
            {**bare, "opacity": "0", "-gtk-icon-source": "none", "-gtk-icon-transform": "scale(0)"},
        ),
        rule(f"{editor} > button > image", {"min-width": "0", "min-height": "0", "opacity": "0"}),
        rule(f"{text}, {text}:disabled", {**bare, "padding": "1px 3px 6px 3px"}),
        rule(f"{editor}:disabled, {text}:disabled", {"color": DISABLED_INK}),
        rule(button, {**bare, "min-width": "18px"}),
    ]
    for pseudo, state in STATES.items():
        for name, top, bottom in (("up", 2, 0), ("down", 0, 2)):
            kind = f"spin-{name}"
            _, direction, _, row = tiles.spin_chevron(kind, 15, 10)
            arrow = svg_image(7, 4, tiles.chevron_shape("narrow", direction, 0, 0, tiles.TILE_INKS[state]))
            tile = svg_image(15, 10, inner_svg(tiles.tile_svg(kind, state, 15, 10)))
            drawing = [
                (arrow, f"5px {top + row}px", "7px 4px"),
                (tile, f"1px {top}px", f"15px {span('y', top + bottom)}"),
            ]
            index, start = originals.STATE_FRAMES[state], top // 2
            original = [
                originals.whole(f"{kind}-arrow", index, f"5px {start + 2}px"),
                originals.fitted(kind, index, f"0 {start}px", (17, 11), f"17px {span('y', 1)}"),
            ]
            layers = originals.scaled(original, drawing)
            rules.append(rule(f"{button}.{name}{pseudo}", {**BARE, **layers_css(layers)}))
    return "".join(rules)


def progress_art(width):
    """The trough: a grey frame, its inner shadow at the top and left, and a white well."""
    height = 17
    return (
        f'<rect width="{width}" height="{height}" rx="2.6" fill="#686868"/>'
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="1.6" fill="#efefef"/>'
        f'<path d="M2 1.5H{width - 2}M1.5 2V{height - 2}" fill="none" stroke="#bebebe"/>'
        f'<rect x="3" y="3" width="{width - 5}" height="{height - 5}" rx="1" fill="#ffffff"/>'
    )


def progress_chunks(level):
    """One block and the gap after it, along the way the bar fills."""
    chunk, gap = marks.PROGRESS_120_CHUNK, marks.PROGRESS_120_PERIOD - marks.PROGRESS_120_CHUNK
    clear = (0, 0, 0, 0)
    if level:
        rows = [[*row, *[clear] * gap] for row in originals.sized("progress-chunk", 0, chunk, 12)]
        return picture(rows), "0 0", f"{chunk + gap}px 12px"
    rows = [*[[clear] * 12] * gap, *originals.sized("progress-chunk-upright", 0, 12, chunk)]
    return picture(rows), "0 100%", f"12px {chunk + gap}px"


def progress_css(gtk3):
    period, chunk = marks.PROGRESS_120_PERIOD, marks.PROGRESS_120_CHUNK
    colours = ", ".join(f"{colour} {100 * position:g}%" for position, colour in marks.PROGRESS_120_RAMP)
    rules = []
    plain_gap = f"transparent {chunk}px, #ffffff {chunk}px"
    shaded_gap = f"transparent {chunk - 2}px, #f7f7f7 {chunk - 2}px, #f7f7f7 {chunk}px, #ffffff {chunk}px"
    # GTK 4 blurs a drawing it has to shrink: the upright trough's is narrower than the widget.
    for axis, across, travel, gap, padding, drawn in (
        ("horizontal", "bottom", "right", plain_gap, "3px 1px 3px 4px", 40),
        ("vertical", "right", "top", shaded_gap, "1px 3px 4px", 14),
    ):
        level = axis == "horizontal"
        original = (
            originals.box("progress-trough", 0, height=18, gtk3=gtk3)
            if level
            else originals.box("progress-trough-upright", 0, width=18, fixed="x")
        )
        trough = originals.scaled_css(original, cut(progress_art(drawn), (drawn, 17), (4, 4, 4, 4), lap=1))
        bar = f"progressbar.{axis} > trough"
        cross = {"min-height" if level else "min-width": "12px", "min-width" if level else "min-height": "0"}
        bands = f"repeating-linear-gradient(to {travel}, transparent 0, {gap}, #ffffff {period}px)"
        shading = f"linear-gradient(to {across}, {colours})"
        drawing = [(bands, "0 0", "100% 100%"), (shading, "0 0", "100% 100%")]
        fill = {
            **originals.scaled_css([progress_chunks(level)], drawing),
            "background-repeat": f"no-repeat, no-repeat, repeat-{'x' if level else 'y'}",
        }
        rules += [
            rule(bar, {**BARE, **cross, "padding": padding, "margin": "0", **trough}),
            rule(f"{bar} > progress", {**BARE, **cross, "padding": "0", "margin": "0", **fill}),
        ]
    return "".join(rules)


def original_stepper(level, forward, state, place, cross):
    direction = (("up", "down"), ("left", "right"))[level][forward]
    index = originals.SCROLL_ARROWS[direction] + originals.STATE_FRAMES[state]
    inset, length = originals.SCROLL_ARROW_PLACE, tiles.SCROLL_CROSS
    glyph = originals.frame("scroll-arrow", index)
    after = length - inset - len(glyph[0] if level else glyph)
    along = f"{inset}px" if place == "0" else f"calc(100% - {after}px)"
    size = (length, cross) if level else (cross, length)
    return [
        originals.whole("scroll-arrow", index, f"{along} {inset}px" if level else f"{inset}px {along}"),
        originals.fitted("scroll-button", index, f"{place} 0" if level else f"0 {place}", size),
    ]


def stepper_layers(level, forward, state, place="0"):
    """An arrow button at its place along the bar: it stretches across the bar, its chevron does not."""
    cross, end = tiles.SCROLL_CROSS, 4
    body = inner_svg(tiles.scroll_stepper_svg(level, forward, state, include_chevron=False))
    kind, direction, left, top = tiles.scroll_chevron(cross, level, forward)
    wide, tall = (6, 9) if level else (9, 6)
    chevron = svg_image(wide, tall, tiles.chevron_shape(kind, direction, 0, 0, tiles.TILE_INKS[state]))
    along, out = (left, top) if level else (top, left)
    offset = f"{along}px" if place == "0" else f"calc(100% - {cross - along - (wide if level else tall)}px)"
    layers = [(chevron, f"{offset} {out}px" if level else f"{out}px {offset}", f"{wide}px {tall}px")]
    axis = "y" if level else "x"
    for start, length, at, size in (
        (0, end, "0px", f"{end}px"),
        (cross - end, end, far(axis), f"{end}px"),
        (end, cross - 2 * end, f"{end - 1}px", span(axis, 2 * end - 2)),
    ):
        box, view = (
            ((cross, length), (0, start, cross, length)) if level else ((length, cross), (start, 0, length, cross))
        )
        image = svg_image(*box, body, view)
        layers.append(
            (image, f"{place} {at}", f"{cross}px {size}") if level else (image, f"{at} {place}", f"{size} {cross}px")
        )
    return layers


def scrollbar_css(gtk3):
    cross = tiles.SCROLL_CROSS
    rules = [rule("scrollbar, scrollbar > contents", {**BARE, "padding": "0", "margin": "0", "background": "none"})]

    def track_layers(level, state, depth):
        extent = (1, cross) if level else (cross, 1)
        drawing = [(svg_image(*extent, inner_svg(tiles.scroll_trough_svg(level))), "0 0", "100% 100%")]
        name = "scroll-track" if level else "scroll-track-upright"
        original = [originals.along(name, originals.STATE_FRAMES[state], depth, level=level, gtk3=gtk3)]
        return originals.scaled(original, drawing)

    def button_layers(level, forward, state, depth, place="0"):
        return originals.scaled(
            original_stepper(level, forward, state, place, depth), stepper_layers(level, forward, state, place)
        )

    if gtk3:
        steppers = {f"-GtkScrollbar-has-{way}-stepper": "true" for way in ("backward", "forward")}
        rules.append(rule("scrollbar", steppers))
    for axis in ("horizontal", "vertical"):
        level = axis == "horizontal"
        # A bar on its own is as thick as the control Windows gives it; one beside a view keeps the system metric.
        alone = f"scrollbar.{axis}" + (":not(.bottom):not(.top)" if level else ":not(.left):not(.right)")
        for bar, depth in ((f"scrollbar.{axis}", cross), (alone, cross + 1)):
            for pseudo, state in STATES.items():
                track = track_layers(level, "disabled" if state == "disabled" else "normal", depth)
                if gtk3:
                    rules += [
                        rule(
                            f"{bar} button.{name}{pseudo}",
                            {
                                **BARE,
                                "min-width": f"{cross}px",
                                "min-height": f"{cross}px",
                                "padding": "0",
                                "margin": "0",
                                "-gtk-icon-source": "none",
                                **layers_css([*button_layers(level, name == "down", state, depth), *track]),
                            },
                        )
                        for name in ("up", "down")
                    ]
                elif state in ("normal", "disabled"):
                    arrows = [
                        *button_layers(level, False, state, depth),
                        *button_layers(level, True, state, depth, "100%"),
                    ]
                    rules.append(
                        rule(
                            f"{bar}{pseudo} > range > trough",
                            {
                                **BARE,
                                "margin": "0",
                                "padding": f"0 {cross}px" if level else f"{cross}px 0",
                                **layers_css([*arrows, *track]),
                            },
                        )
                    )
                if gtk3 and state in ("normal", "disabled"):
                    rules.append(
                        rule(f"{bar}{pseudo} trough", {**BARE, "margin": "0", "padding": "0", **layers_css(track)})
                    )
                rules.append(scroll_thumb_css(bar, axis, pseudo, state, depth))
        rules.append(rule(f"{alone} slider", {f"min-{'height' if level else 'width'}": f"{cross + 1}px"}))
    return "".join(rules)


# XP leaves the grip out of a thumb under 17 pixels, which CSS cannot ask about. A strip of the thumb's own face lies
# over the grip and slides 13 pixels for each one the thumb grows: past its end at 17, over all of the grip before.
GRIP_COVER_LENGTH = 120
GRIP_COVER_SLOPE = 13
GRIP_COVER_OFFSET = 17 + GRIP_COVER_SLOPE * (GRIP_COVER_LENGTH - tiles.SCROLL_GRIPPED_LENGTH)


def grip_cover(level, art):
    slide = f"calc({GRIP_COVER_SLOPE * 100}% + {GRIP_COVER_OFFSET}px)"
    length = GRIP_COVER_LENGTH
    if level:
        face = f'<g transform="translate({-6 * length} -6) scale({length} 1)">{art}</g>'
        return svg_image(length, 8, face), f"{slide} 6px", f"{length}px 8px"
    face = f'<g transform="translate(-5 {-6 * length}) scale(1 {length})">{art}</g>'
    return svg_image(8, length, face), f"5px {slide}", f"8px {length}px"


def original_thumb(level, state, depth):
    turn, index = "" if level else "-upright", originals.STATE_FRAMES[state]
    name = f"scroll-thumb{turn}"
    face = (
        originals.box(name, index, height=depth, fixed="y", gtk3=True)
        if level
        else originals.box(name, index, width=depth, fixed="x", gtk3=True)
    )
    grip = originals.frame(f"scroll-grip{turn}", index)
    side = len(grip)
    start = (depth - side) // 2
    slide = f"calc({GRIP_COVER_SLOPE * 100}% + {GRIP_COVER_OFFSET}px)"
    if level:
        middle = [[row[11]] * GRIP_COVER_LENGTH for row in originals.sized(name, index, 22, depth)[start:][:side]]
        cover = picture(middle), f"{slide} {start}px", f"{GRIP_COVER_LENGTH}px {side}px"
    else:
        middle = [originals.sized(name, index, depth, 22)[11][start:][:side]] * GRIP_COVER_LENGTH
        cover = picture(middle), f"{start}px {slide}", f"{side}px {GRIP_COVER_LENGTH}px"
    place = f"50% {start}px" if level else f"{start}px 50%"
    return [cover, originals.whole(f"scroll-grip{turn}", index, place), *face]


def scroll_thumb_css(bar, axis, pseudo, state, depth):
    level, cross, length = axis == "horizontal", tiles.SCROLL_CROSS, 12
    slot = f"{bar} slider{pseudo}"
    if state == "disabled":
        return rule(f"{slot}, {bar}:disabled slider", {"opacity": "0", "background": "none"})
    art = inner_svg(tiles.scroll_thumb_svg(level, length, state, include_grip=False))
    extent = (length, cross) if level else (cross, length)
    grip_extent = (8, 7) if level else (7, 8)
    grip = svg_image(*grip_extent, inner_svg(tiles.scroll_grip_svg(level, state)))

    width, height = (8, cross) if level else (cross, 8)
    box = {"min-width": f"{width}px", "min-height": f"{height}px"}
    place = "50% 6px" if level else "5px 50%"
    *edges, face = cut(art, extent, (4, 4, 4, 4), lap=1)
    layers = [*edges, grip_cover(level, art), (grip, place, "{}px {}px".format(*grip_extent)), face]
    art_layers = originals.scaled(original_thumb(level, state, depth), layers)
    return rule(slot, {**BARE, "padding": "0", "margin": "0", **box, **layers_css(art_layers)})


def groove_layers(axis, down=0, before=0, after=0):
    """A track bar's groove in a box longer than it by the room before and after it."""
    level = axis == "horizontal"
    along = "x" if level else "y"
    edge, face, light = slider.GROOVES[axis]

    def placed(position, length, thickness, row=0):
        place, size = (position, f"{down + row}px"), (length, f"{thickness}px")
        return " ".join(place if level else place[::-1]), " ".join(size if level else size[::-1])

    return [
        (solid(slider.GROOVE_END_GLINT), *placed(far(along, after), "1px", 4)),
        (solid(edge), *placed(f"{before}px", "1px", 3)),
        *(
            (solid(colour), *placed(f"{before}px", span(along, before + after), 1, row))
            for row, colour in enumerate((edge, *face, light))
        ),
    ]


def slider_css(gtk3):
    """The track bar: its groove eight pixels inside both ends, its thumb two from the leading edge."""
    hidden = {**BARE, **EMPTY, "background": "none", "margin": "0", "padding": "0"}
    child = " " if gtk3 else " > "
    fills = f"scale{child}highlight, scale{child}fill, scale > trough > highlight, scale > trough > fill"
    rules = [rule(fills, hidden)]
    inset, lead = slider.TRACK_INSETS[slider.THUMB_SIZE]
    thumb_across, thumb_along = slider.THUMB_SIZE
    groove_row = lead + 8
    for axis in ("horizontal", "vertical"):
        level = axis == "horizontal"

        cross, length = ("min-height", "min-width") if level else ("min-width", "min-height")

        trough = f"scale.{axis}{child}trough"
        far_room = thumb_along - groove_row
        room = (groove_row, inset, far_room, inset) if level else (inset, far_room, inset, groove_row)

        # GTK 4 rounds the thumb's place down where Windows rounds to the nearest pixel: its trough is one longer.
        longer = 0 if gtk3 else 1
        padding = " ".join(f"{side - longer * (at == (1 if level else 2))}px" for at, side in enumerate(room))
        rules += [
            rule(f"scale.{axis}", {**EMPTY, "margin": "0", "padding": padding}),
            rule(
                trough,
                {
                    **BARE,
                    "margin": "0",
                    "padding": "0",
                    cross: "4px",
                    length: "0",
                    **originals.scaled_css(
                        originals.box(
                            "slider-track",
                            0,
                            **({"height": 4, "fixed": "y"} if level else {"width": 4, "fixed": "x"}),
                            room=(0, longer, 0, 0) if level else (0, 0, 0, longer),
                        ),
                        groove_layers(axis, after=longer),
                    ),
                },
            ),
        ]
        if gtk3:
            # GTK 3 centres its thumb on the ends of the trough's content, which stops half a thumb short of the groove.
            half = "0 5px 0 6px" if level else "5px 0 6px"
            rules.append(rule(trough, {"padding": half}))
        # The marks already keep clear of the thumb, so nothing is left to reserve on their side.
        for marks_class, side in (("before", 0 if level else 3), ("after", 2 if level else 1)):
            edge = ("top", "right", "bottom", "left")[side]
            rules.append(rule(f"scale.{axis}.marks-{marks_class}", {f"padding-{edge}": f"{lead}px"}))
        size = (thumb_across, thumb_along) if level else (thumb_along, thumb_across)
        reach, reach_before = ("-8px 0 -9px", "-9px 0 -8px") if level else ("0 -9px 0 -8px", "0 -8px 0 -9px")
        for pseudo, state in STATES.items():
            for marks_class, point, turn in (
                ("", "after", ""),
                (".marks-before:not(.marks-after)", "before", "-before"),
                (".marks-before.marks-after", None, "-both"),
            ):
                drawing = svg_image(*size, inner_svg(slider.thumb_svg(level, state, point)))
                name = f"slider-thumb{'' if level else '-upright'}{turn}"
                original, _, _ = originals.whole(name, originals.THUMB_FRAMES[state], "0 0")
                art = f"-gtk-scaled({original}, {drawing})"
                rules.append(
                    rule(
                        f"scale.{axis}{marks_class}{child}trough{child}slider{pseudo}",
                        {
                            **BARE,
                            "padding": "0",
                            cross: f"{thumb_along}px",
                            length: f"{thumb_across}px",
                            "margin": reach_before if point == "before" else reach,
                            "background": f"{art} 0 0 / {size[0]}px {size[1]}px no-repeat",
                        },
                    )
                )
    return "".join(rules)


def group_css():
    radius, side = luna.GROUP_RADIUS, 40
    frame = (
        f'<rect x="0.5" y="0.5" width="{side - 1}" height="{side - 1}" rx="{radius}" fill="none" '
        f'stroke="{luna.GROUP_FRAME}"/>'
    )
    drawing = cut(frame, (side, side), (6, 6, 6, 6), (0, 6, 0, 0))
    layers = originals.scaled(originals.box("group", 0, room=(0, 0, 6, 0)), drawing)
    return (
        rule("frame", {**BARE, **layers_css(layers)})
        + rule("frame > border", {"border": "none"})
        + rule(
            "frame > label, frame > label:disabled",
            {
                "color": luna.GROUP_TITLE,
                "margin": "0 0 0 7px",
                "padding": "0 2px",
                "background-color": FACE,
                "text-shadow": "none",
            },
        )
    )


TAB_STRIP = 20
PAGE = "notebook > header.top"


def selected_tab_art():
    width, height, radius = 53, 21, len(luna.TAB_SELECTED_TOP)
    cap = edge_stops(radius, luna.TAB_SELECTED_TOP, ())
    return (
        f"<defs>{down('cap', cap, 0, radius)}</defs>"
        f'<path d="M0 {radius}q0 {-radius} {radius} {-radius}H{width - radius}q{radius} 0 {radius} {radius}Z" '
        f'fill="url(#cap)"/>'
        f'<rect y="{radius}" width="{width}" height="{height - radius}" fill="{luna.TAB_BORDER}"/>'
        f'<rect x="1" y="{radius}" width="{width - 2}" height="{height - radius}" fill="{luna.TAB_SELECTED_FILL}"/>'
    ), (width, height)


def resting_tab_art():
    width, height, radius = 49, 18, luna.TAB_RADIUS
    face = [*edge_stops(height - 1, luna.TAB_GRADIENT[:6], [luna.TAB_GRADIENT[-1], luna.TAB_BOTTOM_ROW])]
    outline = f'x="0.5" y="0.5" width="{width - 1}" height="{height + 4}" rx="{radius}"'
    return (
        f"<defs>{down('face', face, 1, height)}{edge_fade('shade', *luna.TAB_EDGE_SHADE, width - 1, from_right=True)}"
        "</defs>"
        f'<rect {outline} fill="url(#face)"/><rect {outline} fill="url(#shade)"/>'
        f'<rect {outline} fill="none" stroke="{luna.TAB_TOP_BORDER}"/>'
    ), (width, height)


def original_selected_tab():
    """The page's edge shows in both lower corners."""
    corners = [(solid(luna.TAB_BORDER), f"{side} 100%", "1px 1px") for side in ("0", "100%")]
    return [*corners, *originals.box("tab", 2)]


def original_resting_tab(name, *, covered):
    """A tab two pixels lower, whose first two pixels a selected one before it may cover."""
    left, *margins = originals.PARTS[name].margins
    rows = [row[covered:] for row in originals.frame(name, 0)]
    return nine(rows, (left - covered, *margins), room=(covered, 0, 2, 0))


def original_page(strip):
    """Its middle is dithered by one level both ways. A smooth picture turns to the next level where Windows does, and
    the bands under it hold the ends that GTK 3 fades."""
    left, right, top, bottom = originals.PARTS["tab-page"].margins
    middle = [row[left:-right] for row in originals.frame("tab-page", 0)[top:-bottom]]
    place = f"{left}px {strip + top}px", f"{span('x', left + right)} {span('y', strip + top + bottom)}"
    return [(picture(middle), *place), *originals.box("tab-page", 0, room=(0, 0, strip, 0))]


def notebook_css():
    """Tabs two pixels inside the control; the selected one grows over both neighbours and the page's edge."""
    strip = TAB_STRIP
    outer, inner = luna.TAB_PAGE_SHADOW
    start, end = (100 * at for at in luna.TAB_PAGE_FADE)
    top, bottom = luna.TAB_PAGE_FILL
    page = [
        (
            f"linear-gradient(to bottom, {top} {start:g}%, {bottom} {end:g}%)",
            f"2px {strip + 1}px",
            f"{span('x', 6)} {span('y', strip + 5)}",
        ),
        (solid(luna.TAB_PAGE_EDGE), f"1px {strip + 1}px", f"{span('x', 4)} {span('y', strip + 4)}"),
        (solid(luna.TAB_BORDER), f"0 {strip}px", f"{span('x', 2)} {span('y', strip + 2)}"),
        (solid(outer), f"0 {strip}px", f"{span('x', 1)} {span('y', strip + 1)}"),
        (solid(inner), f"0 {strip}px", f"100% {span('y', strip)}"),
    ]
    tab = f"{PAGE} > tabs > tab"
    resting, resting_size = resting_tab_art()
    selected, selected_size = selected_tab_art()
    lip = [(solid(luna.TAB_LIP), f"{far('x')} 2px", f"2px {span('y', 2)}")]
    cuts = (4, 4, 5, 2)

    def tab_after(near, last, name="tab"):
        # The gap XP leaves before the next tab, or the page's lip after the last one.
        far_side = 2 if last else 1
        layers = cut(resting, resting_size, cuts, (0, 2, far_side, 0))
        if near:
            # The selected tab before this one covers its first two pixels.
            layers = [
                (svg_image(2, 4, resting, (2, 0, 2, 4)), "2px 2px", "2px 4px"),
                (svg_image(2, 12, resting, (2, 4, 2, 12)), "2px 6px", f"2px {span('y', 8)}"),
                (svg_image(2, 2, resting, (2, 16, 2, 2)), f"2px {far('y')}", "2px 2px"),
                *(layer for layer in layers if not layer[1].startswith("0px ")),
            ]
        name = "tab-last" if last else name
        return originals.scaled_css(
            original_resting_tab(name, covered=2 if near else 0), [*layers, *(lip if last else [])]
        )

    plain = {**BARE, **EMPTY, "color": INK}
    return (
        rule(
            "notebook, notebook.frame",
            {
                **BARE,
                "padding": "0",
                **originals.scaled_css(original_page(strip), page),
            },
        )
        + rule(PAGE, {**BARE, **EMPTY, "background": "none", "margin": "0", "padding": "0 0 0 2px"})
        + rule(f"{PAGE} > tabs", {"margin": "0", "padding": "0"})
        + rule("notebook > stack, notebook > stack:not(:only-child)", {"background": "none", "border": "none"})
        + rule(tab, {**plain, "margin": "0", "padding": "3px 6px 2px", **tab_after(False, False)})
        + rule(f"{tab}:first-child", tab_after(False, False, "tab-first"))
        + rule(f"{tab}:last-child", {"padding": "3px 6px 2px", **tab_after(False, True)})
        + rule(f"{tab}:checked + tab", tab_after(True, False))
        + rule(f"{tab}:checked + tab:last-child", tab_after(True, True))
        + rule(
            f"{tab}:checked, {tab}:checked:last-child",
            {
                **plain,
                "margin": "0 -2px -1px",
                "padding": "2px 8px 4px",
                **originals.scaled_css(original_selected_tab(), cut(selected, selected_size, (4, 4, 4, 1))),
            },
        )
        + rule(f"{tab}:checked:last-child", {"margin": "0 0 -1px -2px"})
        + rule(f"{tab} > label", {"padding": "0", "margin": "0", "min-height": "0", "font-weight": "normal"})
    )


def header_rows(face, inset=0, rows=luna.HEADER_BOTTOM_ROWS):
    """The report header's flat face over its three shaded rows."""
    width, top = span("x", 2 * inset), inset + luna.HEADER_HEIGHT - len(rows)
    lowest = [(solid(colour), f"{inset}px {top + index}px", f"{width} 1px") for index, colour in enumerate(rows)]
    return [*lowest, (solid(face), f"{inset}px {inset}px", f"{width} {luna.HEADER_HEIGHT}px")]


def pressed_header():
    """The sunken section: a dark line around a face shaded from the top and the left."""
    fills = [*luna.HEADER_PRESSED_SHADES, luna.HEADER_FACE_PRESSED]
    layers = [
        (solid(colour), f"{inset}px {inset}px", f"{span('x', inset + 1)} {span('y', inset + 1)}")
        for inset, colour in enumerate(fills, 1)
    ]
    return layers_css([*layers[::-1], (solid(luna.HEADER_PRESSED_LINE), "0 0", "100% 100%")])


def header_states(button):
    hot = header_rows(luna.HEADER_FACE_HOVER, rows=luna.HEADER_HOVER_ROWS)
    hovered = f"{button}:hover:not(:active):not(:checked)"
    return rule(hovered, layers_css(hot)) + rule(f"{button}:active", pressed_header())


def header_button(face=luna.HEADER_FACE, *, ended=True):
    dark, light = luna.HEADER_SEPARATOR
    separator = [
        (solid(light), f"{far('x')} 3px", "1px 17px"),
        (solid(dark), f"{far('x', 1)} 3px", "1px 17px"),
    ]
    return {
        **BARE,
        **EMPTY,
        "min-height": f"{luna.HEADER_HEIGHT}px",
        "padding": "0 11px 0 9px",
        "margin": "0",
        "color": INK,
        "font-weight": "normal",
        **layers_css([*(separator if ended else []), *header_rows(face)]),
    }


def view_css(gtk3):
    row, text = "list > row", "textview.view"
    framed_view = framed(luna.FIELD_BORDER, ("#FFFFFF", 1))
    return "".join(
        (
            f"@define-color border_shade {widgets.TREE_LINE};\n",
            rule("list", {**BARE, "padding": "2px", **framed_view}),
            rule(row, {**BARE, "min-height": "0", "padding": "0 2px", "margin": "0"}),
            rule(f"{row}:selected", {"background": SELECTION, "color": "#FFFFFF"}),
            rule(text, {**BARE, "padding": "3px 3px 2px", **framed_view}),
            rule(f"{text}:disabled", {**framed(luna.FIELD_BORDER, (FACE, 1)), "color": DISABLED_INK, "opacity": "1"}),
            rule(f"{text} > text", {"background": "none", "color": INK}),
            rule(f"{text} > text:disabled", {"background": "none", "color": DISABLED_INK, "opacity": "1"}),
            rule(
                "scrolledwindow.frame",
                {**BARE, "border": f"1px solid {luna.FIELD_BORDER}", "padding": "1px", "background": "#FFFFFF"},
            ),
            tree_view_css() if gtk3 else list_view_css(),
        )
    )


def tree_view_css():
    header, caption = "treeview.view header button", "treeview.view.chicago95-caption-tree"
    return (
        "".join(
            f"@define-color {name} {colour};\n"
            for name, colour in (
                ("theme_selected_bg_color", SELECTION),
                ("bg_color", FACE),
                ("theme_base_color", "#FFFFFF"),
                ("theme_fg_color", INK),
            )
        )
        + rule("treeview.view", {**BARE, **EMPTY, "padding": "0"})
        + rule(
            "treeview.view",
            {"-GtkTreeView-vertical-separator": "0", "-GtkTreeView-horizontal-separator": "4", "color": INK},
        )
        + rule(f"{header}, {header}:not(:active):not(:checked), {header}:hover", header_button())
        + header_states(header)
        + rule(
            f"{header}.filler:not(:active):not(:checked)",
            layers_css(header_rows(luna.HEADER_BLANK_FACE)),
        )
        + rule("treeview.view:selected:not(:focus)", {"background-color": FACE, "color": INK})
        + rule(f"{caption}:selected, {caption}:selected:not(:focus)", {"background-color": "#FFFFFF", "color": INK})
        + rule(f"{caption}.expander:checked, {caption}.expander:not(:checked)", {"-gtk-icon-source": "none"})
    )


def branch_box(expanded):
    original, _, _ = originals.whole("tree-expander", int(expanded), "0 0")
    return f"-gtk-scaled({original}, {drawn_branch_box(expanded)})"


def drawn_branch_box(expanded):
    side = widgets.BRANCH_SIZE
    across, down_to = (1 + reach for reach in widgets.BRANCH_SLANT)
    face = ramp("face", widgets.BRANCH_FACE, f'x1="1" y1="1" x2="{across}" y2="{down_to}"')
    bars = '<rect x="2" y="4" width="5" height="1"/>'
    if not expanded:
        bars += '<rect x="4" y="2" width="1" height="5"/>'
    return svg_image(
        side,
        side,
        f'<defs>{face}</defs><rect x="0.5" y="0.5" width="8" height="8" rx="{widgets.BRANCH_RADIUS}" '
        f'fill="url(#face)" stroke="{widgets.BRANCH_BORDER}"/>{bars}',
    )


def list_view_css():
    """The tree's branch guides are part of its rows; a selection without the focus greys the caption alone."""
    view = ":not(columnview) > listview.view:not(.navigation-sidebar)"
    tree, table = f"{view} > row > treeexpander", "columnview.view:not(.navigation-sidebar)"
    expander, dot = f"{tree} > expander", widgets.TREE_LINE
    indent = {
        **EMPTY,
        "min-width": f"{luna.TREE_INDENT}px",
        "margin": "0",
        "padding": "0",
        "border": "none",
        "-gtk-icon-source": "none",
    }

    def dots(direction):
        return f"repeating-linear-gradient(to {direction}, {dot} 0 1px, transparent 1px 2px)"

    def marked(expanded):
        return layers_css([(branch_box(expanded), "5px 4px", "9px 9px"), (solid(dot), "4px 8px", "1px 1px")])

    blank = luna.HEADER_BLANK_FACE
    return "".join(
        (
            rule(
                f"{view}, {table}",
                {**BARE, "background": "#FFFFFF", "border": f"1px solid {luna.FIELD_BORDER}", "padding": "1px"},
            ),
            rule(f"popover {view.split(' > ')[1]}", {"border": "none", "padding": "0"}),
            rule(view, {"padding": "1px 1px 1px 4px"}),
            rule(f"{view} > row", {**BARE, "min-height": "16px", "padding": "0", "margin": "0"}),
            rule(f"{view} > row:selected", {"color": INK, "background": "none"}),
            rule(tree, {"border-spacing": "0"}),
            rule(f"{tree} > label", {"padding": "0 2px", "min-height": "16px"}),
            rule(f"{view} > row:selected > treeexpander > label", {"background-color": SELECTION, "color": "#FFFFFF"}),
            rule(
                f"{view}:not(:focus-within) > row:selected > treeexpander > label",
                {"background-color": FACE, "color": INK},
            ),
            rule(f"{tree} > indent, {expander}", indent),
            rule(expander, marked(False)),
            rule(f"{expander}:checked", marked(True)),
            rule(
                f"{tree} > indent:not(:first-child):nth-last-child(2)",
                layers_css([(dots("right"), "9px 8px", "9px 1px"), (dots("bottom"), "9px 0", "1px 9px")]),
            ),
            rule(table, layers_css([*header_rows(blank, 2), (solid("#FFFFFF"), "0 0", "100% 100%")])),
            rule(f"{table} > header", {**BARE, **EMPTY, "padding": "0", "background": "none"}),
            rule(f"{table} > header > button", header_button()),
            header_states(f"{table} > header > button"),
            rule(f"{table} > header > button label", {"margin": "0", "padding": "0", "font-weight": "normal"}),
            rule(f"{table} > listview", {**BARE, "padding": "0", "background": "none"}),
            rule(f"{table} > listview > row", {**BARE, "min-height": "14px", "padding": "0"}),
            rule(f"{table} > listview > row > cell", {**BARE, "min-height": "0", "padding": "0 6px"}),
        )
    )


def status_glow():
    width = widgets.STATUS_GLOW[-1][0]
    height = 20
    shares = [
        ((row if row > 0 or index == 0 else height + row) / height, "#ffffff", share)
        for index, (row, share) in enumerate(widgets.STATUS_GLOW_BY_ROW)
    ]
    light = [(at / width, "#f2f5f8", opacity) for at, opacity in widgets.STATUS_GLOW]
    area = f'width="{width}" height="{height}"'
    return svg_image(
        width,
        height,
        f"<defs>{along('light', light, 0, width)}{down('share', shares, 0, height)}"
        f'<mask id="fade"><rect {area} fill="url(#share)"/></mask></defs>'
        f'<rect {area} fill="url(#light)" mask="url(#fade)"/>',
    )


def status_css(gtk3):
    bar = ".statusbar, statusbar > box, statusbar > frame"
    tint = ", ".join(
        f"rgba({red}, {green}, {blue}, {alpha / 255:.3f}) {at}px"
        for at, (red, green, blue, alpha) in widgets.STATUS_120_END_TINT
    )
    shade = f"linear-gradient(to bottom, {', '.join(widgets.STATUS_SEPARATOR_SHADE)})"
    pane = ".statusbar > .status-pane"
    return (
        rule(
            bar,
            originals.scaled_css(
                originals.box("status-bar", 0, height=20, gtk3=gtk3),
                [
                    (f"linear-gradient(to left, {tint})", f"{far('x')} 0", "13px 100%"),
                    (status_glow(), "0 0", f"{widgets.STATUS_GLOW[-1][0]}px 100%"),
                    (css_edge_gradient(20, widgets.STATUS_TOP_ROWS, widgets.STATUS_BOTTOM_ROWS), "0 0", "100% 100%"),
                ],
            ),
        )
        + rule(
            f"{pane}, {pane}:not(:last-child)",
            originals.scaled_css(
                [originals.fitted("status-pane", 0, f"{far('x')} 2px", (3, 18), f"3px {span('y', 2)}")],
                [
                    (solid("#FFFFFF"), f"{far('x')} 4px", f"1px {span('y', 6)}"),
                    (shade, f"{far('x', 1)} 4px", f"1px {span('y', 6)}"),
                ],
            ),
        )
        + rule(f"{pane}:not(:first-child) label", {"padding-left": "2px"})
        + rule(".statusbar statusbar, .statusbar statusbar > box, .statusbar statusbar > frame", {"background": "none"})
    )


def bar_css(gtk3):
    """The menu bar and a toolbar whose captions stand under their images."""
    item = "menubar > menuitem" if gtk3 else "menubar > item"
    button = "toolbar > toolbutton > button.text-button" if gtk3 else ".toolbar > button.flat.text-below"
    return "".join(
        (
            rule(
                "menubar",
                {
                    **BARE,
                    **EMPTY,
                    "min-height": "19px",
                    "padding": "0",
                    "background": FACE,
                    "border-bottom": "1px solid #FFFFFF",
                },
            ),
            rule(
                item,
                {
                    **BARE,
                    "min-height": "0",
                    "padding": "2px 6px 3px",
                    "margin": "0",
                },
            ),
            rule(f"{item} label", {"font-family": TAHOMA_STRIKE, "font-size": "8.25pt"}),
            rule(button, {"padding": "1px 8px 0 3px" if gtk3 else "4px 8px 0 3px", "margin": "0", "border-width": "0"}),
            "" if gtk3 else rule(f"{button} label", {"margin-bottom": "-3px"}),
            rule("toolbar, .toolbar", {"padding": "0 0 0 2px"}),
        )
    )


def explorer_css():
    """Explorer's bars in Thunar: a sheen that fades from the left, each bar ending in an etched line."""
    sheen = "linear-gradient(to right, #F3F5F8, #ECE9D8)"
    dusk = "linear-gradient(to bottom, rgba(236, 233, 216, 0), rgba(232, 228, 208, 0.45))"
    etched = {"border-style": "solid", "border-width": "0 0 1px", "border-color": "#FFFFFF"}
    line = "linear-gradient(to top, #D8D2BD 1px, transparent 1px)"
    return "".join(
        (
            rule(
                ".thunar menubar",
                {**etched, "min-height": "20px", "padding": "1px 0 1px 2px", "background-image": f"{line}, {sheen}"},
            ),
            rule(".thunar menubar > menuitem", {"padding": "2px 8px 3px"}),
            rule(
                ".thunar toolbar.horizontal:not(.osd)",
                {
                    **etched,
                    "min-height": "38px",
                    "padding": "0 0 1px 4px",
                    "background-image": f"{line}, {dusk}, {sheen}",
                },
            ),
            rule(".thunar toolbar.horizontal entry", {"margin": "8px 0"}),
        )
    )


def label_css():
    owners = (
        "button.text-button:not(.flat)",
        "checkbutton",
        "menuitem",
        "item",
        "tab",
        "row",
        "frame",
        "entry",
        "dropdown",
        "combobox",
    )
    return (
        rule("label:disabled", {"color": DISABLED_INK, "text-shadow": "1px 1px #FFFFFF"})
        + rule(", ".join(f"{owner} label:disabled" for owner in owners), {"text-shadow": "none"})
        + rule(f"{PUSH_BUTTON}:disabled label", {"color": luna.DISABLED_TEXT})
        + rule("entry:disabled > text", {"color": DISABLED_INK})
    )


def separator_css():
    line = [
        (solid("#FFFFFF"), f"{far('x')} 0", "1px 2px"),
        (solid(DISABLED_INK), "0 0", "100% 1px"),
        (solid("#FFFFFF"), "0 1px", "100% 1px"),
    ]
    return rule(
        ":not(menu):not(popover):not(paned) > separator.horizontal",
        {**BARE, "min-height": "2px", "margin": "0", **layers_css(line)},
    )


PICKED_DRAWING = re.compile(r', url\("data:image/svg\+xml;base64,([^"]+)"\)\)')


def at_double_density(sheet):
    """GTK rasterises an SVG at the size it names and stretches that: one picked above 100% names twice its own."""

    def doubled(match):
        drawing = b64decode(match[1]).decode()
        larger = re.sub(
            r'(?<= )(width|height)="([\d.]+)"',
            lambda side: f'{side[1]}="{2 * float(side[2]):g}"',
            drawing[: drawing.index(">")],
        )
        larger += drawing[drawing.index(">") :]
        return f', url("data:image/svg+xml;base64,{b64encode(larger.encode()).decode()}"))'

    return PICKED_DRAWING.sub(doubled, sheet)


def luna_gtk96_controls_css(assets, *, gtk3):
    with on_grid(STANDARD):
        sheet = "".join(
            (
                button_css(gtk3),
                tool_button_css(gtk3),
                entry_css(gtk3),
                combo_css(gtk3),
                indicator_css(gtk3),
                spin_css(gtk3),
                view_css(gtk3),
                group_css(),
                progress_css(gtk3),
                scrollbar_css(gtk3),
                slider_css(gtk3),
                notebook_css(),
                status_css(gtk3),
                bar_css(gtk3),
                explorer_css() if gtk3 else "",
                separator_css(),
                label_css(),
            )
        )
    sheet = at_double_density(sheet)
    return artwork_files(without_gradients_at_100_percent(sheet), assets) if gtk3 else sheet
