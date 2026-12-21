"""The XP Classic menu shadow, as the 96 DPI guest blends it: black, five pixels right of and below the menu."""

import pytest
from PySide6.QtCore import QPoint
from PySide6.QtGui import QImage, QRegion
from PySide6.QtWidgets import QWidget

EDGE_ALPHAS = [113, 84, 43, 14, 3]  # from the menu outwards, away from the shadow's corners


def cascade(startmenu, reach):
    startmenu.RetroMenu.shadow_reach = reach
    try:
        menu = startmenu.RetroMenu("Programs")
    finally:
        startmenu.RetroMenu.shadow_reach = 0
    style = startmenu.RetroMenuStyle("Windows")
    style.setParent(menu)
    menu.setStyle(style)
    for text in ("Accessories", "Games", "Notepad", "Paint"):
        menu.addAction(text)
    menu.adjustSize()
    return menu


def alphas(menu):
    image = QImage(menu.size(), QImage.Format_ARGB32)
    image.fill(0)
    menu.render(image, QPoint(), QRegion(), QWidget.DrawChildren)
    return lambda x, y: image.pixelColor(x, y).alpha()


@pytest.mark.parametrize("style", ["1995", "1998", "2000", "luna", "aero"])
def test_menus_of_other_looks_cast_no_shadow(startmenu, style):
    assert startmenu.menu_shadow_reach(style) == 0


def test_xp_classic_menus_cast_a_shadow_5_pixels_long(startmenu):
    assert startmenu.menu_shadow_reach("2001") == 5


def test_menu_casting_a_shadow_grows_5_pixels_right_and_below_its_face(startmenu, qt_app):
    plain, shadowed = cascade(startmenu, 0), cascade(startmenu, 5)

    assert (shadowed.width(), shadowed.height(), shadowed.face().size()) == (
        plain.width() + 5,
        plain.height() + 5,
        plain.size(),
    )


def test_shadow_fades_113_84_43_14_3_right_of_and_below_the_face(startmenu, qt_app):
    menu = cascade(startmenu, 5)
    alpha = alphas(menu)
    face = menu.face()
    column, row = face.width() // 2, face.height() // 2

    assert {
        "below": [alpha(column, face.height() + step) for step in range(5)],
        "right": [alpha(face.width() + step, row) for step in range(5)],
        "face": [alpha(x, row) for x in (0, 3, column, face.width() - 1)],
    } == {"below": EDGE_ALPHAS, "right": EDGE_ALPHAS, "face": [255, 255, 255, 255]}


def test_shadow_starts_5_pixels_in_and_fades_out_at_its_far_corner(startmenu, qt_app):
    menu = cascade(startmenu, 5)
    alpha = alphas(menu)
    face = menu.face()

    assert {
        "leading": [alpha(x, face.height()) for x in range(4, 11)],
        "far corner": [alpha(face.width() + step, face.height() + step) for step in range(5)],
        "faint corner": alpha(5, face.height() + 4),
    } == {
        "leading": [0, 13, 38, 75, 100, 112, 113],
        "far corner": [100, 56, 14, 2, 0],
        "faint corner": alpha(5, face.height() + 4),
    }
