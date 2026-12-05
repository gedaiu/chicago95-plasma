"""Device-scale Aero progress geometry shared by Qt and GTK.

The 144-DPI Win7 frame has a seven-pixel glazed cap, a long solid
middle and a short reflected highlight. Coordinates use the full
27-pixel native cross-section, not half-height generic gradients.
"""

TROUGH = (
    (0, "#f3f3f3"),
    (0.04, "#fcfcfc"),
    (0.24, "#dadada"),
    (0.24, "#c9c9c9"),
    (0.79, "#c9c9c9"),
    (0.94, "#d5d5d5"),
    (1, "#eaeaea"),
)
FILL = (
    (0, "#cdffcd"),
    (0.04, "#cdffcd"),
    (0.24, "#9ceeac"),
    (0.24, "#00d328"),
    (0.79, "#00d328"),
    (0.94, "#10de2e"),
    (1, "#1ce233"),
)
FRAME = ((0, "#b2b2b2"), (1, "#8c8c8c"))
# Longitudinal edge shading is independent of the cross-section glaze.
# The green fill's end cap is wider than the neutral trough's.
TROUGH_SHADE = (9, ((0, 0), (0.12, 0.075), (1, 0)))
FILL_SHADE = (21, ((0, 0.035), (0.22, 0.18), (1, 0)))
TROUGH_EDGE = ((0, "#f3f3f3"), (0.24, "#d1d1d1"), (0.94, "#d1d1d1"), (1, "#eaeaea"))
FILL_EDGE = ((0, "#a8f3a9"), (0.04, "#8fff90"), (0.24, "#28cc3a"), (0.79, "#28cc3a"), (1, "#2cd53c"))
VERTICAL_TROUGH = (
    (0, "#f3f3f3"),
    (0.04, "#fcfcfc"),
    (0.2, "#dadada"),
    (0.68, "#dadada"),
    (0.68, "#c9c9c9"),
    (0.79, "#c9c9c9"),
    (0.94, "#d5d5d5"),
    (1, "#eaeaea"),
)
VERTICAL_FILL = (
    (0, "#cdffcd"),
    (0.04, "#cdffcd"),
    (0.2, "#9ce9ab"),
    (0.36, "#9ce9ab"),
    (0.36, "#00c626"),
    (0.79, "#00c626"),
    (0.94, "#10d52d"),
    (1, "#1cda32"),
)


def css_gradient(stops, direction):
    return (
        "linear-gradient(to "
        + direction
        + ", "
        + ", ".join(f"{colour} {offset * 100:g}%" for offset, colour in stops)
        + ")"
    )


def shade_css(stops, direction):
    return (
        "linear-gradient(to "
        + direction
        + ", "
        + ", ".join(f"rgba(0, 0, 0, {opacity:g}) {offset * 100:g}%" for offset, opacity in stops)
        + ")"
    )


def layered_css(stops, shade):
    extent, opacity = shade
    cap = extent / 1.5
    return (
        f"background-image: {shade_css(opacity, 'right')}, "
        f"{shade_css(opacity, 'left')}, {css_gradient(stops, 'bottom')};\n"
        f"  background-size: {cap:g}px 100%, {cap:g}px 100%, 100% 100%;\n"
        "  background-position: left top, right top, center;\n"
        "  background-repeat: no-repeat;"
    )


def aero_progress_css(*, gtk3=False):
    """Native-scale GTK groove and fill, without altering their allocation."""
    horizontal_insets = (
        ""
        if gtk3
        else """
progressbar.horizontal > trough.full > progress:not(.pulse) {
  margin-left: -1px;
  margin-right: -1px;
}
"""
    )
    return f"""
progressbar trough {{
  border-color: #b2b2b2 #9e9e9e #8c8c8c #9e9e9e;
  border-width: 1px;
  padding: 0 1px;
  border-radius: 2px;
  {layered_css(TROUGH, TROUGH_SHADE)}
  box-shadow: none;
}}
progressbar progress {{
  margin: 0;
  padding: 0;
  border: none;
  {layered_css(FILL, FILL_SHADE)}
  box-shadow: none;
}}
progressbar.horizontal trough, progressbar.horizontal progress {{ min-height: 16px; }}
progressbar.vertical trough, progressbar.vertical progress {{ min-width: 16px; }}
progressbar.vertical trough {{
  border-color: #9e9e9e #8c8c8c #9e9e9e #b2b2b2;
  padding: 0;
  background-image: {css_gradient(VERTICAL_TROUGH, "right")};
  background-size: 100% 100%;
  background-position: center;
}}
progressbar.vertical progress {{
  background-image: {css_gradient(VERTICAL_FILL, "right")};
  background-size: 100% 100%;
  background-position: center;
}}
{horizontal_insets}
"""


def progress_svg(width, height, fraction, *, inverted=False, vertical=False):
    """Compose a horizontal native progress frame and its variable-width fill."""

    def gradient(name, stops):
        body = "".join(f'<stop offset="{at:g}" stop-color="{colour}"/>' for at, colour in stops)
        return f'<linearGradient id="{name}" x2="0" y2="1">{body}</linearGradient>'

    trough, fill_stops = (VERTICAL_TROUGH, VERTICAL_FILL) if vertical else (TROUGH, FILL)
    defs = gradient("frame", FRAME) + gradient("trough", trough) + gradient("fill", fill_stops)

    def shade(name, spec):
        _, stops = spec
        body = "".join(f'<stop offset="{at:g}" stop-color="#000000" stop-opacity="{alpha:g}"/>' for at, alpha in stops)
        return (
            f'<linearGradient id="{name}Left" x2="1" y2="0">{body}</linearGradient>'
            f'<linearGradient id="{name}Right" x1="1" y1="0" x2="0" y2="0">{body}</linearGradient>'
        )

    def shadow_shapes(name, x, length, spec):
        cap = min(spec[0], length / 2)
        clip = f'clip-path="url(#{name}Clip)"'
        edge = name.removesuffix("Shade") + "Edge"
        return (
            f'<rect x="{x}" y="1" width="{cap:g}" height="{height - 2}" fill="url(#{name}Left)" {clip}/>'
            f'<rect x="{x + length - cap:g}" y="1" width="{cap:g}" height="{height - 2}" '
            f'fill="url(#{name}Right)" {clip}/>'
            f'<rect x="{x}" y="1" width="1" height="{height - 2}" fill="url(#{edge})" {clip}/>'
            f'<rect x="{x + length - 1}" y="1" width="1" height="{height - 2}" fill="url(#{edge})" {clip}/>'
        )

    defs += shade("troughShade", TROUGH_SHADE) + shade("fillShade", FILL_SHADE)
    defs += gradient("troughEdge", TROUGH_EDGE) + gradient("fillEdge", FILL_EDGE)
    inner = width - 2
    fill = max(0, min(inner, round(inner * fraction)))
    left = width - 1 - fill if inverted else 1
    for name, x, span in (("troughShade", 1, inner), ("fillShade", left, fill)):
        defs += (
            f'<clipPath id="{name}Clip"><rect x="{x}" y="1" width="{span}" height="{height - 2}" rx="2"/></clipPath>'
        )
    shapes = (
        f'<rect width="{width}" height="{height}" rx="3" fill="url(#frame)"/>'
        f'<rect x="1" y="1" width="{inner}" height="{height - 2}" rx="2" fill="url(#trough)"/>'
    )
    if not vertical:
        shapes += shadow_shapes("troughShade", 1, inner, TROUGH_SHADE)
    if fill:
        shapes += f'<rect x="{left}" y="1" width="{fill}" height="{height - 2}" rx="2" fill="url(#fill)"/>'
        if not vertical:
            shapes += shadow_shapes("fillShade", left, fill, FILL_SHADE)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f"<defs>{defs}</defs>{shapes}</svg>"
    )
