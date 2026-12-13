"""The Luna caption row at 120 DPI: Windows XP keeps its 27-pixel buttons on whole device pixels, which the
decoration's logical layout has to name in fifths of a pixel."""

from shutil import copyfile

import pytest
from conftest import REPO
from js_library import call, load_js_library

SCALE = 1.25


@pytest.fixture
def layout(qt_app, tmp_path):
    (tmp_path / "Layout.js").write_text("var values = {}")
    copyfile(REPO / "aurorae/Theme.js", tmp_path / "Theme.js")
    return call(load_js_library(tmp_path / "Theme.js"), "lunaLayoutAt120Dpi")


def test_the_120_dpi_caption_buttons_are_27_pixels_wide_and_2_apart(layout):
    assert [
        layout[key] * SCALE
        for key in ("buttonWidthMinimize", "buttonWidthMaximizeRestore", "buttonWidthClose", "buttonSpacing")
    ] == pytest.approx([27, 27, 27, 2])


def test_the_120_dpi_frame_paints_598_pixels_around_a_472_pixel_client_before_a_transparent_remainder(layout):
    frame_width = (layout["borderLeft"] + 472 + layout["borderRight"]) * SCALE
    painted_width = frame_width - layout["frameRemainderRight"] * SCALE

    assert (frame_width, painted_width) == pytest.approx((598.75, 598))


def test_the_120_dpi_artwork_spans_478_logical_pixels_which_round_up_to_the_598_native_ones(layout):
    import math

    artwork_width = layout["borderLeft"] + 472 + layout["borderRight"] - layout["frameArtworkMarginRight"]

    assert (artwork_width, math.ceil(artwork_width * SCALE)) == (478, 598)


def test_the_120_dpi_caption_buttons_start_6_rows_down_and_end_6_pixels_inside_the_painted_frame(layout):
    painted_width = (layout["borderLeft"] + 472 + layout["borderRight"] - layout["frameRemainderRight"]) * SCALE
    close_right = (layout["borderLeft"] + 472 + layout["borderRight"] - layout["titleEdgeRight"]) * SCALE
    button_top = (layout["titleEdgeTop"] + layout["buttonMarginTop"]) * SCALE

    assert (painted_width - close_right, button_top) == pytest.approx((6, 6))


def test_the_120_dpi_caption_text_starts_4_rows_down_4_pixels_after_the_20_pixel_icon_at_6(layout):
    icon_left = layout["titleEdgeLeft"] * SCALE
    text_left = icon_left + 20 + layout["titleBorderLeft"] * SCALE

    assert (icon_left, text_left, layout["titleEdgeTop"] * SCALE) == pytest.approx((6, 30, 4))
