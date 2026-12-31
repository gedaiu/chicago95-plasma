"""Builds the Chicago95Luna GTK theme: the Windows XP Luna widget look for GTK 3 and GTK 4 programs.

    make_luna_gtk.py [--out DIR]
    make_luna_gtk.py --titlebar [--caption-assets DIR] [--dpi DPI]

Writes DIR/index.theme, DIR/gtk-3.0/gtk.css and DIR/gtk-4.0/gtk.css (default Chicago95Luna beside this file).
The colours and gradients are the ones of the Kvantum theme (luna/kvantum/stops.py, LunaStyle's measured
values), so the Qt and GTK widgets match. --titlebar prints the header bar block for ~/.config/gtk-N.0/gtk.css:
the vertical gradient of the Luna title bar from luna/palette.py, six pixel rounded top corners and the Trebuchet
MS bold caption with its dark shadow.
"""

import argparse
import base64
import importlib.util
import itertools
import math
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LUNA_ROOT = HERE.parent
sys.path.insert(0, str(LUNA_ROOT.parent / "lib"))
from gtk_geometry import GTK3_LUNA_CLEAR_BORDER_120, css_pixels, gtk3_caption_gaps  # noqa: E402
from gtk_header import restored_csd  # noqa: E402

THEME_NAME = "Chicago95Luna"
FONT_FAMILY = 'Tahoma, "Wine Tahoma", "DejaVu Sans Condensed", sans-serif'
CAPTION_FONT = '"Trebuchet MS", "Fira Sans", sans-serif'
CAPTION_SHADOW = "#0A1883"
# The face Setup freezes from Trebuchet at 13 pixels, the height Windows grid-fits it to at 96 DPI.
CAPTION_96 = dict(font_family='"Chicago95 Windows XP Caption 96 DPI", ' + CAPTION_FONT, font_size="9.75pt")
CAPTION_SIZE = "10pt"  # kdeglobals WM activeFont, the Luna font step's Trebuchet MS 10
TITLE_RADIUS = 6
NATIVE_TITLE_RADIUS = 8  # device pixels at any DPI: the stair of the window region is this circle's
INACTIVE_CAPTION = "#D8E4F8"
VERSIONS = ("3.0", "4.0")
# A fixed size XP dialog has a 3 pixel frame where a resizable window has 4: per side it keeps these bands of the
# window frame, counted from the outer edge on the left and from the face on the right and bottom (xprun.png,
# xpfont.png, xpcolour.png against xpnotepad.png).
DIALOG_FRAME_BANDS = {"left": (1, 2, 3), "right": (1, 2, 3), "bottom": (0, 2, 3)}
DIALOG_FRAME = 3
DIALOG_TITLE_HEIGHT = 29
SIDE_SHADING_WIDTH = 28  # the Aurorae decoration's CORNER_W, over which its title darkens towards each frame edge


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


slider = load_module("luna_slider_art", LUNA_ROOT / "lib/chicago95lunaslider.py")
plates = load_module("luna_plate_art", LUNA_ROOT / "lib/chicago95lunaplates.py")
COMBO_120_PLATE, combo_120_svg, spin_120_svg = plates.COMBO_120_PLATE, plates.combo_120_svg, plates.spin_120_svg
inputs = load_module("gtk_input_rules", LUNA_ROOT.parent / "lib/gtk_inputs.py")
kvantum = load_module("luna_kvantum_generator", LUNA_ROOT / "kvantum/make_luna_kvantum.py")
aurorae = load_module("luna_aurorae_generator", LUNA_ROOT / "aurorae/make_luna_aurorae.py")
aurorae_stops = aurorae.stops
stops = kvantum.stops
palette = kvantum.palette
GRADIENTS = kvantum.gradient_table()
FACE, SELECTION = palette.PALETTE["face"], palette.PALETTE["selection"]


def vertical(name):
    return (
        "linear-gradient(to bottom, "
        + ", ".join(f"{colour} {round(offset * 100)}%" for offset, colour in GRADIENTS[name])
        + ")"
    )


OFFSETS = ("0 {:g}px", "0 -{:g}px", "{:g}px 0", "-{:g}px 0")


def band_shadow(top, bottom, left, right, *, band_width=1, bottom_band_width=None):
    """Inset bands, each side's colours given from the outer edge in. GTK paints the last shadow on top, so
    the deepest band comes first and every shallower one covers all but its innermost pixel. A side given as None
    gets no bands."""
    if bottom_band_width is None:
        bottom_band_width = band_width
    widths = (band_width, bottom_band_width, band_width, band_width)
    sides = [
        (colours, offset, width)
        for colours, offset, width in zip((top, bottom, left, right), OFFSETS, widths, strict=True)
        if colours
    ]
    depth = min(len(colours) for colours, _, _ in sides)
    return ", ".join(
        f"inset {offset.format(band * width)} {colours[band - 1]}"
        for band in range(depth, 0, -1)
        for colours, offset, width in sides
    )


def dialog_frame(frame_left, frame_bottom):
    """The left, right and bottom of a dialog's frame; the right edge shares the bottom's colours, as Aurorae's does."""

    def kept(colours, side):
        return [colours[band] for band in DIALOG_FRAME_BANDS[side]]

    return band_shadow(
        None,
        kept(frame_bottom, "bottom")[::-1],
        kept(frame_left, "left"),
        kept(frame_bottom, "right")[::-1],
    )


def rgba(colour, opacity):
    return f"rgba({int(colour[1:3], 16)}, {int(colour[3:5], 16)}, {int(colour[5:7], 16)}, {opacity})"


def side_shading(overlay, direction, unit=1):
    """Aurorae's title side overlay: (distance from the frame edge, colour, opacity), held to SIDE_SHADING_WIDTH.
    The unit is the CSS length of one overlay pixel."""
    stops_text = ", ".join(f"{rgba(colour, opacity)} {distance * unit:g}px" for distance, colour, opacity in overlay)
    _, last_colour, last_opacity = overlay[-1]
    width = f"{SIDE_SHADING_WIDTH * unit:g}px"
    return (
        f"linear-gradient(to {direction}, {stops_text}, {rgba(last_colour, last_opacity)} {width}, transparent {width})"
    )


def corner_glow(light, dark):
    return band_shadow(light, dark, light, dark)


HOVER_SHADOW = corner_glow(stops.HOVER_RING_LIGHT, stops.HOVER_RING_DARK)
DEFAULT_SHADOW = band_shadow(
    stops.DEFAULT_RING_TOP, stops.DEFAULT_RING_BOTTOM, stops.DEFAULT_RING_SIDES, stops.DEFAULT_RING_SIDES
)


# The scroll bar's stepper buttons (chicago95lunascroll.py's measurements): GTK 4 has no steppers, so the trough
# paints them at its ends and keeps the slider off them with its padding; the trough's gradient runs across the bar.
STEPPER_SIZE = 17
STEPPER_FACE = ("#E1EBF8", "#CADBF3", "#B6CEEF")
STEPPER_BORDER = "#89B0E6"
STEPPER_ARROW = "#245CAB"
STEPPER_ARROWS = {
    "up": "5,10.5 8.5,6.5 12,10.5",
    "down": "5,6.5 12,6.5 8.5,10.5",
    "left": "10.5,5 6.5,8.5 10.5,12",
    "right": "6.5,5 10.5,8.5 6.5,12",
}
TROUGH_ACROSS = "linear-gradient(to %s, #EEEDE5 0%%, #F4F3EE 50%%, #FEFEFB 100%%)"


def stepper_svg(direction, disabled=False):
    stops_markup = "".join(
        f'<stop offset="{offset}" stop-color="{colour}"/>'
        for offset, colour in zip((0, 0.5, 1), STEPPER_FACE, strict=True)
    )
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{STEPPER_SIZE}" height="{STEPPER_SIZE}">'
        f'<defs><linearGradient id="f" x1="0" y1="0" x2="0" y2="1">{stops_markup}</linearGradient></defs>'
        f'<rect x="1.5" y="1.5" width="{STEPPER_SIZE - 3}" height="{STEPPER_SIZE - 3}" rx="2.5" fill="url(#f)"'
        f' stroke="{STEPPER_BORDER}"/>'
        f'<polygon points="{STEPPER_ARROWS[direction]}" fill="{STEPPER_ARROW}"/></svg>'
    )
    return svg.replace(STEPPER_ARROW, stops.DISABLED_TEXT) if disabled else svg


def stepper_image(direction, disabled=False):
    suffix = "-disabled" if disabled else ""
    return f'url("assets/stepper-{direction}{suffix}.svg")'


COMBO_ARROW_STATES = {
    "rest": ("blue-button", "#B6C7EF", stops.ARROW),
    "hover": ("blue-button-hover", "#FFC73C", stops.ARROW),
    "pressed": ("blue-button-pressed", "#A4B8E5", stops.ARROW_PRESSED),
    "disabled": ("disabled-face", "#E1DED5", "#CAC8BB"),
}


def combo_arrow_svg(gradient, border, ink):
    stops_markup = "".join(
        f'<stop offset="{offset:g}" stop-color="{colour}"/>' for offset, colour in GRADIENTS[gradient]
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="17" height="17" viewBox="0 0 17 17">\n'
        '  <defs><linearGradient id="face" x2="0" y2="1">'
        f"{stops_markup}</linearGradient></defs>\n"
        f'  <rect x="1" y="0.5" width="15" height="16" rx="1" fill="url(#face)" stroke="{border}"/>\n'
        f'  <path d="M5 6.7 8.5 10 12 6.7" fill="none" stroke="{ink}" stroke-width="1.8"/>\n'
        "</svg>\n"
    )


def data_uri(svg):
    return 'url("data:image/svg+xml;base64,' + base64.b64encode(svg.encode()).decode() + '")'


def checkbox_frame_svg(colour, scale):
    # The 13px and 25px XP resources both have a single physical pixel of outline.
    side = stops.INDICATOR_SIZE * scale
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{side}" height="{side}">'
        f'<rect x=".5" y=".5" width="{side - 1}" height="{side - 1}" '
        f'fill="none" stroke="{colour}"/></svg>\n'
    )


def indicator_svg(kind, colour, scale=1):
    side = stops.INDICATOR_SIZE
    if kind == "tick":
        # Windows XP picks the larger of these resources from 185 DPI.
        side = 13 if scale == 1 else 25
        mark = kvantum.marks.tick_svg(side, colour)
        if scale == 1:
            mark = f'<g shape-rendering="crispEdges">{mark}</g>'
    elif kind == "mixed":
        opacity = 1 if colour == stops.CHECK_MARK_DISABLED else kvantum.marks.MIXED_OPACITY
        mark = f'<rect x="3" y="3" width="7" height="7" fill="{colour}" fill-opacity="{opacity:g}"/>'
    else:
        side = 13 if scale == 1 else 25
        radius = kvantum.marks.RADIO_RADIUS[side]
        disabled = colour == stops.CHECK_MARK_DISABLED
        fill = kvantum.marks.RADIO_DISABLED if disabled else "url(#radioMark)"
        mark = "" if disabled else f"<defs>{kvantum.marks.radio_gradient(side)}</defs>"
        snap = ' shape-rendering="crispEdges"' if scale == 1 else ""
        mark += f'<circle cx="{side / 2}" cy="{side / 2}" r="{radius}" fill="{fill}"{snap}/>'
    physical = stops.INDICATOR_SIZE * scale
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{physical}" height="{physical}" '
        f'viewBox="0 0 {side} {side}">{mark}</svg>\n'
    )


def checkbox_rules():
    # Each layer occupies the full indicator. Keeping the outline in the SVG lets
    # the two density variants retain the one-device-pixel edge from XP.
    yield block(
        "check, checkbutton > check",
        min_width="13px",
        min_height="13px",
        margin="0 3px 0 0",
        padding="0",
        border="0",
        border_radius="0",
        background_repeat="no-repeat",
        background_position="center",
        box_shadow="none",
    )
    for selected, mark_kind in (("", None), (":checked", "tick"), (":indeterminate", "mixed")):
        for state in ("", ":hover", ":active", ":disabled"):
            disabled = state == ":disabled"
            frame = density_pair("checkbox-frame-disabled" if disabled else "checkbox-frame")
            layers = [frame]
            if mark_kind:
                colour = stops.CHECK_MARK_DISABLED if disabled else stops.CHECK_MARK
                layers.append(indicator_icon(mark_kind, colour))
            if state == ":hover":
                # XP surrounds the pale centre with a gold gradient.
                centre = "#F4F4F2" if selected else "#E7E7E3"
                layers.extend(
                    [
                        f"linear-gradient({centre}, {centre})",
                        "linear-gradient(to bottom right, #FFF0CF 11.5%, #FEDF9C 27%, #FCD074 42.5%, #FAC04E 61.5%, "
                        "#F8B330 88.5%)",
                    ]
                )
                sizes = ["100% 100%"] * (len(layers) - 2) + ["calc(100% - 6px) calc(100% - 6px)", "100% 100%"]
            else:
                if disabled:
                    colours = "#FFFFFF, #FFFFFF"
                elif state == ":active":
                    colours = "#B0B0A7 14%, #D7D5C8 50%, #F1EFDF 86%"
                elif selected:
                    colours = "#E2E2DD 14%, #F3F3F1 50%, #FFFFFF 86%"
                else:
                    colours = "#DCDCD7 14%, #F1F1EF 50%, #FFFFFF 86%"
                layers.append(f"linear-gradient(to bottom right, {colours})")
                sizes = ["100% 100%"] * len(layers)
            yield block(
                "check" + selected + state,
                background_image=", ".join(layers),
                background_size=", ".join(sizes),
                box_shadow="none",
            )


def notebook_rules():
    yield block(
        "notebook, notebook > header, notebook > header > tabs",
        padding="0",
        margin="0",
        border="0",
        box_shadow="none",
        background_image="none",
    )
    yield block(
        "notebook > stack, notebook > .frame",
        background_image=vertical("tab-page"),
        border="1px solid " + stops.PAGE_BORDER,
    )
    yield block(
        "notebook > header > tabs > tab",
        padding="0 5px",
        margin="0",
        min_height="16px",
        min_width="0",
        border_style="solid",
        border_color="transparent",
        border_radius="0",
        background_image="none",
        background_color="transparent",
        box_shadow="none",
        color="#000000",
    )
    yield block("notebook > header > tabs > tab label", padding="0", margin="0")
    for position, edge in (("top", "bottom"), ("bottom", "top"), ("left", "right"), ("right", "left")):
        header = f"notebook > header.{position}"
        horizontal = position in ("top", "bottom")
        yield block(
            header,
            background_image="linear-gradient(#919B9C, #919B9C)",
            background_repeat="no-repeat",
            background_position=edge,
            background_size="100% 1px" if horizontal else "1px 100%",
        )
        yield block(header + " + stack", **{f"border-{position}-width": "0"})
        for state, selected, hovered in (("", False, False), (":hover", False, True), (":checked", True, False)):
            if selected:
                edge_fill = "#E68B2C 0px, #E68B2C 1px, #919B9C 1px, #919B9C 100%"
                body_fill = "#E68B2C 0px, #E68B2C 1px, #FFC83C 1px, #FFC83C 2px, #FFC73C 2px, #FFC73C 3px, #FCFCFE 3px"
            else:
                edge_fill = (
                    "transparent 0px, transparent 2px, #919B9C 2px, #919B9C calc(100% - 1px), "
                    "transparent calc(100% - 1px)"
                )
                accent = "#91A7B4 2px, #91A7B4 3px, #FFFFFF 3px"
                if hovered:
                    accent = "#E68B2C 2px, #E68B2C 3px, #FFC83C 3px, #FFC83C 4px, #FFC73C 4px, #FFC73C 5px, #FFFFFF 5px"
                # The native 21px tab has a faster falloff near its white edge.
                # Place each colour at its sample centre to interpolate between rows at higher DPI.
                face = "#F0F0EA calc(100% - 2px)"
                if horizontal:
                    colours = (
                        "FEFEFE FCFCFB FAFAF9 F8F8F6 F6F6F3 F6F6F2 F5F5F1 F4F4F0 "
                        "F3F3EF F3F3EE F2F2ED F1F1ED F1F1EC F0F0EB F0F0EA"
                    ).split()
                    face = ", ".join(f"#{colour} {row + 4.5}px" for row, colour in enumerate(colours))
                body_fill = (
                    f"transparent 0px, transparent 2px, {accent}, {face}, "
                    "#ECEBE6 calc(100% - 2px), #ECEBE6 calc(100% - 1px), transparent calc(100% - 1px)"
                )
            yield block(
                header + " > tabs > tab" + state,
                border_width="0",
                border_image_source="none",
                background_image=(
                    f"linear-gradient(to {edge}, {edge_fill}), "
                    f"linear-gradient(to {edge}, {edge_fill}), "
                    f"linear-gradient(to {edge}, {body_fill})"
                ),
                background_size="1px 100%, 1px 100%, 1px 100%" if horizontal else "100% 1px, 100% 1px, 100% 1px",
                background_repeat="no-repeat, no-repeat, " + ("repeat-x" if horizontal else "repeat-y"),
                background_position="left top, right top, center" if horizontal else "left top, left bottom, center",
                background_origin="border-box",
                background_clip="border-box",
                min_height="21px" if horizontal else "14px",
                min_width="0" if horizontal else "21px",
                padding="0 6px" if horizontal else "6px 0",
            )
    yield block("notebook > header.top > tabs > tab:not(:checked) label", padding="2px 0 0")
    yield block("notebook > header.bottom > tabs > tab:not(:checked) label", padding="0 0 2px")
    yield block("notebook > header > tabs > tab:disabled", color=stops.DISABLED_TEXT)


def switch_svg(part, active=False, state="normal"):
    thumb = part == "thumb"
    width, height = (17, 17) if thumb else (36, 19)
    border = stops.DISABLED_BORDER if state == "disabled" else stops.CHECK_BORDER
    if thumb and state == "hovered":
        border = "#E59700"
    face = f'<rect width="{width}" height="{height}" rx="2" fill="{border}"/>'
    if thumb:
        name = {"pressed": "check-pressed", "disabled": "white-disabled"}.get(state, "button-body")
        colours = "".join(f'<stop offset="{t}" stop-color="{c}"/>' for t, c in GRADIENTS[name])
        content = (
            '<defs><linearGradient id="fill" gradientUnits="userSpaceOnUse" x1="0" y1="1.5" x2="0" y2="15.5">'
            f'{colours}</linearGradient></defs>{face}<rect x="1" y="1" width="15" height="15" fill="url(#fill)"/>'
        )
    else:
        fill = SELECTION if active and state != "disabled" else FACE
        ink = stops.DISABLED_TEXT if state == "disabled" else "#fff" if active else "#000"
        content = face + f'<rect x="1" y="1" width="34" height="17" fill="{fill}"/>'
        # The thumb covers one mark. GTK 4 mirrors the thumb in right-to-left layouts.
        for x in (9, 26):
            content += (
                f'<path d="M{x} 5v9" stroke="{ink}" stroke-width="2"/>'
                if active
                else f'<circle cx="{x + 0.5}" cy="9.5" r="3.625" fill="none" stroke="{ink}" stroke-width="2"/>'
            )
        if state == "focused":
            content += '<path d="M2 2.5h32m-32 14h32" stroke="black" stroke-dasharray="1 1"/>'
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">{content}</svg>\n'
    )


def switch_rules():
    yield block(
        "switch",
        min_width="34px",
        min_height="17px",
        padding="1px",
        margin="0",
        border="0",
        border_radius="0",
        box_shadow="none",
        outline="none",
        color="transparent",
        background_color="transparent",
        background_size="100% 100%",
        background_repeat="no-repeat",
        **{"-gtk-icon-source": "none", "-gtk-icon-shadow": "none"},
    )
    yield block("switch image, switch image:disabled", color="transparent", opacity="0", min_width="0", min_height="0")
    yield block(
        "switch slider",
        min_width="17px",
        min_height="17px",
        padding="0",
        margin="0",
        border="0",
        border_radius="0",
        box_shadow="none",
        background_color="transparent",
        background_size="100% 100%",
        background_repeat="no-repeat",
    )
    for active in (False, True):
        selector = "switch:checked" if active else "switch:not(:checked)"
        for state, pseudo in (
            ("normal", ""),
            ("hovered", ":hover"),
            ("pressed", ":active"),
            ("focused", ":focus"),
            ("disabled", ":disabled"),
        ):
            track = state if state in ("disabled", "focused") else "normal"
            yield block(
                selector + pseudo,
                color="transparent",
                background_image=f'url("assets/switch-{int(active)}-{track}.svg")',
            )
    for state, pseudo in (
        ("normal", ""),
        ("hovered", ":hover"),
        ("pressed", ":active"),
        ("focused", ":focus"),
        ("disabled", ":disabled"),
    ):
        thumb = "normal" if state == "focused" else state
        yield block(f"switch{pseudo} slider", background_image=f'url("assets/switch-thumb-{thumb}.svg")')


def groove_layers(orientation):
    """The two round ends and the rows of a track bar's groove."""
    edge, face, glint = slider.GROOVES[orientation]
    across = "bottom" if orientation == "horizontal" else "right"
    rows = f"{edge} 12.5%, {face[0]} 37.5%, {face[1]} 62.5%, {glint} 87.5%"
    ends = (f"{rgba(edge, 0.35)} 12.5%, {edge} 50%, {rgba(edge, 0.45)} 87.5%", solid_stops(slider.GROOVE_END_GLINT))
    return ", ".join(f"linear-gradient(to {across}, {stops})" for stops in (*ends, rows))


def solid_stops(colour):
    return f"{colour}, {colour}"


def progress_rules():
    """XP's progress bar at any density: a grey frame with an inner shadow, and segments of a green highlight."""
    marks = kvantum.marks
    period, chunk = marks.PROGRESS_120_PERIOD, marks.PROGRESS_120_CHUNK
    ramp = ", ".join(f"{colour} {at * 100:g}%" for at, colour in marks.PROGRESS_120_RAMP)
    yield block(
        "progressbar > trough",
        min_width="0",
        min_height="0",
        margin="0",
        border="1px solid #686868",
        border_radius="3px",
        background_color="#FFFFFF",
        background_image="none",
        box_shadow="inset 2px 2px 0 #EFEFEF, inset -1px -1px 0 #EFEFEF, inset 1px 1px 0 #BEBEBE",
    )
    yield block(
        "progressbar > trough > progress",
        min_width="0",
        min_height="0",
        padding="0",
        margin="0",
        border="none",
        border_radius="0",
        background_color="transparent",
    )
    segment = f"transparent 0px, transparent {chunk}px, #FFFFFF {chunk}px"
    rising = f"transparent 0px, transparent {chunk - 2}px, #F7F7F7 {chunk - 2}px, #F7F7F7 {chunk}px, #FFFFFF {chunk}px"
    falling = f"#F7F7F7 0px, #F7F7F7 2px, transparent 2px, transparent {chunk}px, #FFFFFF {chunk}px"
    for orientation, across, padding, near, far, bands in (
        ("horizontal", "bottom", "2px 1px 2px 3px", "left", "right", (segment, segment)),
        ("vertical", "right", "2px 2px 3px", "bottom", "top", (rising, falling)),
    ):
        level = orientation == "horizontal"
        cross = {"min_height" if level else "min_width": "11px"}
        bar = f"progressbar.{orientation} > trough"
        fills = [
            f"repeating-linear-gradient(to {travel}, {band}, #FFFFFF {period}px), linear-gradient(to {across}, {ramp})"
            for travel, band in zip((far, near), bands, strict=True)
        ]
        yield block(bar, padding=padding, **cross)
        yield block(f"{bar} > progress", background_image=fills[0], **cross)
        # A right-to-left or inverted bar counts its segments from the other end, on the fifth pixel of the track.
        yield block(
            f"{bar} > progress.{far}:not(.{near})",
            background_image=fills[1],
            background_size="calc(100% - 2px) 100%" if level else "100% calc(100% - 1px)",
            background_position=f"{near} center" if level else f"center {near}",
            background_repeat="no-repeat",
        )
    yield block(
        "progressbar > trough > progress.pulse",
        background_image=f"linear-gradient(to bottom, {ramp})",
    )


def scale_rules():
    yield block("scale", padding="0", margin="0")
    yield block("scale marks", padding="0", margin="0", border="0")
    yield block(
        "scale mark indicator",
        color="#A1A192",
        background_color="#A1A192",
        background_image="none",
        border="0",
        padding="0",
        margin="0",
    )
    yield block("scale.horizontal mark indicator", min_width="1px", min_height="3px")
    yield block("scale.vertical mark indicator", min_width="3px", min_height="1px")
    yield block(
        "scale trough",
        padding="0",
        margin="0",
        border="0",
        border_radius="0",
        box_shadow="none",
        min_width="0",
        min_height="0",
    )
    yield block("scale highlight, scale fill", background="none", border="0", box_shadow="none")
    yield block(
        "scale slider",
        padding="0",
        border="0",
        border_radius="0",
        box_shadow="none",
        background_color="transparent",
        background_repeat="no-repeat",
        background_size="100% 100%",
    )
    for orientation in ("horizontal", "vertical"):
        horizontal = orientation == "horizontal"
        yield block(
            f"scale.{orientation} trough",
            min_height="4px" if horizontal else "0",
            min_width="0" if horizontal else "4px",
            background_image=groove_layers(orientation),
            background_size="1px 100%, 1px 100%, 100% 100%" if horizontal else "100% 1px, 100% 1px, 100% 100%",
            background_position="left, right, center" if horizontal else "top, bottom, center",
            background_repeat="no-repeat",
        )
        yield block(
            f"scale.{orientation} slider",
            min_width="11px" if horizontal else "21px",
            min_height="21px" if horizontal else "11px",
            margin="-8px 0 -9px" if horizontal else "0 -9px 0 -8px",
        )
        before = f"scale.{orientation}.marks-before:not(.marks-after)"
        yield block(f"{before} slider", margin="-9px 0 -8px" if horizontal else "0 -8px 0 -9px")
        for state, pseudo in (("normal", ""), ("hover", ":hover"), ("pressed", ":active"), ("disabled", ":disabled")):
            for selector, point in (
                (f"scale.{orientation}", "after"),
                (before, "before"),
                (f"scale.{orientation}.marks-before.marks-after", "box"),
            ):
                yield block(
                    f"{selector} slider{pseudo}",
                    background_image=density_pair(f"slider-{orientation}-{state}-{point}"),
                )


def scale_backend_rules(version):
    """GTK 4 keeps the thumb inside its trough; GTK 3 centres it on the ends of the trough's content, which stops half
    a thumb short of the groove. The marks stand two pixels clear of the thumb, which overhangs the groove."""
    gtk3 = version == "3.0"
    rules = []
    for orientation, before, after in (("horizontal", "bottom", "top"), ("vertical", "right", "left")):
        scale = f"scale.{orientation}"
        rules += [
            block(f"{scale} marks.bottom", **{f"padding_{after}": "11px"}),
            block(f"{scale} marks.top", **{f"padding_{before}": f"{11 + gtk3}px"}),
            block(f"{scale}.marks-before.marks-after marks.top", **{f"padding_{before}": f"{10 + gtk3}px"}),
            block(f"{scale}.marks-after:not(.marks-before)", **{f"padding_{after}": "8px", f"padding_{before}": "1px"}),
            block(f"{scale}.marks-before:not(.marks-after)", **{f"padding_{before}": "8px"}),
        ]
    if not gtk3:
        return "\n".join(rules)
    for orientation, padding in (("horizontal", "0 5px"), ("vertical", "5px 0")):
        horizontal = orientation == "horizontal"
        rules.append(block(f"scale.{orientation} trough", padding=padding))
        # GTK3 draws its indicator line with inclusive endpoints (2 CSS pixels become 3).
        rules.append(
            block(
                f"scale.{orientation} mark indicator",
                min_height="2px" if horizontal else "1px",
                min_width="1px" if horizontal else "2px",
            )
        )
    return "\n".join(rules)


def scrollbar_grip_svg(horizontal):
    """Four bevel ridges with a transparent trailing pixel for centring."""
    width, height = (9, 11) if horizontal else (11, 9)
    transform = "" if horizontal else ' transform="matrix(0 1 1 0 0 0)"'
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">\n'
        f'  <g{transform}><rect width="8" height="11" fill="#ecf2fb"/>'
        '<path d="M.5 0v11m2-11v11m2-11v11m2-11v11" stroke="#98bae9"/></g>\n</svg>\n'
    )


def scrollbar_thumb_rules():
    for orientation, direction in (("horizontal", "bottom"), ("vertical", "right")):
        for state, gradient in (("", "thumb"), (":hover", "thumb-hover"), (":active", "thumb-pressed")):
            fill = vertical(gradient).replace("to bottom", f"to {direction}")
            yield block(
                f"scrollbar.{orientation} slider{state}",
                background_image=f'url("assets/scroll-grip-{orientation}.svg"), {fill}',
                background_repeat="no-repeat, no-repeat",
                background_position="center, center",
                background_size="9px 11px, 100% 100%" if orientation == "horizontal" else "11px 9px, 100% 100%",
            )
        yield block(f"scrollbar.{orientation} slider:disabled", background_image="none")


def density_pair(name):
    return f'-gtk-scaled(url("assets/{name}.svg"), url("assets/{name}@2.svg"))'


def indicator_icon(kind, colour):
    name = f"{kind}-{colour.lstrip('#')}"
    if kind != "mixed":
        return density_pair(name)
    return f'url("assets/{name}.svg")'


def radio_rules(assets=None):
    native_120dpi = assets is not None
    yield block(
        "radio, checkbutton > radio, radiobutton > radio",
        min_width="13px",
        min_height="13px",
        padding="0",
        margin="0 3px 0 0",
        border="0",
        background_color="transparent",
        background_repeat="no-repeat",
        background_position="center",
        box_shadow="none",
    )
    if native_120dpi:
        # The XP face is 16 physical pixels at 120 DPI. The indicator node
        # still needs a whole logical pixel allocation for GTK's layout.
        face_size = css_pixels(16, 120)
        yield block("radio", background_size=f"{face_size:g}px {face_size:g}px", background_position="left top")
    for checked in ("", ":checked"):
        for pseudo, state in (
            ("", "checked" if checked else "normal"),
            (":hover", "hover"),
            (":active", "pressed"),
            (":disabled", "disabled"),
        ):
            if native_120dpi:
                face = "normal" if state == "checked" else state
                layers = [f'url("{assets}/face-{face}.svg")']
                if checked:
                    mark = "disabled" if state == "disabled" else "normal"
                    layers.insert(0, f'url("{assets}/mark-{mark}.svg")')
            else:
                layers = [density_pair("radio-face-" + state)]
                if checked:
                    colour = stops.CHECK_MARK_DISABLED if state == "disabled" else stops.CHECK_MARK
                    layers.insert(0, indicator_icon("dot", colour))
            yield block("radio" + checked + pseudo, background_image=", ".join(layers))


def block(selectors, **properties):
    body = "".join(f"  {name.replace('_', '-')}: {value};\n" for name, value in properties.items())
    return f"{selectors} {{\n{body}}}\n"


TITLE_BARS = ("headerbar.titlebar", ".titlebar.default-decoration", "messagedialog .titlebar")


TITLE_120_BITMAP_ROWS, TITLE_120_ROWS, TITLE_120_TOP_ROWS = 30, 36, 10
TITLE_120_FACES = {"title-active": "title-active.svg", "title-inactive": "title-inactive.svg"}


def title_120_svg(name):
    """The title gradient as a texture of one row per device pixel. At 120 DPI XP keeps each row of the title bitmap
    one device pixel high from both edges and stretches the flat band after the tenth row. A stop sits at its row's
    centre, where the rasteriser samples it; GSK would average a CSS gradient across each pixel and smear the top
    rows."""
    stretch = TITLE_120_ROWS - TITLE_120_BITMAP_ROWS

    def device_row(offset):
        row = round(offset * (TITLE_120_BITMAP_ROWS - 1))
        return row if row < TITLE_120_TOP_ROWS else row + stretch

    stops_text = "".join(
        f'<stop offset="{(device_row(offset) + 0.5) / TITLE_120_ROWS:.5g}" stop-color="{colour}"/>'
        for offset, colour in GRADIENTS[name]
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="{TITLE_120_ROWS}">'
        f'<linearGradient id="rows" x1="0" y1="0" x2="0" y2="1">{stops_text}</linearGradient>'
        f'<rect width="8" height="{TITLE_120_ROWS}" fill="url(#rows)"/></svg>\n'
    )


def top_corners(dpi):
    radius = NATIVE_TITLE_RADIUS if dpi == 96 else TITLE_RADIUS
    return f"{radius}px {radius}px 0 0"


def title_rows(state):
    """The window decoration's own curve, a stop on the middle of each row it bends at."""
    curve = aurorae_stops.TITLE["inactive" if state else "active"]
    return f"linear-gradient(to bottom, {', '.join(f'{colour} {row + 0.5}px' for row, colour in curve)})"


def titlebar_state(state, gradient, overlay, caption, *, device_face=None, dpi=96):
    """The bar paints the gradient; its title label only the caption text, or it would lay a shorter gradient of its
    own over the bar's."""
    bars = [bar + state for bar in TITLE_BARS]
    text = dict(
        color=caption,
        text_shadow="none" if state else f"1px 1px 0 {CAPTION_SHADOW}",
        **(CAPTION_96 if dpi == 96 else dict(font_family=CAPTION_FONT, font_size=CAPTION_SIZE)),
        font_weight="bold",
    )
    face, unit = dict(background_color=GRADIENTS[gradient][0][1]), 1
    if device_face:
        # XP does not scale the ends of the title bitmap with the DPI.
        unit = DEVICE_STROKE
        face = dict(
            # The bar is a quarter of a device pixel taller than the face: that sliver stays the window's.
            background_color="transparent",
            background_size=f"auto, auto, 100% {TITLE_120_ROWS * DEVICE_STROKE:g}px",
            background_repeat="no-repeat",
        )
    return block(
        ", ".join(bars),
        background_image=f"{side_shading(overlay['left'], 'right', unit)}, "
        f"{side_shading(overlay['right'], 'left', unit)}, "
        + (caption_url(device_face) if device_face else title_rows(state) if dpi == 96 else vertical(gradient)),
        **face,
        border_radius=top_corners(dpi),
        **text,
    ) + block(", ".join(f"{bar} .title" for bar in bars), **text)


CAPTION_KINDS = aurorae.DPI_CAPTION_KINDS
CAPTION_ASSETS = Path("../caption")
# GTK 3 allocates integer CSS sizes. A 23px slot at 120 DPI holds the
# complete 27-device-pixel face and its fractional transparent gutter.
GTK3_CAPTION_TEXTURE_SIZE = 23
CAPTION_STATES = (
    ("", 0),
    (":backdrop", 4),
    (":hover", 1),
    (":active", 2),
    (":disabled", 3),
    (":backdrop:hover", 5),
    (":backdrop:active", 6),
    (":backdrop:disabled", 7),
)


def caption_filename(kind, index):
    return f"{kind}-{aurorae.STATE_NAMES[aurorae.caption_art_index(kind, index)]}.svg"


def original_filename(kind, index):
    return f"{kind}-{aurorae.STATE_NAMES[index]}.png"


def caption_url(asset):
    return 'url("' + (asset.as_uri() if asset.is_absolute() else asset.as_posix()) + '")'


def caption_controls(assets, *, gtk3=False, dpi=96):
    high_dpi = dpi == aurorae.LARGE_CAPTION_DPI
    if high_dpi:
        size = GTK3_CAPTION_TEXTURE_SIZE if gtk3 else css_pixels(aurorae.LARGE_CAPTION, dpi)
    else:
        size = aurorae.BUTTON
    size = f"{size:g}px"
    rules = [
        block("headerbar", min_height="26px", padding="2px 4px"),
        block(
            "headerbar button",
            min_width="21px",
            min_height="21px",
            padding="0 3px",
            margin="0 1px",
            border="1px solid " + stops.BORDER,
            border_radius="3px",
            color="#000000",
            background_color=FACE,
            background_image=vertical("button-body"),
            box_shadow="none",
        ),
        block("headerbar button:hover", background_image=vertical("button-body"), box_shadow=HOVER_SHADOW),
        block("headerbar button:active", background_image=vertical("button-pressed"), box_shadow="none"),
        block("headerbar windowcontrols", padding="0", margin="0"),
    ]
    if gtk3:
        # The larger 120-DPI slot includes the space between neighbouring faces.
        rules.append(gtk3_caption_gaps(0 if high_dpi else 2, close_gap=1 if high_dpi else None, trailing_margin=1))
    else:
        # GTK 4 rounds both margins separately. One spacing value preserves
        # the native 120-DPI pitch when the 27-pixel face is installed.
        rules.append(block("headerbar windowcontrols", border_spacing="1px" if high_dpi else "2px"))
    for kind in CAPTION_KINDS:
        css_kind = "maximize" if kind == "restore" else kind
        parent = "window.maximized headerbar" if kind == "restore" else "headerbar"
        bases = (f"{parent} button.titlebutton.{css_kind}", f"{parent} windowcontrols button.{css_kind}")
        position = "center"
        if high_dpi and not gtk3:
            # The 23-unit pitch paints 28.75 pixels at 125%. Move the outer
            # faces by a quarter pixel to keep the native 29-pixel spacing.
            # Raise every face by the same amount to align its vertical position.
            offset = css_pixels(0.25, dpi)
            horizontal = {"minimize": f"calc(50% - {offset:g}px)", "close": f"calc(50% + {offset:g}px)"}
            position = f"{horizontal.get(kind, 'center')} calc(50% - {offset:g}px)"
        rules.append(
            block(
                ", ".join(bases),
                min_width=size,
                min_height=size,
                padding="0",
                margin="0 1px",
                border="none",
                border_radius="0",
                background_color="transparent",
                background_repeat="no-repeat",
                background_position=position,
                background_size=f"{size} {size}",
                box_shadow="none",
            )
        )
        if not gtk3:
            rules.append(block(bases[1], margin="0"))
            if high_dpi and kind != "restore":
                # Move the whole native button to the device grid instead of
                # shifting its texture inside a clipped allocation.
                rules.append(
                    block(
                        ", ".join("window:not(.maximized) " + base for base in bases),
                        transform=f"translateY({css_pixels(0.25, dpi):g}px)",
                    )
                )
        rules.append(block(", ".join(base + " image" for base in bases), opacity="0"))
        for state, index in CAPTION_STATES:
            asset = assets / caption_filename(kind, index)
            image = caption_url(asset)
            doubled = caption_url(asset.with_name(asset.stem + "@2.svg"))
            if not high_dpi:
                image = caption_url(assets / original_filename(kind, index))
            if gtk3 or not high_dpi:
                image = f"-gtk-scaled({image}, {doubled})"
            rules.append(
                block(
                    ", ".join(base + state for base in bases),
                    background_image=image,
                    background_color="transparent",
                    box_shadow="none",
                )
            )
    return "\n".join(rules)


def device_frame_layers(near, far, overhang):
    """The frame at 125% as layers one device pixel wide, each side's colours given from the outer edge in: an
    inset shadow would start at the box's edge, which GTK 4 leaves past the window's last device pixel. The far
    bands and the face end at the overhang instead, and nothing paints beyond it. GTK antialiases every layer along
    the rounded top corners, where the lowest one shows through the others: the face keeps clear of them, over
    patches in the innermost bands' colours that reach the first whole device pixel past the radius."""
    across, down = overhang
    corner = math.ceil(TITLE_RADIUS / DEVICE_STROKE) * DEVICE_STROKE
    layers = []
    for band, (leading, trailing) in enumerate(zip(near, far, strict=True)):
        inset = band * DEVICE_STROKE
        upright = f"{DEVICE_STROKE}px {far_edge(0, down)}"
        layers += [
            (solid(trailing), f"{far_edge(inset, across)} 0", upright),
            (solid(leading), f"{inset:g}px 0", upright),
            (solid(trailing), f"0 {far_edge(inset, down)}", f"{far_edge(0, across)} {DEVICE_STROKE}px"),
        ]
    return [
        *layers,
        (solid(near[-1]), "0 0", f"{corner:g}px {corner:g}px"),
        (solid(far[-1]), f"{far_edge(0, across)} 0", f"{corner:g}px {corner:g}px"),
        (solid(FACE), f"{corner:g}px 0", f"{far_edge(2 * corner, across)} {far_edge(0, down)}"),
        (solid(FACE), f"0 {corner:g}px", f"{far_edge(0, across)} {far_edge(corner, down)}"),
    ]


def frame_picture(assets, state, piece):
    name = f"frame-{state}-{piece}"
    return f"-gtk-scaled({caption_url(assets / f'{name}.png')}, {caption_url(assets / f'{name}@2.svg')})"


def original_strip(gtk3, image, place, wider):
    """GTK 3 fades both ends of a stretched picture: a wider copy under the neighbours fills them."""
    return [(image, *place), *([(image, *wider)] if gtk3 else [])]


def original_title_layers(assets, state, gtk3):
    left, right, rows, clear = aurorae.CORNER_W, aurorae.RIGHT_W, aurorae.TOP_H, TITLE_RADIUS
    last_row = aurorae_stops.TITLE[state][-1][1]
    top = frame_picture(assets, state, "top")
    return layered(
        [
            (frame_picture(assets, state, "topleft"), "0 0", f"{left}px {rows}px"),
            (frame_picture(assets, state, "topright"), "100% 0", f"{right}px {rows}px"),
            *original_strip(
                gtk3,
                top,
                (f"{left}px 0", f"calc(100% - {left + right}px) {rows}px"),
                (f"{clear}px 0", f"calc(100% - {2 * clear}px) {rows}px"),
            ),
            (solid(last_row), f"0 {rows}px", "100% 100%"),
        ]
    )


def original_maximized_layers(assets, state):
    left, right, rows = aurorae.CORNER_W, aurorae.RIGHT_W, aurorae.MAX_ROWS
    middle = frame_picture(assets, state, "maximized")
    return layered(
        [
            (frame_picture(assets, state, "maximizedleft"), "0 0", f"{left}px {rows}px"),
            (frame_picture(assets, state, "maximizedright"), "100% 0", f"{right}px {rows}px"),
            (middle, f"{left}px 0", f"calc(100% - {left + right}px) {rows}px"),
            (middle, "0 0", f"100% {rows}px"),
            (solid(aurorae_stops.TITLE[state][-1][1]), f"0 {rows}px", "100% 100%"),
        ]
    )


def original_border_layers(assets, state, gtk3):
    """The title's pictures leave the window's top corners open: the face keeps clear of them."""
    left, right, rows, edge = aurorae.CORNER_W, aurorae.RIGHT_W, aurorae.TOP_H, aurorae.BORDER
    clear = TITLE_RADIUS
    side, longer = (f"{edge}px calc(100% - {rest}px)" for rest in (rows + edge, clear))
    return layered(
        [
            (frame_picture(assets, state, "bottomleft"), "0 100%", f"{left}px {edge}px"),
            (frame_picture(assets, state, "bottomright"), "100% 100%", f"{right}px {edge}px"),
            *original_strip(
                gtk3,
                frame_picture(assets, state, "bottom"),
                (f"{left}px 100%", f"calc(100% - {left + right}px) {edge}px"),
                ("0 100%", f"100% {edge}px"),
            ),
            *original_strip(
                gtk3, frame_picture(assets, state, "left"), (f"0 {rows}px", side), (f"0 {clear}px", longer)
            ),
            *original_strip(
                gtk3, frame_picture(assets, state, "right"), (f"100% {rows}px", side), (f"100% {clear}px", longer)
            ),
            (solid(FACE), f"{clear}px 0", f"calc(100% - {2 * clear}px) 100%"),
            (solid(FACE), f"0 {clear}px", f"100% calc(100% - {clear}px)"),
        ]
    )


def window_frame_css(gtk3, dpi, assets=CAPTION_ASSETS):
    frame = restored_csd(gtk3)
    device_layers = dpi == 120 and not gtk3
    width = 4
    if dpi == 120:
        width = 3 if gtk3 else css_pixels(4, dpi)
    # GTK lays out whole pixels, so the GTK 4 content stops three of them above the bottom edge, under the four
    # one-device-pixel bands' 3.2.
    bottom = width
    bottom_padding = 3 if dpi == 120 else bottom
    # GTK sizes the window from the whole pixels of its sides, so the frame passes the window's last device pixel by
    # their two fractions unless whoever knows the window's size declares another overhang.
    overhang = (f"var(--frame-overhang-x, {2 * (width - int(width)):g}px)", "var(--frame-overhang-y, 0px)")
    # Keep every color band inside the allocated frame at 120 DPI.
    bands = dict(
        band_width=width / len(palette.PALETTE["border_left"]),
        bottom_band_width=bottom / len(palette.PALETTE["border_bottom"]),
    )

    def painted(near, far):
        if device_layers:
            return dict(box_shadow="none", **layered(device_frame_layers(near, far[::-1], overhang)))
        return dict(box_shadow=band_shadow(None, far[::-1], near, far[::-1], **bands))

    active = dict(
        border="none",
        border_radius=top_corners(dpi),
        padding=f"0 {width:g}px {bottom_padding:g}px",
        margin="0",
        **painted(palette.PALETTE["border_left"], palette.PALETTE["border_bottom"]),
    )
    if gtk3:
        active.update(background_color=FACE, background_image="none")
    if gtk3 and dpi == 120:
        # GTK 3's 2x buffer is the window with the decoration's sides around it, and the compositor stretches a
        # buffer that is not whole device pixels. One clear pixel beside and below the three of frame makes each
        # axis' sides a multiple of four, which a window on the four-pixel grid keeps whole.
        clear = GTK3_LUNA_CLEAR_BORDER_120
        across = TITLE_RADIUS + clear
        active.update(
            border="0 solid transparent",
            border_width=f"0 {clear}px {clear}px",
            # The frame's corners keep their radius inside the clear sides.
            border_radius=f"{across}px {across}px 0 0 / {TITLE_RADIUS}px {TITLE_RADIUS}px 0 0",
            background_clip="padding-box",
        )
    inactive = painted(aurorae_stops.INACTIVE_BORDER_LEFT, aurorae_stops.INACTIVE_BORDER_BOTTOM)
    if device_layers:
        # The theme's 96 DPI rule keeps its inset bands in this state unless they are taken away here too.
        inactive = dict(box_shadow="none", background_image=inactive["background_image"])
    if dpi == 96:
        square = dict(box_shadow="none", border_radius="0")
        active.update(square, **original_border_layers(assets, "active", gtk3))
        inactive = dict(square, **original_border_layers(assets, "inactive", gtk3))
    rules = block(frame, **active) + block(f"{frame}:backdrop", **inactive)
    if dpi == 96:
        # XP's title bitmap spans the frame's sides: the bar reaches over them.
        rules += block(
            f"{restored_csd(False)} headerbar.titlebar",
            margin=f"0 -{width}px",
            padding="4px 5px 0 6px" if gtk3 else "4px 6px 0",
            border_radius="0",
            **original_title_layers(assets, "active", gtk3),
        )
        rules += block(
            f"{restored_csd(False)} headerbar.titlebar:backdrop", **original_title_layers(assets, "inactive", gtk3)
        )
        maximized = "window.maximized headerbar.titlebar"
        rules += block(
            maximized,
            min_height=f"{aurorae.MAX_ROWS}px",
            padding="0 2px 0 3px" if gtk3 else "0 3px",
            border_radius="0",
            **original_maximized_layers(assets, "active"),
        )
        rules += block(f"{maximized}:backdrop", **original_maximized_layers(assets, "inactive"))
        if gtk3:
            # The frame's node already lays the face, clear of the title's open corners.
            rules += block(restored_csd(False), background_color="transparent", background_image="none")
        # The faces, the icon and the text each stand on a row of their own.
        rules += block(f"{restored_csd(False)} headerbar.titlebar .title", margin="1px 0 0 2px")
        rules += block(f"{restored_csd(False)} headerbar.titlebar.chicago95-caption image", margin="0 0 2px")
        if not gtk3:
            # An odd row to spare would set the faces on half a pixel.
            bars = f"{restored_csd(False)} headerbar.titlebar", "window.maximized headerbar.titlebar"
            rules += block(", ".join(f"{bar} windowcontrols" for bar in bars), margin="0 0 1px")
    if dpi == 120 and gtk3:
        # A custom single-line GTK 3 title has no subtitle row contributing
        # to its natural minimum. Keep the 36-device-pixel restored caption.
        rules += block(f"{restored_csd(False)} headerbar.titlebar", margin="0", padding="0 4px 1px", min_height="28px")
    if dpi == 120 and not gtk3:
        # XP's title bitmap spans the frame's sides, so the bar reaches over them. GTK lays out whole pixels: the
        # frame takes three, and five from the right edge the caption faces are half a device pixel short of XP's.
        # GTK starts the bar at the fraction of the frame's side, and it is as wide as the window: stepping back by
        # the overhang, it ends on the window's last device pixel.
        fraction = width - int(width)
        step_back = f"calc({fraction:g}px - {overhang[0]})"
        rules += block(
            f"{restored_csd(False)} headerbar.titlebar",
            padding="1px 5px 2px 4px",
            margin=f"0 -{int(width)}px",
            transform=f"translateX({step_back})",
        )
        # XP's caption row sits two device pixels lower than GTK centres it, and starts seven in, where four whole
        # pixels are five. Both ends keep their place in the window, whatever the bar steps back by.
        lower = css_pixels(2, dpi)
        rules += block(
            f"{restored_csd(False)} headerbar windowcontrols",
            transform=f"translate({css_pixels(0.5, dpi) - fraction:g}px, {lower:g}px)",
        )
        rules += block(
            f"{restored_csd(False)} headerbar.titlebar box.start",
            transform=f"translate(calc({lower - fraction:g}px + {overhang[0]}), {lower:g}px)",
        )
    return rules


def titlebar_block(active, inactive, caption, assets=CAPTION_ASSETS, *, gtk3=False, dpi=96):
    faces = {name: assets / TITLE_120_FACES[name] if dpi == 120 and not gtk3 else None for name in (active, inactive)}
    return (
        titlebar_state("", active, aurorae_stops.SIDE_OVERLAY, "#FFFFFF", device_face=faces[active], dpi=dpi)
        + titlebar_state(
            ":backdrop", inactive, aurorae_stops.INACTIVE_SIDE_OVERLAY, caption, device_face=faces[inactive], dpi=dpi
        )
        + caption_controls(assets, gtk3=gtk3, dpi=dpi)
        + window_frame_css(gtk3, dpi, assets)
    )


def widget_rules():
    field_border = stops.FIELD_BORDER
    rules = [
        block("*", font_family=FONT_FAMILY, font_size="8pt", text_shadow="none", box_shadow="none", outline_width="0"),
        block(
            "window, dialog, .background, toolbar, statusbar, menubar, actionbar, paned > separator",
            background_color=FACE,
            background_image="none",
            color="#000000",
        ),
        block(
            ".statusbar, statusbar > box, statusbar > frame",
            background_color=FACE,
            background_image="linear-gradient(to bottom, #807C70, #B8B4A6 6%, #D6D1C0 10%, #ECE9D8 15%, "
            "#ECE9D8 66%, #E8E2D3 80%, #DCD6C1 95%, #DCDDC9)",
        ),
        # Compensate for the legacy GtkStatusbar's built-in widget margins.
        block(
            "statusbar > frame",
            margin="-6px -10px",
            border="none",
            border_radius="0",
            box_shadow="none",
        ),
        block("statusbar > frame > box", margin="-1px -2px -3px"),
        block("statusbar > box", padding="1px 2px 0"),
        block(
            ".statusbar statusbar, .statusbar statusbar > box, .statusbar statusbar > frame",
            background="transparent",
        ),
        block(
            ".statusbar > .status-pane:not(:last-child)",
            background_image="linear-gradient(to left, white 0.8px, #C4C1AA 0.8px, #C4C1AA 1.6px, transparent 1.6px)",
        ),
        block(
            "button",
            min_height="21px",
            padding="0 10px",
            border="1px solid " + stops.BORDER,
            border_radius="3px",
            background_image=vertical("button-body"),
            background_color="#F0F0EA",
            color="#000000",
        ),
        block("button:hover", box_shadow=HOVER_SHADOW),
        # GTK links a message box's buttons into one strip; XP spaced them 4 dialog units apart, 7 from the edges.
        block(
            "messagedialog .dialog-action-area > button:not(:first-child), "
            ".messagedialog .dialog-action-area > button:not(:first-child)",
            margin_left="6px",
        ),
        block("messagedialog .dialog-action-box, .messagedialog .dialog-action-box", padding="0 11px 11px 11px"),
        # GTK draws a message box's title itself, so no window manager frame surrounds it: its body draws one.
        block(
            "messagedialog .dialog-vbox",
            padding=f"0 {DIALOG_FRAME}px {DIALOG_FRAME}px {DIALOG_FRAME}px",
            box_shadow=dialog_frame(palette.PALETTE["border_left"], palette.PALETTE["border_bottom"]),
        ),
        block(
            "messagedialog .dialog-vbox:backdrop",
            box_shadow=dialog_frame(aurorae_stops.INACTIVE_BORDER_LEFT, aurorae_stops.INACTIVE_BORDER_BOTTOM),
        ),
        block("messagedialog .titlebar", min_height=f"{DIALOG_TITLE_HEIGHT}px"),
        block("button:active, button:checked", background_image=vertical("button-pressed"), box_shadow="none"),
        block("button:focus, button.default", box_shadow=DEFAULT_SHADOW),
        block("button.default:hover, button:focus:hover", box_shadow=HOVER_SHADOW),
        block(
            "button:disabled",
            border_color=stops.DISABLED_BORDER,
            background_image="none",
            background_color=GRADIENTS["disabled-face"][0][1],
            color=stops.DISABLED_TEXT,
            box_shadow="none",
        ),
        block(
            "button.flat, toolbar button, headerbar button",
            background_image="none",
            background_color="transparent",
            border_color="transparent",
        ),
        block(
            "button.flat:hover, toolbar button:hover",
            background_image=vertical("tool-hover"),
            border_color=stops.TOOL_BORDER,
            box_shadow="inset 0 -2px #E3E0D5, inset 0 -1px #D7D2C6",
        ),
        block(
            "button.flat:checked, toolbar button:checked",
            background_image=vertical("white"),
            border_color=stops.TOOL_BORDER_ON,
            box_shadow="none",
        ),
        block(
            "button.flat:active, toolbar button:active",
            background_image=vertical("tool-pressed"),
            border_color=stops.TOOL_BORDER_PRESSED,
            box_shadow="inset 0 2px #E3E1DA, inset 0 -2px #E6E5DE, inset 0 1px #DCDAD1, inset 0 -1px #EBEAE5",
        ),
        block(
            "entry, spinbutton, textview, .view, treeview.view",
            min_height="17px",
            padding="1px 2px",
            border="1px solid " + field_border,
            border_radius="0",
            background_color="#FFFFFF",
            background_image="none",
            color="#000000",
            box_shadow="inset 0 0 0 1px #FFFFFF",
        ),
        block(
            "entry:disabled, spinbutton:disabled",
            border_color=stops.DISABLED_BORDER,
            background_color=FACE,
            color=stops.DISABLED_TEXT,
        ),
        block(
            "selection, entry selection, text selection, .view:selected, row:selected, treeview.view:selected, "
            "menuitem:hover, modelbutton:hover, "
            "iconview:selected, calendar:selected",
            background_color=SELECTION,
            background_image="none",
            color="#FFFFFF",
        ),
        block(
            "spinbutton button, combobox button.combo, combobox button",
            background_image=vertical("blue-button"),
            border="1px solid #B2C7F5",
            border_radius="2px",
            min_width="15px",
            padding="0",
        ),
        block(
            "spinbutton button:hover, combobox button:hover",
            background_image=vertical("blue-button-hover"),
            box_shadow=f"inset 0 0 0 1px {stops.HOVER_BORDER}",
        ),
        block(
            "spinbutton button:active, combobox button:active",
            background_image=vertical("blue-button-pressed"),
            box_shadow="none",
        ),
        *radio_rules(),
        *checkbox_rules(),
        *notebook_rules(),
        block(
            "menu, .menu, .popup, popover.background > contents, popover.menu > contents",
            background_color="#FFFFFF",
            border="1px solid " + stops.MENU_BORDER,
            border_radius="0",
            padding="2px",
            color="#000000",
        ),
        block(
            "menuitem, modelbutton",
            min_height=f"{stops.SIZES['menu_item_height'] - 4}px",
            padding="0 4px",
            background_color="transparent",
            border_radius="0",
        ),
        block("menuitem:disabled, modelbutton:disabled", color=stops.DISABLED_TEXT),
        block("menu separator, popover separator", min_height="1px", margin="2px 0", background_color="#C6D7F1"),
        # GTK 4 popovers (GNOME Files' rename sheet): the popover node is .background, so the window rule would paint
        # it; the contents and the arrow are the white menu panel instead.
        block("popover.background", background_color="transparent", background_image="none", box_shadow="none"),
        block(
            "popover > contents",
            background_color="#FFFFFF",
            border="1px solid " + stops.MENU_BORDER,
            border_radius="0",
            padding="4px",
            color="#000000",
            box_shadow="none",
        ),
        block("popover > arrow", background_color="#FFFFFF", border="none", box_shadow="none"),
        block(
            "scrollbar",
            background_color="transparent",
            border="none",
            padding="0",
            margin="0",
            min_width=f"{stops.SIZES['scrollbar']}px",
            min_height=f"{stops.SIZES['scrollbar']}px",
        ),
        block(
            "scrollbar > range, scrollbar > range > trough, scrollbar contents, scrollbar trough",
            min_width=f"{stops.SIZES['scrollbar']}px",
            min_height=f"{stops.SIZES['scrollbar']}px",
            margin="0",
            padding="0",
            border="none",
            border_radius="0",
        ),
        block(
            "scrollbar.vertical trough",
            background_image=f"{stepper_image('up')}, {stepper_image('down')}, {TROUGH_ACROSS % 'right'}",
            background_repeat="no-repeat, no-repeat, repeat",
            background_position="center top, center bottom, center",
            padding="17px 0",
        ),
        block(
            "scrollbar.horizontal trough",
            background_image=f"{stepper_image('left')}, {stepper_image('right')}, {TROUGH_ACROSS % 'bottom'}",
            background_repeat="no-repeat, no-repeat, repeat",
            background_position="left center, right center, center",
            padding="0 17px",
        ),
        block(
            "scrollbar slider",
            min_width=f"{stops.SIZES['scrollbar'] - 2}px",
            min_height=f"{stops.SIZES['scrollbar'] - 2}px",
            margin="0",
            padding="0",
            border="1px solid #8AA3E6",
            border_radius="3px",
            background_image=vertical("thumb"),
        ),
        block("scrollbar slider:hover", background_image=vertical("thumb-hover")),
        block("scrollbar slider:active", border_color="#6F8DDB", background_image=vertical("thumb-pressed")),
        block(
            "scrollbar slider:disabled",
            border_color=stops.DISABLED_BORDER,
            background_image="none",
            background_color=FACE,
        ),
        *scrollbar_thumb_rules(),
        block("progressbar", padding="0", border="none", background_image="none"),
        *progress_rules(),
        *scale_rules(),
        block(
            "treeview header button, columnview header button, column-header button",
            min_height=f"{stops.SIZES['header_height']}px",
            padding="0 6px",
            border_style="solid",
            border_width="0 1px 1px 0",
            border_color=stops.MENU_BORDER,
            border_radius="0",
            background_image="none",
            background_color=FACE,
        ),
        block(
            "treeview header button:hover, columnview header button:hover",
            background_color=GRADIENTS["face-hover"][0][1],
            box_shadow=f"inset 0 -2px {stops.HOVER_BORDER}",
        ),
        block(
            "treeview header button:active, columnview header button:active",
            background_color=GRADIENTS["face-pressed"][0][1],
            box_shadow="none",
        ),
        block(
            "tooltip, tooltip.background",
            background_color="#FFFFE1",
            background_image="none",
            color="#000000",
            border="1px solid #000000",
            border_radius="0",
            padding="0",
        ),
        *switch_rules(),
        block("frame", border="1px solid " + stops.GROUP_BORDER, border_radius="4px"),
        block("frame > border", border="none", padding="0", margin="0"),
        block("separator", background_color=stops.MENU_BORDER, min_width="1px", min_height="1px"),
        block("label:disabled, *:disabled", color=stops.DISABLED_TEXT),
        block("label.title, headerbar .title", font_weight="bold"),
    ]
    return rules


LIBADWAITA_COLOURS = {
    "window-bg-color": FACE,
    "window-fg-color": "#000000",
    "view-bg-color": "#FFFFFF",
    "view-fg-color": "#000000",
    "headerbar-bg-color": FACE,
    "headerbar-fg-color": "#000000",
    "headerbar-border-color": FACE,
    "headerbar-backdrop-color": FACE,
    "headerbar-shade-color": "transparent",
    "headerbar-darker-shade-color": "transparent",
    "sidebar-bg-color": FACE,
    "sidebar-fg-color": "#000000",
    "sidebar-backdrop-color": FACE,
    "sidebar-border-color": stops.GROUP_BORDER,
    "sidebar-shade-color": "transparent",
    "secondary-sidebar-bg-color": FACE,
    "secondary-sidebar-fg-color": "#000000",
    "secondary-sidebar-backdrop-color": FACE,
    "secondary-sidebar-border-color": stops.GROUP_BORDER,
    "secondary-sidebar-shade-color": "transparent",
    "card-bg-color": "#FFFFFF",
    "card-fg-color": "#000000",
    "card-shade-color": "transparent",
    "dialog-bg-color": FACE,
    "dialog-fg-color": "#000000",
    "popover-bg-color": "#FFFFFF",
    "popover-fg-color": "#000000",
    "popover-shade-color": "transparent",
    "thumbnail-bg-color": "#FFFFFF",
    "thumbnail-fg-color": "#000000",
    "shade-color": "transparent",
    "scrollbar-outline-color": stops.MENU_BORDER,
    "accent-bg-color": SELECTION,
    "accent-fg-color": "#FFFFFF",
    "accent-color": SELECTION,
    "destructive-bg-color": "#CC0000",
    "destructive-fg-color": "#FFFFFF",
    "destructive-color": "#CC0000",
    "success-bg-color": stops.CHECK_MARK,
    "success-fg-color": "#000000",
    "success-color": stops.CHECK_MARK,
    "warning-bg-color": stops.HOVER_BORDER,
    "warning-fg-color": "#000000",
    "warning-color": stops.HOVER_BORDER,
    "error-bg-color": "#CC0000",
    "error-fg-color": "#FFFFFF",
    "error-color": "#CC0000",
    "border-color": stops.GROUP_BORDER,
}
LIBADWAITA_SETTINGS = {
    "border-opacity": "100%",
    "dim-opacity": "100%",
    "disabled-opacity": "100%",
    "window-radius": f"{TITLE_RADIUS}px",
}


def libadwaita_block():
    """libadwaita programs (GNOME Files among them) ignore gtk-theme-name and paint from these custom properties,
    read from the user's gtk.css (Setup imports the sheet there); the @define-color twins serve plain GTK 4 programs."""
    properties = "\n".join(
        f"  --{name}: {value};" for name, value in {**LIBADWAITA_COLOURS, **LIBADWAITA_SETTINGS}.items()
    )
    defines = "\n".join(
        f"@define-color {name.replace('-', '_')} {value};" for name, value in LIBADWAITA_COLOURS.items()
    )
    return f":root {{\n{properties}\n}}\n{defines}\n{FILES_ADDRESS}"


FILES_ADDRESS = """
/* GNOME Files uses breadcrumbs where XP Explorer had a single Address field. */
.nautilus-window .nautilus-pathbar {
  background: #ffffff;
  border: 1px solid #7f9db9;
  border-radius: 0;
  padding: 0;
  box-shadow: none;
}
.nautilus-window .nautilus-pathbar button {
  min-height: 18px;
  margin: 0 2px;
  padding: 0 4px;
  border: none;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
}
.nautilus-window .nautilus-pathbar > menubutton > button box,
.nautilus-window .nautilus-pathbar > menubutton > button contents,
.nautilus-window .nautilus-pathbar > menubutton > button image {
  min-height: 0;
  margin: 0;
  padding: 0;
  -gtk-icon-size: 14px;
}
.nautilus-window .nautilus-pathbar label {
  font-size: 11px;
  font-weight: normal;
}
.nautilus-window .nautilus-pathbar button:hover {
  background: #eff5fb;
  box-shadow: inset 0 0 0 1px #a2bfd9;
}
.nautilus-window .nautilus-pathbar button:active {
  background: #d2e2f3;
  box-shadow: inset 0 0 0 1px #7f9db9;
}
"""


def indicator_backend_rules(version):
    # GTK3 draws a builtin black symbol over themed backgrounds unless suppressed.
    # GTK4's icon-size request otherwise expands the 13px box to 18px.
    return block("check, radio", **({"_gtk_icon_source": "none"} if version == "3.0" else {"_gtk_icon_size": "11px"}))


def scrollbar_backend_rules(version):
    rules = []
    if version == "3.0":
        rules.append(
            block(
                "scrollbar",
                **{
                    "_GtkScrollbar_has_backward_stepper": "true",
                    "_GtkScrollbar_has_forward_stepper": "true",
                },
            )
        )
        rules.append(
            block(
                "scrollbar button, scrollbar button:disabled",
                min_width="17px",
                min_height="17px",
                padding="0",
                margin="0",
                border="none",
                box_shadow="none",
                background_color="transparent",
                background_repeat="no-repeat",
                background_position="center",
                _gtk_icon_source="none",
            )
        )
    for orientation, first, last, across in (
        ("horizontal", "left", "right", "bottom"),
        ("vertical", "up", "down", "right"),
    ):
        rules.append(block(f"scrollbar.{orientation}", background_image=TROUGH_ACROSS % across))
        if version == "3.0":
            rules.append(block(f"scrollbar.{orientation} trough", padding="0", background_image=TROUGH_ACROSS % across))
            for node, direction in (("up", first), ("down", last)):
                for state, disabled in (("", False), (":disabled", True)):
                    rules.append(
                        block(
                            f"scrollbar.{orientation} button.{node}{state}",
                            background_image=stepper_image(direction, disabled),
                        )
                    )
        else:
            rules.append(
                block(
                    f"scrollbar.{orientation}:disabled trough",
                    background_image=f"{stepper_image(first, True)}, {stepper_image(last, True)}, "
                    + TROUGH_ACROSS % across,
                )
            )
    return "\n".join(rules) + "\n"


def input_backend_rules(version):
    # Committed themes use relative asset paths and remain relocatable.
    root = HERE / THEME_NAME
    rules = inputs.input_css(root, version, luna=True)
    rules = rules.replace((root / f"gtk-{version}").as_uri() + "/", "").replace(root.as_uri() + "/", "../")
    if version == "3.0":
        # Keep the checkbox's 13px face and adjust its placement in the GTK 3 row.
        rules += block("checkbutton > check", margin_top="2px")
    return rules


def notebook_backend_rules(version):
    """GTK 3 gives a side tab's label one more row than GTK 4 does; without it both draw the same 26 pixel tab."""
    if version != "3.0":
        return ""
    side_labels = ", ".join(f"notebook > header.{side} > tabs > tab label" for side in ("left", "right"))
    return block(side_labels, margin_bottom="-1px")


def view_backend_rules(version):
    """GTK 3 fields in XP's colours: a disabled or read-only field keeps the field border around a plain face and a
    list box is a white field. GTK 3 never draws a text view's border, which is four background edges instead, and
    paints a tree view's around every cell, so a tree has none of its own. A framed scrolled window has the field
    border and draws it for the view it holds."""
    if version != "3.0":
        return ""
    edge = solid(FIELD_BORDER)
    return "\n".join(
        [
            block(
                "entry:disabled, spinbutton:disabled, entry.chicago95-read-only:not(:disabled)",
                border_color=FIELD_BORDER,
                box_shadow="none",
            ),
            block("treeview.view, textview.view", border="none", box_shadow="none"),
            block(
                "textview.view",
                padding="2px 3px",
                background_image=", ".join([edge] * 4),
                background_position="left top, left bottom, left top, right top",
                background_size="100% 1px, 100% 1px, 1px 100%, 1px 100%",
                background_repeat="no-repeat",
            ),
            block("textview.view:disabled", background_color=FACE),
            block("scrolledwindow.frame", border=f"1px solid {FIELD_BORDER}"),
            block("scrolledwindow.frame textview.view", background_image="none"),
            block("list", padding="1px", border=f"1px solid {FIELD_BORDER}", background_color="#FFFFFF"),
            block("scrolledwindow.frame list", border="none"),
        ]
    )


def build_css(version):
    header = f"/* Chicago95Luna GTK {version}: generated by luna/gtk/make_luna_gtk.py */\n"
    adwaita = libadwaita_block() if version == "4.0" else ""
    return (
        header
        + adwaita
        + indicator_backend_rules(version)
        + "\n".join(widget_rules())
        + scale_backend_rules(version)
        + scrollbar_backend_rules(version)
        + input_backend_rules(version)
        + notebook_backend_rules(version)
        + view_backend_rules(version)
        + "\n"
        + titlebar_block("title-active", "title-inactive", INACTIVE_CAPTION, gtk3=version == "3.0")
    )


def build_index():
    return (
        f"[Desktop Entry]\nType=X-GNOME-Metatheme\nName={THEME_NAME}\nComment=Windows XP Luna widgets\n"
        f"Encoding=UTF-8\n\n[X-GNOME-Metatheme]\nGtkTheme={THEME_NAME}\nMetacityTheme={THEME_NAME}\nIconTheme=Chicago95\n"
    )


def write_caption_faces(folder, large, *, density=1):
    folder.mkdir(parents=True, exist_ok=True)
    if large and density == 1:
        for name, filename in TITLE_120_FACES.items():
            (folder / filename).write_text(title_120_svg(name))
    intrinsic = (density * aurorae.BUTTON,) * 2 if density > 1 else None
    for kind in CAPTION_KINDS:
        for index in sorted({aurorae.caption_art_index(kind, index) for _, index in CAPTION_STATES}):
            path = folder / caption_filename(kind, index)
            if density > 1:
                path = path.with_name(f"{path.stem}@{density}.svg")
            if large and density > 1:
                size = (density * GTK3_CAPTION_TEXTURE_SIZE,) * 2
                face_span = GTK3_CAPTION_TEXTURE_SIZE * aurorae.LARGE_CAPTION_DPI / 96
                padding = (face_span - aurorae.LARGE_CAPTION) / 2
                # A quarter device pixel aligns the upper rim after GTK’s
                # 2× backing buffer is sampled at the 125% output scale.
                face = aurorae.caption_face_svg(
                    kind,
                    index,
                    large,
                    intrinsic_size=size,
                    padding=padding,
                    offset_y=-0.25,
                )
            else:
                face = aurorae.caption_face_svg(kind, index, large, intrinsic_size=intrinsic)
            path.write_text(face)


DEVICE_OVERHANG_X, DEVICE_OVERHANG_Y = "var(--device-overhang-x, 0px)", "var(--device-overhang-y, 0px)"
BUTTON_120_STATES = (
    ("normal", ("",)),
    ("default", (".default", ":focus")),
    ("hover", (":hover",)),
    ("pressed", (":active", ":checked")),
    ("disabled", (":disabled",)),
)


DEVICE_STROKE = 0.8
FIELD_BORDER = "#7F9DB9"
NATIVE_DISABLED_TEXT = "#ACA899"
DISABLED_FIELD_RING = "#F7F7EF"


def solid(colour):
    return f"linear-gradient({colour}, {colour})"


def soft_ring(colour, inner, outer, outside="transparent"):
    """Radial stops for a ring between two radii whose edges fade over half a device pixel."""
    fade = DEVICE_STROKE / 4
    return (
        f"transparent {inner - fade:g}px, {colour} {inner + fade:g}px, "
        f"{colour} {outer - fade:g}px, {outside} {outer + fade:g}px"
    )


def round_corners(colour, outside, inner, outer):
    """Four corner tiles: a quarter ring of the frame colour between two radii, the outside colour beyond it."""
    far_x, far_y = f"calc(100% - {DEVICE_OVERHANG_X})", f"calc(100% - {DEVICE_OVERHANG_Y})"
    ring, tile = soft_ring(colour, inner, outer, outside), f"{outer:g}px"
    return [
        (f"radial-gradient(circle at {centre}, {ring})", position, f"{tile} {tile}")
        for centre, position in (
            ("100% 100%", "0 0"),
            ("0 100%", f"{far_x} 0"),
            ("100% 0", f"0 {far_y}"),
            ("0 0", f"{far_x} {far_y}"),
        )
    ]


def device_box(rings, face, marks=()):
    """Background layers for one-device-pixel rings, outermost first, around a face, ending at the last whole pixel.
    A ring of two colours has the first above and to the left. Marks are (image, position, size) painted over them."""
    images, positions, sizes = [], [], []

    def layer(colour, position, size):
        images.append(f"linear-gradient({colour}, {colour})")
        positions.append(position)
        sizes.append(size)

    for image, position, size in marks:
        images.append(image)
        positions.append(position)
        sizes.append(size)
    for depth, ring in enumerate(rings):
        lead, trail = (ring, ring) if isinstance(ring, str) else ring
        inset = depth * DEVICE_STROKE
        far_x = f"calc(100% - {inset:g}px - {DEVICE_OVERHANG_X})"
        far_y = f"calc(100% - {inset:g}px - {DEVICE_OVERHANG_Y})"
        across = f"calc(100% - {2 * inset:g}px - {DEVICE_OVERHANG_X}) {DEVICE_STROKE}px"
        down = f"{DEVICE_STROKE}px calc(100% - {2 * inset:g}px - {DEVICE_OVERHANG_Y})"
        layer(lead, f"{inset:g}px {inset:g}px", across)
        layer(trail, f"{inset:g}px {far_y}", across)
        layer(lead, f"{inset:g}px {inset:g}px", down)
        layer(trail, f"{far_x} {inset:g}px", down)
    inset = len(rings) * DEVICE_STROKE
    layer(
        face,
        f"{inset:g}px {inset:g}px",
        f"calc(100% - {2 * inset:g}px - {DEVICE_OVERHANG_X}) calc(100% - {2 * inset:g}px - {DEVICE_OVERHANG_Y})",
    )
    return {
        "border": "none",
        "box_shadow": "none",
        "background_color": "transparent",
        "background_image": ", ".join(images),
        "background_position": ", ".join(positions),
        "background_size": ", ".join(sizes),
        "background_repeat": "no-repeat",
    }


def device_progress_chunks(travel, across, gaps=(("#ffffff", 2),)):
    period = kvantum.marks.PROGRESS_120_PERIOD
    edges = [period - sum(length for _, length in gaps)]
    bands = ["transparent 0px", f"transparent {edges[0] * DEVICE_STROKE:g}px"]
    for colour, length in gaps:
        edges.append(edges[-1] + length)
        bands += [f"{colour} {edges[-2] * DEVICE_STROKE:g}px", f"{colour} {edges[-1] * DEVICE_STROKE:g}px"]
    ramp = ", ".join(f"{colour} {at * 100:g}%" for at, colour in kvantum.marks.PROGRESS_120_RAMP)
    return f"repeating-linear-gradient(to {travel}, {', '.join(bands)}), linear-gradient(to {across}, {ramp})"


def device_group_box():
    """The group box frame: one device pixel wide, round at the corners, starting half way down the title."""
    colour, top, corner = stops.GROUP_BORDER, "6.4px", 3.2
    far_x, far_y = f"calc(100% - {DEVICE_OVERHANG_X})", f"calc(100% - {DEVICE_OVERHANG_Y})"
    across = f"calc(100% - {2 * corner:g}px - {DEVICE_OVERHANG_X}) {DEVICE_STROKE}px"
    down = f"{DEVICE_STROKE}px calc(100% - {top} - {2 * corner:g}px - {DEVICE_OVERHANG_Y})"
    ring = soft_ring(colour, corner - DEVICE_STROKE, corner)
    layers = [
        (f"linear-gradient({colour}, {colour})", position, size)
        for position, size in (
            (f"{corner:g}px {top}", across),
            (f"{corner:g}px {far_y}", across),
            ("0 9.6px", down),
            (f"{far_x} 9.6px", down),
        )
    ] + [
        (f"radial-gradient(circle at {centre}, {ring})", position, f"{corner:g}px {corner:g}px")
        for centre, position in (
            ("100% 100%", f"0 {top}"),
            ("0 100%", f"{far_x} {top}"),
            ("100% 0", f"0 {far_y}"),
            ("0 0", f"{far_x} {far_y}"),
        )
    ]
    images, positions, sizes = zip(*layers, strict=True)
    return block(
        "frame",
        border="none",
        border_radius="0",
        background_color="transparent",
        background_image=", ".join(images),
        background_position=", ".join(positions),
        background_size=", ".join(sizes),
        background_repeat="no-repeat",
    )


def device_stacked_spin():
    """The spin box as XP arranges it: the editor, then two 19x13 device pixel buttons, one over the other."""
    widget = "box.chicago95-stacked-spin"
    editor = f"{widget} > spinbutton:not(.vertical)"
    stepper = f"{widget} > box > button"
    bare = dict(min_width="0", min_height="0", padding="0", margin="0", border="none", box_shadow="none")
    yield block(widget, **device_box([FIELD_BORDER], "#ffffff"))
    compartment = (
        solid("#ffffff"),
        f"{far(DEVICE_STROKE)} {DEVICE_STROKE}px",
        f"{21 * DEVICE_STROKE:g}px {far(2 * DEVICE_STROKE, DEVICE_OVERHANG_Y)}",
    )
    yield block(f"{widget}:disabled", **device_box([FIELD_BORDER], FACE, marks=[compartment]))
    yield block(editor, background="none", **bare)
    yield block(f"{editor} > button", background="none", _gtk_icon_source="none", **bare)
    yield block(f"{editor} > text", min_height="13px", padding="2px 3px 9px 2px")
    yield block(
        f"{stepper}, {stepper}:hover, {stepper}:active, {stepper}:disabled",
        **{**bare, "min_width": "17px", "min_height": "12px"},
        border_radius="0",
        background_color="transparent",
        background_repeat="no-repeat",
        background_size="15.2px 10.4px",
    )
    for direction, position in (("up", "0 1.6px"), ("down", "0 0")):
        yield block(
            f"{stepper}.{direction}",
            background_image=f'url("assets/spin-{direction}.svg")',
            background_position=position,
        )
        yield block(f"{stepper}.{direction}:disabled", background_image=f'url("assets/spin-{direction}-disabled.svg")')


def device_scale_rules():
    """The 120-DPI track bar. GTK places its nodes on whole logical pixels, half a device pixel above the native
    rows, so the groove and the thumb are drawn one device pixel into nodes that leave room for it."""
    states = (("normal", ""), ("hover", ":hover"), ("pressed", ":active"), ("disabled", ":disabled"))
    rows = (DEVICE_STROKE, 2 * DEVICE_STROKE, 4 * DEVICE_STROKE)
    depths = (DEVICE_STROKE, 2 * DEVICE_STROKE, DEVICE_STROKE)
    for orientation in ("horizontal", "vertical"):
        horizontal = orientation == "horizontal"
        length = f"calc(100% - {DEVICE_OVERHANG_X if horizontal else DEVICE_OVERHANG_Y})"
        edge, face, glint = slider.GROOVES[orientation]
        across = "bottom" if horizontal else "right"
        yield block(f"scale.{orientation}", padding="0 9px" if horizontal else "9px 0")
        yield block(
            f"scale.{orientation} > trough",
            margin="0 -1px 3px" if horizontal else "-1px 5px -1px 0",
            background_image=f"{solid(edge)}, linear-gradient(to {across}, {face[0]}, {face[1]}), {solid(glint)}",
            background_size=", ".join(
                f"{length} {depth:g}px" if horizontal else f"{depth:g}px {length}" for depth in depths
            ),
            background_position=", ".join(f"0 {at:g}px" if horizontal else f"{at:g}px 0" for at in rows),
            background_repeat="no-repeat",
        )
        for state, pseudo in states:
            marked = f"scale.{orientation}.marks-after:not(.marks-before) > trough > slider{pseudo}"
            placement = {
                "min_width": "11px" if horizontal else "22px",
                "min_height": "22px" if horizontal else "11px",
                "margin": "-8px 0 -10px" if horizontal else "0 -10px 0 -8px",
            }
            sizing = {
                "background_size": "10.4px 20.8px" if horizontal else "20.8px 10.4px",
                "background_position": f"left {DEVICE_STROKE}px" if horizontal else f"{DEVICE_STROKE}px top",
            }
            yield block(
                f"scale.{orientation} > trough > slider{pseudo}, {marked}",
                **({} if pseudo else placement),
                background_image=f'url("slider-120dpi/{orientation}-{state}.svg")',
                **({} if pseudo else sizing),
            )


def device_view_rules():
    """The list and the text view in XP's field box. A list row is 16 device pixels of selection colour."""
    fill = f"calc(100% - {DEVICE_OVERHANG_X}) calc(100% - {DEVICE_OVERHANG_Y})"
    bare = dict(border="none", box_shadow="none", outline="none")
    yield block("list", padding="2px 1px 2px 2px", **device_box([FIELD_BORDER], "#ffffff"))
    yield block("list > row", min_height="13px", padding="0 0 0 1px", **bare)
    yield block(
        "list > row:selected",
        background_color="transparent",
        background_image=f"linear-gradient({SELECTION}, {SELECTION})",
        background_size=fill,
        background_repeat="no-repeat",
    )
    yield block("textview.view", padding="2px", **device_box([FIELD_BORDER], "#ffffff"))
    yield block("textview.view:disabled", **device_box([FIELD_BORDER], FACE))
    yield block("textview > text", background_color="transparent")


# Colours at the device-row edges: GSK averages a gradient across each pixel, which is exact between two stops.
STATUS_120_TOP_EDGES = ("#84786b", "#a9ada2", "#c8ccbf", "#e5e0cb", FACE)
STATUS_120_BOTTOM_EDGES = (
    "#eeead6",
    "#edebd6",
    "#ecead6",
    "#eae7d5",
    "#e7e6d3",
    "#e4e4ce",
    "#e0ddc8",
    "#ddd5c5",
    "#dad8c7",
    "#d7e1ca",
)
STATUS_120_SEPARATOR = ("#ffffff", "#CAC6B2")
STATUS_120_HIGHLIGHT = "#eef0ea, rgba(238, 240, 234, 0.44) 23.2px, rgba(238, 240, 234, 0) 32.8px"
STATUS_120_EDGE_GLOW = (
    "rgba(238, 240, 234, 0.3), rgba(238, 240, 234, 0.16) 4px, rgba(238, 240, 234, 0.14) 20px, "
    "rgba(238, 240, 234, 0) 32px"
)
STATUS_120_END_TINT = "rgba(236, 233, 176, 0.12), rgba(236, 233, 176, 0.12) 8.8px, rgba(236, 233, 176, 0) 10.4px"


def device_row_gradient(edges):
    stops = ", ".join(f"{colour} {row * DEVICE_STROKE:g}px" for row, colour in enumerate(edges))
    return f"linear-gradient(to bottom, {stops})"


def device_rows(edges):
    return (len(edges) - 1) * DEVICE_STROKE


def device_status_bar_rules():
    """XP shades the bar from each edge under a highlight fading from the left, fainter over the shaded rows, and
    drains a little blue from the right end; a pane ends in a separator inside the face between."""
    shades = (STATUS_120_TOP_EDGES, STATUS_120_BOTTOM_EDGES)
    face_top, face_bottom = device_rows(STATUS_120_TOP_EDGES), 6 * DEVICE_STROKE
    face_height = f"calc(100% - {face_top + face_bottom:g}px - {DEVICE_OVERHANG_Y})"
    bottom = f"left calc(100% - {DEVICE_OVERHANG_Y})"
    glow = f"linear-gradient(to right, {STATUS_120_EDGE_GLOW})"
    layers = [
        (f"linear-gradient(to right, {STATUS_120_HIGHLIGHT})", f"32.8px {face_height}", f"left {face_top:g}px"),
        (glow, f"32px {face_top:g}px", "left top"),
        (glow, f"32px {face_bottom:g}px", bottom),
        (
            f"linear-gradient(to left, {STATUS_120_END_TINT})",
            f"10.4px {face_height}",
            f"calc(100% - {DEVICE_OVERHANG_X}) {face_top:g}px",
        ),
        *(
            (device_row_gradient(edges), f"100% {device_rows(edges):g}px", position)
            for edges, position in zip(shades, ("left top", bottom), strict=True)
        ),
    ]
    yield block(
        ".statusbar, statusbar > box, statusbar > frame",
        background_image=", ".join(image for image, _, _ in layers),
        background_size=", ".join(size for _, size, _ in layers),
        background_position=", ".join(position for _, _, position in layers),
        background_repeat="no-repeat",
    )
    top, bottom = face_top, 2 * DEVICE_STROKE
    yield block(
        ".statusbar > .status-pane:last-child, .statusbar > .status-pane:not(:last-child)",
        background_image=", ".join(f"linear-gradient({colour}, {colour})" for colour in STATUS_120_SEPARATOR),
        background_size=f"{DEVICE_STROKE}px calc(100% - {top + bottom:g}px - {DEVICE_OVERHANG_Y})",
        background_position=f"calc(100% - {DEVICE_OVERHANG_X}) {top:g}px, "
        f"calc(100% - {DEVICE_STROKE}px - {DEVICE_OVERHANG_X}) {top:g}px",
        background_repeat="no-repeat",
    )


def device_menu_bar_rules():
    """XP scales the menu font's 11 pixel height to 14, where 8 points are 13: Setup builds that strike on the
    13.75 pixel em of an 8.25 point font."""
    yield block("menubar > item", padding="0 6px")
    yield block(
        "menubar > item > label",
        font_family=f'"Chicago95 Windows XP Menu 120 DPI", {FONT_FAMILY}',
        font_size="8.25pt",
    )


def device_toolbar_rules():
    """A captioned XP toolbar button is its caption and 10 device pixels, at least 38 wide; the caption starts
    two rows under the image lane. The button's transparent border is one of the four pixels beside the caption."""
    yield block(".toolbar > button.text-below", min_width="23px", padding="0 3px")
    yield block(".toolbar > button.text-below > box > label", margin_top="2px")


TAB_120_FRAME, TAB_120_EDGE = "#919B9C", "#91A7B4"
TAB_120_SHADOWS = ("#d4ccbc", "#e4e2d4")
# Colours at the device-row edges, as for the status bar.
TAB_120_CAP = "#d0481c 0, #fcce3c 0.8px, #fcc63c 1.6px, #fcc63c 2.4px"
TAB_120_GLOW, TAB_120_SHADE = "#f4eedc", "rgba(0, 0, 0, 0.05)"
TAB_120_FACE = (
    "#ffffff 0.4px, #fffafd 1.2px, #fdf9f5 2px, #f5f5f4 2.8px, #f4f4f1 6.8px, #f4f2ed 7.6px, #f3f1ec 13.2px, "
    "#ece9e4 14px"
)
# Each stop is where a channel of the native ramp crosses into its next rgb565 step.
TAB_120_PAGE = (
    "#ffffff, #fefcfd 6.25%, #f9faf8 27.1%, #f8f7f6 33.3%, #f6f5f0 52.1%, #f6f4ee 54.2%, #f5f2ec 56.5%, #f5f2ec"
)
TAB_120_CORNER = 2.4


def layered(layers):
    """Background properties of (image, position, size) layers, the first one on top."""
    images, positions, sizes = zip(*layers, strict=True)
    return dict(
        background_color="transparent",
        background_image=", ".join(images),
        background_position=", ".join(positions),
        background_size=", ".join(sizes),
        background_repeat="no-repeat",
    )


def far_edge(inset, overhang):
    return f"calc(100% - {inset:g}px - {overhang})"


def far(inset=0.0, overhang=DEVICE_OVERHANG_X):
    return far_edge(inset, overhang)


TREE_120_BRANCH = "#7898B5"
TREE_120_BRANCH_FACE = "165deg, #ffffff 20%, #f7f7f7 45%, #c6baa5"
TREE_120_LINE = "#ACA899"
TREE_120_BOX = (7.2, 4.8, 7.2)


def tree_120_branch_box(*, collapsed):
    """XP's nine-device-pixel branch box: a round-cornered ring over a face that darkens to the lower right, a minus,
    and a plus while collapsed. One dot of the root's connector shows to its left."""
    left, top, side = TREE_120_BOX
    stroke, corner = DEVICE_STROKE, DEVICE_STROKE
    right, bottom, middle = left + side - stroke, top + side - stroke, side / 2 - stroke / 2
    straight = f"{side - 2 * corner:g}px"
    ring = soft_ring(TREE_120_BRANCH, corner - stroke, corner)
    bars = [(solid("#000000"), f"{left + 2 * stroke:g}px {top + middle:g}px", f"{side - 4 * stroke:g}px {stroke:g}px")]
    if collapsed:
        bars.append(
            (solid("#000000"), f"{left + middle:g}px {top + 2 * stroke:g}px", f"{stroke:g}px {side - 4 * stroke:g}px")
        )
    corners = [
        (f"radial-gradient(circle at {at}, {ring})", f"{x:g}px {y:g}px", f"{corner:g}px {corner:g}px")
        for at, x, y in (
            ("100% 100%", left, top),
            ("0 100%", left + side - corner, top),
            ("100% 0", left, top + side - corner),
            ("0 0", left + side - corner, top + side - corner),
        )
    ]
    edges = [
        (solid(TREE_120_BRANCH), f"{left + corner:g}px {top:g}px", f"{straight} {stroke:g}px"),
        (solid(TREE_120_BRANCH), f"{left + corner:g}px {bottom:g}px", f"{straight} {stroke:g}px"),
        (solid(TREE_120_BRANCH), f"{left:g}px {top + corner:g}px", f"{stroke:g}px {straight}"),
        (solid(TREE_120_BRANCH), f"{right:g}px {top + corner:g}px", f"{stroke:g}px {straight}"),
    ]
    face = (
        f"linear-gradient({TREE_120_BRANCH_FACE})",
        f"{left + stroke:g}px {top + stroke:g}px",
        f"{side - 2 * stroke:g}px {side - 2 * stroke:g}px",
    )
    stub = (solid(TREE_120_LINE), f"{left - 2 * stroke:g}px {top + middle:g}px", f"{stroke:g}px {stroke:g}px")
    return layered([*bars, *corners, *edges, face, stub])


def tree_120_dots(direction):
    stroke = DEVICE_STROKE
    dots = f"{TREE_120_LINE} 0, {TREE_120_LINE} {stroke:g}px, transparent {stroke:g}px, transparent {2 * stroke:g}px"
    return f"repeating-linear-gradient(to {direction}, {dots})"


TREE_120_ELBOW = (TREE_120_BOX[0] + TREE_120_BOX[2] / 2 - DEVICE_STROKE / 2, 8.0)
TREE_120_LABEL_GAP = 6.4


def tree_120_elbow():
    """The dotted connector of a leaf: down the branch column to the row's middle, then across towards the label."""
    column, middle = TREE_120_ELBOW
    stroke = DEVICE_STROKE
    return layered(
        [
            (tree_120_dots("bottom"), f"{column:g}px 0", f"{stroke:g}px {middle + stroke:g}px"),
            (tree_120_dots("right"), f"{column:g}px {middle:g}px", f"{far(column)} {stroke:g}px"),
        ]
    )


def tree_120_label(*, leaf):
    """The label reaches three pixels back over the indent so that its box and its text both start on a device pixel.
    Its selection colour starts two device pixels before the text; a leaf's connector ends in the gap."""
    selection = (
        solid("var(--tree-selection)"),
        f"{TREE_120_LABEL_GAP:g}px 0",
        f"{far(TREE_120_LABEL_GAP)} {far(0, DEVICE_OVERHANG_Y)}",
    )
    if not leaf:
        return layered([selection])
    stroke = DEVICE_STROKE
    return layered(
        [
            (tree_120_dots("right"), f"{4 * stroke:g}px {TREE_120_ELBOW[1]:g}px", f"{3 * stroke:g}px {stroke:g}px"),
            selection,
        ]
    )


def device_tree_rules():
    """XP's tree view: 18-device-pixel rows, a 19-pixel indent, and the selection on the label alone, in the face
    colour until the view has the focus. The expander covers the row's own selection colour."""
    bare = dict(border="none", box_shadow="none", outline="none")
    step = dict(min_width="15px", _gtk_icon_size="14px")
    yield block("listview.view", padding="2px 1px 1px", **device_box([FIELD_BORDER], "#ffffff"))
    yield block("listview.view > row", min_height="14px", padding="0", **bare)
    yield block("listview.view > row > treeexpander", background_color="#ffffff", color="#000000")
    yield block("treeexpander > indent", **step)
    yield block("treeexpander > indent:nth-last-child(2)", **tree_120_elbow())
    yield block(
        "treeexpander > expander",
        **step,
        min_height="14px",
        _gtk_icon_source="none",
        **tree_120_branch_box(collapsed=True),
    )
    yield block("treeexpander > expander:checked", **tree_120_branch_box(collapsed=False))
    yield block(
        "treeexpander > label",
        margin="0 0 0 -3px",
        padding="0 2px 0 8px",
        **{"--tree-selection": "transparent"},
        **tree_120_label(leaf=False),
    )
    yield block("treeexpander > indent + label", **tree_120_label(leaf=True))
    yield block("row:selected > treeexpander > label", **{"--tree-selection": FACE})
    yield block(
        "listview:focus-within > row:selected > treeexpander > label",
        color="#ffffff",
        **{"--tree-selection": SELECTION},
    )


# Colours at the device-row edges of the header's three shaded rows, as for the status bar.
TABLE_120_SHADE_EDGES = (FACE, "#D8D3C2", "#D4D1C2", "#C2BDAE")
TABLE_120_HOT_EDGES = ("#F9A900", "#F9B93E", "#F9C654", "#E3911F")
TABLE_120_SEPARATOR = ("#C7C5B2", "#ffffff")
TABLE_120_PRESSED = "#DEDFD8"
TABLE_120_HEADER_ROWS = 24


def table_120_header_band(edges, left, width):
    """The header's face over 21 device rows and its three shaded rows, from a left offset."""
    top, face = 2 * DEVICE_STROKE, (TABLE_120_HEADER_ROWS - 3) * DEVICE_STROKE
    return [
        (device_row_gradient(edges), f"{left:g}px {top + face:g}px", f"{width} {device_rows(edges):g}px"),
        (solid(FACE), f"{left:g}px {top:g}px", f"{width} {face:g}px"),
    ]


def table_120_column_end():
    """A dark and a white device column closing a header button, three rows clear of the header's top."""
    top, height = f"{3 * DEVICE_STROKE:g}px", f"{17 * DEVICE_STROKE:g}px"
    dark, light = TABLE_120_SEPARATOR
    return [
        (solid(dark), f"{far(DEVICE_STROKE)} {top}", f"{DEVICE_STROKE}px {height}"),
        (solid(light), f"{far()} {top}", f"{DEVICE_STROKE}px {height}"),
    ]


def device_table_rules():
    """XP's report list: the field box holds a white ring, then a header band across its whole width, which the view
    paints itself because its header is only as wide as the columns. A header button is flat and ends in a separator."""
    bare = dict(border="none", box_shadow="none", outline="none", border_radius="0")
    inside = 2 * DEVICE_STROKE
    band = table_120_header_band(TABLE_120_SHADE_EDGES, inside, far(2 * inside))
    hot = (
        device_row_gradient(TABLE_120_HOT_EDGES),
        f"0 {(TABLE_120_HEADER_ROWS - 3) * DEVICE_STROKE:g}px",
        f"{far(2 * DEVICE_STROKE)} {device_rows(TABLE_120_HOT_EDGES):g}px",
    )
    pressed = (solid(TABLE_120_PRESSED), "0 0", f"{far()} {far(0, DEVICE_OVERHANG_Y)}")
    yield block("columnview.view", padding="2px", **device_box([FIELD_BORDER, "#ffffff"], "#ffffff", marks=band))
    yield block("columnview > header", background="none", **bare)
    yield block(
        "columnview > header > button", min_height="19px", padding="0 7px", **bare, **layered(table_120_column_end())
    )
    yield block("columnview > header > button:hover", **layered([*table_120_column_end(), hot]))
    yield block("columnview > header > button:active", **layered([*table_120_column_end(), pressed]))
    yield block("columnview > listview.view", padding="0", background="none")
    yield block("columnview > listview.view > row", min_height="13px")
    yield block("columnview > listview.view > row > cell", padding="0 4px")


def tab_120_corner(at, inside, edge):
    fade, inner = DEVICE_STROKE / 4, TAB_120_CORNER - DEVICE_STROKE
    stops = (
        f"{inside} {inner - fade:g}px, {edge} {inner + fade:g}px, {edge} {TAB_120_CORNER - fade:g}px, "
        f"transparent {TAB_120_CORNER + fade:g}px"
    )
    return f"radial-gradient(circle at {at}, {stops})"


def tab_120_unselected(edge, *, left_border=True):
    """A resting tab: 21 device rows from two under the header's top, round at the top corners, with a two-pixel
    glow past its right border. The tab after a selected one has its left border under that tab."""
    corner, tile = TAB_120_CORNER, f"{TAB_120_CORNER:g}px {TAB_120_CORNER:g}px"
    top, sides, body, glow = "1.6px", "4px", "14.4px", 2 * DEVICE_STROKE
    start = corner if left_border else 0
    layers = [
        (tab_120_corner("0 100%", "#ffffff", edge), f"{far(glow)} {top}", tile),
        (solid(TAB_120_GLOW), f"{far()} {sides}", f"{glow:g}px {body}"),
        (solid(edge), f"{start:g}px {top}", f"{far(start + corner + glow)} 0.8px"),
        (solid(edge), f"{far(glow)} {sides}", f"0.8px {body}"),
        (f"linear-gradient(to right, transparent, {TAB_120_SHADE})", f"{far(glow + 0.8)} 2.4px", "1.6px 16px"),
        (solid("#ffffff"), f"{start:g}px 2.4px", f"{far(start + corner + glow)} 1.6px"),
        (f"linear-gradient(to bottom, {TAB_120_FACE})", f"0 {sides}", f"{far(glow + 0.8)} {body}"),
    ]
    if left_border:
        layers[:0] = [
            (tab_120_corner("100% 100%", "#ffffff", edge), f"0 {top}", tile),
            (solid(edge), f"0 {sides}", f"0.8px {body}"),
        ]
    return layered(layers)


def tab_120_selected():
    """The selected tab: an orange cap from the header's top over a white face that runs through the page's
    top border."""
    tile = f"{TAB_120_CORNER:g}px {TAB_120_CORNER:g}px"
    return layered(
        [
            (tab_120_corner("100% 100%", "#FFC73C", "#E68B2C"), "0 0", tile),
            (tab_120_corner("0 100%", "#FFC73C", "#E68B2C"), f"{far()} 0", tile),
            (
                f"linear-gradient(to bottom, {TAB_120_CAP})",
                f"{TAB_120_CORNER:g}px 0",
                f"{far(2 * TAB_120_CORNER)} 2.4px",
            ),
            (solid(TAB_120_FRAME), "0 2.4px", "0.8px 16px"),
            (solid(TAB_120_FRAME), f"{far()} 2.4px", "0.8px 16px"),
            (solid("#ffffff"), "0.8px 2.4px", f"{far(1.6)} 16.8px"),
        ]
    )


def device_notebook_rules():
    """XP's tabs on the device grid. The header is 25 device rows: the tabs, the page's top border and its first
    row, so that every node starts on a whole pixel."""
    header, tab = "notebook > header.top", "notebook > header.top > tabs > tab"
    near_shadow, far_shadow = TAB_120_SHADOWS
    yield block(
        header,
        **layered(
            [
                (solid(far_shadow), f"{far()} 18.4px", "0.8px 1.6px"),
                (solid(near_shadow), f"{far(0.8)} 19.2px", "0.8px 0.8px"),
                (solid(TAB_120_FRAME), "0 19.2px", "0.8px 0.8px"),
                (solid(TAB_120_FRAME), f"{far(1.6)} 19.2px", "0.8px 0.8px"),
                (solid(TAB_120_FRAME), "0 18.4px", f"{far(1.6)} 0.8px"),
                (solid("#ffffff"), "0.8px 19.2px", f"{far(3.2)} 0.8px"),
            ]
        ),
    )
    resting = dict(min_height="20px", margin="0 -1px 0 0", padding="0 6px 0 4px")
    following = dict(min_height="20px", margin="0", padding="0 5px 0 3px")
    yield block(tab, **resting, **tab_120_unselected(TAB_120_EDGE))
    yield block(f"{tab}:hover", **tab_120_unselected("#E68B2C"))
    yield block(f"{tab}:first-child", margin_left="2px")
    yield block(
        f"{tab}:checked", min_height="20px", margin="0 -1px 0 -2px", padding="0 7px 0 6px", **tab_120_selected()
    )
    yield block(f"{tab}:checked + tab", **following, **tab_120_unselected(TAB_120_EDGE, left_border=False))
    yield block(f"{tab}:checked + tab:hover", **tab_120_unselected("#E68B2C", left_border=False))
    yield block(f"{tab}:first-child:checked", margin_left="0")
    yield block(f"{tab}:checked label", padding="0 0 2px")
    down = far(overhang=DEVICE_OVERHANG_Y)
    yield block(
        f"{header} + stack",
        padding="0 1px 1px",
        border="none",
        **layered(
            [
                (solid(TAB_120_FRAME), "0 0", f"0.8px {far(1.6, DEVICE_OVERHANG_Y)}"),
                (solid(TAB_120_FRAME), f"{far(1.6)} 0", f"0.8px {far(1.6, DEVICE_OVERHANG_Y)}"),
                (solid(TAB_120_FRAME), f"0 {far(1.6, DEVICE_OVERHANG_Y)}", f"{far(1.6)} 0.8px"),
                (solid(near_shadow), f"{far(0.8)} 0", f"0.8px {far(0.8, DEVICE_OVERHANG_Y)}"),
                (solid(near_shadow), f"0.8px {far(0.8, DEVICE_OVERHANG_Y)}", f"{far(1.6)} 0.8px"),
                (solid(far_shadow), f"{far()} 0", f"0.8px {down}"),
                (solid(far_shadow), f"0 {down}", f"{far()} 0.8px"),
                (solid("#ffffff"), f"{far(2.4)} 0", f"0.8px {far(2.4, DEVICE_OVERHANG_Y)}"),
                (solid("#ffffff"), "0.8px 0", f"0.8px {far(2.4, DEVICE_OVERHANG_Y)}"),
                (solid("#ffffff"), f"0.8px {far(2.4, DEVICE_OVERHANG_Y)}", f"{far(3.2)} 0.8px"),
                (f"linear-gradient(to bottom, {TAB_120_PAGE})", "1.6px 0", f"{far(4.8)} {far(3.2, DEVICE_OVERHANG_Y)}"),
            ]
        ),
    )


def device_control_rules():
    inner_height = f"calc(100% - 1.6px - {DEVICE_OVERHANG_Y})"
    return [
        block("entry", min_height="13px", padding="2px 3px 9px 2px", **device_box([FIELD_BORDER], "#ffffff")),
        # The dialog field's nine pixels below the text would make the header taller than its Address field,
        # even while Files hides the entry behind the breadcrumbs.
        block(".nautilus-window headerbar entry", padding="2px 3px 2px 2px"),
        block("entry.chicago95-read-only:not(:disabled), entry:disabled", **device_box([FIELD_BORDER], FACE)),
        block("entry:disabled > text", color=NATIVE_DISABLED_TEXT),
        block(
            ":not(button):not(checkbutton):not(frame) > label:disabled",
            color=NATIVE_DISABLED_TEXT,
            text_shadow=f"{DEVICE_STROKE}px {DEVICE_STROKE}px #ffffff",
        ),
        block("checkbutton > radio", background_position="left top"),
        device_group_box(),
        *device_scale_rules(),
        *device_view_rules(),
        *device_status_bar_rules(),
        *device_menu_bar_rules(),
        *device_toolbar_rules(),
        *device_notebook_rules(),
        *device_tree_rules(),
        *device_table_rules(),
        *device_stacked_spin(),
        block("dropdown > button.toggle", padding="0 0 4px 3px", **device_box([FIELD_BORDER], "#ffffff")),
        block(
            "dropdown:disabled > button.toggle",
            **device_box(
                [stops.DISABLED_BORDER, DISABLED_FIELD_RING],
                FACE,
                marks=[
                    (solid("#ffffff"), f"calc(100% - 0.8px - {DEVICE_OVERHANG_X}) 0.8px", f"16.8px {inner_height}"),
                    (
                        solid(DISABLED_FIELD_RING),
                        f"calc(100% - 17.6px - {DEVICE_OVERHANG_X}) 0.8px",
                        f"0.8px {inner_height}",
                    ),
                ],
            ),
        ),
        *(
            block(f"dropdown > button.toggle{state} > box > arrow", background_image=f'url("assets/combo-{name}.svg")')
            for state, name in ((":hover", "hover"), (":checked", "pressed"), (":disabled", "disabled"))
        ),
        block("dropdown > button > box > stack > row label:disabled", text_shadow="none"),
        block("dropdown > button > box > stack > row", padding="0"),
        block(
            "dropdown > button.toggle > box > arrow",
            min_width="17px",
            margin="0 0 -4px",
            background_image='url("assets/combo-rest.svg")',
            background_position="0 1.6px",
            background_size="15.2px 16px",
        ),
        block(
            "frame > label, frame > label:disabled",
            margin="0 0 0 7px",
            padding="0",
            background_color=FACE,
            box_shadow=f"-1.6px 0 {FACE}, calc(1.6px - {DEVICE_OVERHANG_X}) 0 {FACE}",
            color=stops.GROUP_TITLE,
            text_shadow="none",
        ),
        block("checkbutton > check:nth-last-child(2)", margin_top="1px", margin_bottom="-1px"),
        block("checkbutton > check + label", margin_left="-1px"),
    ]


def device_button_rules(assets, marks):
    """GTK 4 at 125% paints the button from nine slices of its 103x30 device pixel drawing. The corners keep their
    size, the others stretch, and the far ones stop at the overhang: the part of the box past its last whole pixel."""
    text_button = "button.text-button:not(.flat):not(.combo):not(.titlebutton)"
    # A percentage places an image by the room left around it: 100% is its far edge on the box's.
    far_x, far_y = f"calc(100% - {DEVICE_OVERHANG_X})", f"calc(100% - {DEVICE_OVERHANG_Y})"
    across, down = f"calc(100% - 8px - {DEVICE_OVERHANG_X})", f"calc(100% - 9.6px - {DEVICE_OVERHANG_Y})"
    slices = (
        ("tl", (0, 0, 5, 7), "0 0", "4px 5.6px"),
        ("tr", (98, 0, 5, 7), f"{far_x} 0", "4px 5.6px"),
        ("bl", (0, 25, 5, 5), f"0 {far_y}", "4px 4px"),
        ("br", (98, 25, 5, 5), f"{far_x} {far_y}", "4px 4px"),
        ("top", (5, 0, 93, 7), "4px 0", f"{across} 5.6px"),
        ("bottom", (5, 25, 93, 5), f"4px {far_y}", f"{across} 4px"),
        ("left", (0, 7, 5, 18), "0 5.6px", f"4px {down}"),
        ("right", (98, 7, 5, 18), f"{far_x} 5.6px", f"4px {down}"),
        ("centre", (5, 7, 93, 18), "4px 5.6px", f"{across} {down}"),
    )
    rules = []
    for state, pseudos in BUTTON_120_STATES:
        for part, region, _, _ in slices:
            (assets / f"{state}-{part}-device.svg").write_text(
                marks.button_120_svg(103, 30, state, density=2, region=region)
            )
        rules.append(
            block(
                ", ".join(text_button + pseudo for pseudo in pseudos),
                background_image=", ".join(f'url("button-120dpi/{state}-{part}-device.svg")' for part, *_ in slices),
                background_color="transparent",
                border_color="transparent",
                border_radius="0",
                box_shadow="none",
                border_image_source="none",
                background_origin="border-box",
                background_clip="border-box",
                background_position=", ".join(position for _, _, position, _ in slices),
                background_size=", ".join(size for *_, size in slices),
                background_repeat="no-repeat",
            )
        )
    # The caption's line starts one device pixel lower than GTK centres it.
    rules.append(block(f"{text_button} > label", transform="translateY(0.8px)"))
    return rules


def write_theme(out):
    captions = out / "caption"
    write_caption_faces(captions, False)
    write_caption_faces(captions, False, density=2)
    for kind, (_, index) in itertools.product(CAPTION_KINDS, CAPTION_STATES):
        name = original_filename(kind, index)
        shutil.copyfile(aurorae.ORIGINALS / name, captions / name)
    for picture in sorted(aurorae.ORIGINALS.glob("frame-*.png")):
        shutil.copyfile(picture, captions / picture.name)
        _, state, piece = picture.stem.split("-")
        (captions / f"{picture.stem}@2.svg").write_text(aurorae.frame_piece_svg(state, piece, 2))
    write_caption_faces(captions / "large", True)
    combo_assets = out / "combo"
    combo_assets.mkdir(parents=True, exist_ok=True)
    for state, appearance in COMBO_ARROW_STATES.items():
        (combo_assets / f"arrow-{state}.svg").write_text(combo_arrow_svg(*appearance))
    radio_assets = out / "radio-120dpi"
    radio_assets.mkdir(parents=True, exist_ok=True)
    marks = kvantum.marks
    for state in ("normal", "hover", "pressed", "disabled"):
        (radio_assets / f"face-{state}.svg").write_text(marks.soft_radio_face_svg(state))
    for state in ("normal", "disabled"):
        (radio_assets / f"mark-{state}.svg").write_text(marks.soft_radio_mark_svg(state))
    (out / "radio-120dpi.css").write_text("\n".join(radio_rules("radio-120dpi")))
    button_assets = out / "button-120dpi"
    button_assets.mkdir(parents=True, exist_ok=True)
    (out / "button-120dpi.css").write_text("\n".join(device_button_rules(button_assets, marks)))
    for gtk3 in (True,):
        rules = []
        text_button = "button.text-button:not(.flat):not(.combo):not(.titlebutton)"
        for state, pseudos in BUTTON_120_STATES:
            suffix = "@2" if gtk3 else ""
            density = 1.6 if gtk3 else 2
            # Use the same vector face stops for the centre.
            face = (
                "none"
                if state == "disabled"
                else "linear-gradient(to bottom, "
                + ", ".join(f"{colour} {offset * 100:g}%" for offset, colour in marks.button_120_stops(state))
                + ")"
            )
            if not gtk3 and state == "disabled":
                # A flat disabled face doesn't need a texture.
                frame = dict(
                    border_color="#efebde",
                    border_radius="3px",
                    box_shadow="inset 0 0 0 .8px #cec7bd",
                    border_image_source="none",
                    background_clip="padding-box",
                )
            else:
                # Split the shared vector geometry into independent edge and
                # corner viewBoxes. No border-image texture rescaling.
                pieces = (
                    ("tl", (0, 0, 5, 5), "left top", "4px 4px"),
                    ("tr", (98, 0, 5, 5), "right top", "4px 4px"),
                    ("bl", (0, 25, 5, 5), "left bottom", "4px 4px"),
                    ("br", (98, 25, 5, 5), "right bottom", "4px 4px"),
                    ("top", (5, 0, 93, 5), "center top", "calc(100% - 8px) 4px"),
                    ("bottom", (5, 25, 93, 5), "center bottom", "calc(100% - 8px) 4px"),
                    ("left", (0, 5, 5, 20), "left center", "4px calc(100% - 8px)"),
                    ("right", (98, 5, 5, 20), "right center", "4px calc(100% - 8px)"),
                )
                urls, toggle_urls, positions, sizes = [], [], [], []
                for part, region, position, size in pieces:
                    name = f"{state}-{part}{suffix}.svg"
                    x, y, width, height = region
                    # GTK's texture sampler lands the leading outline between
                    # native pixels at fractional scale. Offset the vector
                    # viewport by a fraction of a device pixel, not its size.
                    toggle_name = name
                    if part in ("tl", "bl", "left"):
                        # GtkToggleButton's label/layout path can leave the
                        # leading edge on the native grid. Retain that phase
                        # instead of applying the regular push-button shift.
                        toggle_name = f"{state}-{part}-toggle{suffix}.svg"
                        (button_assets / toggle_name).write_text(
                            marks.button_120_svg(103, 30, state, density=density, region=region)
                        )
                        x += 0.2 if gtk3 else 0.4
                    (button_assets / name).write_text(
                        marks.button_120_svg(103, 30, state, density=density, region=(x, y, width, height))
                    )
                    urls.append(f'url("button-120dpi/{name}")')
                    toggle_urls.append(f'url("button-120dpi/{toggle_name}")')
                    positions.append(position)
                    sizes.append(size)
                if state == "disabled":
                    # Keep the flat fill inside the outline, including at the
                    # corners where the shared vector is transparent.
                    name = f"{state}-centre{suffix}.svg"
                    (button_assets / name).write_text(
                        marks.button_120_svg(103, 30, state, density=density, region=(5, 5, 93, 20))
                    )
                    face = f'url("button-120dpi/{name}")'
                    centre_size = "calc(100% - 8px) calc(100% - 8px)"
                else:
                    centre_size = "100% 100%"
                toggle_face = ", ".join(toggle_urls + [face])
                face = ", ".join(urls + [face])
                frame = dict(
                    border_color="transparent",
                    border_radius="0",
                    box_shadow="none",
                    border_image_source="none",
                    background_origin="border-box",
                    background_clip="border-box",
                    background_position=", ".join(positions + ["center"]),
                    background_size=", ".join(sizes + [centre_size]),
                    background_repeat="no-repeat",
                )
            rules.append(
                block(
                    ", ".join(text_button + pseudo for pseudo in pseudos),
                    background_image=face,
                    background_color="#f7f7ef" if state == "disabled" and not gtk3 else "transparent",
                    **frame,
                )
            )
            if gtk3 or state != "disabled":
                rules.append(
                    block(
                        ", ".join(text_button + ".toggle" + pseudo for pseudo in pseudos),
                        background_image=toggle_face,
                    )
                )
            else:
                rules.append(block(text_button + ".toggle:disabled", background_image="none"))
        if not gtk3:
            rules.append(block(text_button + ".toggle:checked > label", margin_top="1px", margin_bottom="-1px"))
        (out / ("button-120dpi-gtk3.css" if gtk3 else "button-120dpi.css")).write_text("\n".join(rules))
    checkbox_assets = out / "checkbox-120dpi"
    checkbox_assets.mkdir(parents=True, exist_ok=True)
    for gtk3 in (False, True):
        rules = []
        for selection, checked in (
            ("off", ":not(:checked):not(:indeterminate)"),
            ("on", ":checked:not(:indeterminate)"),
            ("mixed", ":indeterminate"),
        ):
            for state, pseudo in (
                ("normal", ":not(:hover):not(:active):not(:disabled)"),
                ("hover", ":hover:not(:active):not(:disabled)"),
                ("pressed", ":active:not(:disabled)"),
                ("disabled", ":disabled"),
            ):
                suffix = "@2" if gtk3 else ""
                name = f"{selection}-{state}{suffix}.svg"
                (checkbox_assets / name).write_text(marks.checkbox_120_svg(state, selection, gtk3_2x=gtk3))
                rules.append(
                    block(
                        "check" + checked + pseudo,
                        background_image=f'url("checkbox-120dpi/{name}")',
                        background_size="13px 13px" if gtk3 else "12.8px 12.8px",
                        background_position="-0.25px -0.5px" if gtk3 else "left top",
                        background_color="transparent",
                        box_shadow="none",
                    )
                )
                if gtk3:
                    # The label sibling changes the check node's horizontal
                    # backing phase; retain the original phase for that layout.
                    rules.append(
                        block(
                            "checkbutton > check:nth-last-child(2)" + checked + pseudo,
                            background_position="0px -0.5px",
                        )
                    )
        suffix = "-gtk3" if gtk3 else ""
        (out / f"checkbox-120dpi{suffix}.css").write_text("\n".join(rules))
    progress_assets = out / "progress-120dpi"
    progress_assets.mkdir(parents=True, exist_ok=True)
    rules = [
        block(
            "progressbar > trough",
            border_color="#696969",
            padding="1.4px 0 1.4px 2.2px",
            box_shadow="inset .8px .8px #bdbdbd, inset -.8px -.8px #eeeeee, inset 1.6px 1.6px #eeeeee",
        ),
        block("progressbar.horizontal:dir(rtl) > trough", padding="1.4px 2.2px 1.4px 0"),
        block("progressbar.vertical > trough", padding="0 1.4px 1.4px"),
        block("progressbar.horizontal > trough, progressbar.horizontal > trough > progress", min_height="14px"),
        block("progressbar.vertical > trough, progressbar.vertical > trough > progress", min_width="14px"),
    ]
    dense_rules = []
    for orientation in ("horizontal", "vertical"):
        vertical = orientation == "vertical"
        name = f"chunk-{orientation}.svg"
        (progress_assets / name).write_text(marks.progress_120_tile_svg(vertical))
        dense_name = f"chunk-{orientation}@2.svg"
        (progress_assets / dense_name).write_text(marks.progress_120_tile_svg(vertical, gtk3_2x=True))
        dense_rules.append(
            block(
                f"progressbar.{orientation} > trough > progress:not(.pulse)",
                background_image=f'url("progress-120dpi/{dense_name}")',
            )
        )
        rules.append(
            block(
                f"progressbar.{orientation} > trough > progress:not(.pulse)",
                background_image=f'url("progress-120dpi/{name}")',
                background_size="100% 32px" if vertical else "32px 100%",
                background_position="left bottom" if vertical else "left top",
            )
        )
    rules.append(
        block("progressbar.horizontal:dir(rtl) > trough > progress:not(.pulse)", background_position="right top")
    )
    (out / "progress-120dpi.css").write_text("\n".join(rules))
    (out / "progress-120dpi-gtk3.css").write_text("\n".join(dense_rules))
    # GSK redraws a repeated texture a third of a device row late, so the
    # GTK4 segments are gradient layers instead of the tiled drawing.
    (out / "progress-120dpi-gtk4.css").write_text(
        "\n".join(
            (
                block(
                    "progressbar > trough",
                    padding="2px 0 2px 3px",
                    **device_box(
                        ["#686868", ("#BEBEBE", "#EFEFEF"), ("#EFEFEF", "#ffffff")],
                        "#ffffff",
                        marks=round_corners("#686868", "#ffffff", 1.6, 2.4),
                    ),
                ),
                block(
                    "progressbar.horizontal > trough, progressbar.horizontal > trough > progress",
                    min_height="15px",
                ),
                block(
                    "progressbar.horizontal > trough > progress:not(.pulse)",
                    background_image=device_progress_chunks("right", "bottom"),
                    background_size="100% 13.6px",
                    background_position="left 0.8px",
                    background_repeat="no-repeat",
                ),
                block("progressbar.horizontal:dir(rtl) > trough", padding="2px 3px 2px 0"),
                block(
                    "progressbar.horizontal:dir(rtl) > trough > progress:not(.pulse)",
                    background_image=device_progress_chunks("left", "bottom"),
                    background_size=f"calc(100% - {DEVICE_OVERHANG_X}) 13.6px",
                    background_position="left 0.8px",
                ),
                block("progressbar.vertical > trough", padding="0 2px 3px 2px"),
                block(
                    "progressbar.vertical > trough, progressbar.vertical > trough > progress",
                    min_width="15px",
                ),
                block(
                    "progressbar.vertical > trough > progress:not(.pulse)",
                    background_image=device_progress_chunks("top", "right", (("#f7f3f7", 2), ("#ffffff", 2))),
                    background_size=f"13.6px calc(100% - {DEVICE_OVERHANG_Y})",
                    background_position="0.8px top",
                    background_repeat="no-repeat",
                ),
            )
        )
    )
    (out / "controls-120dpi-gtk4.css").write_text("\n".join(device_control_rules()))
    slider_assets = out / "slider-120dpi"
    slider_assets.mkdir(parents=True, exist_ok=True)
    for orientation in ("horizontal", "vertical"):
        for state in ("normal", "hover", "pressed", "disabled"):
            (slider_assets / f"{orientation}-{state}.svg").write_text(
                slider.thumb_svg(orientation == "horizontal", state, size=slider.THUMB_120_SIZE)
            )
    scroll_assets = out / "scrollbar-120dpi"
    scroll_assets.mkdir(parents=True, exist_ok=True)
    for gtk3 in (False, True):
        rules = []
        suffix = "@2" if gtk3 else ""
        for orientation in ("horizontal", "vertical"):
            horizontal = orientation == "horizontal"
            selector = f"scrollbar.{orientation}"
            tile = f"trough-{orientation}{suffix}.svg"
            (scroll_assets / tile).write_text(marks.scrollbar_120_trough_svg(horizontal, gtk3_2x=gtk3))
            url = lambda name: f'url("scrollbar-120dpi/{name}")'  # noqa: E731
            step_size = "16.8px 18.4px" if horizontal else "18.4px 16.8px"
            # GTK lays out whole logical pixels: 19px holds the 23 device
            # pixels of the bar, and the art stops at the last whole one.
            device_cross = {} if gtk3 else {"min_height" if horizontal else "min_width": "19px"}
            device_length = (
                f"calc(100% - {DEVICE_OVERHANG_X}) 18.4px" if horizontal else f"18.4px calc(100% - {DEVICE_OVERHANG_Y})"
            )
            for forward, direction in ((False, "back"), (True, "forward")):
                for state in ("normal", "hover", "pressed", "disabled"):
                    name = f"{orientation}-{direction}-{state}{suffix}.svg"
                    (scroll_assets / name).write_text(
                        marks.scrollbar_120_stepper_svg(horizontal, forward, state, gtk3_2x=gtk3)
                    )
                    if gtk3:
                        pseudo = {
                            "normal": ":not(:disabled):not(:hover):not(:active)",
                            "hover": ":hover:not(:disabled)",
                            "pressed": ":active:not(:disabled)",
                            "disabled": ":disabled",
                        }[state]
                        rules.append(
                            block(
                                f"{selector} button.{'down' if forward else 'up'}{pseudo}",
                                background_image=url(name),
                                background_size=step_size,
                                background_position="center",
                                min_width="17px" if horizontal else "18px",
                                min_height="18px" if horizontal else "17px",
                            )
                        )
            rules.append(block(selector, background_image=url(tile), background_size="100% 100%"))
            if gtk3:
                rules.append(block(f"{selector} trough", background_image=url(tile), background_size="100% 100%"))
            else:
                for state, pseudo in (("normal", ""), ("disabled", ":disabled")):
                    layers = ", ".join(
                        url(name)
                        for name in (
                            f"{orientation}-back-{state}.svg",
                            f"{orientation}-forward-{state}.svg",
                            tile,
                        )
                    )
                    rules.append(
                        block(
                            f"{selector}{pseudo} trough",
                            background_image=layers,
                            background_size=f"{step_size}, {step_size}, {device_length}",
                            background_position=f"left top, calc(100% - {DEVICE_OVERHANG_X}) top, left top"
                            if horizontal
                            else f"left top, left calc(100% - {DEVICE_OVERHANG_Y}), left top",
                            # GSK redraws a repeated texture off the device grid.
                            background_repeat="no-repeat",
                            padding="0 17px" if horizontal else "17px 0",
                            **device_cross,
                        )
                    )
            grip = f"grip-{orientation}{suffix}.svg"
            (scroll_assets / grip).write_text(marks.scrollbar_120_grip_svg(horizontal, gtk3_2x=gtk3))
            grip_size = "6.4px 5.6px" if horizontal else "5.6px 6.4px"
            grip_position = (
                f"calc(50% - {DEVICE_OVERHANG_X} / 2) 6.4px"
                if horizontal
                else f"6.4px calc(50% - {DEVICE_OVERHANG_Y} / 2)"
            )
            for state, pseudo in (
                ("normal", ":not(:disabled):not(:hover):not(:active)"),
                ("hover", ":hover:not(:disabled)"),
                ("pressed", ":active:not(:disabled)"),
            ):
                name = f"thumb-{orientation}-{state}{suffix}.svg"
                (scroll_assets / name).write_text(
                    marks.scrollbar_120_thumb_svg(
                        28 if horizontal else 18, horizontal, state, include_grip=False, gtk3_2x=gtk3
                    )
                )
                rules.append(
                    block(
                        f"{selector} slider{pseudo}",
                        border="none",
                        border_radius="0",
                        box_shadow="none",
                        background_color="transparent",
                        background_image=f"{url(grip)}, {url(name)}",
                        background_size=f"{grip_size}, {'100% 100%' if gtk3 else device_length}",
                        background_position="center" if gtk3 else f"{grip_position}, left top",
                        background_repeat="no-repeat",
                        **{
                            "min_width": "14px" if horizontal else "18px",
                            "min_height": "18px" if horizontal else "14px",
                            **device_cross,
                        },
                    )
                )
            rules.append(
                block(
                    f"{selector} slider:disabled",
                    background_image="none",
                    background_color="transparent",
                    border="none",
                    box_shadow="none",
                )
            )
        suffix = "-gtk3" if gtk3 else ""
        (out / f"scrollbar-120dpi{suffix}.css").write_text("\n".join(rules))
    for version in VERSIONS:
        assets = out / f"gtk-{version}" / "assets"
        assets.mkdir(parents=True, exist_ok=True)
        for orientation in ("horizontal", "vertical"):
            horizontal = orientation == "horizontal"
            for state in ("normal", "hover", "pressed", "disabled"):
                name = f"slider-{orientation}-{state}"
                for point in ("box", "before", "after"):
                    for density, scale in (("", 1), ("@2", 2)):
                        art = slider.thumb_svg(horizontal, state, None if point == "box" else point, scale=scale)
                        (assets / f"{name}-{point}{density}.svg").write_text(art)
        for state in ("normal", "hovered", "pressed", "disabled"):
            (assets / f"switch-thumb-{state}.svg").write_text(switch_svg("thumb", state=state))
        for state in ("normal", "disabled", "focused"):
            for active in (False, True):
                (assets / f"switch-{int(active)}-{state}.svg").write_text(switch_svg("track", active, state))
        for orientation in ("horizontal", "vertical"):
            (assets / f"scroll-grip-{orientation}.svg").write_text(scrollbar_grip_svg(orientation == "horizontal"))
        for state in ("normal", "checked", "hover", "pressed", "disabled"):
            for size, physical, suffix in ((13, 13, ""), (25, 26, "@2")):
                (assets / f"radio-face-{state}{suffix}.svg").write_text(
                    kvantum.marks.radio_face_svg(size, state, physical)
                )
        for suffix, colour in (("", stops.CHECK_BORDER), ("-disabled", stops.CHECK_BORDER_DISABLED)):
            for scale in (1, 2):
                density = "" if scale == 1 else "@2"
                (assets / f"checkbox-frame{suffix}{density}.svg").write_text(checkbox_frame_svg(colour, scale))
        for kind in ("tick", "mixed", "dot"):
            for colour in (stops.CHECK_MARK, stops.CHECK_MARK_DISABLED):
                name = f"{kind}-{colour.lstrip('#')}"
                (assets / f"{name}.svg").write_text(indicator_svg(kind, colour))
                if kind != "mixed":
                    (assets / f"{name}@2.svg").write_text(indicator_svg(kind, colour, 2))
        for direction in STEPPER_ARROWS:
            for disabled in (False, True):
                suffix = "-disabled" if disabled else ""
                (assets / f"stepper-{direction}{suffix}.svg").write_text(stepper_svg(direction, disabled))
        if version == "4.0":
            for state in COMBO_120_PLATE:
                (assets / f"combo-{state}.svg").write_text(combo_120_svg(state))
            for direction in ("up", "down"):
                (assets / f"spin-{direction}.svg").write_text(spin_120_svg(direction, "normal"))
                (assets / f"spin-{direction}-disabled.svg").write_text(spin_120_svg(direction, "disabled"))
        (out / f"gtk-{version}" / "gtk.css").write_text(build_css(version))
    (out / "index.theme").write_text(build_index())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=HERE / THEME_NAME)
    parser.add_argument("--titlebar", action="store_true", help="print the header bar block and exit")
    parser.add_argument("--write-gtk3-hidpi-captions", action="store_true", help="write double-density caption SVGs")
    parser.add_argument("--caption-assets", type=Path, default=HERE / THEME_NAME / "caption")
    parser.add_argument("--dpi", type=int, default=96, help="display DPI for the managed titlebar rules")
    options = parser.parse_args()
    if options.write_gtk3_hidpi_captions:
        # Match the 2× buffer used by GTK 3 on a 125% output.
        write_caption_faces(options.caption_assets / "large", True, density=2)
    elif options.titlebar:
        assets = options.caption_assets.resolve()
        gtk_version = os.environ.get("GTK_VERSION")
        if options.dpi >= aurorae.LARGE_CAPTION_DPI:
            assets /= "large"
        sys.stdout.write(
            titlebar_block(
                "title-active", "title-inactive", INACTIVE_CAPTION, assets, gtk3=gtk_version == "3.0", dpi=options.dpi
            )
        )
    else:
        write_theme(options.out)
        print("wrote", options.out)
