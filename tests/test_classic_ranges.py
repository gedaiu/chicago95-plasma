"""Native classic GTK ranges against Qt and the reference-tested 9x slider shape."""

import json
import sys
from itertools import pairwise
from pathlib import Path

import pytest
from PIL import Image, ImageChops
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QProgressBar, QScrollBar, QSlider, QStyle, QStyleOptionProgressBar, QStyleOptionSlider
from reference import qimage_to_pil, rgb565

sys.path.insert(0, str(Path(__file__).parent / "luna"))
from test_luna_gtk_visual_consistency import load_images  # noqa: E402

STATES = ("normal", "start", "end", "disabled", "hovered", "pressed")


@pytest.fixture(scope="module")
def classic_ranges(tmp_path_factory, qt_app):
    from showcase import gtk_controls

    folder = tmp_path_factory.mktemp("classic-ranges")
    gtk_controls("1995", folder, audit=True, audit_kinds=("slider", "slider-before", "slider-after", "progress"))
    return load_images(folder, "#c0c0c0")


@pytest.mark.parametrize("point", (None, "before", "after"))
@pytest.mark.parametrize("orientation", ("horizontal", "vertical"))
@pytest.mark.parametrize("state", STATES)
def test_classic_sliders_match_between_gtk_versions(classic_ranges, point, orientation, state):
    kind = "slider" + (f"-{point}" if point else "")
    a, b = (classic_ranges[v, kind, f"{state}-{orientation}"] for v in ("3.0", "4.0"))
    assert a.size == b.size
    assert ImageChops.difference(a, b).getbbox() is None


@pytest.mark.parametrize("point", (None, "before", "after"))
@pytest.mark.parametrize("orientation", ("horizontal", "vertical"))
@pytest.mark.parametrize("state", STATES)
def test_classic_gtk_thumb_matches_actual_qt(qt_app, classic_ranges, point, orientation, state):
    horizontal = orientation == "horizontal"
    slider = QSlider(Qt.Horizontal if horizontal else Qt.Vertical)
    slider.setTickPosition({None: QSlider.NoTicks, "before": QSlider.TicksAbove, "after": QSlider.TicksBelow}[point])
    slider.setEnabled(state != "disabled")
    slider.resize(180, 30) if horizontal else slider.resize(30, 180)
    option = QStyleOptionSlider()
    slider.initStyleOption(option)
    option.subControls = QStyle.SC_SliderHandle
    if state == "hovered":
        option.state |= QStyle.State_MouseOver
    if state == "pressed":
        option.state |= QStyle.State_Sunken
    option.activeSubControls = QStyle.SC_SliderHandle
    rect = slider.style().subControlRect(QStyle.CC_Slider, option, QStyle.SC_SliderHandle, slider)
    image = QImage(slider.size(), QImage.Format_RGB32)
    image.fill("#ff00ff")
    painter = QPainter(image)
    slider.style().drawComplexControl(QStyle.CC_Slider, option, painter, slider)
    painter.end()
    thumb = qimage_to_pil(image).crop((rect.x(), rect.y(), rect.right() + 1, rect.bottom() + 1))
    # Transparent corners expose the channel below; compare every opaque thumb pixel.
    pixels = [
        (x, y, thumb.getpixel((x, y)))
        for y in range(thumb.height)
        for x in range(thumb.width)
        if thumb.getpixel((x, y)) != (255, 0, 255)
    ]
    kind = "slider" + (f"-{point}" if point else "")
    for version in ("3.0", "4.0"):
        gtk = classic_ranges[version, kind, f"{state}-{orientation}"]
        matches = [
            (left, top)
            for top in range(gtk.height - thumb.height + 1)
            for left in range(gtk.width - thumb.width + 1)
            if all(gtk.getpixel((left + x, top + y)) == colour for x, y, colour in pixels)
        ]
        assert len(matches) == 1, (version, point, orientation, state, matches)


@pytest.mark.parametrize("orientation", ("horizontal", "vertical"))
@pytest.mark.parametrize("state", ("empty", "low", "half", "full", "disabled", "inverted", "rtl"))
def test_classic_progress_inset_and_thickness(qt_app, classic_ranges, orientation, state):
    a, b = (classic_ranges[v, "progress", f"{state}-{orientation}"] for v in ("3.0", "4.0"))
    assert a.size == b.size
    assert ImageChops.difference(a, b).getbbox() is None
    if orientation == "vertical":
        a = a.transpose(Image.Transpose.TRANSPOSE)
    from showcase import themed

    # Compare both toolkits at the height requested by the Win32 gallery.
    # Qt's default sizeHint is taller than that fixed-height native control.
    with themed(qt_app, "1995"):
        bar = QProgressBar()
        bar.setTextVisible(False)
        bar.setValue(100)
        bar.resize(260, 18)
        qt = qimage_to_pil(bar.grab().toImage())
        bar.close()
    assert a.height == qt.height == 18
    assert next(x for x in range(qt.width) if qt.getpixel((x, 2)) == (0, 0, 128)) == 2
    for x in range(1, a.width - 1):
        for y in (1, 16):
            assert a.getpixel((x, y)) == (192, 192, 192)
    if state == "full":
        assert a.getpixel((2, 2)) == (0, 0, 128)


HIGH_DPI_CLASSIC_LOOKS = (("win98", "1998"), ("win2k", "2000"), ("winxp-classic", "2001"))


def native_control(theme, key, *, views=False):
    tests = Path(__file__).parent
    native = tests / "references/themes" / theme / "widget-gallery"
    geometry = json.loads((native / ("views-geometry.json" if views else "geometry.json")).read_text())
    layout_path = tests / "visual/gallery" / ("views.json" if views else "controls.json")
    layout = json.loads(layout_path.read_text())["controls"][key]
    x, y, width, height = geometry["controls"][key]
    left, top, client_width, client_height = geometry["client"]
    with Image.open(native / ("views.png" if views else "active.png")) as screenshot:
        expected = screenshot.convert("RGB").crop((left + x, top + y, left + x + width, top + y + height))
    return expected, layout, (x, y, x + width, y + height), (client_width, client_height)


@pytest.mark.parametrize(("theme", "look"), HIGH_DPI_CLASSIC_LOOKS)
@pytest.mark.parametrize(("state", "value"), (("empty", 0), ("half", 50), ("full", 100), ("vertical", 50)))
def test_classic_qt_progress_matches_native_120_dpi(qt_app, theme, look, state, value):
    from showcase import themed

    vertical = state == "vertical"
    expected, layout, crop, client_size = native_control(theme, f"progress/{state}", views=vertical)
    image = QImage(*client_size, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    image.fill(Qt.white)
    with themed(qt_app, look):
        option = QStyleOptionProgressBar()
        option.rect = QRect(*layout)
        option.palette = qt_app.palette()
        option.minimum, option.maximum, option.progress = 0, 100, value
        option.state = QStyle.State_Enabled if vertical else QStyle.State_Enabled | QStyle.State_Horizontal
        painter = QPainter(image)
        qt_app.style().drawControl(QStyle.CE_ProgressBar, option, painter)
        painter.end()
    actual = qimage_to_pil(image).crop(crop)
    # The NT reference guests stored the screenshot colours as RGB565.
    assert ImageChops.difference(actual if look == "1998" else rgb565(actual), expected).getbbox() is None


@pytest.mark.parametrize(("theme", "look"), HIGH_DPI_CLASSIC_LOOKS)
@pytest.mark.parametrize("axis", ("horizontal", "vertical"))
def test_classic_qt_scrollbar_matches_native_120_dpi(qt_app, theme, look, axis):
    from showcase import themed

    expected, layout, crop, client_size = native_control(theme, f"scrollbar/{axis}")
    image = QImage(*client_size, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    image.fill(Qt.white)
    with themed(qt_app, look):
        bar = QScrollBar(Qt.Horizontal if axis == "horizontal" else Qt.Vertical)
        bar.setRange(0, 80)
        bar.setPageStep(20)
        bar.setValue(25)
        option = QStyleOptionSlider()
        bar.initStyleOption(option)
        option.rect = QRect(*layout)
        option.subControls = QStyle.SC_All
        painter = QPainter(image)
        bar.style().drawComplexControl(QStyle.CC_ScrollBar, option, painter, bar)
        painter.end()
    actual = qimage_to_pil(image).crop(crop)
    assert ImageChops.difference(actual if look == "1998" else rgb565(actual), expected).getbbox() is None


@pytest.mark.parametrize(("theme", "look"), HIGH_DPI_CLASSIC_LOOKS)
@pytest.mark.parametrize("axis", ("horizontal", "vertical", "disabled"))
def test_classic_qt_slider_matches_native_120_dpi(qt_app, theme, look, axis):
    from showcase import themed

    expected, layout, crop, client_size = native_control(theme, f"slider/{axis}", views=axis == "disabled")
    image = QImage(*client_size, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    with themed(qt_app, look):
        image.fill(qt_app.palette().window().color())
        slider = QSlider(Qt.Vertical if axis == "vertical" else Qt.Horizontal)
        slider.setEnabled(axis != "disabled")
        slider.setInvertedAppearance(axis == "vertical")
        slider.setRange(0, 100)
        slider.setValue(25)
        option = QStyleOptionSlider()
        slider.initStyleOption(option)
        option.rect = QRect(*layout)
        option.subControls = QStyle.SC_SliderGroove | QStyle.SC_SliderHandle
        painter = QPainter(image)
        slider.style().drawComplexControl(QStyle.CC_Slider, option, painter, slider)
        painter.end()
    actual = qimage_to_pil(image).crop(crop)
    assert ImageChops.difference(actual if look == "1998" else rgb565(actual), expected).getbbox() is None


@pytest.mark.parametrize(("theme", "look"), HIGH_DPI_CLASSIC_LOOKS)
@pytest.mark.parametrize("selected", (0, 1))
def test_classic_qt_tab_overlap_matches_native_120_dpi(qt_app, theme, look, selected):
    from PySide6.QtWidgets import QTabWidget, QWidget
    from showcase import themed

    state = "second" if selected else "first"
    expected, (_, _, width, height), _, _ = native_control(theme, f"tabs/{state}", views=bool(selected))
    image = QImage(round(width * 1.25), round(height * 1.25), QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    with themed(qt_app, look):
        qt_app.style().caption_dpi = "120"
        notebook = QTabWidget()
        notebook.addTab(QWidget(), "General")
        notebook.addTab(QWidget(), "Details")
        notebook.setCurrentIndex(selected)
        notebook.resize(width, height)
        notebook.show()
        qt_app.processEvents()
        image.fill(qt_app.palette().window().color())
        notebook.render(image)
        center = notebook.tabBar().tabRect(selected).center().x() + notebook.tabBar().x()
        notebook.close()

    actual = qimage_to_pil(image)
    if look != "1998":
        actual = rgb565(actual)
    # The unoccupied part of the header carries both pane bevel rows. The
    # selected tab covers them, so its center keeps the ordinary page color.
    rail = (160, 22, 185, 26)
    selected_seam = (round(center * 1.25), 23, round(center * 1.25) + 1, 25)
    assert ImageChops.difference(actual.crop(rail), expected.crop(rail)).getbbox() is None
    assert ImageChops.difference(actual.crop(selected_seam), expected.crop(selected_seam)).getbbox() is None


@pytest.mark.parametrize(("theme", "look"), HIGH_DPI_CLASSIC_LOOKS)
@pytest.mark.parametrize("state", ("rest", "default", "pressed", "disabled", "toggled"))
def test_classic_qt_button_bevel_matches_native_120_dpi(qt_app, theme, look, state):
    from PySide6.QtWidgets import QPushButton, QStyleOptionButton
    from showcase import themed

    expected, layout, crop, client_size = native_control(theme, f"button/{state}", views=state == "toggled")
    image = QImage(*client_size, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    with themed(qt_app, look):
        image.fill(qt_app.palette().window().color())
        button = QPushButton("Button")
        button.setDefault(state == "default")
        button.setDown(state == "pressed")
        button.setEnabled(state != "disabled")
        if state == "toggled":
            button.setCheckable(True)
            button.setChecked(True)
        option = QStyleOptionButton()
        button.initStyleOption(option)
        option.rect = QRect(*layout)
        painter = QPainter(image)
        painter.setFont(button.font())
        button.style().drawControl(QStyle.CE_PushButton, option, painter, button)
        painter.end()
    actual = qimage_to_pil(image).crop(crop)
    if look != "1998":
        actual = rgb565(actual)
    width, height = expected.size
    edges = ((0, 0, width, 4), (0, height - 4, width, height), (0, 4, 8, height - 4), (width - 8, 4, width, height - 4))
    for edge in edges:
        assert ImageChops.difference(actual.crop(edge), expected.crop(edge)).getbbox() is None


@pytest.mark.parametrize("state", STATES)
def test_classic_horizontal_channel_has_reference_bevel(classic_ranges, state):
    for version in ("3.0", "4.0"):
        image = classic_ranges[version, "slider-after", f"{state}-horizontal"]
        # A point far from the thumb, including either endpoint state.
        x = 20 if state == "end" else 150
        assert [image.getpixel((x, y)) for y in range(7, 11)] == [
            (128, 128, 128),
            (0, 0, 0),
            (192, 192, 192),
            (255, 255, 255),
        ]


@pytest.mark.parametrize(("theme", "look"), HIGH_DPI_CLASSIC_LOOKS)
@pytest.mark.parametrize("axis", ("horizontal", "vertical", "disabled"))
def test_classic_gtk4_stepper_arrow_is_the_only_ink_inside_the_native_cap_at_120_dpi(
    qt_app, tmp_path, theme, look, axis
):
    from classic_scrollbar import SCROLLBAR_STEPPER_120
    from gtk_scrollbars import classic_gtk4_scrollbar_css
    from PySide6.QtSvg import QSvgRenderer

    disabled = axis == "disabled"
    expected, *_ = native_control(theme, f"scrollbar/{axis}", views=disabled)
    css = classic_gtk4_scrollbar_css(tmp_path, tmp_path / "checker.svg", dpi=120)
    vertical = axis == "vertical"
    state = ":disabled" if disabled else ""
    nodes = (" > range > trough", " > range")
    for end, node in enumerate(nodes):
        selector = f'scrollbar.{"vertical" if vertical else "horizontal"}{state}{node} {{ --device-mark: url("'
        path = Path(css.split(selector, 1)[1].split('"', 1)[0].removeprefix("file://"))
        offset = (expected.height if vertical else expected.width) - SCROLLBAR_STEPPER_120 if end else 0
        x, y = (0, offset) if vertical else (offset, 0)
        # The two bevel rings are the theme's: inside them the cap is its face and the arrow.
        well = expected.crop((x + 2, y + 2, x + SCROLLBAR_STEPPER_120 - 2, y + SCROLLBAR_STEPPER_120 - 2)).convert(
            "RGB"
        )
        face = well.getpixel((0, 0))
        svg = QSvgRenderer(str(path))
        image = QImage(svg.defaultSize(), QImage.Format_RGB32)
        image.fill(QColor(*face))
        painter = QPainter(image)
        svg.render(painter)
        painter.end()
        drawn = qimage_to_pil(image).convert("RGB")
        drawn = drawn if look == "1998" else rgb565(drawn)
        ink = ImageChops.difference(well, Image.new("RGB", well.size, face)).getbbox()
        own = ImageChops.difference(drawn, Image.new("RGB", drawn.size, face)).getbbox()
        assert ImageChops.difference(well.crop(ink), drawn.crop(own)).getbbox() is None


@pytest.mark.parametrize("horizontal", (True, False))
def test_enlarged_classic_slider_tip_has_straight_sides(horizontal):
    from classic_trackbar import win95_thumb_svg
    from PySide6.QtCore import QByteArray
    from PySide6.QtSvg import QSvgRenderer

    svg = QSvgRenderer(QByteArray(win95_thumb_svg(horizontal, False, dpi=120).encode()))
    scale = 4
    image = QImage(svg.defaultSize() * scale, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    svg.render(painter)
    painter.end()

    # Each output scanline across the straight tip must narrow by one pixel
    # on either side, including scanlines between the original pixel centres.
    edges = []
    for row in range(21 * scale, 25 * scale):
        ink = [
            col
            for col in range(13 * scale)
            if image.pixelColor(col if horizontal else row, row if horizontal else col).alpha() >= 128
        ]
        edges.append((ink[0], ink[-1]))
    assert all((left + 1, right - 1) == following for (left, right), following in pairwise(edges))
