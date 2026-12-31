"""The smaller Windows XP Luna controls of LunaStyle: tool buttons, tool tips, menu bar items, status bars, size
grips, frames, tree branch boxes and focus rectangles.

  tool button   hover: #FEFEFD .. #F4F4EE .. #D7D2C6, 1px #CECEC3; pressed: #DCDAD1 .. #E2E1DA .. #EBEAE5, 1px
                #9D9D92; switched on: white, 1px #7A98AF, creamy at its foot under the pointer; radius 3
                (TOOLBARBUTTONS of luna.msstyles, which is painted itself at 100%)
  tool tip      #FFFFE1 face, 1px #000000
  menu bar      face #ECE9D8; the open or hovered item #316AC5 with white text
  status bar    face #ECE9D8, a 1px #ACA899 line on top
  size grip     three diagonals of 2px #ACA899 dots, each with a white dot below and right
  frame         1px #7F9DB9 (fields, lists, text areas)
  branch box    9x9, border #7898B5 with rounded corners, white .. #D2CCBF face, black + or -
  focus         1px dotted #000000
"""

from functools import partial
from math import ceil, floor

import chicago95lunaoriginals as originals
from chicago95luna import (
    FIELD_BORDER,
    MENU_BAR_HEIGHT,
    device_pixels,
    edge_rows_gradient,
    fill_rows,
    rounded_path,
    stroke_rect,
    stroke_rounded,
    window_cells,
)
from PySide6.QtCore import QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QBrush, QColor, QImage, QLinearGradient, QPainter, QPalette, QPen
from PySide6.QtWidgets import QStyle, QToolButton, QWidget

# The border, and the colours counted from the face's top and bottom edges.
TOOL_FACES = {
    "hover": ("#CECEC3", ("#FEFEFD", "#FDFDFB", "#F9F9F5", "#F6F6F1"), ("#F1F1EA", "#EDECE4", "#E2DFD4", "#D7D2C6")),
    "pressed": ("#9D9D92", ("#DCDAD1", "#E3E1DA", "#E7E6E0", "#E5E4DD"), ("#E0E0D7", "#E1E0D8", "#E6E5DE", "#EBEAE5")),
    "checked": ("#7A98AF", ("#FFFFFF",), ("#FFFFFF",)),
    "checked-hover": ("#7A98AF", ("#FFFFFF", "#FFFFFE"), ("#FEFEFE", "#FBFAF9", "#F0EDE9", "#E4DED8")),
}
TOOL_RADIUS = 3
# How far each part's face reaches past its left and right edge, and the colour laid over it at the seam.
TOOL_SEAMS = {
    "tool-button": (0, 0, None),
    "tool-split-button": (0, 2 * TOOL_RADIUS, (0, 0, 0, 31)),
    "tool-split-arrow": (2 * TOOL_RADIUS, 0, (255, 255, 255, 166)),
}
TIP_FACE, TIP_BORDER = "#FFFFE1", "#000000"
BAR_FACE = "#ECE9D8"
STATUS_TOP_ROWS = ("#959385", "#BFBDB0", "#D7D4C5", "#E8E5D4", "#EEEBD9", "#ECE9D8")
STATUS_BOTTOM_ROWS = (
    "#ECE9D8",
    "#EBE8D6",
    "#EBE8D6",
    "#EBE8D4",
    "#EAE6D3",
    "#E7E4D1",
    "#E3E1CD",
    "#DDDBC7",
    "#D9D6C0",
    "#DFDCCA",
)
# A cool light from the bar's left end: (pixels from the end, opacity), full in the face and faint at its edges.
STATUS_GLOW = ((0, 0.5), (10, 0.41), (23, 0.31), (33, 0.19), (40, 0.125), (50, 0))
STATUS_GLOW_BY_ROW = ((0, 0.3), (2, 0.7), (5, 1), (-8, 1), (-4, 0.4), (0, 0.35))
STATUS_SEPARATOR_SHADE = ("#CBC7B5", "#C7C5B2", "#C4C1AE", "#C9C5B4")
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
BRANCH_SIZE = 9
BRANCH_RADIUS = 0.7
# The centre of a branch's box or elbow in its cell: device pixels at 120 DPI.
BRANCH_CENTRE = (12, 8)
BRANCH_120_CENTRE = (13, 10)
BRANCH_REACH = 8
BRANCH_FACE = (
    (0, "#FCFCFB"),
    (0.15, "#FFFFFF"),
    (0.5, "#EFEEE9"),
    (0.65, "#E7E5DE"),
    (0.85, "#C2B9A8"),
    (1, "#C1B8A8"),
)
BRANCH_SLANT = (1.73, 8.12)  # from the corner of the face to where its shade ends, 12 degrees off the vertical
TREE_LINE = "#ACA899"
FOCUS_COLOUR = "#000000"


def tool_button_state(option):
    state = option.state
    if not state & QStyle.State_Enabled:
        return None
    if state & QStyle.State_Sunken:
        return "pressed"
    hovered = bool(state & QStyle.State_MouseOver)
    if state & QStyle.State_On:
        return "checked-hover" if hovered else "checked"
    return "hover" if hovered else None


def paint_tool_button(painter, option, part="tool-button"):
    state = tool_button_state(option)
    if state is None:
        return
    if originals.applies(painter):
        originals.paint(painter, option.rect, part, originals.TOOL_FRAMES[state])
        return
    border, top, bottom = TOOL_FACES[state]
    # Half a split button is a whole face cut at the seam.
    beyond_left, beyond_right, seam_ink = TOOL_SEAMS[part]
    face = option.rect.adjusted(-beyond_left, 0, beyond_right, 0)
    inside = option.rect.adjusted(0, 1, 0, -1)
    painter.save()
    painter.setClipRect(option.rect, Qt.IntersectClip)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.fillPath(rounded_path(face, TOOL_RADIUS), edge_rows_gradient(inside, top, bottom))
    painter.restore()
    stroke_rounded(painter, face, TOOL_RADIUS, border)
    if seam_ink:
        column = inside.right() if beyond_right else inside.left()
        painter.fillRect(QRect(column, inside.top(), 1, inside.height()), QColor(*seam_ink))
    painter.restore()


def split_tool_part(option, widget):
    """The bitmap for the body of a button that has its menu behind an arrow of its own."""
    split = isinstance(widget, QToolButton) and widget.popupMode() == QToolButton.MenuButtonPopup
    return "tool-split-button" if split and option.rect.width() < widget.width() else "tool-button"


def paint_tip_label(painter, option):
    painter.fillRect(option.rect, QColor(TIP_FACE))
    stroke_rect(painter, option.rect, TIP_BORDER)


def paint_menu_bar_area(painter, option):
    painter.fillRect(option.rect, QColor(BAR_FACE))
    if option.rect.height() > MENU_BAR_HEIGHT:
        painter.fillRect(option.rect.left(), option.rect.bottom(), option.rect.width(), 1, QColor("#FFFFFF"))


def paint_menu_bar_item(painter, option):
    """XP underlines the access key of the selected title only until Alt is pressed."""
    selected = bool(option.state & (QStyle.State_Selected | QStyle.State_Sunken)) and bool(
        option.state & QStyle.State_Enabled
    )
    painter.fillRect(option.rect, option.palette.brush(QPalette.Highlight if selected else QPalette.Window))
    colour = QColor(option.palette.color(QPalette.HighlightedText if selected else QPalette.WindowText))
    if not option.state & QStyle.State_Enabled:
        colour = QColor("#ACA899")
    painter.setPen(colour)
    painter.setFont(option.font)
    flags = Qt.AlignCenter | Qt.TextShowMnemonic | Qt.TextSingleLine
    if not selected:
        flags |= Qt.TextHideMnemonic
    title = option.rect if painter.device().devicePixelRatioF() == 1.25 else option.rect.translated(0, -1)
    painter.drawText(title, flags, option.text)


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
        return paint_status_separator(painter, option)
    bar_width, bar_height = device_extent(painter)
    end = min(floor((option.rect.left() + option.rect.width()) * scale + 0.5), bar_width)
    top = len(STATUS_120_TOP_ROWS)
    painter.save()
    painter.scale(1 / scale, 1 / scale)
    for column, colour in enumerate(STATUS_120_SEPARATOR, start=end - len(STATUS_120_SEPARATOR)):
        painter.fillRect(column, top, 1, bar_height - top - 2, QColor(colour))
    painter.restore()


def status_glow(height, scale):
    """The light at the bar's left end as an image: it fades both along the bar and towards its shaded rows."""
    width = STATUS_GLOW[-1][0]
    image = QImage(ceil(width * scale), ceil(height * scale), QImage.Format_ARGB32_Premultiplied)
    image.setDevicePixelRatio(scale)
    along = [(distance, (242, 245, 248, round(255 * opacity))) for distance, opacity in STATUS_GLOW]
    across = QLinearGradient(0, 0, 0, height)
    for index, (row, share) in enumerate(STATUS_GLOW_BY_ROW):
        from_top = row > 0 or index == 0
        across.setColorAt((row if from_top else height + row) / height, QColor(0, 0, 0, round(255 * share)))
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.fillRect(QRect(0, 0, width, height), fading(0, width, along))
    painter.setCompositionMode(QPainter.CompositionMode_DestinationIn)
    painter.fillRect(QRect(0, 0, width, height), across)
    painter.end()
    return image


def paint_status_bar(painter, option):
    if painter.device().devicePixelRatioF() == 1.25:
        return paint_status_bar_120(painter, option)
    if originals.applies(painter):
        return originals.paint(painter, option.rect, "status-bar")
    bar = option.rect
    painter.fillRect(bar, edge_rows_gradient(bar, STATUS_TOP_ROWS, STATUS_BOTTOM_ROWS))
    painter.drawImage(bar.topLeft(), status_glow(bar.height(), painter.device().devicePixelRatioF()))
    end = bar.right() + 1
    painter.fillRect(QRect(end - 13, bar.top(), 13, bar.height()), fading(end, end - 13, STATUS_120_END_TINT))


def paint_status_separator(painter, option):
    """XP's pane ends in a separator inside the bar's face; panes have no frame."""
    bar = painter.device()
    end = min(option.rect.right() + 1, bar.width())
    if originals.applies(painter):
        # The pane lies two rows inside the bar, and its separator repeats from there down.
        return originals.paint(painter, QRect(end - 3, 2, 3, bar.height() - 2), "status-pane")
    dark, light = end - 2, end - 1
    rows = QRect(dark, 4, 1, bar.height() - 6)
    shade = QLinearGradient(0, rows.top(), 0, rows.bottom() + 1)
    for index, colour in enumerate(STATUS_SEPARATOR_SHADE):
        shade.setColorAt(index / (len(STATUS_SEPARATOR_SHADE) - 1), QColor(colour))
    painter.fillRect(rows, shade)
    painter.fillRect(QRect(light, rows.top(), 1, rows.height()), QColor("#FFFFFF"))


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


def branch_face(inner):
    """XP shades the box from its top left down, leaning a little to the right."""
    start = QPointF(inner.topLeft())
    face = QLinearGradient(start, start + QPointF(*BRANCH_SLANT))
    face.setStops([(position, QColor(colour)) for position, colour in BRANCH_FACE])
    return face


def paint_branch_box(painter, box, opened):
    if originals.applies(painter):
        originals.paint_whole(painter, box.topLeft(), "tree-expander", int(opened))
        return
    inner = box.adjusted(1, 1, -1, -1)
    painter.setBrushOrigin(0, 0)
    painter.fillRect(inner, branch_face(inner))
    stroke_rounded(painter, box, BRANCH_RADIUS, BRANCH_BORDER)
    painter.fillRect(box.left() + 2, box.center().y(), BRANCH_SIZE - 4, 1, QColor("#000000"))
    if not opened:
        painter.fillRect(box.center().x(), box.top() + 2, 1, BRANCH_SIZE - 4, QColor("#000000"))


def paint_branch_lines(painter, cell, centre, state, first_root):
    """XP's dotted lines: across to an item without a box, down to the next sibling, and up to whatever stands
    above. They are a checker pattern, which keeps the dots of crossing lines on one grid."""
    dots = QBrush(QColor(TREE_LINE), Qt.Dense4Pattern)
    painter.setBrushOrigin(centre + QPoint(1, 0))
    if state & QStyle.State_Item and not state & QStyle.State_Children:
        painter.fillRect(QRect(centre, centre + QPoint(BRANCH_REACH, 0)), dots)
    if state & QStyle.State_Sibling:
        painter.fillRect(QRect(centre, QPoint(centre.x(), cell.bottom())), dots)
    if state & (QStyle.State_Item | QStyle.State_Sibling) and not first_root:
        painter.fillRect(QRect(QPoint(centre.x(), cell.top()), centre), dots)


def paint_branch(painter, option):
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, False)
    cell = window_cells(painter, option.rect)
    at_120 = painter.device().devicePixelRatioF() == 1.25
    centre = cell.topLeft() + QPoint(*(BRANCH_120_CENTRE if at_120 else BRANCH_CENTRE))
    paint_branch_lines(painter, cell, centre, option.state, option.rect.topLeft() == QPoint(0, 0))
    if option.state & QStyle.State_Children:
        box = QRect(centre.x() - BRANCH_SIZE // 2, centre.y() - BRANCH_SIZE // 2, BRANCH_SIZE, BRANCH_SIZE)
        if not at_120 and option.rect.left() == 0:
            painter.fillRect(box.left() - 1, centre.y(), 1, 1, QColor(TREE_LINE))
        paint_branch_box(painter, box, bool(option.state & QStyle.State_Open))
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
    QStyle.PE_IndicatorButtonDropDown: partial(paint_tool_button, part="tool-split-arrow"),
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
