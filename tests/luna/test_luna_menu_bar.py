"""XP ends a menu bar in a white line, under the 19 rows of its titles."""

import chicago95luna as luna
import pytest
from PySide6.QtCore import QSize
from PySide6.QtWidgets import QMenuBar


@pytest.fixture
def menu_bar(qt_app):
    style = luna.LunaStyle()
    bar = QMenuBar()
    bar.setStyle(style)
    bar.setPalette(luna.luna_palette())
    bar.addMenu("&File")
    bar.resize(200, bar.sizeHint().height())
    yield bar
    bar.deleteLater()


def test_menu_bar_is_20_rows_and_only_its_last_is_white(menu_bar):
    image = menu_bar.grab().toImage()
    rows = [image.pixelColor(150, row).name() for row in range(image.height())]

    assert rows == ["#ece9d8"] * 19 + ["#ffffff"]


def test_white_line_runs_under_the_titles(menu_bar):
    image = menu_bar.grab().toImage()

    assert {image.pixelColor(column, 19).name() for column in range(200)} == {"#ffffff"}


@pytest.mark.parametrize(("scale", "rows"), [(1, 20), (1.25, 19), (2, 20)])
def test_menu_bar_of_19_title_rows_gets_its_line_at_every_scale_but_the_measured_120_dpi(scale, rows):
    assert luna.menu_bar_size(QSize(200, 19), scale) == QSize(200, rows)
