"""Convert native control measurements to GTK's logical and backing grids."""

from math import ceil

BASE_DPI = 96
GTK3_HEADER_SPACING = 6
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


def gtk3_artwork_extent(device_pixels, dpi):
    """Return the whole CSS extent, SVG intrinsic extent, and SVG view-box extent."""
    scale = dpi / BASE_DPI
    logical = ceil(css_pixels(device_pixels, dpi))
    return logical, logical * ceil(scale), logical * scale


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
