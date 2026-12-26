"""The Turn Off dialog's three buttons at 96 DPI, as gradients fitted to the guest's bitmaps.

The large 120 DPI buttons are images/xp-luna-power-button.svg.
"""

from collections import namedtuple

PowerColours = namedtuple("PowerColours", "top bottom gleam edge rim gloss gloss_opacity edge_opacity glyph frame")
POWER_COLOURS = {
    ("stand_by", "normal"): PowerColours(
        "#ffa00e",
        "#faa920",
        "#ffdb0f",
        "#9f630a",
        "#fb9a00",
        "#fcffff",
        0.6,
        (0.91, 1, 0.62),
        "#fdf9f4",
        "#ffffff",
    ),
    ("stand_by", "hot"): PowerColours(
        "#fca211",
        "#fba71d",
        "#ffdc12",
        "#a3650a",
        "#fd9d07",
        "#fffffc",
        0.6,
        (1, 1, 0.67),
        "#fdf9f4",
        "#ffffff",
    ),
    ("stand_by", "pressed"): PowerColours(
        "#b46a00",
        "#fa9400",
        "#d89600",
        "#b67d2a",
        "#00113f",
        "#0b0316",
        0.14,
        (0.3, 0.98, 0.46),
        "#e7b870",
        "#e8f5fb",
    ),
    ("turn_off", "normal"): PowerColours(
        "#e82c0e",
        "#d25122",
        "#e53e0f",
        "#841b00",
        "#d73001",
        "#f5f4e8",
        0.6,
        (0.89, 0.89, 0.55),
        "#ffffff",
        "#ffffff",
    ),
    ("turn_off", "hot"): PowerColours(
        "#ff5c46",
        "#ff4e3c",
        "#ff8769",
        "#b5351c",
        "#fa1600",
        "#f6f4e7",
        0.6,
        (1, 1, 0.4),
        "#ffffff",
        "#ffffff",
    ),
    ("turn_off", "pressed"): PowerColours(
        "#af3413",
        "#e94a21",
        "#ce4923",
        "#82584c",
        "#0a313d",
        "#00132d",
        0.19,
        (0.2, 0.5, 0.47),
        "#df9987",
        "#e7f4ff",
    ),
    ("restart", "normal"): PowerColours(
        "#219721",
        "#107910",
        "#08af08",
        "#004900",
        "#319631",
        "#fffeff",
        0.49,
        (0.81, 0.8, 1),
        "#ffffff",
        "#ffffff",
    ),
    ("restart", "hot"): PowerColours(
        "#2ec82e",
        "#1c9c1c",
        "#13df13",
        "#0a650a",
        "#40bc40",
        "#ffe6ff",
        0.44,
        (1, 0.96, 1),
        "#ffffff",
        "#ffffff",
    ),
    ("restart", "pressed"): PowerColours(
        "#015a01",
        "#00ad00",
        "#009900",
        "#409740",
        "#102010",
        "#1b4f1b",
        0.02,
        (0.05, 1, 0.27),
        "#7ac17a",
        "#e9f1f7",
    ),
}
GLYPHS = {
    "stand_by": (
        '<path d="M11.74 10.12A8.26 8.4 0 1 0 21.26 10.12" stroke-width="2.24"'
        ' stroke-linecap="round"/><path d="M16.5 6V16" stroke-width="3"/>'
    ),
    "turn_off": ('<circle cx="16.5" cy="16.5" r="9.68" stroke-width="2.16"/><path d="M16.5 11V22" stroke-width="3"/>'),
    "restart": (
        '<path d="M16.5 5V11M16.5 22V28M5 16.5H11M22 16.5H28" stroke-width="3"/>'
        '<path d="M12.7 12.7L8.31 8.31M12.7 20.3L8.31 24.69M20.3 12.7L24.69 8.31M20.3 20.3L24.69 24.69"'
        ' stroke-width="2.12"/>'
    ),
}
LAYERS = ("face", "gleam", "gloss", "left", "top", "bottom", "right")


def gradient(name, geometry, *stops):
    kind = "radial" if name in ("gleam", "gloss") else "linear"
    marks = "".join(
        f'<stop offset="{at:g}" stop-color="{colour}" stop-opacity="{opacity:.3g}"/>' for at, colour, opacity in stops
    )
    return f'<{kind}Gradient id="{name}" gradientUnits="userSpaceOnUse" {geometry}>{marks}</{kind}Gradient>'


def power_button_svg(command, state):
    colours = POWER_COLOURS[command, state]
    right, bottom, start = colours.edge_opacity
    edge, rim, gloss, shine = colours.edge, colours.rim, colours.gloss, colours.gloss_opacity
    lit = ((0, rim, start), (1, rim, 0))
    definitions = "".join(
        (
            gradient(
                "face",
                'x1="6.4" y1="-0.5" x2="39.1" y2="34.6"',
                (0, colours.top, 1),
                (1, colours.bottom, 1),
            ),
            gradient(
                "gleam",
                'cx="25.0" cy="24.7" r="13.7"',
                (0.11, colours.gleam, 1),
                (1, colours.gleam, 0),
            ),
            gradient(
                "gloss",
                'cx="4.6" cy="4.5" r="31.6"',
                (0, gloss, shine),
                (0.29, gloss, shine * 0.55),
                (1, gloss, 0),
            ),
            gradient(
                "right",
                'x1="28.5" y1="0" x2="32" y2="0"',
                (0, edge, 0),
                (0.5, edge, right * 0.33),
                (1, edge, right),
            ),
            gradient(
                "bottom",
                'x1="0" y1="28.5" x2="0" y2="32"',
                (0, edge, 0),
                (0.5, edge, bottom * 0.33),
                (1, edge, bottom),
            ),
            gradient("left", 'x1="1.2" y1="0" x2="3.1" y2="0"', *lit),
            gradient("top", 'x1="0" y1="1.2" x2="0" y2="3.1"', *lit),
        )
    )
    layers = "".join(f'<rect x="1" y="1" width="31" height="31" rx="3" fill="url(#{name})"/>' for name in LAYERS)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 33 33"><defs>{definitions}</defs>'
        f'<rect width="33" height="33" rx="4" fill="{colours.frame}"/>{layers}'
        f'<g fill="none" stroke="{colours.glyph}">{GLYPHS[command]}</g></svg>'
    )
