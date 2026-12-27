import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "gallery"))
from render import stock_control_font  # noqa: E402


@pytest.mark.parametrize(("look", "scale"), (("aero", 1.5), ("1995", 1), ("luna", 1.5)))
def test_no_stock_font_outside_the_measured_captures(look, scale):
    assert stock_control_font(look, scale) is None


@pytest.mark.parametrize("look", ("1998", "2000", "2001", "luna"))
def test_windows_98_to_xp_galleries_draw_the_bitmap_ms_sans_serif(look):
    assert stock_control_font(look, 1) == ("Chicago95 Windows 98", 8.25)


def test_windows_7_gallery_draws_the_outline_microsoft_sans_serif():
    assert stock_control_font("aero", 1) == ("Chicago95 Windows 7 MS Sans Serif", 8.25)
