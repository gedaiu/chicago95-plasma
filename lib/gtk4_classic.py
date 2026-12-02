"""GTK 4 widget details measured on Windows 95."""

if __package__:
    from .classic_theme import DEFAULT_BEVEL
    from .gtk_geometry import css_pixels
    from .gtk_inputs import (
        CLASSIC_SUNKEN_EDGES,
        classic_button_bevel_band,
        classic_combo_arrow_assets,
        classic_stacked_spin_css,
        classic_toggle_button_fill,
        classic_toggle_fill_asset,
    )
    from .gtk_notebooks import classic_gtk4_notebook_css
    from .gtk_scrollbars import classic_gtk4_scrollbar_css
    from .gtk_tree import win95_gtk4_tree_css
else:
    from classic_theme import DEFAULT_BEVEL
    from gtk_geometry import css_pixels
    from gtk_inputs import (
        CLASSIC_SUNKEN_EDGES,
        classic_button_bevel_band,
        classic_combo_arrow_assets,
        classic_stacked_spin_css,
        classic_toggle_button_fill,
        classic_toggle_fill_asset,
    )
    from gtk_notebooks import classic_gtk4_notebook_css
    from gtk_scrollbars import classic_gtk4_scrollbar_css
    from gtk_tree import win95_gtk4_tree_css


def device_bevel_shadow(dpi, rings):
    """Paint each bevel ring with physical-pixel edge widths, not logical 1px shadows."""
    shadows = []
    for depth, (leading, trailing) in enumerate(rings, 1):
        width = css_pixels(depth, dpi)
        shadows.extend((
            f"inset {width:g}px 0 @border_{leading}",
            f"inset 0 {width:g}px @border_{leading}",
            f"inset {-width:g}px 0 @border_{trailing}",
            f"inset 0 {-width:g}px @border_{trailing}",
        ))
    return ", ".join(shadows)


def fractional_control_bevel_css(dpi):
    if dpi != 120:
        return ""
    raised = device_bevel_shadow(dpi, (("bright", "dark"), ("light", "shade")))
    sunken_inner = device_bevel_shadow(dpi, (("dark", "light"),))
    sunken = device_bevel_shadow(dpi, (("shade", "bright"), ("dark", "light")))
    # The default ring stays a native border, with the two raised strokes
    # painted at device-pixel widths inside it.
    return f"""
button.text-button:not(.flat):not(:active):not(:checked):not(.default) {{
  border: none;
  border-image: none;
  /* Keep the original 1px border + 2px content inset as padding. */
  padding: 3px;
  box-shadow: {raised};
}}
button.text-button.default:not(.flat):not(:active):not(:checked) {{
  box-shadow: {raised};
}}
/* Entries retain their real outer border. Combo and stacked spin wells
   paint both inset rings in device-pixel units. */
entry:not(.flat) {{
  box-shadow: {sunken_inner};
}}
dropdown > button.toggle,
box.chicago95-stacked-spin {{
  box-shadow: {sunken};
}}
box.chicago95-stacked-spin > box > button:not(:active),
box.chicago95-stacked-spin > box > button:disabled {{
  box-shadow: {raised};
}}
"""


def classic_gtk4_entry_alignment(look, dpi):
    """Align the text node, without moving the field or its caret allocation."""
    if dpi != 120:
        return ""
    x, y = (-0.8, -0.8) if look in ("1995", "1998") else (1.6, 0.8)
    return f"""
entry:not(.flat) > text {{ transform: translate({x:g}px, {y:g}px); }}
entry:not(.flat):dir(rtl) > text {{ transform: translate({-x:g}px, {y:g}px); }}
"""


def classic_gtk4_controls_css(assets, *, look, dpi=96, colours=DEFAULT_BEVEL):
    combo_padding = 1 if dpi == 120 else 2
    combo_arrow, combo_disabled = classic_combo_arrow_assets(assets, colours)
    toggle_fill = classic_toggle_fill_asset(assets)
    toggle_bevel, toggle_edges = (), ""
    if dpi == 120:
        # Draw continuous color bands so the checkerboard cannot sit between
        # the outer and inner strokes. The trailing edges own the bottom corners.
        trailing = "@border_bright 0.6px, @border_light 0.6px, @border_light 1.4px, transparent 1.4px"
        toggle_bevel = (
            f"linear-gradient(to top, {trailing})",
            f"linear-gradient(to left, {trailing})",
            "linear-gradient(to right, @border_dark 1.2px, @border_shade 1.2px, "
            "@border_shade 2px, transparent 2px)",
            classic_button_bevel_band("bottom", "shade", 1, 1.8),
        )
        toggle_edges = (
            "  border-left-color: transparent;\n"
            "  border-bottom-color: transparent;\n"
            "  border-right-color: transparent;\n"
            "  box-shadow: none;\n"
        )
    # Keep the Windows 98 bitmap font's vertical strokes off the rounding boundary.
    toggle_caption = "  transform: translateX(0.2px);\n" if look == "1998" and dpi == 120 else ""
    # The native classic baseline is one output row below the GTK 4 default at 120 DPI.
    title_alignment = "transform: translateY(0.8px);" if dpi == 120 else ""
    group = "frame:not(.view):not(.border-inset):not(.border-outset):not(.border-ridge)"
    list_box = "list:not(.navigation-sidebar):not(.boxed-list):not(.boxed-list-separate)"
    return f"""
headerbar.chicago95-caption,
window:backdrop headerbar.chicago95-caption {{
  min-height: 18px;
  border-bottom: 1px solid @bg_color;
}}
headerbar.chicago95-caption .title {{
  padding: 0;
  font-size: 11px;
  {title_alignment}
}}
button.text-button.default:not(.flat):not(:active):not(:checked) {{
  border-color: #000000;
  border-image: none;
  box-shadow: inset 2px 0 @border_light, inset 0 2px @border_light,
              inset -2px 0 @border_shade, inset 0 -2px @border_shade,
              inset 1px 0 @border_bright, inset 0 1px @border_bright,
              inset -1px 0 @border_dark, inset 0 -1px @border_dark;
}}
button.text-button:not(.flat):active,
button.text-button.toggle:not(.flat):checked {{
  box-shadow: inset 1px 0 @border_shade, inset 0 1px @border_shade,
              inset -1px 0 @border_light, inset 0 -1px @border_light;
}}
button.text-button:not(.flat):not(.toggle):active > label {{
  padding: 2px 0 0 2px;
}}
button.text-button.toggle:not(.flat):checked {{
  background-color: @button_bg_color;
  background-origin: border-box;
{classic_toggle_button_fill(assets, toggle_fill, dpi, bevel=toggle_bevel)}
{toggle_edges}}}
button.text-button.toggle:not(.flat):checked > label {{
  text-shadow: none;
{toggle_caption}}}
box.toolbar.flat:not(.osd) {{
  padding: 0;
  border: 0;
  box-shadow: none;
}}
box.toolbar.flat > button.flat.text-below {{
  min-height: 0;
  padding: 0 4px 0 5px;
  border: 0;
}}
box.toolbar.flat > button.flat.text-below:dir(rtl) {{
  padding: 0 5px 0 4px;
}}
box.toolbar.flat > button.flat.text-below > box > label {{
  transform: translateY(4px);
}}
box.toolbar.flat > button.flat.text-below:hover:not(:active):not(:disabled) {{
  box-shadow: inset 1px 0 @border_bright, inset 0 1px @border_bright,
              inset -1px 0 @border_shade, inset 0 -1px @border_shade;
}}
box.toolbar.flat > button.flat.text-below:active:not(:disabled) {{
  box-shadow: inset 1px 0 @border_shade, inset 0 1px @border_shade,
              inset -1px 0 @border_bright, inset 0 -1px @border_bright;
}}
entry:not(.flat) {{
  min-height: 12px;
  padding-bottom: 4px;
}}
entry:disabled > text {{
  color: @disabled_font;
  text-shadow: none;
}}
box.chicago95-stacked-spin > spinbutton > text {{
  padding: 0 2px 4px 1px;
}}
dropdown > button.toggle {{
  min-height: 17px;
  padding: {combo_padding}px 2px;
  box-shadow: {CLASSIC_SUNKEN_EDGES};
}}
dropdown arrow {{
  min-height: 17px;
  background-size: 16px 17px;
  background-image: url("{combo_arrow.as_uri()}");
}}
dropdown:disabled arrow {{
  background-image: url("{combo_disabled.as_uri()}");
}}
dropdown:disabled > button.toggle > box > stack > row label {{
  text-shadow: none;
}}
:not(scrolledwindow) > textview {{
  padding: 3px;
  background-color: #ffffff;
  box-shadow: {CLASSIC_SUNKEN_EDGES};
}}
:not(scrolledwindow) > textview > text {{ background-color: #ffffff; }}
:not(scrolledwindow) > textview.view:disabled,
:not(scrolledwindow) > textview.view:disabled > text {{
  color: @disabled_font;
  text-shadow: none;
  background-color: @bg_color;
}}
{group} {{
  /* GTK 4 has no frame border node. The label covers the bevel at its baseline. */
  padding-top: 0;
  box-shadow: none;
  background-image:
    linear-gradient(@border_bright, @border_bright),
    linear-gradient(@border_shade, @border_shade),
    linear-gradient(@border_shade, @border_shade),
    linear-gradient(@border_bright, @border_bright),
    linear-gradient(to right, @border_shade 1px, @border_bright 1px),
    linear-gradient(to left, @border_bright 1px, @border_shade 1px);
  background-size: 100% 1px, calc(100% - 1px) 1px,
                   calc(100% - 1px) 1px, calc(100% - 3px) 1px,
                   2px calc(100% - 6px), 2px calc(100% - 6px);
  background-position: left bottom, left calc(100% - 1px),
                       left 6px, 1px 7px, left bottom, right bottom;
  background-repeat: no-repeat;
  background-origin: border-box;
}}
{group} > label {{
  margin-left: 4px;
  padding-left: 2px;
  padding-right: 2px;
  background-color: @bg_color;
}}
menubar > item {{ min-height: 18px; }}
statusbar {{ margin-top: 2px; padding: 0; }}
statusbar > box {{
  min-height: 18px;
  padding: 0 3px;
  background-image:
    linear-gradient(@border_bright, @border_bright),
    linear-gradient(@border_bright, @border_bright),
    linear-gradient(@border_shade, @border_shade),
    linear-gradient(@border_shade, @border_shade);
  background-size: 100% 1px, 1px 100%, 100% 1px, 1px 100%;
  background-position: left bottom, right top, left top, left top;
  background-origin: border-box;
  background-repeat: no-repeat;
}}
{list_box} {{
  padding: 2px;
  background-color: #ffffff;
  box-shadow: {CLASSIC_SUNKEN_EDGES};
}}
{list_box} > row {{
  min-height: 13px;
  padding: 0 2px;
  border: none;
}}
{list_box} > row > label {{ padding: 0; }}
{list_box} > row:selected:not(:focus-visible) {{
  outline-width: 0;
}}
columnview:not(.navigation-sidebar) {{
  padding: 2px;
  border: none;
  background-color: #ffffff;
  /* The empty space after the final column continues the header band. */
  background-image: linear-gradient(to bottom, @border_bright 1px,
    @border_light 1px, @border_light 2px, @bg_color 2px, @bg_color 15px,
    @border_shade 15px, @border_shade 16px, @border_dark 16px);
  background-size: calc(100% - 4px) 17px;
  background-position: 2px 2px;
  background-repeat: no-repeat;
  background-origin: border-box;
  box-shadow: {CLASSIC_SUNKEN_EDGES};
}}
columnview:not(.navigation-sidebar) > listview {{
  padding: 0;
  border: none;
  background-color: #ffffff;
  box-shadow: none;
}}
columnview.view > header > button {{
  min-height: 15px;
  font-weight: normal;
}}
columnview.view > header > button label {{ margin: 0; }}
/* Extend the raised leading edge onto the blank part of the header band. */
columnview.view > header > button:last-child:not(:active):not(:checked):dir(ltr) {{
  box-shadow: inset 1px 1px @border_light, inset -1px -1px @border_shade,
              4px 0 0 -2px @border_light, 2px 0 0 -1px @border_bright;
}}
columnview.view > header > button:last-child:not(:active):not(:checked):dir(rtl) {{
  box-shadow: inset 1px 1px @border_light, inset -1px -1px @border_shade,
              -4px 0 0 -2px @border_light, -2px 0 0 -1px @border_bright;
}}
columnview > listview > row {{
  min-height: 14px;
  border: none;
}}
columnview > listview > row > cell {{ padding: 0 4px; }}
columnview > listview > row > cell:not(:first-child) {{ padding: 0 5px; }}
columnview > listview > row > cell > label {{ padding: 0; }}
progressbar.horizontal > trough {{ padding-right: 3px; }}
progressbar.horizontal:dir(rtl) > trough {{ padding-left: 3px; padding-right: 2px; }}
""" + (
        classic_gtk4_notebook_css(dpi=dpi)
        + classic_gtk4_scrollbar_css(assets, toggle_fill, dpi=dpi, colours=colours)
        + win95_gtk4_tree_css(assets, dpi=dpi)
        + classic_stacked_spin_css(assets, dpi=dpi)
        + fractional_control_bevel_css(dpi)
        + classic_gtk4_entry_alignment(look, dpi)
    )
