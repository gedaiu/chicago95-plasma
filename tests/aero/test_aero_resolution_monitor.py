"""The screen resolution page's monitor, measured on the Windows 7 VM's 102 by 76 picture."""

import numpy as np
import pytest
from conftest import REPO
from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from test_aero_control_panel import WIN7_REFERENCES, rendered_page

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


MONITOR = (slice(70, 146), slice(299, 401))
CIRCLE_CENTRE = (51, 38)
CIRCLE_RADIUS = 29


@pytest.fixture(scope="module")
def monitors_at_96_dpi(tmp_path_factory):
    ours = rendered_page("display-properties", tmp_path_factory.mktemp("monitor"))
    with Image.open(WIN7_REFERENCES / "display-properties.png") as native:
        return [np.asarray(image.convert("RGB"), dtype=int)[MONITOR] for image in (ours, native)]


def test_monitor_at_96_dpi_is_within_1_level_of_windows_outside_the_circle_and_corner_seam(
    monitors_at_96_dpi,
):
    ours, native = monitors_at_96_dpi
    rows, columns = np.mgrid[: SIZE[1], : SIZE[0]]
    circle = np.hypot(columns - CIRCLE_CENTRE[0], rows - CIRCLE_CENTRE[1]) <= CIRCLE_RADIUS
    seam = ((rows == 5) & (columns < 12) & (columns >= 5)) | ((columns == 5) & (rows < 12) & (rows >= 5))
    assert np.abs(ours - native).max(axis=2)[~circle & ~seam].max() <= 1


def test_monitor_circle_at_96_dpi_averages_within_4_levels_of_windows(monitors_at_96_dpi):
    ours, native = monitors_at_96_dpi
    circle = np.abs(ours - native)[9:69, 22:81]
    assert circle.mean() <= 4
