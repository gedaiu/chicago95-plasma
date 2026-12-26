"""The screen resolution page's monitor, measured on the Windows 7 VM's 102 by 76 picture."""

import pytest
from conftest import REPO
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

SIZE = (102, 76)


@pytest.fixture
def picture(qt_app):
    image = QImage(*SIZE, QImage.Format_RGB32)
    image.fill(Qt.white)
    painter = QPainter(image)
    QSvgRenderer(str(REPO / "data/control-panel/aero-resolution-monitor.svg")).render(painter)
    painter.end()
    return image


def distance(image, x, y, colour):
    found = image.pixelColor(x, y)
    return max(abs(a - int(colour[i : i + 2], 16)) for a, i in zip(found.getRgb()[:3], (1, 3, 5), strict=True))


@pytest.mark.parametrize(
    ("x", "y", "colour"),
    (
        (2, 0, "#743810"),
        (3, 0, "#8bc7ef"),
        (1, 11, "#cae6f9" if (1 + 11) % 2 else "#351906"),
        (100, 6, "#e46a19"),
        (101, 6, "#1575b5"),
        (51, 74, "#e15a00" if (51 + 74) % 2 == 0 else "#1ea5ff"),
        (51, 75, "#ea8a4a"),
    ),
)
def test_focus_ring_is_a_checkerboard_of_the_glass_and_its_inverse(picture, x, y, colour):
    assert distance(picture, x, y, colour) <= 24


@pytest.mark.parametrize(
    ("x", "y", "colour"),
    (
        (2, 30, "#d8ecfa"),
        (4, 30, "#59b0e9"),
        (51, 2, "#ddeffb"),
        (51, 4, "#70bbec"),
        (97, 30, "#bbdff7"),
        (98, 30, "#9fd2f4"),
        (99, 30, "#76bfef"),
        (51, 71, "#d1e9fa"),
        (51, 73, "#add8f5"),
    ),
)
def test_glass_frame_is_lit_from_its_top_left_corner(picture, x, y, colour):
    assert distance(picture, x, y, colour) <= 10
