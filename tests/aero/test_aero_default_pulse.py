"""The default button's pulse between aero.msstyles' DEFAULTED and DEFAULTED_ANIMATING faces."""

import pytest
from chicago95aerobutton import AeroStandardButton, DefaultPulse, aero_button_artwork
from PySide6.QtCore import QAbstractAnimation
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QDialog, QPushButton, QStyleFactory

# The faces of the Run dialog's OK button at rest (run.png), and of the gallery's default button.
RESTING, GLOWING = "#dff0f4", "#98e7fd"


def close_to(colour, native):
    channels = (int(native[at : at + 2], 16) for at in (1, 3, 5))
    return all(abs(ours - theirs) <= 14 for ours, theirs in zip(colour.getRgb()[:3], channels, strict=True))


def shown_button(qt_app, kind, default=True):
    from aero_qt96 import AeroStandardStyle

    # An earlier test may have left the pointer where the button goes, which would draw it hot.
    QCursor.setPos(0, 0)
    dialog = QDialog()
    dialog.style_under_test = AeroStandardStyle(QStyleFactory.create("Fusion"))
    if kind == "dialog":
        button = AeroStandardButton("OK", aero_button_artwork(), dialog)
    else:
        button = QPushButton("OK", dialog)
    button.setStyle(dialog.style_under_test)
    button.setAutoDefault(False)
    button.setDefault(default)
    button.setGeometry(4, 4, 86, 24)
    dialog.show()
    button.grab()
    qt_app.processEvents()
    return dialog, button


@pytest.mark.parametrize("kind", ["dialog", "plain"])
def test_a_button_that_is_not_the_default_never_pulses(qt_app, kind):
    _dialog, button = shown_button(qt_app, kind, default=False)
    assert button.findChild(DefaultPulse).state() == QAbstractAnimation.Stopped


@pytest.mark.parametrize("kind", ["dialog", "plain"])
def test_a_hidden_default_button_stops_pulsing(qt_app, kind):
    dialog, button = shown_button(qt_app, kind)
    dialog.hide()
    assert button.findChild(DefaultPulse).state() == QAbstractAnimation.Stopped


@pytest.mark.parametrize("kind", ["dialog", "plain"])
@pytest.mark.parametrize(("elapsed", "native"), [(0, RESTING), (1000, GLOWING), (2000, RESTING)])
def test_the_default_button_rests_at_0_and_2000_ms_and_glows_at_1000_ms(qt_app, kind, elapsed, native):
    _dialog, button = shown_button(qt_app, kind)
    button.findChild(DefaultPulse).hold(elapsed)
    colour = button.grab().toImage().pixelColor(40, 3)
    assert close_to(colour, native), colour.name()


def test_a_pulse_held_at_a_time_stays_there_when_the_button_repaints(qt_app):
    _dialog, button = shown_button(qt_app, "plain")
    pulse = button.findChild(DefaultPulse)
    pulse.hold(750)
    button.repaint()
    assert (pulse.state(), pulse.currentTime()) == (QAbstractAnimation.Paused, 750)
