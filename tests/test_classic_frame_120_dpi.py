"""The classic window frame at 120 DPI: KSvg cannot put one-device-pixel bevel lines on a 125% output, so the
decoration paints them from artwork drawn in device pixels (decoration-120.svg)."""

import pytest
from aurorae_model import build_theme
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

FACE, LIGHT, WHITE, SHADOW, DARK, TITLE = "#c0c0c0", "#dfdfdf", "#ffffff", "#808080", "#000000", "#000080"


def piece(theme, element):
    renderer = QSvgRenderer(str(theme / "decoration-120.svg"))
    bounds = renderer.boundsOnElement(element)
    image = QImage(round(bounds.width()), round(bounds.height()), QImage.Format_RGB32)
    image.fill(QColor("magenta"))
    painter = QPainter(image)
    renderer.render(painter, element, QRectF(0, 0, image.width(), image.height()))
    painter.end()
    return image


def column(image, x, rows):
    return [image.pixelColor(x, y).name() for y in rows]


@pytest.fixture(scope="module")
def theme(qt_app, tmp_path_factory):
    out = tmp_path_factory.mktemp("classic-120")
    build_theme(out, "1995", dpi="120")
    return out


def test_the_120_dpi_frame_top_is_four_bevel_rows_a_23_row_title_and_one_face_row(theme):
    top = piece(theme, "decoration-top")
    assert (top.height(), column(top, 0, (0, 1, 2, 3, 4, 26, 27))) == (
        28,
        [LIGHT, WHITE, FACE, FACE, TITLE, TITLE, FACE],
    )


def test_the_120_dpi_frame_bottom_right_corner_ends_in_the_shadow_and_dark_lines(theme):
    corner = piece(theme, "decoration-bottomright")
    assert (corner.width(), corner.height(), column(corner, 0, range(4))) == (4, 4, [FACE, FACE, SHADOW, DARK])


def test_device_frame_pieces_cover_the_four_pixel_border_and_28_row_top_of_a_598_by_432_window(qt_app, tmp_path):
    from shutil import copyfile

    from conftest import REPO
    from js_library import call, load_js_library

    (tmp_path / "Layout.js").write_text("var values = {}")
    copyfile(REPO / "aurorae/Theme.js", tmp_path / "Theme.js")
    pieces = call(load_js_library(tmp_path / "Theme.js"), "deviceFramePieces", 598, 432)
    assert {piece["name"]: (piece["x"], piece["y"], piece["width"], piece["height"]) for piece in pieces} == {
        "topleft": (0, 0, 4, 28),
        "top": (4, 0, 590, 28),
        "topright": (594, 0, 4, 28),
        "left": (0, 28, 4, 400),
        "right": (594, 28, 4, 400),
        "bottomleft": (0, 428, 4, 4),
        "bottom": (4, 428, 590, 4),
        "bottomright": (594, 428, 4, 4),
    }
