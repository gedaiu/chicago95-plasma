"""GTK 4's window buttons drawn as the 9x ones: a 16x14 face with the decoration's own glyphs, centred in the bar."""

import base64
import re

import gtk_header
import pytest
from conftest import run_bash_with_steps
from PySide6.QtCore import QByteArray
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

CLOSE_GLYPH = {
    (4, 3), (5, 3), (10, 3), (11, 3),
    (5, 4), (6, 4), (9, 4), (10, 4),
    (6, 5), (7, 5), (8, 5), (9, 5),
    (7, 6), (8, 6),
    (6, 7), (7, 7), (8, 7), (9, 7),
    (5, 8), (6, 8), (9, 8), (10, 8),
    (4, 9), (5, 9), (10, 9), (11, 9),
}  # fmt: skip


def rule_body(css, selector):
    """Every declaration the sheet gives the selector, in order."""
    rules = re.findall(r"([^{}]+)\{([^}]*)\}", css)
    return "".join(body for selectors, body in rules if selector in (name.strip() for name in selectors.split(",")))


def face_image(css, selector):
    data = re.search(r"data:image/svg\+xml;base64,([A-Za-z0-9+/=]+)", rule_body(css, selector)).group(1)
    image = QImage(16, 14, QImage.Format_ARGB32)
    image.fill(0)
    painter = QPainter(image)
    QSvgRenderer(QByteArray(base64.b64decode(data))).render(painter)
    painter.end()
    return image


def glyph_pixels(image):
    """The black pixels inside the bevel: the outer black line is the frame, not the glyph."""
    return {
        (x, y) for x in range(2, 14) for y in range(2, 12) if image.pixelColor(x, y) == QColor("#000000")
    }  # fmt: skip


@pytest.fixture(scope="module")
def css():
    return gtk_header.caption_css("#C0C0C0", "#DFDFDF", "#808080", "#000000")


def test_a_window_button_paints_one_16_by_14_face_centred_in_the_bar(css):
    body = rule_body(css, "headerbar windowcontrols.end > button")

    assert ("background-size: 16px 14px;" in body, "background-position: center;" in body) == (True, True)


@pytest.mark.parametrize(
    "colours",
    (
        ("#C0C0C0", "#DFDFDF", "#808080", "#000000"),
        ("#D4D0C8", "#D4D0C8", "#808080", "#404040"),
    ),
    ids=("9x", "nt"),
)
def test_120_dpi_caption_assets_fit_each_toolkits_rendering_grid(tmp_path, colours):
    gtk3 = gtk_header.caption_css(*colours, tmp_path, dpi=120, gtk4=False)
    gtk4 = gtk_header.caption_css(*colours, tmp_path, dpi=120, gtk4=True)
    insets = {
        "minimize": "3 3",
        "maximize": "4 3",
        "close": "2 3",
        "restore": "1 1",
        "maximized-minimize": "0 1",
        "maximized-close": "4 1",
    }
    for name, inset in insets.items():
        for state in ("normal", "pressed", "disabled"):
            asset3 = tmp_path / f"{name}-{state}@2x.svg"
            svg3 = asset3.read_text()
            assert 'width="40" height="40" viewBox="0 0 25 25"' in svg3
            assert f'<g shape-rendering="crispEdges" transform="translate({inset})">' in svg3
            assert 'width="21" height="19" fill=' in svg3
            assert asset3.as_uri() in gtk3
    for kind in ("minimize", "maximize", "close", "restore"):
        for state in ("normal", "pressed", "disabled"):
            asset4 = tmp_path / f"{kind}-{state}-device.svg"
            assert 'width="21" height="19" viewBox="0 0 21 19"' in asset4.read_text()
            assert asset4.as_uri() in gtk4
    cell = rule_body(gtk3, "headerbar button.titlebutton")
    assert ("min-width: 20px;" in cell, "min-height: 20px;" in cell) == (True, True)
    assert ("background-size: 20px 20px;" in cell, "background-position: left top;" in cell) == (True, True)
    assert "-gtk-scaled(" not in gtk3
    assert not list(tmp_path.glob("*.png"))
    cell = rule_body(gtk4, "headerbar windowcontrols.end > button")
    assert "min-width: 17px;" in cell
    assert "background-size: 16.8px 15.2px;" in cell
    assert f"background-position: 0 {gtk_header.DEVICE_FACE_TOP_120 / 1.25:g}px;" in cell
    assert "transform: translate(" not in gtk3


def test_gtk3_caption_cells_at_120_dpi_start_on_the_four_pixel_grid_with_the_faces_at_native_device_pixels():
    assert gtk_header.gtk3_caption_cells_120(False) == {
        "close": ((-20, 0), (2, 3)),
        "maximize": ((-40, -20), (4, 3)),
        "minimize": ((-56, -36), (3, 3)),
    }
    assert gtk_header.gtk3_caption_cells_120(True) == {
        "close": ((-20, 0), (4, 1)),
        "maximize": ((-36, -16), (1, 1)),
        "minimize": ((-52, -32), (0, 1)),
    }


@pytest.mark.parametrize("maximized", (False, True))
def test_gtk3_caption_margins_at_120_dpi_join_the_cells_under_the_header_bars_6px_spacing(maximized):
    sheet = (gtk_header.CAPTION_STYLES / "gtk3-120.css").read_text()
    cells = gtk_header.gtk3_caption_cells_120(maximized)
    adjacent = "headerbar.titlebar button.titlebutton + button.titlebutton"
    window = "window.maximized " if maximized else ""
    expected = {
        "maximize": cells["maximize"][0][0] - cells["minimize"][0][1] - 6,
        "close": cells["close"][0][0] - cells["maximize"][0][1] - 6,
    }
    for kind, margin in expected.items():
        specific = rule_body(sheet, f"{window}{adjacent}.{kind}:dir(ltr)") or rule_body(
            sheet, f"{adjacent}.{kind}:dir(ltr)"
        )
        body = specific or rule_body(sheet, f"{adjacent}:dir(ltr)")
        assert f"margin-left: {margin}px;" in body


def test_gtk3_frame_at_120_dpi_takes_four_logical_pixels_a_side_with_rings_one_device_pixel_in_two_at_the_top():
    css = gtk_header.gtk3_frame_css("#C0C0C0", "#DFDFDF", "#808080", "#000000", dpi=120)
    decoration = rule_body(css, f"{gtk_header.restored_csd(False)} > decoration")
    assert ("padding: 3px;" in decoration, "border: 1px solid transparent;" in decoration) == (True, True)
    assert "background-origin: border-box;" in decoration
    assert (
        "background-position: 1px 0, 0 1.5px, 1px 1.5px, 1px 1.5px, 1.5px 0, 0 2.5px, 1.5px 2.5px, 1.5px 2.5px, "
        "1px 1.5px;" in decoration
    )
    assert (
        "background-size: calc(100% - 2px) 100%, 100% calc(100% - 2.5px), calc(100% - 2px) 1px, "
        "0.5px calc(100% - 2.5px), calc(100% - 3px) 100%, 100% calc(100% - 4px), calc(100% - 3px) 0.5px, "
        "1px calc(100% - 4px), calc(100% - 2px) calc(100% - 2.5px);" in decoration
    )
    assert (
        "linear-gradient(to bottom, transparent calc(100% - 1.5px), #000000 calc(100% - 1.5px), "
        "#000000 calc(100% - 1px), transparent calc(100% - 1px))" in decoration
    )


def test_gtk3_title_row_at_120_dpi_is_25_device_pixels_with_a_23_pixel_band_under_one_frame_row():
    css = gtk_header.gtk3_frame_css("#C0C0C0", "#DFDFDF", "#808080", "#000000", dpi=120)
    row = rule_body(css, "window.csd headerbar.titlebar")
    assert ("min-height: 20px;" in row, "padding-right: 0;" in row, "padding-top: 0;" in row) == (True, True, True)
    band = rule_body(css, f"{gtk_header.restored_csd(False)} headerbar.titlebar")
    assert "background-size: calc(100% - 55.2px) 18px, 100% 18px;" in band
    assert "background-position: 0 1px, 0 1px;" in band


def test_gtk3_frame_at_96_dpi_keeps_its_four_pixel_inset_rings():
    css = gtk_header.gtk3_frame_css("#C0C0C0", "#DFDFDF", "#808080", "#000000")
    decoration = rule_body(css, f"{gtk_header.restored_csd(False)} > decoration")
    assert ("padding: 4px;" in decoration, "border: none;" in decoration) == (True, True)
    assert "inset 1px 0 #DFDFDF" in decoration


def test_the_close_button_draws_the_decorations_x_on_the_face(qt_app, css):
    assert glyph_pixels(face_image(css, "headerbar windowcontrols.end > button.close")) == CLOSE_GLYPH


def test_a_pressed_close_button_draws_its_x_one_pixel_down_and_right(qt_app, css):
    shifted = {(x + 1, y + 1) for x, y in CLOSE_GLYPH}

    assert glyph_pixels(face_image(css, "headerbar windowcontrols.end > button.close:active")) == shifted


@pytest.mark.parametrize(
    "selector", ("headerbar button.titlebutton.close", "headerbar windowcontrols.end > button.close")
)
@pytest.mark.parametrize("state", (":disabled", ":backdrop:disabled"))
def test_a_disabled_close_button_draws_an_etched_x(qt_app, css, selector, state):
    image = face_image(css, selector + state)
    highlight = {(x + 1, y + 1) for x, y in CLOSE_GLYPH} - CLOSE_GLYPH
    assert all(image.pixelColor(x, y) == QColor("#808080") for x, y in CLOSE_GLYPH)
    assert all(image.pixelColor(x, y) == QColor("#FFFFFF") for x, y in highlight)


def test_a_maximized_window_shows_the_restore_glyph_on_its_maximize_button(qt_app, css):
    image = face_image(css, "window.maximized headerbar windowcontrols.end > button.maximize")

    assert image.pixelColor(5, 2) == QColor("#000000")


def test_the_face_takes_the_looks_face_colour(qt_app):
    css = gtk_header.caption_css("#D4D0C8", "#D4D0C8", "#808080", "#404040")

    assert face_image(css, "headerbar windowcontrols.end > button.close").pixelColor(2, 11).name() == "#d4d0c8"


def test_the_themes_symbolic_glyph_is_hidden_behind_the_drawn_face(css):
    assert "opacity: 0;" in rule_body(css, "headerbar windowcontrols.end > button > image")


def test_the_classic_title_bar_block_carries_the_9x_window_buttons_into_gtk_4(tmp_path):
    lines = run_bash_with_steps(
        tmp_path,
        'SETUP_DECORATION=classic; write_gtk_titlebar_css "#000080" "#808080" "#C0C0C0"; cat ~/.config/gtk-4.0/gtk.css',
    )

    assert "headerbar windowcontrols.end > button.close:active" in "\n".join(lines)


def test_the_hidden_glyph_loses_libadwaitas_padding_so_the_button_is_only_as_wide_as_its_face(css):
    assert "padding: 0;" in rule_body(css, "headerbar windowcontrols.end > button > image")


def test_an_unfocused_header_keeps_its_buttons_at_full_strength(css):
    assert "filter: none;" in rule_body(css, "headerbar:backdrop > windowhandle")


def test_an_unfocused_headers_raised_buttons_keep_black_labels(css):
    assert "color: #000000;" in rule_body(css, "window:backdrop headerbar button:not(.flat):not(:disabled) label")


@pytest.fixture(scope="module")
def strip():
    return gtk_header.header_css("#000080,#1084D0", "#808080,#C0C0C0", "#C0C0C0", "#C0C0C0")


def test_a_gnome_header_paints_the_active_title_colours_in_an_18px_strip_above_its_toolbar(strip):
    body = rule_body(strip, gtk_header.STRIP)

    assert (
        "linear-gradient(to right, #000080, #1084D0)" in body,
        "background-size: 100% 18px;" in body,
        "background-color: #C0C0C0;" in body,
    ) == (True, True, True)


def test_an_unfocused_gnome_header_paints_the_inactive_title_colours(strip):
    body = rule_body(strip, f"window:backdrop {gtk_header.STRIP}")

    assert "linear-gradient(to right, #808080, #C0C0C0)" in body


def test_the_sidebars_strip_keeps_the_start_colour_so_the_gradient_runs_on_without_a_seam(strip):
    assert "linear-gradient(to right, #000080, #000080)" in rule_body(strip, f".sidebar-pane {gtk_header.STRIP}")


def test_the_window_buttons_rise_from_the_toolbar_into_the_strip(strip):
    assert "margin-top: -20px;" in rule_body(strip, f"{gtk_header.STRIP} windowcontrols")


def test_the_window_title_rises_into_the_strip_in_white(strip):
    assert "color: #FFFFFF;" in rule_body(strip, f"{gtk_header.STRIP} windowtitle > .title")


def test_an_unfocused_windows_title_takes_the_inactive_title_text_colour(strip):
    assert "color: #C0C0C0;" in rule_body(strip, f"window:backdrop {gtk_header.STRIP} windowtitle > .title")


def test_an_unfocused_toolbar_view_keeps_its_header_at_full_strength(strip):
    assert "filter: none;" in rule_body(strip, "toolbarview > .top-bar:backdrop > windowhandle")


@pytest.fixture(scope="module")
def address():
    return gtk_header.path_bar_css("#DFDFDF", "#808080", "#000000")


def test_gnome_files_path_bar_is_a_sunken_white_address_field(address):
    body = rule_body(address, ".nautilus-pathbar")

    assert (
        "background-color: #FFFFFF;" in body,
        "border-color: #808080 #FFFFFF #FFFFFF #808080;" in body,
        "box-shadow: inset 1px 1px #000000, inset -1px -1px #DFDFDF;" in body,
    ) == (True, True, True)


def test_the_folders_in_the_address_field_are_flat_text_with_even_padding(address):
    body = rule_body(address, ".nautilus-pathbar .nautilus-path-button")

    assert ("margin: 0;" in body, "padding: 0 3px;" in body, "box-shadow: none;" in body) == (True, True, True)


def test_every_folder_name_in_the_address_field_is_plain_black_text(address):
    body = rule_body(address, ".nautilus-pathbar .nautilus-path-button label")

    assert ("font-weight: normal;" in body, "color: #000000;" in body) == (True, True)


def test_flat_toolbar_buttons_under_the_strip_draw_black_not_the_title_bars_white(strip):
    body = rule_body(strip, f"{gtk_header.STRIP} button.flat:not(:disabled) image")

    assert "color: #000000;" in body


def test_a_flat_menu_buttons_arrow_under_the_strip_draws_black(strip):
    assert "color: #000000;" in rule_body(strip, f"{gtk_header.STRIP} menubutton.flat > button:not(:disabled) arrow")


def test_a_lifted_window_buttons_face_sits_2px_under_the_strips_top(strip):
    assert "background-position: center 2px;" in rule_body(strip, f"{gtk_header.STRIP} windowcontrols > button")


def test_a_flat_split_buttons_arrow_under_the_strip_draws_black(strip):
    selector = f"{gtk_header.STRIP} splitbutton.flat > menubutton > button:not(:disabled) arrow"

    assert "color: #000000;" in rule_body(strip, selector)


@pytest.fixture(scope="module")
def frame():
    return gtk_header.frame_css("#C0C0C0", "#DFDFDF", "#808080", "#000000")


def test_a_self_drawn_window_gets_the_raised_9x_frame(frame):
    body = rule_body(frame, "window.csd")

    assert (
        "border-color: #DFDFDF #000000 #000000 #DFDFDF;" in body,
        "box-shadow: inset 1px 1px #FFFFFF, inset -1px -1px #808080, 0 0 3px 3px transparent;" in body,
        "padding: 3px;" in body,
        "border-radius: 0;" in body,
    ) == (True, True, True, True)


@pytest.fixture(scope="module")
def device_frame():
    return gtk_header.frame_css("#C0C0C0", "#DFDFDF", "#808080", "#000000", dpi=120)


def test_a_self_drawn_window_at_120_dpi_stacks_two_rings_of_one_device_pixel_inside_its_declared_overhang(device_frame):
    body = rule_body(device_frame, "window.csd")
    across, down = "var(--frame-overhang-x, 0px)", "var(--frame-overhang-y, 0px)"

    assert "border: none;" in body
    assert "padding: 3px 4px 4px 3px;" in body
    assert "box-shadow: 0 0 3px 3px transparent;" in body
    assert "background-color: transparent;" in body
    assert (
        "background-image: linear-gradient(#000000, #000000), linear-gradient(#000000, #000000), "
        "linear-gradient(#DFDFDF, #DFDFDF), linear-gradient(#DFDFDF, #DFDFDF), "
        "linear-gradient(#808080, #808080), linear-gradient(#808080, #808080), "
        "linear-gradient(#FFFFFF, #FFFFFF), linear-gradient(#FFFFFF, #FFFFFF), "
        "linear-gradient(#C0C0C0, #C0C0C0);"
    ) in body
    assert (
        f"background-position: 0 calc(100% - {down}), calc(100% - {across}) 0, 0 0, 0 0, "
        f"0 calc(100% - 0.8px - {down}), calc(100% - 0.8px - {across}) 0, 0 0.8px, 0.8px 0, 0 0;"
    ) in body
    assert body.count(f"calc(100% - {across}) 0.8px, 0.8px calc(100% - {down})") == 4


def test_a_self_drawn_window_at_120_dpi_starts_its_content_on_the_fourth_device_pixel(device_frame):
    assert "transform: translate(0.2px, 0.2px);" in rule_body(device_frame, "window.csd > *")
    assert "transform: none;" in rule_body(device_frame, "window.csd.maximized > *")


def test_a_caption_at_120_dpi_is_a_23_device_pixel_band_whose_gradient_ends_69_before_its_far_edge(device_frame):
    body = rule_body(device_frame, "window.csd headerbar.titlebar.chicago95-caption:backdrop")

    assert "background-size: calc(100% - 55.2px) 18.4px, 100% 18.4px;" in body
    assert "background-color: transparent;" in body
    assert "border-bottom: none;" in body
    assert "padding-bottom: 1px;" in body


def test_a_maximized_window_at_120_dpi_fills_its_whole_face(device_frame):
    body = rule_body(device_frame, "window.csd.maximized")

    assert "background-image: none;" in body
    assert "background-color: #C0C0C0;" in body


def test_a_maximized_window_loses_its_frame(frame):
    assert "padding: 0;" in rule_body(frame, "window.csd.maximized")


def test_the_sidebars_header_is_as_tall_as_the_contents(strip):
    assert "min-height: 31px;" in rule_body(strip, gtk_header.STRIP)


def test_a_toolbar_button_is_a_22px_square_centred_in_the_31px_row(strip):
    body = rule_body(strip, f"{gtk_header.STRIP} button.image-button")

    assert ("min-width: 22px;" in body, "min-height: 22px;" in body, "margin: 4px 0;" in body) == (True, True, True)


def test_the_lifted_title_fills_exactly_the_18px_strip_of_a_31px_row(strip):
    body = rule_body(strip, f"{gtk_header.STRIP} windowtitle")

    assert ("margin-top: -20px;" in body, "margin-bottom: 33px;" in body) == (True, True)


def test_the_lifted_window_buttons_give_back_their_50px_in_the_toolbar_row(strip):
    assert "margin-left: -50px;" in rule_body(strip, f"{gtk_header.STRIP} windowcontrols.end")


def test_the_lifted_window_icon_gives_back_its_20px_in_the_toolbar_row(strip):
    assert "margin-right: -20px;" in rule_body(strip, f"{gtk_header.STRIP} windowcontrols.start")


def test_header_text_is_11px_whatever_the_desktops_font_dpi(strip):
    assert "font-size: 11px;" in rule_body(strip, f"{gtk_header.STRIP} label")


def test_every_arrow_in_the_toolbar_is_black(strip):
    assert "color: #000000;" in rule_body(strip, f"{gtk_header.STRIP} arrow")


def test_setup_writes_the_classic_frame_on_each_toolkits_decoration_node(tmp_path):
    gtk3, gtk4 = run_bash_with_steps(
        tmp_path,
        'SETUP_DECORATION=classic; SETUP_DPI=96; write_gtk_titlebar_css "#000080" "#808080" "#C0C0C0"; '
        "grep 'window.csd.*> decoration {' ~/.config/gtk-3.0/gtk.css; "
        "grep '^window.csd, window.csd:backdrop {' ~/.config/gtk-4.0/gtk.css",
    )

    assert ":not(.maximized)" in gtk3
    assert gtk4 == "window.csd, window.csd:backdrop {"


def test_the_window_buttons_keep_their_16_by_14_size_among_the_squared_toolbar_buttons(strip):
    assert "min-width: 16px;" in rule_body(strip, f"{gtk_header.STRIP} windowcontrols > button.image-button")


def test_the_split_buttons_arrow_names_its_icon_so_a_focused_window_draws_it(strip):
    assert "pan-down-symbolic" in rule_body(strip, f"{gtk_header.SPLIT_ARROW} > arrow")


def test_the_view_split_button_is_squared_like_the_other_toolbar_buttons(strip):
    assert "min-width: 22px;" in rule_body(strip, f"{gtk_header.STRIP} splitbutton > button")


def test_the_address_field_drops_libadwaitas_inner_padding(address):
    assert "padding-top: 0;" in rule_body(address, ".nautilus-pathbar button")


def test_the_split_button_takes_the_rows_gap_around_both_its_halves(strip):
    assert "margin: 4px 0;" in rule_body(strip, f"{gtk_header.STRIP} splitbutton")


def test_the_split_buttons_halves_have_no_gap_of_their_own(strip):
    assert "margin: 0;" in rule_body(strip, gtk_header.SPLIT_ARROW)


def test_the_search_fields_filter_button_stays_inside_the_fields_height(strip):
    assert "min-height: 0;" in rule_body(strip, f"{gtk_header.STRIP} .nautilus-query-editor button.image-button")


def test_the_location_entry_is_the_same_sunken_field_as_the_address_bar(address):
    body = rule_body(address, f"{gtk_header.STRIP} entry")

    assert ("margin: 4px 0;" in body, "background-color: #FFFFFF;" in body) == (True, True)


def test_the_current_folders_heading_label_is_regular_weight_like_the_rest(address):
    assert "font-weight: normal;" in rule_body(address, ".nautilus-pathbar .nautilus-path-button label.heading")


def test_the_toolbar_reaches_the_panes_edges_like_the_sidebars_selected_row(strip):
    assert "padding-left: 0;" in rule_body(strip, gtk_header.STRIP)


def test_the_button_after_the_lifted_icon_takes_back_libadwaitas_6px_gap(strip):
    assert "margin-left: -6px;" in rule_body(strip, f"{gtk_header.STRIP} windowcontrols.start + button")


def test_the_button_before_the_lifted_window_buttons_takes_back_libadwaitas_6px_gap(strip):
    assert "margin-right: -6px;" in rule_body(strip, f"{gtk_header.STRIP} box.end > :nth-last-child(2)")


@pytest.fixture(scope="module")
def details():
    return gtk_header.list_view_css()


def test_the_list_views_column_headers_start_at_the_views_left_edge(details):
    assert "padding-left: 0;" in rule_body(details, ".nautilus-list-view columnview")


def test_the_list_views_rows_lose_the_inset_that_matched_the_old_padding(details):
    assert "margin-left: 0;" in rule_body(details, ".nautilus-list-view columnview > listview > row")


def test_files_stacked_top_bars_lose_libadwaitas_3px_so_both_headers_start_together(strip):
    assert "padding-top: 0;" in rule_body(strip, "toolbarview > .top-bar .collapse-spacing")


def test_the_sidebars_buttons_are_inset_6px_like_its_selected_row(strip):
    assert "padding-left: 6px;" in rule_body(strip, f".sidebar-pane {gtk_header.STRIP}")


def test_the_location_entrys_clear_icon_is_16px_so_it_keeps_the_row_at_the_fields_height(strip):
    assert "-gtk-icon-size: 16px;" in rule_body(strip, f"{gtk_header.STRIP} entry > image")


def test_the_stretched_location_entry_keeps_the_address_fields_height(strip):
    assert "margin: 5px 0;" in rule_body(strip, f"{gtk_header.STRIP} .linked > entry")


def test_gtk4_caption_buttons_at_120_dpi_follow_the_frame_overhang_and_close_their_quarter_pixel_gaps(tmp_path):
    gtk4 = gtk_header.caption_css("#C0C0C0", "#DFDFDF", "#808080", "#000000", tmp_path, dpi=120, gtk4=True)
    controls = "headerbar windowcontrols.end"
    assert "transform: translateX(0.6px);" in rule_body(gtk4, controls)
    assert "transform: translateX(calc(1.2px - var(--frame-overhang-x, 0px)));" in rule_body(
        gtk4, f"window:not(.maximized) {controls}"
    )
    assert "transform: translateX(0.6px);" in rule_body(gtk4, f"{controls} > button.maximize")
    assert "transform: translateX(0.8px);" in rule_body(gtk4, f"{controls} > button.minimize")
    assert "transform:" not in rule_body(gtk4, f"{controls} > button.close")
