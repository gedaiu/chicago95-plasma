"""Classic tree expander artwork and GTK 4 tree-view geometry."""


def paint_original_expander(context, originals, x, y, expanded):
    """The theme's own plus or minus box, a CSS pixel for each of its pixels."""
    import io
    from base64 import b64decode

    import cairo

    bitmap, _, _ = originals.whole("tree-expander", int(expanded), "0 0")
    contents = b64decode(bitmap.partition("base64,")[2].partition('"')[0])
    context.set_source_surface(cairo.ImageSurface.create_from_png(io.BytesIO(contents)), x, y)
    context.paint()


def classic_gtk3_tree(tree, text_column, *, xp_origin=False, aero=False, luna=False):
    """Use a native GTK 3 tree with Classic branch guides and caption selection. XP Classic at 96 DPI starts the
    tree three pixels further in, and a root's connector is the single pixel before its expander box. Luna and Aero
    share that origin and shade the box."""
    import cairo
    from gi.repository import Gtk

    originals = None
    if aero:
        import aero_originals as originals
    elif luna:
        import chicago95lunaoriginals as originals
    xp_origin = xp_origin or luna

    class Caption(Gtk.CellRendererText):
        def do_render(self, cr, widget, row, cell, flags):
            if xp_origin or aero:
                inset = 3 + (luna or aero)
                cell.x += 0 if widget.get_direction() == Gtk.TextDirection.RTL else inset
                cell.width -= inset
            context = widget.get_style_context()
            rtl = widget.get_direction() == Gtk.TextDirection.RTL
            model = widget.get_model()
            indices = self.path.get_indices()
            leading = cell.x + cell.width if rtl else cell.x
            direction = -1 if rtl else 1
            x = leading - 10 * direction
            y = row.y + row.height // 2
            node = model.get_iter(self.path)

            def color(name):
                _, rgba = context.lookup_color(name)
                cr.set_source_rgba(rgba.red, rgba.green, rgba.blue, rgba.alpha)

            def rectangle(left, top, width, height):
                cr.rectangle(left, top, width, height)
                cr.fill()

            def dots(column, start, stop):
                for line in range(start, stop, 2):
                    cr.rectangle(column, line, 1, 1)

            cr.save()
            cr.set_antialias(cairo.ANTIALIAS_NONE)
            if flags & Gtk.CellRendererState.SELECTED:
                focused = widget.has_focus()
                width = min(cell.width, widget.create_pango_layout(self.props.text).get_pixel_size()[0] + 4)
                color("theme_selected_bg_color" if focused else "bg_color")
                if aero:
                    cr.set_source_rgb(*((0.2, 0.6, 1) if focused else (0.941,) * 3))
                rectangle(leading - width if rtl else leading, row.y, width, row.height)

            color("border_shade")
            if len(indices) > 1:
                dots(x, row.y, y)
            if model.iter_next(node) is not None:
                dots(x, y + 2, row.y + row.height)
            for depth in range(1, len(indices)):
                ancestor = model.get_iter(Gtk.TreePath.new_from_indices(indices[:depth]))
                if model.iter_next(ancestor) is not None:
                    pitch = 16 + widget.get_level_indentation()
                    dots(x - direction * (len(indices) - depth) * pitch, row.y, row.y + row.height)
            if xp_origin and len(indices) == 1:
                cr.rectangle(x - 5 * direction, y, 1, 1)
            else:
                for column in range(x, leading, 2 * direction):
                    cr.rectangle(column, y, 1, 1)
            cr.fill()

            if model.iter_has_child(node) and originals and widget.get_scale_factor() == 1:
                paint_original_expander(cr, originals, x - 4, y - 4, widget.row_expanded(self.path))
            elif model.iter_has_child(node):
                if luna:
                    cr.set_source_rgb(0.471, 0.596, 0.710)
                if aero:
                    cr.set_source_rgb(0.569, 0.569, 0.569)
                rectangle(x - 4, y - 4, 9, 9)
                if aero:
                    glaze = cairo.LinearGradient(0, y - 3, 0, y + 4)
                    for stop, level in ((0.2, 0.98), (0.6, 0.93), (0.9, 0.89)):
                        glaze.add_color_stop_rgb(stop, level, level, level)
                    cr.set_source(glaze)
                elif luna:
                    shading = cairo.LinearGradient(x - 3, y - 3, x + 4, y + 4)
                    for stop, *ink in ((0, 1, 1, 1), (0.45, 0.969, 0.969, 0.961), (1, 0.761, 0.714, 0.635)):
                        shading.add_color_stop_rgb(stop, *ink)
                    cr.set_source(shading)
                else:
                    color("theme_base_color")
                rectangle(x - 3, y - 3, 7, 7)
                if aero:
                    cr.set_source_rgb(0.294, 0.388, 0.655)
                else:
                    color("theme_fg_color")
                rectangle(x - 2, y, 5, 1)
                if not widget.row_expanded(self.path):
                    rectangle(x, y - 2, 1, 5)
            cr.restore()
            Gtk.CellRendererText.do_render(self, cr, widget, row, cell, flags)

    tree.get_style_context().add_class("chicago95-caption-tree")
    tree.set_enable_tree_lines(False)
    tree.set_level_indentation(3)
    renderer = Caption(xpad=2, ypad=1, xalign=0, yalign=0)
    renderer.set_fixed_size(-1, 16)
    column = Gtk.TreeViewColumn("", renderer)

    def bind(_column, cell, model, item, _data):
        cell.path = model.get_path(item)
        cell.props.text = model.get_value(item, text_column)

    column.set_cell_data_func(renderer, bind)
    tree.append_column(column)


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
        "  </g>\n</svg>\n"
    )
    return target


def win95_gtk4_tree_css(assets, *, dpi=96):
    """Style GTK 4 tree rows and keep the selection fill on the label."""
    view = ":not(columnview) > listview.view:not(.navigation-sidebar)"
    branch = f"{view} > row > treeexpander"
    selected = f"{view} > row:selected > treeexpander"
    horizontal_dots = "repeating-linear-gradient(to right, @border_shade 0 1px, transparent 1px 2px)"
    vertical_dots = "repeating-linear-gradient(to bottom, @border_shade 0 1px, transparent 1px 2px)"
    rules = [
        f"""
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
"""
    ]
    for expanded in (False, True):
        for disabled in (False, True):
            artwork = classic_tree_expander(assets, expanded=expanded, disabled=disabled)
            state = (":checked" if expanded else "") + (":disabled" if disabled else "")
            image = (
                f'--device-mark: url("{artwork.as_uri()}");'
                if dpi == 120
                else f'background-image: url("{artwork.as_uri()}"), {horizontal_dots};'
            )
            rules.append(f"{branch} > expander{state} {{\n  {image}\n}}")
    return "\n".join(rules) + "\n"


def xp_classic_gtk4_view_margin_css():
    """Start a 120 DPI tree three device pixels further in and a table's first column two, as XP Classic does."""
    branch = ":not(columnview) > listview.view:not(.navigation-sidebar) > row > treeexpander"
    return f"""
{branch} > expander,
{branch} > expander:checked,
{branch} > expander:disabled {{
  background-image: var(--device-mark), linear-gradient(@border_shade, @border_shade);
  background-size: 7.2px 7.2px, 0.8px 0.8px;
  background-position: 6.4px 4.8px, 5.6px 8px;
}}
{branch} > indent:not(:first-child):nth-last-child(2) {{
  /* The elbow ends past the indent: the box grows over the label's padding without moving it. */
  margin-right: -3px;
  padding-right: 3px;
  background-position: 9.6px 8px, 9.6px 0;
}}
{branch} > label {{
  transform: translate(2px, -0.4px);
}}
columnview > listview > row > cell:first-child > label {{
  transform: translate(1.2px, -0.8px);
}}
"""


def xp_classic_gtk4_view_origin_css(look, dpi):
    """XP Classic at 96 DPI starts a tree three pixels further in and a table's first column two; a root's
    connector is the single pixel before its expander box."""
    if dpi == 120 or look != "2001":
        return ""
    view = ":not(columnview) > listview.view:not(.navigation-sidebar)"
    root = f"{view} > row > treeexpander > expander:first-child"
    return f"""
{view} {{ padding-left: 4px; }}
{view}:dir(rtl) {{ padding-left: 1px; padding-right: 4px; }}
{root},
{root}:checked,
{root}:disabled {{
  background-size: 9px 9px, 1px 1px;
  background-position: center calc(50% + 0.5px), 4px calc(50% + 0.5px);
}}
{root}:dir(rtl) {{ background-position: center calc(50% + 0.5px), 14px calc(50% + 0.5px); }}
columnview > listview > row > cell:first-child {{ padding-left: 6px; }}
columnview > listview > row > cell:first-child:dir(rtl) {{ padding-left: 4px; padding-right: 6px; }}
"""
