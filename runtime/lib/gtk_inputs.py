"""Classic indicator artwork and native GTK input styling."""

from pathlib import Path

if __package__:
    from .classic_input_geometry import classic_password_character, triangle_path
    from .classic_theme import DEFAULT_BEVEL
    from .gtk_geometry import css_pixels, gtk3_artwork_extent, gtk3_backing_half_pixel, gtk3_device_bevel
    from .gtk_notebooks import classic_top_tab_face
    from .gtk_scrollbars import classic_scrollbar_checker_120, classic_scrollbar_glyph
    from .gtk_tree import classic_tree_expander
else:
    from classic_input_geometry import classic_password_character, triangle_path
    from classic_theme import DEFAULT_BEVEL
    from gtk_geometry import css_pixels, gtk3_artwork_extent, gtk3_backing_half_pixel, gtk3_device_bevel
    from gtk_notebooks import classic_top_tab_face
    from gtk_scrollbars import classic_scrollbar_checker_120, classic_scrollbar_glyph
    from gtk_tree import classic_tree_expander


CLASSIC_SUNKEN_EDGES = (
    "inset 2px 0 @border_dark, inset 0 2px @border_dark, "
    "inset -2px 0 @border_light, inset 0 -2px @border_light, "
    "inset 1px 0 @border_shade, inset 0 1px @border_shade, "
    "inset -1px 0 @border_bright, inset 0 -1px @border_bright"
)
# (leading, trailing) colours of a sunken field's rings, from the outside in.
CLASSIC_SUNKEN_RINGS = (("@border_shade", "@border_bright"), ("@border_dark", "@border_light"))
ENTRY_120 = ":not(spinbutton) > entry:not(.flat)"
# The states whose own rules would otherwise clear the field's background image.
ENTRIES_120 = f"{ENTRY_120}, {ENTRY_120}.chicago95-read-only:not(:disabled), {ENTRY_120}:disabled:disabled"
# Logical pixels past the four-pixel device grid at which each edge of a field lies where its native size is whole
# device pixels: the dialog sizes of the control gallery, laid out from a client on the grid.
CLASSIC_GTK3_FIELD_PHASES_120 = {
    ENTRIES_120: {"top": 0, "bottom": 3, "left": 0, "right": 0},
    "combobox > box > button.combo": {"top": 3, "bottom": 2, "left": 2, "right": 2},
    "box.chicago95-stacked-spin": {"top": 2, "bottom": 2, "left": 0, "right": 3},
    ":not(scrolledwindow) > textview.view": {"top": 3, "bottom": 2, "left": 3, "right": 0},
    "list.view": {"top": 0, "bottom": 2, "left": 2, "right": 0},
}
TOGGLE_CHECKER_SHAPE = '<path d="M1 0h1v1H1z M0 1h1v1H0z" fill="#fff" shape-rendering="crispEdges"/>'


def bind_read_only_entry(entry):
    """Expose a GTK entry's editability to the theme without affecting sensitivity."""

    def sync(widget, _property=None):
        read_only = not widget.get_editable()
        if hasattr(widget, "add_css_class"):
            change_class = widget.add_css_class if read_only else widget.remove_css_class
        else:
            context = widget.get_style_context()
            change_class = context.add_class if read_only else context.remove_class
        change_class("chicago95-read-only")

    entry.connect("notify::editable", sync)
    sync(entry)


def stacked_spin_button(spin):
    """Wrap a GTK spin editor with independent up and down buttons on its trailing edge."""
    from gi.repository import Gtk

    field = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
    buttons = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, homogeneous=True)
    modern = hasattr(field, "append")
    if modern:
        field.add_css_class("chicago95-stacked-spin")
        spin.set_hexpand(True)
        field.append(spin)
        field.append(buttons)
    else:
        field.get_style_context().add_class("chicago95-stacked-spin")
        field.pack_start(spin, True, True, 0)
        field.pack_start(buttons, False, False, 0)

    def step(_button, direction):
        spin.update()
        spin.spin(direction, spin.get_adjustment().get_step_increment())

    for style, name, direction in (
        ("up", "Increase", Gtk.SpinType.STEP_FORWARD),
        ("down", "Decrease", Gtk.SpinType.STEP_BACKWARD),
    ):
        button = Gtk.Button(focus_on_click=False)
        if modern:
            button.add_css_class(style)
            button.update_property([Gtk.AccessibleProperty.LABEL], [name])
            buttons.append(button)
        else:
            button.get_style_context().add_class(style)
            button.get_accessible().set_name(name)
            buttons.pack_start(button, True, True, 0)
        button.connect("clicked", step, direction)
    return field


def compiled_gtk_css(sheet):
    return (Path(__file__).resolve().parents[1] / "config/gtk/css" / f"{sheet}.css").read_text()


def classic_push_buttons(gtk, dpi):
    suffix = "-120" if dpi == 120 else ""
    return compiled_gtk_css(f"buttons-gtk{gtk}{suffix}")


def navigation_insets(look, dpi):
    """(a captioned toolbar button's trailing padding, a status pane's text inset): Windows 95 pads the button
    two pixels less and the text a pixel more than its successors do at 96 DPI."""
    return (4, 3) if look == "1995" or dpi == 120 else (6, 2)


def progress_trailing_inset(look, dpi):
    """Pixels a full bar's last block stops before the trough's inner edge: XP fills one further at 96 DPI."""
    return 2 if look == "2001" and dpi != 120 else 3


def nt_group_title_css(group, look, dpi, *, gtk3):
    """Where Windows 2000 and XP set a group box's title at 96 DPI: 2000 two pixels further in than 95 and 98,
    XP a row lower."""
    if dpi == 120 or look not in ("2000", "2001"):
        return ""
    if look == "2001":
        return f"{group} > label {{ margin-top: 1px; margin-bottom: -1px; }}\n"
    if not gtk3:
        return f"{group} > label {{ margin-left: 6px; }}\n"
    # GTK 3 cuts the frame's gap where the label is allocated: the frame's own padding moves both.
    return (
        f"{group} {{ padding: 0 0 0 9px; }}\n{group}:dir(rtl) {{ padding: 0 9px 0 0; }}\n"
        f"{group} > border:not(.flat) {{ margin: -1px 0 0 -9px; }}\n"
        f"{group}:dir(rtl) > border:not(.flat) {{ margin: -1px -9px 0 0; }}\n"
    )


def xp_field_font_css(look, dpi):
    """XP links its 8-point Tahoma strike into a field: the 96 DPI strike has its five-pixel password bullet."""
    if dpi == 120 or look != "2001":
        return ""
    return 'entry { font-family: "Chicago95 Windows XP Tahoma 96 DPI", Tahoma; }\n'


def nt_menu_title_css(item, look, dpi):
    """Windows 2000 and XP draw a menu bar title in Tahoma on GDI's whole-pixel advances: the 96 DPI strike has them."""
    if dpi == 120 or look not in ("2000", "2001"):
        return ""
    return f'{item} {{ font-family: "Chicago95 Windows XP Tahoma 96 DPI", "Chicago95 Windows 2000 Tahoma", Tahoma; }}\n'


def nt_caption_title_css(look, dpi):
    """Windows 2000 and XP set a caption in bold Tahoma as GDI grid-fits it: the 96 DPI strike has those glyphs."""
    if dpi == 120 or look not in ("2000", "2001"):
        return ""
    return (
        "headerbar.titlebar .title, .titlebar.default-decoration .title "
        '{ font-family: "Chicago95 Windows XP Tahoma 96 DPI", "Chicago95 Windows 2000 Tahoma", Tahoma; }\n'
    )


def classic_gtk3_controls_css(assets, *, dpi=96, colours=DEFAULT_BEVEL, look="1995"):
    """Share the native classic control layouts while retaining the look palette."""
    combo_padding = 1 if dpi == 120 else 2
    toolbar_trailing, status_inset = navigation_insets(look, dpi)
    progress_trailing = progress_trailing_inset(look, dpi)
    # The stock theme frames a field with a black bitmap: the rings follow the look's palette instead.
    entry_frame = (
        ""
        if dpi == 120
        else f":not(spinbutton) > entry {{ padding: 2px 5px 6px 3px; border: none; border-image: none;"
        f" box-shadow: {CLASSIC_SUNKEN_EDGES}; }}"
    )
    toggle_fill = classic_toggle_fill_asset(assets)
    group = ":not(statusbar) > frame:not(.view):not(.border-inset):not(.border-outset):not(.border-ridge)"
    status_frame = group.replace(":not(statusbar)", "statusbar")
    text_view = ":not(scrolledwindow) > textview.view"
    arrow = "combobox > box > button > box > arrow"
    rules = [
        f"""headerbar.chicago95-caption .title {{
  padding: 0;
  font-size: 11px;
  font-weight: bold;
}}
button.text-button.toggle:checked:not(.flat):not(:disabled) {{
{classic_toggle_button_fill(assets, toggle_fill, dpi)}
}}
entry {{
  /* The mask is the look's native character, rather than a scaled icon. */
  -GtkEntry-invisible-char: {ord(classic_password_character(look, gtk=True))};
  min-height: 12px;
  padding: 0 3px 4px 1px;
}}
{entry_frame}
entry:disabled:disabled,
spinbutton:not(.vertical):disabled,
spinbutton:not(.vertical):disabled > entry:disabled {{
  color: @disabled_font;
  text-shadow: none;
}}
combobox:disabled cellview:disabled {{
  color: inherit;
  text-shadow: none;
}}
combobox > box > button.combo {{
  min-height: 17px;
  padding: {combo_padding}px 2px;
}}
combobox > box > button.combo, {text_view}, list.view {{
  box-shadow: {CLASSIC_SUNKEN_EDGES};
}}
/* A list used as a data view has a sunken white well. */
list.view {{ padding: 2px; background-color: @theme_base_color; }}
list.view > row label {{ padding-left: 2px; }}
scrolledwindow.frame {{
  border: 0;
  padding: 2px;
  box-shadow: {CLASSIC_SUNKEN_EDGES};
}}
treeview.view:not(:selected) {{
  background-color: @theme_base_color;
}}
treeview.view {{
  -GtkTreeView-expander-size: 14;
  -GtkTreeView-horizontal-separator: 4;
  -GtkTreeView-vertical-separator: 0;
  -GtkTreeView-tree-line-pattern: "\\1 \\1 ";
}}
treeview.view:selected {{
  border-left-color: @border_shade;
}}
treeview.view:selected:not(:focus) {{
  background-color: @bg_color;
  color: @theme_fg_color;
}}
treeview.view header button {{
  min-height: 15px;
  padding: 0 1px 2px;
  border: none;
  border-image: none;
  border-radius: 0;
  font-weight: normal;
}}
treeview.view header button:not(:active):not(:checked) {{
  background: @bg_color;
  box-shadow:
    inset 2px 0 @border_light, inset 0 2px @border_light,
    inset -2px 0 @border_shade, inset 0 -2px @border_shade,
    inset 1px 0 @border_bright, inset 0 1px @border_bright,
    inset -1px 0 @border_dark, inset 0 -1px @border_dark;
}}
treeview.view header button.filler:not(:active):not(:checked) {{
  box-shadow:
    inset 2px 0 @border_light, inset 0 2px @border_light,
    inset 0 -2px @border_shade, inset 1px 0 @border_bright,
    inset 0 1px @border_bright, inset 0 -1px @border_dark;
}}
treeview.view header button.filler:dir(rtl):not(:active):not(:checked) {{
  box-shadow:
    inset -2px 0 @border_light, inset 0 2px @border_light,
    inset 0 -2px @border_shade, inset -1px 0 @border_bright,
    inset 0 1px @border_bright, inset 0 -1px @border_dark;
}}
spinbutton:not(.vertical) {{ box-shadow: {CLASSIC_SUNKEN_EDGES}; }}
spinbutton:not(.vertical) entry {{ padding: 0 2px 4px 1px; }}
{arrow} {{ min-height: 17px; background-size: 16px 17px; }}
menubar > menuitem {{ min-height: 18px; }}
toolbar.horizontal:not(.osd) {{
  padding: 0;
  border: none;
  box-shadow: none;
}}
toolbar.horizontal > toolbutton {{ -GtkToolButton-icon-spacing: 4; }}
toolbar.horizontal > toolbutton > button.flat {{
  min-width: 0;
  min-height: 0;
  margin: 0;
  padding: 0 {toolbar_trailing}px 0 5px;
  border: none;
  background-color: transparent;
  background-image: none;
  box-shadow: none;
}}
toolbar.horizontal > toolbutton > button.flat > box.vertical > label {{ padding: 0; }}
toolbar.horizontal > toolbutton > button.flat:hover:not(:disabled) {{
  box-shadow: inset 1px 0 @border_bright, inset 0 1px @border_bright,
              inset -1px 0 @border_shade, inset 0 -1px @border_shade;
}}
toolbar.horizontal > toolbutton > button.flat:active,
toolbar.horizontal > toolbutton > button.flat:checked {{
  box-shadow: inset 1px 0 @border_shade, inset 0 1px @border_shade,
              inset -1px 0 @border_bright, inset 0 -1px @border_bright;
}}
/* Offset GtkStatusbar's built-in widget margins to keep the pane flush. */
statusbar {{ margin: -4px -10px -6px; padding: 0; }}
{status_frame} {{
  min-height: 18px;
  margin: 0;
  padding: 0;
  box-shadow:
    inset 1px 0 @border_shade, inset 0 1px @border_shade,
    inset -1px 0 @border_bright, inset 0 -1px @border_bright;
}}
statusbar > frame > box {{ margin: -4px; padding: 0 {status_inset}px; }}
statusbar > frame > box > label {{ margin: 0; padding: 0; }}
progressbar.horizontal > trough {{ padding-right: {progress_trailing}px; }}
progressbar.horizontal:dir(rtl) > trough {{ padding-left: {progress_trailing}px; padding-right: 2px; }}
{text_view} {{ padding: 3px; }}
{text_view} {{ background-color: #ffffff; }}
{text_view}:disabled {{ background-color: @bg_color; }}
{text_view} > text {{ background-color: transparent; }}
{group} {{
  padding: 0 0 0 7px;
  box-shadow: none;
}}
{group}:dir(rtl) {{ padding: 0 7px 0 0; }}
{group} > border:not(.flat) {{
  margin: -1px 0 0 -7px;
  box-shadow:
    inset 2px 0 @border_bright, inset 0 2px @border_bright,
    inset -2px 0 @border_shade, inset 0 -2px @border_shade,
    inset 1px 0 @border_shade, inset 0 1px @border_shade,
    inset -1px 0 @border_bright, inset 0 -1px @border_bright;
}}
{group}:dir(rtl) > border:not(.flat) {{ margin: -1px -7px 0 0; }}
{group} > label {{ margin: 0; padding: 0 2px; }}
"""
        + nt_group_title_css(group, look, dpi, gtk3=True)
        + nt_menu_title_css("menubar > menuitem", look, dpi)
        + xp_field_font_css(look, dpi)
    ]
    if dpi == 120:
        entry = ENTRY_120
        if look in ("1995", "1998"):
            entry += ":not(.chicago95-read-only)"
            left, right = 0, 4
        else:
            left, right = 2, 2
        # Redistribute the existing inset; do not increase the minimum
        # height or move the real entry allocation.
        rules.append(f"""
{entry}:dir(ltr) {{ padding-left: {left}px; padding-right: {right}px; }}
{entry}:dir(rtl) {{ padding-left: {right}px; padding-right: {left}px; }}
""")
    normal, disabled = classic_combo_arrow_assets(assets, colours, gtk3_120=dpi == 120)
    disabled_arrow = arrow.replace("combobox", "combobox:disabled") + ":disabled"
    if dpi == 96:
        # The artwork has a 17-pixel bevel. Stretching it into GTK 3's
        # square arrow slot blends the embossed glyph and both rim lines.
        rules.append(f"{disabled_arrow} {{ min-height: 17px; background-size: 16px 17px; }}\n")
    rules.extend(
        (
            f'{arrow} {{ background-image: url("{normal.as_uri()}"); }}\n',
            f'{disabled_arrow} {{ margin: 0; background-image: url("{disabled.as_uri()}"); }}\n',
            win95_gtk3_spin_steppers(assets, dpi=dpi),
            classic_gtk3_scrollbar_css(assets, toggle_fill, dpi=dpi),
            classic_gtk3_notebook_css(assets, colours, dpi=dpi),
        )
    )
    for expanded in (False, True):
        state = ":checked" if expanded else ":not(:checked)"
        node = "treeview.view.expander" + state
        for disabled in (False, True):
            selector = node + (":disabled" if disabled else ":not(:disabled)")
            image = classic_tree_expander(assets, expanded=expanded, disabled=disabled, canvas=14)
            rules.append(f'{selector} {{ -gtk-icon-source: url("{image.as_uri()}"); }}\n')
    if dpi == 120:
        for field, phases in CLASSIC_GTK3_FIELD_PHASES_120.items():
            bevel = gtk3_device_bevel(CLASSIC_SUNKEN_RINGS, phases)
            rules.append(f"{field} {{\n  box-shadow: none;\n  background-image: {bevel};\n}}\n")
        rules.append(f"""
{ENTRIES_120} {{
  border-image: none;
  border-color: transparent;
  background-origin: border-box;
  background-clip: border-box;
}}
""")
    rules.append("""
treeview.view.chicago95-caption-tree:selected {
  background-color: @theme_base_color;
}
treeview.view.chicago95-caption-tree.expander:checked,
treeview.view.chicago95-caption-tree.expander:not(:checked) {
  -gtk-icon-source: none;
}
""")
    return "".join(rules)


def classic_toggle_fill_asset(assets):
    """Write the white checks over a transparent tile so either toolkit can set the face color."""
    assets.mkdir(parents=True, exist_ok=True)
    path = assets.resolve() / "toggle-fill.svg"
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="2" height="2">{TOGGLE_CHECKER_SHAPE}</svg>\n')
    return path


def classic_toggle_button_fill(assets, tile, dpi):
    """Keep the repeat period integral on both grids at 125% scale."""
    period, position = 2, "left top"
    if dpi == 120:
        # Five 2-pixel repeats span eight logical pixels. The double-density
        # source lets texture filtering preserve the checks at 125%.
        tile = assets.resolve() / "button-toggle-120.svg"
        tile.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 10 10">'
            '<defs><pattern id="checks" width="2" height="2" patternUnits="userSpaceOnUse">'
            f"{TOGGLE_CHECKER_SHAPE}"
            '</pattern></defs><rect width="10" height="10" fill="url(#checks)"/></svg>\n'
        )
        period, position = 8, "1px 1px"
    return (
        f'  background-image: url("{tile.as_uri()}");\n'
        f"  background-size: {period}px {period}px;\n"
        f"  background-position: {position};\n"
        "  background-repeat: repeat;"
    )


def classic_gtk3_notebook_css(assets, colours, *, dpi=96):
    """Give a top-aligned notebook the Classic selected overlap and pane bevel."""
    face = classic_top_tab_face(assets, colours)
    tab = "notebook > header.top > tabs > tab"
    padding = "0 3px 1px" if dpi == 120 else "1px 4px 2px"
    selected_padding = "0 5px 3px" if dpi == 120 else "1px 6px 5px"
    return f"""notebook > header.top, notebook.frame > header.top {{ margin: 0 2px; }}
{tab}, {tab}:checked {{
  border-width: 2px 2px 0;
  border-image: url("{face.as_uri()}");
  border-image-slice: 2 2 1 2;
}}
{tab} {{ margin: 2px 0 0; padding: {padding}; }}
{tab}:checked {{
  margin: 0 -2px -2px;
  padding: {selected_padding};
  border-bottom-width: 1px;
  background-clip: border-box;
}}
/* The first selected tab meets the pane's left bevel on the overlap row. */
notebook > header.top > tabs:only-child > tab:first-child:checked:dir(ltr) {{
  background-image: linear-gradient(to right, @border_bright 1px, @border_light 1px);
  background-position: left bottom;
  background-size: 2px 1px;
  background-repeat: no-repeat;
  background-origin: border-box;
}}
notebook.frame > header.top + stack:not(:only-child) {{
  border: none;
  padding: 4px;
  box-shadow:
    inset 2px 0 @border_light, inset 0 2px @border_light,
    inset -2px 0 @border_shade, inset 0 -2px @border_shade,
    inset 1px 0 @border_bright, inset 0 1px @border_bright,
    inset -1px 0 @border_dark, inset 0 -1px @border_dark;
}}
"""


def classic_gtk3_scrollbar_css(assets, checker, *, dpi=96):
    """Style the native GTK 3 range, and leave its steppers interactive."""
    tile = "8px" if dpi == 120 else "2px"
    if dpi == 120:
        checker = classic_scrollbar_checker_120(assets, gtk3=True)
    horizontal_thickness = 19 if dpi == 120 else 18
    rules = [
        f"""scrollbar > contents > trough {{
  background-color: @bg_color;
  background-image: url("{checker.as_uri()}");
  background-size: {tile} {tile};
  background-position: left top;
  background-repeat: repeat;
}}
scrollbar > contents > trough > slider,
scrollbar > contents > button.up,
scrollbar > contents > button.down {{
  border: none;
  border-image: none;
  border-radius: 0;
  background-color: @scrollbar_bg_color;
  box-shadow:
    inset 2px 0 @border_bright, inset 0 2px @border_bright,
    inset -2px 0 @border_shade, inset 0 -2px @border_shade,
    inset 1px 0 @border_light, inset 0 1px @border_light,
    inset -1px 0 @border_dark, inset 0 -1px @border_dark;
}}
scrollbar > contents > trough > slider {{
  min-width: 12px;
  min-height: 12px;
  background-image: none;
}}
scrollbar > contents > trough > slider:disabled {{
  background: transparent;
  box-shadow: none;
}}
scrollbar.horizontal > contents > trough > slider {{ min-height: 16px; }}
scrollbar.vertical > contents > trough > slider {{ min-width: 16px; }}
/* Standalone scrollbars use the control thickness. Scrolled windows retain the system metric. */
scrollbar.horizontal:not(.bottom):not(.top) > contents > trough > slider {{ min-height: {horizontal_thickness}px; }}
scrollbar.vertical:not(.left):not(.right) > contents > trough > slider {{ min-width: 18px; }}
scrollbar > contents > button.up:active,
scrollbar > contents > button.down:active {{
  background-position: calc(50% + 1px) calc(50% + 1px);
  box-shadow: inset 1px 0 @border_shade, inset 0 1px @border_shade,
              inset -1px 0 @border_shade, inset 0 -1px @border_shade;
}}
"""
    ]
    if dpi == 120:
        # GTK3's vertical track starts on a different integer backing row.
        # Shift the repeating pattern, without moving the actual widget.
        rules.append("scrollbar.vertical > contents > trough { background-position: 0px 0.5px; }\n")
        disabled_tile = classic_scrollbar_checker_120(assets, gtk3=True, disabled=True)
        # Without a slider the full horizontal track is painted. Use a
        # backing-sized tile with the corresponding phase for that state.
        rules.append(f"""scrollbar.horizontal:disabled > contents > trough {{
  background-image: url("{disabled_tile.as_uri()}");
  background-position: 0.5px 0px;
}}
""")

    for axis, directions, standard_size in (
        ("horizontal", ("left", "right"), "16px 8px"),
        ("vertical", ("up", "down"), "8px 16px"),
    ):
        size = standard_size
        if dpi == 120:
            size = "16px 19px" if axis == "horizontal" else "19px 16px"
        for stepper, direction in zip(("up", "down"), directions, strict=True):
            button = f"scrollbar.{axis} > contents > button.{stepper}"
            glyph = classic_scrollbar_glyph(assets, direction, disabled=False, dpi=dpi, gtk3=True)
            disabled = classic_scrollbar_glyph(assets, direction, disabled=True, dpi=dpi, gtk3=True)
            rules.append(f"""{button} {{ background-size: {size}; }}
{button}, {button}:active {{ background-image: url("{glyph.as_uri()}"); }}
{button}:disabled {{ background-image: url("{disabled.as_uri()}"); }}
""")
    return "".join(rules)


def win95_gtk3_spin_steppers(assets, *, dpi=96):
    """Draw Win95 stepper arrows inside GTK 3's horizontal action panels."""
    rules = [
        """spinbutton:not(.vertical) button {
  /* GtkSpinButton paints its built-in icon directly on the button node. */
  -gtk-icon-transform: scale(0.001);
}
"""
    ]
    for direction, glyph in (("up", "M7 6h1v1h1v1H6V7h1z"), ("down", "M6 7h3v1H8v1H7V8H6z")):
        for disabled, ink in ((False, "#000000"), (True, "#808080")):
            state = ":disabled" if disabled else ""
            path = (assets / f"spin-{direction}{'-disabled' if disabled else ''}.svg").resolve()
            highlight = f'<path d="{glyph}" fill="#ffffff" transform="translate(1 1)"/>' if disabled else ""
            path.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" '
                'shape-rendering="crispEdges">'
                '<path d="M0 0h16v16H0z" fill="#c0c0c0"/>'
                '<path d="M0 0h15v1H1v14H0z" fill="#dfdfdf"/>'
                '<path d="M1 1h13v1H2v12H1z" fill="#ffffff"/>'
                '<path d="M14 1h1v14H1v-1h13z" fill="#808080"/>'
                '<path d="M15 0h1v16H0v-1h15z" fill="#000000"/>'
                f'{highlight}<path d="{glyph}" fill="{ink}"/></svg>\n'
            )
            rules.append(
                f'spinbutton:not(.vertical){state} button.{direction} {{ background-image: url("{path.as_uri()}"); }}\n'
            )
    return "".join(rules) + classic_stacked_spin_css(assets, dpi=dpi, gtk3=True)


def classic_stacked_spin_css(assets, *, dpi=96, gtk3=False):
    widget = "box.chicago95-stacked-spin"
    stepper = f"{widget} > box > button"
    rules = [
        f"""
{widget} {{
  padding: 2px;
  background-color: @theme_base_color;
  box-shadow: {CLASSIC_SUNKEN_EDGES};
}}
{widget}:disabled {{ background-color: @bg_color; }}
{widget} > spinbutton:not(.vertical) {{
  min-width: 0; min-height: 0; padding: 0; border: 0;
  background: none; box-shadow: none;
}}
{widget} > spinbutton:not(.vertical) > button:not(.toggle) {{
  min-width: 0; min-height: 0; padding: 0; margin: 0; border: 0;
  background: none; box-shadow: none; -gtk-icon-source: none;
}}
{stepper}, {stepper}:disabled {{
  min-width: 15px; min-height: 10px;
  padding: 0; margin: 0; border: 0; border-radius: 0;
  background-color: @bg_color;
  background-repeat: no-repeat;
  background-size: 4px 4px;
  background-position: calc(50% - 0.5px) calc(50% + 1px);
  box-shadow: inset 2px 0 @border_bright, inset 0 2px @border_bright,
              inset -2px 0 @border_shade, inset 0 -2px @border_shade,
              inset 1px 0 @border_light, inset 0 1px @border_light,
              inset -1px 0 @border_dark, inset 0 -1px @border_dark;
}}
{stepper}:active:not(:disabled) {{
  box-shadow: inset 0 0 0 1px @border_shade;
  background-position: calc(50% + 0.5px) calc(50% + 2px);
}}
"""
    ]
    for direction, original_glyph in (("up", "M1 0h1v1h1v1H0V1h1z"), ("down", "M0 0h3v1H2v1H1V1H0z")):
        glyph = original_glyph
        iw = ih = 4
        vw = vh = 4
        placement = ""
        suffix = ""
        if dpi == 120:
            glyph = triangle_path(5, upward=direction == "up")
            suffix = "-gtk3-120" if gtk3 else "-gtk4-120"
            if gtk3:
                width, iw, vw = gtk3_artwork_extent(6, dpi)
                height, ih, vh = gtk3_artwork_extent(4, dpi)
                placement = (
                    f" background-size: {width:g}px {height:g}px; background-position: center calc(50% + 0.8px);"
                )
            else:
                iw, ih, vw, vh = 6, 4, 6, 4
        for disabled, ink in ((False, "#000000"), (True, "#808080")):
            state = ":disabled" if disabled else ":not(:disabled)"
            path = (assets / f"stacked-spin-{direction}{'-disabled' if disabled else ''}{suffix}.svg").resolve()
            highlight = f'<path d="{glyph}" fill="white" transform="translate(1 1)"/>' if disabled else ""
            view = f' viewBox="0 0 {vw:g} {vh:g}"' if dpi == 120 else ""
            path.write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{iw}" height="{ih}"{view}'
                ' shape-rendering="crispEdges">'
                f'{highlight}<path d="{glyph}" fill="{ink}"/></svg>\n'
            )
            image = "background-image" if gtk3 or dpi != 120 else "--device-mark"
            rules.append(f'{stepper}.{direction}{state} {{ {image}: url("{path.as_uri()}");{placement} }}\n')
    if dpi == 120 and gtk3:
        rules.append(
            f"{stepper}:active:not(:disabled) {{ background-position: calc(50% + 0.8px) calc(50% + 1.6px); }}\n"
        )
    return "".join(rules)


def classic_gtk4_combo_glyph_css(assets):
    """Name the 9x5 arrow, on the canvas its disabled emboss needs, for the compiled 120-DPI bevel."""
    glyph = triangle_path(9)
    rules = []
    for state, ink, emboss in (
        ("", "#000000", ""),
        (":disabled", "#808080", f'<path d="{glyph}" transform="translate(1 1)" fill="#ffffff"/>'),
    ):
        path = assets.resolve() / f"combo-glyph{state.replace(':', '-')}-gtk4-120.svg"
        path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="6" shape-rendering="crispEdges">'
            f'{emboss}<path d="{glyph}" fill="{ink}"/></svg>\n'
        )
        rules.append(f'dropdown{state} arrow {{ --device-mark: url("{path.as_uri()}"); }}\n')
    return "".join(rules)


def classic_combo_arrow_assets(assets, colours=DEFAULT_BEVEL, *, gtk3_120=False):
    """Write the shared raised arrow face in the active bevel colours."""
    assets.mkdir(parents=True, exist_ok=True)
    glyph = "M4 6h7v1h-1v1H9v1H8v1H7V9H6V8H5V7H4z"
    width, height = 16, 17
    iw, ih = width, height
    vw, vh = width, height
    opening = closing = mark_open = mark_close = ""
    if gtk3_120:
        # GTK3 draws a 16x17 logical button on its integer backing buffer.
        # Author its raised rims as one-device-pixel strokes instead of
        # enlarging the 96-DPI artwork. Keep the glyph centered in that face.
        width, height = 20, 21
        _, iw, vw = gtk3_artwork_extent(width, 120)
        _, ih, vh = gtk3_artwork_extent(height, 120)
        half = gtk3_backing_half_pixel(120)
        opening = f'<g transform="translate({2 * half:g} {half:g})">'
        closing = "</g>"
        glyph = triangle_path(9, 5, 7)
        mark_open, mark_close = '<g transform="translate(0 1)">', "</g>"
    paths = []
    for disabled in (False, True):
        ink = "#808080" if disabled else "#000000"
        emboss = f'<path d="{glyph}" transform="translate(1 1)" fill="white"/>' if disabled else ""
        suffix = "-gtk3-120" if gtk3_120 else ""
        state = "-disabled" if disabled else ""
        path = assets.resolve() / f"combo-arrow{state}{suffix}.svg"
        view = f' viewBox="0 0 {vw:g} {vh:g}"' if gtk3_120 else ""
        path.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{iw}" height="{ih}"{view} shape-rendering="crispEdges">'
            f'{opening}<rect width="{width}" height="{height}" fill="{colours["dark"]}"/>'
            f'<rect width="{width - 1}" height="{height - 1}" fill="{colours["light"]}"/>'
            f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" fill="{colours["shadow"]}"/>'
            f'<rect x="1" y="1" width="{width - 3}" height="{height - 3}" fill="white"/>'
            f'<rect x="2" y="2" width="{width - 4}" height="{height - 4}" fill="{colours["face"]}"/>'
            f'{mark_open}{emboss}<path d="{glyph}" fill="{ink}"/>{mark_close}{closing}</svg>\n'
        )
        paths.append(path)
    return paths


def classic_checkbox_svg(look, state, disabled=False, *, dpi=96, colours=None, gtk3_2x=False):
    """Draw the square well and tick at the look's native device dimensions."""
    if colours is None:
        colours = (
            {"face": "#d4d0c8", "dark": "#404040", "light": "#d4d0c8", "shadow": "#808080"}
            if look in ("2000", "2001")
            else DEFAULT_BEVEL
        )
    face, dark, light, shadow = (colours[role] for role in ("face", "dark", "light", "shadow"))
    # XP Classic scales the frame at 120 DPI, while 9x and 2000 keep it at 13 pixels.
    size = 16 if look == "2001" and dpi == 120 else 13
    fill = face if disabled else "white"
    pattern = ""
    if state == "mixed" and not disabled:
        # XP starts the checker on the other pixel.
        checks = "M1 0h1v1H1zM0 1h1v1H0z" if dpi == 120 or look == "2001" else "M0 0h1v1H0zM1 1h1v1H1z"
        pattern = (
            '<pattern id="mixed" width="2" height="2" patternUnits="userSpaceOnUse">'
            f'<rect width="2" height="2" fill="{face}"/>'
            f'<path d="{checks}" fill="white"/></pattern>'
        )
        fill = "url(#mixed)"
    tick = "M9 3h1v3H9v1H8v1H7v1H6v1H5V9H4V8H3V5h1v1h1v1h1V6h1V5h1V4h1z"
    mark = ""
    if state != "off":
        ink = shadow if disabled or state == "mixed" else "black"
        shift = (size - 13) // 2
        mark = f'<path d="{tick}" fill="{ink}" transform="translate({shift} {shift})"/>'
    # Like the radio artwork, reserve a whole logical canvas in GTK 3's
    # double-density backing store while retaining the native outline and tick.
    _, intrinsic, extent = gtk3_artwork_extent(size, dpi) if gtk3_2x else (size, size, size)
    # At 125%, Cairo first rasterizes the SVG on GTK3's integral 2x
    # backing grid. Align the complete square and its tick before that
    # rasterization so KWin's downsampling does not soften the rim.
    opening = closing = ""
    if gtk3_2x and dpi == 120:
        half = gtk3_backing_half_pixel(dpi)
        y = 0 if look == "2001" else -half
        opening = f'<g transform="translate({half:g} {y:g})">'
        closing = "</g>"
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{intrinsic}" height="{intrinsic}"'
        f' viewBox="0 0 {extent:g} {extent:g}" shape-rendering="crispEdges">'
        f"{opening}"
        f'{pattern}<rect width="{size}" height="{size}" fill="white"/>'
        f'<rect x="1" y="1" width="{size - 2}" height="{size - 2}" fill="{light}"/>'
        f'<path d="M0 0h{size - 1}v1H1v{size - 2}H0z" fill="{shadow}"/>'
        f'<path d="M1 1h{size - 3}v1H2v{size - 4}H1z" fill="{dark}"/>'
        f'<rect x="2" y="2" width="{size - 4}" height="{size - 4}" fill="{fill}"/>{mark}{closing}</svg>\n'
    )
    return size, svg


def classic_checkbox_css(assets, look, *, dpi=96, colours=None, gtk3=False):
    """The classic square indicator and its label use different insets."""
    assets.mkdir(parents=True, exist_ok=True)
    doubled = gtk3 and dpi == 120
    suffix = "@2x" if doubled else ""
    position = "left center" if dpi == 120 else "left 1px"
    rules = ["checkbutton > label { padding-left: 1px; }"]
    if dpi == 120 and not gtk3:
        # Centring the face leaves it half a device pixel off: whole pixels down a node on the grid.
        position = "0 1.6px" if look == "2001" else "0 2.4px"
        # The caption starts on a whole device pixel beside the face, which is narrower than its node.
        x = {"1995": "0px", "2001": "-1.6px"}.get(look, "-3.6px")
        rules.extend(
            (
                f"checkbutton:dir(ltr) > check + label {{ transform: translateX({x}); }}",
                f"checkbutton:dir(rtl) > check + label {{ transform: translateX({x.lstrip('-')}); }}",
            )
        )
    if dpi == 120 and gtk3:
        # GTK3 lays out the character and indicator on an integer backing
        # grid. Redistribute its existing label margins instead of moving
        # the checkbox or reducing its hit target.
        inset = 2 if look == "2001" else 4
        if look != "1995":
            rules.extend(
                (
                    f"checkbutton:dir(ltr) > check + label {{ margin-left: -{inset}px; margin-right: {inset}px; }}",
                    f"checkbutton:dir(rtl) > check + label {{ margin-left: {inset}px; margin-right: -{inset}px; }}",
                )
            )
    states = {
        "off": ":not(:checked):not(:indeterminate)",
        "on": ":checked:not(:indeterminate)",
        "mixed": ":indeterminate",
    }
    for insensitive in (False, True):
        sensitivity = ":disabled" if insensitive else ":not(:disabled)"
        for state, selector in states.items():
            size, svg = classic_checkbox_svg(look, state, insensitive, dpi=dpi, colours=colours, gtk3_2x=doubled)
            extent = css_pixels(size, dpi) if dpi == 120 else size
            if doubled:
                extent = gtk3_artwork_extent(size, dpi)[0]
            image = assets / f"checkbox-{state}{'-disabled' if insensitive else ''}{suffix}.svg"
            image.write_text(svg)
            rules.append(
                f'checkbutton > check{selector}{sensitivity} {{ background-image: url("{image.resolve().as_uri()}");'
                f" background-size: {extent:g}px {extent:g}px; background-repeat: no-repeat;"
                f" background-position: {position}; -gtk-icon-source: none; box-shadow: none; }}"
            )
    return "\n".join(rules) + "\n"


def classic_radio_svg(
    look, *, disabled=False, checked=False, colours=None, gtk3_2x=False, light=None, gtk3_inset=(0, 0), dpi=96
):
    """Draw the Classic radio indicator from the measured geometry. gtk3_inset is the (across, down) device pixels
    GTK 3's 2x artwork keeps clear before the indicator, so it starts on a whole device pixel of its node.
    XP has an indicator of its own at 120 DPI only: at 96 DPI it draws the one 2000 does."""
    if look == "2001" and dpi == 120:
        size = 14
        outline = "M4 0H10V1H11V2H12V3H13V4H14V10H13V11H12V12H11V13H10V14H4V13H3V12H2V11H1V10H0V4H1V3H2V2H3V1H4Z"
        shadow = (
            "M4 0H10V1H11V2H12V3H10V2H9V1H5V2H3V3H2V5H1V9H2V10H1V9H0V4H1V3H2V2H3V1H4Z"
            " M0 9H1V10H2V11H1V10H0Z M2 11H3V12H2Z"
        )
        dark = "M5 1H9V2H11V3H9V2H5V3H3V5H2V9H3V11H2V9H1V5H2V3H3V2H5Z"
        inset = "M11 3H12V5H13V9H12V11H11V9H12V5H11Z M3 11H5V12H9V11H11V12H9V13H5V12H3Z"
        dot = "M5 4H9V5H10V9H9V10H5V9H4V5H5Z"
    else:
        size = 12
        outline = "M4 0H8V1H10V2H11V4H12V8H11V10H10V11H8V12H4V11H2V10H1V8H0V4H1V2H2V1H4Z"
        shadow = "M4 0H8V1H10V2H8V1H4V2H2V4H1V8H2V10H1V8H0V4H1V2H2V1H4Z"
        dark = "M4 1H8V2H10V3H8V2H4V3H3V4H2V8H3V9H2V8H1V4H2V2H4Z"
        inset = "M9 3H10V4H11V8H10V10H8V9H9V8H10V4H9Z M2 9H4V10H2Z M4 10H8V11H4Z"
        dot = "M5 4H7V5H8V7H7V8H5V7H4V5H5Z"
    if colours is None:
        face, border = ("#c0c0c0", "#000000") if look in ("1995", "1998") else ("#d4d0c8", "#404040")
        colours = face, "#808080", border, "#ffffff", "#000000"
    face, shade, border, base, ink = colours
    inner_highlight = light or ("#dfdfdf" if look in ("1995", "1998") else face)
    rings = ((outline, face if disabled else base), (shadow, shade), (dark, border), (inset, inner_highlight))
    if look == "1995" or disabled:
        # Preserve the outer lower-right relief even when the interior is
        # disabled. Both shapes are continuous stepped bevel outlines.
        highlight = (
            "M12 3H13V4H14V10H13V11H12V12H11V11H12V9H13V5H12Z M3 12H5V13H9V12H11V13H10V14H4V13H3Z"
            if size == 14
            else "M10 2h1v2h1v4h-1v2h-1v1H8v1H4v-1H2v-1h2v1h4v-1h2V8h1V4h-1z"
        )
        rings += ((highlight, base),)
    art = (*rings, (dot, shade if disabled else ink)) if checked else rings
    shapes = "\n".join(f'  <path d="{shape}" fill="{colour}"/>' for shape, colour in art)
    if not gtk3_2x:
        return size, (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 {size:g} {size:g}">\n{shapes}\n</svg>\n'
        )
    # GTK 3 paints to a 2× integer backing buffer at 125% output scale.
    # Pad to a whole CSS pixel so Cairo draws the paths once on that grid.
    across, down = gtk3_inset
    (_, width, view_width), (_, height, view_height) = classic_radio_gtk3_extents(size, gtk3_inset)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="{-across:g} {-down:g} {view_width:g} {view_height:g}" shape-rendering="crispEdges">\n'
        f"{shapes}\n</svg>\n"
    )
    return size, svg


def classic_radio_gtk3_extents(size, inset):
    """The (CSS, intrinsic, view box) extents across and down of GTK 3's 2x radio artwork with its inset."""
    return tuple(gtk3_artwork_extent(size + clear, 120) for clear in inset)


# Device pixels from a radio node's corner to the indicator Windows draws at 120 DPI.
RADIO_INSET_120 = (1, 3)


def classic_radio_css(assets, look, *, gtk3=False, dpi=None):
    """Give the Classic radio artwork its measured size and position."""
    assets.mkdir(parents=True, exist_ok=True)
    styles = []
    # Every Classic look draws the 96 DPI indicator at the place Windows 95 does.
    win95 = look == "1995" or dpi != 120
    doubled = gtk3 and not win95
    # One device pixel in and three down at 125%: the node itself starts on a whole pixel.
    position = "1px 1px" if win95 else "0.8px 2.4px"
    # GTK 3 lays out whole logical pixels, which the 2x buffer cannot place on device pixels at 125%: the
    # artwork starts at the node's corner and keeps the same device pixels clear inside itself.
    inset = RADIO_INSET_120 if doubled and dpi == 120 else (0, 0)
    if doubled:
        position = "left top"
    for disabled, selected in ((False, False), (False, True), (True, False), (True, True)):
        state = ("-disabled" if disabled else "") + ("-checked" if selected else "")
        suffix = "@2x" if doubled else ""
        path = assets / f"radio{state}{suffix}.svg"
        size, svg = classic_radio_svg(
            look, disabled=disabled, checked=selected, gtk3_2x=doubled, gtk3_inset=inset, dpi=dpi or 96
        )
        path.write_text(svg)
        image = f'url("{path.resolve().as_uri()}")'
        selector = (":disabled" if disabled else ":not(:disabled)") + (":checked" if selected else ":not(:checked)")
        selector += ":not(:indeterminate)"
        selectors = f"checkbutton > radio{selector}, radiobutton > radio{selector}"
        placement = f" background-size: {size}px {size}px; background-position: 1px 1px;" if win95 else ""
        if gtk3:
            across, down = (size, size) if win95 else (extent[0] for extent in classic_radio_gtk3_extents(size, inset))
            placement = (
                f" background-size: {across}px {down}px; background-position: {position};"
                " background-repeat: no-repeat; background-color: transparent;"
            )
        styles.append(f"{selectors} {{ background-image: {image};{placement} -gtk-icon-source: none; }}")
    if win95:
        return (
            "radiobutton > radio, checkbutton > radio { background-repeat: no-repeat; box-shadow: none; }\n"
            + "\n".join(styles)
            + "\n"
        )
    across, down = (
        (extent[0] for extent in classic_radio_gtk3_extents(size, inset)) if gtk3 else (css_pixels(size, 120),) * 2
    )
    return (
        "checkbutton > radio, radiobutton > radio { background-color: transparent;\n"
        f"  background-size: {across:g}px {down:g}px; "
        f"  background-repeat: no-repeat; background-position: {position}; box-shadow: none; }}\n"
        + "\n".join(styles)
        + "\n"
    )


def input_css(theme, version, luna=False):
    theme = Path(theme)
    size = 17 if luna else 16
    face, border, disabled = (
        ("#ECE9D8", "#7F9DB9", "#ACA899") if luna else ("@bg_color", "@border_shade", "@border_shade")
    )

    def image(direction, insensitive=False):
        if luna:
            suffix = "-disabled" if insensitive else ""
            return f'url("{(theme / f"gtk-{version}/assets/stepper-{direction}{suffix}.svg").as_uri()}")'
        suffix = "-insense" if insensitive else ""
        return f'url("{(theme / f"gtk-3.0/scrollbar/stepper-{direction}{suffix}.png").as_uri()}")'

    # Repeated states outrank the base themes' toggle-button, entry, and disabled rules.
    buttons = "combobox button.combo, combobox button, dropdown > button.toggle"
    box_spacing = " border-spacing: 0;" if version == "4.0" else ""
    rules = [
        f"""entry.chicago95-read-only:not(:disabled) {{
  background-color: {face};
  background-image: none;
}}
/* Shared native dropdown/spin-box geometry; GTK retains its native button arrangement. */
combobox, dropdown {{ padding: 0; margin: 0; border: none; background: transparent; }}
{buttons}, spinbutton:not(.vertical) {{
  min-height: {size}px; min-width: 0; padding: 1px; margin: 0;
  border: 1px solid {border}; border-image: none; border-radius: 0;
  background-color: #FFFFFF; background-image: none; box-shadow: none; color: #000000;
  text-shadow: none; outline-width: 0;
}}
combobox button:checked, combobox button:active, dropdown > button.toggle:checked,
dropdown > button.toggle:active {{ background: #FFFFFF; border-color: {border}; box-shadow: none; }}
combobox:disabled button, dropdown:disabled > button.toggle, spinbutton:disabled {{
  background-color: {face}; background-image: none; color: {disabled}; text-shadow: none;
}}
combobox button > box, dropdown > button > box {{ margin: 0; padding: 0;{box_spacing} }}
combobox cellview, dropdown > button > box > stack > row {{
  padding: 0 2px; margin: 0; border: none; background: transparent; box-shadow: none;
  color: inherit; text-shadow: none;
}}
combobox cellview {{ padding: 0; margin-top: -1px; margin-bottom: -1px; }}
dropdown > button > box > stack > row label {{ padding: 0; margin: 0; color: inherit; text-shadow: none; }}
spinbutton:not(.vertical) entry, spinbutton:not(.vertical) > text {{
  min-height: {size}px; min-width: 0; padding: 0 2px; margin: 0;
  border: none; border-image: none; border-radius: 0; background: transparent; box-shadow: none;
  color: inherit; text-shadow: none;
}}
spinbutton:not(.vertical) button,
spinbutton:not(.vertical) button:hover,
spinbutton:not(.vertical) button:active,
spinbutton:not(.vertical) button:disabled {{
  min-width: {size}px; min-height: {size}px; padding: 0; margin: 0;
  border: none; border-image: none; border-radius: 0; box-shadow: none;
  background-color: transparent; background-repeat: no-repeat; background-position: center;
  background-size: {size}px {size}px; -gtk-icon-source: none; -gtk-icon-transform: scale(0);
  color: transparent; text-shadow: none; -gtk-icon-shadow: none;
}}
combobox arrow, combobox > box > button > box > arrow, dropdown arrow {{
  min-width: {size}px; min-height: {size}px; padding: 0; margin: 0;
  border: none; background-repeat: no-repeat; background-position: center;
  background-size: {size}px {size}px; -gtk-icon-source: none;
}}
"""
    ]
    for state, insensitive in (("", False), (":disabled", True)):
        rules.append(f"""combobox{state} arrow, combobox{state} > box > button > box > arrow{state},
dropdown{state} arrow {{ background-image: {image("down", insensitive)}; }}
spinbutton:not(.vertical){state} button.up {{ background-image: {image("up", insensitive)}; }}
spinbutton:not(.vertical){state} button.down {{ background-image: {image("down", insensitive)}; }}""")
    if not luna:
        rules.append("entry:not(:disabled) { background-color: white; background-image: none; }")
        rules.append(f"""{buttons}, combobox button:active, combobox button:checked,
dropdown > button.toggle:active, dropdown > button.toggle:checked, spinbutton:not(.vertical) {{
  border: none; padding: 2px;
  box-shadow: inset 1px 1px #808080, inset -1px -1px #FFFFFF,
              inset 2px 2px #000000, inset -2px -2px #DFDFDF;
}}""")
    if luna:
        rules.append("""combobox > box > button.combo:only-child, dropdown > button.toggle {
  padding: 0 1px;
}
combobox:disabled > box > button.combo:only-child, dropdown:disabled > button.toggle {
  border-color: #C9C7BA;
}
combobox:hover button, dropdown:hover > button.toggle, spinbutton:not(.vertical):hover {
  border-color: #E59700;
}
combobox:active button, dropdown:active > button.toggle, spinbutton:not(.vertical):active {
  border-color: #6F8DDB;
}""")
        # Compensate for the GTK 3 cell renderer and GTK 4 label's different baselines.
        if version == "3.0":
            rules.append("""combobox > box > button.combo:only-child cellview {
  margin: -1px 0 -1px -1px;
}""")
        else:
            rules.append("""dropdown > button.toggle > box > stack > row label {
  margin-top: 1px;
  margin-bottom: -1px;
}""")
        for state, states in (
            ("rest", ("",)),
            ("hover", (":hover",)),
            ("pressed", (":active", ":checked")),
            ("disabled", (":disabled",)),
        ):
            asset = (theme / f"combo/arrow-{state}.svg").as_uri()
            selectors = [
                f"{button}{pseudo} > box > arrow"
                for pseudo in states
                for button in ("combobox > box > button.combo:only-child", "dropdown > button.toggle")
            ]
            rules.append(",\n".join(selectors) + f' {{ background-image: url("{asset}"); }}')
    if version == "4.0":
        rules.append("""spinbutton > button > image { -gtk-icon-size: 0; min-width: 0; min-height: 0; opacity: 0; }
combobox arrow, dropdown arrow { -gtk-icon-size: 0; }""")
    return "\n".join(rules) + "\n"
