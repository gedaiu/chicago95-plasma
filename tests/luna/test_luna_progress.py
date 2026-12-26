"""Progress geometry, readable labels and fill clipping on real Qt widgets."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QProgressBar
from reference import qimage_to_pil


@pytest.fixture
def progress(qt_app):
    import chicago95luna

    bar = QProgressBar()
    style = chicago95luna.LunaStyle()
    bar.setStyle(style)
    bar.setPalette(chicago95luna.luna_palette())
    bar.setFont(chicago95luna.luna_font())
    yield bar
    bar.close()


@pytest.mark.parametrize("orientation", (Qt.Horizontal, Qt.Vertical))
@pytest.mark.parametrize("value", (0, 1, 55, 100))
@pytest.mark.parametrize("enabled", (True, False))
def test_progress_keeps_its_shaded_frame_clear_of_the_fill_and_its_text_black(progress, orientation, value, enabled):
    bar = progress
    bar.setOrientation(orientation)
    bar.setEnabled(enabled)
    bar.setValue(value)
    bar.resize(260, 17) if orientation == Qt.Horizontal else bar.resize(17, 160)
    bar.setTextVisible(False)
    plain = qimage_to_pil(bar.grab().toImage())
    bar.setTextVisible(True)
    labelled = qimage_to_pil(bar.grab().toImage())
    assert any(max(pixel) < 50 for pixel in labelled.get_flattened_data())
    assert plain.tobytes() != labelled.tobytes()
    # BLUE_PROGRESSTRACK: a grey line, its shadow above and to the left, and a light line inside each edge.
    middle = plain.width // 2 if orientation == Qt.Vertical else plain.width - 6
    column = [plain.getpixel((middle, y))[0] for y in (0, 1, 2, plain.height - 2, plain.height - 1)]
    if orientation == Qt.Horizontal or value == 0:
        assert column == [0x68, 0xBE, 0xEF, 0xEF, 0x68]
    pixels = {(x, y): plain.getpixel((x, y)) for y in range(plain.height) for x in range(plain.width)}
    greens = [place for place, (red, green, _) in pixels.items() if green - red > 100]
    assert bool(greens) == (value > 0)
    assert all(3 <= x < plain.width - 2 and 3 <= y < plain.height - 2 for x, y in greens)


@pytest.mark.parametrize("orientation", (Qt.Horizontal, Qt.Vertical))
@pytest.mark.parametrize("text_visible", (True, False))
def test_progress_default_thickness_is_seventeen_pixels(progress, orientation, text_visible):
    progress.setOrientation(orientation)
    progress.setTextVisible(text_visible)
    hint = progress.sizeHint()
    assert (hint.height() if orientation == Qt.Horizontal else hint.width()) == 17


@pytest.mark.parametrize("value", (0, 50, 100))
def test_native_120dpi_progress_segment_spacing(qt_app, value):
    """Verify the device-pixel segment geometry, not a scaled raster tile."""
    import chicago95luna
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtWidgets import QStyle, QStyleOptionProgressBar

    frame = QImage(95, 23, QImage.Format_RGB32)
    frame.setDevicePixelRatio(1.25)
    frame.fill(Qt.white)
    option = QStyleOptionProgressBar()
    option.rect = QRect(0, 0, 76, 18)
    option.minimum, option.maximum, option.progress = 0, 100, value
    option.state = QStyle.State_Enabled | QStyle.State_Horizontal
    painter = QPainter(frame)
    chicago95luna.paint_progress_groove(painter, option)
    chicago95luna.paint_progress_chunks(painter, option)
    painter.end()
    actual = qimage_to_pil(frame)
    # Win32 rounds the growing edge up to a whole segment, then clips the
    # last segment at the end of the native track.
    end = {0: 4, 50: 52, 100: 94}[value]
    expected = [4 <= x < end and (x - 4) % 8 < 6 for x in range(95)]
    greens = [actual.getpixel((x, 11))[1] - actual.getpixel((x, 11))[0] > 50 for x in range(95)]
    assert greens == expected
