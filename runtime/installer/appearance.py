"""Windows 2000 controls for the graphical installer."""

import sys
from pathlib import Path

from chicago95ui import ClassicStyle, begin_device_pixel_paint
from PySide6.QtCore import Qt
from PySide6.QtGui import QPen
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QStyle

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "aurorae"))
from bevel import caption_face, caption_glyph, svg  # noqa: E402


def caption_close_face(parent, pressed):
    face = caption_face(0, 0, ("#d4d0c8", "#d4d0c8", "#808080", "#404040"), pressed)
    offset = int(pressed)
    glyph = caption_glyph("close", "#000000", offset, offset)
    return QSvgRenderer(svg(16, 14, face + glyph).encode(), parent)


class SetupStyle(ClassicStyle):
    look = "2000"

    def drawControl(self, element, option, painter, widget=None):
        if element != QStyle.CE_PushButton:
            return super().drawControl(element, option, painter, widget)
        rect = begin_device_pixel_paint(painter, option.rect)
        self.draw_win95_button_bevel(option, painter, rect=rect, device_pixels=True)
        painter.restore()
        self.drawControl(QStyle.CE_PushButtonLabel, option, painter, widget)
        if option.state & QStyle.State_HasFocus:
            focus = begin_device_pixel_paint(painter, option.rect.adjusted(4, 4, -4, -4))
            pen = QPen(Qt.black, 1, Qt.CustomDashLine, Qt.FlatCap)
            pen.setDashPattern([1, 1])
            painter.setPen(pen)
            painter.drawRect(focus.adjusted(0, 0, -1, -1))
            painter.restore()
