"""The superbar's window button: Windows 7's own picture at 100%, the drawing where the picture would be stretched."""

import shutil

import pytest
from aero_sprites import requires_sprites
from conftest import REPO
from fit_aero_stops import TASK_STATES, task_image
from PIL import Image

WIDGET = "plasmoids/org.chicago95.tasks/contents/ui"
ORIGINAL = REPO / "aero" / WIDGET / "aero/windows7-task-button.png"
WIDTH, HEIGHT = 60, 40


@pytest.fixture
def button_view(qt_app, tmp_path):
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QColor
    from PySide6.QtQuick import QQuickView

    # Setup lays the superbar's parts beside the widget's own.
    installed = tmp_path / "ui"
    shutil.copytree(REPO / WIDGET, installed)
    shutil.copytree(REPO / "aero" / WIDGET, installed, dirs_exist_ok=True)
    view = QQuickView()
    view.setColor(QColor(0, 0, 0, 0))
    view.setResizeMode(QQuickView.SizeRootObjectToView)
    view.resize(WIDTH, HEIGHT)
    view.setSource(QUrl.fromLocalFile(str(installed / "aero/TaskButton.qml")))
    assert not view.errors()
    view.show()
    yield view
    view.close()


def named(button, name):
    from PySide6.QtQuick import QQuickItem

    # PySide 6.11 aborts on childItems() here once the greeter's power menu has been open in the same process.
    return button.findChild(QQuickItem, name)


def shown_faces(view):
    button = view.rootObject()
    return {name for name in ("original", "drawing") if named(button, name).isVisible()}


@pytest.mark.parametrize(
    ("change", "width", "height"),
    [
        pytest.param({"windows": 2}, 60, 40, id="two-combined-windows"),
        pytest.param({}, 48, 40, id="48-pixels-wide"),
        pytest.param({}, 60, 30, id="30-pixels-high"),
    ],
)
def test_button_windows_would_stretch_shows_the_drawing(qt_app, button_view, change, width, height):
    button_view.resize(width, height)
    qt_app.processEvents()
    for name, value in change.items():
        button_view.rootObject().setProperty(name, value)

    assert shown_faces(button_view) == {"drawing"}


def test_60_by_40_button_shows_the_original_at_100_percent_only(button_view):
    expected = "original" if button_view.devicePixelRatio() == 1 else "drawing"

    assert shown_faces(button_view) == {expected}


@requires_sprites
@pytest.mark.parametrize(
    ("pressed", "hovered", "state"),
    [
        (False, False, "normal"),
        (False, True, "hover"),
        (True, False, "focus"),
        (True, True, "focus-hover"),
    ],
)
def test_original_face_is_the_guests_picture_of_the_state(button_view, pressed, hovered, state):
    button = button_view.rootObject()
    button.setProperty("hovered", hovered)
    button.setProperty("pressed", pressed)
    clip = named(button, "original").property("sourceClipRect").toRect().getRect()
    with Image.open(ORIGINAL) as strip:
        x, y, width, height = clip
        face = strip.convert("RGBA").crop((x, y, x + width, y + height))

    assert face.tobytes() == task_image(TASK_STATES.index(state)).tobytes()
