"""Reuse Chicago95's bitmap notebook borders in GTK4, including all tab positions."""

import re
from pathlib import Path

if __package__:
    from .classic_theme import DEFAULT_BEVEL
else:
    from classic_theme import DEFAULT_BEVEL


def classic_top_tab_face(assets, colours=DEFAULT_BEVEL):
    """Write the two-pixel classic tab bevel with stretchable straight edges."""
    assets.mkdir(parents=True, exist_ok=True)
    image = assets.resolve() / "notebook-top.svg"
    image.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="9" height="7" viewBox="0 0 9 7"'
        ' shape-rendering="crispEdges">\n'
        '  <path fill="#ffffff" d="M2 0h5v1H2z M1 1h1v1H1z M0 2h1v4H0z"/>\n'
        f'  <path fill="{colours["light"]}" d="M2 1h5v1H2z M1 2h1v4H1z"/>\n'
        f'  <path fill="{colours["shadow"]}" d="M7 2h1v4H7z"/>\n'
        f'  <path fill="{colours["dark"]}" d="M7 1h1v1H7z M8 2h1v4H8z"/>\n'
        '</svg>\n'
    )
    return image


def classic_gtk4_notebook_css(*, dpi=96):
    """Lay out the raised top tabs and page edge on the Classic pixel grid."""
    css = """
notebook > header.top,
notebook.frame > header.top {
  margin: 0;
  padding: 0 2px;
  background-image:
    linear-gradient(@border_dark, @border_dark),
    linear-gradient(@border_bright, @border_bright),
    linear-gradient(@border_bright, @border_bright),
    linear-gradient(@border_shade, @border_shade),
    linear-gradient(@border_light, @border_light);
  background-size: 1px 2px, calc(100% - 1px) 1px, 1px 1px, 1px 1px, 100% 1px;
  background-position: right bottom, left calc(100% - 1px), left bottom,
                       calc(100% - 1px) bottom, left bottom;
  background-repeat: no-repeat;
  background-origin: border-box;
}
notebook > header.top > tabs { transform: none; }
notebook > header.top > tabs > tab,
notebook > header.top > tabs > tab:hover,
notebook > header.top > tabs > tab:checked {
  min-height: 16px;
  margin: 2px 0;
  padding: 0 4px;
  border-width: 2px 2px 0;
  border-color: transparent;
  border-image: none;
  box-shadow: none;
  /* Paint the corners at their own size so stretching the edges stays sharp. */
  background-image:
    linear-gradient(to bottom, @border_bright 1px, @border_light 1px),
    linear-gradient(to right, @border_bright 1px, @border_light 1px),
    linear-gradient(to left, @border_dark 1px, @border_shade 1px),
    linear-gradient(@border_bright, @border_bright),
    linear-gradient(@border_dark, @border_dark);
  background-size: calc(100% - 4px) 2px, 2px calc(100% - 2px), 2px calc(100% - 2px), 1px 1px, 1px 1px;
  background-position: 2px top, left 2px, right 2px, 1px 1px, calc(100% - 1px) 1px;
  background-repeat: no-repeat;
  background-origin: border-box;
  background-clip: border-box;
}
notebook > header.top > tabs > tab:checked {
  margin: 0 -2px;
  padding: 0 6px 4px;
  background-size: calc(100% - 4px) 2px, 2px calc(100% - 3px), 2px calc(100% - 3px), 1px 1px, 1px 1px;
}
notebook > header.top > tabs:first-child > tab:checked:first-child:dir(ltr) {
  background-size: calc(100% - 4px) 2px, 2px calc(100% - 2px), 2px calc(100% - 3px), 1px 1px, 1px 1px;
}
notebook > header.top > tabs:first-child > tab:checked:first-child:dir(rtl) {
  background-size: calc(100% - 4px) 2px, 2px calc(100% - 3px), 2px calc(100% - 2px), 1px 1px, 1px 1px;
}
notebook > header.top + stack:not(:only-child) {
  border-top-width: 0;
  box-shadow: inset 1px 0 @border_light, inset -1px -1px @border_shade;
}
"""

    if dpi == 120:
        # Keep the header and its overlap compact at 125% output scale.
        css += """
notebook > header.top > tabs > tab,
notebook > header.top > tabs > tab:hover,
notebook > header.top > tabs > tab:checked { min-height: 14px; padding: 0 3px; }
notebook > header.top > tabs > tab:checked { padding: 0 5px 3px; }
"""
    return css


def notebook_css(theme):
    source = Path(theme) / "gtk-3.0/gtk-notebooks.css"
    css = source.read_text()
    css = re.sub(r'url\("([^\"]+)"\)', lambda m: f'url("{(source.parent / m[1]).as_uri()}")', css)
    css = re.sub(r"notebook tab\b", "notebook > header > tabs > tab", css)
    css = re.sub(r"notebook tabs\b", "notebook > header > tabs", css)
    # GTK3 only paints the tab outline with keyboard focus; GTK4 paints any outline.
    css = css.replace("outline: 1px dotted @outline_color;", "outline: none;")
    reset = ",\n".join(
        f"notebook > header.{position} > tabs > tab{state}"
        for position in ("top", "bottom", "left", "right")
        for state in ("", ":checked", ":hover")
    )
    reset += " { margin: 0; padding: 1px; outline: none; }\n"
    return (
        reset
        + """/* Chicago95 GTK4 notebook parity: retain GTK3's original bitmap borders. */
notebook > header > tabs > tab {
  min-width: 0; min-height: 0; margin: 0; padding: 1px;
  border-width: 0; box-shadow: none; background-image: none;
  outline-width: 0;
}
notebook > header > tabs > tab:hover,
notebook > header > tabs > tab:checked { box-shadow: none; }
notebook > header > tabs > tab label { padding: 0; margin: 0; }
notebook > header > tabs > arrow {
  border: none; box-shadow: none; padding: 0; margin: 0;
}
"""
        + css
        + """
/* Paint the page's leading edge behind the tabs, not over the selected tab.
   GTK4 snapshots the stack after the header, so a stack border otherwise closes the gap. */
notebook > header.top {
  margin-left: 0; margin-right: 0; padding-left: 3px; padding-right: 3px; padding-bottom: 1px;
  background-image: linear-gradient(@border_bright, @border_bright);
  background-repeat: no-repeat; background-size: 100% 1px; background-position: left bottom;
}
notebook > header.top > tabs { transform: translateX(-3px); }
notebook > header.top + stack { border-top-width: 0; }
notebook > header.left {
  margin-top: 0; margin-bottom: 0; padding-top: 3px; padding-bottom: 3px; padding-right: 1px;
  background-image: linear-gradient(@border_bright, @border_bright);
  background-repeat: no-repeat; background-size: 1px 100%; background-position: right top;
}
notebook > header.left > tabs { transform: translateY(-3px); }
notebook > header.left + stack { border-left-width: 0; }
notebook:focus > header > tabs > tab:checked,
notebook > header > tabs > tab:checked:focus {
  outline: 1px dotted @outline_color; outline-offset: -5px;
}
"""
    )
