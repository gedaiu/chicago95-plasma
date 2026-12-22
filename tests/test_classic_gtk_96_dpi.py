import pytest
from classic_input_geometry import classic_password_character
from gtk_inputs import (
    classic_checkbox_svg,
    nt_caption_title_css,
    nt_group_title_css,
    progress_trailing_inset,
    xp_field_font_css,
)
from gtk_tree import xp_classic_gtk4_view_origin_css


@pytest.mark.parametrize(("look", "dpi"), [("1995", 96), ("2000", 96), ("2001", 120)])
def test_only_xp_classic_at_96_dpi_moves_the_gtk4_view_origin(look, dpi):
    assert xp_classic_gtk4_view_origin_css(look, dpi) == ""


@pytest.mark.parametrize(("look", "dpi"), [("1995", 96), ("2000", 96), ("2001", 120)])
def test_only_xp_classic_at_96_dpi_links_the_field_strike(look, dpi):
    assert xp_field_font_css(look, dpi) == ""


@pytest.mark.parametrize(("look", "dpi"), [("1995", 96), ("1998", 96), ("2000", 120), ("2001", 120)])
def test_only_2000_and_xp_classic_at_96_dpi_set_a_caption_in_the_bold_tahoma_strike(look, dpi):
    assert nt_caption_title_css(look, dpi) == ""


@pytest.mark.parametrize("look", ["2000", "2001"])
def test_a_gtk_caption_of_2000_and_xp_classic_at_96_dpi_is_set_in_the_bold_tahoma_strike(look):
    assert nt_caption_title_css(look, 96) == (
        "headerbar.titlebar .title, .titlebar.default-decoration .title "
        '{ font-family: "Chicago95 Windows XP Tahoma 96 DPI", "Chicago95 Windows 2000 Tahoma", Tahoma; }\n'
    )


def test_xp_classic_at_96_dpi_starts_a_gtk4_tree_4_pixels_in_and_a_first_cell_6():
    sheet = xp_classic_gtk4_view_origin_css("2001", 96)
    assert (
        ":not(columnview) > listview.view:not(.navigation-sidebar) { padding-left: 4px; }" in sheet,
        "columnview > listview > row > cell:first-child { padding-left: 6px; }" in sheet,
        "background-size: 9px 9px, 1px 1px;" in sheet,
    ) == (True, True, True)


def test_xp_classic_at_96_dpi_links_its_tahoma_strike_into_an_entry():
    assert xp_field_font_css("2001", 96) == 'entry { font-family: "Chicago95 Windows XP Tahoma 96 DPI", Tahoma; }\n'


@pytest.mark.parametrize(
    ("look", "dpi", "inset"), [("1995", 96, 3), ("2000", 96, 3), ("2001", 120, 3), ("2001", 96, 2)]
)
def test_a_full_progress_bar_stops_its_last_block_before_the_trough_edge(look, dpi, inset):
    assert progress_trailing_inset(look, dpi) == inset


def test_xp_group_title_drops_a_row_without_resetting_the_side_margins():
    assert nt_group_title_css("frame", "2001", 96, gtk3=False) == (
        "frame > label { margin-top: 1px; margin-bottom: -1px; }\n"
    )


@pytest.mark.parametrize(("look", "checks"), [("2000", "M0 0h1v1H0zM1 1h1v1H1z"), ("2001", "M1 0h1v1H1zM0 1h1v1H0z")])
def test_mixed_check_box_checker_starts_on_the_looks_pixel(look, checks):
    _size, artwork = classic_checkbox_svg(look, "mixed")
    assert checks in artwork


@pytest.mark.parametrize(
    ("look", "gtk", "mask"),
    [("1995", True, "*"), ("luna", True, "\u2022"), ("luna", False, "\u25cf"), ("2001", True, "\u25cf")],
)
def test_password_mask_character_of_the_look(look, gtk, mask):
    assert classic_password_character(look, gtk=gtk) == mask
