import pytest
from PIL import Image
from reference import qimage_to_pil


def native_120_scrollbar(key):
    import json

    from .luna_tools_support import REFERENCES

    folder = REFERENCES / "themes/winxp/widget-gallery"
    page = "views" if key == "disabled" else "active"
    geometry = json.loads((folder / ("views-geometry.json" if key == "disabled" else "geometry.json")).read_text())
    left, top, _, _ = geometry["client"]
    x, y, width, height = geometry["controls"][f"scrollbar/{key}"]
    with Image.open(folder / f"{page}.png") as image:
        result = image.convert("RGB").crop((left + x, top + y, left + x + width, top + y + height))
    return result.transpose(Image.Transpose.TRANSPOSE) if key == "vertical" else result


@pytest.mark.parametrize("key,column", (("horizontal", 100), ("vertical", 80), ("disabled", 80)))
def test_120dpi_scrollbar_trough_matches_native(qt_app, key, column):
    from chicago95lunamarks import scrollbar_120_trough_svg
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    from reference import rgb565

    native = native_120_scrollbar(key).crop((column, 0, column + 1, 23))
    image = QImage(1, 23, QImage.Format_RGB32)
    image.fill(Qt.white)
    painter = QPainter(image)
    QSvgRenderer(scrollbar_120_trough_svg(True).encode()).render(painter)
    painter.end()
    assert rgb565(qimage_to_pil(image)).tobytes() == native.tobytes()


@pytest.mark.parametrize("key", ("horizontal", "vertical", "disabled"))
@pytest.mark.parametrize("forward", (False, True))
def test_120dpi_scrollbar_chevron_geometry_matches_native(qt_app, key, forward):
    import numpy as np
    from chicago95lunamarks import scrollbar_120_arrow_points
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QImage, QPainter, QPolygonF

    native = native_120_scrollbar(key)
    start = native.width - 21 if forward else 0
    pixels = np.asarray(native.crop((start, 0, start + 21, 23)))
    expected = np.all(pixels == (206, 203, 198), axis=2) if key == "disabled" else pixels[:, :, 0] < 100
    image = QImage(21, 23, QImage.Format_RGB32)
    image.fill(Qt.white)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing, False)
    painter.setPen(Qt.NoPen)
    painter.setBrush(Qt.black)
    painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in scrollbar_120_arrow_points(key != "vertical", forward)]))
    painter.end()
    actual = np.asarray(qimage_to_pil(image).convert("RGB"))[:, :, 0] < 100
    np.testing.assert_array_equal(actual, expected)
