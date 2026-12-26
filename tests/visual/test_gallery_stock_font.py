import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "gallery"))
from render import stock_control_font  # noqa: E402


@pytest.mark.parametrize(("look", "scale"), (("aero", 1.5), ("1995", 1), ("luna", 1.5)))
def test_no_stock_font_outside_the_measured_captures(look, scale):
    assert stock_control_font(look, scale) is None


def test_windows_7_gallery_at_96_dpi_sends_default_gui_font():
    assert stock_control_font("aero", 1) == ("Chicago95 Windows 98", 8.25)
