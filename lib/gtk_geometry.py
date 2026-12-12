"""Convert native control measurements to GTK's logical and backing grids."""

from math import ceil

if __package__:
    from .classic_theme import PROGRESS_SEGMENTS
else:
    from classic_theme import PROGRESS_SEGMENTS

BASE_DPI = 96
GTK3_HEADER_SPACING = 6
# Logical pixels of transparent border around the GTK 3 frame at 120 DPI. With the three of padding under the frame's
# rings a side takes four, five device pixels: a frame on the window grid keeps its 2x buffer on the device grid.
GTK3_RESIZE_BORDER_120 = 1
# Device pixels the classic GTK 3 frame's rings keep clear at each of the buffer's edges.
GTK3_FRAME_CLEAR_120 = 1
# At the top they keep two: Windows' 28 device pixels of frame, title and face row then end with the title bar's
# 24th logical pixel, the 30th device pixel, where GTK 3 can start the client.
GTK3_FRAME_CLEAR_TOP_120 = 2
# Luna's frame has no top side and three logical pixels on the others: one clear beside and below them makes each
# axis' sides a multiple of four too.
GTK3_LUNA_CLEAR_BORDER_120 = 1
GTK3_ADJACENT_CAPTION = "headerbar.titlebar button.titlebutton + button.titlebutton"

# GTK 3 falls back to 150×80 length minima when the trough CSS sets a zero
# minimum. Let the caller's allocation determine the length of the track.
GTK3_PROGRESS_LENGTHS = """progressbar {
  -GtkProgressBar-min-horizontal-bar-width: 0;
  -GtkProgressBar-min-vertical-bar-height: 0;
}
"""


def css_pixels(device_pixels, dpi):
    return device_pixels * BASE_DPI / dpi


def device_translate(dpi, x, y):
    """Translate a fixed artwork node by device pixels without resizing its allocation."""
    return f"translate({css_pixels(x, dpi):.6g}px, {css_pixels(y, dpi):.6g}px)"


def gtk4_modern_indicator_alignment(theme, dpi):
    """Snap fixed GTK4 indicator assets at the corresponding native reference scale."""
    if theme == "Chicago95Aero" and dpi == 144:
        offsets = (
            ("checkbutton > check", 0.5, 0.5),
            ("checkbutton > radio", 0, 0.5),
        )
    else:
        return ""
    return "".join(f"{selector} {{ transform: {device_translate(dpi, x, y)}; }}\n" for selector, x, y in offsets)


def gtk3_backing_half_pixel(dpi):
    """Half an integer backing-store pixel, expressed in native artwork units."""
    scale = dpi / BASE_DPI
    return scale / (2 * ceil(scale))


def gtk3_artwork_extent(device_pixels, dpi):
    """Return the whole CSS extent, SVG intrinsic extent, and SVG view-box extent."""
    scale = dpi / BASE_DPI
    logical = ceil(css_pixels(device_pixels, dpi))
    return logical, logical * ceil(scale), logical * scale


def gtk3_backing_edge(device_pixels, dpi):
    """The CSS position of a device pixel's edge on GTK 3's 2x backing grid: the output samples each backing pixel
    into the device pixel that holds its centre, so an edge drawn there stays one hard edge."""
    backing = ceil(dpi / BASE_DPI)
    return ceil(device_pixels * backing * BASE_DPI / dpi - 0.5) / backing


def gtk3_etched_separator_css(theme, dpi):
    """Keep etched lines distinct through GTK3's fractional output filter."""
    style = {
        ("Chicago95", 120): ("@border_shade", 0.625, 2),
        ("Chicago95Luna", 120): ("#aca899", 0.8, 2),
        ("Chicago95Aero", 144): ("#a0a0a0", 0.5, 1),
    }.get((theme, dpi))
    if style is None:
        return ""
    shade, edge, height = style
    # Menu separators and paned drag handles have separate native metrics.
    return f"""
:not(menu):not(popover):not(paned) > separator.horizontal {{
  min-height: {height}px;
  border: none;
  box-shadow: none;
  background-color: transparent;
  background-image: linear-gradient(white, white),
    linear-gradient(to bottom, {shade} 0, {shade} {edge:g}px, white {edge:g}px);
  background-size: 1px 100%, 100% 100%;
  background-position: right top, left top;
  background-repeat: no-repeat;
}}
"""


def gtk4_etched_separator_css(theme, dpi):
    """Keep a two-row etched separator on the fractional GSK output grid."""
    shade = {
        ("Chicago95", 120): "@border_shade",
        ("Chicago95Luna", 120): "#aca899",
        ("Chicago95Aero", 144): "#a0a0a0",
    }.get((theme, dpi))
    if shade is None:
        return ""
    edge = css_pixels(1, dpi)
    stop, cap, alignment = 1, edge, ""
    if theme == "Chicago95":
        # The fractional allocation begins a quarter device pixel into
        # the line. Snap it left and keep a one-device-pixel end cap.
        alignment = "  transform: translateX(-0.2px);\n"
    elif theme == "Chicago95Luna":
        stop = edge
    elif theme == "Chicago95Aero":
        # GTK allocates one logical pixel to this separator at 150%.
        # Paint its native two-pixel height, retaining the layout slot.
        stop, cap = 0.5, 1
        alignment = "  transform-origin: left top;\n  transform: scaleY(1.333333);\n"
    return f"""
:not(menu):not(popover):not(paned) > separator.horizontal {{
  border: none;
  box-shadow: none;
  background-color: transparent;
  background-image: linear-gradient(white, white),
    linear-gradient(to bottom, {shade} 0, {shade} {stop:.6g}px, white {stop:.6g}px);
  background-size: {cap:.6g}px 100%, 100% 100%;
  background-position: right top, left top;
  background-repeat: no-repeat;
{alignment}}}
"""


def gtk3_caption_gaps(gap, *, close_gap=None, trailing_margin=0):
    """Compensate for GtkHeaderBar's built-in spacing in either text direction."""
    gaps = [("", gap)]
    if close_gap is not None:
        gaps.append((".close", close_gap))
    return "".join(
        f"{GTK3_ADJACENT_CAPTION}{suffix}:dir({direction}) {{"
        f" margin-{side}: {value - GTK3_HEADER_SPACING - trailing_margin}px; }}\n"
        for direction, side in (("ltr", "left"), ("rtl", "right"))
        for suffix, value in gaps
    )


def gtk_progress_120_css(*, gtk3=False, look=None):
    """Keep the repeat period on the device grid at 125% output scale."""
    chunk, gap = PROGRESS_SEGMENTS[120]
    fill, period = css_pixels(chunk, 120), css_pixels(chunk + gap, 120)
    rules = []
    # Sixteen logical pixels are twenty device pixels, of which the GTK 4 block fills nineteen.
    along, across = (
        ("100% 100%", "100% 100%") if gtk3 else ("calc(100% - var(--device-overhang-x, 0px)) 15.2px", "15.2px 100%")
    )
    axes = [("horizontal", "right", "left top", along), ("horizontal:dir(rtl)", "left", "right top", along)]
    # GTK 3's tiled vertical fill gives cleaner edges at fractional scale.
    if not gtk3:
        axes.append(("vertical", "top", "left calc(100% - var(--device-overhang-y, 0px))", across))
    for selector, direction, position, size in axes:
        rules.append(f"""
progressbar.{selector} > trough > progress:not(.pulse) {{
  background-image: repeating-linear-gradient(to {direction},
    @selected_bg_color 0, @selected_bg_color {fill:g}px, transparent {fill:g}px, transparent {period:g}px);
  background-size: {size};
  background-position: {position};
  background-repeat: no-repeat;
}}
""")
    if gtk3:
        # The integer backing grid places the horizontal fill one logical
        # pixel further in than the bevel. Compensate on the fill's axis.
        rules.append("""
progressbar.horizontal > trough > progress:not(.pulse) { margin-left: -1px; margin-right: 1px; }
progressbar.horizontal:dir(rtl) > trough > progress:not(.pulse) { margin-left: 1px; margin-right: -1px; }
""")
    else:
        rules.append("""
progressbar.horizontal > trough,
progressbar.horizontal > trough > progress { min-height: 16px; }
progressbar.vertical > trough,
progressbar.vertical > trough > progress { min-width: 16px; }
""")
        if look == "2001":
            # XP Classic insets its blocks one device pixel from the far ring, where 98 leaves two.
            rules.append("progressbar.horizontal > trough { padding-right: 1px; }\n")
    return "".join(rules)
