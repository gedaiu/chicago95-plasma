"""Luna's Control Panel page at 96 DPI: XP's task pane and category view in blue over the shared Explorer page.

Measured in tests/references/themes/winxp/control-panel.png and control-panel/category.png."""

import chicago95ui
from chicago95explorer import (
    XpCategory,
    XpCategoryPage,
    XpClassicTaskPane,
    XpTaskGroup,
    blended,
    page_blend,
    paint_text,
)
from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPen, QPolygon, QRadialGradient
from PySide6.QtSvg import QSvgRenderer

LINK = QColor("#215DC6")
PANE_BLUES, DIVIDER_BLUES = ("#7BA2E7", "#6375D6"), ("#94BBFF", "#6375D6")
PRIMARY_HEADER = ((0, "#0049B5"), (0.32, "#0C4FBD"), (0.6, "#1A56C5"), (1, "#295ECF"))
SECONDARY_HEADER = ((0, "#FFFFFF"), (0.47, "#FFFFFF"), (1, "#C6D3F7"))
PRIMARY_BODY, SECONDARY_BODY = QColor("#EFF3FF"), QColor("#D6DFF7")
CATEGORY_PAGE, CATEGORY_HEADING = QColor("#6375D6"), QColor("#D6DFF7")
WATERMARK_SIZE = (284, 305)


def linear(start, end, stops):
    gradient = QLinearGradient(start, end)
    for position, colour in stops:
        gradient.setColorAt(position, QColor(colour))
    return gradient


def faded_strip(blues, height):
    """A column of XP's downward fade, whose levels it rounds down."""
    strip = QImage(1, height, QImage.Format_RGB32)
    first, last = (QColor(blue).getRgb()[:3] for blue in blues)
    for row in range(height):
        levels = (a + (b - a) * row // max(height - 1, 1) for a, b in zip(first, last, strict=True))
        strip.setPixelColor(0, row, QColor(*levels))
    return strip


class LunaTaskGroup(XpTaskGroup):
    """The header fades across; its two top corners are cut by two pixels and its chevrons sit in a disc."""

    HEADER_HEIGHT = 25
    FIRST_LINK, TITLE_BASELINE = 33, 18
    PRIMARY_TITLE_LEFT = 33

    def body_colour(self):
        return PRIMARY_BODY if self.picture else SECONDARY_BODY

    def colours(self):
        return QColor(PRIMARY_HEADER[0][1]), QColor(Qt.white) if self.picture else LINK

    def paint_disc(self, painter, centre):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        if self.picture:
            painter.setPen(QPen(QColor("#79A5E5"), 1.6))
            painter.setBrush(linear(centre - QPointF(5, 5), centre + QPointF(5, 5), ((0, "#3E6CCB"), (1, "#2A5AC4"))))
            painter.drawEllipse(centre, 7.7, 7.7)
        else:
            painter.setPen(Qt.NoPen)
            shadow = QRadialGradient(centre + QPointF(0.6, 1.4), 10)
            shadow.setColorAt(0.6, QColor(100, 120, 175, 130))
            shadow.setColorAt(1, QColor(100, 120, 175, 0))
            painter.setBrush(shadow)
            painter.drawEllipse(centre + QPointF(0.6, 1.4), 10, 10)
            painter.setPen(QPen(QColor("#B1B5DB"), 1.6))
            painter.setBrush(linear(centre, centre + QPointF(6, 6), ((0, "#FFFFFF"), (1, "#E8EEF4"))))
            painter.drawEllipse(centre, 8, 8)
        painter.restore()

    def paintEvent(self, _event):
        painter = QPainter(self)
        top, width, primary = self.header_top, self.width(), self.picture is not None
        bottom = top + self.header_height
        stops = PRIMARY_HEADER if primary else SECONDARY_HEADER
        painter.setPen(Qt.NoPen)
        painter.setBrush(linear(QPointF(0, 0), QPointF(width, 0), stops))
        outline = ((2, top), (width - 2, top), (width, top + 2), (width, bottom), (0, bottom), (0, top + 2))
        painter.drawPolygon(QPolygon([QPoint(x, y) for x, y in outline]))
        if self.opened:
            painter.fillRect(0, bottom, width, self.height() - bottom, Qt.white)
            painter.fillRect(1, bottom, width - 2, self.height() - bottom - 1, self.body_colour())
        chevron = 171 if primary else 170
        self.paint_disc(painter, QPointF(chevron + (1 if primary else 0.75), top + 11.5))
        painter.setPen(QColor(Qt.white) if primary else QColor("#0036A2"))
        self.paint_chevrons(painter, chevron, top + 7)
        ink = self.colours()[1]
        painter.setPen(ink)
        font = chicago95ui.classic_ui_font("2001", bold=True)
        paint_text(painter, self.title, font, self.PRIMARY_TITLE_LEFT if primary else 13, top + self.TITLE_BASELINE)
        if primary:
            painter.drawImage(0, 0, self.picture)
        if self.hasFocus():
            chicago95ui.paint_focus_dots(painter, QRect(3, top + 3, width - 6, self.header_height - 6), ink)


class LunaTaskPane(XpClassicTaskPane):
    FIRST_GROUP_TOP, GROUP_LEFT, GROUP_WIDTH = 12, 13, 185
    beside_categories = False
    GROUP = LunaTaskGroup

    def link_colours(self):
        return LINK, PRIMARY_BODY, SECONDARY_BODY

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), Qt.white)
        page = QRect(1, 0, self.width() - 2, self.height())
        rows = max(round(self.height() * self.devicePixelRatioF()), 1)
        painter.drawImage(page, faded_strip(PANE_BLUES, rows))
        if self.beside_categories:
            painter.drawImage(QRect(self.width() - 1, 0, 1, self.height()), faded_strip(DIVIDER_BLUES, rows))
        painter.fillRect(0, self.height() - 1, self.width(), 1, Qt.white)


class LunaCategory(XpCategory):
    def ink(self):
        return QColor(Qt.white)

    def paint_picture(self, painter):
        behind = self.parentWidget().property("backdrop").copy(QRect(self.pos(), self.picture.size()))
        painter.drawImage(0, 0, blended(self.picture, behind, page_blend))


class LunaCategoryPage(XpCategoryPage):
    HEADING, FIRST = (24, 47), (21, 69)
    CATEGORY = LunaCategory

    def __init__(self, categories, watermark):
        self.watermark = QSvgRenderer(str(watermark))
        super().__init__(categories)

    def category_picture(self, path):
        return QImage(str(path))

    def heading_colour(self):
        return CATEGORY_HEADING

    def place_categories(self):
        super().place_categories()
        backdrop = QImage(self.page.size(), QImage.Format_RGB32)
        backdrop.fill(CATEGORY_PAGE)
        width, height = WATERMARK_SIZE
        painter = QPainter(backdrop)
        painter.setRenderHint(QPainter.Antialiasing)
        self.watermark.render(painter, QRectF(backdrop.width() - width, backdrop.height() - 1 - height, width, height))
        painter.fillRect(0, backdrop.height() - 1, backdrop.width(), 1, Qt.white)
        painter.end()
        self.page.setProperty("backdrop", backdrop)

    def paint_page(self, painter):
        painter.drawImage(0, 0, self.page.property("backdrop"))
        super().paint_page(painter)
