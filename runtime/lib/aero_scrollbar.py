"""Scale-aware scrollbar details for the Aero-inspired GTK theme."""

from pathlib import Path

TRACK = ("#f8f8f8", "#e1e1e1", "#ededed", "#f0f0f0", "#e9e9e9")


def track_stops(horizontal=True):
    shadow, middle = (TRACK[1], TRACK[2]) if horizontal else ("#e3e3e3", "#f0f0f0")
    return tuple(
        zip((0, 0.05, 0.16, 0.87, 0.96, 1), (TRACK[0], shadow, middle, middle, TRACK[3], TRACK[4]), strict=True)
    )


def arrow_svg(direction, disabled=False):
    """A compact, scalable directional glyph, with no raster artwork."""
    points = {
        "left": "10,4 4,9 10,14",
        "right": "8,4 14,9 8,14",
        "up": "4,10 9,4 14,10",
        "down": "4,8 9,14 14,8",
    }[direction]
    ink = "#999999" if disabled else "#444444"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 18 18">'
        f'<polygon points="{points}" fill="{ink}"/></svg>\n'
    )


def aero_scrollbar_css(assets: Path, *, gtk3=False):
    assets.mkdir(parents=True, exist_ok=True)
    for direction in ("left", "right", "up", "down"):
        for disabled in (False, True):
            suffix = "-disabled" if disabled else ""
            (assets / f"arrow-{direction}{suffix}.svg").write_text(arrow_svg(direction, disabled))
    rules = []
    if gtk3:
        rules.append("""scrollbar {
  -GtkScrollbar-has-backward-stepper: true;
  -GtkScrollbar-has-forward-stepper: true;
}
scrollbar button {
  min-width: 17px;
  min-height: 17px;
  margin: 0;
  padding: 0;
  border: none;
  box-shadow: none;
  background-color: transparent;
  background-repeat: no-repeat;
  background-position: center, center;
  background-size: 12px 12px, 100% 100%;
  -gtk-icon-source: none;
}
""")
    for axis, directions, edge_direction in (
        ("horizontal", ("left", "right"), "bottom"),
        ("vertical", ("up", "down"), "right"),
    ):
        cross = "height" if axis == "horizontal" else "width"
        stops = ", ".join(f"{colour} {offset * 100:g}%" for offset, colour in track_stops(axis == "horizontal"))
        track = f"linear-gradient(to {edge_direction}, {stops})"
        rules.append(f"""scrollbar.{axis} trough {{
  background-color: #ededed;
  background-image: {track};
  border: none;
  border-radius: 0;
  box-shadow: none;
}}
scrollbar.{axis} slider {{
  margin: 0;
  min-{cross}: 15px;
  border-radius: 1.2px;
}}
scrollbar.{axis}:disabled slider {{ opacity: 0; }}
""")
        for disabled in (False, True):
            suffix = "-disabled" if disabled else ""
            state = ":disabled" if disabled else ""
            urls = [f'url("{(assets / f"arrow-{d}{suffix}.svg").as_uri()}")' for d in directions]
            if gtk3:
                for button, url in zip(("up", "down"), urls, strict=True):
                    selector = f"scrollbar.{axis} > contents > button.{button}{state}"
                    rules.append(f"{selector} {{ background-image: {url}, {track}; }}")
                    if not disabled:
                        # The opaque track layer would otherwise hide the hover
                        # background. Paint the interactive face as its own layer.
                        for pseudo, light, dark in (
                            ("hover", "#eff8ff", "#c3deef"),
                            ("active", "#d6eafa", "#91b9d5"),
                        ):
                            face = f"linear-gradient(to {edge_direction}, {light}, {dark})"
                            rules.append(f"{selector}:{pseudo}:not(:disabled) {{ background-image: {url}, {face}; }}")
            else:
                # Centre the smaller glyph artwork within the full 17px end cap.
                positions = (
                    "3px center, calc(100% - 3px) center"
                    if axis == "horizontal"
                    else "center 3px, center calc(100% - 3px)"
                )
                padding = "0 17px" if axis == "horizontal" else "17px 0"
                rules.append(f"""scrollbar.{axis}{state} > range > trough {{
  padding: {padding};
  background-image: {", ".join(urls)}, {track};
  background-size: 12px 12px, 12px 12px, 100% 100%;
  background-position: {positions}, center;
  background-repeat: no-repeat;
  background-origin: border-box;
  background-clip: border-box;
}}""")
    return "\n".join(rules)


def track_svg(width, height, horizontal=True):
    axis = 'x2="0" y2="1"' if horizontal else 'x2="1" y2="0"'
    stops = "".join(f'<stop offset="{at}" stop-color="{colour}"/>' for at, colour in track_stops(horizontal))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
        f'<defs><linearGradient id="track" {axis}>{stops}</linearGradient></defs>'
        f'<rect width="{width}" height="{height}" fill="url(#track)"/></svg>'
    )


def scrollbar_parts(length, cross, minimum, maximum, page, position, inverted=False):
    """Return logical hit regions keyed by their semantic action."""
    step = min(17, length // 2)
    track = max(0, length - 2 * step)
    value_range = max(0, maximum - minimum)
    span = value_range + max(0, page)
    thumb = min(track, max(16, round(track * page / span))) if span and value_range else track
    travel = track - thumb
    fraction = min(1, max(0, (position - minimum) / value_range)) if value_range else 0
    offset = round(travel * (1 - fraction if inverted else fraction))
    start = step + offset
    leading, trailing = ("add", "sub") if inverted else ("sub", "add")
    return {
        leading + "_line": (0, step),
        trailing + "_line": (length - step, step),
        leading + "_page": (step, offset),
        trailing + "_page": (start + thumb, travel - offset),
        "slider": (start, thumb),
        "groove": (step, track),
    }


def thumb_svg(width, height, horizontal=True, state="normal"):
    """A scalable raised thumb and three grip strokes."""
    border, light, dark = {
        "normal": ("#929292", "#f5f5f5", "#c9c9cc"),
        "hover": ("#588db5", "#f1faff", "#b7d9ee"),
        "pressed": ("#39749c", "#dceefb", "#94bfdc"),
    }[state]
    axis = 'x2="0" y2="1"' if horizontal else 'x2="1" y2="0"'
    grip = []
    along, cross = (width, height) if horizontal else (height, width)
    if along >= 9 and cross >= 7:
        half = min(4, (cross - 4) / 2)
        for offset in (-3, 0, 3):
            if horizontal:
                x = width / 2 + offset
                grip.append(f"M{x:g} {height / 2 - half:g} v{2 * half:g}")
            else:
                y = height / 2 + offset
                grip.append(f"M{width / 2 - half:g} {y:g} h{2 * half:g}")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f'<defs><linearGradient id="face" {axis}><stop stop-color="{light}"/>'
        f'<stop offset=".45" stop-color="{light}"/><stop offset=".45" stop-color="{dark}"/>'
        f'<stop offset="1" stop-color="#dedee0"/></linearGradient></defs>'
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="1" fill="url(#face)" stroke="{border}"/>'
        f'<rect x="1.5" y="1.5" width="{max(0, width - 3)}" height="{max(0, height - 3)}" rx=".5" '
        f'fill="none" stroke="#fafafa"/>'
        f'<path d="{" ".join(grip)}" fill="none" stroke="#797878" stroke-width=".7"/></svg>'
    )
