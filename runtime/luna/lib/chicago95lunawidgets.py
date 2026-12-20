"""The smaller Windows XP Luna controls of LunaStyle: tool buttons, tool tips, menu bar items, status bars, size
grips, frames, tree branch boxes and focus rectangles.

  tool button   hover: white face, 1px #7A98AF; pressed: #DCDAD1 .. #E1E0D8 .. #EBEAE5, 1px #9D9D92; radius 3
                (gtk-2.0/Buttons/button-toolbar-active and -pressed of the B00merang Luna theme)
  tool tip      #FFFFE1 face, 1px #000000
  menu bar      face #ECE9D8; the open or hovered item #316AC5 with white text
  status bar    face #ECE9D8, a 1px #ACA899 line on top
  size grip     three diagonals of 2px #ACA899 dots, each with a white dot below and right
  frame         1px #7F9DB9 (fields, lists, text areas)
  branch box    9x9, border #7898B5 with rounded corners, white .. #D2CCBF face, black + or -
  focus         1px dotted #000000
"""

from math import floor

from chicago95luna import (
    FIELD_BORDER,
    blend_rows,
    device_pixels,
    fill_rows,
    gradient_rows,
    rounded_path,
    stroke_rect,
    stroke_rounded,
    window_cells,
)
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPalette, QPen
from PySide6.QtWidgets import QStyle, QWidget

TOOL_HOVER_FACE, TOOL_HOVER_BORDER = "#FFFFFF", "#7A98AF"
TOOL_PRESSED_FACE = ["#DCDAD1", "#E1E0D8", "#EBEAE5"]
TOOL_PRESSED_BORDER = "#9D9D92"
TOOL_RADIUS = 3
TIP_FACE, TIP_BORDER = "#FFFFE1", "#000000"
BAR_FACE, BAR_LINE = "#ECE9D8", "#ACA899"
STATUS_120_TOP_ROWS = ("#969286", "#B8BCB0", "#D6D6C5", "#E8E4D2")
STATUS_120_BOTTOM_ROWS = (
    "#EEEAD6",
    "#ECEAD6",
    "#EBE8D6",
    "#E8E6D4",
    "#E6E5D0",
    "#E2E0CB",
    "#DED9C6",
    "#DCD6C6",
    "#D8DCC8",
)
# Device pixels from the bar's end, and the colour laid over it there.
STATUS_120_HIGHLIGHT = ((0, (238, 240, 234, 255)), (29, (238, 240, 234, 112)), (41, (238, 240, 234, 0)))
STATUS_120_EDGE_GLOW = (
    (0, (238, 240, 234, 77)),
    (5, (238, 240, 234, 41)),
    (25, (238, 240, 234, 36)),
    (40, (238, 240, 234, 0)),
)
STATUS_120_SEPARATOR = ("#CAC6B2", "#FFFFFF")
STATUS_120_END_TINT = ((0, (236, 233, 176, 31)), (11, (236, 233, 176, 31)), (13, (236, 233, 176, 0)))
GRIP_DOT, GRIP_SHADOW = "#ACA899", "#FFFFFF"
BRANCH_BORDER = "#7898B5"
BRANCH_FACE = ("#FFFFFF", "#D2CCBF")
BRANCH_SIZE = 9
BRANCH_120_CENTRE = (13, 10)
BRANCH_120_REACH = 8
BRANCH_120_FACE = ((0, "#FFFFFF"), (0.45, "#F7F7F5"), (0.75, "#E0DBD2"), (1, "#C2B6A2"))
TREE_LINE = "#ACA899"
FOCUS_COLOUR = "#000000"


def paint_tool_button(painter, option):
    pressed = bool(option.state & (QStyle.State_Sunken | QStyle.State_On))
    hovered = bool(option.state & QStyle.State_MouseOver)
    if not (pressed or hovered) or not option.state & QStyle.State_Enabled:
        return
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setClipPath(rounded_path(option.rect, TOOL_RADIUS), Qt.IntersectClip)
    painter.setRenderHint(QPainter.Antialiasing, False)
    if pressed:
        fill_rows(painter, option.rect, gradient_rows(TOOL_PRESSED_FACE, option.rect.height()))
    else:
        painter.fillRect(option.rect, QColor(TOOL_HOVER_FACE))
    painter.restore()
    stroke_rounded(painter, option.rect, TOOL_RADIUS, TOOL_PRESSED_BORDER if pressed else TOOL_HOVER_BORDER)


def paint_tip_label(painter, option):
    painter.fillRect(option.rect, QColor(TIP_FACE))
    stroke_rect(painter, option.rect, TIP_BORDER)


def paint_menu_bar_area(painter, option):
    painter.fillRect(option.rect, QColor(BAR_FACE))


def paint_menu_bar_item(painter, option):
    selected = bool(option.state & (QStyle.State_Selected | QStyle.State_Sunken)) and bool(
        option.state & QStyle.State_Enabled
    )
    painter.fillRect(option.rect, option.palette.brush(QPalette.Highlight if selected else QPalette.Window))
    colour = QColor(option.palette.color(QPalette.HighlightedText if selected else QPalette.WindowText))
    if not option.state & QStyle.State_Enabled:
        colour = QColor("#ACA899")
    painter.setPen(colour)
    painter.setFont(option.font)
    painter.drawText(option.rect, Qt.AlignCenter | Qt.TextShowMnemonic | Qt.TextSingleLine, option.text)


def fading(start, end, stops):
    gradient = QLinearGradient(start, 0, end, 0)
    gradient.setCoordinateMode(QLinearGradient.LogicalMode)
    reach = abs(end - start)
    gradient.setStops([(distance / reach, QColor(*colour)) for distance, colour in stops])
    return gradient


def paint_status_bar_120(painter, option):
    """XP's 120-DPI bar: device rows shaded from each edge, a highlight fading in from the left, fainter over the
    shaded rows, and a right end with a little blue drained from it."""
    painter.save()
    bar, _ = device_pixels(painter, option.rect)
    left, right, width = bar.left(), bar.right() + 1, bar.width()
    top_rows, lit_bottom_rows = len(STATUS_120_TOP_ROWS), 6
    bottom = bar.bottom() + 1 - len(STATUS_120_BOTTOM_ROWS)
    face = QRect(left, bar.top() + top_rows, width, bar.height() - top_rows - lit_bottom_rows)
    painter.fillRect(bar, QColor(BAR_FACE))
    fill_rows(painter, QRect(left, bar.top(), width, top_rows), STATUS_120_TOP_ROWS)
    fill_rows(painter, QRect(left, bottom, width, len(STATUS_120_BOTTOM_ROWS)), STATUS_120_BOTTOM_ROWS)
    painter.fillRect(
        face.intersected(QRect(left, face.top(), 41, face.height())), fading(left, left + 41, STATUS_120_HIGHLIGHT)
    )
    for edge in (QRect(left, bar.top(), 40, top_rows), QRect(left, face.bottom() + 1, 40, lit_bottom_rows)):
        painter.fillRect(edge, fading(left, left + 40, STATUS_120_EDGE_GLOW))
    painter.fillRect(QRect(right - 13, face.top(), 13, face.height()), fading(right, right - 13, STATUS_120_END_TINT))
    painter.restore()


def device_extent(painter):
    """The painted surface in device pixels: a widget measures itself in logical pixels, an image in its own."""
    surface = painter.device()
    scale = surface.devicePixelRatioF() if isinstance(surface, QWidget) else 1
    return floor(surface.width() * scale + 0.5), floor(surface.height() * scale + 0.5)


def paint_status_pane_end(painter, option):
    """XP's 120-DPI pane ends in a separator inside the face between the bar's shaded rows; panes have no frame.
    The last pane's frame reaches past the bar, whose end the separator keeps to."""
    scale = painter.device().devicePixelRatioF()
    if scale != 1.25:
        return
    bar_width, bar_height = device_extent(painter)
    end = min(floor((option.rect.left() + option.rect.width()) * scale + 0.5), bar_width)
    top = len(STATUS_120_TOP_ROWS)
    painter.save()
    painter.scale(1 / scale, 1 / scale)
    for column, colour in enumerate(STATUS_120_SEPARATOR, start=end - len(STATUS_120_SEPARATOR)):
        painter.fillRect(column, top, 1, bar_height - top - 2, QColor(colour))
    painter.restore()


def paint_status_bar(painter, option):
    if painter.device().devicePixelRatioF() == 1.25:
        return paint_status_bar_120(painter, option)
    painter.fillRect(option.rect, QColor(BAR_FACE))
    painter.fillRect(option.rect.left(), option.rect.top(), option.rect.width(), 1, QColor(BAR_LINE))


def paint_size_grip(painter, option):
    right, bottom = option.rect.right(), option.rect.bottom()
    for diagonal in range(3):
        for dot in range(diagonal + 1):
            x, y = right - 2 - 4 * dot, bottom - 2 - 4 * (diagonal - dot)
            painter.fillRect(x + 1, y + 1, 2, 2, QColor(GRIP_SHADOW))
            painter.fillRect(x, y, 2, 2, QColor(GRIP_DOT))


def paint_frame(painter, option):
    painter.save()
    stroke_rect(painter, window_cells(painter, option.rect), FIELD_BORDER)
    painter.restore()


def paint_scroll_area_frame(painter, option, viewport):
    """A frame of one logical pixel is a device pixel and a quarter at 120 DPI: the quarter left inside the border
    is the viewport's, not the window's."""
    painter.save()
    cells = window_cells(painter, option.rect)
    stroke_rect(painter, cells.adjusted(1, 1, -1, -1), viewport.palette().color(viewport.backgroundRole()))
    stroke_rect(painter, cells, FIELD_BORDER)
    painter.restore()


def branch_box(rect):
    return QRect(
        rect.left() + (rect.width() - BRANCH_SIZE) // 2,
        rect.top() + (rect.height() - BRANCH_SIZE) // 2,
        BRANCH_SIZE,
        BRANCH_SIZE,
    )


def branch_face_120(inner):
    """XP's 120-DPI box keeps its 96-DPI bitmap, which shades from its top left to its bottom right."""
    face = QLinearGradient(inner.topLeft(), inner.bottomRight() + QPoint(1, 1))
    face.setStops([(position, QColor(colour)) for position, colour in BRANCH_120_FACE])
    return face


def paint_branch_box(painter, box, opened, radius=2):
    inner = box.adjusted(1, 1, -1, -1)
    if radius == 2:
        fill_rows(painter, inner, blend_rows(*BRANCH_FACE, inner.height()))
    else:
        painter.fillRect(inner, branch_face_120(inner))
    stroke_rounded(painter, box, radius, BRANCH_BORDER)
    painter.fillRect(box.left() + 2, box.center().y(), BRANCH_SIZE - 4, 1, QColor("#000000"))
    if not opened:
        painter.fillRect(box.center().x(), box.top() + 2, 1, BRANCH_SIZE - 4, QColor("#000000"))


def paint_branch_lines(painter, cell, centre, state, first_root):
    """XP's dotted lines: across to an item without a box, down to the next sibling, and up to whatever stands
    above. They are a checker pattern, which keeps the dots of crossing lines on one grid."""
    dots = QBrush(QColor(TREE_LINE), Qt.Dense4Pattern)
    painter.setBrushOrigin(centre + QPoint(1, 0))
    if state & QStyle.State_Item and not state & QStyle.State_Children:
        painter.fillRect(QRect(centre, centre + QPoint(BRANCH_120_REACH, 0)), dots)
    if state & QStyle.State_Sibling:
        painter.fillRect(QRect(centre, QPoint(centre.x(), cell.bottom())), dots)
    if state & (QStyle.State_Item | QStyle.State_Sibling) and not first_root:
        painter.fillRect(QRect(QPoint(centre.x(), cell.top()), centre), dots)


def paint_branch(painter, option):
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, False)
    box, radius = branch_box(option.rect), 2
    if painter.device().devicePixelRatioF() == 1.25:
        cell = window_cells(painter, option.rect)
        centre = cell.topLeft() + QPoint(*BRANCH_120_CENTRE)
        paint_branch_lines(painter, cell, centre, option.state, option.rect.topLeft() == QPoint(0, 0))
        box = QRect(centre.x() - BRANCH_SIZE // 2, centre.y() - BRANCH_SIZE // 2, BRANCH_SIZE, BRANCH_SIZE)
        radius = 1
    if option.state & QStyle.State_Children:
        paint_branch_box(painter, box, bool(option.state & QStyle.State_Open), radius)
    painter.restore()


def paint_focus_rect(painter, option):
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, False)
    painter.setPen(QPen(QColor(FOCUS_COLOUR), 1, Qt.DotLine))
    painter.setBrush(Qt.NoBrush)
    painter.drawRect(option.rect.adjusted(0, 0, -1, -1))
    painter.restore()


PRIMITIVE_PAINTERS = {
    QStyle.PE_PanelButtonTool: paint_tool_button,
    QStyle.PE_PanelTipLabel: paint_tip_label,
    QStyle.PE_PanelMenuBar: paint_menu_bar_area,
    QStyle.PE_PanelStatusBar: paint_status_bar,
    QStyle.PE_FrameStatusBarItem: paint_status_pane_end,
    QStyle.PE_Frame: paint_frame,
    QStyle.PE_IndicatorBranch: paint_branch,
    QStyle.PE_FrameFocusRect: paint_focus_rect,
}
CONTROL_PAINTERS = {
    QStyle.CE_MenuBarItem: paint_menu_bar_item,
    QStyle.CE_MenuBarEmptyArea: paint_menu_bar_area,
    QStyle.CE_SizeGrip: paint_size_grip,
}
