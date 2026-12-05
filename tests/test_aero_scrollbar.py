import xml.etree.ElementTree as ET

import pytest
from aero_scrollbar import aero_scrollbar_css, arrow_svg, scrollbar_parts, thumb_svg


def test_aero_scrollbar_arrows_are_scalable_and_directional():
    arrows = [ET.fromstring(arrow_svg(direction)) for direction in ("left", "right", "up", "down")]
    ns = {"svg": "http://www.w3.org/2000/svg"}
    assert all(arrow.get("viewBox") == "0 0 18 18" for arrow in arrows)
    assert len({arrow.find("svg:polygon", ns).get("points") for arrow in arrows}) == 4
    assert arrow_svg("left", True) != arrow_svg("left")


def test_aero_scrollbar_gtk3_uses_real_steppers_and_gtk4_reserves_end_regions(tmp_path):
    gtk3 = aero_scrollbar_css(tmp_path, gtk3=True)
    gtk4 = aero_scrollbar_css(tmp_path)
    assert "-GtkScrollbar-has-backward-stepper: true" in gtk3
    assert "contents > button.up" in gtk3
    assert "-GtkScrollbar-has-backward-stepper" not in gtk4
    assert "padding: 0 17px" in gtk4
    assert "padding: 17px 0" in gtk4
    assert len(list(tmp_path.glob("*.svg"))) == 8


def test_qt_aero_scrollbar_keeps_native_hit_regions(qt_app):
    from chicago95ui import AeroDeviceStyle
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtWidgets import QScrollBar, QStyle, QStyleFactory, QStyleOptionSlider

    base = QStyleFactory.create("Fusion")
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    bar = QScrollBar(Qt.Horizontal)
    bar.resize(146, 18)
    bar.setRange(0, 80)
    bar.setValue(25)
    bar.setPageStep(20)
    option = QStyleOptionSlider()
    bar.initStyleOption(option)
    parts = (QStyle.SC_ScrollBarSubLine, QStyle.SC_ScrollBarAddLine, QStyle.SC_ScrollBarSlider)
    for part in parts:
        assert style.subControlRect(QStyle.CC_ScrollBar, option, part, bar) == base.subControlRect(
            QStyle.CC_ScrollBar, option, part, bar
        )
    image = QImage(219, 27, QImage.Format_ARGB32)
    image.setDevicePixelRatio(1.5)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    style.drawComplexControl(QStyle.CC_ScrollBar, option, painter, bar)
    painter.end()
    assert image.pixelColor(0, 0).alpha() == 255


def test_scrollbar_parts_cover_track_and_reverse_actions():
    parts = scrollbar_parts(146, 18, 0, 80, 20, 25)
    forward = scrollbar_parts(146, 18, 0, 80, 20, 25, True)
    assert parts["slider"][1] == 22
    assert sum(parts[p][1] for p in ("sub_line", "sub_page", "slider", "add_page", "add_line")) == 146
    assert forward["sub_line"] == parts["add_line"]
    assert forward["slider"][0] + parts["slider"][0] + parts["slider"][1] == 146
    assert ET.fromstring(thumb_svg(22, 17)).get("viewBox") == "0 0 22 17"


def test_qt_aero_scrollbar_scaled_hit_test_matches_drawn_regions(qt_app, monkeypatch):
    from chicago95ui import AeroDeviceStyle
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QScrollBar, QStyle, QStyleFactory, QStyleOptionSlider

    monkeypatch.setattr(AeroDeviceStyle, "native_scrollbar_geometry", staticmethod(lambda widget: True))
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    bar = QScrollBar(Qt.Vertical)
    bar.resize(18, 104)
    bar.setRange(0, 80)
    bar.setPageStep(20)
    bar.setValue(25)
    option = QStyleOptionSlider()
    bar.initStyleOption(option)
    for part in (
        QStyle.SC_ScrollBarSubLine,
        QStyle.SC_ScrollBarAddLine,
        QStyle.SC_ScrollBarSlider,
        QStyle.SC_ScrollBarSubPage,
        QStyle.SC_ScrollBarAddPage,
    ):
        rect = style.subControlRect(QStyle.CC_ScrollBar, option, part, bar)
        assert not rect.isEmpty()
        assert style.hitTestComplexControl(QStyle.CC_ScrollBar, option, rect.center(), bar) == part


@pytest.mark.parametrize("vertical", [False, True])
@pytest.mark.parametrize("rtl,inverted", [(False, False), (True, False), (False, True), (True, True)])
def test_qt_aero_scrollbar_click_page_and_drag(qt_app, monkeypatch, rtl, inverted, vertical):
    from chicago95ui import AeroDeviceStyle
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QScrollBar, QStyle, QStyleFactory, QStyleOptionSlider

    monkeypatch.setattr(AeroDeviceStyle, "native_scrollbar_geometry", staticmethod(lambda widget: True))
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    bar = QScrollBar(Qt.Vertical if vertical else Qt.Horizontal)
    bar.setStyle(style)
    bar.setLayoutDirection(Qt.RightToLeft if rtl else Qt.LeftToRight)
    bar.setInvertedAppearance(inverted)
    bar.resize(*((18, 200) if vertical else (200, 18)))
    bar.setRange(0, 80)
    bar.setPageStep(20)
    bar.setSingleStep(1)
    bar.setValue(25)
    bar.show()
    qt_app.processEvents()

    def region(part):
        option = QStyleOptionSlider()
        bar.initStyleOption(option)
        return style.subControlRect(QStyle.CC_ScrollBar, option, part, bar)

    QTest.mouseClick(bar, Qt.LeftButton, pos=region(QStyle.SC_ScrollBarAddLine).center())
    assert bar.value() == 26
    QTest.mouseClick(bar, Qt.LeftButton, pos=region(QStyle.SC_ScrollBarSubLine).center())
    assert bar.value() == 25
    QTest.mouseClick(bar, Qt.LeftButton, pos=region(QStyle.SC_ScrollBarAddPage).center())
    assert bar.value() == 45
    origin = region(QStyle.SC_ScrollBarSlider).center()
    delta = QPoint(0, -20 if inverted else 20) if vertical else QPoint(-20 if rtl != inverted else 20, 0)
    QTest.mousePress(bar, Qt.LeftButton, pos=origin)
    QTest.mouseMove(bar, origin + delta)
    QTest.mouseRelease(bar, Qt.LeftButton, pos=origin + delta)
    assert bar.value() > 45
    bar.close()


@pytest.mark.parametrize("length", [0, 1, 12, 34, 35, 100, 146])
@pytest.mark.parametrize("maximum", [0, 80])
def test_scrollbar_parts_stay_within_short_or_empty_ranges(length, maximum):
    regions = scrollbar_parts(length, 18, 0, maximum, 20, 25)
    for position, extent in regions.values():
        assert 0 <= position <= length
        assert 0 <= extent <= length - position
    assert sum(regions[p][1] for p in ("sub_line", "sub_page", "slider", "add_page", "add_line")) == length


def test_arrow_hover_pressed_layers_remain_visible_and_disabled_is_separate(tmp_path):
    rules = aero_scrollbar_css(tmp_path, gtk3=True)
    assert "button.up:hover:not(:disabled) { background-image:" in rules
    assert "button.up:active:not(:disabled) { background-image:" in rules
    assert "#eff8ff" in rules and "#91b9d5" in rules
    assert "button.up:disabled { background-image:" in rules
    thumbs = [thumb_svg(22, 17, state=state) for state in ("normal", "hover", "pressed")]
    assert len(set(thumbs)) == 3
    tiny = ET.fromstring(thumb_svg(5, 6))
    ns = {"svg": "http://www.w3.org/2000/svg"}
    assert tiny.find("svg:path", ns).get("d") == ""
