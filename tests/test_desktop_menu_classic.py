"""The classic desktop menus at 96 DPI against the guests' captures (desktop/context-menu.png)."""

import shutil
from pathlib import Path

import numpy as np
import pytest
from conftest import REPO
from PIL import Image
from PySide6.QtCore import QLibraryInfo, QUrl
from PySide6.QtQuick import QQuickView
from PySide6.QtQuickControls2 import QQuickStyle
from reference import qimage_to_pil

THEMES = Path(__file__).parent / "references/themes"
# The pointer and its shadow still cover the corner where the menu opened.
POINTER = (22, 25)
# Offscreen Qt draws no shader effects: the live scenes in tests/visual/parity.py compare XP's shadow.
XP_SHADOW = 5
SCENE = """
import QtQuick
Rectangle {
    width: %d
    height: %d
    color: "%s"
    DesktopContextMenu {
        id: menu
        look: "%s"
        folder: QtObject { function updateActions() {} function action(name) { return null } }
        desktopConfiguration: QtObject { property bool chicago95NativeDesktopFont: true }
    }
    Component.onCompleted: menu.showAt(Qt.point(0, 0))
}
"""


@pytest.fixture
def drawn_menu(qt_app, tmp_path, request):
    if not (Path(QLibraryInfo.path(QLibraryInfo.QmlImportsPath)) / "org/kde/plasma/plasma5support/qmldir").is_file():
        pytest.skip("requires Plasma's QML modules")
    previous_style = QQuickStyle.name()
    request.addfinalizer(lambda: QQuickStyle.setStyle(previous_style))
    QQuickStyle.setStyle("Basic")
    for name in ("DesktopContextMenu.qml", "classicFonts.js", "MenuShadow.qml", "menu-shadow.frag.qsb"):
        shutil.copyfile(REPO / "data/desktop-icons" / name, tmp_path / name)

    def draw(look, size, desktop):
        scene = tmp_path / f"scene-{look}.qml"
        scene.write_text(SCENE % (*size, desktop, look))
        view = QQuickView()
        request.addfinalizer(view.close)
        view.setSource(QUrl.fromLocalFile(str(scene)))
        assert [error.toString() for error in view.errors()] == []
        view.show()
        qt_app.processEvents()
        return qimage_to_pil(view.grabWindow()).convert("RGB")

    return draw


@pytest.mark.parametrize(
    ("theme", "look", "desktop"),
    [
        ("win95", "1995", "#008080"),
        ("win98", "1998", "#008080"),
        ("win2k", "2000", "#3a6ea5"),
        ("winxp-classic", "2001", "#3a6ea5"),
        ("winxp", "luna", "#5a8ae0"),
    ],
)
def test_desktop_menu_equals_the_guests_at_96_dpi(drawn_menu, theme, look, desktop):
    with Image.open(THEMES / theme / "desktop/context-menu.png") as capture:
        expected = np.asarray(capture.convert("RGB")).copy()
    height, width = expected.shape[:2]
    if look in ("2001", "luna"):
        expected = expected[:-XP_SHADOW, :-XP_SHADOW]
    actual = np.asarray(drawn_menu(look, (width, height), desktop))[: len(expected), : expected.shape[1]].copy()
    for pixels in (expected, actual):
        pixels[: POINTER[1], : POINTER[0]] = 0
    different = np.argwhere(np.any(actual != expected, axis=2))
    assert different.size == 0, (len(different), different.min(axis=0), different.max(axis=0))
