"""The classic window frame at 120 DPI: KSvg cannot put one-device-pixel bevel lines on a 125% output, so the
decoration paints them from artwork drawn in device pixels (decoration-120.svg)."""

import pytest
from aurorae_model import build_theme
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

FACE, LIGHT, WHITE, SHADOW, DARK, TITLE = "#c0c0c0", "#dfdfdf", "#ffffff", "#808080", "#000000", "#000080"


def piece(theme, element, artwork="decoration-120.svg"):
    renderer = QSvgRenderer(str(theme / artwork))
    bounds = renderer.boundsOnElement(element)
    image = QImage(round(bounds.width()), round(bounds.height()), QImage.Format_RGB32)
    image.fill(QColor("magenta"))
    painter = QPainter(image)
    renderer.render(painter, element, QRectF(0, 0, image.width(), image.height()))
    painter.end()
    return image


def column(image, x, rows):
    return [image.pixelColor(x, y).name() for y in rows]


def row(image, y):
    return [image.pixelColor(x, y).name() for x in range(image.width())]


@pytest.fixture(scope="module")
def theme(qt_app, tmp_path_factory):
    out = tmp_path_factory.mktemp("classic-120")
    build_theme(out, "1995")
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


CLEAR = "#ff00ff"


def test_the_120_dpi_caption_button_is_the_21_by_19_two_line_bevel_a_row_below_the_icon_box(theme):
    button = piece(theme, "active-center", "maximize-120.svg")
    assert [row(button, y)[:21] for y in (1, 2, 3, 18, 19)] == [
        [WHITE] * 20 + [DARK],
        [WHITE] + [LIGHT] * 18 + [SHADOW, DARK],
        [WHITE, LIGHT] + [FACE] * 17 + [SHADOW, DARK],
        [WHITE] + [SHADOW] * 19 + [DARK],
        [DARK] * 21,
    ]


def test_the_120_dpi_close_button_follows_a_two_pixel_gap(theme):
    close = piece(theme, "active-center", "close-120.svg")
    assert row(close, 1)[:23] == [CLEAR, CLEAR] + [WHITE] * 20 + [DARK]


@pytest.mark.parametrize("kind", ["minimize", "maximize", "restore", "close"])
def test_a_120_dpi_caption_canvas_is_20_by_16_logical_pixels_with_a_clear_remainder(theme, kind):
    canvas = piece(theme, "active-center", f"{kind}-120.svg")
    assert (canvas.width(), canvas.height(), row(canvas, 0), column(canvas, 24, range(20))) == (
        25,
        20,
        [CLEAR] * 25,
        [CLEAR] * 20,
    )


@pytest.fixture
def theme_library(qt_app, tmp_path):
    from shutil import copyfile

    from conftest import REPO
    from js_library import load_js_library

    (tmp_path / "Layout.js").write_text("var values = {}")
    copyfile(REPO / "aurorae/Theme.js", tmp_path / "Theme.js")
    return load_js_library(tmp_path / "Theme.js")


def test_device_frame_pieces_put_the_four_pixel_border_and_28_row_top_around_a_590_by_400_client(theme_library):
    from js_library import call

    pieces = call(theme_library, "deviceFramePieces", 590, 400)
    assert {piece["name"]: (piece["left"], piece["top"], piece["width"], piece["height"]) for piece in pieces} == {
        "topleft": (0, 0, 4, 28),
        "top": (4, 0, 590, 28),
        "topright": (594, 0, 4, 28),
        "left": (0, 28, 4, 400),
        "right": (594, 28, 4, 400),
        "bottomleft": (0, 428, 4, 4),
        "bottom": (4, 428, 590, 4),
        "bottomright": (594, 428, 4, 4),
    }


def test_the_120_dpi_layout_puts_21_pixel_buttons_two_pixels_from_the_frame_past_a_transparent_remainder(
    theme_library,
):
    from js_library import call

    assert call(theme_library, "classicLayoutAt120Dpi") == pytest.approx(
        {
            "borderLeft": 3,
            "borderRight": 4,
            "borderBottom": 5,
            "buttonWidthMinimize": 16.8,
            "buttonWidthMaximizeRestore": 16.8,
            "buttonWidthClose": 18.4,
            "titleEdgeRight": 5.4,
            "titleEdgeLeft": 4.8,
            "titleEdgeTop": 4,
            "titleBorderLeft": 3.2,
        }
    )


@pytest.mark.parametrize(
    ("caption", "expected"),
    [("Controls - 100%", True), ("Café", True), ("Файл", False), ("Notes \U0001f4dd", False), ("a\tb", False)],
)
def test_only_printable_latin_1_captions_are_spaced_glyph_by_glyph(theme_library, caption, expected):
    from js_library import call

    assert call(theme_library, "isPrintableLatin1", caption) is expected


@pytest.mark.parametrize(
    ("family", "installed", "expected"),
    [
        (
            "Chicago95 Windows 2000 Tahoma",
            ["Chicago95 Windows 2000 Taskbar 120 DPI"],
            "Chicago95 Windows 2000 Taskbar 120 DPI",
        ),
        ("Tahoma", ["Tahoma", "Chicago95 Windows XP Taskbar 120 DPI"], "Chicago95 Windows XP Taskbar 120 DPI"),
        ("Tahoma", ["Tahoma"], "Tahoma"),
        ("Chicago95 Windows 98 120 DPI", ["Chicago95 Windows XP Taskbar 120 DPI"], "Chicago95 Windows 98 120 DPI"),
    ],
)
def test_the_120_dpi_caption_takes_the_installed_strike_of_its_tahoma_family(
    theme_library, family, installed, expected
):
    from js_library import call

    assert call(theme_library, "captionFamilyAt120Dpi", family, installed) == expected


@pytest.mark.parametrize(("text_height", "top"), [(17, 7), (16, 7), (15, 8)])
def test_the_120_dpi_caption_is_centred_in_the_23_title_rows_rounding_up(theme_library, text_height, top):
    from js_library import call

    assert call(theme_library, "captionTopAt120Dpi", text_height) == top


# The ? of the 120-DPI guests' help button, black pixels by row inside the 21x19 face
# (tests/references/themes/win98/run/120dpi-empty.png, columns 411-431 and rows 5-23).
NATIVE_HELP_MARK_120 = {
    3: range(8, 13),
    4: range(7, 14),
    5: (6, 7, 8, 12, 13, 14),
    6: (6, 7, 8, 12, 13, 14),
    7: (12, 13),
    8: range(10, 13),
    9: range(9, 12),
    10: range(9, 12),
    11: range(9, 12),
    13: range(9, 12),
    14: range(9, 12),
    15: range(9, 12),
}


def test_the_120_dpi_help_button_draws_the_guests_question_mark_on_the_21_by_19_face(theme):
    button = piece(theme, "active-center", "help-120.svg")
    mark = {
        y - 1: tuple(x for x in range(21) if button.pixelColor(x, y).name() == DARK and 1 < x < 19)
        for y in range(3, 18)
    }

    assert {y: columns for y, columns in mark.items() if columns} == {
        y: tuple(columns) for y, columns in NATIVE_HELP_MARK_120.items()
    }
