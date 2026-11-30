"""GTK4 scrollbar artwork; end caps are decorative because GTK4 removed steppers."""

from pathlib import Path


def classic_scrollbar_glyph(assets, direction, *, disabled):
    """Draw the Classic arrow on a transparent, cross-axis centered canvas."""
    previous = "M8 0H9V7H8V6H7V5H6V4H5V3H6V2H7V1H8Z"
    following = "M6 0H7V1H8V2H9V3H10V4H9V5H8V6H7V7H6Z"
    width, height, shape = {
        "left": (16, 8, f'<path d="{previous}"/>'),
        "right": (16, 8, f'<path d="{following}"/>'),
        "up": (8, 16, f'<path d="{previous}" transform="matrix(0 1 1 0 0 1)"/>'),
        "down": (8, 16, f'<path d="{following}" transform="matrix(0 1 1 0 0 0)"/>'),
    }[direction]
    highlight = f'<g fill="white" transform="translate(1 1)">{shape}</g>' if disabled else ""
    suffix = "-disabled" if disabled else ""
    target = assets.resolve() / f"scrollbar-{direction}{suffix}.svg"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"'
        f' viewBox="0 0 {width} {height}" shape-rendering="crispEdges">\n'
        f'{highlight}<g fill="{"#808080" if disabled else "#000000"}">{shape}</g>\n</svg>\n'
    )
    return target


def win95_gtk4_scrollbar_css(assets, checker):
    """Use the Classic track and end-cap geometry around GTK 4's native range."""
    rules = []
    for axis, arrows, padding in (
        ("horizontal", ("left", "right"), "0 16px"),
        ("vertical", ("up", "down"), "16px 0"),
    ):
        horizontal = axis == "horizontal"
        bevel = _classic_stepper_bevel(assets, horizontal)
        positions = (
            ["left center", "right center", "left top", "right top", "left 1px", "right 1px",
             "left bottom", "right bottom",
             "left calc(100% - 1px)", "right calc(100% - 1px)", "left top", "right top"]
            if horizontal else
            ["center top", "center bottom", "left top", "left bottom", "1px top", "1px bottom",
                  "right top", "right bottom",
                  "calc(100% - 1px) top", "calc(100% - 1px) bottom", "left top", "left bottom"]
        )
        glyph, edge, face = (
            ("16px 8px", "16px 1px", "16px 100%") if horizontal else ("8px 16px", "1px 16px", "100% 16px")
        )
        sizes = ", ".join([glyph] * 2 + [edge] * 8 + [face] * 2)
        for disabled in (False, True):
            state = ":disabled" if disabled else ""
            images = [
                f'url("{classic_scrollbar_glyph(assets, arrow, disabled=disabled).as_uri()}")'
                for arrow in arrows
            ]
            images.extend(edge for edge in bevel for _ in arrows)
            rules.append(f"""scrollbar.{axis}{state} > range > trough {{
  padding: {padding};
  background-color: @bg_color;
  background-image: {", ".join(images)}, url("{checker.as_uri()}");
  background-position: {", ".join(positions)}, left top;
  background-size: {sizes}, 2px 2px;
  background-repeat: {", ".join(["no-repeat"] * len(images))}, repeat;
  background-origin: border-box;
}}""")

    rules.append("""/* The end arrows are drawn by the trough; GTK 4 has no stepper buttons. */
scrollbar > range > trough > slider,
scrollbar > range > trough > slider:hover,
scrollbar > range > trough > slider:active,
scrollbar > range > trough > slider:backdrop,
scrollbar > range > trough > slider:disabled,
scrollbar.overlay-indicator:not(.dragging):not(.hovering) > range > trough > slider {
  min-width: 8px;
  min-height: 8px;
  border: none;
  border-image: none;
  background-color: @bg_color;
  background-image: none;
  box-shadow: inset 2px 0 @border_bright, inset 0 2px @border_bright,
              inset -2px 0 @border_shade, inset 0 -2px @border_shade,
              inset 1px 0 @border_light, inset 0 1px @border_light,
              inset -1px 0 @border_dark, inset 0 -1px @border_dark;
}
scrollbar.horizontal > range > trough > slider { min-height: 16px; }
scrollbar.vertical > range > trough > slider { min-width: 16px; }
:not(scrolledwindow) > scrollbar.horizontal > range > trough > slider { min-height: 18px; }
:not(scrolledwindow) > scrollbar.vertical > range > trough > slider { min-width: 18px; }
scrollbar:disabled > range > trough > slider:disabled { opacity: 0; }
""")
    return "\n".join(rules)


def _classic_stepper_bevel(assets, horizontal):
    """Write the four cross-axis edges and one stretchable middle face."""
    strips = (
        ("top", (("#dfdfdf", 15), ("#000000", 1))),
        ("highlight", (("#dfdfdf", 1), ("#ffffff", 13), ("#808080", 1), ("#000000", 1))),
        ("bottom", (("#000000", 16),)),
        ("shadow", (("#dfdfdf", 1), ("#808080", 14), ("#000000", 1))),
        ("face", (("#dfdfdf", 1), ("#ffffff", 1), ("#c0c0c0", 12), ("#808080", 1), ("#000000", 1))),
    )
    width, height = (16, 1) if horizontal else (1, 16)
    coordinate, length, cross = ("x", "width", "height") if horizontal else ("y", "height", "width")
    axis = "horizontal" if horizontal else "vertical"
    images = []
    assets.mkdir(parents=True, exist_ok=True)
    for name, segments in strips:
        offset = 0
        rectangles = []
        for color, extent in segments:
            rectangles.append(f'<rect {coordinate}="{offset}" {length}="{extent}" {cross}="1" fill="{color}"/>')
            offset += extent
        path = assets.resolve() / f"scrollbar-{axis}-{name}.svg"
        path.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"'
            f' viewBox="0 0 {width} {height}" preserveAspectRatio="none" shape-rendering="crispEdges">\n'
            + "\n".join(rectangles) + "\n</svg>\n"
        )
        images.append(f'url("{path.as_uri()}")')
    return images


def scrollbar_css(theme):
    assets = Path(theme) / "gtk-3.0/scrollbar"

    def asset(name):
        return f'url("{(assets / name).as_uri()}")'

    rules = [
        """/* Chicago95 GTK4 scrollbar artwork: end arrows are not interactive buttons. */
scrollbar, scrollbar > range, scrollbar > range > trough {
  padding: 0; margin: 0; border: none; border-radius: 0;
}
scrollbar.horizontal > range > trough { min-height: 16px; }
scrollbar.vertical > range > trough { min-width: 16px; }
"""
    ]
    for orientation, first, last, padding, positions in (
        ("horizontal", "left", "right", "0 16px", "left center, right center"),
        ("vertical", "up", "down", "16px 0", "center top, center bottom"),
    ):
        for state, suffix in (("", ""), (":disabled", "-insense")):
            rules.append(f"""scrollbar.{orientation}{state} > range > trough {{
  padding: {padding};
  background-image: {asset(f"stepper-{first}{suffix}.png")}, {asset(f"stepper-{last}{suffix}.png")},
    linear-gradient(45deg, @bg_color 25%, transparent 25%, transparent 75%, @bg_color 75%, @bg_color),
    linear-gradient(45deg, @bg_color 25%, transparent 25%, transparent 75%, @bg_color 75%, @bg_dark);
  background-size: 16px 16px, 16px 16px, 2px 2px, 2px 2px;
  background-repeat: no-repeat, no-repeat, repeat, repeat;
  background-position: {positions}, 0 0, 1px 1px;
}}""")
    selectors = ",\n".join(
        f"scrollbar > range > trough > slider{state}" for state in ("", ":hover", ":active", ":disabled", ":backdrop")
    )
    rules.append(f"""{selectors} {{
  min-width: 12px; min-height: 12px; margin: 0; padding: 0;
  border: 2px solid @border_dark;
  border-image: {asset("scrollbar_button.png")}; border-image-slice: 2;
  box-shadow: none; border-radius: 0; background-color: @scrollbar_bg_color; background-image: none;
}}""")
    rules.append("""scrollbar > range > trough > slider:disabled {
  background-image: linear-gradient(45deg, @bg_color 25%, transparent 25%, transparent 75%, @bg_color 75%, @bg_color),
    linear-gradient(45deg, @bg_color 25%, transparent 25%, transparent 75%, @bg_color 75%, @bg_dark);
  background-size: 2px 2px; background-position: 0 0, 1px 1px;
  background-color: @scrollbar_trough_bg_color;
}""")
    return "\n".join(rules) + "\n"
