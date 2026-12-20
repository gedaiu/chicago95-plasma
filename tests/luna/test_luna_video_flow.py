"""Layout of the Luna welcome and status screens."""

from contextlib import contextmanager

import pytest
from conftest import REPO
from PySide6.QtCore import QObject, QUrl
from PySide6.QtQuick import QQuickView
from PySide6.QtTest import QTest
from reference import qimage_to_pil


@contextmanager
def screen(qt_app, source, properties, size=(1920, 1080)):
    view = QQuickView()
    view.setResizeMode(QQuickView.SizeRootObjectToView)
    view.resize(*size)
    view.setInitialProperties(properties)
    view.setSource(QUrl.fromLocalFile(str(REPO / "luna/splash" / source)))
    assert not view.errors(), [error.toString() for error in view.errors()]
    view.show()
    QTest.qWait(100)
    yield view, qimage_to_pil(view.grabWindow()).convert("RGB")
    view.close()


def item_named(item, name):
    if item.objectName() == name:
        return item
    for child in item.childItems():
        found = item_named(child, name)
        if found is not None:
            return found
    return None


def test_loading_tile_has_no_selected_background_and_has_dark_status(qt_app):
    with screen(qt_app, "LunaWelcome.qml", {"userName": "Arnav Thorat"}) as (view, image):
        root = view.rootObject()
        caption = root.findChild(QObject, "welcomeCaption")
        assert caption.property("visible")
        assert caption.property("text") == "welcome"
        assert not root.findChild(QObject, "loginWordmark").property("visible")
        assert abs(caption.x() + caption.width() - 928) <= 1
        frame = item_named(root, "avatarFrame")
        assert (frame.width(), frame.height()) == (52, 52)
        status = item_named(root, "userStatus")
        assert status.property("color").name() == "#083399"


@pytest.mark.parametrize("size", [(800, 600), (1280, 720), (1920, 1080)])
def test_loading_controls_keep_native_dimensions_at_each_resolution(qt_app, size):
    with screen(qt_app, "LunaWelcome.qml", {"userName": "Alex"}, size) as (view, image):
        root = view.rootObject()
        assert root.property("topBandHeight") == 78
        assert root.property("bottomBandTop") == size[1] - 96
        frame = item_named(root, "avatarFrame")
        assert (frame.width(), frame.height()) == (52, 52)
