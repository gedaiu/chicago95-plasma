"""The button plates of XP Luna's 120-DPI dropdown and spin box as vector art, for the GTK theme and the Qt style."""

ARROW_PRESSED = "#1C2B4B"
SPIN_120_SIZE = (19, 13)
SPIN_120_PLATE = {
    "normal": {"edge": "#B8CBF7", "face": ("#D2DCFF", "#C6D4FF", "#B5CEFF"), "ink": "#4D6185"},
    "disabled": {"edge": "#E7E6DE", "face": ("#F6F4EF", "#F1EFE9", "#EDEBE5"), "ink": "#CAC9C2"},
}
COMBO_120_SIZE = (19, 20)
COMBO_120_PLATE = {
    "rest": {
        "edge": ("#D6E3FF", "#BDCFF7", "#B5C7F7"),
        "face": ("#E7EBFF", "#CEDBFF", "#C6D5FF", "#B8CFFF", "#ADCBFF"),
        "ink": "#4D6185",
    },
    "hover": {
        "edge": ("#E4EDFF", "#CEDBFA", "#C4D4FA"),
        "face": ("#F4F6FF", "#E0E8FF", "#D8E3FF", "#CCDDFF", "#C2DAFF"),
        "ink": "#4D6185",
    },
    "pressed": {
        "edge": ("#9FB4EC", "#A8BCF0", "#B5C9F7"),
        "face": ("#A3BAF2", "#AEC0F4", "#B5C7F7", "#BDCFFA", "#C6D7FF"),
        "ink": ARROW_PRESSED,
    },
    "disabled": {
        "edge": ("#EFEBE2", "#E7E7DE", "#E7E6DE"),
        "face": ("#F7F5F1", "#F5F2EC", "#F1EFE9", "#EFEDE6", "#EDEBE5"),
        "ink": "#CAC9C2",
    },
}
COMBO_120_CHEVRON = "M6.5 7L9.5 10L12.5 7L14 8.5L9.5 13L5 8.5Z"


def diagonal_gradient(name, colours, end=1):
    step = end / (len(colours) - 1)
    stops_markup = "".join(
        f'<stop offset="{index * step:g}" stop-color="{colour}"/>' for index, colour in enumerate(colours)
    )
    return f'<linearGradient id="{name}" x1="0" y1="0" x2="1" y2="1">{stops_markup}</linearGradient>'


def plate_120_gradients(colours, lit):
    stops_markup = "".join(
        f'<stop offset="{offset}" stop-color="{colour}"/>'
        for offset, colour in zip((0, 0.5, 1), colours["face"], strict=True)
    )
    return (
        f'<defs><linearGradient id="face" x1="0" y1="0" x2="1" y2="0.35">{stops_markup}</linearGradient>'
        '<linearGradient id="lit" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="#ffffff" stop-opacity="{lit}"/>'
        '<stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient></defs>'
    )


def spin_rim_gradients(state):
    start, end = "#b5cbf7", "#bdcbf7"
    highlight = "#dee7ff"
    if state == "disabled":
        start = end = "#e7e7de"
        highlight = "#f7f3ef"
    return (
        '<linearGradient id="rim" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{start}"/><stop offset="1" stop-color="{end}"/></linearGradient>'
        '<radialGradient id="glow" cx="0" cy="0" r="65%">'
        f'<stop offset="0" stop-color="{highlight}"/><stop offset="1" stop-color="{highlight}" stop-opacity="0"/>'
        "</radialGradient>"
    )


def combo_120_svg(state):
    """XP's 120-DPI dropdown button: an edge and a face that both darken from the top left corner to the bottom
    right one, round at every corner, under a chevron two pixels thick."""
    width, height = COMBO_120_SIZE
    colours = COMBO_120_PLATE[state]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
        f"<defs>{diagonal_gradient('edge', colours['edge'], end=0.5)}"
        f"{diagonal_gradient('face', colours['face'])}</defs>"
        f'<rect width="{width}" height="{height}" rx="1.5" fill="url(#edge)"/>'
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="0.6" fill="url(#face)"/>'
        f'<path d="{COMBO_120_CHEVRON}" fill="{colours["ink"]}"/></svg>\n'
    )


SPIN_120_OUTLINE = "M0 13V1.5Q0 0 1.5 0H17.5Q19 0 19 1.5V13Z"
SPIN_120_FACE = "M1 13V1.6Q1 1 1.6 1H17.4Q18 1 18 1.6V13Z"
SPIN_120_CHEVRON = "M9.5 5L13.5 9H10L9.5 8L9 9H5.5Z"


def spin_120_svg(direction, state, *, lit_rim=False):
    """Half of XP's 120-DPI spin plate: a flat face lit from the upper left inside a one-pixel edge that is round at
    the two outer corners, under a chevron. The lower half is the upper one turned over, its chevron about the
    chevron's own rows, and is lit half as much."""
    width, height = SPIN_120_SIZE
    colours = SPIN_120_PLATE[state]
    upper = direction == "up"
    edge = f'<path d="{SPIN_120_OUTLINE}" fill="{colours["edge"]}"/>'
    definitions = ""
    if lit_rim:
        definitions = f"<defs>{spin_rim_gradients(state)}</defs>"
        glow = f'<path d="{SPIN_120_OUTLINE}" fill="url(#glow)"/>' if upper else ""
        edge = f'<path d="{SPIN_120_OUTLINE}" fill="url(#rim)"/>{glow}'
    turned = "" if upper else f' transform="translate(0 {height}) scale(1 -1)"'
    pointing = "" if upper else f' transform="translate(0 {height + 1}) scale(1 -1)"'
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
        f"{plate_120_gradients(colours, 0.5 if upper else 0.25)}"
        f"{definitions}<g{turned}>{edge}"
        f'<path d="{SPIN_120_FACE}" fill="url(#face)"/></g>'
        f'<rect x="1" y="{1 if upper else 0}" width="{width - 2}" height="4" fill="url(#lit)"/>'
        f'<path{pointing} d="{SPIN_120_CHEVRON}" fill="{colours["ink"]}"/></svg>\n'
    )
