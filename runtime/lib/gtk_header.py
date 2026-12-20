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
from math import ceil, floor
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
    NATIVE_CAPTION_SIZE_120,
    caption_button_120,
    caption_face,
    caption_glyph,
    disabled_caption_glyph,
    native_caption_button_120,
    svg,
)

CAPTION_STYLES = Path(__file__).resolve().parents[1] / "config/gtk/css"
CAPTION_ASSET_URL = re.compile(r'url\("caption/(maximized-)?([a-z]+)-(normal|pressed|disabled)\.svg"\)')

# 9x leaves 2px before the close button; minimize and maximize sit flush.
CLOSE_GAP = 2
# Four logical pixels are five device pixels at 120 DPI: GTK 3's 2x buffer meets the device grid there.
GTK3_GRID_120 = (4, 5)
# Device pixels from the title bar's far edge to Close's, and from the row's top to the faces': restored, under the
# frame's last row and two of the title, then maximized, where the frame is off screen and the faces end at the
# screen's edge under one clear row.
GTK3_FACE_120 = (-2, 3)
GTK3_MAXIMIZED_FACE_120 = (0, 1)
# Device pixels of the title band at 120 DPI, and the logical pixels of the row GTK 3 lays out for it.
GTK3_TITLE_BAND_120 = 23
GTK3_TITLE_ROW_120 = 20
# Device pixels between a GTK 4 caption button's top and its face at 120 DPI.
DEVICE_FACE_TOP_120 = 2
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


def gtk3_caption_cells_120(maximized):
    """Where GTK 3 lays out each 120 DPI face: (cell start, cell end) in logical pixels from the title bar's far
    edge, and the face's (across, down) device pixels inside its cell. A cell starts and ends on the four-pixel
    grid, whose every step is five whole device pixels, and its artwork carries the face to its native place."""
    width = NATIVE_CAPTION_SIZE_120[0]
    far, down = GTK3_MAXIMIZED_FACE_120 if maximized else GTK3_FACE_120
    cells = {}
    for kind in ("close", "maximize", "minimize"):
        near = far - width
        start, end = floor(near / GTK3_GRID_120[1]), ceil(far / GTK3_GRID_120[1])
        cells[kind] = (
            (start * GTK3_GRID_120[0], end * GTK3_GRID_120[0]),
            (near - start * GTK3_GRID_120[1], down),
        )
        far = near - (CLOSE_GAP if kind == "close" else 0)
    return cells


def gtk3_classic_caption_120(kind, colours, pressed, disabled, maximized=False):
    """The face Windows draws at 120 DPI in GTK 3's cell: sharp shapes in device pixels, which each backing pixel
    samples at its centre."""
    cell = "maximize" if kind == "restore" else kind
    (start, end), (across, down) = gtk3_caption_cells_120(maximized or kind == "restore")[cell]
    width, height = end - start, GTK3_TITLE_ROW_120
    body = (
        f'<g shape-rendering="crispEdges" transform="translate({across} {down})">'
        f"{native_caption_button_120(kind, colours, pressed, disabled)}</g>"
    )
    return svg(2 * width, 2 * height, body, view_size=(f"{width * 1.25:g}", f"{height * 1.25:g}"))


def face_url(kind, colours, pressed, disabled, assets, high_dpi, gtk4, maximized=False):
    shift = 1 if pressed else 0
    device_face = high_dpi and gtk4
    # GTK loads an SVG at its intrinsic size: the CSS size maps it onto the device grid at 125% unscaled.
    if device_face:
        artwork = svg(*NATIVE_CAPTION_SIZE_120, native_caption_button_120(kind, colours, pressed, disabled))
    elif high_dpi:
        artwork = svg(CAPTION_W_120, CAPTION_H_120, caption_button_120(kind, colours, pressed, disabled))
    else:
        glyph = (
            disabled_caption_glyph(kind, colours[2], 0, 0) if disabled else caption_glyph(kind, "#000000", shift, shift)
        )
        artwork = svg(CAPTION_W, CAPTION_H, caption_face(0, 0, colours, pressed) + glyph)
    if assets is not None:
        state = "disabled" if disabled else "pressed" if pressed else "normal"
        if high_dpi and not gtk4:
            # The cell's artwork is drawn for the 2x buffer GTK 3 paints at 125%.
            backing = assets / f"{'maximized-' if maximized else ''}{kind}-{state}@2x.svg"
            backing.write_text(gtk3_classic_caption_120(kind, colours, pressed, disabled, maximized))
            return f'url("{backing.resolve().as_uri()}")'
        path = assets / f"{kind}-{state}{'-device' if device_face else ''}.svg"
        path.write_text(artwork)
        return f'url("{path.resolve().as_uri()}")'
    data = base64.b64encode(artwork.encode()).decode()
    return f'url("data:image/svg+xml;base64,{data}")'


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
    if assets is not None:
        assets.mkdir(parents=True, exist_ok=True)
    sheet = "gtk4" if gtk4 else "gtk3"
    if high_dpi:
        sheet += "-120"
        if not gtk4 and assets is None:
            sheet += "-inline"

    def resolve_face(match):
        maximized, kind, state = match.groups()
        return face_url(kind, colours, state == "pressed", state == "disabled", assets, high_dpi, gtk4, bool(maximized))

    return CAPTION_ASSET_URL.sub(resolve_face, (CAPTION_STYLES / f"{sheet}.css").read_text())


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


def device_frame_css(face, light, shadow, dark):
    """The frame at 125%: GTK 4 blends a logical pixel across device pixels, so each ring is a layer one device
    pixel wide. The far rings stop at the overhang, the part of the box past its last whole device pixel, which
    whoever knows the window's size declares. Three logical pixels of padding are 3.75 device pixels: the content
    moves the last quarter onto the fourth."""
    across, down = "var(--frame-overhang-x, 0px)", "var(--frame-overhang-y, 0px)"
    stroke = 0.8
    layers = []
    for ring, (leading, trailing) in enumerate(((light, dark), ("#FFFFFF", shadow))):
        inset = f"{ring * stroke:g}px" if ring else "0"
        far = f" - {inset}" if ring else ""
        layers += [
            (trailing, f"calc(100% - {across}) {stroke}px", f"0 calc(100%{far} - {down})"),
            (trailing, f"{stroke}px calc(100% - {down})", f"calc(100%{far} - {across}) 0"),
            (leading, f"calc(100% - {across}) {stroke}px", f"0 {inset}"),
            (leading, f"{stroke}px calc(100% - {down})", f"{inset} 0"),
        ]
    layers.append((face, f"calc(100% - {across}) calc(100% - {down})", "0 0"))
    caption = "window.csd headerbar.titlebar.chicago95-caption"
    return (
        rule(
            "window.csd, window.csd:backdrop",
            padding="3px 4px 4px 3px",
            border="none",
            border_radius="0",
            outline="none",
            box_shadow="0 0 3px 3px transparent",
            background_color="transparent",
            background_origin="border-box",
            background_clip="border-box",
            background_repeat="no-repeat",
            background_image=", ".join(f"linear-gradient({colour}, {colour})" for colour, _, _ in layers),
            background_size=", ".join(size for _, size, _ in layers),
            background_position=", ".join(position for _, _, position in layers),
        )
        + rule("window.csd > *", transform="translate(0.2px, 0.2px)")
        # The caption is 23 device pixels, which no whole number of logical pixels is: the band is a layer. Windows
        # ends the gradient two device pixels before the three buttons, 69 from the far edge, over the end colour.
        + rule(
            f"{caption}, {caption}:backdrop",
            border_bottom="none",
            padding_bottom="1px",
            background_color="transparent",
            background_size="calc(100% - 55.2px) 18.4px, 100% 18.4px",
            background_repeat="no-repeat",
        )
        + rule(
            ", ".join(f"window.csd.{state}" for state in WHOLE_SCREEN),
            padding="0",
            box_shadow="none",
            background_image="none",
            background_color=face,
        )
        + rule(", ".join(f"window.csd.{state} > *" for state in WHOLE_SCREEN), transform="none")
    )


def frame_css(face, light, shadow, dark, *, dpi=96):
    """A self-drawn window's 4px raised frame, the window decoration's rings: the light and dark outer line, white and
    shadow inside it, then the face. A window filling the screen or tiled to an edge has none, like 9x's maximized
    ones. The transparent outer shadow keeps GTK's resize area around the frame."""
    if dpi == 120:
        return device_frame_css(face, light, shadow, dark)
    return rule(
        "window.csd, window.csd:backdrop",
        padding="3px",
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


def gtk3_device_frame_css(face, light, shadow, dark):
    """GTK 3's frame at 125%: the decoration's four logical pixels a side are five device pixels, the outermost
    left clear for resizing and the other four the frame's. Each ring is a layer whose edges are device pixel edges
    on the 2x backing grid, so the output keeps it one device pixel wide."""
    dpi = 120
    normal = restored_csd(False)

    def edge(device_pixels):
        return gtk_geometry.gtk3_backing_edge(device_pixels, dpi)

    clear, clear_top = gtk_geometry.GTK3_FRAME_CLEAR_120, gtk_geometry.GTK3_FRAME_CLEAR_TOP_120
    layers = []
    for ring, (leading, trailing) in enumerate(((light, dark), ("#FFFFFF", shadow))):
        left, top = edge(clear + ring), edge(clear_top + ring)
        far, far_inside = -edge(-clear - ring), -edge(-clear - ring - 1)
        across, down = f"calc(100% - {left + far:g}px)", f"calc(100% - {top + far:g}px)"
        band = (
            f"transparent calc(100% - {far_inside:g}px), {trailing} calc(100% - {far_inside:g}px), "
            f"{trailing} calc(100% - {far:g}px), transparent calc(100% - {far:g}px)"
        )
        wide, tall = edge(clear + ring + 1) - left, edge(clear_top + ring + 1) - top
        layers += [
            (f"linear-gradient(to bottom, {band})", f"{across} 100%", f"{left:g}px 0"),
            (f"linear-gradient(to right, {band})", f"100% {down}", f"0 {top:g}px"),
            (f"linear-gradient({leading}, {leading})", f"{across} {tall:g}px", f"{left:g}px {top:g}px"),
            (f"linear-gradient({leading}, {leading})", f"{wide:g}px {down}", f"{left:g}px {top:g}px"),
        ]
    left, top, far = edge(clear), edge(clear_top), -edge(-clear)
    layers.append(
        (
            f"linear-gradient({face}, {face})",
            f"calc(100% - {left + far:g}px) calc(100% - {top + far:g}px)",
            f"{left:g}px {top:g}px",
        )
    )
    decoration = rule(
        f"{normal} > decoration",
        margin="0",
        padding="3px",
        border=f"{gtk_geometry.GTK3_RESIZE_BORDER_120}px solid transparent",
        border_image="none",
        border_radius="0",
        box_shadow="none",
        background_color="transparent",
        background_origin="border-box",
        background_clip="border-box",
        background_repeat="no-repeat",
        background_image=", ".join(image for image, _, _ in layers),
        background_size=", ".join(size for _, size, _ in layers),
        background_position=", ".join(position for _, _, position in layers),
    )
    # The title is 23 of the row's 25 device pixels, between the frame's last row and the face's; Windows ends its
    # gradient 69 before the far edge.
    band_top = edge(gtk_geometry.GTK3_FRAME_CLEAR_TOP_120 - gtk_geometry.GTK3_FRAME_CLEAR_120)
    band = f"{edge(GTK3_TITLE_BAND_120 + 1) - band_top:g}px"
    return (
        decoration
        # The faces' cells fill the row and end at its far edge, maximized or not.
        + rule(
            "window.csd headerbar.titlebar",
            min_height=f"{GTK3_TITLE_ROW_120}px",
            padding_top="0",
            padding_bottom="0",
            padding_right="0",
            border="none",
        )
        + rule(
            f"{normal} headerbar.titlebar, {normal} headerbar.titlebar:backdrop",
            background_color=face,
            background_repeat="no-repeat",
            background_size=f"calc(100% - {gtk_geometry.css_pixels(69, dpi):g}px) {band}, 100% {band}",
            background_position=f"0 {band_top:g}px, 0 {band_top:g}px",
        )
    )


def gtk3_frame_css(face, light, shadow, dark, *, dpi=96):
    if dpi == 120:
        return gtk3_device_frame_css(face, light, shadow, dark)
    normal = restored_csd(False)
    decoration = rule(
        f"{normal} > decoration",
        margin="0",
        padding="4px",
        border="none",
        border_image="none",
        border_radius="0",
        background_color=face,
        background_image="none",
        background_clip="border-box",
        box_shadow=(
            f"inset 2px 0 #FFFFFF, inset 0 2px #FFFFFF, inset -2px 0 {shadow}, inset 0 -2px {shadow}, "
            f"inset 1px 0 {light}, inset 0 1px {light}, inset -1px 0 {dark}, inset 0 -1px {dark}"
        ),
    )
    return decoration + rule(
        f"{normal} headerbar.titlebar", min_height=f"{TITLE_H}px", border_bottom=f"1px solid {face}"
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
            + (
                gtk3_frame_css(args.face, args.light, args.shadow, args.dark, dpi=args.dpi)
                if args.dpi in (96, 120)
                else ""
            )
            + unified_frame_css(args.face, args.light, args.shadow, args.dark)
        )


if __name__ == "__main__":
    main()
