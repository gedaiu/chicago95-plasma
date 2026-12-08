"""Windows 2000 controls for the graphical installer."""

import sys
from pathlib import Path

from chicago95ui import ClassicStyle
from PySide6.QtCore import Qt
from PySide6.QtGui import QPen
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QStyle, QStyleOptionButton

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
        self.draw_win95_button_bevel(option, painter, device_pixels=True)
        label = QStyleOptionButton(option)
        if option.state & (QStyle.State_Sunken | QStyle.State_On):
            label.rect.translate(1, 1)
        self.drawControl(QStyle.CE_PushButtonLabel, label, painter, widget)
        if option.state & QStyle.State_HasFocus:
            painter.save()
            pen = QPen(Qt.black, 1, Qt.CustomDashLine, Qt.FlatCap)
            pen.setDashPattern([1, 1])
            painter.setPen(pen)
            painter.drawRect(option.rect.adjusted(4, 4, -5, -5))
            painter.restore()
