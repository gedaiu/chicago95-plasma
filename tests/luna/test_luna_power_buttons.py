"""The Turn Off dialog's three buttons at 96 DPI, drawn as smooth vector art."""

import sys
import xml.etree.ElementTree as ElementTree

import pytest
from conftest import REPO
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

sys.path.insert(0, str(REPO / "luna/lib"))

import chicago95lunapower as power  # noqa: E402

COMMANDS = ("stand_by", "turn_off", "restart")


def test_an_unknown_command_has_no_drawing():
    with pytest.raises(KeyError):
        power.power_button_svg("hibernate", "normal")


@pytest.mark.parametrize("command", COMMANDS)
def test_a_button_holds_no_bitmap_and_no_one_pixel_rectangles(command):
    drawing = ElementTree.fromstring(power.power_button_svg(command, "normal"))
    tags = [element.tag.rpartition("}")[2] for element in drawing.iter()]
    pixels = [element for element in drawing.iter() if element.get("width") == "1" and element.get("height") == "1"]
    assert ("image" in tags, pixels) == (False, [])


@pytest.mark.parametrize("command", COMMANDS)
def test_a_pressed_button_is_drawn_differently_from_one_at_rest(command):
    assert power.power_button_svg(command, "pressed") != power.power_button_svg(command, "normal")


@pytest.mark.parametrize(
    ("point", "native"),
    [((13, 4), (2, 114, 2)), ((4, 13), (2, 114, 2)), ((16, 13), (2, 132, 2)), ((28, 20), (2, 157, 2))],
)
def test_the_pressed_restart_face_is_the_guests_pure_green_within_12_levels(qt_app, point, native):
    face = QImage(33, 33, QImage.Format.Format_RGB32)
    face.fill(0)
    painter = QPainter(face)
    QSvgRenderer(power.power_button_svg("restart", "pressed").encode()).render(painter)
    painter.end()
    drawn = face.pixelColor(*point).getRgb()[:3]
    assert max(abs(ours - theirs) for ours, theirs in zip(drawn, native, strict=True)) <= 12, drawn
