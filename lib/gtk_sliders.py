"""Classic native slider artwork, in palette roles (no raster scaling).

Horizontal lower-point thumb follows win98mouse.png; other orientations follow
the corresponding QWindowsStyle bevel. Disabled interiors use the classic dither.
"""

if __package__:
    from .classic_trackbar import win95_thumb_svg
else:
    from classic_trackbar import win95_thumb_svg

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


def win95_plain_track_css(orientation, version, assets):
    """The unmarked 9x track has square 8px end insets and a 4px bevel."""
    horizontal = orientation == "horizontal"
    direction = "bottom" if horizontal else "right"
    span = "calc(100% - 16px)"
    sizes = f"1px 3px, 1px 3px, 1px 1px, {span} 4px" if horizontal else f"3px 1px, 3px 1px, 1px 1px, 4px {span}"
    positions = (
        "8px 9px, calc(100% - 8px) 9px, calc(100% - 9px) 10px, 8px 9px"
        if horizontal
        else "9px 8px, 9px calc(100% - 8px), 10px calc(100% - 9px), 9px 8px"
    )
    selector = f"scale.{orientation}:not(.marks-before):not(.marks-after)"
    # GTK3 reserves half the thumb inside the trough in its range calculation.
    leading, trailing = (13, 12) if version == "3.0" else (8, 7)
    padding = f"0 {trailing}px 0 {leading}px" if horizontal else f"{leading}px 0 {trailing}px 0"
    rules = [f"""{selector} {{
  padding: {padding};
  background-image: linear-gradient(@border_shade, @border_shade),
    linear-gradient(@border_bright, @border_bright), linear-gradient(@border_light, @border_light),
    linear-gradient(to {direction}, @border_shade 1px, @border_dark 1px, @border_dark 2px,
      @border_light 2px, @border_light 3px, @border_bright 3px);
  background-size: {sizes};
  background-position: {positions};
}}
"""]
    if assets is not None:
        assets.mkdir(parents=True, exist_ok=True)
        thumb_size = "11px 21px" if horizontal else "21px 11px"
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
            suffix = "-disabled" if disabled else ""
            path = assets / f"slider-{orientation}{suffix}.svg"
            path.write_text(win95_thumb_svg(horizontal, disabled))
            rules.append(f"""{thumb_selector}{state} {{
  background-image: url("{path.resolve().as_uri()}");
  background-size: {thumb_size};
  background-position: left top;
}}
""")
    return "".join(rules)


def slider_css(version, look=None, *, assets=None):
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
        for point in (None, "before", "after"):
            selector = f"scale.{orientation}"
            if point:
                other = "after" if point == "before" else "before"
                selector += f".marks-{point}:not(.marks-{other})"
            for disabled in (False, True):
                pseudo = ":disabled" if disabled else ":not(:disabled)"
                rules.append(f"{selector} slider{pseudo} {{\n{artwork(THUMBS[orientation, point, disabled])}\n}}")
        if look == "1995":
            rules.append(win95_plain_track_css(orientation, version, assets))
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
