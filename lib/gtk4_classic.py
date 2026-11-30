"""GTK 4 widget details measured on Windows 95."""

if __package__:
    from .gtk_inputs import CLASSIC_SUNKEN_EDGES, classic_combo_arrow_assets, classic_toggle_fill_asset
else:
    from gtk_inputs import CLASSIC_SUNKEN_EDGES, classic_combo_arrow_assets, classic_toggle_fill_asset


def win95_gtk4_controls_css(assets):
    combo_arrow, combo_disabled = classic_combo_arrow_assets(assets)
    toggle_fill = classic_toggle_fill_asset(assets)
    return f"""
button.text-button.default:not(.flat):not(:active):not(:checked) {{
  border-color: @border_dark;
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
  background-image: url("{toggle_fill.as_uri()}");
  background-size: 2px 2px;
  background-origin: border-box;
  background-position: left top;
  background-repeat: repeat;
}}
button.text-button.toggle:not(.flat):checked > label {{
  text-shadow: none;
}}
entry:not(.flat) {{
  min-height: 12px;
  padding-bottom: 4px;
}}
entry:disabled > text {{
  color: @disabled_font;
  text-shadow: none;
}}
dropdown > button.toggle {{
  min-height: 17px;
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
menubar > item {{ min-height: 18px; }}
progressbar.horizontal > trough {{ padding-right: 3px; }}
progressbar.horizontal:dir(rtl) > trough {{ padding-left: 3px; padding-right: 2px; }}
"""
