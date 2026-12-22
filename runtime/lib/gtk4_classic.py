"""GTK 4 widget details measured on Windows 95."""

if __package__:
    from .classic_theme import DEFAULT_BEVEL
    from .gtk_inputs import (
        CLASSIC_SUNKEN_EDGES,
        classic_combo_arrow_assets,
        classic_gtk4_combo_glyph_css,
        classic_push_buttons,
        classic_stacked_spin_css,
        classic_toggle_button_fill,
        classic_toggle_fill_asset,
        compiled_gtk_css,
        navigation_insets,
        nt_caption_title_css,
        nt_group_title_css,
        nt_menu_title_css,
        progress_trailing_inset,
        xp_field_font_css,
    )
    from .gtk_notebooks import classic_gtk4_notebook_css
    from .gtk_scrollbars import classic_gtk4_scrollbar_css, classic_scrollbar_checker_120
    from .gtk_tree import win95_gtk4_tree_css, xp_classic_gtk4_view_margin_css, xp_classic_gtk4_view_origin_css
else:
    from classic_theme import DEFAULT_BEVEL
    from gtk_inputs import (
        CLASSIC_SUNKEN_EDGES,
        classic_combo_arrow_assets,
        classic_gtk4_combo_glyph_css,
        classic_push_buttons,
        classic_stacked_spin_css,
        classic_toggle_button_fill,
        classic_toggle_fill_asset,
        compiled_gtk_css,
        navigation_insets,
        nt_caption_title_css,
        nt_group_title_css,
        nt_menu_title_css,
        progress_trailing_inset,
        xp_field_font_css,
    )
    from gtk_notebooks import classic_gtk4_notebook_css
    from gtk_scrollbars import classic_gtk4_scrollbar_css, classic_scrollbar_checker_120
    from gtk_tree import win95_gtk4_tree_css, xp_classic_gtk4_view_margin_css, xp_classic_gtk4_view_origin_css


def classic_gtk4_controls_css(assets, *, look, dpi=96, colours=DEFAULT_BEVEL):
    combo_padding = 1 if dpi == 120 else 2
    toolbar_trailing, status_inset = navigation_insets(look, dpi)
    progress_trailing = progress_trailing_inset(look, dpi)
    combo_arrow, combo_disabled = classic_combo_arrow_assets(assets, colours)
    toggle_fill = classic_toggle_fill_asset(assets)
    toggle_face = (
        f"  background-color: @button_bg_color;\n  background-origin: border-box;\n"
        f"{classic_toggle_button_fill(assets, toggle_fill, dpi)}"
    )
    if dpi == 120:
        toggle_face = f'  --device-checker: url("{classic_scrollbar_checker_120(assets).as_uri()}");'
    # A 16px icon is 20 device pixels: centred in the caption it starts a quarter of one off the grid.
    caption_icon = (
        "headerbar.chicago95-caption image {\n  transform: translate(-0.4px, -0.2px);\n}" if dpi == 120 else ""
    )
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
}}
{caption_icon}
button.text-button.toggle:not(.flat):checked {{
{toggle_face}
}}
{classic_push_buttons(4, dpi)}
button.text-button.toggle:not(.flat):checked > label {{
  text-shadow: none;
}}
box.toolbar.flat:not(.osd) {{
  padding: 0;
  border: 0;
  box-shadow: none;
}}
box.toolbar.flat > button.flat.text-below {{
  min-height: 0;
  padding: 0 {toolbar_trailing}px 0 5px;
  border: 0;
}}
box.toolbar.flat > button.flat.text-below:dir(rtl) {{
  padding: 0 5px 0 {toolbar_trailing}px;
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
  padding: 0 {status_inset}px;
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
progressbar.horizontal > trough {{ padding-right: {progress_trailing}px; }}
progressbar.horizontal:dir(rtl) > trough {{ padding-left: {progress_trailing}px; padding-right: 2px; }}
""" + (
        classic_gtk4_notebook_css(dpi=dpi)
        + classic_gtk4_scrollbar_css(assets, toggle_fill, dpi=dpi, colours=colours)
        + win95_gtk4_tree_css(assets, dpi=dpi)
        + classic_stacked_spin_css(assets, dpi=dpi)
        + (classic_gtk4_combo_glyph_css(assets) + compiled_gtk_css("controls-gtk4-120") if dpi == 120 else "")
        + (
            f"{group} > label {{ transform: translate(-1.6px, 0.8px); }}\n" + xp_classic_gtk4_view_margin_css()
            if (look, dpi) == ("2001", 120)
            else ""
        )
        + nt_group_title_css(group, look, dpi, gtk3=False)
        + nt_menu_title_css("menubar > item", look, dpi)
        + nt_caption_title_css(look, dpi)
        + xp_field_font_css(look, dpi)
        + xp_classic_gtk4_view_origin_css(look, dpi)
        # Tahoma's line is a pixel taller than MS Sans Serif's: the menu bar stays 23 device pixels.
        + ("menubar > item { padding-bottom: 3px; }\n" if look in ("2000", "2001") and dpi == 120 else "")
    )
