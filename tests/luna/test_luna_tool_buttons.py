"""The shared Luna style's tool buttons: XP's own faces at 100% scale, drawings with the same colours at any other, and
the same colours in the Kvantum theme."""

import chicago95luna as luna_style
import chicago95lunaoriginals as originals
import numpy as np
import pytest
from conftest import REPO
from PySide6.QtCore import QRect, QRectF
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QStyle, QStyleOptionToolButton, QToolButton
from reference import qimage_to_pil

FACE = "#ECE9D8"
LIT, HELD, ON = QStyle.State_MouseOver, QStyle.State_Sunken, QStyle.State_On
STATES = {"hover": LIT, "pressed": LIT | HELD, "checked": ON, "checked-hover": ON | LIT}
KVANTUM_STATES = {"focused": "hover", "pressed": "pressed", "toggled": "checked"}


@pytest.fixture
def style(qt_app):
    return luna_style.LunaStyle()


def levels(image):
    return np.asarray(qimage_to_pil(image).convert("RGB")).astype(int)


def painted(width, height, paint, scale=1):
    image = QImage(round(width * scale), round(height * scale), QImage.Format_RGB32)
    image.setDevicePixelRatio(scale)
    image.fill(QColor(FACE))
    painter = QPainter(image)
    paint(painter)
    painter.end()
    return levels(image)


def panel(style, state, scale=1, size=(40, 30)):
    option = QStyleOptionToolButton()
    option.rect = QRect(0, 0, *size)
    option.state = state
    return painted(*size, lambda painter: style.drawPrimitive(QStyle.PE_PanelButtonTool, option, painter), scale)


def original(name, state, width, height):
    rows = originals.sized(name, originals.TOOL_FRAMES[state], width, height)
    return painted(
        width,
        height,
        lambda painter: painter.drawImage(0, 0, originals.premultiplied_image(rows)),
    )


def split_button(style, state, part, scale=1):
    button = QToolButton()
    button.setAutoRaise(True)
    button.setPopupMode(QToolButton.MenuButtonPopup)
    button.resize(60, 30)
    option = QStyleOptionToolButton()
    button.initStyleOption(option)
    option.state |= QStyle.State_Enabled | QStyle.State_Raised | state
    option.activeSubControls = part
    shown = painted(
        60, 30, lambda painter: style.drawComplexControl(QStyle.CC_ToolButton, option, painter, button), scale
    )
    seam = style.subControlRect(QStyle.CC_ToolButton, option, QStyle.SC_ToolButtonMenu, button).left()
    return shown, seam


@pytest.mark.parametrize("scale", [1, 1.5])
@pytest.mark.parametrize("state", STATES)
def test_disabled_button_shows_no_face(style, state, scale):
    shown = panel(style, STATES[state], scale)

    assert (shown != QColor(FACE).getRgb()[:3]).sum() == 0


@pytest.mark.parametrize("state", STATES)
def test_face_is_windows_xps_own_at_100_percent(style, state):
    shown = panel(style, QStyle.State_Enabled | STATES[state])

    assert (shown != original("tool-button", state, 40, 30)).sum() == 0


@pytest.mark.parametrize(
    ("state", "part", "body", "arrow"),
    [
        (LIT, QStyle.SC_ToolButton, "hover", "hover"),
        (LIT | HELD, QStyle.SC_ToolButton, "pressed", "pressed"),
        (LIT | HELD, QStyle.SC_ToolButtonMenu, "hover", "pressed"),
    ],
)
def test_split_button_wears_the_two_halves_and_leaves_its_body_lit_while_its_arrow_is_held(
    style, state, part, body, arrow
):
    shown, seam = split_button(style, state, part)
    halves = np.hstack(
        [original("tool-split-button", body, seam, 30), original("tool-split-arrow", arrow, 60 - seam, 30)]
    )
    differs = (shown != halves).any(axis=2)
    # The drop arrow itself.
    differs[8:22, seam + 1 : 59] = False

    assert differs.sum() == 0


@pytest.mark.parametrize("scale", [1.25, 1.5, 2])
@pytest.mark.parametrize("state", STATES)
def test_drawn_face_keeps_the_colours_of_windows_xps_own_at_another_scale(style, monkeypatch, state, scale):
    native = original("tool-button", state, 40, 30)
    monkeypatch.setattr(originals, "paint", lambda *_arguments: pytest.fail("an original was painted"))
    shown = panel(style, QStyle.State_Enabled | STATES[state], scale)
    places = [(20, 0), (0, 15), (20, 4), (20, 15), (20, 24)]
    drawn = np.array([shown[int((y + 0.5) * scale), int((x + 0.5) * scale)] for x, y in places])

    assert np.abs(drawn - np.array([native[y, x] for x, y in places])).max() <= 6


@pytest.mark.parametrize("scale", [1.5, 2])
@pytest.mark.parametrize("state", ["hover", "pressed", "checked"])
def test_drawn_split_button_is_one_face_with_a_thin_seam_at_another_scale(style, state, scale):
    shown, seam = split_button(style, STATES[state], QStyle.SC_ToolButton, scale)
    body, arrow = original("tool-split-button", state, seam, 30), original("tool-split-arrow", state, 60 - seam, 30)
    native = np.hstack([body, arrow])
    places = [(seam - 2, 0), (seam + 2, 0), (seam - 3, 15), (seam - 1, 15), (seam, 15), (seam + 2, 24)]
    drawn = np.array([shown[int((y + 0.5) * scale), int((x + 0.5) * scale)] for x, y in places])

    assert np.abs(drawn - np.array([native[y, x] for x, y in places])).max() <= 8


@pytest.mark.parametrize("kvantum_state", KVANTUM_STATES)
def test_kvantum_tool_button_has_the_colours_of_windows_xps_own(qt_app, kvantum_state):
    native = original("tool-button", KVANTUM_STATES[kvantum_state], 40, 30)
    renderer = QSvgRenderer(str(REPO / "luna/kvantum/Chicago95Luna/Chicago95Luna.svg"))
    pieces = {
        "": (3, 3, 34, 24),
        "-top": (3, 0, 34, 3),
        "-bottom": (3, 27, 34, 3),
        "-left": (0, 3, 3, 24),
        "-right": (37, 3, 3, 24),
    }

    def paint(painter):
        for piece, place in pieces.items():
            renderer.render(painter, f"tbutton-{kvantum_state}{piece}", QRectF(*place))

    shown = painted(40, 30, paint)
    middle = np.abs(shown - native)[:, 4:36].max(), np.abs(shown - native)[4:26].max()

    assert max(middle) <= 8
