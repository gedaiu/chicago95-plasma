"""The window decoration's title gradient: GDI's own ramp, a colour to a column, at any window width."""

import pytest
from aurorae_model import build_theme
from chicago95ui import gdi_blend_row
from conftest import REPO
from js_library import call, load_js_library
from PySide6.QtGui import QColor
from PySide6.QtSvg import QSvgRenderer


@pytest.fixture(scope="module")
def layout(qt_app, tmp_path_factory):
    folder = tmp_path_factory.mktemp("theme-js")
    (folder / "Theme.js").write_text((REPO / "aurorae/Theme.js").read_text())
    (folder / "Layout.js").write_text(".pragma library\nvar values = {};\n")
    return load_js_library(folder / "Theme.js")


@pytest.mark.parametrize("width", [0, -40])
def test_a_title_too_narrow_for_a_ramp_has_no_columns(layout, width):
    assert call(layout, "titleRamp", [10, 36, 106], [166, 202, 240], width) == []


@pytest.mark.parametrize("width", [1, 37, 400, 1846])
@pytest.mark.parametrize(
    ("start", "end"), [("#0a246a", "#a6caf0"), ("#808080", "#c0c0c0"), ("#ffffff", "#000000"), ("#000080", "#000080")]
)
def test_title_ramp_has_the_columns_of_gdi_gradient_fill(layout, start, end, width):
    first, last = QColor(start), QColor(end)
    row = gdi_blend_row(first, last, width)
    columns = call(layout, "titleRamp", list(first.getRgb()[:3]), list(last.getRgb()[:3]), width)
    assert columns == [row.pixelColor(column, 0).name() for column in range(width)]


@pytest.mark.parametrize(("bevel", "has_ramp"), [("1995", False), ("1998", False), ("2000", True)])
def test_only_the_2000_artwork_asks_for_the_gdi_ramp(qt_app, tmp_path, bevel, has_ramp):
    build_theme(tmp_path, bevel)
    assert QSvgRenderer(str(tmp_path / "decoration.svg")).elementExists("gdi-title-ramp") == has_ramp
