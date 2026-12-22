"""Classic native slider artwork, in palette roles (no raster scaling).

Horizontal lower-point thumb follows win98mouse.png; other orientations follow
the corresponding QWindowsStyle bevel. Disabled interiors use the classic dither.
"""

if __package__:
    from .classic_theme import CLASSIC_LOOKS, DEFAULT_BEVEL
    from .classic_trackbar import (
        THUMB_HEIGHT_120,
        THUMB_WIDTH_120,
        TRACK_INSET_120,
        TRACK_TOP_120,
        win95_thumb_svg,
    )
    from .gtk_geometry import css_pixels
else:
    from classic_theme import CLASSIC_LOOKS, DEFAULT_BEVEL
    from classic_trackbar import (
        THUMB_HEIGHT_120,
        THUMB_WIDTH_120,
        TRACK_INSET_120,
        TRACK_TOP_120,
        win95_thumb_svg,
    )
    from gtk_geometry import css_pixels

THUMBS = {
    ("horizontal", "after", False): (
        "WWWWWWWWWWK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        " W......SK ",
        "  W....SK  ",
        "   W..SK   ",
        "    WSK    ",
        "     K     ",
    ),
    ("horizontal", None, False): (
        "WWWWWWWWWWK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        "W........SK",
        " W......SK ",
        "  W....SK  ",
        "   W..SK   ",
        "    WSK    ",
        "     K     ",
    ),
    ("horizontal", None, True): (
        "WWWWWWWWWWK",
        "W........SK",
        "W.W.W.W.WSK",
        "W..W.W.W.SK",
        "W.W.W.W.WSK",
        "W..W.W.W.SK",
        "W.W.W.W.WSK",
        "W..W.W.W.SK",
        "W.W.W.W.WSK",
        "W..W.W.W.SK",
        "W.W.W.W.WSK",
        "W..W.W.W.SK",
        "W.W.W.W.WSK",
        "W..W.W.W.SK",
        "W.W.W.W.WSK",
        "W..W.W.W.SK",
        " WW.W.W.WK ",
        "  WW.W.WK  ",
        "  WWW.WKW  ",
        "    WSK    ",
        "     K     ",
    ),
    ("horizontal", "after", True): (
        "WWWWWWWWWWK",
        "W........SK",
        "W.W.W.W.WSK",
        "W..W.W.W.SK",
        "W.W.W.W.WSK",
        "W..W.W.W.SK",
        "W.W.W.W.WSK",
        "W..W.W.W.SK",
        "W.W.W.W.WSK",
        "W..W.W.W.SK",
        "W.W.W.W.WSK",
        "W..W.W.W.SK",
        "W.W.W.W.WSK",
        "W..W.W.W.SK",
        "W.W.W.W.WSK",
        "W..W.W.W.SK",
        " W..W.W.SK ",
        "  W..W.SK  ",
        "   W..SK   ",
        "    WSK    ",
        "     K     ",
    ),
    ("horizontal", "before", False): (
        "     K     ",
        "    WSK    ",
        "   WL.SK   ",
        "  WL...SK  ",
        " WL.....SK ",
        "WL.......SK",
        "WL.......SK",
        "WL.......SK",
        "WL.......SK",
        "WL.......SK",
        "WL.......SK",
        "WL.......SK",
        "WL.......SK",
        "WL.......SK",
        "WL.......SK",
        "WL.......SK",
        "WL.......SK",
        "WL.......SK",
        "WL.......SK",
        "WSSSSSSSSSK",
        "KKKKKKKKKKK",
    ),
    ("horizontal", "before", True): (
        "     K     ",
        "    WSK    ",
        "   WLWSK   ",
        "  WLWWWSK  ",
        " WLWWWWWSK ",
        "WLWWWWWWWSK",
        "WLWWWWWWWSK",
        "WLWWWWWWWSK",
        "WLWWWWWWWSK",
        "WLWWWWWWWSK",
        "WLWWWWWWWSK",
        "WLWWWWWWWSK",
        "WLWWWWWWWSK",
        "WLWWWWWWWSK",
        "WLWWWWWWWSK",
        "WLWWWWWWWSK",
        "WLWWWWWWWSK",
        "WLWWWWWWWSK",
        "WLWWWWWWWSK",
        "WSSSSSSSSSK",
        "KKKKKKKKKKK",
    ),
    ("vertical", None, False): (
        "WWWWWWWWWWWWWWWWWWWWK",
        "W..................SK",
        "W..................SK",
        "W..................SK",
        "W..................SK",
        "W..................SK",
        "W..................SK",
        "W..................SK",
        "W..................SK",
        "WSSSSSSSSSSSSSSSSSSSK",
        "KKKKKKKKKKKKKKKKKKKKK",
    ),
    ("vertical", None, True): (
        "WWWWWWWWWWWWWWWWWWWWK",
        "W..................SK",
        "W.WWWWWWWWWWWWWWWWWSK",
        "W.WWWWWWWWWWWWWWWWWSK",
        "W.WWWWWWWWWWWWWWWWWSK",
        "W.WWWWWWWWWWWWWWWWWSK",
        "W.WWWWWWWWWWWWWWWWWSK",
        "W.WWWWWWWWWWWWWWWWWSK",
        "W.WWWWWWWWWWWWWWWWWSK",
        "WSSSSSSSSSSSSSSSSSSSK",
        "KKKKKKKKKKKKKKKKKKKKK",
    ),
    ("vertical", "after", False): (
        "WWWWWWWWWWWWWWWW     ",
        "WLLLLLLLLLLLLLLLW    ",
        "WL..............LW   ",
        "WL...............LW  ",
        "WL................LW ",
        "WL.................SK",
        "WL................SK ",
        "WL...............SK  ",
        "WL..............SK   ",
        "WSSSSSSSSSSSSSSSK    ",
        "KKKKKKKKKKKKKKKK     ",
    ),
    ("vertical", "after", True): (
        "WWWWWWWWWWWWWWWW     ",
        "WLLLLLLLLLLLLLLLW    ",
        "WLWWWWWWWWWWWWWWLW   ",
        "WLWWWWWWWWWWWWWWWLW  ",
        "WLWWWWWWWWWWWWWWWWLW ",
        "WLWWWWWWWWWWWWWWWWWSK",
        "WLWWWWWWWWWWWWWWWWSK ",
        "WLWWWWWWWWWWWWWWWSK  ",
        "WLWWWWWWWWWWWWWWSK   ",
        "WSSSSSSSSSSSSSSSK    ",
        "KKKKKKKKKKKKKKKK     ",
    ),
    ("vertical", "before", False): (
        "     WWWWWWWWWWWWWWWK",
        "    WLLLLLLLLLLLLLLSK",
        "   WL..............SK",
        "  WL...............SK",
        " WL................SK",
        "KS.................SK",
        " KS................SK",
        "  KS...............SK",
        "   KS..............SK",
        "    KSSSSSSSSSSSSSSSK",
        "     KKKKKKKKKKKKKKKK",
    ),
    ("vertical", "before", True): (
        "     WWWWWWWWWWWWWWWK",
        "    WLLLLLLLLLLLLLLSK",
        "   WL.W.W.W.W.W.W.WSK",
        "  WL.W.W.W.W.W.W.W.SK",
        " WL.W.W.W.W.W.W.W.WSK",
        "KS.W.W.W.W.W.W.W.W.SK",
        " KS.W.W.W.W.W.W.W.WSK",
        "  KS.W.W.W.W.W.W.W.SK",
        "   KS.W.W.W.W.W.W.WSK",
        "    KSSSSSSSSSSSSSSSK",
        "     KKKKKKKKKKKKKKKK",
    ),
}


def artwork(rows):
    """Hard-stop one-pixel CSS rows retain transparency and live scheme colours."""
    colours = {
        "W": "#FFFFFF",
        ".": "@bg_color",
        "S": "@border_shade",
        "K": "#000000",
        "L": "@border_light",
        " ": "transparent",
    }
    gradients = []
    for row in rows:
        stops = ", ".join(f"{colours[cell]} {x}px, {colours[cell]} {x + 1}px" for x, cell in enumerate(row))
        gradients.append(f"linear-gradient(to right, {stops})")
    return (
        "background-image: "
        + ", ".join(gradients)
        + ";\n"
        + f"background-size: {len(rows[0])}px 1px;\n"
        + "background-position: "
        + ", ".join(f"0 {y}px" for y in range(len(rows)))
        + ";"
    )


def classic_plain_track_css(orientation, version, assets, colours, dpi):
    """The unmarked 9x track has square 8px end insets and a 4px bevel."""
    horizontal = orientation == "horizontal"
    direction = "bottom" if horizontal else "right"
    high_dpi = dpi == 120
    # GTK 3's backing grid blends the fractional channel bevel. Its integral
    # CSS geometry leaves sharper rails while the thumb retains device sizing.
    device_track = high_dpi and version == "4.0"
    inset, top = (TRACK_INSET_120, TRACK_TOP_120) if device_track else (8, 9)

    def px(size):
        return f"{css_pixels(size, dpi) if device_track else size:g}px"

    span = f"calc(100% - {px(2 * inset)})"
    one, two, three, four = (px(n) for n in range(1, 5))
    sizes = (
        f"{one} {three}, {one} {three}, {one} {one}, {span} {four}"
        if horizontal
        else f"{three} {one}, {three} {one}, {one} {one}, {four} {span}"
    )
    end, inner_end = f"calc(100% - {px(inset)})", f"calc(100% - {px(inset + 1)})"
    positions = (
        f"{px(inset)} {px(top)}, {end} {px(top)}, {inner_end} {px(top + 1)}, {px(inset)} {px(top)}"
        if horizontal
        else f"{px(top)} {px(inset)}, {px(top)} {end}, {px(top + 1)} {inner_end}, {px(top)} {px(inset)}"
    )
    selector = f"scale.{orientation}:not(.marks-before):not(.marks-after)"
    # GTK3 reserves half the thumb inside the trough in its range calculation.
    leading = inset + (5 if version == "3.0" else 0)
    trailing = leading - 1
    padding = f"0 {px(trailing)} 0 {px(leading)}" if horizontal else f"{px(leading)} 0 {px(trailing)} 0"
    if not high_dpi:
        # Windows keeps the thumb two pixels from the leading edge of the trackbar however thick it is; GTK centres
        # it. The padding gives the natural size that margin on both sides.
        padding = f"2px {px(trailing)} 2px {px(leading)}" if horizontal else f"{px(leading)} 2px {px(trailing)} 2px"
    if device_track and not horizontal:
        # GTK 4 includes fractional vertical padding in the painted bounds,
        # even when the caller supplied a whole logical allocation.
        # Reserve space to the right of the vertical track. The thumb
        # approaches the native leading inset without painting outside the
        # widget or changing its range-axis allocation.
        padding = f"{round(css_pixels(leading, dpi))}px 4px {round(css_pixels(trailing, dpi))}px 0"
    rules = [
        f"""{selector} {{
  padding: {padding};
  background-image: linear-gradient(@border_shade, @border_shade),
    linear-gradient(@border_bright, @border_bright), linear-gradient(@border_light, @border_light),
    linear-gradient(to {direction}, @border_shade {one}, @border_dark {one}, @border_dark {two},
      @border_light {two}, @border_light {three}, @border_bright {three});
  background-size: {sizes};
  background-position: {positions};
}}
"""
    ]
    if device_track and horizontal:
        # The compiled sheet draws the channel on the trough. Windows keeps the strip for tick marks below it.
        rules = [f"{selector} {{\n  padding: 0 7px 3px;\n  min-height: 22px;\n  background-image: none;\n}}\n"]
    if assets is not None:
        assets.mkdir(parents=True, exist_ok=True)
        width, height = (THUMB_WIDTH_120, THUMB_HEIGHT_120) if high_dpi else (11, 21)
        dense = high_dpi and version == "3.0" and not horizontal
        if high_dpi:
            width, height = css_pixels(width, dpi), css_pixels(height, dpi)
            if dense:
                from math import ceil

                width, height = ceil(width), ceil(height)
        thumb_size = f"{width:g}px {height:g}px" if horizontal else f"{height:g}px {width:g}px"
        thumb_selector = f"{selector} trough > slider"
        if version == "4.0":
            # The SVG owns the bevel. GTK 4's inherited rectangular shadow
            # otherwise covers the dark edge and frames the transparent tip.
            rules.append(f"""{thumb_selector} {{
  padding: 0; margin: 0; border: none;
  background-color: transparent;
  box-shadow: none;
}}
""")
        for disabled in (False, True):
            state = ":disabled" if disabled else ":not(:disabled)"
            suffix = ("-disabled" if disabled else "") + ("@2" if dense else "")
            path = assets / f"slider-{orientation}{suffix}.svg"
            path.write_text(win95_thumb_svg(horizontal, disabled, colours, dpi=dpi, gtk3_2x=dense))
            rules.append(f"""{thumb_selector}{state} {{
  background-image: url("{path.resolve().as_uri()}");
  background-size: {thumb_size};
  background-position: left top;
}}
""")
    return "".join(rules)


def slider_css(version, look=None, *, assets=None, colours=DEFAULT_BEVEL, dpi=96):
    rules = [
        """/* Classic trackbars: native-size thumbs and four-pixel sunken channel. */
scale { padding: 0; margin: 0; border: none; }
scale trough { padding: 0; margin: 0; border: none; border-image: none;
  border-radius: 0; box-shadow: none; outline-width: 0; background-color: transparent; }
scale highlight, scale fill { background: none; border: none; box-shadow: none; min-width: 0; min-height: 0; }
scale slider, scale slider:hover, scale slider:active, scale slider:disabled {
  padding: 0; margin: 0; border: none; border-image: none; border-radius: 0;
  box-shadow: none; background-color: transparent; background-repeat: no-repeat;
}
scale marks, scale mark, scale mark indicator { padding: 0; margin: 0; border: none; }
scale mark indicator { background: #000000; color: #000000; }
scale.horizontal marks.bottom { padding-top: 1px; }
scale.horizontal marks.top { padding-bottom: 1px; }
scale.vertical marks.bottom { padding-left: 1px; }
scale.vertical marks.top { padding-right: 1px; }
"""
    ]
    for orientation in ("horizontal", "vertical"):
        horizontal = orientation == "horizontal"
        direction = "bottom" if horizontal else "right"
        size = "100% 4px" if horizontal else "4px 100%"
        caps = "1px 3px, 1px 3px, 1px 1px" if horizontal else "3px 1px, 3px 1px, 1px 1px"
        positions = (
            "0 7px, 100% 7px, calc(100% - 1px) 8px, 0 7px"
            if horizontal
            else "7px 0, 7px 100%, 8px calc(100% - 1px), 7px 0"
        )
        # GTK3 moves the thumb centre to the trough endpoints. Its painted track
        # extends into the reserved half-thumb space; GTK4 already includes it.
        pad = ("0 5px" if horizontal else "5px 0") if version == "3.0" else "0"
        rules.append(f"""scale.{orientation} {{ padding: {pad}; margin: 0; min-width: 0; min-height: 0; }}
scale.{orientation} trough {{ min-width: 0; min-height: 0; background: none; }}
scale.{orientation} {{ background-origin: border-box;
  background-image: linear-gradient(@border_shade, @border_shade),
    linear-gradient(#FFFFFF, #FFFFFF), linear-gradient(@bg_color, @bg_color),
    linear-gradient(to {direction}, @border_shade 0px, @border_shade 1px,
    #000000 1px, #000000 2px, @bg_color 2px, @bg_color 3px, #FFFFFF 3px, #FFFFFF 4px);
  background-size: {caps}, {size}; background-position: {positions};
  background-repeat: no-repeat;
}}
scale.{orientation} slider {{ min-width: {11 if horizontal else 21}px; min-height: {21 if horizontal else 11}px; }}
scale.{orientation} mark indicator {{ min-width: {1 if horizontal else (1 if version == "3.0" else 2)}px;
  min-height: {(1 if version == "3.0" else 2) if horizontal else 1}px; }}""")
        if version == "3.0":
            # The stock theme sets margins and borders on orientation-specific sliders.
            rules.append(f"""scale.{orientation} slider {{
  margin: 0; border: none; box-shadow: none;
}}""")
        for point in (None, "before", "after"):
            selector = f"scale.{orientation}"
            if point:
                other = "after" if point == "before" else "before"
                selector += f".marks-{point}:not(.marks-{other})"
            for disabled in (False, True):
                pseudo = ":disabled" if disabled else ":not(:disabled)"
                rules.append(f"{selector} slider{pseudo} {{\n{artwork(THUMBS[orientation, point, disabled])}\n}}")
        if look in CLASSIC_LOOKS:
            rules.append(classic_plain_track_css(orientation, version, assets, colours, dpi))
    if version == "3.0":
        rules.append(
            "scale.horizontal marks.top { padding-bottom: 2px; }scale.vertical marks.top { padding-right: 2px; }"
        )
    rules.append(
        "scale.horizontal.marks-before { background-position: "
        "0 10px, 100% 10px, calc(100% - 1px) 11px, 0 10px; }"
        "scale.vertical.marks-before { background-position: "
        "10px 0, 10px 100%, 11px calc(100% - 1px), 10px 0; }"
    )
    return "\n".join(rules) + "\n"
