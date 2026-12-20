"""96 DPI colours from the SP1 search well and archived All Programs capture."""

import subprocess
import sys

import pytest
from chicago95aeromenu import AeroMenu
from conftest import REPO
from PIL import Image, ImageChops
from PySide6.QtCore import QPoint
from PySide6.QtGui import QIcon, QImage, QPainter
from PySide6.QtWidgets import QFrame, QLabel, QStyleFactory
from reference import qimage_to_pil, screenshot


@pytest.fixture
def menu(qt_app, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    (tmp_path / "chicago95rc").write_text("[Animations]\nANIM_MENUS=none\n")
    widget = AeroMenu([], lambda _: None, QIcon.fromTheme, {}, "Demo")
    toggle_style = QStyleFactory.create("Fusion")
    toggle_style.setParent(widget.toggle)
    widget.toggle.setStyle(toggle_style)
    widget.show()
    qt_app.processEvents()
    yield widget
    widget.close()


def test_search_placeholder_ink_reaches_sp1_gray_109(menu):
    menu.search.clearFocus()
    image = qimage_to_pil(menu.search.grab().toImage()).convert("RGB")
    assert tuple(low for low, _ in image.crop((5, 2, 170, 20)).getextrema()) == (109, 109, 109)


def test_program_pane_rim_over_blue_matches_native_at_the_first_straight_edge(menu):
    menu.toggle.click()
    pane = menu.findChild(QFrame, "programs")
    corner = pane.mapTo(menu, QPoint())
    image = menu.grab().toImage()

    backdrop = QImage(image.size(), QImage.Format_RGB32)
    backdrop.fill("#4395d1")
    with QPainter(backdrop) as painter:
        painter.drawImage(0, 0, image)
    assert backdrop.pixelColor(corner + QPoint(-1, 5)).name() == "#405566"


def test_back_selection_is_within_1_level_of_all_27_native_scanlines(menu, qt_app):
    menu.toggle.click()
    menu.toggle.setFocus()
    qt_app.processEvents()
    button = menu.toggle.geometry()
    x = button.right() - 34
    parent = qimage_to_pil(menu.toggle.parentWidget().grab().toImage())
    actual = parent.crop((x, button.top() - 2, x + 3, button.bottom() + 3)).convert("RGB")
    native = screenshot("themes/win7/start-menu/programs-selection")
    # TODO: the native bitmap's ramp kinks by one level on rows 6 and 17, which a smooth gradient cannot follow.
    assert max(ImageChops.difference(actual, native).tobytes()) <= 1


def test_expanded_capture_shows_eight_rows_of_the_default_programs_icon(tmp_path):
    subprocess.run(
        [
            sys.executable,
            str(REPO.parent / "tests/visual/render_start_menu.py"),
            str(REPO.parent / "tests/references/themes/win7/manifest.json"),
            str(tmp_path),
        ],
        check=True,
        timeout=30,
    )
    with Image.open(tmp_path / "programs-popup.png") as popup:
        edge = popup.convert("RGB").crop((4, 4, 5, 24))
    assert ImageChops.invert(edge).getbbox() == (0, 3, 1, 11)


def test_search_lens_midpoint_matches_the_sp1_blue_rim(menu):
    lens = menu.search.findChild(QLabel).pixmap().toImage()
    assert lens.pixelColor(6, 7).name() == "#397cc0"


def test_top_of_search_lens_covers_two_columns_at_half_ink(menu):
    lens = menu.search.findChild(QLabel).pixmap().toImage()
    assert [x for x in range(lens.width()) if lens.pixelColor(x, 2).alpha() >= 128] == [9, 10]
