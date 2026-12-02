"""Classic Windows title bars and caption faces for the GTK 3 and GTK 4 stylesheets.

    gtk_header.py [--active C[,C]] [--inactive C[,C]] [--inactive-text C]
                  [--face C] [--light C] [--shadow C] [--dark C]

libadwaita programs (GNOME Files among them) put their toolbar in the title bar. Here the header becomes a 9x window
top: an 18px title strip in the title colours holding the title and the window buttons, over the toolbar on the face.

The theme's buttons stretch with the header bar (GNOME Files' is twice a title bar's height) and draw the icon theme's
thin symbolic glyphs. Each button here paints one 16x14 face with the window decoration's own glyphs as a centred
background, so the face keeps its size in any bar, and the symbolic glyph is hidden behind it.
"""

import argparse
import base64
import re
import sys
from pathlib import Path

if __package__:
    from . import gtk_geometry
else:
    import gtk_geometry

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "aurorae"))
from bevel import (  # noqa: E402
    CAPTION_H,
    CAPTION_H_120,
    CAPTION_W,
    CAPTION_W_120,
    HILIGHT,
    caption_button_120,
    caption_face,
    caption_glyph,
    caption_glyph_120,
    disabled_caption_glyph,
    rect,
    svg,
)

# GTK 4 names the side of its window controls. GTK 3 and custom headers
# expose the same actions as titlebutton widgets.
CAPTION_BUTTONS = (
    "headerbar windowcontrols.start > button",
    "headerbar windowcontrols.end > button",
    "headerbar button.titlebutton",
)
# 9x leaves 2px before the close button; minimize and maximize sit flush.
CLOSE_GAP = 2
# Room to paint the left bevel without shifting the 16px face or its glyph.
GTK3_MINIMIZE_GUTTER = 1
# At 120 DPI the native gap is three device pixels. GTK's two logical
# pixels leave the Close face half a pixel off the compositor grid.
CLOSE_OFFSET_120 = 0.4
# Native GTK4 CSD at 125% starts a quarter device pixel before the raster grid.
# Translate the entire face (not its background texture) so its final column
# is not clipped against the button allocation.
GTK4_CAPTION_SNAP_120 = gtk_geometry.css_pixels(0.25, 120)
STRIP = "toolbarview > .top-bar headerbar:not(.default-decoration)"
TITLE_H = 18
# The toolbar starts 2px under the strip; the title and the buttons are lifted from its row by the same amount.
TOOLBAR_TOP = TITLE_H + 2
CAPTION_TOP = 2
# Tall enough for the address field (23px with its bevel) and the 22px buttons, 4px around.
TOOLBAR_ROW = 31
# 9x toolbar buttons are square; every control in the row is this tall, centred in the row.
TOOL = 22
TOOL_GAP = (TOOLBAR_ROW - TOOL) // 2
# The header's text in pixels, the size of 9x's 8pt at 96 dpi: a desktop that raises the font DPI would otherwise grow
# the title past the strip and the controls past the row.
TEXT_SIZE = "11px"
ICON = 16
ICON_GAP = 2
# The window buttons and the icon leave the toolbar row for the strip; these take back the width they held in it.
BOX_SPACING = 6
SIDEBAR_INSET = 6
CONTROLS_WIDTH = {"end": 3 * CAPTION_W + CLOSE_GAP, "start": ICON + 2 * ICON_GAP}
# Every icon button in the header, wherever Nautilus nests it (stacks, bins, the title box); the window buttons and
# the address field's own button are set back below.
TOOLS = f"{STRIP} button.image-button, {STRIP} splitbutton > button"
SPLIT_ARROW = f"{STRIP} splitbutton > menubutton > button"


def gtk3_nt_raised_maximize(face, shadow):
    """The NT raised Maximize face on GTK 3's 32×30 backing surface at 120 DPI."""
    def edge_colour(target, neighbour, coverage):
        # The output samples this backing strip together with its neighbour.
        # Solve the linear blend for the strip's colour, retaining the scheme.
        channels = []
        for offset in (1, 3, 5):
            value = int(target[offset:offset + 2], 16)
            other = int(neighbour[offset:offset + 2], 16)
            channels.append(min(255, max(0, round(other + (value - other) / coverage))))
        return "#" + bytes(channels).hex()

    # The first inside column and row receive 78% and 93% of their own
    # backing sample; the rest comes from the adjacent white highlight.
    left = edge_colour(face, HILIGHT, 199 / 255)
    ink = "#000000"
    bands = (
        f'<path d="M30 0H32V29H0V27H30Z" fill="{shadow}"/>',
        f'<path d="M0 0H32V2H2V29H0Z" fill="{HILIGHT}"/>',
        rect(2, 2, 1, 25, left),
        rect(2, 27, 1, 2, edge_colour(shadow, HILIGHT, 199 / 255)),
        rect(3, 2, 27, 1, edge_colour(face, HILIGHT, 236 / 255)),
        rect(30, 2, 2, 1, edge_colour(shadow, HILIGHT, 236 / 255)),
        rect(2, 2, 1, 1, edge_colour(left, HILIGHT, 236 / 255)),
        # The black window outline is a single path. Its three horizontal
        # transitions share a backing row with the flat face.
        rect(6, 5, 18, 1, edge_colour(face, ink, 222 / 255)),
        '<path d="M6 6H24V24H6Z M8 10V22H22V10Z" fill="#000000" fill-rule="evenodd"/>',
        rect(8, 10, 14, 1, edge_colour(face, ink, 238 / 255)),
        rect(8, 21, 14, 1, edge_colour(face, ink, 218 / 255)),
    )
    body = (f'<g shape-rendering="crispEdges">{rect(0, 0, 20, 18, face)}'
            f'<g transform="scale(0.625)">{"".join(bands)}</g></g>')
    return svg(32, 30, body, view_size=(20, 18.75))


def gtk3_classic_caption_120(kind, colours, pressed, disabled):
    """Fit the classic face to GTK 3's 2× backing grid at 120 DPI."""
    face, _light, shadow, dark = colours
    is_9x = dark == "#000000"
    if not is_9x and kind == "maximize" and not pressed and not disabled:
        # Setup supplies RGB hex colours. Keep other SVG colour expressions
        # on the regular vector path, where the renderer can resolve them.
        if all(re.fullmatch(r"#[a-fA-F0-9]{6}", colour) for colour in (face, shadow)):
            return gtk3_nt_raised_maximize(face, shadow)
    default_9x = is_9x and (face.upper(), shadow.upper()) == ("#C0C0C0", "#808080")
    sharpen_raised = default_9x and kind in ("minimize", "maximize") and not pressed and not disabled
    sharpen_maximize = default_9x and kind == "maximize" and not pressed
    sharpen_pressed = default_9x and kind == "maximize" and pressed and not disabled
    # One backing pixel spans 0.625 units on the Windows device grid. Keep the
    # artwork at native size and align its straight edges before Cairo snaps them.
    x = -0.4375 if kind == "minimize" else -0.25
    y = 0.25 if is_9x else 0
    if kind == "restore":
        # Maximizing changes where GTK places the header on the backing grid.
        y = -0.25 if is_9x else 0.5
    left = -0.625 if kind == "minimize" else 0
    bottom = 18 + max(0, y) if kind == "restore" else 18
    bevel_x = -0.25 if is_9x else x
    inner_x = 1.25 if sharpen_maximize or sharpen_pressed else 1 + bevel_x
    inner_y = 1 + y
    rim = (
        f'<path d="M{left:g} 0H20V{inner_y:g}H{inner_x:g}V{bottom:g}H{left:g}z"'
        f' fill="{dark if pressed else HILIGHT}"/>'
    )
    if sharpen_maximize:
        # Compensate for the two backing samples KWin blends across each bevel.
        # Keep the white highlight and the flat face distinct on the output grid.
        rim += (
            '<rect x="1.25" y="1.25" width="0.625" height="16.125" fill="#AEAEAE"/>'
            '<path d="M18.75 1.25H20V18H18.75Z" fill="#808080"/>'
            '<path d="M1.25 17.375H1.875V18H1.25Z" fill="#535353"/>'
            '<path d="M1.875 17.375H18.75V18H1.875Z" fill="#797979"/>'
        )
    elif sharpen_raised:
        rim += (
            '<path d="M18.75 1.25H20V18H18.75Z" fill="#808080"/>'
            '<path d="M0.75 17.375H18.75V18H0.75Z" fill="#797979"/>'
        )
    elif sharpen_pressed:
        # Give the pressed black edge and inset shadow separate backing samples.
        rim += (
            '<path d="M1.875 1.25H18.75V2.5H1.875Z" fill="#808080"/>'
            '<path d="M1.25 1.25H1.875V17.375H1.25Z" fill="#A4A4A4"/>'
            '<path d="M1.875 2.5H18.75V3.125H1.875Z" fill="#C7C7C7"/>'
            '<path d="M1.25 17.375H1.875V18H1.25Z" fill="#FFFFFF"/>'
        )
    elif pressed:
        inset_top = 2.15 if is_9x else 2 + y
        inset_bottom = 18 if is_9x and kind != "close" else 17
        bevel = f"M{inner_x:g} {inner_y:g}H{19 + bevel_x:g}V{inset_top:g}H{2 + bevel_x:g}V{inset_bottom}H{inner_x:g}z"
        rim += f'<path d="{bevel}" fill="{shadow}"/>'
    else:
        lower_edge = 16.75 if is_9x else 17 + y
        if is_9x and kind in ("minimize", "maximize") and not disabled:
            # Keep the shadow out of the flat strip above the bottom bevel.
            lower_edge += 0.625
        bevel = f"M{19 + bevel_x:g} {inner_y:g}H20V{bottom:g}H{inner_x:g}V{lower_edge:g}H{19 + bevel_x:g}z"
        rim += f'<path d="{bevel}" fill="{shadow}"/>'
    if is_9x and kind == "close":
        # The X is offset within its bevel on the original 9x face.
        x, y = (-0.25, 0.375) if pressed else (-0.375, 0.2)
    if disabled:
        glyph = caption_glyph_120(kind, HILIGHT, 1) + caption_glyph_120(kind, shadow, 0)
    elif is_9x and kind == "restore" and not pressed:
        # End the foreground window's horizontal strokes on the backing grid.
        # Otherwise the dark samples extend into the first row of the opening
        # and the gap below the glyph after fractional compositor scaling.
        glyph = (
            '<path d="M7 4h9v7h-3v3.625H4V8h3z'
            'M8 6v2h5v2h2V6z'
            'M5 9.625V14h7V9.625z" fill="#000000" fill-rule="evenodd"/>'
        )
    else:
        glyph = caption_glyph_120(kind, "#000000", int(pressed))
    if sharpen_raised:
        # A dark lower stroke and a light strip beneath it cancel the halo
        # when KWin samples the edge across the two backing rows.
        start, end = (4, 15) if kind == "maximize" else (5, 13)
        glyph += (
            f'<path d="M{start} 14.75H{end}V15.375H{start}Z" fill="#2D2D2D"/>'
            f'<path d="M{start} 15.375H{end}V16H{start}Z" fill="#FFFFFF"/>'
        )
    if sharpen_pressed:
        # Compensate where the backing samples straddle the dark outline.
        # The strokes remain a single rectangular outline on the output grid.
        glyph += (
            '<path d="M5.875 7.25H6.5V14.75H5.875Z M15.875 5H16.5V16H15.875Z" fill="#000000"/>'
            '<path d="M6.5 7.25H7.125V14.75H6.5Z" fill="#F8F8F8"/>'
            '<path d="M16.5 5H17.125V16H16.5Z" fill="#FDFDFD"/>'
            '<path d="M5 4.125H16V4.75H5Z M7.125 7.25H15V7.875H7.125Z'
            ' M7.125 14.125H15V14.75H7.125Z" fill="#D6D6D6"/>'
        )
    if sharpen_maximize and disabled:
        # Preserve the white relief and its shadow through the output filter.
        glyph += (
            '<path d="M5.875 7.25H6.5V14.125H5.875Z M15.875 5H16.5V16H15.875Z" fill="#FFFFFF"/>'
            '<path d="M6.5 7.25H7.125V7.875H6.5Z" fill="#A4A4A4"/>'
            '<path d="M6.5 7.875H7.125V14.125H6.5Z" fill="#ADADAD"/>'
            '<path d="M16.5 5H17.125V16H16.5Z" fill="#ACACAC"/>'
            '<path d="M4 14.125H5V14.75H4Z" fill="#797979"/>'
            '<path d="M5 14.125H15V14.75H5Z" fill="#727272"/>'
            '<path d="M15.25 4.125H15.875V4.75H15.25Z" fill="#B8B8B8"/>'
            '<path d="M7.125 7.25H14V7.875H7.125Z" fill="#B9B9B9"/>'
        )
    body = (
        '<g shape-rendering="crispEdges">'
        f'<rect width="20" height="{bottom:g}" fill="{face}"/>'
        f'{rim}<g transform="translate({x:g} {y:g})">{glyph}</g>'
        "</g>"
    )
    view_width = CAPTION_W_120
    if kind == "minimize":
        gutter = GTK3_MINIMIZE_GUTTER * 120 / 96
        view_width += gutter
        body = f'<g transform="translate({gutter:g} 0)">{body}</g>'
    # GTK 3 allocates an integer backing image. Leave the area below the
    # 18-device-pixel face transparent so Cairo never stretches its last row.
    _, intrinsic_width, _ = gtk_geometry.gtk3_artwork_extent(view_width, 120)
    _, intrinsic_height, view_height = gtk_geometry.gtk3_artwork_extent(CAPTION_H_120, 120)
    return svg(intrinsic_width, intrinsic_height, body, view_size=(view_width, view_height))


def face_url(kind, colours, pressed, disabled, assets, high_dpi, gtk4):
    shift = 1 if pressed else 0
    if high_dpi:
        body = caption_button_120(kind, colours, pressed, disabled)
        # GTK loads the SVG at its intrinsic size. At 125% the CSS size
        # maps to this 20×18 device grid without enlarging the loaded image.
        artwork = svg(CAPTION_W_120, CAPTION_H_120, body)
    else:
        glyph = (
            disabled_caption_glyph(kind, colours[2], 0, 0)
            if disabled else caption_glyph(kind, "#000000", shift, shift)
        )
        artwork = svg(CAPTION_W, CAPTION_H, caption_face(0, 0, colours, pressed) + glyph)
    if assets is not None:
        state = "disabled" if disabled else "pressed" if pressed else "normal"
        path = assets / f"{kind}-{state}.svg"
        path.write_text(artwork)
        image = f'url("{path.resolve().as_uri()}")'
        if high_dpi and not gtk4:
            # GTK 3 selects assets for its integer-scale backing buffer.
            doubled = path.with_name(f"{path.stem}@2x.svg")
            doubled.write_text(gtk3_classic_caption_120(kind, colours, pressed, disabled))
            if kind == "minimize":
                # The CSS cell includes the gutter at either GTK buffer scale.
                return f'url("{doubled.resolve().as_uri()}")'
            return f'-gtk-scaled({image}, url("{doubled.resolve().as_uri()}"))'
        return image
    data = base64.b64encode(artwork.encode()).decode()
    return f'url("data:image/svg+xml;base64,{data}")'


def buttons(suffix="", ancestor=""):
    return ", ".join(f"{ancestor}{selector}{suffix}" for selector in CAPTION_BUTTONS)


GTK4_ONLY = re.compile(r"(?<![\w-])(?:filter|-gtk-icon-size|border-spacing):[^;}]*;?\n?")


def without_gtk4_properties(css):
    """GTK 3 warns on every start about the properties only GTK 4 knows; the sheets shared by both drop them."""
    return GTK4_ONLY.sub("", css)


def rule(selector, **properties):
    body = "".join(f"  {name.replace('_', '-')}: {value};\n" for name, value in properties.items())
    return f"{selector} {{\n{body}}}\n"


def caption_css(face, light, shadow, dark, assets=None, dpi=96, *, gtk4=True):
    colours = (face, light, shadow, dark)
    high_dpi = dpi == 120
    face_height = gtk_geometry.css_pixels(CAPTION_H_120, dpi) if high_dpi else CAPTION_H
    if assets is not None:
        assets.mkdir(parents=True, exist_ok=True)
    gtk3_scaled = high_dpi and not gtk4 and assets is not None
    rules = [
        rule(
            buttons(),
            min_width=f"{CAPTION_W}px",
            min_height=f"{face_height:g}px",
            padding="0",
            margin="0",
            border="none",
            border_radius="0",
            box_shadow="none",
            outline="none",
            background_color="transparent",
            background_repeat="no-repeat",
            background_position="left top" if high_dpi else "center",
            background_size=f"{CAPTION_W}px auto" if gtk3_scaled else f"{CAPTION_W}px {face_height:g}px",
        ),
        # libadwaita pads the glyph 4px a side, which would widen each button to 24px around the 16px face.
        rule(buttons(" > image"), opacity="0", min_width="0", min_height="0", padding="0", margin="0"),
        # 9x greyed only the title of an unfocused window: libadwaita fades its whole header to half strength, and the
        # theme greys every label in it, the ones on raised grey buttons too, where they vanish.
        rule("headerbar:backdrop > windowhandle", filter="none"),
        rule("window:backdrop headerbar button:not(.flat):not(:disabled) label", color="#000000"),
    ]
    if gtk4:
        rules.append(rule(buttons(".close"), margin_left=f"{CLOSE_GAP}px"))
        if high_dpi:
            snap = GTK4_CAPTION_SNAP_120
            # A maximized window already starts on a whole device pixel.
            rules.append(rule(buttons(".close"), transform=f"translateX({CLOSE_OFFSET_120:g}px)"))
            restored = "window:not(.maximized) "
            rules.append(rule(buttons(ancestor=restored), transform=f"translate({snap:g}px, {snap:g}px)"))
            rules.append(rule(
                buttons(".close", restored), transform=f"translate({CLOSE_OFFSET_120 + snap:g}px, {snap:g}px)",
            ))
    else:
        if gtk3_scaled:
            width = CAPTION_W + GTK3_MINIMIZE_GUTTER
            rules.append(
                rule(
                    buttons(".minimize"), min_width=f"{width}px",
                    margin_left=f"{-GTK3_MINIMIZE_GUTTER}px", background_size=f"{width}px auto",
                )
            )
            rules.append(
                rule(
                    f"{buttons('.maximize', 'window:not(.maximized) ')}, {buttons('.maximize:disabled')}",
                    background_position="center top",
                )
            )
        # The 120-DPI Windows pair has about one logical pixel of separation.
        # GTK 3 allocates the button positions in whole logical pixels.
        pair_gap = int(high_dpi)
        adjacent = gtk_geometry.GTK3_ADJACENT_CAPTION
        rules.append(gtk_geometry.gtk3_caption_gaps(pair_gap, close_gap=CLOSE_GAP))
        for direction, side in (("ltr", "left"), ("rtl", "right")):
            margin = f"margin_{side}"
            if high_dpi and assets is not None:
                # Borrow the pair's one logical pixel of spacing so GTK can place the
                # centered face on its half-logical-pixel backing grid without clipping.
                if direction == "ltr":
                    rules.append(
                        rule(
                            f"{adjacent}.minimize:dir(ltr)",
                            margin_left=f"{pair_gap - gtk_geometry.GTK3_HEADER_SPACING - GTK3_MINIMIZE_GUTTER}px",
                        )
                    )
                maximize = f"{adjacent}.maximize"
                rules.append(
                    rule(
                        f"window:not(.maximized) {maximize}:dir({direction}), {maximize}:disabled:dir({direction})",
                        min_width=f"{CAPTION_W + pair_gap}px",
                        **{margin: f"{-gtk_geometry.GTK3_HEADER_SPACING}px"},
                    )
                )
    faces = [(kind, f".{kind}", "") for kind in ("minimize", "maximize", "close")]
    faces.append(("restore", ".maximize", "window.maximized "))
    for kind, suffix, ancestor in faces:
        for states, pressed, disabled in (
            (("", ":hover", ":backdrop"), False, False),
            ((":active",), True, False),
            ((":disabled", ":backdrop:disabled"), False, True),
        ):
            selector = ", ".join(buttons(suffix + state, ancestor) for state in states)
            rules.append(
                rule(
                    selector,
                    border="none",
                    box_shadow="none",
                    background_color="transparent",
                    background_image=face_url(kind, colours, pressed, disabled, assets, high_dpi, gtk4),
                )
            )
    if gtk3_scaled and dark == "#000000":
        # Extend the raised highlight through the fractional samples at the
        # top and left of Restore's cell in a maximized GTK 3 header.
        highlight = gtk_geometry.css_pixels(0.625, dpi)
        rules.append(rule(
            buttons(".maximize:not(:active):not(:disabled)", "window.maximized "),
            box_shadow=f"-{highlight:g}px -{highlight:g}px 0 {HILIGHT}, 0 -{highlight:g}px 0 {HILIGHT}",
        ))
    return "".join(rules)


def gradient(colours):
    """A title colour, or start,end for a left-to-right gradient, as a CSS image."""
    start, _comma, end = colours.partition(",")
    return f"linear-gradient(to right, {start}, {end or start})"


def header_css(active, inactive, inactive_text, face, *, gtk4=True):
    # Lifted into a box exactly the strip's height: from the strip's top, ending TITLE_H below it.
    lifted = dict(margin_top=f"-{TOOLBAR_TOP}px", margin_bottom=f"{TOOLBAR_ROW + TOOLBAR_TOP - TITLE_H}px")
    first = {colours: colours.partition(",")[0] for colours in (active, inactive)}
    sidebar_border = "var(--sidebar-border-color, #808080)" if gtk4 else "#808080"
    return "".join(
        [
            rule(
                f"{STRIP}, {STRIP}:backdrop",
                padding_top=f"{TOOLBAR_TOP}px",
                # The toolbar reaches the pane's edges, as the sidebar's selected row does.
                padding_left="0",
                padding_right="0",
                min_height=f"{TOOLBAR_ROW}px",
                color="#000000",
                background_color=face,
                background_image=gradient(active),
                background_size=f"100% {TITLE_H}px",
                background_repeat="no-repeat",
                background_position="top",
            ),
            rule(f"window:backdrop {STRIP}", background_image=gradient(inactive)),
            # The sidebar's header and the content's are two bars: the sidebar's keeps the start colour, and the
            # content's gradient starts from it, so the strip runs on unbroken.
            rule(f".sidebar-pane {STRIP}", background_image=gradient(first[active])),
            rule(f"window:backdrop .sidebar-pane {STRIP}", background_image=gradient(first[inactive])),
            # The Explorer divider begins below the header. Keep the sidebar
            # bevel on the places list so it stops short of the title strip.
            rule(".nautilus-window .sidebar-pane", border="none", box_shadow="none"),
            rule(
                ".nautilus-window .sidebar-pane placessidebar:dir(ltr)",
                border_right="1px solid #FFFFFF",
                box_shadow=f"inset -1px 0 {sidebar_border}",
            ),
            rule(
                ".nautilus-window .sidebar-pane placessidebar:dir(rtl)",
                border_left="1px solid #FFFFFF",
                box_shadow=f"inset 1px 0 {sidebar_border}",
            ),
            # libadwaita insets the sidebar's rows 6px from its edges: the sidebar's buttons line up with them.
            rule(
                f".sidebar-pane {STRIP}, .sidebar-pane {STRIP}:backdrop",
                padding_left=f"{SIDEBAR_INSET}px",
                padding_right=f"{SIDEBAR_INSET}px",
            ),
            # The location entry stretches to the row while the address field keeps its own 22px: 1px more gap a side
            # makes them the same height.
            rule(f"{STRIP} .linked > entry", margin=f"{TOOL_GAP + 1}px 0"),
            # The location entry's clear icon takes a large icon size from libadwaita: it would make the location page,
            # and with it every page of Files' header and the row, taller than the address field.
            rule(
                f"{STRIP} entry > image",
                min_width=f"{ICON}px",
                min_height=f"{ICON}px",
                margin="0",
                padding="0",
                _gtk_icon_size=f"{ICON}px",
            ),
            rule(f"{STRIP} label, {STRIP} text", font_size=TEXT_SIZE),
            rule(TOOLS, min_width=f"{TOOL}px", min_height=f"{TOOL}px", padding="0", margin=f"{TOOL_GAP}px 0"),
            # A split button's arrow half is narrow, as on 9x's Views button. The row's gap goes around the split button
            # as a whole: on its halves too, it would make the split button, and with it the row, 8px taller.
            rule(f"{STRIP} splitbutton", margin=f"{TOOL_GAP}px 0", padding="0"),
            rule(
                ", ".join(f"{STRIP} splitbutton > {half}" for half in ("button.image-button", "button", "menubutton")),
                margin="0",
            ),
            rule(SPLIT_ARROW, min_height=f"{TOOL}px", padding="0 2px", margin="0"),
            # Files keeps its header's pages (address field, location entry, search) one height: the search page's
            # filter button, sized as a toolbar button inside the search field, would make every page 7px taller.
            rule(
                f"{STRIP} .nautilus-query-editor button.image-button",
                min_width=f"{ICON}px",
                min_height="0",
                padding="0 2px",
                margin="0",
            ),
            # The theme leaves the split button's arrow without an icon in a focused window.
            rule(
                f"{SPLIT_ARROW} > arrow",
                color="#000000",
                min_width="8px",
                min_height="8px",
                _gtk_icon_source='-gtk-icontheme("pan-down-symbolic")',
            ),
            rule(f"{STRIP} arrow", color="#000000"),
            rule(
                f"{STRIP} windowcontrols > button.image-button",
                min_width=f"{CAPTION_W}px",
                min_height=f"{CAPTION_H}px",
                margin="0",
            ),
            rule(f"{STRIP} windowcontrols > button.image-button.close", margin_left=f"{CLOSE_GAP}px"),
            rule(
                f"{STRIP} .nautilus-pathbar button.image-button",
                min_width="0",
                min_height="0",
                margin="0",
                padding="0 3px",
            ),
            rule(f"{STRIP} windowcontrols", **lifted),
            rule(f"{STRIP} windowcontrols.end", margin_left=f"-{CONTROLS_WIDTH['end']}px"),
            rule(f"{STRIP} windowcontrols.start", margin_right=f"-{CONTROLS_WIDTH['start']}px"),
            # libadwaita spaces the header's boxes from code, which CSS cannot undo, and GTK stops a negative margin at
            # a widget's own width: the buttons beside the lifted controls take back the gap instead.
            rule(
                f"{STRIP} windowcontrols.start + button, {STRIP} windowcontrols.start + menubutton",
                margin_left=f"-{BOX_SPACING}px",
            ),
            rule(f"{STRIP} box.end > :nth-last-child(2)", margin_right=f"-{BOX_SPACING}px"),
            rule(
                f"{STRIP} windowcontrols > .icon",
                min_width=f"{ICON}px",
                min_height=f"{ICON}px",
                margin=f"0 {ICON_GAP}px",
                _gtk_icon_size=f"{ICON}px",
            ),
            # Lifted, a button reaches from the strip's top down into the toolbar row, however tall that row is: its
            # face goes 2px under the strip's top, where 9x drew it, not at the button's middle.
            rule(f"{STRIP} windowcontrols > button", background_position=f"center {CAPTION_TOP}px"),
            rule(f"{STRIP} windowtitle", **lifted),
            # Left-aligned after the icon as 9x drew it is out of CSS's reach: GTK centres a header's title.
            rule(f"{STRIP} windowtitle > .title", color="#FFFFFF", font_weight="bold", font_size=TEXT_SIZE),
            rule(f"window:backdrop {STRIP} windowtitle > .title", color=inactive_text),
            rule("toolbarview > .top-bar:backdrop > windowhandle", filter="none"),
            # Files stacks its toolbar over a tab bar, and libadwaita pads stacked bars 3px a side: the content's header
            # would start 3px under the sidebar's, and its row would grow 6px.
            rule("toolbarview > .top-bar .collapse-spacing", padding_top="0", padding_bottom="0"),
            # The theme paints flat header buttons white for the navy bar; under the strip they sit on the face.
            rule(
                ", ".join(
                    f"{STRIP} {button}:not(:disabled){part}"
                    for button in (
                        "button.flat",
                        "menubutton.flat > button",
                        "splitbutton.flat > button",
                        "splitbutton.flat > menubutton > button",
                    )
                    for part in ("", " label", " image", " arrow")
                ),
                color="#000000",
            ),
        ]
    )


PATH_BUTTON = ".nautilus-pathbar .nautilus-path-button"
WHOLE_SCREEN = ("maximized", "fullscreen", "tiled", "tiled-top", "tiled-bottom", "tiled-left", "tiled-right")


def restored_csd(gtk3):
    """The node that paints the frame, leaving popups and edge-to-edge windows alone."""
    selector = "window.csd:not(.popup):not(.unified)" + "".join(f":not(.{state})" for state in WHOLE_SCREEN)
    return selector + " > decoration" if gtk3 else selector


def frame_css(face, light, shadow, dark, *, dpi=96):
    """A self-drawn window's 4px raised frame, the window decoration's rings: the light and dark outer line, white and
    shadow inside it, then the face. A window filling the screen or tiled to an edge has none, like 9x's maximized
    ones. The transparent outer shadow keeps GTK's resize area around the frame."""
    return rule(
        "window.csd, window.csd:backdrop",
        padding="2px 2px 2.5px" if dpi == 120 else "3px",
        border="1px solid",
        border_color=f"{light} {dark} {dark} {light}",
        border_radius="0",
        outline="none",
        box_shadow=f"inset 1px 1px #FFFFFF, inset -1px -1px {shadow}, 0 0 3px 3px transparent",
        background_color=face,
    ) + rule(", ".join(f"window.csd.{state}" for state in WHOLE_SCREEN), padding="0", border="none", box_shadow="none")


def unified_frame_css(face, light, shadow, dark):
    """libhandy's windows (GNOME Boxes among them) skip GTK 3's decoration frame and lay an overlay over their content
    instead: the same raised rings are drawn on it. GTK 3 paints the last inset shadow on top."""
    whole_screen = "".join(f":not(.{state})" for state in WHOLE_SCREEN)
    rings = [
        f"inset 4px 4px {face}",
        f"inset -4px -4px {face}",
        "inset 2px 2px #FFFFFF",
        f"inset -2px -2px {shadow}",
        f"inset 1px 1px {light}",
        f"inset -1px -1px {dark}",
    ]
    # A VM's screen draws on a surface of its own, above the overlay: the content steps inside the frame instead.
    return rule(f"window.unified{whole_screen} > decoration-overlay", box_shadow=", ".join(rings)) + rule(
        f"window.unified{whole_screen} > deck > *", margin="4px"
    )


def gtk3_frame_css(face, light, shadow, dark, *, dpi=96):
    # GTK 3 reserves decoration border and padding outside Wayland's client.
    # At 120 DPI the existing 5px inset keeps the caption on its backing grid.
    # The outer 2px remain available for resizing but are transparent.
    normal = restored_csd(False)
    fractional = dpi == 120
    decoration = rule(
        f"{normal} > decoration",
        margin="0",
        padding="3px" if fractional else "4px",
        border=f"{gtk_geometry.GTK3_RESIZE_BORDER_120}px solid transparent" if fractional else "none",
        border_image="none",
        border_radius="0",
        background_color=face,
        background_image="none",
        background_clip="padding-box" if fractional else "border-box",
        box_shadow=(
            f"inset 2px 0 #FFFFFF, inset 0 2px #FFFFFF, inset -2px 0 {shadow}, inset 0 -2px {shadow}, "
            f"inset 1px 0 {light}, inset 0 1px {light}, inset -1px 0 {dark}, inset 0 -1px {dark}"
        ),
    )
    return decoration + rule(
        f"{normal} headerbar.titlebar",
        min_height=f"{TITLE_H + int(fractional)}px",
        border_bottom=f"1px solid {face}",
    )


def path_bar_css(light, shadow, dark):
    """GNOME Files' path bar as Explorer's Address bar: one sunken white field with the folders as plain text in it,
    not a row of raised buttons crowding the slashes between them."""
    flat = dict(margin="0", padding="0 3px", min_height="0", border="none", border_radius="0")
    return "".join(
        [
            # Ctrl+L swaps the field for a location entry: the same sunken field, the same size.
            rule(
                f".nautilus-pathbar, {STRIP} entry",
                margin=f"{TOOL_GAP}px 0",
                padding="1px 2px",
                border_radius="0",
                border_style="solid",
                border_width="1px",
                border_color=f"{shadow} #FFFFFF #FFFFFF {shadow}",
                box_shadow=f"inset 1px 1px {dark}, inset -1px -1px {light}",
                background_color="#FFFFFF",
                background_image="none",
            ),
            rule(
                f"{PATH_BUTTON}, {PATH_BUTTON}:hover, {PATH_BUTTON}:backdrop",
                **flat,
                box_shadow="none",
                background="none",
                color="#000000",
            ),
            # libadwaita dims every folder but the current one, and the theme bolds some: the Address bar did neither.
            rule(
                f"{PATH_BUTTON} label, {PATH_BUTTON} label.heading, {PATH_BUTTON} image",
                opacity="1",
                color="#000000",
                font_weight="normal",
            ),
            rule(f"{PATH_BUTTON} > box", border_spacing="4px"),
            # libadwaita pads the field's insides for a rounded pill; the Address bar was one line of text.
            rule(
                ", ".join(f".nautilus-pathbar {part}" for part in ("scrolledwindow", "box", "button", "menubutton")),
                min_height="0",
                padding_top="0",
                padding_bottom="0",
                margin_top="0",
                margin_bottom="0",
            ),
            rule(f"{PATH_BUTTON}:hover", box_shadow=f"inset 1px 1px #FFFFFF, inset -1px -1px {shadow}"),
            rule(f"{PATH_BUTTON}:active", box_shadow=f"inset 1px 1px {shadow}, inset -1px -1px #FFFFFF"),
        ]
    )


def list_view_css():
    """GNOME Files' list view as Explorer's Details view: the column headers run edge to edge. Files pads the view 24px
    a side, which left a white cell before the first header and after the last, and moves the rows back over it."""
    return "".join(
        [
            rule(".nautilus-list-view columnview", padding_left="0", padding_right="0"),
            rule(".nautilus-list-view columnview > listview", margin_left="0", margin_right="0"),
            rule(".nautilus-list-view columnview > listview > row", margin_left="0", margin_right="0"),
        ]
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--gtk", default="4.0", help="the GTK version the sheet is for: 3.0 draws its own frames")
    parser.add_argument("--dpi", type=int, default=96)
    parser.add_argument("--active", default="#000080")
    parser.add_argument("--inactive", default="#808080")
    parser.add_argument("--inactive-text", default="#C0C0C0")
    parser.add_argument("--face", default="#C0C0C0")
    parser.add_argument("--light", default="#DFDFDF")
    parser.add_argument("--shadow", default="#808080")
    parser.add_argument("--dark", default="#000000")
    parser.add_argument("--caption-assets", type=Path, help="write caption artwork for GTK to load from disk")
    args = parser.parse_args()
    sheet = (
        caption_css(
            args.face,
            args.light,
            args.shadow,
            args.dark,
            args.caption_assets,
            args.dpi,
            gtk4=args.gtk == "4.0",
        )
        + header_css(args.active, args.inactive, args.inactive_text, args.face, gtk4=args.gtk == "4.0")
        + path_bar_css(args.light, args.shadow, args.dark)
        + list_view_css()
    )
    if args.gtk == "4.0":
        sys.stdout.write(sheet + frame_css(args.face, args.light, args.shadow, args.dark, dpi=args.dpi))
    else:
        sys.stdout.write(
            without_gtk4_properties(sheet)
            + (gtk3_frame_css(args.face, args.light, args.shadow, args.dark, dpi=args.dpi)
               if args.dpi in (96, 120) else "")
            + unified_frame_css(args.face, args.light, args.shadow, args.dark)
        )


if __name__ == "__main__":
    main()
