"""Generate the Windows 7 caption faces and header layout for GTK 3 and GTK 4."""

import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "aurorae"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from gtk_geometry import css_pixels, gtk3_caption_gaps  # noqa: E402
from gtk_header import restored_csd, rule  # noqa: E402
from make_aero_aurorae import (  # noqa: E402
    AURORAE_STATES, BUTTON_FACES, button_state, caption_corner_radii, caption_rim, palette, rounded_path,
)

FACE_HEIGHT = palette.BUTTON_HEIGHT
CAPTION_HEIGHT = 28
GTK4_CAPTION_TOP = 0
NATIVE_CAPTION_DPI = 144
MAXIMIZED_CAPTION_TOP = css_pixels(-1, NATIVE_CAPTION_DPI)
# The restored GTK4 button boxes sit half a device pixel away from
# the physical grid at 150%; preserve the native 45/40-pixel pitch.
GTK4_144_DPI_OFFSETS = {
    "minimize": css_pixels(1.5, NATIVE_CAPTION_DPI),
    "maximize": css_pixels(0.5, NATIVE_CAPTION_DPI),
}


def border_sample_width(dpi):
    return 11 if dpi == NATIVE_CAPTION_DPI else palette.BORDER


def frame_slice_svg(state, dpi):
    width = border_sample_width(dpi)
    size = 2 * width + 1
    radius = round(palette.BOTTOM_RADIUS * width / palette.BORDER)

    def contour(inset):
        rounded = max(radius - inset, 0)
        return rounded_path((inset, inset, size - inset, size - inset), (0, 0, rounded, rounded))

    opacity = {"active": 32, "inactive": 9}[state]
    glass = palette.GLASS[state][0]
    rings = [(0, width, glass, opacity)]
    for inset, role in ((0, "outer"), (1, "highlight"), (width - 2, "client_light"), (width - 1, "client_dark")):
        rings.append((inset, inset + 1, *palette.FRAME_LINES[role][state]))
    paths = "".join(
        f'<path d="{contour(outer)}{contour(inner)}" fill="{colour}" '
        f'fill-opacity="{alpha / 255:.4f}" fill-rule="evenodd"/>'
        for outer, inner, colour, alpha in rings
    )
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">{paths}</svg>\n'


def frame_css(directory, gtk4, dpi):
    frame = restored_csd(not gtk4)
    sample = border_sample_width(dpi)
    width = css_pixels(sample, dpi) if dpi == NATIVE_CAPTION_DPI else palette.BORDER
    assets = directory if gtk4 else directory.parent
    return rule(
        frame,
        margin="0", padding="0", border_radius="0", box_shadow="none",
        border_style="solid", border_color="transparent", border_width=f"0 {width:.6g}px {width:.6g}px",
        background_clip="padding-box",
        border_image=f'url("{assets / "frame-active.svg"}") {sample} stretch',
    ) + rule(f"{frame}:backdrop", border_image_source=f'url("{assets / "frame-inactive.svg"}")')


def caption_widths(gtk4, dpi):
    widths = dict(palette.BUTTON_WIDTHS)
    native_maximize = css_pixels(40, NATIVE_CAPTION_DPI)
    widths["restore"] = native_maximize if gtk4 or dpi == NATIVE_CAPTION_DPI else widths["maximize"]
    if dpi == NATIVE_CAPTION_DPI:
        widths["maximize"] = native_maximize
    elif gtk4:
        widths["maximize"] -= 1
    return widths


def write_face(directory, kind, state, width, artwork, *, density=1, suffix=""):
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{density * width}" '
        f'height="{density * FACE_HEIGHT}" viewBox="0 0 {width} {FACE_HEIGHT}">{artwork}</svg>'
    )
    (directory / f"{kind}-{state}{suffix}.svg").write_text(svg)


def close_highlight(width, look):
    """Keep the optical Close highlight visible on GTK's client-side glass."""
    pixel = FACE_HEIGHT / 30
    if look == "disabled":
        return (
            f'<path d="M{2 * pixel:g} {pixel / 2:g}H{width - 2 * pixel:g}" '
            f'stroke="#F5F7F9" stroke-width="{pixel:g}"/>'
        )
    if look in ("hot", "pressed"):
        left, right = caption_corner_radii("close", pixel)
        # GTK paints the header separately from the face. Supply the warm
        # reflection that the outer glass receives from DWM's Close glow.
        return (
            '<defs><linearGradient id="warmRim" x2="1" y2="0">'
            '<stop stop-color="#E2AAA1"/><stop offset=".26" stop-color="#F09783"/>'
            '<stop offset=".74" stop-color="#F09783"/><stop offset="1" stop-color="#E3B2AA"/>'
            '</linearGradient></defs>'
            f'<rect x="{left:g}" y="{FACE_HEIGHT - pixel:g}" width="{width - left - right:g}" '
            f'height="{pixel:g}" fill="url(#warmRim)"/>'
        )
    return ""


def disabled_close_glass(width):
    """Supply the lit glass below the disabled face where GTK has no DWM backdrop."""
    radii = caption_corner_radii("close", FACE_HEIGHT / 30, optical_close=True)
    rim = caption_rim(0, 0, width, FACE_HEIGHT, *radii) + "Z"
    return (
        '<linearGradient id="disabledGlass" x2="0" y2="1">'
        '<stop stop-color="#76A4C9"/><stop offset="1" stop-color="#6696BF"/>'
        '</linearGradient>',
        f'<path d="{rim}" fill="url(#disabledGlass)"/>',
    )


def uses_native_face(gtk4, dpi, kind, state):
    return dpi == NATIVE_CAPTION_DPI and (
        gtk4 or kind in ("minimize", "maximize") or (kind, state) == ("close", "deactivated")
    )


def write_caption_faces(directory, gtk4=False, dpi=96):
    directory.mkdir(parents=True, exist_ok=True)
    widths = caption_widths(gtk4, dpi)
    for kind in BUTTON_FACES:
        width = widths[kind]
        # The 144-DPI glyphs and outlines already describe the device grid.
        # GTK 4 can load them at the output size and paint them at the same size.
        for state, (window, look) in AURORAE_STATES.items():
            native = uses_native_face(gtk4, dpi, kind, state)
            gtk3_backing = native and not gtk4
            straight_glyph = kind in ("maximize", "minimize")
            double_grid = (gtk3_backing and straight_glyph) or (
                not native and (gtk4 or kind in ("minimize", "restore"))
            )
            pixel_density = 2 if double_grid else None
            if not native:
                defs, shapes = button_state(kind, window, look, "face", cell_width=width)
                write_face(directory, kind, state, width, f"<defs>{defs}</defs>{shapes}")
            large_defs, large_shapes = button_state(
                kind, window, look, "face", large=True, cell_width=width, pixel_density=pixel_density,
                crisp_glyph=gtk3_backing or (gtk4 and kind == "close" and look in ("hot", "pressed")),
            )
            if (gtk4 or native) and kind == "close" and window == "active":
                if look == "disabled":
                    glass_defs, glass = disabled_close_glass(width)
                    large_defs += glass_defs
                    large_shapes = glass + large_shapes
                large_shapes += close_highlight(width, look)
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


def caption_css(directory, gtk4, dpi=96):
    rules = [
        rule("headerbar, headerbar.titlebar, .titlebar.default-decoration",
             background="linear-gradient(to bottom, #e5f2fc, #c3dbee 48%, #b1cfe5 50%, #dae9f5)",
             color="#172836", border_bottom="1px solid #93aabe", border_radius="5px 5px 0 0",
             box_shadow="inset 0 1px rgba(255,255,255,.85)", min_height=f"{CAPTION_HEIGHT}px"),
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
"""
    ]
    if gtk4:
        rules.append(f"""
headerbar windowcontrols {{ border-spacing: 0; }}
headerbar windowcontrols button:hover, headerbar windowcontrols button:active {{ box-shadow: none; }}
headerbar windowcontrols button > image {{ min-width: 0; min-height: 0; -gtk-icon-size: 1px; }}
headerbar windowcontrols button, headerbar windowcontrols button:disabled {{
  background-position: center 4px;
}}
""")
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
        if dpi == NATIVE_CAPTION_DPI:
            # Leave room for the bottom rule within the restored 44px caption.
            margin = math.floor(css_pixels(44, dpi)) - 1 - FACE_HEIGHT
            rules.append(f"window:not(.maximized) headerbar button.titlebutton {{ margin-bottom: {margin}px; }}")
    rules.append(f"""
window.maximized:not(.nautilus-window) headerbar windowcontrols button,
window.maximized:not(.nautilus-window) headerbar button.titlebutton {{
  background-position: center {MAXIMIZED_CAPTION_TOP:.6f}px;
}}
""")
    if gtk4:
        rules.append(f"""
window.maximized:not(.nautilus-window) headerbar windowcontrols button.maximize,
window.maximized:not(.nautilus-window) headerbar button.titlebutton.maximize {{
  background-position: right {MAXIMIZED_CAPTION_TOP:.6f}px;
}}
""")
    widths = caption_widths(gtk4, dpi)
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
            face = (directory / f"{kind}-{state}.svg").as_uri()
            graphic = f'url("{face}")'
            if not uses_native_face(gtk4, dpi, kind, state):
                hidpi = (directory / f"{kind}-{state}@2x.svg").as_uri()
                graphic = f'-gtk-scaled({graphic}, url("{hidpi}"))'
            rules.append(
                f"{selector} {{ min-width: {minimum_width}px; min-height: {FACE_HEIGHT}px; "
                f"background-image: {graphic}; "
                f"background-size: {width}px {FACE_HEIGHT}px; }}"
            )
    window = restored_csd(False) + ":not(.solid-csd):not(.nautilus-window)"
    # GTK 3 draws the background image from the client origin. GTK 4
    # includes the caption in that allocation. Keep the client opaque even
    # for widgets such as GtkFixed that do not paint their own background.
    clear_band = f"transparent {CAPTION_HEIGHT}px, #f0f0f0 {CAPTION_HEIGHT}px" if gtk4 else "#f0f0f0, #f0f0f0"
    rules.append(rule(window, background_color="transparent",
                      background_image=f"linear-gradient(to bottom, {clear_band})"))
    # Flat DWM glass over the black VM backdrop measures (9,15,20) and
    # (3,6,8). Use translucent Sky tints so the desktop still contributes.
    pixel = css_pixels(1, dpi)
    for state, pseudo, tint in (("active", ":not(:backdrop)", "rgba(115,192,255,0.078431)"),
                                ("inactive", ":backdrop", "rgba(96,192,255,0.031373)")):
        outer, highlight = (palette.FRAME_LINES[layer][state] for layer in ("outer", "highlight"))
        rim = ", ".join(f"inset 0 {depth * pixel:.6f}px alpha({ink}, {alpha / 255:.6f})"
                        for depth, (ink, alpha) in enumerate((outer, highlight), 1))
        rules.append(rule(f"{window} > headerbar.titlebar{pseudo}", background=tint, box_shadow=rim))
    header = f"{window} > headerbar.titlebar"
    rules.append(rule(header, padding_left="0") if gtk4 else rule(header, padding="0"))
    rules.append(rule(f"{header} .title", color="#101010", font_size="12px", font_weight="normal",
                      margin="0", padding="0", text_shadow="0 0 3px white, 0 0 6px white, 0 0 9px white"))
    if gtk4:
        rules.append(rule(f"{header} windowcontrols button", background_position=f"center {GTK4_CAPTION_TOP}px"))
        if dpi == NATIVE_CAPTION_DPI:
            # At the outer edge of a restored glass frame, the bevel of
            # Maximize starts one device pixel earlier than in an app toolbar.
            offset = GTK4_144_DPI_OFFSETS["maximize"] + css_pixels(1, dpi)
            rules.append(rule(f"{header} windowcontrols button.maximize", transform=f"translateX({offset:.6f}px)"))
    return "\n".join(rules) + "\n" + frame_css(directory, gtk4, dpi)


if __name__ == "__main__":
    if sys.argv[1] == "--write-buttons":
        directory = Path(sys.argv[2])
        dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 96
        write_caption_faces(directory, gtk4=True, dpi=dpi)
        write_caption_faces(directory / "gtk3", dpi=dpi)
        for state in ("active", "inactive"):
            (directory / f"frame-{state}.svg").write_text(frame_slice_svg(state, dpi))
    else:
        directory = Path(sys.argv[1])
        dpi = int(sys.argv[2]) if len(sys.argv) > 2 else 96
        gtk4 = os.environ.get("GTK_VERSION") == "4.0"
        print(caption_css(directory if gtk4 else directory / "gtk3", gtk4, dpi))
