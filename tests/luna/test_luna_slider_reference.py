"""Luna thumb variants: pointed toward the marks, a box between two rows of them."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QSlider, QStyle, QStyleOptionSlider
from reference import qimage_to_pil


@pytest.mark.parametrize("orientation", (Qt.Horizontal, Qt.Vertical))
@pytest.mark.parametrize("ticks", (QSlider.NoTicks, QSlider.TicksAbove, QSlider.TicksBelow, QSlider.TicksBothSides))
def test_native_slider_shape_and_marks_follow_tick_position(qt_app, orientation, ticks):
    import chicago95luna

    style = chicago95luna.LunaStyle()
    slider = QSlider(orientation)
    slider.setStyle(style)
    slider.setPalette(chicago95luna.luna_palette())
    slider.setRange(0, 100)
    slider.setValue(50)
    slider.setTickInterval(25)
    slider.setTickPosition(ticks)
    slider.resize(180, 45) if orientation == Qt.Horizontal else slider.resize(45, 180)
    image = qimage_to_pil(slider.grab().toImage())
    option = QStyleOptionSlider()
    slider.initStyleOption(option)
    handle = style.subControlRect(QStyle.CC_Slider, option, QStyle.SC_SliderHandle, slider)
    thumb = image.crop((handle.x(), handle.y(), handle.right() + 1, handle.bottom() + 1))
    if orientation == Qt.Vertical:
        from PIL import Image

        thumb = thumb.transpose(Image.Transpose.TRANSPOSE)
    assert thumb.size == (11, 21)
    assert any(green - red > 100 for red, green, _ in thumb.get_flattened_data())

    def inked(x, y):
        return max(abs(a - b) for a, b in zip(thumb.getpixel((x, y)), (236, 233, 216), strict=True)) > 24

    def width(y):
        columns = [x for x in range(11) if inked(x, y)]
        return columns[-1] - columns[0] + 1

    ends = [[width(y) for y in rows] for rows in (range(5), range(20, 15, -1))]
    pointed, square = [1, 3, 5, 7, 9], [9, 11, 11, 11, 11]
    # XP's thumb points down unless its marks stand above it alone, or on both sides.
    assert ends == {
        QSlider.TicksAbove: [pointed, square],
        QSlider.TicksBothSides: [square, square],
    }.get(ticks, [square, pointed])
    marks = sum(pixel == (161, 161, 146) for pixel in image.get_flattened_data())
    assert marks == (0 if ticks == QSlider.NoTicks else 30 if ticks == QSlider.TicksBothSides else 15)
    slider.close()
