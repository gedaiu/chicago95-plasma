"""Convert native control measurements to GTK's logical and backing grids."""

from math import ceil

if __package__:
    from .classic_theme import PROGRESS_SEGMENTS
else:
    from classic_theme import PROGRESS_SEGMENTS

BASE_DPI = 96
GTK3_HEADER_SPACING = 6
GTK3_RESIZE_BORDER_120 = 2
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
    if theme == "Chicago95Luna" and dpi == 120:
        offsets = (
            ("checkbutton > radio", -0.25, 0.25),
            ("checkbutton > check", -0.5, 0.75),
            ("checkbutton > check:nth-last-child(2)", 0, 1),
            ("checkbutton:dir(ltr) > check + label", -1, 1),
            ("checkbutton:dir(rtl) > check + label", 1, 1),
        )
    elif theme == "Chicago95Aero" and dpi == 144:
        offsets = (
            ("checkbutton > check", 0.5, 0.5),
            ("checkbutton > radio", 0, 0.5),
        )
    else:
        return ""
    return "".join(
        f"{selector} {{ transform: {device_translate(dpi, x, y)}; }}\n"
        for selector, x, y in offsets
    )


def gtk3_backing_half_pixel(dpi):
    """Half an integer backing-store pixel, expressed in native artwork units."""
    scale = dpi / BASE_DPI
    return scale / (2 * ceil(scale))


def gtk3_artwork_extent(device_pixels, dpi):
    """Return the whole CSS extent, SVG intrinsic extent, and SVG view-box extent."""
    scale = dpi / BASE_DPI
    logical = ceil(css_pixels(device_pixels, dpi))
    return logical, logical * ceil(scale), logical * scale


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
        ("Chicago95Luna", 120): "#aca899",
        ("Chicago95Aero", 144): "#a0a0a0",
    }.get((theme, dpi))
    if shade is None:
        return ""
    edge = css_pixels(1, dpi)
    # The 125% Luna allocation starts half a device pixel into its paint
    # box. A whole logical gradient boundary retains the complete first row.
    stop = 1 if theme == "Chicago95Luna" else edge
    return f"""
:not(menu):not(popover):not(paned) > separator.horizontal {{
  border: none;
  box-shadow: none;
  background-color: transparent;
  background-image: linear-gradient(white, white),
    linear-gradient(to bottom, {shade} 0, {shade} {stop:.6g}px, white {stop:.6g}px);
  background-size: {edge:.6g}px 100%, 100% 100%;
  background-position: right top, left top;
  background-repeat: no-repeat;
}}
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


def gtk_progress_120_css(*, gtk3=False):
    """Keep the repeat period on the device grid at 125% output scale."""
    chunk, gap = PROGRESS_SEGMENTS[120]
    fill, period = css_pixels(chunk, 120), css_pixels(chunk + gap, 120)
    rules = []
    axes = [("horizontal", "right", "left top"), ("horizontal:dir(rtl)", "left", "right top")]
    # GTK 3's tiled vertical fill gives cleaner edges at fractional scale.
    if not gtk3:
        axes.append(("vertical", "top", "left bottom"))
    for selector, direction, position in axes:
        rules.append(f"""
progressbar.{selector} > trough > progress:not(.pulse) {{
  background-image: repeating-linear-gradient(to {direction},
    @selected_bg_color 0, @selected_bg_color {fill:g}px, transparent {fill:g}px, transparent {period:g}px);
  background-size: 100% 100%;
  background-position: {position};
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
        # GSK snaps the cross-axis allocation at 125%. Reserve the nearest
        # logical size for the 19-device-pixel fill, inside the existing bevel.
        rules.append("""
progressbar.horizontal > trough,
progressbar.horizontal > trough > progress { min-height: 15px; }
progressbar.vertical > trough,
progressbar.vertical > trough > progress { min-width: 15px; }
""")
    return "".join(rules)
