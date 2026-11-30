"""Classic tree expander artwork and GTK 4 tree-view geometry."""


def classic_tree_expander(assets, *, expanded, disabled=False, canvas=9):
    """Draw the raised square and plus or minus symbol on the native grid."""
    glyph = "M2 4h5v1H2z" if expanded else "M4 2h1v2h2v1H5v2H4V5H2V4h2z"
    background = "#c0c0c0" if disabled else "#ffffff"
    ink = "#808080" if disabled else "#000000"
    name = "open" if expanded else "closed"
    suffix = "-disabled" if disabled else ""
    size_suffix = "" if canvas == 9 else f"-{canvas}"
    offset = (canvas - 8) // 2
    target = assets.resolve() / f"tree-expander-{name}{suffix}{size_suffix}.svg"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{canvas}" height="{canvas}" viewBox="0 0 {canvas} {canvas}"'
        ' shape-rendering="crispEdges">\n'
        f'  <g transform="translate({offset} {offset})">\n'
        '  <path fill="#808080" fill-rule="evenodd" d="M0 0h9v9H0z M1 1h7v7H1z"/>\n'
        f'  <rect x="1" y="1" width="7" height="7" fill="{background}"/>\n'
        f'  <path fill="{ink}" d="{glyph}"/>\n'
        '  </g>\n</svg>\n'
    )
    return target


def win95_gtk4_tree_css(assets):
    """Style GTK 4 tree rows and keep the selection fill on the label."""
    view = ":not(columnview) > listview.view:not(.navigation-sidebar)"
    branch = f"{view} > row > treeexpander"
    selected = f"{view} > row:selected > treeexpander"
    horizontal_dots = "repeating-linear-gradient(to right, @border_shade 0 1px, transparent 1px 2px)"
    vertical_dots = "repeating-linear-gradient(to bottom, @border_shade 0 1px, transparent 1px 2px)"
    rules = [f"""
{view} {{
  padding: 1px;
  background-color: #ffffff;
}}
popover listview.view:not(.navigation-sidebar) {{ padding: 0; }}
{view} > row {{
  min-height: 16px;
  padding: 0;
  border: none;
}}
{view} > row:selected:not(:focus-visible) {{ outline-width: 0; }}
{branch} {{ border-spacing: 0; }}
{branch} > label {{ padding: 0 2px; }}
{selected} {{ background-color: #ffffff; }}
{selected} > label {{
  color: @selected_fg_color;
  background-color: @selected_bg_color;
}}
{view}:not(:focus-within) > row:selected > treeexpander > label {{
  color: @text_color;
  background-color: @bg_color;
}}
{branch} > indent,
{branch} > expander {{
  min-width: 19px;
  min-height: 0;
  margin: 0;
  padding: 0;
  border: none;
  background-color: transparent;
  -gtk-icon-size: 0;
}}
{branch} > expander,
{branch} > expander:checked,
{branch} > expander:disabled {{
  background-size: 9px 9px, 3px 1px;
  background-position: center calc(50% + 0.5px), 15px calc(50% + 0.5px);
  background-repeat: no-repeat;
}}
{branch} > expander:dir(rtl) {{
  background-position: center calc(50% + 0.5px), 1px calc(50% + 0.5px);
}}
/* The last indent stands in for the icon on a leaf. Draw its local elbow.
   GTK does not expose the sibling relationships for the other indent nodes. */
{branch} > indent:not(:first-child):nth-last-child(2) {{
  background-image: {horizontal_dots}, {vertical_dots};
  background-size: 9px 1px, 1px calc(50% + 1px);
  background-position: 9px calc(50% + 0.5px), center top;
  background-repeat: no-repeat;
}}
{branch} > indent:not(:first-child):nth-last-child(2):dir(rtl) {{
  background-position: 1px calc(50% + 0.5px), center top;
}}
"""]
    for expanded in (False, True):
        for disabled in (False, True):
            artwork = classic_tree_expander(assets, expanded=expanded, disabled=disabled)
            state = (":checked" if expanded else "") + (":disabled" if disabled else "")
            rules.append(f"""{branch} > expander{state} {{
  background-image: url("{artwork.as_uri()}"), {horizontal_dots};
}}""")
    return "\n".join(rules) + "\n"
