"""Classic indicator artwork and native GTK input styling."""

from pathlib import Path

if __package__:
    from .gtk_geometry import css_pixels, gtk3_artwork_extent
    from .gtk_notebooks import classic_top_tab_face
    from .gtk_scrollbars import classic_scrollbar_glyph
    from .gtk_tree import classic_tree_expander
else:
    from gtk_geometry import css_pixels, gtk3_artwork_extent
    from gtk_notebooks import classic_top_tab_face
    from gtk_scrollbars import classic_scrollbar_glyph
    from gtk_tree import classic_tree_expander


CLASSIC_SUNKEN_EDGES = (
    "inset 2px 0 @border_dark, inset 0 2px @border_dark, "
    "inset -2px 0 @border_light, inset 0 -2px @border_light, "
    "inset 1px 0 @border_shade, inset 0 1px @border_shade, "
    "inset -1px 0 @border_bright, inset 0 -1px @border_bright"
)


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


def classic_gtk3_buttons():
    return """/* Independent raised edges keep Cairo from mixing the corner colors. */
button.text-button:not(.flat):not(:active):not(:checked) {
  box-shadow:
    inset 2px 0 @border_light, inset 0 2px @border_light,
    inset -2px 0 @border_shade, inset 0 -2px @border_shade,
    inset 1px 0 @border_bright, inset 0 1px @border_bright,
    inset -1px 0 @border_dark, inset 0 -1px @border_dark;
}
button.text-button:not(.flat):not(.default):not(:active):not(:checked) {
  border: none;
  padding: 3px;
}
/* Keep the default ring within the button's allocation. */
button.text-button.default:not(.flat):not(:active):not(:checked) {
  border-color: #000000;
  border-image: none;
}
button.text-button:active:not(.flat),
button.text-button:checked:not(.flat) {
  border: none;
  border-image: none;
  padding: 3px;
  box-shadow:
    inset 2px 0 @border_shade, inset 0 2px @border_shade,
    inset -2px 0 @border_light, inset 0 -2px @border_light,
    inset 1px 0 @border_dark, inset 0 1px @border_dark,
    inset -1px 0 @border_bright, inset 0 -1px @border_bright;
}
button.text-button:active:not(.flat) > label {
  padding: 2px 0 0 2px;
}
"""


def win95_gtk3_controls_css(assets):
    """Apply Windows 95 measurements to the GTK 3 controls."""
    toggle_fill = classic_toggle_fill_asset(assets)
    group = ":not(statusbar) > frame:not(.view):not(.border-inset):not(.border-outset):not(.border-ridge)"
    status_frame = group.replace(":not(statusbar)", "statusbar")
    text_view = ":not(scrolledwindow) > textview"
    arrow = "combobox > box > button > box > arrow"
    rules = [f"""headerbar.chicago95-caption .title {{
  padding: 0;
  font-size: 11px;
  font-weight: bold;
}}
button.text-button.toggle:checked:not(.flat):not(:disabled) {{
  background-image: url("{toggle_fill.as_uri()}");
  background-size: 2px 2px;
  background-repeat: repeat;
  background-position: left top;
}}
entry {{
  /* U+002A is the Windows 95 password mask. */
  -GtkEntry-invisible-char: 42;
  min-height: 12px;
  padding: 0 3px 4px 1px;
}}
entry:disabled:disabled {{
  color: @disabled_font;
  text-shadow: none;
}}
combobox > box > button.combo {{
  min-height: 17px;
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
  padding: 0 4px 0 5px;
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
statusbar > frame > box {{ margin: -4px; padding: 0 3px; }}
statusbar > frame > box > label {{ margin: 0; padding: 0; }}
progressbar.horizontal > trough {{ padding-right: 3px; }}
progressbar.horizontal:dir(rtl) > trough {{ padding-left: 3px; padding-right: 2px; }}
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
"""]
    normal, disabled = classic_combo_arrow_assets(assets)
    rules.extend((
        f'{arrow} {{ background-image: url("{normal.as_uri()}"); }}\n',
        f'{arrow.replace("combobox", "combobox:disabled")}:disabled '
        f'{{ background-image: url("{disabled.as_uri()}"); }}\n',
        win95_gtk3_spin_steppers(assets),
        win95_gtk3_scrollbar_css(assets, toggle_fill),
        win95_gtk3_notebook_css(assets),
    ))
    for expanded in (False, True):
        state = ":checked" if expanded else ":not(:checked)"
        node = "treeview.view.expander" + state
        for disabled in (False, True):
            selector = node + (":disabled" if disabled else ":not(:disabled)")
            image = classic_tree_expander(assets, expanded=expanded, disabled=disabled, canvas=14)
            rules.append(f'{selector} {{ -gtk-icon-source: url("{image.as_uri()}"); }}\n')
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
    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="2" height="2" shape-rendering="crispEdges">'
        '<path d="M1 0h1v1H1z M0 1h1v1H0z" fill="white"/></svg>\n'
    )
    return path


def win95_gtk3_notebook_css(assets):
    """Give a top-aligned notebook the Classic selected overlap and pane bevel."""
    face = classic_top_tab_face(assets)
    tab = "notebook > header.top > tabs > tab"
    return f"""notebook > header.top, notebook.frame > header.top {{ margin: 0 2px; }}
{tab}, {tab}:checked {{
  border-width: 2px 2px 0;
  border-image: url("{face.as_uri()}");
  border-image-slice: 2 2 1 2;
}}
{tab} {{ margin: 2px 0 0; padding: 1px 4px 2px; }}
{tab}:checked {{
  margin: 0 -2px -2px;
  padding: 1px 6px 5px;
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


def win95_gtk3_scrollbar_css(assets, checker):
    """Style the native GTK 3 range, and leave its steppers interactive."""
    rules = [
        f"""scrollbar > contents > trough {{
  background-color: @bg_color;
  background-image: url("{checker.as_uri()}");
  background-size: 2px 2px;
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
scrollbar.horizontal:not(.bottom):not(.top) > contents > trough > slider {{ min-height: 18px; }}
scrollbar.vertical:not(.left):not(.right) > contents > trough > slider {{ min-width: 18px; }}
scrollbar > contents > button.up:active,
scrollbar > contents > button.down:active {{
  background-position: calc(50% + 1px) calc(50% + 1px);
  box-shadow: inset 1px 0 @border_shade, inset 0 1px @border_shade,
              inset -1px 0 @border_shade, inset 0 -1px @border_shade;
}}
"""
    ]
    for axis, directions, size in (
        ("horizontal", ("left", "right"), "16px 8px"),
        ("vertical", ("up", "down"), "8px 16px"),
    ):
        for stepper, direction in zip(("up", "down"), directions, strict=True):
            button = f"scrollbar.{axis} > contents > button.{stepper}"
            glyph = classic_scrollbar_glyph(assets, direction, disabled=False)
            disabled = classic_scrollbar_glyph(assets, direction, disabled=True)
            rules.append(f"""{button} {{ background-size: {size}; }}
{button}, {button}:active {{ background-image: url("{glyph.as_uri()}"); }}
{button}:disabled {{ background-image: url("{disabled.as_uri()}"); }}
""")
    return "".join(rules)


def win95_gtk3_spin_steppers(assets):
    """Draw Win95 stepper arrows inside GTK 3's horizontal action panels."""
    rules = ["""spinbutton:not(.vertical) button {
  /* GtkSpinButton paints its built-in icon directly on the button node. */
  -gtk-icon-transform: scale(0.001);
}
"""]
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
            rules.append(f'spinbutton:not(.vertical){state} button.{direction} '
                         f'{{ background-image: url("{path.as_uri()}"); }}\n')
    return "".join(rules) + win95_stacked_spin_css(assets)


def win95_stacked_spin_css(assets):
    widget = "box.chicago95-stacked-spin"
    stepper = f"{widget} > box > button"
    rules = [f"""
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
"""]
    for direction, glyph in (("up", "M1 0h1v1h1v1H0V1h1z"), ("down", "M0 0h3v1H2v1H1V1H0z")):
        for disabled, ink in ((False, "#000000"), (True, "#808080")):
            state = ":disabled" if disabled else ":not(:disabled)"
            path = (assets / f"stacked-spin-{direction}{'-disabled' if disabled else ''}.svg").resolve()
            highlight = f'<path d="{glyph}" fill="white" transform="translate(1 1)"/>' if disabled else ""
            path.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4" shape-rendering="crispEdges">'
                f'{highlight}<path d="{glyph}" fill="{ink}"/></svg>\n'
            )
            rules.append(f'{stepper}.{direction}{state} {{ background-image: url("{path.as_uri()}"); }}\n')
    return "".join(rules)


def classic_combo_arrow_assets(assets):
    """Write the shared Windows 95 raised arrow faces and return their paths."""
    assets.mkdir(parents=True, exist_ok=True)
    glyph = "M4 6h7v1h-1v1H9v1H8v1H7V9H6V8H5V7H4z"
    paths = []
    for disabled in (False, True):
        ink = "#808080" if disabled else "#000000"
        emboss = f'<path d="{glyph}" transform="translate(1 1)" fill="white"/>' if disabled else ""
        path = assets.resolve() / ("combo-arrow-disabled.svg" if disabled else "combo-arrow.svg")
        path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="17" shape-rendering="crispEdges">'
            '<rect width="16" height="17" fill="#000000"/>'
            '<rect width="15" height="16" fill="#dfdfdf"/>'
            '<rect x="1" y="1" width="14" height="15" fill="#808080"/>'
            '<rect x="1" y="1" width="13" height="14" fill="white"/>'
            '<rect x="2" y="2" width="12" height="13" fill="#c0c0c0"/>'
            f'{emboss}<path d="{glyph}" fill="{ink}"/></svg>\n'
        )
        paths.append(path)
    return paths


def classic_checkbox_css(assets, look, *, dpi=96):
    """The classic square indicator and its label use different insets."""
    assets.mkdir(parents=True, exist_ok=True)
    nt = look in ("2000", "2001")
    face, dark, light = ("#d4d0c8", "#404040", "#d4d0c8") if nt else ("#c0c0c0", "#000000", "#dfdfdf")
    # At 120 DPI, XP Classic scales the frame while 9x and 2000 keep it at 13 device pixels.
    size = 16 if look == "2001" and dpi == 120 else 13
    extent = css_pixels(size, dpi) if dpi == 120 else size
    position = "left center" if dpi == 120 else "left 1px"
    rules = ["checkbutton > label { padding-left: 1px; }"]
    tick = "M9 3h1v3H9v1H8v1H7v1H6v1H5V9H4V8H3V5h1v1h1v1h1V6h1V5h1V4h1z"
    for state, insensitive in (("off", False), ("on", False), ("mixed", False),
                               ("off", True), ("on", True), ("mixed", True)):
        fill = face if insensitive else "white"
        pattern = ""
        if state == "mixed" and not insensitive:
            pattern = (
                '<pattern id="mixed" width="2" height="2" patternUnits="userSpaceOnUse">'
                f'<rect width="2" height="2" fill="{face}"/>'
                '<path d="M0 0h1v1H0zM1 1h1v1H1z" fill="white"/></pattern>'
            )
            fill = "url(#mixed)"
        mark = ""
        if state != "off":
            ink = "#808080" if insensitive or state == "mixed" else "black"
            shift = (size - 13) // 2
            mark = f'<path d="{tick}" fill="{ink}" transform="translate({shift} {shift})"/>'
        image = assets / f'checkbox-{state}{"-disabled" if insensitive else ""}.svg'
        image.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}"'
            f' viewBox="0 0 {size} {size}" shape-rendering="crispEdges">'
            f'{pattern}<rect width="{size}" height="{size}" fill="white"/>'
            f'<rect x="1" y="1" width="{size - 2}" height="{size - 2}" fill="{light}"/>'
            f'<path d="M0 0h{size - 1}v1H1v{size - 2}H0z" fill="#808080"/>'
            f'<path d="M1 1h{size - 3}v1H2v{size - 4}H1z" fill="{dark}"/>'
            f'<rect x="2" y="2" width="{size - 4}" height="{size - 4}" fill="{fill}"/>{mark}</svg>\n'
        )
        selector = {"off": ":not(:checked):not(:indeterminate)", "on": ":checked:not(:indeterminate)",
                    "mixed": ":indeterminate"}[state]
        selector += ":disabled" if insensitive else ":not(:disabled)"
        rules.append(
            f'checkbutton > check{selector} {{ background-image: url("{image.resolve().as_uri()}");'
            f' background-size: {extent:g}px {extent:g}px; background-repeat: no-repeat;'
            f' background-position: {position}; -gtk-icon-source: none; box-shadow: none; }}'
        )
    return "\n".join(rules) + "\n"


def classic_radio_svg(look, *, disabled=False, checked=False, colours=None, gtk3_2x=False):
    """Draw the Classic radio indicator from the measured geometry."""
    if look == "2001":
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
    inner_highlight = "#dfdfdf" if look == "1995" else face
    rings = ((outline, face if disabled else base), (shadow, shade), (dark, border), (inset, inner_highlight))
    if look == "1995":
        highlight = "M10 2h1v2h1v4h-1v2h-1v1H8v1H4v-1H2v-1h2v1h4v-1h2V8h1V4h-1z"
        rings += ((highlight, base),)
    art = (*rings, (dot, shade if disabled else ink)) if checked else rings
    shapes = "\n".join(f'  <path d="{shape}" fill="{colour}"/>' for shape, colour in art)
    # GTK 3 paints to a 2× integer backing buffer at 125% output scale.
    # Pad to a whole CSS pixel so Cairo draws the paths once on that grid.
    _, intrinsic, extent = gtk3_artwork_extent(size, 120) if gtk3_2x else (size, size, size)
    rendering = ' shape-rendering="crispEdges"' if gtk3_2x else ""
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{intrinsic}" height="{intrinsic}" '
        f'viewBox="0 0 {extent:g} {extent:g}"{rendering}>\n{shapes}\n</svg>\n'
    )
    return size, svg


def classic_radio_css(assets, look, *, gtk3=False):
    """Give the Classic radio artwork its measured size and position."""
    assets.mkdir(parents=True, exist_ok=True)
    styles = []
    win95 = look == "1995"
    doubled = gtk3 and not win95
    for disabled, selected in ((False, False), (False, True), (True, False), (True, True)):
        state = ("-disabled" if disabled else "") + ("-checked" if selected else "")
        suffix = "@2x" if doubled else ""
        path = assets / f"radio{state}{suffix}.svg"
        size, svg = classic_radio_svg(look, disabled=disabled, checked=selected, gtk3_2x=doubled)
        path.write_text(svg)
        image = f'url("{path.resolve().as_uri()}")'
        selector = (":disabled" if disabled else ":not(:disabled)") + (":checked" if selected else ":not(:checked)")
        selector += ":not(:indeterminate)"
        selectors = f"checkbutton > radio{selector}, radiobutton > radio{selector}"
        placement = f" background-size: {size}px {size}px; background-position: 1px 1px;" if win95 else ""
        styles.append(f'{selectors} {{ background-image: {image};{placement} -gtk-icon-source: none; }}')
    if win95:
        return (
            "radiobutton > radio, checkbutton > radio { background-repeat: no-repeat; box-shadow: none; }\n"
            + "\n".join(styles) + "\n"
        )
    logical = gtk3_artwork_extent(size, 120)[0] if gtk3 else css_pixels(size, 120)
    return (
        "checkbutton > radio, radiobutton > radio { background-color: transparent;\n"
        f"  background-size: {logical:g}px {logical:g}px; "
        "  background-repeat: no-repeat; background-position: left top; box-shadow: none; }\n"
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
  background-size: {size}px {size}px; -gtk-icon-source: none;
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
        rules.append("""combobox:hover button, dropdown:hover > button.toggle, spinbutton:not(.vertical):hover {
  border-color: #E59700;
}
combobox:active button, dropdown:active > button.toggle, spinbutton:not(.vertical):active {
  border-color: #6F8DDB;
}""")
    if version == "4.0":
        rules.append("""spinbutton > button > image { -gtk-icon-size: 0; min-width: 0; min-height: 0; opacity: 0; }
combobox arrow, dropdown arrow { -gtk-icon-size: 0; }""")
    return "\n".join(rules) + "\n"
