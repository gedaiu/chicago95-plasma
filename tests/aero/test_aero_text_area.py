import pytest
from chicago95ui import AeroDeviceStyle
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QPlainTextEdit, QStyleFactory, QTextEdit, QWidget


@pytest.fixture
def aero_style(qt_app):
    return AeroDeviceStyle(QStyleFactory.create("Fusion"))


@pytest.mark.parametrize("editor_type", [QPlainTextEdit, QTextEdit])
def test_aero_reduces_the_default_four_pixel_document_margin_to_zero(aero_style, editor_type):
    editor = editor_type()
    editor.setStyle(aero_style)
    editor.ensurePolished()

    assert editor.document().documentMargin() == 0


def test_disabled_aero_text_uses_6d6d6d_on_f0f0f0(aero_style):
    editor = QPlainTextEdit()
    editor.setStyle(aero_style)
    editor.setDisabled(True)
    editor.ensurePolished()
    palette = editor.viewport().palette()

    assert (palette.text().color().name(), palette.base().color().name()) == ("#6d6d6d", "#f0f0f0")


def test_aero_text_viewport_begins_two_logical_pixels_inside_the_frame(aero_style):
    editor = QPlainTextEdit()
    editor.setStyle(aero_style)
    editor.show()

    assert editor.viewport().pos().toTuple() == (2, 2)


@pytest.mark.parametrize(
    ("enabled", "edges"),
    [
        (True, ("#abadb3", "#dbdfe6", "#e3e9ef", "#e2e3ea")),
        (False, ("#afafaf",) * 4),
    ],
)
def test_aero_text_area_has_four_native_edge_colours_at_80_by_40(aero_style, enabled, edges):
    editor = QPlainTextEdit()
    editor.setStyle(aero_style)
    editor.setEnabled(enabled)
    editor.resize(80, 40)
    image = editor.grab().toImage()

    assert tuple(image.pixelColor(x, y).name() for x, y in [(40, 0), (79, 20), (40, 39), (0, 20)]) == edges


def test_disabled_frame_at_150_percent_has_afafaf_white_and_f0f0f0_layers(aero_style):
    window = QWidget()
    editor = QPlainTextEdit(window)
    editor.setStyle(aero_style)
    editor.setDisabled(True)
    editor.setGeometry(331, 267, 129, 47)
    window.resize(472, 320)
    image = QImage(708, 480, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.5)
    window.render(image)

    assert tuple(image.pixelColor(575, y).name() for y in (401, 402, 403)) == ("#afafaf", "#ffffff", "#f0f0f0")
