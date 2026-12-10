"""GTK4 bevels use device-pixel geometry without changing 96-DPI controls."""

from gtk4_classic import classic_gtk4_controls_css

OVERHANG_X, OVERHANG_Y = "var(--device-overhang-x, 0px)", "var(--device-overhang-y, 0px)"
FACE_EXTENT = f"calc(100% - 0px - {OVERHANG_X}) calc(100% - 0px - {OVERHANG_Y})"


def rule(css, selector):
    return css.rsplit(selector + " {", 1)[1].split("}", 1)[0]


def test_a_raised_button_at_120_dpi_stacks_its_two_rings_one_device_pixel_apart_from_the_declared_overhang(tmp_path):
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)
    raised = rule(css, "button.text-button:not(.flat):not(:active):not(:checked):not(.default)")

    positions = raised.split("background-position: ", 1)[1].split(";", 1)[0]
    assert positions == (
        f"0px calc(100% - 0px - {OVERHANG_Y}), calc(100% - 0px - {OVERHANG_X}) 0px, 0px 0px, 0px 0px, "
        f"0px calc(100% - 0.8px - {OVERHANG_Y}), calc(100% - 0.8px - {OVERHANG_X}) 0px, 0px 0.8px, 0.8px 0px, "
        "0px 0px"
    )
    assert f", {FACE_EXTENT};" in raised
    assert "background-color: transparent;" in raised


def test_a_pressed_button_at_120_dpi_moves_its_caption_one_device_pixel_down_and_right(tmp_path):
    caption = "button.text-button:not(.flat):not(.toggle):active > label"

    large = rule(classic_gtk4_controls_css(tmp_path, look="1998", dpi=120), caption)
    standard = rule(classic_gtk4_controls_css(tmp_path, look="1998", dpi=96), caption)

    assert large.split() == ["transform:", "translate(0.8px,", "0.8px);"]
    assert standard.split() == ["padding:", "2px", "0", "0", "2px;"]


def test_an_entry_at_120_dpi_paints_its_face_as_a_layer_that_stops_at_the_declared_overhang(tmp_path):
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)
    entry = rule(css, "entry.chicago95-read-only:not(.flat):not(:disabled)")

    assert "linear-gradient(var(--device-face), var(--device-face));" in entry
    assert f", {FACE_EXTENT};" in entry
    assert "--device-face: @bg_color;" in rule(css, "entry:not(.flat):disabled")
    assert "--device-face" not in classic_gtk4_controls_css(tmp_path, look="1998", dpi=96)


def test_the_stacked_spin_arrows_at_120_dpi_are_15_2px_bevels_measured_from_the_trailing_edge(tmp_path):
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)
    up = rule(css, "box.chicago95-stacked-spin > box > button.up:disabled")

    assert f"calc(100% - 1.6px - {OVERHANG_X}) 1.6px;" in up
    assert ", 15.2px calc(100% - 1.6px - " in up
    assert "box-shadow: none;" in up
    assert 'button.up:not(:disabled) { --device-mark: url("' in css
    assert "--device-mark" not in classic_gtk4_controls_css(tmp_path, look="1998", dpi=96)


def test_the_combo_arrow_at_120_dpi_is_a_16px_bevel_with_a_10_by_6_device_pixel_glyph(tmp_path):
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)
    arrow = rule(css, "dropdown:disabled arrow")

    assert "background-size: 8px 4.8px, 16px 0.8px," in arrow
    assert f"background-position: calc(100% - 5.6px - {OVERHANG_X}) 8px," in arrow
    assert 'width="10" height="6"' in (tmp_path / "combo-glyph-disabled-gtk4-120.svg").read_text()
    assert (
        f'dropdown arrow {{ --device-mark: url("{(tmp_path / "combo-glyph-gtk4-120.svg").resolve().as_uri()}"); }}'
        in css
    )


def test_the_progress_trough_at_120_dpi_is_one_sunken_device_pixel_ring(tmp_path):
    trough = rule(classic_gtk4_controls_css(tmp_path, look="1998", dpi=120), "progressbar > trough")

    assert trough.count("linear-gradient(@border_shade, @border_shade)") == 2
    assert trough.count("linear-gradient(@border_bright, @border_bright)") == 2
    assert "box-shadow: none;" in trough


def test_the_check_and_radio_marks_at_120_dpi_sit_a_whole_number_of_device_pixels_into_their_nodes(tmp_path):
    from gtk_inputs import classic_checkbox_css, classic_radio_css

    check = classic_checkbox_css(tmp_path, "1998", dpi=120)
    radio = classic_radio_css(tmp_path, "1998", dpi=120)

    assert "background-position: 0 2.4px;" in check
    assert "background-position: 0.8px 2.4px;" in radio
    assert "transform" not in radio
    assert "> check { transform" not in check + classic_checkbox_css(tmp_path, "2001", dpi=120)


def test_the_16_pixel_xp_classic_check_at_120_dpi_sits_two_device_pixels_down_with_its_caption_two_closer(tmp_path):
    from gtk_inputs import classic_checkbox_css

    check = classic_checkbox_css(tmp_path, "2001", dpi=120)

    assert (
        check.count("background-size: 12.8px 12.8px; background-repeat: no-repeat; background-position: 0 1.6px;") == 6
    )
    assert "checkbutton:dir(ltr) > check + label { transform: translateX(-1.6px); }" in check
    assert "checkbutton:dir(rtl) > check + label { transform: translateX(1.6px); }" in check


def test_a_scrollbar_at_120_dpi_draws_a_16px_arrow_button_at_each_end_of_its_track(tmp_path):
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)
    leading = rule(css, "scrollbar.horizontal > range > trough")
    trailing = rule(css, "scrollbar.vertical > range")

    assert "background-position: 0px 0px, 0px calc(100% - 0px - " in leading
    assert ", 15.2px 0px, 0px 0px, 0px 0px," in leading
    assert f"background-position: 0px calc(100% - 0px - {OVERHANG_Y}), 0px calc(100% - 0px - {OVERHANG_Y})," in trailing
    assert 'scrollbar.horizontal > range > trough { --device-mark: url("' in css
    assert 'width="20" height="23"' in (tmp_path / "scrollbar-left.svg").read_text()
    assert "inset 1.6px" not in rule(css, "scrollbar > range > trough > slider")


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


def test_a_tree_at_120_dpi_draws_a_9_device_pixel_expander_5_across_and_6_down_with_a_3_pixel_dotted_stub(tmp_path):
    from gtk_tree import win95_gtk4_tree_css

    branch = ":not(columnview) > listview.view:not(.navigation-sidebar) > row > treeexpander"
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)
    expander = rule(css, f"{branch} > expander:disabled")

    assert "background-size: 7.2px 7.2px, 2.4px 0.8px;" in expander
    assert "background-position: 4px 4.8px, 12px 8px;" in expander
    assert "background-image: var(--device-mark), linear-gradient(to right, @border_shade 0 0.8px" in expander
    assert f'--device-mark: url("{(tmp_path / "tree-expander-open.svg").as_uri()}");' in rule(
        css, f"{branch} > expander:checked"
    )
    assert "7.2px" not in win95_gtk4_tree_css(tmp_path, dpi=96)
    assert "--device-mark" not in win95_gtk4_tree_css(tmp_path, dpi=96)


def test_the_xp_classic_tree_at_120_dpi_starts_3_device_pixels_further_in_and_its_first_table_column_2(
    tmp_path,
):
    branch = ":not(columnview) > listview.view:not(.navigation-sidebar) > row > treeexpander"
    css = classic_gtk4_controls_css(tmp_path, look="2001", dpi=120)
    expander = rule(css, f"{branch} > expander:disabled")

    assert "background-image: var(--device-mark), linear-gradient(@border_shade, @border_shade);" in expander
    assert "background-size: 7.2px 7.2px, 0.8px 0.8px;" in expander
    assert "background-position: 6.4px 4.8px, 5.6px 8px;" in expander
    assert "background-position: 9.6px 8px, 9.6px 0;" in rule(
        css, f"{branch} > indent:not(:first-child):nth-last-child(2)"
    )
    assert "margin-right: -3px;\n  padding-right: 3px;" in rule(
        css, f"{branch} > indent:not(:first-child):nth-last-child(2)"
    )
    assert "transform: translate(2px, -0.4px);" in rule(css, f"{branch} > label")
    assert "transform: translate(1.2px, -0.8px);" in rule(css, "columnview > listview > row > cell:first-child > label")
    assert "translate(2px" not in classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)


def test_tree_rows_at_120_dpi_overlap_one_logical_pixel_of_15_for_an_18_device_pixel_pitch(tmp_path):
    view = ":not(columnview) > listview.view:not(.navigation-sidebar)"
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)

    assert "min-height: 15px;" in rule(css, f"{view} > row")
    assert "margin-bottom: -1px;" in rule(css, f"{view} > row")
    assert "min-width: 15px;" in rule(css, f"{view} > row > treeexpander > expander")


def test_the_gtk4_progress_fill_at_120_dpi_is_19_device_pixels_across_a_16px_bar():
    from gtk_geometry import gtk_progress_120_css

    css = gtk_progress_120_css()

    assert f"background-size: calc(100% - {OVERHANG_X}) 15.2px;" in rule(
        css, "progressbar.horizontal > trough > progress:not(.pulse)"
    )
    assert "background-size: 15.2px 100%;" in rule(css, "progressbar.vertical > trough > progress:not(.pulse)")
    assert "progress { min-height: 16px; }" in css
    assert f"background-position: left calc(100% - {OVERHANG_Y});" in css
    assert "background-size: 100% 100%;" in gtk_progress_120_css(gtk3=True)


def test_the_xp_classic_progress_fill_at_120_dpi_runs_one_device_pixel_nearer_the_far_ring_than_the_98_fill():
    from gtk_geometry import gtk_progress_120_css

    assert "progressbar.horizontal > trough { padding-right: 1px; }" in gtk_progress_120_css(look="2001")
    assert "padding-right" not in gtk_progress_120_css(look="1998")
    assert "padding-right" not in gtk_progress_120_css(look="2001", gtk3=True)


def test_a_plain_horizontal_slider_at_120_dpi_draws_its_channel_on_the_trough_10_device_pixels_below_the_thumb_top(
    tmp_path,
):
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)
    channel = rule(css, "scale.horizontal:not(.marks-before):not(.marks-after) > trough")

    assert "background-position: 0px 10.4px, " in channel
    assert f", calc(100% - 0px - {OVERHANG_X}) 3.2px;" in channel


def test_a_list_at_120_dpi_stops_its_field_and_its_selected_row_at_the_declared_overhang(tmp_path):
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)
    plain = "list:not(.navigation-sidebar):not(.boxed-list):not(.boxed-list-separate)"

    assert f", {FACE_EXTENT};" in rule(css, plain)
    selected = rule(css, f"{plain} > row:selected")
    assert "background-image: linear-gradient(@selected_bg_color, @selected_bg_color);" in selected
    assert f"background-size: {FACE_EXTENT};" in selected


def test_a_standalone_text_area_at_120_dpi_keeps_its_text_off_the_half_pixel_two_logical_pixels_across(tmp_path):
    area = rule(classic_gtk4_controls_css(tmp_path, look="1998", dpi=120), ":not(scrolledwindow) > textview")

    assert "padding: 2px 3px 3px 3px;" in area
    assert f", {FACE_EXTENT};" in area


def test_a_group_box_at_120_dpi_etches_two_device_pixel_rings_8_device_pixels_down_and_gaps_them_under_its_label(
    tmp_path,
):
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)
    group = "frame:not(.view):not(.border-inset):not(.border-outset):not(.border-ridge)"

    assert f"0px 6.4px, 0px 6.4px, 0px calc(100% - 0.8px - {OVERHANG_Y})," in rule(css, group)
    assert f"background-size: calc(100% - 0.8px - {OVERHANG_X}) calc(100% - 0px - {OVERHANG_Y});" in rule(
        css, f"{group} > label"
    )


def test_the_xp_classic_group_caption_at_120_dpi_sits_two_device_pixels_left_and_one_down_of_the_98_caption(tmp_path):
    caption = "frame:not(.view):not(.border-inset):not(.border-outset):not(.border-ridge) > label"

    assert "transform: translate(-1.6px, 0.8px);" in rule(
        classic_gtk4_controls_css(tmp_path, look="2001", dpi=120), caption
    )
    assert "transform" not in rule(classic_gtk4_controls_css(tmp_path, look="1998", dpi=120), caption)


def test_a_held_toggle_at_120_dpi_tiles_the_device_checker_under_two_sunken_rings(tmp_path):
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)
    held = rule(css, "button.text-button.toggle:not(.flat):checked")

    assert held.count("no-repeat") == 8
    assert ", var(--device-checker);" in held
    assert ", 8px 8px;" in held
    assert f'--device-checker: url("{(tmp_path / "scrollbar-checker-120.svg").resolve().as_uri()}");' in css
    assert "transform" not in rule(css, "button.text-button.toggle:not(.flat):checked > label")


def test_a_selected_tab_at_120_dpi_stops_both_edges_a_device_pixel_above_the_page(tmp_path):
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)
    selected = rule(css, "notebook > header.top > tabs > tab:checked")

    assert selected.count("1.6px 0.8px") == 4
    assert f"0px 19.2px, calc(100% - 1.6px - {OVERHANG_X}) 19.2px," in selected


def test_a_status_pane_at_120_dpi_starts_its_single_sunken_ring_two_device_pixels_down_a_full_height_node(tmp_path):
    pane = rule(classic_gtk4_controls_css(tmp_path, look="1998", dpi=120), "statusbar")

    assert "margin-top: 0;" in pane
    assert f"background-position: 0px calc(100% - 0px - {OVERHANG_Y}), calc(100% - 0px - {OVERHANG_X}) 1.6px," in pane


def test_a_selected_tree_label_at_120_dpi_fills_a_quarter_device_pixel_lower_and_half_a_one_narrower_each_side(
    tmp_path,
):
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)
    selected = rule(
        css, ":not(columnview) > listview.view:not(.navigation-sidebar) > row:selected > treeexpander > label"
    )

    assert "background-image: linear-gradient(@selected_bg_color, @selected_bg_color);" in selected
    assert "background-position: 0.4px 0.2px;" in selected
    assert f"background-size: calc(100% - 0.8px - {OVERHANG_X}) calc(100% - 0px - {OVERHANG_Y});" in selected


def test_a_table_at_120_dpi_runs_its_header_band_20_device_pixels_tall_to_the_far_bevel(tmp_path):
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)
    table = rule(css, "columnview:not(.navigation-sidebar)")
    band = f"calc(100% - 3.2px - {OVERHANG_X})"

    assert table.split("background-size: ", 1)[1].startswith(
        f"{band} 0.8px, {band} 0.8px, {band} 12.8px, {band} 0.8px, {band} 0.8px, "
    )
    assert table.split("background-position: ", 1)[1].startswith(
        "1.6px 1.6px, 1.6px 2.4px, 1.6px 3.2px, 1.6px 16px, 1.6px 16.8px, "
    )


def test_the_last_table_heading_at_120_dpi_casts_the_raised_edge_of_the_blank_band_two_device_pixels_across(tmp_path):
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)
    heading = "columnview.view > header > button:not(:active):not(:checked)"

    assert "min-height: 16px;" in rule(css, heading)
    assert "box-shadow: 3.2px 0 0 -1.6px @border_light, 1.6px 0 0 -0.8px @border_bright;" in rule(
        css, f"{heading}:last-child:dir(ltr)"
    )


def test_the_gallery_caption_at_120_dpi_keeps_its_title_where_gtk_lays_it_and_starts_its_icon_two_device_pixels_in(
    tmp_path,
):
    css = classic_gtk4_controls_css(tmp_path, look="1998", dpi=120)

    assert "transform" not in rule(css, "headerbar.chicago95-caption .title")
    assert "transform: translate(-0.4px, -0.2px);" in rule(css, "headerbar.chicago95-caption image")


def test_the_tahoma_menu_bar_at_120_dpi_gives_its_taller_line_one_pixel_of_the_padding_below_it(tmp_path):
    padding = {
        look: rule(classic_gtk4_controls_css(tmp_path, look=look, dpi=120), "menubar > item")
        for look in ("1998", "2000", "2001")
    }

    assert {look: "padding-bottom: 3px;" in body for look, body in padding.items()} == {
        "1998": False,
        "2000": True,
        "2001": True,
    }
