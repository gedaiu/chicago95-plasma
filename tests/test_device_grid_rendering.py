"""Tiny raster checks for shared, device-coordinate UI rendering."""
import math

import pytest
from chicago95ui import paint_etched_separator
from PySide6.QtCore import QRect, QRectF
from PySide6.QtGui import QColor, QImage, QPainter


@pytest.mark.parametrize("scale", [1, 1.25, 1.5, 2])
def test_etched_separator_has_two_unblended_device_rows(scale):
    image = QImage(40, 24, QImage.Format_RGB32)
    image.setDevicePixelRatio(scale)
    background, dark, light = QColor("#666666"), QColor("#808080"), QColor("white")
    image.fill(background)
    painter = QPainter(image)
    painter.translate(0.3, 0.7)
    rect = QRect(2, 3, 9, 2)
    bounds = painter.deviceTransform().mapRect(QRectF(rect))
    left, top, right, bottom = (math.floor(v + .5) for v in bounds.getCoords())
    y = top + (bottom - top - 2) // 2
    original = painter.worldTransform()
    paint_etched_separator(painter, rect, dark, light)
    assert painter.worldTransform() == original
    painter.end()
    for row in range(image.height()):
        for x in range(image.width()):
            expected = background
            if left <= x < right:
                if row == y:
                    expected = light if x == right - 1 else dark
                elif row == y + 1:
                    expected = light
            assert image.pixelColor(x, row) == expected


def test_pixel_aligned_task_icon_tracks_moving_ancestors(qt_app, tmp_path):
    from conftest import REPO
    from PySide6.QtCore import QUrl
    from PySide6.QtQuick import QQuickItem, QQuickView

    directory = REPO / "plasmoids/org.chicago95.tasks/contents/ui"
    scene = tmp_path / "icon.qml"
    scene.write_text(f'''import QtQuick
import "{directory.as_uri()}"
Item {{
    width: 100; height: 50
    Item {{
        objectName: "parentCell"
        x: 2.3; y: 3.7
        PixelAlignedIcon {{
            objectName: "icon"
            desiredX: 3.4; desiredY: 2.2
            width: 16; height: 16
        }}
    }}
}}''')
    view = QQuickView()
    view.setSource(QUrl.fromLocalFile(str(scene)))
    assert view.status() == QQuickView.Ready, [error.toString() for error in view.errors()]
    view.show()
    qt_app.processEvents()
    root = view.rootObject()
    parent = root.findChild(QQuickItem, "parentCell")
    icon = root.findChild(QQuickItem, "icon")
    icon.setWidth(13.2)
    icon.setHeight(13.2)
    for x, y in ((2.3, 3.7), (4.6, 8.1), (10.25, 15.75)):
        parent.setX(x)
        parent.setY(y)
        qt_app.processEvents()
        scale = icon.property("pixelScale")
        ox = (parent.x() + icon.x()) * scale
        oy = (parent.y() + icon.y()) * scale
        assert ox == pytest.approx(round(ox))
        assert oy == pytest.approx(round(oy))
        span = icon.width() * icon.scale() * scale
        assert span == pytest.approx(round(span))
    view.close()


def test_aero_caption_uses_explicit_output_scale_for_backing_artwork(qt_app):
    from conftest import REPO
    from PySide6.QtCore import QUrl
    from PySide6.QtQuick import QQuickView

    folder = REPO / "aero/aurorae"
    view = QQuickView()
    view.setInitialProperties({
        "artwork": str(folder / "theme/maximize.svg"),
        "activeWindow": True, "hovered": False, "held": False, "closeButton": False,
        "width": 40 / 1.5, "height": 20, "outputScale": 1.5,
    })
    view.setSource(QUrl.fromLocalFile(str(folder / "caption/contents/ui/CaptionFace.qml")))
    assert view.status() == QQuickView.Ready, [error.toString() for error in view.errors()]
    root = view.rootObject()
    assert root.property("scaledArtwork").endswith("maximize-large.svg")
    layers = [item for item in root.childItems() if item.property("rasterScale") is not None]
    assert layers and all(item.width() == 40 and item.height() == 30 for item in layers)
    root.setProperty("outputScale", 1.25)
    qt_app.processEvents()
    assert root.property("scaledArtwork").endswith("maximize.svg")
    assert all(item.width() == round(root.width() * 1.25) for item in layers)
    view.close()


@pytest.mark.parametrize("theme,dpi,shade", [
    ("Chicago95Luna", 120, "#aca899"),
    ("Chicago95Aero", 144, "#a0a0a0"),
])
def test_gtk4_etched_separator_uses_physical_stroke(theme, dpi, shade):
    from gtk_geometry import gtk4_etched_separator_css

    css = gtk4_etched_separator_css(theme, dpi)
    edge = 96 / dpi
    stop = 1 if theme == "Chicago95Luna" else edge
    assert f"{shade} {stop:.6g}px, white {stop:.6g}px" in css
    assert f"background-size: {edge:.6g}px 100%" in css
    assert not gtk4_etched_separator_css(theme, 96)


@pytest.mark.parametrize("disabled", [True, False])
@pytest.mark.parametrize("horizontal", [True, False])
def test_fractional_scrollbar_without_scroll_range_keeps_a_full_crisp_track(qt_app, disabled, horizontal):
    from chicago95ui import ClassicStyle
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPalette
    from PySide6.QtWidgets import QStyle, QStyleOptionSlider

    style = ClassicStyle("Windows")
    style.look = "1998"
    option = QStyleOptionSlider()
    option.rect = QRect(0, 0, 132, 18) if horizontal else QRect(0, 0, 18, 132)
    option.orientation = Qt.Horizontal if horizontal else Qt.Vertical
    option.state = QStyle.State_None if disabled else QStyle.State_Enabled
    option.minimum = 0
    option.maximum = 100 if disabled else 0
    option.subControls = QStyle.SC_All
    option.palette.setColor(QPalette.Button, QColor("#c0c0c0"))
    option.palette.setColor(QPalette.Light, QColor("white"))

    image = QImage(165, 23, QImage.Format_RGB32) if horizontal else QImage(23, 165, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    image.fill(QColor("red"))
    painter = QPainter(image)
    assert style.draw_scaled_scrollbar(option, painter, None)
    painter.end()

    for along in range(20, 145):
        for cross in range(23):
            x, y = (along, cross) if horizontal else (cross, along)
            expected = "white" if (x + y) % 2 else "#c0c0c0"
            assert image.pixelColor(x, y) == QColor(expected)


@pytest.mark.parametrize("horizontal", [True, False])
@pytest.mark.parametrize("rtl", [True, False])
def test_fractional_scrollbar_pressed_arrow_moves_one_device_pixel(qt_app, horizontal, rtl):
    from chicago95ui import ClassicStyle
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPalette
    from PySide6.QtWidgets import QStyle, QStyleOptionSlider

    style = ClassicStyle("Windows")
    style.look = "1998"
    option = QStyleOptionSlider()
    option.rect = QRect(0, 0, 132, 18) if horizontal else QRect(0, 0, 18, 132)
    option.orientation = Qt.Horizontal if horizontal else Qt.Vertical
    option.direction = Qt.RightToLeft if rtl else Qt.LeftToRight
    option.minimum, option.maximum, option.pageStep, option.sliderPosition = 0, 100, 20, 40
    option.subControls = QStyle.SC_All
    option.palette.setColor(QPalette.ButtonText, QColor("#00b000"))

    def capture(pressed):
        option.state = QStyle.State_Enabled | (QStyle.State_Sunken if pressed else QStyle.State_None)
        option.activeSubControls = QStyle.SC_ScrollBarSubLine if pressed else QStyle.SC_None
        image = QImage(165, 23, QImage.Format_RGB32) if horizontal else QImage(23, 165, QImage.Format_RGB32)
        image.setDevicePixelRatio(1.25)
        painter = QPainter(image)
        assert style.draw_scaled_scrollbar(option, painter, None)
        painter.end()
        return {
            (x, y)
            for y in range(image.height())
            for x in range(image.width())
            if image.pixelColor(x, y) == QColor("#00b000")
        }

    initial = capture(False)
    trailing = horizontal and rtl
    axis = 0 if horizontal else 1
    pressed = {p for p in initial if p[axis] >= 145} if trailing else {p for p in initial if p[axis] < 20}
    assert pressed and capture(True) == (initial - pressed) | {(x + 1, y + 1) for x, y in pressed}


def test_gtk4_disabled_scrollbar_snaps_both_checker_axes(tmp_path):
    from gtk_inputs import classic_toggle_fill_asset
    from gtk_scrollbars import classic_gtk4_scrollbar_css

    css = classic_gtk4_scrollbar_css(tmp_path, classic_toggle_fill_asset(tmp_path), dpi=120)
    enabled = css.split("scrollbar.horizontal > range > trough {", 1)[1].split("}", 1)[0]
    disabled = css.split("scrollbar.horizontal:disabled > range > trough {", 1)[1].split("}", 1)[0]
    assert ", -0.2px 0px;" in enabled
    assert ", 0.2px 0.4px;" in disabled
    assert "background-size:" in disabled and "8px 8px;" in disabled
