"""96-DPI controls for the Windows 7 Taskbar and Start Menu property sheet."""

import functools
import struct
from itertools import accumulate

import chicago95ui
from PySide6.QtCore import QPointF, QRect, Qt
from PySide6.QtGui import QColor, QFont, QGlyphRun, QPainter, QPen, QRawFont, QRegion
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGroupBox,
    QLabel,
    QPushButton,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionButton,
    QStyleOptionComboBox,
    QStyleOptionFrame,
    QStyleOptionGroupBox,
    QTabBar,
)


def taskbar_template_rect(x, y, width, height):
    """Explorer dialog 6 uses a 6 by 13 base unit. Its page starts one column and three rows before Qt's viewport."""
    return QRect((3 * x + 1) // 2 - 1, (13 * y + 4) // 8 - 3, (3 * width + 1) // 2, (13 * height + 4) // 8)


def taskbar_dialog_font():
    font = QFont()
    font.setFamilies(["Chicago95 Windows 7 Tahoma", "Tahoma", "Segoe UI", "Noto Sans"])
    font.setPixelSize(11)
    font.setHintingPreference(QFont.PreferFullHinting)
    return font


@functools.lru_cache(maxsize=1)
def taskbar_dialog_glyphs():
    raw = QRawFont.fromFont(taskbar_dialog_font())
    table = bytes(raw.fontTable("hdmx"))
    if not table:
        return raw, b""
    _, count, stride = struct.unpack_from(">HHI", table)
    records = (table[offset : offset + stride] for offset in range(8, 8 + count * stride, stride))
    widths = next((record[2:] for record in records if record[0] == raw.pixelSize()), b"")
    return raw, widths


class TaskbarCaption:
    """Position the installed Tahoma outlines at the 8-point GDI advances from the font's hdmx table."""

    def __init__(self, caption):
        self.text = caption.replace("&", "")
        self.mnemonic = caption.find("&")
        self.font, widths = taskbar_dialog_glyphs()
        self.glyphs = self.font.glyphIndexesForString(self.text)
        advances = (
            [widths[glyph] for glyph in self.glyphs]
            if widths
            else [round(point.x()) for point in self.font.advancesForGlyphIndexes(self.glyphs)]
        )
        self.positions = list(accumulate(advances, initial=0))

    def draw(self, painter, left, baseline, start=0, end=None):
        end = len(self.text) if end is None else end
        origin = left - self.positions[start]
        run = QGlyphRun()
        run.setRawFont(self.font)
        run.setGlyphIndexes(self.glyphs[start:end])
        run.setPositions([QPointF(origin + x, baseline) for x in self.positions[start:end]])
        painter.drawGlyphRun(QPointF(), run)
        if start <= self.mnemonic < end:
            first, last = self.positions[self.mnemonic : self.mnemonic + 2]
            painter.fillRect(origin + first, baseline + 1, last - first, 1, painter.pen().color())


class TaskbarTabBar(QTabBar):
    def __init__(self):
        super().__init__()
        self.setFont(taskbar_dialog_font())

    def tabSizeHint(self, index):
        size = super().tabSizeHint(index)
        text = self.tabText(index)
        size.setWidth(size.width() - self.fontMetrics().horizontalAdvance(text) + TaskbarCaption(text).positions[-1])
        return size


class TaskbarTextLabel(QLabel):
    def paintEvent(self, event):
        caption = TaskbarCaption(self.text())
        painter = QPainter(self)
        painter.setPen(self.palette().windowText().color())
        if caption.positions[-1] <= self.width() or not self.wordWrap():
            caption.draw(painter, 0, 11)
            return
        spaces = (i for i, char in enumerate(caption.text) if char == " " and caption.positions[i] <= self.width())
        wrap = max(spaces, default=0)
        if not wrap:
            painter.end()
            return super().paintEvent(event)
        caption.draw(painter, 0, 11, end=wrap)
        caption.draw(painter, 0, 24, start=wrap + 1)


class TaskbarGroupBox(QGroupBox):
    def paintEvent(self, _event):
        painter = QPainter(self)
        option = QStyleOptionGroupBox()
        self.initStyleOption(option)
        option.rect.adjust(0, 1, 0, 0)
        # The whole group box would cut its own gap, measured in the font of the widget.
        frame = QStyleOptionFrame()
        frame.initFrom(self)
        frame.rect = self.style().subControlRect(QStyle.CC_GroupBox, option, QStyle.SC_GroupBoxFrame, self)
        frame.features = option.features
        frame.lineWidth, frame.midLineWidth = option.lineWidth, option.midLineWidth
        caption = TaskbarCaption(self.title())
        title = QRect(7, 0, caption.positions[-1] + 4, 14)
        painter.setClipRegion(QRegion(self.rect()) - QRegion(title))
        self.style().drawPrimitive(QStyle.PE_FrameGroupBox, frame, painter, self)
        painter.setClipping(False)
        painter.setPen(self.palette().windowText().color())
        caption.draw(painter, 9, 12)


class TaskbarComboBox(QComboBox):
    def paintEvent(self, _event):
        painter = QPainter(self)
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        self.style().drawComplexControl(QStyle.CC_ComboBox, option, painter, self)
        painter.setPen(self.palette().buttonText().color())
        TaskbarCaption(self.currentText()).draw(painter, 4, 15)


class TaskbarDialogButton(QPushButton):
    def __init__(self, caption, parent=None, *, enabled=True):
        super().__init__(caption, parent)
        self.setFixedSize(*chicago95ui.DIALOG_BUTTON_SIZE)
        self.setEnabled(enabled)

    def paintEvent(self, _event):
        painter = QPainter(self)
        option = QStyleOptionButton()
        self.initStyleOption(option)
        option.text = ""
        self.style().drawControl(QStyle.CE_PushButton, option, painter, self)
        caption = TaskbarCaption(self.text())
        painter.setPen(self.palette().buttonText().color())
        caption.draw(painter, (self.width() - caption.positions[-1]) // 2, (self.height() + 9) // 2)


class TaskbarCheckBox(QCheckBox):
    def paintEvent(self, _event):
        painter = QPainter(self)
        option = QStyleOptionButton()
        self.initStyleOption(option)
        option.rect = QRect(0, (self.height() - 13) // 2, 13, 13)
        self.style().drawPrimitive(QStyle.PE_IndicatorCheckBox, option, painter, self)
        caption = TaskbarCaption(self.text())
        painter.setPen(self.palette().windowText().color())
        caption.draw(painter, 16, 14)
        if not self.hasFocus():
            return
        pen = QPen(QColor("#0f0f0f"), 1)
        pen.setDashPattern([1, 1])
        pen.setCapStyle(Qt.FlatCap)
        painter.setPen(pen)
        painter.drawRect(15, (self.height() - 15) // 2, caption.positions[-1] + 1, 14)


class GroupingMenuDelegate(QStyledItemDelegate):
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        if index.data(Qt.UserRole) == "auto":
            option.text = "Use the taskbar style default"


class GroupingComboBox(TaskbarComboBox):
    def __init__(self, parent):
        super().__init__(parent)
        self.setItemDelegate(GroupingMenuDelegate(self))

    def refresh(self, settings):
        effective = "always" if settings.get("TASKBAR_STYLE", "aero") == "aero" else "never"
        self.setItemText(self.findData("auto"), self.itemText(self.findData(effective)))
