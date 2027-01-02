"""The title of a Luna frame, in the letters Setup takes from Trebuchet as Windows XP smooths them."""

from PySide6.QtCore import QPoint
from PySide6.QtGui import QColor, QFont

CAPTION, SHADOW = "Chicago95 Windows XP Caption 96 DPI", "Chicago95 Windows XP Caption Shadow 96 DPI"
FALLBACKS = ["Trebuchet MS", "Liberation Sans", "Noto Sans"]


def caption_font(family):
    font = QFont()
    font.setFamilies([family, *FALLBACKS])
    font.setPixelSize(13)
    font.setBold(True)
    font.setStyleStrategy(QFont.PreferAntialias | QFont.NoSubpixelAntialias)
    font.setHintingPreference(QFont.PreferFullHinting)
    return font


def paint_caption(painter, at, caption, active=True):
    if active:
        painter.setFont(caption_font(SHADOW))
        painter.setPen(QColor("#0A1883"))
        painter.drawText(at + QPoint(1, 1), caption)
    painter.setFont(caption_font(CAPTION))
    painter.setPen(QColor("#FFFFFF" if active else "#D8E4F8"))
    painter.drawText(at, caption)
