"""Generate the Windows 7 caption faces and header layout for GTK 3 and GTK 4."""

import math
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "aurorae"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from gtk_geometry import css_pixels, gtk3_caption_gaps  # noqa: E402
from gtk_header import restored_csd, rule  # noqa: E402
from make_aero_aurorae import (  # noqa: E402
    AURORAE_STATES,
    BUTTON_FACES,
    CORNER,
    GLOW_PADDING,
    RESTORED,
    button_state,
    caption_corner_radii,
    caption_rim,
    exterior_glow,
    frame_layers,
    large_caption_glyph,
    light_svgs,
    original_corner,
    original_image,
    palette,
    piece_boxes,
    ring,
    rounded_path,
    stepped_path,
    stops,
)

FACE_HEIGHT = palette.BUTTON_HEIGHT
CAPTION_HEIGHT = 28
# How far the glow of Windows 7's own buttons reaches past their left and top.
ORIGINAL_GLOW_REACH = (10, 9)
NATIVE_CAPTION_DPI = 144
# Logical rows a restored GTK 3 header's content fills. At 144 DPI its own bottom rule takes one more of the 44
# device pixels.
RESTORED_CAPTION_ROWS = {
    96: palette.TITLE_HEIGHT,
    NATIVE_CAPTION_DPI: math.floor(css_pixels(44, NATIVE_CAPTION_DPI)) - 1,
}


def gtk4_caption_top(dpi):
    """Where a GTK 4 face starts in its button: below the header's outer line, which the 144-DPI frame holds."""
    return 0 if dpi == NATIVE_CAPTION_DPI else css_pixels(1, dpi)


def maximized_caption_top(dpi):
    """The screen edge clips the top device row of a maximized face."""
    return css_pixels(-1, dpi)


# GtkWindowControls gives Maximize's 40 device pixels a whole 27 logical ones, 40.5: its centred face and
# Minimize before it move up to Close to keep the native 45/40-pixel pitch.
GTK4_144_DPI_OFFSETS = {
    "minimize": css_pixels(0.5, NATIVE_CAPTION_DPI),
    "maximize": css_pixels(0.25, NATIVE_CAPTION_DPI),
}
# The restored frame in device pixels at 144 DPI: the widget gallery's borders, caption and corner radius.
DEVICE_BORDER, DEVICE_CAPTION, DEVICE_RADIUS = 11, 44, 7
# The corner radii of the dark and the light line around the client, measured on the gallery's bottom corners.
DEVICE_CLIENT_RADII = (1.5, 2)
DEVICE_FRAME = (2 * DEVICE_BORDER + 1, DEVICE_CAPTION + 1 + DEVICE_BORDER)
FRAME_OVERHANG = ("var(--frame-overhang-x, 0px)", "var(--frame-overhang-y, 0px)")
# The inactive button group in device pixels at 144 DPI, measured on the widget gallery: three lines around the
# group from the outside in, turning about a centre five pixels inside each lower corner, below one light row.
INACTIVE_GROUP_LINES = (("#FEFEFE", 95), ("#000000", 86), ("#FEFEFE", 58))
INACTIVE_GROUP_CORNER = 5
INACTIVE_TOP_LIGHT = ("#FEFEFE", 35)
# A joint between two buttons: a dark seam between two lights, each with the row it ends on.
INACTIVE_SEAM = ("#000000", 57, 27)
INACTIVE_LIGHT_BEFORE_SEAM = ("#FEFEFE", 46, 26)
INACTIVE_LIGHT_AFTER_SEAM = ("#FEFEFE", 75, 27)
# The joint columns each face paints from its left and its right end inwards; none where the group's outline turns.
INACTIVE_FACE_ENDS = {
    "minimize": ((), (INACTIVE_SEAM, INACTIVE_LIGHT_BEFORE_SEAM)),
    "maximize": ((INACTIVE_LIGHT_AFTER_SEAM,), (INACTIVE_LIGHT_BEFORE_SEAM,)),
    "restore": ((INACTIVE_LIGHT_AFTER_SEAM,), (INACTIVE_LIGHT_BEFORE_SEAM,)),
    "close": ((INACTIVE_SEAM, INACTIVE_LIGHT_AFTER_SEAM), ()),
}
# DWM lights the glass 8 pixels around the letters, brighter behind the active window's. GTK 3 blurs a shadow wider.
TITLE_GLOW_LAYERS = {"active": 5, "inactive": 3}
TITLE_GLOW_BLUR = {"gtk3": 7, "gtk4": 11}


def title_glow(state, gtk4):
    return ", ".join([f"0 0 {TITLE_GLOW_BLUR['gtk4' if gtk4 else 'gtk3']}px white"] * TITLE_GLOW_LAYERS[state])


def border_sample_width(dpi):
    return 11 if dpi == NATIVE_CAPTION_DPI else palette.BORDER


def original_frame(state, layers):
    """The frame at 100%: the glass in DWM's steps, its corner bitmaps, and the straight lines between them."""
    width, height = RESTORED.width, RESTORED.height
    between = (
        (CORNER, 0, width - CORNER, CORNER),
        (0, CORNER, width, height - CORNER),
        (CORNER, height - CORNER, width - CORNER, height),
    )
    tint, outer, highlight, *client = layers
    whole = (0, 0, width, height)
    return "".join(
        [
            ring(*tint, whole, stepped_path),
            *(ring(*line, box) for line in (outer, highlight) for box in between),
            *(ring(*line, whole) for line in client),
            *(
                original_corner(name, box, state, joint=False)
                for name, box in piece_boxes(0)
                if name in ("topleft", "topright", "bottomleft", "bottomright")
            ),
        ]
    )


def whole_frame_svg(state, *, originals=False):
    """The 96-DPI frame around a stretchable client, caption rows included."""
    # GTK 4 blends the slices' edge pixels into the stretched lines: a light joint would run along the client.
    layers = frame_layers(0, state, palette.FRAME_GLASS[state], RESTORED._replace(client_dark_mitred=False))
    paths = (
        original_frame(state, layers)
        if originals
        else "".join(
            f'<path d="{rounded_path(*outer)}{rounded_path(*inner)}" fill="{colour}" '
            f'fill-opacity="{alpha / 255:.4f}" fill-rule="evenodd"/>'
            for colour, alpha, outer, inner in layers
        )
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{RESTORED.width}" height="{RESTORED.height}">{paths}</svg>\n'
    )


def double_density(svg):
    """The same drawing for -gtk-scaled's second place, which GTK shows at half its size."""
    width, height = (int(re.search(rf'{side}="(\d+)"', svg).group(1)) for side in ("width", "height"))
    return svg.replace(
        f'width="{width}" height="{height}"',
        f'width="{2 * width}" height="{2 * height}" viewBox="0 0 {width} {height}"',
        1,
    )


def frame_slice_svg(state, dpi):
    if dpi == 96:
        return whole_frame_svg(state)
    width = border_sample_width(dpi)
    size = 2 * width + 1
    radius = DEVICE_RADIUS

    def contour(inset):
        rounded = max(radius - inset, 0)
        return rounded_path((inset, inset, size - inset, size - inset), (0, 0, rounded, rounded))

    rings = [(0, width, *palette.FRAME_GLASS[state])]
    for inset, role in ((0, "outer"), (1, "highlight"), (width - 2, "client_light"), (width - 1, "client_dark")):
        rings.append((inset, inset + 1, *palette.FRAME_LINES[role][state]))
    paths = "".join(
        f'<path d="{contour(outer)}{contour(inner)}" fill="{colour}" '
        f'fill-opacity="{alpha / 255:.4f}" fill-rule="evenodd"/>'
        for outer, inner, colour, alpha in rings
    )
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">{paths}</svg>\n'


def frame_picture(assets, name, dpi):
    return scaled_graphic(assets, name) if dpi == 96 else f'url("{assets / f"{name}.svg"}")'


def frame_css(directory, gtk4, dpi):
    frame = restored_csd(not gtk4)
    sample = border_sample_width(dpi)
    width = css_pixels(sample, dpi) if dpi == NATIVE_CAPTION_DPI else palette.BORDER
    assets = directory if gtk4 else directory.parent
    slices, extents, right, gap = sample, {}, width, 0
    if dpi == 96:
        # The caption rows are part of the picture: they reach down over the header, which has no border of its own.
        side, top = RESTORED.side, RESTORED.top
        slices = f"{top} {side} {side} {side}"
        extents = {"border_image_width": f"{top}px {side}px {side}px {side}px"}
        # GTK 4 clips the caption to the padding box: only the gap beyond Close is border there.
        gap = side - palette.BUTTON_RIGHT_INSET if gtk4 else 0
        right = side - gap
    return rule(
        frame,
        margin="0",
        padding=f"0 {gap}px 0 0" if gap else "0",
        border_radius="0",
        box_shadow="none",
        border_style="solid",
        border_color="transparent",
        border_width=f"0 {right:.6g}px {width:.6g}px {width:.6g}px",
        background_clip="padding-box" if gtk4 or dpi != 96 else "border-box",
        border_image=f"{frame_picture(assets, 'frame-active', dpi)} {slices} stretch",
        **extents,
    ) + rule(f"{frame}:backdrop", border_image_source=frame_picture(assets, "frame-inactive", dpi))


def lit_frame_css(directory, frame, gtk4):
    """The light on the glass, under the frame picture. GTK 4 paints the client with it, on top."""
    size, share = palette.CORNER_GLOW_SIZE, palette.SIDE_REFLECTION_SHARE
    side, top = RESTORED.side, RESTORED.top
    height = f"calc({100 * share:g}% + {top - share * (top + side):.6g}px)"
    assets = directory if gtk4 else directory.parent
    layers = [
        ("glow-left", f"{size}px {size}px", "0 0"),
        ("glow-right", f"{size}px {size}px", "100% 0"),
        ("reflection", f"{side - 2}px {height}", "1px 0"),
        ("reflection", f"{side - 2}px {height}", "calc(100% - 1px) 0"),
    ]
    client = (
        "linear-gradient(#f0f0f0, #f0f0f0)",
        f"calc(100% - {2 * side}px) calc(100% - {top + side}px)",
        f"{side}px {top}px",
    )
    painted = [client] if gtk4 else []

    def images(state):
        lights = [scaled_graphic(assets, f"{name}-{state}") for name, _, _ in layers]
        return ", ".join([image for image, _, _ in painted] + lights)

    return rule(
        frame,
        background_color="transparent",
        background_origin="border-box",
        background_clip="border-box",
        background_repeat="no-repeat",
        background_image=images("active"),
        background_size=", ".join(extent for _, extent, _ in painted + layers),
        background_position=", ".join(position for _, _, position in painted + layers),
    ) + rule(f"{frame}:backdrop", background_image=images("inactive"))


def device_frame_art(state):
    """The whole frame around a one-pixel client, in device pixels: glass, then the lines DWM draws over it."""
    width, height = DEVICE_FRAME

    def outline(inset):
        return rounded_path((inset, inset, width - inset, height - inset), (DEVICE_RADIUS - inset,) * 4)

    def around_client(distance, radius=0):
        left, top = DEVICE_BORDER - distance, DEVICE_CAPTION - distance
        return rounded_path((left, top, width - left, height - DEVICE_BORDER + distance), (radius,) * 4)

    lines = palette.FRAME_LINES
    dark, light = DEVICE_CLIENT_RADII
    rings = (
        (outline(0), around_client(0), *palette.FRAME_GLASS[state]),
        (outline(0), outline(1), *lines["outer"][state]),
        (outline(1), outline(2), *lines["highlight"][state]),
        (around_client(2, light), around_client(1, dark), *lines["client_light"][state]),
        (around_client(1, dark), around_client(0), *lines["client_dark"][state]),
    )
    return "".join(
        f'<path d="{outer}{inner}" fill="{colour}" fill-opacity="{alpha / 255:.4f}" fill-rule="evenodd"/>'
        for outer, inner, colour, alpha in rings
    )


def device_pixels(count):
    return f"{css_pixels(count, NATIVE_CAPTION_DPI):.6g}px"


def device_frame_tracks(border, lead, overhang):
    """A frame axis as the near edge, the stretched run and the far edge: each with its start and extent in the
    art, then its CSS position and size."""
    far = f"calc(100% - {overhang})"
    run = f"calc(100% - {overhang} - {device_pixels(lead + border)})"
    return (
        ("near", 0, lead, "0", device_pixels(lead)),
        ("run", lead, 1, device_pixels(lead), run),
        ("far", lead + 1, border, far, device_pixels(border)),
    )


def device_frame_pieces():
    """The eight frame pieces around the client, each with its box in the art and its CSS size and position."""
    names = {
        ("near", "near"): "top-left",
        ("near", "run"): "top",
        ("near", "far"): "top-right",
        ("run", "near"): "left",
        ("run", "run"): "client",
        ("run", "far"): "right",
        ("far", "near"): "bottom-left",
        ("far", "run"): "bottom",
        ("far", "far"): "bottom-right",
    }
    across, down = FRAME_OVERHANG
    pieces = {}
    for row, top, height, y, tall in device_frame_tracks(DEVICE_BORDER, DEVICE_CAPTION, down):
        for column, left, width, x, wide in device_frame_tracks(DEVICE_BORDER, DEVICE_BORDER, across):
            pieces[names[row, column]] = ((left, top, width, height), f"{wide} {tall}", f"{x} {y}")
    return pieces


def write_device_frame(directory):
    for state in palette.FRAME_GLASS:
        art = device_frame_art(state)
        for piece, ((left, top, width, height), _, _) in device_frame_pieces().items():
            if piece == "client":
                continue
            (directory / f"frame-{piece}-{state}.svg").write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
                f'viewBox="{left} {top} {width} {height}">{art}</svg>\n'
            )


def device_frame_css(directory):
    """The GTK 4 frame at 144 DPI, as layers on whole device pixels.

    GTK lays a border or padding out as its floor, and one below a pixel as a whole pixel, yet places and paints
    with the fractions. The thirds added here make both agree: 8 + 7 logical pixels across and 1 + 7 down hold the
    22 device pixels of two borders and the caption's 44, in a box one half device pixel larger at most. The far
    pieces stop at the overhang, the part of the box past its last whole device pixel, which whoever knows the
    window's size declares. A window clips its caption to its padding box: the border beside Close is only the
    gap Windows leaves there, the rest of it padding."""
    frame = restored_csd(False)
    third, border = css_pixels(0.5, NATIVE_CAPTION_DPI), css_pixels(DEVICE_BORDER, NATIVE_CAPTION_DPI)
    near, gap = math.floor(border), palette.BUTTON_RIGHT_INSET
    pieces = device_frame_pieces()

    def images(state):
        return ", ".join(
            "linear-gradient(#f0f0f0, #f0f0f0)"
            if piece == "client"
            else f'url("{directory / f"frame-{piece}-{state}.svg"}")'
            for piece in pieces
        )

    return rule(
        frame,
        margin="0",
        padding=f"0 {border + third - gap:.6g}px 0 {border - near:.6g}px",
        border_radius="0",
        box_shadow="none",
        border_style="solid",
        border_color="transparent",
        border_width=f"{third:.6g}px {gap}px {border + third:.6g}px {near}px",
        background_color="transparent",
        background_origin="border-box",
        background_clip="border-box",
        background_repeat="no-repeat",
        background_image=images("active"),
        background_size=", ".join(size for _, size, _ in pieces.values()),
        background_position=", ".join(position for _, _, position in pieces.values()),
    ) + rule(f"{frame}:backdrop", background_image=images("inactive"))


def caption_widths(dpi):
    if dpi != NATIVE_CAPTION_DPI:
        return {**palette.BUTTON_WIDTHS, "restore": palette.BUTTON_WIDTHS["maximize"]}
    native_maximize = css_pixels(40, NATIVE_CAPTION_DPI)
    return {**palette.LARGE_BUTTON_WIDTHS, "maximize": native_maximize, "restore": native_maximize}


def write_face(directory, kind, state, width, artwork, *, density=1, suffix=""):
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{density * width}" '
        f'height="{density * FACE_HEIGHT}" viewBox="0 0 {width} {FACE_HEIGHT}">{artwork}</svg>'
    )
    (directory / f"{kind}-{state}{suffix}.svg").write_text(svg)


def disabled_close_highlight(width):
    pixel = FACE_HEIGHT / 30
    return f'<path d="M{2 * pixel:g} {pixel / 2:g}H{width - 2 * pixel:g}" stroke="#F5F7F9" stroke-width="{pixel:g}"/>'


def disabled_close_glass(width):
    """Supply the lit glass below the disabled face where GTK has no DWM backdrop."""
    radii = caption_corner_radii("close", FACE_HEIGHT / 30, optical_close=True)
    rim = caption_rim(0, 0, width, FACE_HEIGHT, *radii) + "Z"
    return (
        '<linearGradient id="disabledGlass" x2="0" y2="1">'
        '<stop stop-color="#76A4C9"/><stop offset="1" stop-color="#6696BF"/>'
        "</linearGradient>",
        f'<path d="{rim}" fill="url(#disabledGlass)"/>',
    )


def device_line(path, colour, alpha):
    return f'<path d="{path}" stroke="{colour}" stroke-opacity="{alpha / 255:.3f}" fill="none"/>'


def inactive_group_face(kind, width):
    """This button's part of the inactive group's outline and joints, with its glyph."""
    scale = NATIVE_CAPTION_DPI / 96
    right, bottom = round(width * scale), round(FACE_HEIGHT * scale)
    left_columns, right_columns = INACTIVE_FACE_ENDS[kind]
    lines = [device_line(f"M0 0.5H{right}", *INACTIVE_TOP_LIGHT)]
    for depth, ink in enumerate(INACTIVE_GROUP_LINES):
        inset = depth + 0.5
        radius = INACTIVE_GROUP_CORNER - inset
        # The innermost line stops at a seam instead of lightening it.
        innermost = depth == len(INACTIVE_GROUP_LINES) - 1
        rim = caption_rim(
            int(innermost and INACTIVE_SEAM in left_columns) if left_columns else inset,
            0,
            right - (int(innermost and INACTIVE_SEAM in right_columns) if right_columns else inset),
            bottom - inset,
            0 if left_columns else radius,
            0 if right_columns else radius,
            left_edge=not left_columns,
            right_edge=not right_columns,
        )
        lines.append(device_line(rim, *ink))
    for columns, start, step in ((left_columns, 0.5, 1), (right_columns, right - 0.5, -1)):
        for index, (colour, alpha, last_row) in enumerate(columns):
            lines.append(device_line(f"M{start + step * index:g} 0V{last_row + 1}", colour, alpha))
    glyph_definitions, glyph = large_caption_glyph(
        kind,
        stops.GLYPHS[kind]["normal"],
        "face",
        (width - palette.LARGE_BUTTON_WIDTHS["maximize" if kind == "restore" else kind]) / 2,
    )
    return f'<defs>{glyph_definitions}</defs><g transform="scale({1 / scale:.8f})">{"".join(lines)}</g>{glyph}'


def original_face(kind, state):
    face = original_image(f"{kind}-{state}")
    if AURORAE_STATES[state][1] != "hot":
        return face
    return face + original_image(f"{kind}-glow", *(-reach for reach in ORIGINAL_GLOW_REACH))


def original_halo(kind, width):
    """The glow above and below the button; the hot face holds the rows between."""

    def strip(top, glow_top):
        image = original_image(f"{kind}-glow", -ORIGINAL_GLOW_REACH[0], glow_top - top)
        return f'<svg x="0" y="{top}" width="{width}" height="{GLOW_PADDING}" overflow="hidden">{image}</svg>'

    glow_top = GLOW_PADDING - ORIGINAL_GLOW_REACH[1]
    return strip(0, glow_top) + strip(GLOW_PADDING + FACE_HEIGHT, glow_top)


def uses_native_face(gtk4, dpi, kind, state):
    return dpi == NATIVE_CAPTION_DPI and (
        gtk4 or kind in ("minimize", "maximize") or (kind, state) == ("close", "deactivated")
    )


def write_caption_faces(directory, gtk4=False, dpi=96):
    directory.mkdir(parents=True, exist_ok=True)
    widths = caption_widths(dpi)
    for kind in BUTTON_FACES:
        width = widths[kind]
        if dpi == 96:
            defs, halo = exterior_glow(kind, width)
            depth = FACE_HEIGHT + 2 * GLOW_PADDING
            canvas = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{depth}"'
            (directory / f"{kind}-glow.svg").write_text(f"{canvas}>{original_halo(kind, width)}</svg>")
            (directory / f"{kind}-glow@2x.svg").write_text(
                f'{canvas} viewBox="{GLOW_PADDING} 0 {width} {depth}"><defs>{defs}</defs>{halo}</svg>'
            )
        # The 144-DPI glyphs and outlines already describe the device grid.
        # GTK 4 can load them at the output size and paint them at the same size.
        for state, (window, look) in AURORAE_STATES.items():
            native = uses_native_face(gtk4, dpi, kind, state)
            if native and gtk4 and (window, look) == ("inactive", "normal"):
                write_face(directory, kind, state, width, inactive_group_face(kind, width), density=dpi / 96)
                continue
            gtk3_backing = native and not gtk4
            straight_glyph = kind in ("maximize", "minimize")
            double_grid = (gtk3_backing and straight_glyph) or (
                not native and (gtk4 or kind in ("minimize", "restore"))
            )
            pixel_density = 2 if double_grid else None
            if dpi == 96:
                write_face(directory, kind, state, width, original_face(kind, state))
            elif not native:
                defs, shapes = button_state(kind, window, look, "face", cell_width=width)
                write_face(directory, kind, state, width, f"<defs>{defs}</defs>{shapes}")
            large_defs, large_shapes = button_state(
                kind,
                window,
                look,
                "face",
                large=True,
                cell_width=width,
                pixel_density=pixel_density,
                crisp_glyph=gtk3_backing or (gtk4 and kind == "close" and look in ("hot", "pressed")),
            )
            if (gtk4 or native) and kind == "close" and window == "active" and look == "disabled":
                glass_defs, glass = disabled_close_glass(width)
                large_defs += glass_defs
                large_shapes = glass + large_shapes + disabled_close_highlight(width)
            if gtk3_backing:
                # Align the bevel and glyph on the 2x GTK buffer before KWin samples it at 150%.
                large_shapes = f'<g transform="translate(0.25 0.375)">{large_shapes}</g>'
            write_face(
                directory,
                kind,
                state,
                width,
                f"<defs>{large_defs}</defs>{large_shapes}",
                density=dpi / 96 if native and gtk4 else 2,
                suffix="" if native else "@2x",
            )


def scaled_graphic(directory, name):
    low, high = ((directory / f"{name}{suffix}.svg").as_uri() for suffix in ("", "@2x"))
    return f'-gtk-scaled(url("{low}"), url("{high}"))'


def caption_background(directory, kind, state, width, gtk4, dpi):
    name = f"{kind}-{state}"
    if uses_native_face(gtk4, dpi, kind, state):
        graphic = f'url("{(directory / f"{name}.svg").as_uri()}")'
    else:
        graphic = scaled_graphic(directory, name)
    size = f"{width}px {FACE_HEIGHT}px"
    if dpi != 96:
        return graphic, size, ""
    if AURORAE_STATES[state][1] != "hot":
        return graphic, size, "box-shadow: none; "
    glow = palette.CLOSE_GLOW if kind == "close" else palette.CAPTION_GLOW
    return (
        f"{graphic}, {scaled_graphic(directory, f'{kind}-glow')}",
        f"{size}, {width}px {FACE_HEIGHT + 2 * GLOW_PADDING}px",
        f"box-shadow: 0 1px 4px {glow['colour']}; ",
    )


def caption_position(align, offset, dpi):
    position = f"{align} {offset:g}px" if offset >= 0 else f"{align} {offset:.6f}px"
    if dpi == 96:
        return f"{position}, {align} {offset - GLOW_PADDING:.6f}px"
    return position


def glass_background(glass):
    colour, alpha = glass
    red, green, blue = bytes.fromhex(colour[1:])
    return f"rgba({red},{green},{blue},{alpha / 255:.6f})"


def caption_css(directory, gtk4, dpi=96):
    device_frame = gtk4 and dpi == NATIVE_CAPTION_DPI
    rules = [
        rule(
            "headerbar, headerbar.titlebar, .titlebar.default-decoration",
            background="linear-gradient(to bottom, #e5f2fc, #c3dbee 48%, #b1cfe5 50%, #dae9f5)",
            color="#172836",
            border_bottom="1px solid #93aabe",
            border_radius="5px 5px 0 0",
            box_shadow="inset 0 1px rgba(255,255,255,.85)",
            min_height=f"{CAPTION_HEIGHT}px",
        ),
        """
headerbar:backdrop {
  background: linear-gradient(to bottom, #ecf1f5, #cad5de);
}
window:not(.nautilus-window) headerbar.titlebar:not(:backdrop) {
  background: linear-gradient(to bottom, #2d6ca5, #246399);
  box-shadow: inset 0 1px rgba(255,255,255,.5);
}
window.maximized:not(.nautilus-window) headerbar.titlebar:not(:backdrop) {
  background: linear-gradient(to bottom, #1d4775, #174273);
  color: white;
  border-bottom-color: #142e47;
  box-shadow: none;
}
headerbar windowcontrols button, headerbar button.titlebutton {
  padding: 0; margin: 0; border: none; border-radius: 0;
  background-color: transparent; background-repeat: no-repeat; box-shadow: none;
  background-position: center; background-origin: padding-box; background-clip: padding-box;
  min-height: 18px;
}
headerbar windowcontrols button:disabled, headerbar button.titlebutton:disabled {
  background-color: transparent; background-repeat: no-repeat;
  background-position: center; background-origin: padding-box; background-clip: padding-box;
  border: none; border-radius: 0; box-shadow: none;
}
headerbar windowcontrols button > image, headerbar button.titlebutton > image {
  opacity: 0; padding: 0; margin: 0;
}
""",
    ]
    if gtk4:
        rules.append("""
headerbar windowcontrols { border-spacing: 0; }
headerbar windowcontrols button:hover, headerbar windowcontrols button:active { box-shadow: none; }
headerbar windowcontrols button > image { min-width: 0; min-height: 0; -gtk-icon-size: 1px; }
""")
        rules.append(
            rule(
                "headerbar windowcontrols button, headerbar windowcontrols button:disabled",
                background_position=caption_position("center", 4, dpi),
            )
        )
        if dpi == NATIVE_CAPTION_DPI:
            # GtkWindowControls rounds the allocation of each button up to a
            # whole logical pixel. Realign the restored faces on the device grid.
            for kind, offset in GTK4_144_DPI_OFFSETS.items():
                rules.append(
                    f"window:not(.maximized) headerbar windowcontrols button.{kind} "
                    f"{{ transform: translateX({offset:.6f}px); }}"
                )
    else:
        rules.append(gtk3_caption_gaps(0))
        rules.append("""
headerbar.titlebar { padding: 0 5px; }
headerbar.titlebar .title, headerbar.titlebar .subtitle { margin: 0; padding: 0; }
headerbar.titlebar .title { font-size: 12px; font-weight: normal; text-shadow: 0 0 3px white; }
headerbar.titlebar .subtitle { font-size: 10px; }
headerbar.titlebar button.image-button:not(.titlebutton) {
  min-width: 22px; min-height: 22px; margin: 0; padding: 0 2px;
  background: transparent; border: 1px solid transparent; box-shadow: none;
}
headerbar.titlebar button.image-button:not(.titlebutton):hover {
  background: linear-gradient(#f3faff, #ccdfef); border-color: #869caf;
}
headerbar.titlebar button.image-button:not(.titlebutton):active,
headerbar.titlebar button.image-button:not(.titlebutton):checked {
  background: #bed5e8; border-color: #718da4;
}
headerbar.titlebar button.image-button:not(.titlebutton) image { -gtk-icon-style: symbolic; }
headerbar button.titlebutton { margin-bottom: 12px;
  transition: background-image 160ms linear, box-shadow 160ms linear; }
headerbar button.titlebutton.close { transition-duration: 176ms; }
headerbar button.titlebutton:hover { transition-duration: 80ms; box-shadow: 0 1px 4px #60d2ff; }
headerbar button.titlebutton.close:hover { transition-duration: 40ms; box-shadow: 0 1px 4px #ff805e; }
headerbar button.titlebutton:active, headerbar button.titlebutton:disabled {
  transition-duration: 0ms; box-shadow: none;
}
""")
        if dpi in RESTORED_CAPTION_ROWS:
            # The 96-DPI faces start below the frame picture's outer line.
            top = int(dpi == 96)
            below = RESTORED_CAPTION_ROWS[dpi] - FACE_HEIGHT - top
            rules.append(
                f"window:not(.maximized) headerbar button.titlebutton "
                f"{{ margin-top: {top}px; margin-bottom: {below}px; }}"
            )
    rules.append(f"""
window.maximized:not(.nautilus-window) headerbar windowcontrols button,
window.maximized:not(.nautilus-window) headerbar button.titlebutton {{
  background-position: {caption_position("center", maximized_caption_top(dpi), dpi)};
}}
""")
    if gtk4:
        rules.append(f"""
window.maximized:not(.nautilus-window) headerbar windowcontrols button.maximize,
window.maximized:not(.nautilus-window) headerbar button.titlebutton.maximize {{
  background-position: {caption_position("right", maximized_caption_top(dpi), dpi)};
}}
""")
    widths = caption_widths(dpi)
    for kind in BUTTON_FACES:
        button = "maximize" if kind == "restore" else kind
        prefix = "window.maximized " if kind == "restore" else ""
        selectors = [
            prefix + "headerbar " + part + "." + button for part in ("windowcontrols button", "button.titlebutton")
        ]
        width = widths[kind]
        minimum_width = math.ceil(width) if dpi == 144 else math.floor(width)
        for state, (window, look) in AURORAE_STATES.items():
            suffix = (":backdrop" if window == "inactive" else "") + {
                "normal": "",
                "hot": ":hover",
                "pressed": ":active",
                "disabled": ":disabled",
            }[look]
            selector = ", ".join(s + suffix for s in selectors)
            graphic, size, shadow = caption_background(directory, kind, state, width, gtk4, dpi)
            rules.append(
                f"{selector} {{ {shadow}min-width: {minimum_width}px; min-height: {FACE_HEIGHT}px; "
                f"background-image: {graphic}; "
                f"background-size: {size}; }}"
            )
    window = restored_csd(False) + ":not(.solid-csd):not(.nautilus-window)"
    # GTK 3 draws the background image from the client origin. GTK 4
    # includes the caption in that allocation. Keep the client opaque even
    # for widgets such as GtkFixed that do not paint their own background.
    caption_rows = palette.TITLE_HEIGHT if dpi == 96 else CAPTION_HEIGHT
    clear_band = f"transparent {caption_rows}px, #f0f0f0 {caption_rows}px" if gtk4 else "#f0f0f0, #f0f0f0"
    header = f"{window} > headerbar.titlebar"
    if dpi == 96:
        close_overlap = palette.BORDER - palette.BUTTON_RIGHT_INSET
        rules.append(
            rule(
                "window.maximized.csd:not(.solid-csd):not(.nautilus-window) > headerbar.titlebar:not(:backdrop)",
                background=glass_background(palette.MAXIMIZED_GLASS["active"]),
            )
        )
        rules.append(
            rule(
                f"{window}, window.maximized.csd:not(.solid-csd):not(.nautilus-window):not(:backdrop)"
                if not gtk4
                else "window.maximized.csd:not(.solid-csd):not(.nautilus-window):not(:backdrop)",
                background_color="transparent",
                background_image=f"linear-gradient(to bottom, {clear_band})",
            )
        )
        rules.append(
            rule(
                f"{header}, {header}:backdrop",
                background="none",
                box_shadow="none",
                border_bottom="none",
                min_height=f"{palette.TITLE_HEIGHT}px",
                **({} if gtk4 else {"margin_right": f"-{close_overlap}px"}),
            )
        )
        rules.append(lit_frame_css(directory, window if gtk4 else restored_csd(True), gtk4))
        if gtk4:
            rules.append(rule(f"{header} windowcontrols", transform=f"translateX({close_overlap}px)"))
    elif device_frame:
        # The frame's own layers hold the caption glass and the client lines below it.
        rules.append(
            rule(
                f"{header}, {header}:backdrop",
                background="none",
                box_shadow="none",
                border_bottom_color="transparent",
            )
        )
    else:
        rules.append(
            rule(
                window,
                background_color="transparent",
                background_image=f"linear-gradient(to bottom, {clear_band})",
            )
        )
        pixel = css_pixels(1, dpi)
        for state, pseudo in (("active", ":not(:backdrop)"), ("inactive", ":backdrop")):
            outer, highlight = (palette.FRAME_LINES[layer][state] for layer in ("outer", "highlight"))
            rim = ", ".join(
                f"inset 0 {depth * pixel:.6f}px alpha({ink}, {alpha / 255:.6f})"
                for depth, (ink, alpha) in enumerate((outer, highlight), 1)
            )
            glass = glass_background(palette.FRAME_GLASS[state])
            rules.append(rule(f"{header}{pseudo}", background=glass, box_shadow=rim))
    rules.append(rule(header, padding_left="0") if gtk4 else rule(header, padding="0"))
    rules.append(
        rule(
            f"{header} .title",
            color="#000000",
            font_size="12px",
            font_weight="normal",
            # GTK 4 centres the label's 17 rows on a half pixel.
            margin="0 0 1px" if gtk4 and dpi == 96 else "0",
            padding="0",
            text_shadow=title_glow("active", gtk4),
            # GTK 4's own style dims a background window's title.
            **({"filter": "none"} if gtk4 else {}),
        )
    )
    rules.append(rule(f"{header}:backdrop .title", text_shadow=title_glow("inactive", gtk4)))
    if gtk4:
        rules.append(
            rule(
                f"{header} windowcontrols button",
                background_position=caption_position("center", gtk4_caption_top(dpi), dpi),
            )
        )
        if device_frame:
            # The header ends where the client does. Close ends BUTTON_RIGHT_INSET inside the frame's painted
            # edge, and the faces start below its outer line.
            inset = css_pixels(DEVICE_BORDER + 0.5, dpi) - palette.BUTTON_RIGHT_INSET
            rules.append(
                rule(
                    f"{header} windowcontrols",
                    transform=f"translate(calc({inset:.6g}px - {FRAME_OVERHANG[0]}), {css_pixels(0.5, dpi):.6g}px)",
                )
            )
    return "\n".join(rules) + "\n" + (device_frame_css(directory) if device_frame else frame_css(directory, gtk4, dpi))


if __name__ == "__main__":
    if sys.argv[1] == "--write-buttons":
        directory = Path(sys.argv[2])
        dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 96
        write_caption_faces(directory, gtk4=True, dpi=dpi)
        write_caption_faces(directory / "gtk3", dpi=dpi)
        for state in ("active", "inactive"):
            if dpi == 96:
                (directory / f"frame-{state}.svg").write_text(whole_frame_svg(state, originals=True))
                (directory / f"frame-{state}@2x.svg").write_text(double_density(whole_frame_svg(state)))
            else:
                (directory / f"frame-{state}.svg").write_text(frame_slice_svg(state, dpi))
        if dpi == 96:
            for name, drawing in light_svgs(stepped_path).items():
                (directory / f"{name}.svg").write_text(drawing)
            for name, drawing in light_svgs().items():
                (directory / f"{name}@2x.svg").write_text(double_density(drawing))
        if dpi == NATIVE_CAPTION_DPI:
            write_device_frame(directory)
    else:
        directory = Path(sys.argv[1])
        dpi = int(sys.argv[2]) if len(sys.argv) > 2 else 96
        gtk4 = os.environ.get("GTK_VERSION") == "4.0"
        print(caption_css(directory if gtk4 else directory / "gtk3", gtk4, dpi))
