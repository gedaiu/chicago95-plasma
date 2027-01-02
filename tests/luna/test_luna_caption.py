"""The title of Luna's frames that our own programs paint: XP's letters, and under an active title their shadow."""

import numpy as np
import pytest
from PySide6.QtCore import QPoint
from PySide6.QtGui import QColor, QFont, QImage, QPainter
from reference import qimage_to_pil

CAPTION, SHADOW = "Chicago95 Windows XP Caption 96 DPI", "Chicago95 Windows XP Caption Shadow 96 DPI"


@pytest.mark.parametrize("family", [CAPTION, SHADOW])
def test_caption_font_is_13_bold_pixels_fitted_to_the_grid_and_smoothed_in_grey(qt_app, family):
    from chicago95lunacaption import caption_font

    font = caption_font(family)
    assert (font.families()[:2], font.pixelSize(), font.bold()) == ([family, "Trebuchet MS"], 13, True)
    assert font.hintingPreference() == QFont.PreferFullHinting
    assert font.styleStrategy() == QFont.PreferAntialias | QFont.NoSubpixelAntialias


@pytest.mark.parametrize("active, colours", [(True, {"white", "#0a1883"}), (False, {"#d8e4f8"})])
def test_only_an_active_caption_casts_a_shadow(qt_app, active, colours):
    from chicago95lunacaption import paint_caption

    image = QImage(110, 22, QImage.Format_RGB32)
    image.fill(QColor("#0054e3"))
    with QPainter(image) as painter:
        paint_caption(painter, QPoint(4, 16), "Active Window", active)
    drawn = {tuple(pixel) for row in np.asarray(qimage_to_pil(image).convert("RGB")).tolist() for pixel in row}
    solid = {name for name in ("white", "#0a1883", "#d8e4f8") if QColor(name).getRgb()[:3] in drawn}
    assert solid == colours
