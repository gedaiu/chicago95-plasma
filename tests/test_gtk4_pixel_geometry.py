"""GTK4 bevels use device-pixel geometry without changing 96-DPI controls."""

from gtk4_classic import classic_gtk4_controls_css, device_bevel_shadow, fractional_control_bevel_css


def test_fractional_button_rings_use_physical_pixel_lengths(tmp_path):
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)
    selector = "button.text-button:not(.flat):not(:active):not(:checked):not(.default)"
    raised = css.split(selector + " {", 1)[1].split("}", 1)[0]
    assert "inset 0.8px 0 @border_bright" in raised
    assert "inset -1.6px 0 @border_shade" in raised
    assert "border: none;" in raised and "padding: 3px;" in raised
    assert "entry:not(.flat)" in css and "box.chicago95-stacked-spin" in css
    assert fractional_control_bevel_css(96) == ""
    assert fractional_control_bevel_css(120) in css
    assert "inset 1px" in device_bevel_shadow(96, (("bright", "dark"),))



def test_fractional_checkbox_and_radio_snap_the_fixed_indicator(tmp_path):
    from gtk_inputs import classic_checkbox_css, classic_radio_css

    check = classic_checkbox_css(tmp_path, "1998", dpi=120)
    radio = classic_radio_css(tmp_path, "1998", dpi=120)
    assert "transform: translate(-0.2px, 0.2px);" in check
    assert "transform: translate(-0.2px, -0.2px);" in radio
    assert "transform: translate(-0.2px, 0.6px);" in classic_checkbox_css(tmp_path, "2001", dpi=120)
    assert "transform: translate(" not in classic_checkbox_css(tmp_path, "1998", dpi=96)
    assert "transform: translate(" not in classic_radio_css(tmp_path, "1998", dpi=96)
    assert "transform: translate(" not in classic_checkbox_css(tmp_path, "1998", dpi=120, gtk3=True)
    assert "transform: translate(" not in classic_radio_css(tmp_path, "1998", dpi=120, gtk3=True)



def test_fractional_scrollbar_assets_use_native_device_dimensions(tmp_path):
    from gtk_scrollbars import classic_gtk4_scrollbar_css

    css = classic_gtk4_scrollbar_css(tmp_path, tmp_path / "checker.svg", dpi=120)
    assert 'width="20" height="1"' in (tmp_path / "scrollbar-horizontal-highlight.svg").read_text()
    assert 'width="1" height="20"' in (tmp_path / "scrollbar-vertical-highlight.svg").read_text()
    assert 'width="10" height="10"' in (tmp_path / "scrollbar-checker-120.svg").read_text()
    assert "8px 8px" in css and "inset 1.6px" in css
    assert ", -0.2px 0px;" in css and ", 0px -0.2px;" in css



def test_modern_fixed_indicators_are_snapped_only_at_native_dpi():
    from gtk_geometry import gtk4_modern_indicator_alignment

    luna = gtk4_modern_indicator_alignment("Chicago95Luna", 120)
    assert "translate(-0.2px, 0.2px)" in luna
    assert "checkbutton > check { transform: translate(-0.4px, 0.6px); }" in luna
    assert "checkbutton > check:nth-last-child(2) { transform: translate(0px, 0.8px); }" in luna
    assert "checkbutton:dir(ltr) > check + label { transform: translate(-0.8px, 0.8px); }" in luna
    assert "checkbutton:dir(rtl) > check + label { transform: translate(0.8px, 0.8px); }" in luna
    aero = gtk4_modern_indicator_alignment("Chicago95Aero", 144)
    assert "translate(0.333333px, 0.333333px)" in aero
    assert "translate(0px, 0.333333px)" in aero
    assert not gtk4_modern_indicator_alignment("Chicago95Aero", 96)
    assert not gtk4_modern_indicator_alignment("Chicago95Luna", 96)


def test_fractional_tree_uses_native_expander_size(tmp_path):
    from gtk_tree import win95_gtk4_tree_css

    assert "background-size: 7.2px 7.2px, 2.4px 0.8px;" in win95_gtk4_tree_css(tmp_path, dpi=120)
    assert "min-width: 15.2px;" in win95_gtk4_tree_css(tmp_path, dpi=120)
    assert "7.2px" not in win95_gtk4_tree_css(tmp_path, dpi=96)
