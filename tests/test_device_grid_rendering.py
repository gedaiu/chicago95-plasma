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
    left, top, right, bottom = (math.floor(v + 0.5) for v in bounds.getCoords())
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
    # The scene reports the icon itself: once QMessageBox.Icon has been used, PySide cannot wrap Kirigami's Icon.
    scene = tmp_path / "icon.qml"
    scene.write_text(f'''import QtQuick
import "{directory.as_uri()}"
Item {{
    id: scene
    property real iconSize: 16
    readonly property real pixelScale: icon.pixelScale
    readonly property point iconOffset: Qt.point(icon.x, icon.y)
    readonly property real iconSpan: icon.width * icon.scale
    width: 100; height: 50
    Item {{
        objectName: "parentCell"
        x: 2.3; y: 3.7
        PixelAlignedIcon {{
            id: icon
            desiredX: 3.4; desiredY: 2.2
            width: scene.iconSize; height: scene.iconSize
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
    root.setProperty("iconSize", 13.2)
    for x, y in ((2.3, 3.7), (4.6, 8.1), (10.25, 15.75)):
        parent.setX(x)
        parent.setY(y)
        qt_app.processEvents()
        scale = root.property("pixelScale")
        offset = root.property("iconOffset")
        ox = (parent.x() + offset.x()) * scale
        oy = (parent.y() + offset.y()) * scale
        assert ox == pytest.approx(round(ox))
        assert oy == pytest.approx(round(oy))
        span = root.property("iconSpan") * scale
        assert span == pytest.approx(round(span))
    view.close()


def test_aero_caption_uses_explicit_output_scale_for_backing_artwork(qt_app):
    from conftest import REPO
    from PySide6.QtCore import QUrl
    from PySide6.QtQuick import QQuickView

    folder = REPO / "aero/aurorae"
    view = QQuickView()
    view.setInitialProperties(
        {
            "artwork": str(folder / "theme/maximize.svg"),
            "activeWindow": True,
            "hovered": False,
            "held": False,
            "closeButton": False,
            "width": 40 / 1.5,
            "height": 20,
            "outputScale": 1.5,
        }
    )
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


@pytest.mark.parametrize(
    "theme,dpi,shade",
    [
        ("Chicago95", 120, "@border_shade"),
        ("Chicago95Luna", 120, "#aca899"),
        ("Chicago95Aero", 144, "#a0a0a0"),
    ],
)
def test_gtk4_etched_separator_uses_physical_stroke(theme, dpi, shade):
    from gtk_geometry import gtk4_etched_separator_css

    css = gtk4_etched_separator_css(theme, dpi)
    stop, cap = (0.5, 1) if theme == "Chicago95Aero" else (1, 0.8)
    assert f"{shade} {stop:.6g}px, white {stop:.6g}px" in css
    assert f"background-size: {cap:.6g}px 100%" in css
    if theme == "Chicago95":
        assert "transform: translateX(-0.2px)" in css
    elif theme == "Chicago95Luna":
        assert "transform: translateX(-0.4px)" in css
    elif theme == "Chicago95Aero":
        assert "transform: scaleY(1.333333)" in css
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


@pytest.mark.parametrize("width", [3, 5, 9])
@pytest.mark.parametrize("upward", [False, True])
def test_shared_triangle_svg_renders_the_same_device_rows_as_qt(width, upward):
    from classic_input_geometry import triangle_path, triangle_rows
    from PySide6.QtCore import QByteArray
    from PySide6.QtSvg import QSvgRenderer

    height = (width + 1) // 2
    expected = QImage(width, height, QImage.Format_ARGB32)
    expected.fill(QColor("white"))
    painter = QPainter(expected)
    for row, inset, span in triangle_rows(width, upward=upward):
        painter.fillRect(inset, row, span, 1, QColor("black"))
    painter.end()
    actual = QImage(width, height, QImage.Format_ARGB32)
    actual.fill(QColor("white"))
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
        f'<path d="{triangle_path(width, upward=upward)}" fill="black"/></svg>'
    )
    painter = QPainter(actual)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    assert actual == expected


@pytest.mark.parametrize("gtk3", [False, True])
def test_spin_arrow_uses_a_native_device_canvas(tmp_path, gtk3):
    from xml.etree import ElementTree

    from gtk_inputs import classic_stacked_spin_css

    css = classic_stacked_spin_css(tmp_path, dpi=120, gtk3=gtk3)
    suffix = "gtk3-120" if gtk3 else "gtk4-120"
    asset = tmp_path / f"stacked-spin-up-disabled-{suffix}.svg"
    root = ElementTree.parse(asset).getroot()
    assert (root.get("width"), root.get("height")) == (("10", "8") if gtk3 else ("6", "4"))
    assert asset.as_uri() in css
    assert "background-size: 5px 4px" in css if gtk3 else "background-size: 4.8px 3.2px" in css
    assert asset.as_uri() not in classic_stacked_spin_css(tmp_path, dpi=96, gtk3=gtk3)


@pytest.mark.parametrize("rtl", [False, True])
def test_fractional_combo_arrow_press_uses_one_device_pixel(qt_app, rtl):
    from chicago95ui import ClassicStyle
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPalette
    from PySide6.QtWidgets import QStyle, QStyleOptionComboBox

    style = ClassicStyle("Windows")
    style.look = "1998"
    option = QStyleOptionComboBox()
    option.rect = QRect(0, 0, 136, 19)
    option.direction = Qt.RightToLeft if rtl else Qt.LeftToRight
    option.subControls = QStyle.SC_All
    option.palette.setColor(QPalette.ButtonText, QColor("#00a000"))

    def capture(pressed):
        option.state = QStyle.State_Enabled | (QStyle.State_Sunken if pressed else QStyle.State_None)
        image = QImage(170, 24, QImage.Format_RGB32)
        image.setDevicePixelRatio(1.25)
        painter = QPainter(image)
        assert style.draw_scaled_combo(option, painter)
        painter.end()
        return {
            (x, y)
            for y in range(image.height())
            for x in range(image.width())
            if image.pixelColor(x, y) == QColor("#00a000")
        }

    normal = capture(False)
    assert len(normal) == 25
    assert capture(True) == {(x + 1, y + 1) for x, y in normal}


@pytest.mark.parametrize("look", ["1995", "1998", "2000", "2001"])
def test_classic_password_mask_follows_the_look(qt_app, look):
    from chicago95ui import ClassicStyle
    from PySide6.QtWidgets import QStyle

    style = ClassicStyle("Windows")
    style.look = look
    mask = style.styleHint(QStyle.SH_LineEdit_PasswordCharacter)
    from classic_input_geometry import classic_password_character

    assert mask == ord(classic_password_character(look))
    assert mask == (0x25CF if look == "2001" else ord("*"))


@pytest.mark.parametrize("read_only,enabled", [(False, True), (True, True), (False, False)])
def test_fractional_entry_well_keeps_crisp_rings_and_correct_fill(qt_app, read_only, enabled):
    from chicago95ui import ClassicStyle
    from PySide6.QtGui import QPalette
    from PySide6.QtWidgets import QStyle, QStyleOptionFrame

    style = ClassicStyle("Windows")
    style.look = "1998"
    option = QStyleOptionFrame()
    option.rect = QRect(0, 0, 40, 19)
    option.lineWidth = 2
    option.state = (QStyle.State_Enabled if enabled else QStyle.State_None) | (
        QStyle.State_ReadOnly if read_only else QStyle.State_None
    )
    for role, value in (
        (QPalette.Base, "white"),
        (QPalette.Window, "#c0c0c0"),
        (QPalette.Dark, "#808080"),
        (QPalette.Shadow, "black"),
        (QPalette.Light, "white"),
        (QPalette.Midlight, "#dfdfdf"),
    ):
        option.palette.setColor(role, QColor(value))
    image = QImage(50, 24, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    painter = QPainter(image)
    style.drawPrimitive(QStyle.PE_PanelLineEdit, option, painter)
    painter.end()
    assert image.pixelColor(0, 0) == QColor("#808080")
    assert image.pixelColor(1, 1) == QColor("black")
    assert image.pixelColor(48, 22) == QColor("#dfdfdf")
    assert image.pixelColor(49, 23) == QColor("white")
    assert image.pixelColor(20, 10) == QColor("white" if enabled and not read_only else "#c0c0c0")


@pytest.mark.parametrize("look,x,y", [("1998", "-0.8", "-0.8"), ("2000", "1.6", "0.8"), ("2001", "1.6", "0.8")])
def test_gtk4_entry_alignment_moves_only_the_text_node(look, x, y):
    from gtk4_classic import classic_gtk4_entry_alignment

    css = classic_gtk4_entry_alignment(look, 120)
    assert f"entry:not(.flat) > text {{ transform: translate({x}px, {y}px); }}" in css
    assert ":dir(rtl)" in css
    assert "min-height" not in css and "padding" not in css
    assert not classic_gtk4_entry_alignment(look, 96)


@pytest.mark.parametrize("look,left,right", [("1998", 0, 4), ("2000", 2, 2), ("2001", 2, 2)])
def test_gtk3_entry_alignment_preserves_total_horizontal_inset(tmp_path, look, left, right):
    from gtk_inputs import classic_gtk3_controls_css

    css = classic_gtk3_controls_css(tmp_path, dpi=120, look=look)
    assert f"padding-left: {left}px; padding-right: {right}px;" in css
    assert left + right == 4
    assert ":not(spinbutton) > entry:not(.flat)" in css
    assert ":not(spinbutton) > entry:not(.flat)" not in classic_gtk3_controls_css(tmp_path, dpi=96, look=look)


@pytest.mark.parametrize("look,codepoint", [("1995", 42), ("1998", 42), ("2000", 42), ("2001", 8226)])
def test_gtk3_password_mask_uses_the_shared_character(tmp_path, look, codepoint):
    from gtk_inputs import classic_gtk3_controls_css

    css = classic_gtk3_controls_css(tmp_path, look=look)
    assert f"-GtkEntry-invisible-char: {codepoint};" in css


@pytest.mark.parametrize("look,size", [("1998", 12), ("2000", 12), ("2001", 14)])
def test_disabled_radio_preserves_white_outer_relief(look, size):
    from gtk_inputs import classic_radio_svg
    from PySide6.QtCore import QByteArray
    from PySide6.QtSvg import QSvgRenderer

    extent, svg = classic_radio_svg(look, disabled=True)
    assert extent == size
    image = QImage(extent, extent, QImage.Format_ARGB32)
    image.fill(QColor("transparent"))
    painter = QPainter(image)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    assert image.pixelColor(size // 2, size - 1) == QColor("white")
    assert image.pixelColor(size // 2, size // 2) == QColor("#c0c0c0" if look == "1998" else "#d4d0c8")


@pytest.mark.parametrize("look,y", [("1998", "-0.6"), ("2000", "-0.6"), ("2001", "-0.2")])
def test_labelled_gtk4_checkbox_has_independent_device_phase(tmp_path, look, y):
    from gtk_inputs import classic_checkbox_css

    css = classic_checkbox_css(tmp_path, look, dpi=120)
    assert f"checkbutton:dir(ltr) > check:nth-last-child(2) {{ transform: translate(0.2px, {y}px);" in css
    assert f"checkbutton:dir(rtl) > check:nth-last-child(2) {{ transform: translate(-0.2px, {y}px);" in css
    assert "nth-last-child(2)" not in classic_checkbox_css(tmp_path, look, dpi=96)


@pytest.mark.parametrize("look,inset", [("1998", 4), ("2000", 4), ("2001", 2)])
def test_gtk3_checkbox_caption_redistributes_margins(tmp_path, look, inset):
    from gtk_inputs import classic_checkbox_css

    css = classic_checkbox_css(tmp_path, look, dpi=120, gtk3=True)
    assert f"margin-left: -{inset}px; margin-right: {inset}px;" in css
    assert f"margin-left: {inset}px; margin-right: -{inset}px;" in css
    assert "margin-left: -" not in classic_checkbox_css(tmp_path, look, dpi=96, gtk3=True)


def test_classic_trackbar_120dpi_uses_shared_thumb_geometry(tmp_path):
    from xml.etree import ElementTree

    from gtk_sliders import slider_css

    gtk3 = slider_css("3.0", "1998", assets=tmp_path, dpi=120)
    gtk4 = slider_css("4.0", "1998", assets=tmp_path, dpi=120)
    dense = ElementTree.parse(tmp_path / "slider-vertical@2.svg").getroot()
    native = ElementTree.parse(tmp_path / "slider-vertical.svg").getroot()
    assert (dense.get("width"), dense.get("height"), dense.get("viewBox")) == ("42", "22", "0 0 26.25 13.75")
    assert (native.get("width"), native.get("height")) == ("26", "13")
    assert "background-size: 21px 11px" in gtk3
    assert "transform: translate(0.6px, -0.4px)" in gtk4
    assert "min-height: 22px" in gtk4
    assert "padding: 7px 4px 6px 0" in gtk4
    assert "slider-vertical%402.svg" in gtk3


@pytest.mark.parametrize("horizontal", [True, False])
@pytest.mark.parametrize("inverted", [True, False])
@pytest.mark.parametrize("add_page", [True, False])
def test_classic_page_press_only_repaints_its_device_track(qt_app, horizontal, inverted, add_page):
    from chicago95ui import ClassicStyle
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QStyle, QStyleOptionSlider

    style = ClassicStyle("Windows")
    style.look = "1998"
    option = QStyleOptionSlider()
    option.rect = QRect(0, 0, 132, 18) if horizontal else QRect(0, 0, 18, 132)
    option.orientation = Qt.Horizontal if horizontal else Qt.Vertical
    option.upsideDown = inverted
    option.direction = Qt.LeftToRight
    option.minimum, option.maximum, option.pageStep, option.sliderPosition = 0, 100, 25, 40
    option.subControls = QStyle.SC_All
    option.state = QStyle.State_Enabled

    def capture():
        image = QImage(165, 23, QImage.Format_RGB32) if horizontal else QImage(23, 165, QImage.Format_RGB32)
        image.setDevicePixelRatio(1.25)
        painter = QPainter(image)
        style.drawComplexControl(QStyle.CC_ScrollBar, option, painter)
        painter.end()
        return image

    idle = capture()
    option.state |= QStyle.State_Sunken
    option.activeSubControls = QStyle.SC_ScrollBarAddPage if add_page else QStyle.SC_ScrollBarSubPage
    pressed = capture()
    # The 125px track has a 25px thumb, positioned 40px into its 100px travel.
    thumb_start = 80 if inverted else 60
    low, high = (thumb_start + 25, 145) if add_page != inverted else (20, thumb_start)
    for y in range(idle.height()):
        for x in range(idle.width()):
            expected = idle.pixelColor(x, y)
            if low <= (x if horizontal else y) < high:
                expected = option.palette.shadow().color() if (x + y) % 2 else option.palette.dark().color()
            assert pressed.pixelColor(x, y) == expected, (x, y)
