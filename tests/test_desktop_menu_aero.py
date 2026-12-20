"""Desktop context-menu geometry at 96 DPI, measured in a second-hand Windows 7 desktop screenshot."""

import shutil
from pathlib import Path

import pytest
from conftest import REPO
from PySide6.QtCore import QLibraryInfo, QUrl
from PySide6.QtQuick import QQuickView
from PySide6.QtQuickControls2 import QQuickStyle


@pytest.fixture
def menu_view(qt_app, tmp_path, request, aero_desktop_icon_theme):
    imports = Path(QLibraryInfo.path(QLibraryInfo.QmlImportsPath))
    if not (imports / "org/kde/plasma/plasma5support/qmldir").is_file():
        pytest.skip("requires Plasma's QML modules")
    previous_style = QQuickStyle.name()
    request.addfinalizer(lambda: QQuickStyle.setStyle(previous_style))
    QQuickStyle.setStyle("Basic")
    source = REPO / "data/desktop-icons"
    for name in ("DesktopContextMenu.qml", "classicFonts.js", "MenuShadow.qml", "menu-shadow.frag.qsb"):
        shutil.copyfile(source / name, tmp_path / name)
    for name in ("menu-selection.svg", "menu-gutter.svg"):
        shutil.copyfile(REPO / "aero/plasma-style" / name, tmp_path / f"aero-{name}")
    scene = tmp_path / "scene.qml"
    scene.write_text("""
import QtQuick
Item {
    width: 200
    height: 250
    property real personalizeIconLeft: 0
    DesktopContextMenu {
        id: menu
        look: "aero"
        folder: QtObject { function updateActions() {} function action(name) { return null } }
        desktopConfiguration: QtObject { property bool chicago95NativeDesktopFont: false }
    }
    Component.onCompleted: {
        menu.showAt(Qt.point(0, 0))
        const personalize = menu.itemAt(menu.count - 1)
        personalizeIconLeft = personalize.contentItem.children[0].mapToItem(menu.background, 0, 0).x
    }
}
""")
    view = QQuickView()
    view.setSource(QUrl.fromLocalFile(str(scene)))
    assert [error.toString() for error in view.errors()] == []
    view.show()
    qt_app.processEvents()
    yield view
    view.close()


@pytest.fixture
def menu_frame(menu_view):
    from reference import qimage_to_pil

    return qimage_to_pil(menu_view.grabWindow())


def test_view_ink_begins_at_column_35(menu_frame):
    ink = menu_frame.crop((30, 3, 100, 25)).convert("L").point(lambda value: value < 180)
    assert ink.getbbox()[0] + 30 == 35


def test_disabled_paste_ink_reaches_109_on_the_240_menu_face(menu_frame):
    assert menu_frame.crop((34, 77, 70, 99)).convert("L").getextrema() == (109, 240)


def test_personalize_icon_begins_at_column_6(menu_view):
    assert menu_view.rootObject().property("personalizeIconLeft") == 6


def test_gadgets_shows_the_yellow_note_orange_tile_and_blue_frame(menu_frame):
    assert [menu_frame.getpixel(point) for point in [(17, 187), (18, 191), (7, 192)]] == [
        (247, 250, 124),
        (255, 200, 154),
        (66, 89, 115),
    ]
