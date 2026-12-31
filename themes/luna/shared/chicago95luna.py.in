"""Windows XP Luna controls for the PySide6 tools: LunaStyle on Qt's Fusion base.

Every colour and size was sampled from the 1x originals in tests/references (x, y of the first pixel, 1x):

  push button        xpdisplayprop-1x.png, OK (default) x=158..232 y=422..444, Cancel x=239..313, Apply (disabled)
                     x=321..; halo 1px (rows 422 and 444, columns 158 and 232), border #003C74 on x=159..231
                     y=423..443, 19 face rows
                     (x=260, y=424..442) white .. #F0F0EA then #ECEBE6 #E2DFD6 #D6D0C5; default ring 2px
                     (rows #CEE7FF #BCD4F6 on top, #89ADE4 #6982EE at the bottom, sides #BAD2F5 .. #89ADE4);
                     disabled (x=340): face #F5F4EA, border #C9C7BA, text #A1A192; hover is not in the references
  check box          xpmouse.png x=33..45 y=91..103: border #1C5180, inner diagonal gradient #DCDCD7 .. #FFFFFF
  line edit, combo   xpdisplayprop-1x.png combo x=215..370 y=320..340: frame #7F9DB9, white ring, drop button x=354..368
                     (gradient #C9D8FC .. #B7C9F3, arrow #4D6185), column 17 wide with the ring
  spin box           xptimedate.png x=178..194 y=86..106: the same button, split at y=96
  tabs               xpdisplayprop-1x.png y=36..56: selected rows #E68B2C #FFC83C #FFC73C then #FCFCFE, sides #919B9C;
                     unselected from y=38: top #91A7B4, gradient white .. #F0F0EA, last row #ECEBE6, sides #919B9C;
                     page frame #919B9C, page fill #FCFCFE .. #F4F3EE
  group box          xpdisplayprop-1x.png x=24..380 y=311..372: frame #D0D0BF, title #0046D5
  menu, progress, header   not in the references: the plan's values (white menu, #ACA899 frame, 23px rows)
"""

from functools import cache, lru_cache
from math import ceil, floor
from weakref import WeakKeyDictionary

import chicago95lunaoriginals as originals
import chicago95lunaplates
import chicago95lunatiles
from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QIcon,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QPolygonF,
    QRadialGradient,
    QRegion,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QAbstractItemView,
    QAbstractScrollArea,
    QAbstractSpinBox,
    QApplication,
    QComboBox,
    QDialog,
    QFrame,
    QLabel,
    QLineEdit,
    QListView,
    QProxyStyle,
    QStatusBar,
    QStyle,
    QStyleOptionButton,
    QStyleOptionTab,
    QStyleOptionTabWidgetFrame,
    QStyleOptionViewItem,
    QTabBar,
    QTabWidget,
    QTreeView,
)

BUTTON_BORDER = "#003C74"
BUTTON_BORDER_DISABLED = "#C9C7BA"
BUTTON_PRESSED_TOP = ["#D1CCC1", "#DCD8CF", "#E5E4DD", "#E6E6E0", "#E5E4DE", "#E4E3DC"]
BUTTON_PRESSED_BOTTOM = ["#E0E0D7", "#E0E0D7", "#E2E2DA", "#EAE9E3", "#F2F1EE"]
# How a pressed face darkens into its left edge and lightens into its right one: opacity by pixels from the edge.
BUTTON_PRESSED_SHADE = ("#75603F", (0.105, 0.045, 0.012, 0))
BUTTON_PRESSED_LIGHT = ("#FFFFFF", (0.08, 0.05, 0.02, 0))
BUTTON_FACE_DISABLED = "#F5F4EA"
BUTTON_GRADIENT = [
    "#FFFFFF", "#FEFEFE", "#FCFCFB", "#FAFAF9", "#F8F8F6", "#F6F6F3", "#F6F6F2", "#F5F5F1",
    "#F4F4F0", "#F3F3EF", "#F3F3EE", "#F2F2ED", "#F1F1ED", "#F1F1EC", "#F0F0EB", "#F0F0EA",
]  # fmt: skip
BUTTON_BOTTOM_ROWS = ["#ECEBE6", "#E2DFD6", "#D6D0C5"]
# The rim is translucent: a dark sand on the top and left, white on the right and bottom, so it holds over the
# dialog face (tests/references/themes/winxp/run.png, Cancel at 177..251, 143..165), the tab page
# (xpdisplayprop-1x.png, Apply at 202..290, 381..403) and the Turn Off band (xpshutdowndialog.png, Cancel at
# 243..302, 168..187).
BUTTON_HALO = {
    "top": (147, 132, 101, 33),
    "left": (150, 132, 106, 29),
    "right": (255, 255, 255, 55),
    "bottom": (255, 255, 255, 157),
}
BUTTON_HALO_RADII = {"top left": 2, "top right": 1.5, "bottom left": 1.5, "bottom right": 1.5}
# How the rim turns each corner, along the diagonal through the corner pixel: (pixels past the corner, side,
# share of that side's opacity). The dark sides fade out and the light ones in; they never mix.
BUTTON_HALO_TURNS = {
    "top left": ((-0.5, "top", 1), (0.5, "left", 1)),
    "top right": ((-4, "top", 1), (-2, "top", 0.9), (2.7, "top", 0), (4, "right", 0.8), (5.5, "right", 1)),
    "bottom left": (
        (-4, "left", 1),
        (-2, "left", 0.7),
        (-0.5, "left", 0),
        (2, "bottom", 0.62),
        (3, "bottom", 0.86),
        (5, "bottom", 1),
    ),
    "bottom right": ((-4.5, "right", 1), (0.5, "bottom", 1)),
}
# The face's own bevel: the right edge multiplies the face darker, easing in over three columns and fading
# in under the top corner; the left two columns carry a faint white.
BUTTON_EDGE_SHADE = ["#FFFFFF", "#FEFEFE", "#FAF9F6", "#F3F0EE"]
BUTTON_EDGE_SHADE_ONSET = (1.4, 4)
BUTTON_EDGE_LIGHT = (255, 255, 255, 14)
DEFAULT_RING_TOP = ["#CEE7FF", "#BCD4F6"]
DEFAULT_RING_BOTTOM = ["#89ADE4", "#6982EE"]
DEFAULT_RING_SIDES = ("#BAD2F5", "#89ADE4")
HOVER_RING_LIGHT = ["#FFF0CF", "#FDD889"]
HOVER_RING_DARK = ["#F8B330", "#E59700"]
HOVER_RING_SIDES = ((0, "#FEDF9A"), (0.35, "#FCD27C"), (0.6, "#FBC761"), (0.8, "#F9BA41"), (1, "#F8B232"))
BUTTON_RADIUS = 2.2

FIELD_BORDER = "#7F9DB9"
FIELD_BORDER_DISABLED = "#C9C7BA"
FIELD_DISABLED_FILL = "#ECE9D8"
FIELD_DISABLED_RING = "#F5F4EA"
PLATE_120_WIDTH = 19
PLATE_WIDTH = 15
DROP_ARROW = "#4D6185"
DROP_COLUMN_WIDTH = 17
FIELD_HEIGHT = 21

INDICATOR_SIZE = 13
INDICATOR_BORDER = "#1C5180"
INDICATOR_FILL = [
    "#DCDCD7", "#DEDED9", "#E0E0DB", "#E2E2DE", "#E5E5E2", "#E8E8E5", "#ECECE9", "#EFEFEC", "#F1F1EF",
    "#F3F3F1", "#F5F5F4", "#F7F7F6", "#F9F9F8", "#FBFBFA", "#FDFDFC", "#FEFEFE", "#FFFFFF",
]  # fmt: skip
INDICATOR_FILL_SELECTED = [
    "#E2E2DD", "#E3E3DF", "#E5E5E1", "#E7E7E3", "#EAEAE6", "#ECECE9", "#EFEFEC",
    "#F1F1EF", "#F3F3F1", "#F5F5F3", "#F7F7F6", "#F9F9F8", "#FAFAF9", "#FCFCFB", "#FDFDFD", "#FEFEFE", "#FFFFFF",
]  # fmt: skip
INDICATOR_FILL_PRESSED = [
    "#B0B0A7", "#B3B3AA", "#B7B7AD", "#BCBBB1", "#C1C1B6", "#C7C6BB", "#CDCCC0", "#D2D1C5", "#D7D5C8",
    "#DBDACC", "#DFDDCF", "#E3E1D3", "#E6E5D6", "#EAE8D9", "#EDEBDB", "#EFEDDD", "#F1EFDF",
]  # fmt: skip
INDICATOR_FILL_DISABLED = "#FFFFFF"
# A hovered box is a gold ring, two pixels wide and shaded along the diagonal, round a flat centre.
INDICATOR_GLOW = [
    "#FFF0CF", "#FFEDC6", "#FFE9BA", "#FEE4AC", "#FEDF9C", "#FDD98C", "#FDD684", "#FCD37C", "#FCD074", "#FBCC6B",
    "#FBC863", "#FAC55A", "#FAC254", "#FAC04E", "#F9BD48", "#F9BB43", "#F9B93E", "#F9B73A", "#F8B636", "#F8B433",
    "#F8B330",
]  # fmt: skip
INDICATOR_HOVER_CENTRE = "#E7E7E3"
INDICATOR_HOVER_CENTRE_SELECTED = "#F8F8F7"
# A ticked box is lit from just above its middle while hovered: opacity of white by distance from there.
INDICATOR_HOVER_LIT_FROM = 5.5
INDICATOR_HOVER_LIGHT = ((5.5, 0.3), (6.5, 0))
INDICATOR_BORDER_DISABLED = "#CAC8BB"
INDICATOR_MARK = "#21A121"
INDICATOR_MARK_PRESSED = ("#187416", "#1F941C")
INDICATOR_MARK_DISABLED = "#CAC8BB"
MENU_TICK = [
    ".....##",
    "....###",
    "#..###.",
    "##.##..",
    ".###...",
    "..##...",
    "...#...",
]

MENU_BAR_HEIGHT = 19
MENU_FRAME = "#ACA899"
MENU_ROW_HEIGHT = 21
MENU_SEPARATOR_HEIGHT = 6
MENU_SEPARATOR_MARGIN = 2
MENU_SEPARATOR_SHADOW = "#FFFFFF"
MENU_ARROW = "#000000"
MENU_ICON_COLUMN = 28
MENU_TEXT_DISABLED = "#ACA899"

GROUP_FRAME = "#D0D0BF"
GROUP_TITLE = "#0046D5"
GROUP_RADIUS = 4
GROUP_RADIUS_120 = 3
# The blue bevel of the Start panel's cascading menus. Its sides lighten halfway down, between its first rows and last.
POPUP_FIRST_ROWS = 3
POPUP_OUTER_EDGE = ((0.03, "#3884e2"), (0.42, "#4088e4"))
POPUP_INNER_EDGE = ((0.03, "#83b0ec"), (0.42, "#84b2ed"), (0.47, "#88b5ed"))
POPUP_RIGHT_EDGE = ((0.42, "#347ee2"), (0.47, "#4086e4"))
POPUP_RAMP = ("#2c7ae0", "#2d7ce2", "#307fe5", "#3382e8")
POPUP_BEVEL = "#55a1ff"
GROUP_TITLE_LEFT = 9
GROUP_TITLE_ROOM = (-2, 0, 2, 2)
GROUP_TEXTURE_SHIFT = QPoint(3, 0)  # XP starts the page's texture anew behind the title of a group
GROUP_TITLE_LEFT_120 = 7
GROUP_CHECK_GAP = 4

TAB_BORDER = "#919B9C"
TAB_TOP_BORDER = "#91A7B4"
TAB_SELECTED_TOP = ["#E68B2C", "#FFC83C", "#FFC73C"]
TAB_SELECTED_FILL = "#FCFCFE"
TAB_GRADIENT = [
    "#FFFFFF", "#FEFEFE", "#FCFCFB", "#FAFAF9", "#F8F8F6", "#F6F6F3", "#F6F6F2", "#F5F5F1",
    "#F4F4F0", "#F3F3EF", "#F3F3EE", "#F2F2ED", "#F1F1ED", "#F1F1EC", "#F0F0EB", "#F0F0EA",
]  # fmt: skip
TAB_BOTTOM_ROW = "#ECEBE6"
TAB_HEIGHT = 21
TAB_RAISE = 2
TAB_120_HEIGHT = 20
TAB_120_STRIP_ROWS = 23
TAB_SPREAD = 2
TAB_END_ROOM = 2
SHEET_TAB_LAST_ROOM = 5  # a property sheet ends its row three columns past its last tab's own width
TAB_BASE_OVERLAP = 1
METRICS_120 = {
    QStyle.PM_TabBarTabHSpace: 9,
    QStyle.PM_TabBarTabVSpace: 6,
    QStyle.PM_TreeViewIndentation: 15,
    QStyle.PM_ToolBarFrameWidth: 0,
    QStyle.PM_ToolBarItemMargin: 0,
    QStyle.PM_MenuBarItemSpacing: 6,
}
TREE_120_ROW_HEIGHT = 15
TREE_ROW_HEIGHT = 16
TREE_INDENT = 19
REPORT_CELL_INSET = 3
# With its one-pixel frame, this starts a text area's text three pixels in, as XP's edit control does.
TEXT_AREA_MARGIN = 2
# A Luna toolbar button fills its bar, so its caption row starts two device rows further down it than a classic one.
TOOL_120_CAPTION_TOP = 19
TOOL_CAPTION_GAP = 3
# Three device pixels at 120 DPI between a tree item's cell and its text; three before the whole tree at 96 DPI.
TREE_TEXT_GAP = 3
TAB_PAGE_FILL = ("#FCFCFE", "#F4F3EE")
# Where the page's fill leaves its top colour and where it reaches its bottom one.
TAB_PAGE_SHADOW = ("#D0CEBF", "#E3E0D0")
TAB_PAGE_FADE = (0.08, 0.57)
TAB_PAGE_ROWS_96 = ((0, "#FCFCFE"), (83, "#FAFAFA"), (180, "#F7F6F4"), (240, "#F4F4EF"), (300, "#F3F2ED"))
TAB_PAGE_EDGE = "#FCFCFE"
TAB_LIP = "#F1EFDF"
TAB_RADIUS = 2.5
TAB_EDGE_SHADE = ("#866850", (0.1, 0.048, 0.01, 0))
NORTH_TAB_SHAPES = (QTabBar.RoundedNorth, QTabBar.TriangularNorth)

PROGRESS_THICKNESS = 17

HEADER_FACE = "#EBEADB"
HEADER_BLANK_FACE = "#EEEAD8"
# The hot and pressed sections of the theme's ListViewHeader bitmap: orange rows under a paler face, and a sunken
# face in a dark line, shaded over two pixels from the top and the left.
HEADER_FACE_HOVER = "#FAF8F3"
HEADER_HOVER_ROWS = ["#FAAB00", "#FCC247", "#FAB218"]
HEADER_FACE_PRESSED = "#DEDFD8"
HEADER_PRESSED_LINE = "#A5A597"
HEADER_PRESSED_SHADES = ("#C1C2B8", "#D0D1C9")
HEADER_HEIGHT = 24
HEADER_120_HEIGHT = 20
HEADER_BOTTOM_ROWS = ["#E2DECD", "#D6D2C2", "#CBC7B8"]
HEADER_SEPARATOR = ("#C7C5B2", "#FFFFFF")
HEADER_120_LABEL_SHIFT = (8, 1)
HEADER_LABEL_SHIFT = (7, -1)

DISABLED_TEXT = "#A1A192"
BUTTON_SHADOW = "#ACA899"


def luna_palette():
    palette = QPalette()
    roles = {
        QPalette.Window: "#ECE9D8",
        QPalette.Button: "#ECE9D8",
        QPalette.WindowText: "#000000",
        QPalette.ButtonText: "#000000",
        QPalette.Text: "#000000",
        QPalette.BrightText: "#FFFFFF",
        QPalette.Base: "#FFFFFF",
        QPalette.AlternateBase: "#F5F4EA",
        QPalette.Highlight: "#316AC5",
        QPalette.HighlightedText: "#FFFFFF",
        QPalette.Light: "#FFFFFF",
        QPalette.Midlight: "#F1EFE2",
        QPalette.Mid: FIELD_BORDER,
        QPalette.Dark: BUTTON_SHADOW,
        QPalette.Shadow: "#000000",
        QPalette.ToolTipBase: "#FFFFE1",
        QPalette.ToolTipText: "#000000",
        QPalette.Link: "#0000FF",
        QPalette.LinkVisited: "#800080",
    }
    for role, colour in roles.items():
        palette.setColor(role, QColor(colour))
    for role in (QPalette.WindowText, QPalette.ButtonText):
        palette.setColor(QPalette.Disabled, role, QColor(DISABLED_TEXT))
    palette.setColor(QPalette.Disabled, QPalette.Text, QColor(BUTTON_SHADOW))
    palette.setColor(QPalette.Disabled, QPalette.Base, QColor(FIELD_DISABLED_FILL))
    return palette


def ui_font_family():
    return "Tahoma"


def luna_font():
    font = QFont(ui_font_family())
    font.setPixelSize(11)
    font.setStyleStrategy(QFont.PreferAntialias)
    return font


def gradient_rows(colours, count):
    last = max(count - 1, 1)
    return [colours[round(index * (len(colours) - 1) / last)] for index in range(count)]


def rows_up_from(colours, count):
    """The colours spread over count rows, counted from the bottom: the mirror of gradient_rows."""
    return gradient_rows(colours[::-1], count)[::-1]


def blend_rows(start, end, count):
    first, last = QColor(start), QColor(end)
    steps = max(count - 1, 1)
    return [
        QColor(
            *(round(a + (b - a) * index / steps) for a, b in zip(first.getRgb()[:3], last.getRgb()[:3], strict=True))
        ).name()
        for index in range(count)
    ]


def fill_rows(painter, rect, colours):
    for index, colour in enumerate(colours):
        painter.fillRect(rect.left(), rect.top() + index, rect.width(), 1, QColor(colour))


def fill_columns(painter, rect, colours):
    for index, colour in enumerate(colours):
        painter.fillRect(rect.left() + index, rect.top(), 1, rect.height(), QColor(colour))


def edge_rows_gradient(rect, top_colours, bottom_colours):
    """A continuous gradient whose colours keep their distance from the top and bottom edge at every height."""
    gradient = QLinearGradient(0, rect.top(), 0, rect.top() + rect.height())
    rows = [index + 0.5 for index in range(len(top_colours))]
    rows += [rect.height() - len(bottom_colours) + index + 0.5 for index in range(len(bottom_colours))]
    for row, colour in zip(rows, [*top_colours, *bottom_colours], strict=True):
        gradient.setColorAt(min(max(row / rect.height(), 0), 1), QColor(colour))
    return gradient


def paint_edge_fade(painter, rect, ink, opacities, from_right=False):
    """Ink fading out from the left or right edge of a rect, one opacity a pixel."""
    reach = len(opacities)
    start, end = (rect.right() + 1, rect.right() + 1 - reach) if from_right else (rect.left(), rect.left() + reach)
    fade = QLinearGradient(start, 0, end, 0)
    for index, opacity in enumerate(opacities):
        colour = QColor(ink)
        colour.setAlphaF(opacity)
        fade.setColorAt((index + 0.5) / reach, colour)
    painter.fillRect(QRect(min(start, end), rect.top(), reach, rect.height()), fade)


def stroke_rect(painter, rect, colour):
    painter.fillRect(rect.left(), rect.top(), rect.width(), 1, QColor(colour))
    painter.fillRect(rect.left(), rect.bottom(), rect.width(), 1, QColor(colour))
    painter.fillRect(rect.left(), rect.top(), 1, rect.height(), QColor(colour))
    painter.fillRect(rect.right(), rect.top(), 1, rect.height(), QColor(colour))


def rounded_path(rect, radius, line=1):
    path = QPainterPath()
    half = line / 2
    path.addRoundedRect(QRectF(rect).adjusted(half, half, -half, -half), radius, radius)
    return path


def stroke_rounded(painter, rect, radius, colour, line=1):
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(colour), line))
    painter.setBrush(Qt.NoBrush)
    painter.drawPath(rounded_path(rect, radius, line))
    painter.restore()


def device_pixels(painter, rect):
    """The rect in the device's own pixels, with the painter turned to draw in them: 1 logical pixel lines
    would otherwise land on one or two device rows by turns at fractional scales."""
    scale = painter.device().devicePixelRatioF()
    painter.scale(1 / scale, 1 / scale)
    scaled = [round(value * scale) for value in (rect.left(), rect.top(), rect.width(), rect.height())]
    return QRect(*scaled), scale


def pixel_cell(painter):
    """A pixel-art cell in device pixels: 1 at 1x, 2 at 1.5x and 2x. Cells of one and two pixels by turns, which
    plain scaling gives at 1.5x, break the arrows' straight edges."""
    return max(1, round(painter.device().devicePixelRatioF()))


def paint_pixels(painter, left, top, rows, colour):
    """The pattern with its top-left cell at the logical point, drawn in whole device-pixel cells."""
    scale = painter.device().devicePixelRatioF()
    paint_cells(painter, round(left * scale), round(top * scale), rows, colour)


def paint_centred_pixels(painter, rect, rows, colour):
    scale, cell = painter.device().devicePixelRatioF(), pixel_cell(painter)
    device = QRect(*(round(value * scale) for value in (rect.left(), rect.top(), rect.width(), rect.height())))
    left = device.left() + (device.width() - len(rows[0]) * cell) // 2
    top = device.top() + (device.height() - len(rows) * cell) // 2
    paint_cells(painter, left, top, rows, colour)


def paint_cells(painter, device_left, device_top, rows, colour):
    scale, cell = painter.device().devicePixelRatioF(), pixel_cell(painter)
    painter.save()
    painter.scale(1 / scale, 1 / scale)
    for y, row in enumerate(rows):
        for x, mark in enumerate(row):
            if mark == "#":
                painter.fillRect(device_left + x * cell, device_top + y * cell, cell, cell, QColor(colour))
    painter.restore()


def button_state(option):
    features = getattr(option, "features", QStyleOptionButton.ButtonFeature.None_)
    candidates = [
        ("disabled", not option.state & QStyle.State_Enabled),
        ("pressed", bool(option.state & (QStyle.State_Sunken | QStyle.State_On))),
        ("hover", bool(option.state & QStyle.State_MouseOver)),
        ("default", bool(features & QStyleOptionButton.DefaultButton)),
    ]
    return next((name for name, active in candidates if active), "normal")


def paint_ring(painter, rect, colours):
    for depth, colour in enumerate(colours):
        stroke_rect(painter, rect.adjusted(depth, depth, -depth, -depth), colour)


def paint_button_gradient(painter, face, ring):
    bottom = gradient_rows(BUTTON_BOTTOM_ROWS, round(len(BUTTON_BOTTOM_ROWS) * ring / 2))
    rows = gradient_rows(BUTTON_GRADIENT, face.height() - len(bottom)) + bottom
    fill_rows(painter, face, rows)
    painter.fillRect(
        QRect(face.left(), face.top() + ring, ring, face.height() - ring - len(bottom)), QColor(*BUTTON_EDGE_LIGHT)
    )
    shaded = QRect(face.right() - len(bottom) + 1, face.top(), len(bottom), face.height())
    shade = QLinearGradient(shaded.left() - 0.5, 0, shaded.right() + 0.5, 0)
    for index, colour in enumerate(BUTTON_EDGE_SHADE):
        shade.setColorAt(index / (len(BUTTON_EDGE_SHADE) - 1), QColor(colour))
    onset = QLinearGradient(*(point for row in BUTTON_EDGE_SHADE_ONSET for point in (0, face.top() + row * ring / 2)))
    onset.setColorAt(0, QColor(255, 255, 255))
    onset.setColorAt(1, QColor(255, 255, 255, 0))
    painter.fillRect(shaded, shade)
    painter.fillRect(shaded, onset)
    painter.save()
    painter.setCompositionMode(QPainter.CompositionMode_Multiply)
    fill_rows(painter, shaded, rows)
    painter.restore()


def paint_default_ring(painter, face, ring):
    paint_button_gradient(painter, face, ring)
    fill_rows(painter, face, gradient_rows(DEFAULT_RING_TOP, ring))
    fill_rows(
        painter,
        QRect(face.left(), face.bottom() - ring + 1, face.width(), ring),
        rows_up_from(DEFAULT_RING_BOTTOM, ring),
    )
    sides = blend_rows(*DEFAULT_RING_SIDES, face.height() - 2 * ring)
    for edge in (face.left(), face.right() - ring + 1):
        fill_rows(painter, QRect(edge, face.top() + ring, ring, len(sides)), sides)


def paint_hover_ring(painter, face, ring):
    paint_button_gradient(painter, face, ring)
    sides = QLinearGradient(0, face.top(), 0, face.bottom() + 1)
    for position, colour in HOVER_RING_SIDES:
        sides.setColorAt(position, QColor(colour))
    painter.fillRect(QRect(face.left(), face.top(), ring, face.height()), sides)
    painter.fillRect(QRect(face.right() - ring + 1, face.top(), ring, face.height()), sides)
    fill_rows(painter, QRect(face.left(), face.top(), face.width(), ring), gradient_rows(HOVER_RING_LIGHT, ring))
    lower = QRect(face.left(), face.bottom() - ring + 1, face.width(), ring)
    fill_rows(painter, lower, gradient_rows(HOVER_RING_DARK, ring))


def paint_pressed_face(painter, face, ring):
    painter.fillRect(face, edge_rows_gradient(face, BUTTON_PRESSED_TOP, BUTTON_PRESSED_BOTTOM))
    paint_edge_fade(painter, face, *BUTTON_PRESSED_SHADE)
    paint_edge_fade(painter, face, *BUTTON_PRESSED_LIGHT, from_right=True)


BUTTON_FACES = {
    "normal": paint_button_gradient,
    "default": paint_default_ring,
    "hover": paint_hover_ring,
    "pressed": paint_pressed_face,
    "disabled": lambda painter, face, ring: painter.fillRect(face, QColor(BUTTON_FACE_DISABLED)),
}


def paint_button_halo(painter, rect, line):
    """The soft rim under the button, lit from the top left: one translucent colour a side, turning into the
    next round each corner."""
    half = line / 2
    left, top, right, bottom = rect.left(), rect.top(), rect.right() + 1, rect.bottom() + 1
    across, down = rect.width() // 2, rect.height() // 2
    wide, high = rect.width() - across, rect.height() - down
    corners = {
        "top left": (QPointF(left + half, top + half), QRect(left, top, across, down), -1),
        "top right": (QPointF(right - half, top + half), QRect(left + across, top, wide, down), 1),
        "bottom left": (QPointF(left + half, bottom - half), QRect(left, top + down, across, high), 1),
        "bottom right": (QPointF(right - half, bottom - half), QRect(left + across, top + down, wide, high), -1),
    }
    for name, (middle, quarter, sideways) in corners.items():
        stops = BUTTON_HALO_TURNS[name]
        first, last = stops[0][0], stops[-1][0]
        turn = QLinearGradient(
            middle + QPointF(sideways * first, first) * half, middle + QPointF(sideways * last, last) * half
        )
        for past, side, share in stops:
            red, green, blue, alpha = BUTTON_HALO[side]
            turn.setColorAt((past - first) / (last - first), QColor(red, green, blue, round(alpha * share)))
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setClipRect(quarter, Qt.IntersectClip)
        painter.fillPath(rounded_path(rect, BUTTON_HALO_RADII[name] * line, 0), turn)
        painter.restore()


@lru_cache(maxsize=128)
def button_120_renderer(width, height, state):
    from chicago95lunamarks import button_120_svg

    return QSvgRenderer(button_120_svg(width, height, state, device_bevel=True).encode())


def paint_push_button(painter, option, widget=None):
    state = button_state(option)
    if originals.applies(painter):
        surface = originals.WINDOW if widget is None else page_colour(widget)
        originals.paint(painter, option.rect, "button", originals.BUTTON_FRAMES[state], surface)
        return
    if 1.23 <= painter.device().devicePixelRatioF() <= 1.27:
        from chicago95ui import begin_device_pixel_paint

        rect = begin_device_pixel_paint(painter, option.rect)
        if rect.width() > 10 and rect.height() > 10:
            button_120_renderer(rect.width(), rect.height(), state).render(painter, QRectF(rect))
            painter.restore()
            return
        painter.restore()
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, False)
    rect, scale = device_pixels(painter, option.rect)
    line, ring, radius = max(1, int(scale)), round(2 * scale), BUTTON_RADIUS * scale
    body = rect.adjusted(line, line, -line, -line)
    if state != "disabled":
        paint_button_halo(painter, rect, line)
    painter.save()
    painter.setClipPath(rounded_path(body, radius, line), Qt.IntersectClip)
    BUTTON_FACES[state](painter, body.adjusted(line, line, -line, -line), ring)
    painter.restore()
    border = BUTTON_BORDER_DISABLED if state == "disabled" else BUTTON_BORDER
    # The antialiased stroke otherwise leaves a trace of the border on the rim beside it at some widths.
    painter.setClipRect(body, Qt.IntersectClip)
    stroke_rounded(painter, body, radius, border, line)
    painter.restore()


def paint_field_frame(painter, rect):
    """XP keeps the blue border of a disabled edit control; only a disabled combo box turns grey."""
    painter.save()
    stroke_rect(painter, window_cells(painter, rect), FIELD_BORDER)
    painter.restore()


def paint_line_edit_panel(painter, option):
    editable = bool(option.state & QStyle.State_Enabled) and not option.state & QStyle.State_ReadOnly
    painter.fillRect(option.rect, option.palette.brush(QPalette.Base if editable else QPalette.Window))
    if getattr(option, "lineWidth", 1) > 0:
        paint_field_frame(painter, option.rect)


def field_font_families(families, scale):
    """XP links Tahoma into a field for glyphs its font lacks: the password bullet is one."""
    from chicago95ui import XP_FIELD_LINKED_FAMILIES

    return [*families, XP_FIELD_LINKED_FAMILIES["120" if scale == 1.25 else "96"]]


def field_text_rect(rect, scale, editor):
    """XP's edit control starts its text at the top of the field, whatever its height, where Qt centres it. A combo
    box fits its editor to the font, which leaves the text in the middle."""
    owner = editor.parentWidget()
    if isinstance(owner, QComboBox):
        return rect
    if scale == 1.25:
        return rect.translated(0, -3)
    if isinstance(owner, QAbstractSpinBox):
        return rect.translated(0, 1 - max(rect.height() - editor.fontMetrics().height(), 0) // 2)
    masked = editor.echoMode() in (QLineEdit.Password, QLineEdit.PasswordEchoOnEdit)
    return rect.translated(0, -3 if masked else -2)


def indicator_box(rect):
    left = rect.left() + (rect.width() - INDICATOR_SIZE) // 2
    top = rect.top() + (rect.height() - INDICATOR_SIZE) // 2
    return QRect(left, top, INDICATOR_SIZE, INDICATOR_SIZE)


def indicator_colours(option):
    enabled = bool(option.state & QStyle.State_Enabled)
    return (
        INDICATOR_BORDER if enabled else INDICATOR_BORDER_DISABLED,
        INDICATOR_MARK if enabled else INDICATOR_MARK_DISABLED,
    )


def indicator_mark_brush(option, box):
    """The mark's green, which a pressed box darkens and shades along its diagonal."""
    if indicator_state(option) != "pressed":
        return QBrush(QColor(indicator_colours(option)[1]))
    well = QRectF(box).adjusted(3, 3, -3, -3)
    shade = QLinearGradient(well.topLeft(), well.bottomRight())
    for at, colour in enumerate(INDICATOR_MARK_PRESSED):
        shade.setColorAt(at, QColor(colour))
    return QBrush(shade)


def paint_indicator_gradient(painter, inner, shades, start=2):
    for y in range(inner.height()):
        for x in range(inner.width()):
            shade = shades[min(max(x + y - start, 0), len(shades) - 1)]
            painter.fillRect(inner.left() + x, inner.top() + y, 1, 1, QColor(shade))


def paint_indicator_glow(painter, inner, selected, ticked):
    paint_indicator_gradient(painter, inner, INDICATOR_GLOW, start=0)
    if ticked:
        reach = INDICATOR_HOVER_LIGHT[-1][0]
        lit_from = QPointF(inner.topLeft()) + QPointF(1, 1) * (INDICATOR_HOVER_LIT_FROM - 1)
        light = QRadialGradient(lit_from, reach)
        for radius, opacity in INDICATOR_HOVER_LIGHT:
            light.setColorAt(radius / reach, QColor.fromRgbF(1, 1, 1, opacity))
        painter.fillRect(inner, light)
    centre = INDICATOR_HOVER_CENTRE_SELECTED if selected else INDICATOR_HOVER_CENTRE
    painter.fillRect(inner.adjusted(2, 2, -2, -2), QColor(centre))


def indicator_state(option):
    candidates = [
        ("disabled", not option.state & QStyle.State_Enabled),
        ("pressed", bool(option.state & QStyle.State_Sunken)),
        ("hover", bool(option.state & QStyle.State_MouseOver)),
    ]
    return next((name for name, active in candidates if active), "normal")


INDICATOR_FILLERS = {
    "disabled": lambda painter, inner: painter.fillRect(inner, QColor(INDICATOR_FILL_DISABLED)),
    "pressed": lambda painter, inner: paint_indicator_gradient(painter, inner, INDICATOR_FILL_PRESSED),
    "normal": lambda painter, inner: paint_indicator_gradient(painter, inner, INDICATOR_FILL),
}


def paint_indicator_fill(painter, box, option):
    state, inner = indicator_state(option), box.adjusted(1, 1, -1, -1)
    selected = bool(option.state & (QStyle.State_On | QStyle.State_NoChange))
    if state == "hover":
        paint_indicator_glow(painter, inner, selected, bool(option.state & QStyle.State_On))
        return
    if state == "normal" and selected:
        paint_indicator_gradient(painter, inner, INDICATOR_FILL_SELECTED)
        return
    INDICATOR_FILLERS[state](painter, inner)


def paint_original_indicator(painter, option, name, selection):
    index = originals.SELECTIONS[selection] + originals.STATE_FRAMES[indicator_state(option)]
    originals.paint_whole(painter, indicator_box(option.rect).topLeft(), name, index)


@lru_cache(maxsize=12)
def checkbox_120_image(state, selection):
    from chicago95lunamarks import CHECKBOX_120_TICK, checkbox_120_svg

    image = QImage(16, 16, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    QSvgRenderer(checkbox_120_svg(state, selection, include_mark=False).encode()).render(painter)
    if selection == "on":
        painter.setRenderHint(QPainter.Antialiasing, False)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(INDICATOR_MARK_DISABLED if state == "disabled" else INDICATOR_MARK))
        painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in CHECKBOX_120_TICK]))
    painter.end()
    return image


def indicator_120_cells(painter, option):
    """The 16 device pixels of a 120-DPI indicator, at the leading edge of its box and a row under its middle."""
    transform = painter.deviceTransform()
    bounds = transform.mapRect(QRectF(option.rect))
    left = floor(bounds.right() + 0.5) - 16 if option.direction == Qt.RightToLeft else floor(bounds.left() + 0.5)
    top = floor(bounds.center().y() - 8 + 1 + bool(getattr(option, "text", "")))
    return transform.inverted()[0].mapRect(QRectF(left, top, 16, 16))


def paint_check_box(painter, option):
    selection = "mixed" if option.state & QStyle.State_NoChange else "on" if option.state & QStyle.State_On else "off"
    if originals.applies(painter):
        paint_original_indicator(painter, option, "check", selection)
        return
    if abs(painter.device().devicePixelRatioF() - 1.25) < 0.001:
        image = checkbox_120_image(indicator_state(option), selection)
        painter.drawImage(indicator_120_cells(painter, option), image)
        return
    box = indicator_box(option.rect)
    border = indicator_colours(option)[0]
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, False)
    paint_indicator_fill(painter, box, option)
    stroke_rect(painter, box, border)
    if option.state & QStyle.State_NoChange:
        from chicago95lunamarks import MIXED_OPACITY

        painter.setOpacity(MIXED_OPACITY if indicator_state(option) == "normal" else 1)
        painter.fillRect(box.adjusted(3, 3, -3, -3), indicator_mark_brush(option, box))
    elif option.state & QStyle.State_On:
        from chicago95lunamarks import native_size, tick_arms

        scale = painter.device().devicePixelRatioF()
        source = native_size(scale)
        painter.translate(box.left(), box.top())
        side = round(box.width() * scale) / (source * scale)
        painter.scale(side, side)
        painter.setRenderHint(QPainter.Antialiasing, scale > 1)
        painter.setPen(Qt.NoPen)
        painter.setBrush(indicator_mark_brush(option, QRect(0, 0, source, source)))
        for arm in tick_arms(source):
            painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in arm]))
    painter.restore()


@lru_cache(maxsize=30)
def radio_renderer(size, state, checked):
    """The layers of a radio button. XP has its own, larger pictures from 185 DPI, with plain edges."""
    from chicago95lunamarks import SOFT_RADIOS, radio_face_svg, radio_mark_svg, soft_radio_face_svg, soft_radio_mark_svg

    face = "checked" if checked and state == "normal" else state
    if size in SOFT_RADIOS:
        # QtSvg spreads the feathered edge of the 16-pixel mark a row too far down.
        layers = [soft_radio_face_svg(face, size), soft_radio_mark_svg(state, size, 4.5 if size == 16 else None)]
    else:
        layers = [radio_face_svg(size, face, size), radio_mark_svg(size, state)]
    return [QSvgRenderer(layer.encode()) for layer in layers[: 1 + checked]]


def paint_radio_button(painter, option):
    from chicago95lunamarks import native_size

    if originals.applies(painter):
        paint_original_indicator(painter, option, "radio", "on" if option.state & QStyle.State_On else "off")
        return
    scale = painter.device().devicePixelRatioF()
    if abs(scale - 1.25) < 0.001:
        box = indicator_120_cells(painter, option)
    else:
        box = QRectF(indicator_box(option.rect))
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    for layer in radio_renderer(native_size(scale), indicator_state(option), bool(option.state & QStyle.State_On)):
        layer.render(painter, box)
    painter.restore()


def paint_menu_panel(painter, option):
    painter.fillRect(option.rect, option.palette.brush(QPalette.Base))
    stroke_rect(painter, option.rect, MENU_FRAME)


def paint_menu_frame(painter, option):
    stroke_rect(painter, option.rect, MENU_FRAME)


def paint_start_menu_popup(painter, rect):
    """The Start panel's cascading menus have a blue bevel around a white face."""
    rect = QRectF(rect)
    pixel = 1 / painter.device().devicePixelRatioF()
    left_bevel = 6 if pixel == 1 else 4.8
    painter.fillRect(rect, Qt.white)
    x, y, height = rect.x(), rect.y(), rect.height()

    def paint_edge(left, stops):
        edge = QLinearGradient(x, y + POPUP_FIRST_ROWS * pixel, x, rect.bottom() - pixel)
        edge.setStops([(place, QColor(colour)) for place, colour in stops])
        painter.fillRect(QRectF(left, y, pixel, height), edge)

    paint_edge(x, POPUP_OUTER_EDGE)
    paint_edge(x + pixel, POPUP_INNER_EDGE)
    paint_edge(rect.right() - pixel, POPUP_RIGHT_EDGE)
    ramp = QLinearGradient(x + 2.5 * pixel, y, x + left_bevel - pixel / 2, y)
    ramp.setStops([(step / (len(POPUP_RAMP) - 1), QColor(colour)) for step, colour in enumerate(POPUP_RAMP)])
    painter.fillRect(QRectF(x + 2 * pixel, y, left_bevel - 2 * pixel, height), ramp)
    painter.fillRect(QRectF(x, y, rect.width(), pixel), QColor(POPUP_BEVEL))
    painter.fillRect(QRectF(x, rect.bottom() - pixel, rect.width(), pixel), QColor(POPUP_BEVEL))


def paint_menu_separator(painter, option):
    painter.fillRect(option.rect, option.palette.brush(QPalette.Base))
    left = option.rect.left() + MENU_ICON_COLUMN
    width = option.rect.width() - MENU_ICON_COLUMN - MENU_SEPARATOR_MARGIN
    line_top = option.rect.top() + MENU_SEPARATOR_MARGIN
    painter.fillRect(left, line_top, width, 1, QColor(MENU_FRAME))
    painter.fillRect(left, line_top + 1, width, 1, QColor(MENU_SEPARATOR_SHADOW))


def menu_text_colour(option):
    enabled = bool(option.state & QStyle.State_Enabled)
    selected = bool(option.state & QStyle.State_Selected) and enabled
    colours = {
        (True, True): option.palette.color(QPalette.HighlightedText),
        (True, False): option.palette.color(QPalette.Text),
        (False, True): QColor(MENU_TEXT_DISABLED),
        (False, False): QColor(MENU_TEXT_DISABLED),
    }
    return colours[(enabled, selected)]


def paint_menu_arrow(painter, rect, colour):
    middle = rect.center().y()
    right = rect.right() - 8
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, False)
    painter.setPen(Qt.NoPen)
    painter.setBrush(colour)
    painter.drawPolygon(
        QPolygonF([QPointF(right - 4, middle - 3), QPointF(right, middle + 0.5), QPointF(right - 4, middle + 4)])
    )
    painter.restore()


def paint_menu_icon(painter, option, colour):
    column = QRect(option.rect.left(), option.rect.top(), MENU_ICON_COLUMN, option.rect.height())
    if not option.icon.isNull():
        mode = QIcon.Normal if option.state & QStyle.State_Enabled else QIcon.Disabled
        # A 16 pixel logical box, centred: the icon picks the picture for the screen's own resolution
        # (a pixmap's height is in device pixels, so centring on it put the icon high at 1.5x).
        scale = painter.device().devicePixelRatioF()
        top = round((column.top() + (column.height() - 16) / 2) * scale) / scale  # on a whole device pixel: sharp
        painter.save()
        painter.translate(QPointF(column.left() + 4, top))
        option.icon.paint(painter, QRect(0, 0, 16, 16), Qt.AlignCenter, mode)
        painter.restore()
        return
    if option.checked:
        paint_centred_pixels(painter, column, MENU_TICK, colour.name())


def paint_menu_texts(painter, option, colour):
    label, _, shortcut = option.text.partition("\t")
    flags = Qt.AlignVCenter | Qt.TextSingleLine | Qt.TextShowMnemonic | Qt.TextDontClip
    painter.setFont(option.font)
    painter.setPen(colour)
    text_rect = option.rect.adjusted(MENU_ICON_COLUMN + 2, 0, -18, 0)
    painter.drawText(text_rect, flags | Qt.AlignLeft, label)
    painter.drawText(text_rect, flags | Qt.AlignRight, shortcut)


def paint_menu_row(painter, option, start_menu=False):
    selected = bool(option.state & QStyle.State_Selected) and bool(option.state & QStyle.State_Enabled)
    background = Qt.white if start_menu else option.palette.base()
    painter.fillRect(option.rect, option.palette.highlight() if selected else background)
    colour = menu_text_colour(option)
    paint_menu_icon(painter, option, colour)
    paint_menu_texts(painter, option, colour)
    if option.menuItemType == option.MenuItemType.SubMenu:
        selected_arrow = {True: colour, False: QColor(MENU_ARROW)}
        paint_menu_arrow(
            painter, option.rect, selected_arrow[colour == option.palette.color(QPalette.HighlightedText) and selected]
        )


def paint_menu_item(painter, option, start_menu=False):
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, False)
    if option.menuItemType == option.MenuItemType.Separator:
        paint_menu_separator(painter, option)
    else:
        paint_menu_row(painter, option, start_menu)
    painter.restore()


def paint_group_frame(painter, rect):
    if originals.applies(painter):
        originals.paint(painter, rect, "group")
        return
    painter.save()
    radius = GROUP_RADIUS_120 if painter.device().devicePixelRatioF() == 1.25 else GROUP_RADIUS
    stroke_rounded(painter, window_cells(painter, rect), radius, GROUP_FRAME)
    painter.restore()


def group_box_rects(rect, title, indicator, title_left=GROUP_TITLE_LEFT):
    """XP runs the frame of a group box through the middle of its title, which stands in behind its check
    box."""
    height = max(title.height(), indicator)
    lead = rect.left() + title_left
    label_lead = lead + (indicator + GROUP_CHECK_GAP if indicator else 0)
    return {
        QStyle.SC_GroupBoxFrame: rect.adjusted(0, height // 2, 0, 0),
        QStyle.SC_GroupBoxCheckBox: QRect(lead, rect.top() + (height - indicator) // 2, indicator, indicator),
        QStyle.SC_GroupBoxLabel: QRect(label_lead, rect.top(), title.width(), height),
    }


def paint_group_label(painter, option, label_rect, mnemonic_flags):
    """XP keeps the title blue when the box is disabled."""
    painter.setPen(QColor(GROUP_TITLE))
    painter.drawText(label_rect, Qt.AlignLeft | Qt.AlignVCenter | mnemonic_flags | Qt.TextSingleLine, option.text)


def layout_scale(widget):
    """A widget is measured before Wayland configures its window, when it still reports the scale of 1."""
    from chicago95ui import window_scale

    return window_scale(widget)


def metric_at(metric, scale):
    """XP's 120-DPI tab is 24 device rows high and narrower than a scaled 96-DPI one, and its tree indents by 19
    device pixels. Its toolbar keeps its buttons against its edges; Fusion's own margins stay at other scales."""
    return (METRICS_120 if scale == 1.25 else PIXEL_METRICS).get(metric)


def tool_button_size(base, has_caption):
    """A Win32 toolbar pads a captioned button four pixels less than Fusion does."""
    return QSize(base.width() - 4, base.height()) if has_caption else base


def menu_title_size(base, scale):
    """XP leaves 13 pixels around a menu bar title's text, and none between titles."""
    return base if scale == 1.25 else QSize(base.width() + 4, max(base.height(), MENU_BAR_HEIGHT))


def menu_bar_size(base, scale):
    return QSize(base.width(), base.height() + (scale != 1.25))


def captioned(option, widget):
    from chicago95ui import captioned_toolbar_button

    return captioned_toolbar_button(option, widget)


def ringed_view(widget):
    """XP leaves a pixel of the view's own white between a list's border and its rows."""
    from chicago95ui import is_drop_down_list

    return isinstance(widget, QAbstractItemView) and not is_drop_down_list(widget) and layout_scale(widget) != 1.25


def view_text_rect(rect, option, view):
    """Where XP starts an item's text at 96 DPI."""
    if isinstance(view, QListView):
        offset = (-1, 0)
    elif isinstance(view, QTreeView):
        offset = (-1, -1) if view.rootIsDecorated() else (REPORT_CELL_INSET, 0)
    else:
        return rect
    return rect.translated(-offset[0] if option.direction == Qt.RightToLeft else offset[0], offset[1])


def tree_row_size(base, scale):
    """XP's tree row is 16 pixels high, and 18 device rows at 120 DPI."""
    return QSize(base.width(), max(base.height(), TREE_120_ROW_HEIGHT if scale == 1.25 else TREE_ROW_HEIGHT))


def unfocused_selection(palette):
    """XP boxes the selection of a tree without the focus in the window face, under plain text."""
    faded = QPalette(palette)
    faded.setBrush(QPalette.Highlight, palette.brush(QPalette.Window))
    faded.setBrush(QPalette.HighlightedText, palette.brush(QPalette.WindowText))
    return faded


def tree_selection(style, option, tree):
    """XP's tree selects the text of an item, not its row."""
    boxed = QStyleOptionViewItem(option)
    text = style.subElementRect(QStyle.SE_ItemViewItemText, option, tree)
    margin = style.pixelMetric(QStyle.PM_FocusFrameHMargin, option, tree) + 1
    text_end = text.left() + option.fontMetrics.horizontalAdvance(option.text) + 2 * margin
    if layout_scale(tree) != 1.25:
        text_end -= 1
        boxed.textElideMode = Qt.ElideNone
    boxed.rect.setRight(min(option.rect.right(), text_end - 1))
    if not tree.hasFocus():
        boxed.palette = unfocused_selection(option.palette)
    return boxed


def tab_height(scale):
    return TAB_120_HEIGHT if scale == 1.25 else TAB_HEIGHT


def tab_last_room(bar):
    in_sheet = bar is not None and bar.property("propertySheet") and layout_scale(bar) == 1
    return SHEET_TAB_LAST_ROOM if in_sheet else TAB_END_ROOM


def tab_end_room(index, count, last_room=TAB_END_ROOM):
    """XP's tabs stand two pixels in from the bar's start, and its last tab spreads two past its end when selected:
    the first and last tab are that much wider than their bodies."""
    return TAB_END_ROOM * (index == 0) + last_room * (index == count - 1)


def tab_body(rect, position, last_room=TAB_END_ROOM):
    lone = position == QStyleOptionTab.TabPosition.OnlyOneTab
    first = lone or position == QStyleOptionTab.TabPosition.Beginning
    last = lone or position == QStyleOptionTab.TabPosition.End
    return rect.adjusted(TAB_END_ROOM * first, 0, -last_room * last, 0)


def tab_size(option, base, widget):
    if widget is None:
        return QSize(base.width(), max(base.height(), TAB_HEIGHT))
    scale = layout_scale(widget)
    room = tab_end_room(option.tabIndex, widget.count(), tab_last_room(widget)) if isinstance(widget, QTabBar) else 0
    return QSize(base.width() + room, max(base.height(), tab_height(scale)))


def tab_body_rows(rect, selected):
    first_row = rect.top() if selected else rect.top() + TAB_RAISE
    return first_row, rect.bottom() - (0 if selected else 1)


def paint_tab_cap(painter, rect):
    """The orange rows over a selected or hovered tab, rounded at the corners."""
    cap_height = len(TAB_SELECTED_TOP)
    cap = QRectF(rect.left(), rect.top(), rect.width(), cap_height)
    gradient = QLinearGradient(0, cap.top() + 0.5, 0, cap.bottom() - 0.5)
    for index, colour in enumerate(TAB_SELECTED_TOP):
        gradient.setColorAt(index / (cap_height - 1), QColor(colour))
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setClipRect(cap, Qt.IntersectClip)
    painter.setPen(Qt.NoPen)
    painter.setBrush(gradient)
    painter.drawRoundedRect(cap.adjusted(0, 0, 0, cap_height), cap_height, cap_height)
    painter.restore()


def paint_selected_tab(painter, rect):
    body = rect.adjusted(0, len(TAB_SELECTED_TOP), 0, 0)
    painter.fillRect(body, QColor(TAB_BORDER))
    painter.fillRect(body.adjusted(1, 0, -1, 0), QColor(TAB_SELECTED_FILL))
    paint_tab_cap(painter, rect)


def paint_unselected_tab(painter, rect, hovered=False):
    """A tab with rounded top corners, whose sides wear the blue-grey of its top line and run on under the page."""
    top, bottom = tab_body_rows(rect, False)
    outline = QRect(rect.left(), top, rect.width(), bottom - top + 1)
    inner = outline.adjusted(1, 1, -1, 0)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setClipRect(outline, Qt.IntersectClip)
    round_all_over = outline.adjusted(0, 0, 0, ceil(TAB_RADIUS) + 1)
    painter.save()
    painter.setClipPath(rounded_path(round_all_over, TAB_RADIUS), Qt.IntersectClip)
    painter.fillRect(inner, edge_rows_gradient(inner, TAB_GRADIENT[:6], [TAB_GRADIENT[-1], TAB_BOTTOM_ROW]))
    paint_edge_fade(painter, inner, *TAB_EDGE_SHADE, from_right=True)
    painter.restore()
    stroke_rounded(painter, round_all_over, TAB_RADIUS, TAB_TOP_BORDER)
    if hovered:
        paint_tab_cap(painter, outline)
    painter.restore()


def half_up(value):
    return floor(value + 0.5)


def window_cells(painter, rect):
    """At 120 DPI, the device pixels the rect covers on the window, with the painter turned to draw in them: a
    logical line would smear over two rows there, and tab bar and page sit at fractional device positions, so only
    the window's own pixels put a page's shadow on the last pixel its widget owns. The rect itself at any other
    scale."""
    scale = painter.device().devicePixelRatioF()
    if scale != 1.25:
        return rect
    origin = painter.deviceTransform().map(QPointF(0, 0))
    snapped = QPoint(half_up(origin.x()), half_up(origin.y()))
    painter.scale(1 / scale, 1 / scale)
    painter.translate(snapped.x() - origin.x(), snapped.y() - origin.y())
    left, top = (half_up(start + edge * scale) for start, edge in ((origin.x(), rect.left()), (origin.y(), rect.top())))
    right, bottom = (
        half_up(start + (edge + 1) * scale) for start, edge in ((origin.x(), rect.right()), (origin.y(), rect.bottom()))
    )
    return QRect(left - snapped.x(), top - snapped.y(), right - left, bottom - top)


def paint_inverted_dots(painter, rect, ground):
    """DrawFocusRect over a selection: every other pixel of the ring black, the ones between inverted."""
    inverted = QColor.fromRgb(ground.rgb() ^ 0xFFFFFF)
    ring = [(x, y) for y in (rect.top(), rect.bottom()) for x in range(rect.left(), rect.right() + 1)]
    ring += [(x, y) for x in (rect.left(), rect.right()) for y in range(rect.top() + 1, rect.bottom())]
    for x, y in ring:
        between = (x - rect.left() + y - rect.top()) % 2 == 0
        painter.fillRect(x, y, 1, 1, inverted if between else QColor(Qt.black))


def marks_focused_choice(option, combo):
    if combo is None or option.editable:
        return False
    return bool(combo.property("lunaSelectionOnFocus")) or layout_scale(combo) != 1.25


def native_text_tab_layout(bar, option):
    if not isinstance(bar, QTabBar) or option.direction != Qt.LeftToRight or bar.tabAt(option.rect.center()) < 0:
        return False
    if bar.tabsClosable() or bar.tabRect(0).left() != 0 or bar.expanding() and bar.width() != bar.sizeHint().width():
        return False
    return all(
        bar.isTabVisible(index)
        and "&" not in bar.tabText(index)
        and bar.tabIcon(index).isNull()
        and bar.tabButton(index, QTabBar.LeftSide) is None
        and bar.tabButton(index, QTabBar.RightSide) is None
        for index in range(bar.count())
    )


def tab_cells(painter, option, bar):
    """The body of a tab as painted: at 120 DPI in device pixels, a strip XP makes 24 rows high."""
    scale = painter.device().devicePixelRatioF()
    body = tab_body(option.rect, option.position, tab_last_room(bar))
    if scale == 1:
        body.setRight(max(body.right(), option.rect.right() - TAB_SPREAD))
    if scale != 1.25:
        return body
    transform = painter.deviceTransform()
    rect = window_cells(painter, QRect(option.rect.topLeft(), body.bottomRight()))
    if native_text_tab_layout(bar, option):
        from chicago95ui import native_tab_span_120

        span = native_tab_span_120(bar, option.rect, rect, transform)
        rect.moveLeft(rect.left() + span.left())
        rect.setWidth(span.width() - TAB_SPREAD * (body.right() < option.rect.right()))
    if body.left() > option.rect.left():
        rect.setLeft(rect.left() + TAB_SPREAD)
    rect.setHeight(TAB_120_STRIP_ROWS + 1)
    return rect


TAB_ORIGINALS = {
    QStyleOptionTab.TabPosition.Beginning: "tab-first",
    QStyleOptionTab.TabPosition.End: "tab-last",
    QStyleOptionTab.TabPosition.OnlyOneTab: "tab-lone",
}


def paint_original_tab(painter, option, rect, *, in_sheet):
    if option.state & QStyle.State_Selected:
        rect = rect.adjusted(-TAB_SPREAD, 0, TAB_SPREAD, 0)
        originals.paint(painter, rect, "tab", 2)
        for edge in (rect.left(), rect.right()):
            painter.fillRect(edge, rect.bottom(), 1, 1, QColor(TAB_BORDER))
        return
    top, bottom = tab_body_rows(rect, False)
    state = "disabled" if not option.state & QStyle.State_Enabled else "normal"
    if state == "normal" and option.state & QStyle.State_MouseOver:
        state = "hover"
    name = "tab" if in_sheet else TAB_ORIGINALS.get(option.position, "tab")
    body = QRect(rect.left(), top, rect.width(), bottom - top + 1)
    originals.paint(painter, body, name, {"normal": 0, "hover": 1, "disabled": 3}[state])


def paint_tab_shape(painter, option, bar=None):
    """The selected tab spreads two pixels over what stands on either side of it."""
    if originals.applies(painter):
        in_sheet = tab_last_room(bar) == SHEET_TAB_LAST_ROOM
        paint_original_tab(painter, option, tab_cells(painter, option, bar), in_sheet=in_sheet)
        return
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, False)
    rect = tab_cells(painter, option, bar)
    if option.state & QStyle.State_Selected:
        paint_selected_tab(painter, rect.adjusted(-TAB_SPREAD, 0, TAB_SPREAD, 0))
        painter.restore()
        return
    ends_row = option.position == QStyleOptionTab.TabPosition.End
    if ends_row:
        top, bottom = tab_body_rows(rect, False)
        room = TAB_END_ROOM if tab_last_room(bar) == TAB_END_ROOM else 1
        lip = QRect(rect.right() - room + 1, top, room, bottom - top + 1)
        painter.fillRect(lip, QColor(TAB_LIP))
        rect.setRight(lip.left() - 1)
    paint_unselected_tab(painter, rect, bool(option.state & QStyle.State_MouseOver))
    painter.restore()


def paint_tab_page_shadow(painter, rect):
    for inset, colour in enumerate(reversed(TAB_PAGE_SHADOW)):
        painter.fillRect(rect.right() - inset, rect.top(), 1, rect.height() - inset, QColor(colour))
        painter.fillRect(rect.left(), rect.bottom() - inset, rect.width() - inset, 1, QColor(colour))


def paint_original_tab_page(painter, rect, *, dialog_texture):
    originals.paint(painter, rect, "tab-page")
    if dialog_texture:
        body = dialog_page_body(rect)
        paint_page_texture(painter, body, body.topLeft())


def dialog_page_body(pane):
    """The page of a dialog starts four pixels inside the tab control."""
    _, right, top, bottom = originals.PARTS["tab-page"].margins
    return pane.adjusted(right, top, -right, -bottom)


def paint_page_texture(painter, rect, origin):
    rows = originals.frame("tab-body", 0)
    texture = QRect(rect.left(), origin.y(), rect.width(), len(rows))
    painter.save()
    painter.setBrushOrigin(origin)
    painter.fillRect(rect & texture, QBrush(originals.image("tab-body", 0, len(rows[0]), len(rows))))
    painter.restore()


def page_colour(widget):
    """The texture behind the middle of a widget, or the colour of a window without one."""
    origin = dialog_page_origin(widget)
    rows = originals.frame("tab-body", 0)
    row = -1 if origin is None else widget.rect().center().y() - origin.y()
    return tuple(rows[row][0][:3]) if 0 <= row < len(rows) else originals.WINDOW


def dialog_page_origin(widget):
    """Where the texture of the dialog page under a widget starts, in the widget's own coordinates."""
    tabs = widget
    while tabs is not None and not isinstance(tabs, QTabWidget):
        tabs = tabs.parentWidget()
    if tabs is None or not isinstance(tabs.window(), QDialog):
        return None
    option = QStyleOptionTabWidgetFrame()
    tabs.initStyleOption(option)
    pane = tabs.style().subElementRect(QStyle.SE_TabWidgetTabPane, option, tabs)
    return widget.mapFrom(tabs, dialog_page_body(pane).topLeft())


def paint_tab_page(painter, option, *, dialog_texture=False):
    """XP stretches the page's shading over a tab control, but a dialog's page wears it at its natural height."""
    if originals.applies(painter):
        paint_original_tab_page(painter, option.rect, dialog_texture=dialog_texture)
        return
    scale = painter.device().devicePixelRatioF()
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, False)
    strip = max(option.tabBarSize.height() - TAB_BASE_OVERLAP, 0) if scale == 1.25 else 0
    rect = window_cells(painter, option.rect.adjusted(0, -strip, 0, 0))
    if strip:
        rect.setTop(rect.top() + TAB_120_STRIP_ROWS)
    paint_tab_page_shadow(painter, rect)
    rect = rect.adjusted(0, 0, -len(TAB_PAGE_SHADOW), -len(TAB_PAGE_SHADOW))
    inner = rect.adjusted(1, 1, -1, -1)
    if dialog_texture and scale != 1.25:
        gradient = QLinearGradient(0, inner.top(), 0, inner.top() + TAB_PAGE_ROWS_96[-1][0])
        gradient.setStops([(row / TAB_PAGE_ROWS_96[-1][0], QColor(colour)) for row, colour in TAB_PAGE_ROWS_96])
    else:
        top, bottom = (QColor(colour) for colour in TAB_PAGE_FILL)
        gradient = QLinearGradient(0, inner.top(), 0, inner.bottom() + 1)
        start, end = TAB_PAGE_FADE
        gradient.setStops([(0, top), (start, top), (end, bottom), (1, bottom)])
    painter.fillRect(inner, gradient)
    stroke_rect(painter, inner, TAB_PAGE_EDGE)
    stroke_rect(painter, rect, TAB_BORDER)
    painter.restore()


def paint_tab_base(painter, option):
    painter.save()
    rect = window_cells(painter, option.rect)
    painter.fillRect(rect.left(), rect.bottom(), rect.width(), 1, QColor(TAB_BORDER))
    painter.restore()


def drop_column(rect):
    return QRect(rect.right() - DROP_COLUMN_WIDTH, rect.top() + 1, DROP_COLUMN_WIDTH, rect.height() - 2)


@cache
def plate(svg):
    return QSvgRenderer(svg.encode())


def plate_state(option, sub_control, rest):
    if not option.state & QStyle.State_Enabled:
        return "disabled"
    active = bool(option.activeSubControls & sub_control)
    if active and option.state & QStyle.State_Sunken:
        return "pressed"
    return "hover" if active and option.state & QStyle.State_MouseOver else rest


def paint_chevron(painter, origin, chevron, ink):
    """XP's arrows are whole pixels at 96 DPI, and smooth where a display has more of them."""
    painter.save()
    painter.translate(origin)
    painter.setRenderHint(QPainter.Antialiasing, painter.device().devicePixelRatioF() != 1)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(ink))
    for points in chicago95lunatiles.chevron_polygons(*chevron):
        painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in points]))
    painter.restore()


def paint_field(painter, option, disabled_border, disabled_ring, plate_width):
    """A field, and the cell of its button plate inside a white ring. A disabled field shows the window face up to
    that ring."""
    enabled = bool(option.state & QStyle.State_Enabled)
    cells = window_cells(painter, option.rect)
    painter.fillRect(cells, QColor("#FFFFFF"))
    stroke_rect(painter, cells, FIELD_BORDER if enabled else disabled_border)
    button = QRect(cells.right() - 1 - plate_width, cells.top() + 2, plate_width, cells.height() - 4)
    if not enabled:
        field = QRect(cells.topLeft() + QPoint(1, 1), QPoint(button.left() - 2, cells.bottom() - 1))
        painter.fillRect(field, QColor(FIELD_DISABLED_RING))
        painter.fillRect(field.adjusted(*disabled_ring), QColor(FIELD_DISABLED_FILL))
    return button


def paint_original_plate(painter, rect, name, arrow, state):
    """A button with its symbol in the middle."""
    index = originals.STATE_FRAMES[state]
    glyph = originals.frame(arrow, index)
    originals.paint(painter, rect, name, index)
    place = QPoint((rect.width() - len(glyph[0])) // 2, (rect.height() - len(glyph)) // 2)
    originals.paint_whole(painter, rect.topLeft() + place, arrow, index)


def paint_drop_tile(painter, rect, state):
    """The drop-down button of 96 DPI."""
    if originals.applies(painter):
        # XP's own bitmap holds the white ring around the tile.
        paint_original_plate(painter, rect.adjusted(-1, -1, 1, 1), "combo-button", "combo-arrow", state)
        return
    tiles = chicago95lunatiles
    plate(tiles.tile_svg("tile", state, rect.width(), rect.height())).render(painter, QRectF(rect))
    paint_chevron(painter, rect.topLeft(), tiles.drop_chevron(rect.width(), rect.height()), tiles.TILE_INKS[state])


def paint_spin_tile(painter, rect, kind, state):
    if originals.applies(painter):
        paint_original_plate(painter, rect, kind, f"{kind}-arrow", state)
        return
    tiles = chicago95lunatiles
    plate(tiles.tile_svg(kind, state, rect.width(), rect.height())).render(painter, QRectF(rect))
    chevron = tiles.spin_chevron(kind, rect.width(), rect.height())
    paint_chevron(painter, rect.topLeft(), chevron, tiles.TILE_INKS[state])


def paint_combo_box(painter, option):
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, False)
    at_120 = painter.device().devicePixelRatioF() == 1.25
    button = paint_field(
        painter, option, FIELD_BORDER_DISABLED, (1, 1, -1, -1), PLATE_120_WIDTH if at_120 else PLATE_WIDTH
    )
    if at_120:
        state = plate_state(option, QStyle.SC_ComboBoxArrow, "rest")
        plate(chicago95lunaplates.combo_120_svg(state)).render(painter, QRectF(button))
    else:
        paint_drop_tile(painter, button, plate_state(option, QStyle.SC_ComboBoxArrow, "normal"))
    painter.restore()


def spin_halves(button):
    upper_height = button.height() // 2
    return (
        QRect(button.left(), button.top(), button.width(), upper_height),
        QRect(button.left(), button.top() + upper_height, button.width(), button.height() - upper_height),
    )


def paint_spin_box(painter, option):
    """XP keeps the blue border of a disabled spin box."""
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, False)
    at_120 = painter.device().devicePixelRatioF() == 1.25
    button = paint_field(painter, option, FIELD_BORDER, (0, 0, 0, 0), PLATE_120_WIDTH if at_120 else PLATE_WIDTH)
    ring = int(originals.applies(painter))
    button.adjust(-ring, -ring, ring, ring)
    halves = zip(("up", "down"), spin_halves(button), (QStyle.SC_SpinBoxUp, QStyle.SC_SpinBoxDown), strict=True)
    for direction, half, sub_control in halves:
        if at_120:
            state = "normal" if option.state & QStyle.State_Enabled else "disabled"
            art = chicago95lunaplates.spin_120_svg(direction, state, lit_rim=True)
            plate(art).render(painter, QRectF(half))
        else:
            paint_spin_tile(painter, half, f"spin-{direction}", plate_state(option, sub_control, "normal"))
    painter.restore()


def begin_progress_paint(painter, rect):
    """XP draws a progress bar the same in device pixels at 96 and 120 DPI; denser displays get whole multiples."""
    from chicago95ui import begin_device_pixel_paint

    unit = max(1, int(painter.device().devicePixelRatioF()))
    cells = begin_device_pixel_paint(painter, rect)
    painter.scale(unit, unit)
    return QRect(0, 0, cells.width() // unit, cells.height() // unit)


def paint_progress_groove(painter, option):
    if originals.applies(painter):
        horizontal = option.state & QStyle.State_Horizontal
        originals.paint(painter, option.rect, "progress-trough" if horizontal else "progress-trough-upright")
        return
    rect = begin_progress_paint(painter, option.rect)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    for inset, colour, radius in ((0, "#686868", 2.6), (1, "#efefef", 1.6)):
        painter.setBrush(QColor(colour))
        painter.drawRoundedRect(QRectF(rect.adjusted(inset, inset, -inset, -inset)), radius, radius)
    painter.setRenderHint(QPainter.Antialiasing, False)
    painter.fillRect(2, 1, max(0, rect.width() - 4), 1, QColor("#bebebe"))
    painter.fillRect(1, 2, 1, max(0, rect.height() - 4), QColor("#bebebe"))
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(Qt.white)
    painter.drawRoundedRect(QRectF(rect.adjusted(3, 3, -2, -2)), 1, 1)
    painter.restore()


def paint_progress_chunks(painter, option):
    if option.maximum <= option.minimum:
        return
    from chicago95lunamarks import PROGRESS_120_CHUNK, PROGRESS_120_PERIOD, PROGRESS_120_RAMP

    at_100_percent = originals.applies(painter)
    rect = begin_progress_paint(painter, option.rect)
    horizontal = bool(option.state & QStyle.State_Horizontal)
    reverse = (option.direction == Qt.RightToLeft) if horizontal else True
    reverse ^= option.invertedAppearance
    length = rect.width() if horizontal else rect.height()
    travel = max(0, length - 5)
    fraction = max(0, min(1, (option.progress - option.minimum) / (option.maximum - option.minimum)))
    filled = min(travel, ceil(travel * fraction / PROGRESS_120_PERIOD) * PROGRESS_120_PERIOD)
    cross = (rect.height() if horizontal else rect.width()) - 6
    ramp = QLinearGradient(0, 3, 0, 3 + cross) if horizontal else QLinearGradient(3, 0, 3 + cross, 0)
    for position, colour in PROGRESS_120_RAMP:
        ramp.setColorAt(position, QColor(colour))
    chunk = PROGRESS_120_CHUNK
    # The end of the track cuts the last chunk of a full bar short.
    track = rect.adjusted(3, 3, -1, -3) if horizontal else rect.adjusted(3, 3, -3, -2)
    painter.setClipRect(track, Qt.IntersectClip)
    for offset in range(0, filled if cross > 0 else 0, PROGRESS_120_PERIOD):
        start = length - 4 - offset - chunk if reverse else 4 + offset
        if at_100_percent:
            cell = QRect(start, 3, chunk, cross) if horizontal else QRect(3, start, cross, chunk)
            originals.paint(painter, cell, "progress-chunk" if horizontal else "progress-chunk-upright")
            continue
        if horizontal:
            painter.fillRect(QRect(start, 3, chunk, cross), ramp)
            continue
        # XP's upright chunk keeps its two-pixel gap above it, in a faint grey.
        painter.fillRect(QRect(3, start, cross, 2), QColor("#f7f7f7"))
        painter.fillRect(QRect(3, start + 2, cross, chunk - 2), ramp)
    painter.restore()


def paint_progress_label(painter, option):
    if not option.textVisible:
        return
    painter.save()
    rect = QRect(option.rect)
    if not option.state & QStyle.State_Horizontal:
        if option.bottomToTop:
            painter.translate(rect.left(), rect.bottom() + 1)
            painter.rotate(-90)
        else:
            painter.translate(rect.right() + 1, rect.top())
            painter.rotate(90)
        rect = QRect(0, 0, rect.height(), rect.width())
    painter.setPen(QColor("#000000"))
    painter.drawText(rect, Qt.AlignCenter, option.text)
    painter.restore()


def header_size(base, scale):
    """XP's header is 24 pixels high, and 25 device rows at 120 DPI."""
    return QSize(base.width(), HEADER_120_HEIGHT if scale == 1.25 else HEADER_HEIGHT)


def header_label_shift(scale):
    """XP's header starts its label further in than Qt does."""
    return tuple(offset / scale for offset in HEADER_120_LABEL_SHIFT) if scale == 1.25 else HEADER_LABEL_SHIFT


def paint_pressed_header(painter, rect):
    painter.fillRect(rect, QColor(HEADER_PRESSED_LINE))
    for inset, colour in enumerate((*HEADER_PRESSED_SHADES, HEADER_FACE_PRESSED), 1):
        painter.fillRect(rect.adjusted(inset, inset, -1, -1), QColor(colour))


def paint_header_face(painter, option, face):
    """The face of a header in device pixels, and the rows its separators span."""
    hovered = bool(option.state & QStyle.State_MouseOver)
    at_120 = painter.device().devicePixelRatioF() == 1.25
    rect = window_cells(painter, option.rect)
    painter.fillRect(rect, QColor(HEADER_FACE_HOVER if hovered else face))
    if at_120:
        painter.fillRect(rect.left(), rect.top(), rect.width(), 1, QColor("#FFFFFF"))
    bottom_rows = QRect(rect.left(), rect.bottom() - 2, rect.width(), 3)
    fill_rows(painter, bottom_rows, HEADER_HOVER_ROWS if hovered else HEADER_BOTTOM_ROWS)
    return rect.adjusted(0, 4 if at_120 else 3, 0, -4)


def paint_header_section(painter, option):
    painter.save()
    if option.state & QStyle.State_Sunken:
        paint_pressed_header(painter, window_cells(painter, option.rect))
        painter.restore()
        return
    separator = paint_header_face(painter, option, HEADER_FACE)
    dark, light = HEADER_SEPARATOR
    if painter.device().devicePixelRatioF() == 1.25:
        painter.fillRect(separator.right(), separator.top(), 1, separator.height(), QColor(dark))
        if option.position in (option.SectionPosition.Middle, option.SectionPosition.End):
            painter.fillRect(separator.left(), separator.top(), 1, separator.height(), QColor(light))
    else:
        painter.fillRect(separator.right() - 1, separator.top(), 1, separator.height(), QColor(dark))
        painter.fillRect(separator.right(), separator.top(), 1, separator.height(), QColor(light))
    painter.restore()


def paint_header_empty_area(painter, option):
    painter.save()
    separator = paint_header_face(painter, option, HEADER_BLANK_FACE)
    if painter.device().devicePixelRatioF() == 1.25:
        painter.fillRect(separator.left(), separator.top(), 1, separator.height(), QColor(HEADER_SEPARATOR[1]))
    painter.restore()


def group_label_rect_clip(frame_rect, label_rect):
    return QRegion(frame_rect.adjusted(-1, -1, 1, 1)).subtracted(QRegion(label_rect.adjusted(*GROUP_TITLE_ROOM)))


PIXEL_METRICS = {
    QStyle.PM_ButtonMargin: 6,
    QStyle.PM_DefaultFrameWidth: 1,
    QStyle.PM_IndicatorWidth: INDICATOR_SIZE,
    QStyle.PM_IndicatorHeight: INDICATOR_SIZE,
    QStyle.PM_ExclusiveIndicatorWidth: INDICATOR_SIZE,
    QStyle.PM_ExclusiveIndicatorHeight: INDICATOR_SIZE,
    QStyle.PM_TabBarTabHSpace: 12,
    QStyle.PM_TreeViewIndentation: TREE_INDENT,
    QStyle.PM_ToolBarFrameWidth: 0,
    QStyle.PM_ToolBarItemMargin: 0,
    QStyle.PM_TabBarTabVSpace: 8,
    QStyle.PM_TabBarBaseOverlap: TAB_BASE_OVERLAP,
    QStyle.PM_TabBarTabShiftHorizontal: 0,
    QStyle.PM_TabBarTabShiftVertical: 0,
    QStyle.PM_MenuBarItemSpacing: 0,
    QStyle.PM_MenuHMargin: 1,
    QStyle.PM_MenuVMargin: 1,
    QStyle.PM_MenuPanelWidth: 1,
    QStyle.PM_ButtonShiftHorizontal: 0,
    QStyle.PM_ButtonShiftVertical: 0,
    QStyle.PM_ScrollBarExtent: 17,
    QStyle.PM_ScrollBarSliderMin: 8,
    QStyle.PM_SliderThickness: 21,
    QStyle.PM_SliderLength: 11,
    QStyle.PM_SliderControlThickness: 21,
}


def paint_etched_text(painter, rect, flags, text):
    """XP presses a disabled static text and tool button caption into the face."""
    painter.save()
    for offset, colour in ((1, "#FFFFFF"), (0, BUTTON_SHADOW)):
        painter.setPen(QColor(colour))
        painter.drawText(rect.translated(offset, offset), flags, text)
    painter.restore()


def paint_tool_caption(painter, option, mnemonic_flags):
    """A toolbar button's caption two rows under its image."""
    height = option.fontMetrics.height()
    top = option.rect.top() + option.iconSize.height() + TOOL_CAPTION_GAP
    label = QRect(option.rect.left(), top, option.rect.width(), height)
    flags = Qt.AlignHCenter | Qt.AlignTop | Qt.TextDontClip | mnemonic_flags
    if not option.state & QStyle.State_Enabled:
        return paint_etched_text(painter, label, flags, option.text)
    painter.setPen(option.palette.color(QPalette.ButtonText))
    painter.drawText(label, flags, option.text)


def middle_rounded_down(rect, line_height):
    """Where GDI centres a line: of an odd row to spare, Qt puts the larger half above."""
    return rect.adjusted(0, 0, 0, -((rect.height() - line_height) % 2))


def raised_label(painter, flags):
    """A static text stands a row higher than Qt centres it; a status bar's does not."""
    label = painter.device()
    return (
        isinstance(label, QLabel)
        and bool(flags & Qt.AlignVCenter)
        and label.devicePixelRatioF() != 1.25
        and not isinstance(label.parentWidget(), QStatusBar)
    )


class LunaStyle(QProxyStyle):
    def drawItemText(self, painter, rect, flags, palette, enabled, text, role=QPalette.NoRole):
        from chicago95ui import draw_stock_bitmap_label

        if not draw_stock_bitmap_label(painter, rect, flags, palette, enabled, text, role):
            has_spare_height = rect.height() > painter.fontMetrics().size(flags, text).height()
            if has_spare_height and raised_label(painter, flags):
                rect = rect.translated(0, -1)
            if not enabled and isinstance(painter.device(), QLabel):
                return paint_etched_text(painter, rect, flags, text)
            super().drawItemText(painter, rect, flags, palette, enabled, text, role)

    def __init__(self):
        super().__init__("Fusion")
        self.dialog_connections = WeakKeyDictionary()
        self.primitive_painters = {
            QStyle.PE_FrameLineEdit: lambda painter, option: paint_field_frame(painter, option.rect),
            QStyle.PE_PanelLineEdit: paint_line_edit_panel,
            QStyle.PE_IndicatorCheckBox: paint_check_box,
            QStyle.PE_IndicatorRadioButton: paint_radio_button,
            QStyle.PE_PanelButtonCommand: paint_push_button,
            QStyle.PE_PanelMenu: paint_menu_panel,
            QStyle.PE_FrameMenu: paint_menu_frame,
            QStyle.PE_FrameGroupBox: lambda painter, option: paint_group_frame(painter, option.rect),
            QStyle.PE_FrameTabWidget: paint_tab_page,
        }
        self.control_painters = {
            QStyle.CE_PushButtonBevel: paint_push_button,
            QStyle.CE_MenuItem: paint_menu_item,
            QStyle.CE_ProgressBarGroove: paint_progress_groove,
            QStyle.CE_ProgressBarContents: paint_progress_chunks,
            QStyle.CE_ProgressBarLabel: paint_progress_label,
            QStyle.CE_HeaderSection: paint_header_section,
            QStyle.CE_HeaderEmptyArea: paint_header_empty_area,
        }
        self.complex_painters = {
            QStyle.CC_ComboBox: paint_combo_box,
            QStyle.CC_SpinBox: paint_spin_box,
        }
        self.styled_painters = {
            QStyle.CC_ScrollBar: "paint_scroll_bar",
            QStyle.CC_Slider: "paint_slider",
        }
        import chicago95lunascroll
        import chicago95lunawidgets

        self.scroll_module = chicago95lunascroll
        self.scroll_area_frame = chicago95lunawidgets.paint_scroll_area_frame
        self.split_tool_part = chicago95lunawidgets.split_tool_part
        self.primitive_painters.update(chicago95lunawidgets.PRIMITIVE_PAINTERS)
        self.control_painters.update(chicago95lunawidgets.CONTROL_PAINTERS)

    def standardPalette(self):
        return luna_palette()

    def polish(self, subject):
        if isinstance(subject, QDialog) and subject not in self.dialog_connections:
            subject.installEventFilter(self)
            self.dialog_connections[subject] = subject.finished.connect(self.clear_dialog_mnemonics)
        if isinstance(subject, QLineEdit):
            font = subject.font()
            font.setFamilies(field_font_families(font.families(), layout_scale(subject)))
            subject.setFont(font)
        if not isinstance(subject, QApplication):
            from chicago95ui import trim_document_margin

            trim_document_margin(subject, TEXT_AREA_MARGIN)
            return super().polish(subject)
        subject.setPalette(luna_palette())
        subject.setFont(luna_font())

    def unpolish(self, subject):
        if isinstance(subject, QDialog) and subject in self.dialog_connections:
            subject.removeEventFilter(self)
            subject.disconnect(self.dialog_connections.pop(subject))
            subject.setProperty("lunaShowMnemonics", None)
        return super().unpolish(subject)

    def clear_dialog_mnemonics(self):
        self.sender().setProperty("lunaShowMnemonics", False)

    def eventFilter(self, dialog, event):
        if event.type() == QEvent.KeyPress and event.key() == Qt.Key_Alt and not dialog.property("lunaShowMnemonics"):
            dialog.setProperty("lunaShowMnemonics", True)
            dialog.update()
        return super().eventFilter(dialog, event)

    def pixelMetric(self, metric, option=None, widget=None):
        if metric == QStyle.PM_MenuHMargin and widget is not None and widget.property("lunaStartMenuCascade"):
            return 4
        scaled = metric_at(metric, layout_scale(widget)) if metric in METRICS_120 and widget is not None else None
        if scaled is not None:
            return scaled
        if metric == QStyle.PM_DefaultFrameWidth and ringed_view(widget):
            return 2
        if metric in PIXEL_METRICS:
            return PIXEL_METRICS[metric]
        return super().pixelMetric(metric, option, widget)

    def drawPrimitive(self, element, option, painter, widget=None):
        if element == QStyle.PE_FrameTabBarBase and option.shape in NORTH_TAB_SHAPES:
            return paint_tab_base(painter, option)
        if element in (QStyle.PE_PanelMenu, QStyle.PE_FrameMenu) and widget is not None:
            if widget.property("lunaStartMenuCascade"):
                return paint_start_menu_popup(painter, option.rect)
        if element == QStyle.PE_Frame and isinstance(widget, QAbstractScrollArea):
            return self.scroll_area_frame(painter, option, widget.viewport())
        if element == QStyle.PE_FrameTabWidget and widget is not None:
            return paint_tab_page(painter, option, dialog_texture=isinstance(widget.window(), QDialog))
        painter_for = self.primitive_painters.get(element)
        if painter_for is paint_push_button:
            return paint_push_button(painter, option, widget)
        if element == QStyle.PE_PanelButtonTool:
            return painter_for(painter, option, self.split_tool_part(option, widget))
        if painter_for is None:
            return super().drawPrimitive(element, option, painter, widget)
        painter_for(painter, option)
        if element == QStyle.PE_PanelLineEdit:
            from chicago95ui import align_spin_editor, lower_line_edit_text

            align_spin_editor(painter, widget)
            lower_line_edit_text(painter, widget)

    def styleHint(self, hint, option=None, widget=None, return_data=None):
        if hint == QStyle.SH_UnderlineShortcut and widget is not None and isinstance(widget.window(), QDialog):
            return int(bool(widget.window().property("lunaShowMnemonics")))
        if hint == QStyle.SH_ItemView_ShowDecorationSelected and isinstance(widget, QTreeView):
            return 0
        return super().styleHint(hint, option, widget, return_data)

    def mnemonic_flags(self, option, widget):
        if self.styleHint(QStyle.SH_UnderlineShortcut, option, widget):
            return Qt.TextShowMnemonic
        return Qt.TextShowMnemonic | Qt.TextHideMnemonic

    def drawControl(self, element, option, painter, widget=None):
        scale = painter.device().devicePixelRatioF()
        if element == QStyle.CE_HeaderLabel:
            painter.save()
            painter.translate(*header_label_shift(scale))
            super().drawControl(element, option, painter, widget)
            painter.restore()
            return
        if (
            element == QStyle.CE_ItemViewItem
            and painter.deviceTransform().m11() == 1.25
            and isinstance(widget, QListView)
            and widget.viewMode() == QListView.ListMode
            and widget.frameShape() == QFrame.StyledPanel
        ):
            frame = widget.rect().translated(-widget.viewport().pos())
            transform = painter.deviceTransform()
            inner = transform.mapRect(QRectF(frame)).toRect().adjusted(2, 2, -2, -2)
            logical = transform.inverted()[0].mapRect(QRectF(inner))
            painter.save()
            painter.setClipRect(logical, Qt.IntersectClip)
            painter.translate(0, max(0, logical.top()))
            super().drawControl(element, option, painter, widget)
            painter.restore()
            return
        if element == QStyle.CE_ItemViewItem and isinstance(widget, QTreeView):
            selected = option.state & QStyle.State_Selected
            painter.save()
            painter.translate(TREE_TEXT_GAP / scale if widget.rootIsDecorated() or scale == 1.25 else 0, 0)
            super().drawControl(element, tree_selection(self, option, widget) if selected else option, painter, widget)
            painter.restore()
            return
        if (
            element == QStyle.CE_PushButtonLabel
            and option.text
            and option.icon.isNull()
            and abs(painter.deviceTransform().m11() - 1.25) < 0.001
        ):
            from chicago95ui import begin_device_pixel_paint, caption_ink_width, device_grid_font

            rect = begin_device_pixel_paint(painter, option.rect)
            font = device_grid_font(painter.font(), 1.25)
            painter.setFont(font)
            ink = caption_ink_width(option.text.replace("&&", "\0").replace("&", "").replace("\0", "&"), font)
            # The stock strike has a one-pixel left side bearing. Centre the ink.
            left = (rect.width() - ink - 1) // 2
            self.drawItemText(
                painter,
                QRect(left, 0, rect.width() - left, rect.height()),
                Qt.AlignLeft | Qt.AlignVCenter | self.mnemonic_flags(option, widget),
                option.palette,
                bool(option.state & QStyle.State_Enabled),
                option.text,
                QPalette.ButtonText,
            )
            painter.restore()
            return
        if element == QStyle.CE_ToolButtonLabel and captioned(option, widget):
            from chicago95ui import paint_toolbar_caption_120, paint_toolbar_image

            paint_toolbar_image(self, painter, option, option.rect)
            if painter.deviceTransform().m11() == 1.25:
                paint_toolbar_caption_120(painter, option, option.rect, widget, TOOL_120_CAPTION_TOP)
            else:
                paint_tool_caption(painter, option, self.mnemonic_flags(option, widget))
            return
        if element == QStyle.CE_CheckBoxLabel:
            transform = painter.deviceTransform()
            if abs(transform.m11() - 1.25) < 0.001 and abs(transform.m22() - 1.25) < 0.001:
                # The native 120-DPI checkbox has a narrower label gap.
                # Move only the text: its allocation remains the click target.
                direction = 1 if option.direction == Qt.RightToLeft else -1
                painter.save()
                painter.translate(direction * 3 / transform.m11(), 0)
                super().drawControl(element, option, painter, widget)
                painter.restore()
                return
            option = QStyleOptionButton(option)
            lift = 0 if widget is not None and widget.property("nativeCaption") else -1
            option.rect.translate(2 if option.direction == Qt.RightToLeft else -2, lift)
            return super().drawControl(element, option, painter, widget)
        if element == QStyle.CE_PushButtonLabel:
            option = QStyleOptionButton(option)
            option.rect = middle_rounded_down(option.rect, option.fontMetrics.height())
            return super().drawControl(element, option, painter, widget)
        if element == QStyle.CE_MenuItem and widget is not None and widget.property("lunaStartMenuCascade"):
            return paint_menu_item(painter, option, start_menu=True)
        if element == QStyle.CE_ProgressBar:
            paint_progress_groove(painter, option)
            paint_progress_chunks(painter, option)
            paint_progress_label(painter, option)
            return
        handlers = {
            QStyle.CE_ComboBoxLabel: self.draw_combo_label,
            QStyle.CE_TabBarTabShape: self.draw_tab_shape,
            QStyle.CE_TabBarTabLabel: self.draw_tab_label,
            QStyle.CE_ShapedFrame: self.draw_shaped_frame,
        }
        handler = handlers.get(element)
        painter_for = self.control_painters.get(element)
        if painter_for is paint_push_button:
            return paint_push_button(painter, option, widget)
        if element == QStyle.CE_PushButton:
            super().drawControl(element, option, painter, widget)
            if option.state & QStyle.State_HasFocus and scale == 1:
                self.draw_button_focus(option, painter, widget)
            return
        if handler is not None:
            return handler(element, option, painter, widget)
        if painter_for is None:
            return super().drawControl(element, option, painter, widget)
        painter_for(painter, option)

    def draw_button_focus(self, option, painter, widget):
        """DrawFocusRect: the window colour XORed over every other pixel of the ring."""
        from chicago95ui import paint_focus_dots

        if not self.styleHint(QStyle.SH_UnderlineShortcut, option, widget):
            return
        painter.save()
        painter.setCompositionMode(QPainter.RasterOp_SourceXorDestination)
        paint_focus_dots(painter, QRectF(option.rect.adjusted(3, 3, -3, -3)), option.palette.window().color())
        painter.restore()

    def draw_combo_label(self, element, option, painter, widget):
        if option.state & QStyle.State_HasFocus and marks_focused_choice(option, widget):
            option = type(option)(option)
            if layout_scale(widget) == 1:
                area = option.rect.adjusted(3, 3, -4 - 1 - PLATE_WIDTH, -3)
                painter.fillRect(area, option.palette.highlight())
                paint_inverted_dots(painter, area, option.palette.highlight().color())
            else:
                area = self.subControlRect(QStyle.CC_ComboBox, option, QStyle.SC_ComboBoxEditField, widget)
                painter.fillRect(area, option.palette.highlight())
                painter.save()
                painter.setPen(QPen(option.palette.highlightedText().color(), 0, Qt.DotLine))
                painter.drawRect(area.adjusted(0, 0, -1, -1))
                painter.restore()
            option.palette.setColor(QPalette.ButtonText, option.palette.highlightedText().color())
        if not option.editable:
            option = type(option)(option)
            option.rect = QStyle.visualRect(option.direction, option.rect, option.rect.adjusted(1, 0, 0, 0))
            option.palette.setBrush(
                QPalette.Disabled, QPalette.ButtonText, option.palette.brush(QPalette.Disabled, QPalette.Text)
            )
        super().drawControl(element, option, painter, widget)

    def draw_tab_shape(self, element, option, painter, widget):
        if option.shape not in NORTH_TAB_SHAPES:
            return super().drawControl(element, option, painter, widget)
        paint_tab_shape(painter, option, widget)

    def draw_shaped_frame(self, element, option, painter, widget):
        if option.frameShape == QFrame.HLine and option.state & QStyle.State_Sunken:
            from chicago95ui import paint_etched_separator

            return paint_etched_separator(painter, option.rect, QColor("#aca899"), QColor("white"))
        if option.frameShape != QFrame.StyledPanel:
            return super().drawControl(element, option, painter, widget)
        self.drawPrimitive(QStyle.PE_Frame, option, painter, widget)

    def draw_tab_label(self, element, option, painter, widget):
        label_option = type(option)(option)
        selected = bool(option.state & QStyle.State_Selected)
        raised = selected and option.shape in NORTH_TAB_SHAPES
        lift = TAB_BASE_OVERLAP if painter.deviceTransform().m11() == 1.25 else 2 * TAB_BASE_OVERLAP
        label_option.rect = option.rect.adjusted(0, TAB_RAISE * (not selected), 0, -lift * raised)
        super().drawControl(element, label_option, painter, widget)

    def drawComplexControl(self, control, option, painter, widget=None):
        if control == QStyle.CC_GroupBox:
            return self.draw_group_box(option, painter, widget)
        if control in self.styled_painters:
            return getattr(self.scroll_module, self.styled_painters[control])(painter, option, self, widget)
        painter_for = self.complex_painters.get(control)
        if painter_for is None:
            return super().drawComplexControl(control, option, painter, widget)
        painter_for(painter, option)

    def draw_group_box(self, option, painter, widget):
        mnemonic_flags = self.mnemonic_flags(option, widget)
        if (
            painter.deviceTransform().m11() == 1.25
            and option.text
            and not option.subControls & QStyle.SC_GroupBoxCheckBox
        ):
            from chicago95ui import begin_device_pixel_paint, device_grid_font

            area = begin_device_pixel_paint(painter, option.rect)
            painter.setFont(device_grid_font(painter.font(), 1.25))
            title = painter.fontMetrics().size(Qt.TextShowMnemonic, option.text)
            rail = title.height() // 2
            label = QRect(half_up(GROUP_TITLE_LEFT_120 * 1.25), 0, title.width(), 2 * rail)
            frame = area.adjusted(0, rail, 0, 0)
            painter.save()
            painter.setClipRegion(QRegion(frame).subtracted(QRegion(label.adjusted(-2, 0, 1, 0))), Qt.IntersectClip)
            stroke_rounded(painter, frame, GROUP_RADIUS_120, GROUP_FRAME)
            painter.restore()
            paint_group_label(painter, option, label, mnemonic_flags)
            painter.restore()
            return
        frame = self.subControlRect(QStyle.CC_GroupBox, option, QStyle.SC_GroupBoxFrame, widget)
        label = self.subControlRect(QStyle.CC_GroupBox, option, QStyle.SC_GroupBoxLabel, widget)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, False)
        painter.setClipRegion(group_label_rect_clip(frame, label))
        paint_group_frame(painter, frame)
        painter.setClipping(False)
        page = dialog_page_origin(widget) if originals.applies(painter) and widget is not None else None
        if page is not None and option.text:
            paint_page_texture(painter, label.adjusted(*GROUP_TITLE_ROOM), page + GROUP_TEXTURE_SHIFT)
        paint_group_label(painter, option, label, mnemonic_flags)
        painter.restore()
        if option.subControls & QStyle.SC_GroupBoxCheckBox:
            self.draw_group_check_box(option, painter, widget)

    def draw_group_check_box(self, option, painter, widget):
        indicator = QStyleOptionButton()
        indicator.state = option.state | (QStyle.State_On if option.state & QStyle.State_On else QStyle.State_Off)
        indicator.palette = option.palette
        indicator.rect = self.subControlRect(QStyle.CC_GroupBox, option, QStyle.SC_GroupBoxCheckBox, widget)
        self.drawPrimitive(QStyle.PE_IndicatorCheckBox, indicator, painter, widget)

    def group_rect(self, option, sub_control, widget):
        checkable = bool(option.subControls & QStyle.SC_GroupBoxCheckBox)
        indicator = self.pixelMetric(QStyle.PM_IndicatorWidth, option, widget) if checkable else 0
        title = option.fontMetrics.size(Qt.TextShowMnemonic, option.text) if option.text else QSize(0, 0)
        at_120 = widget is not None and layout_scale(widget) == 1.25
        title_left = GROUP_TITLE_LEFT_120 if at_120 else GROUP_TITLE_LEFT
        rects = group_box_rects(option.rect, title, indicator, title_left)
        return rects.get(sub_control) or super().subControlRect(QStyle.CC_GroupBox, option, sub_control, widget)

    def subControlRect(self, control, option, sub_control, widget=None):
        if control == QStyle.CC_GroupBox:
            return self.group_rect(option, sub_control, widget)
        if control == QStyle.CC_ComboBox:
            return self.combo_rect(option, sub_control, widget)
        if control == QStyle.CC_SpinBox:
            return self.spin_rect(option, sub_control, widget)
        if control == QStyle.CC_Slider and widget is not None and layout_scale(widget) != 1.25:
            channel, thumb = self.scroll_module.track_bar_rects(option)
            rects = {QStyle.SC_SliderGroove: channel, QStyle.SC_SliderHandle: thumb}
            return rects.get(sub_control) or super().subControlRect(control, option, sub_control, widget)
        return super().subControlRect(control, option, sub_control, widget)

    def combo_rect(self, option, sub_control, widget):
        column = drop_column(option.rect)
        rects = {
            QStyle.SC_ComboBoxArrow: column,
            QStyle.SC_ComboBoxEditField: QRect(
                option.rect.left() + 2,
                option.rect.top() + 2,
                column.left() - option.rect.left() - 2,
                option.rect.height() - 4,
            ),
            QStyle.SC_ComboBoxFrame: option.rect,
            QStyle.SC_ComboBoxListBoxPopup: option.rect,
        }
        return rects.get(sub_control) or super().subControlRect(QStyle.CC_ComboBox, option, sub_control, widget)

    def spin_rect(self, option, sub_control, widget):
        column = drop_column(option.rect)
        upper, lower = spin_halves(column)
        rects = {
            QStyle.SC_SpinBoxUp: upper.adjusted(0, -1, 0, 0),
            QStyle.SC_SpinBoxDown: lower.adjusted(0, 0, 0, 1),
            QStyle.SC_SpinBoxEditField: QRect(
                option.rect.left() + 1,
                option.rect.top() + 1,
                column.left() - option.rect.left() - 1,
                option.rect.height() - 2,
            ),
            QStyle.SC_SpinBoxFrame: option.rect,
        }
        return rects.get(sub_control) or super().subControlRect(QStyle.CC_SpinBox, option, sub_control, widget)

    def subElementRect(self, element, option, widget=None):
        rect = super().subElementRect(element, option, widget)
        if element == QStyle.SE_LineEditContents and widget is not None:
            return field_text_rect(rect, widget.devicePixelRatioF(), widget)
        if element == QStyle.SE_TabBarTabText and widget is not None:
            body = tab_body(rect, option.position, tab_last_room(widget))
            return body.adjusted(0, -2, 0, 2) if layout_scale(widget) == 1 else body
        if element == QStyle.SE_ItemViewItemText and ringed_view(widget):
            return view_text_rect(rect, option, widget)
        return rect

    def sizeFromContents(self, contents_type, option, size, widget=None):
        base = super().sizeFromContents(contents_type, option, size, widget)
        if contents_type == QStyle.CT_ProgressBar:
            thickness = max(PROGRESS_THICKNESS, option.fontMetrics.height() + 4 if option.textVisible else 0)
            return (
                QSize(base.width(), thickness)
                if option.state & QStyle.State_Horizontal
                else QSize(thickness, base.height())
            )
        adjusters = {
            QStyle.CT_MenuItem: lambda: menu_item_size(option, base),
            QStyle.CT_TabBarTab: lambda: tab_size(option, base, widget),
            QStyle.CT_HeaderSection: lambda: header_size(base, layout_scale(widget) if widget else 1),
            QStyle.CT_ItemViewItem: lambda: (
                tree_row_size(base, layout_scale(widget))
                if isinstance(widget, QTreeView) and (widget.rootIsDecorated() or layout_scale(widget) == 1.25)
                else base
            ),
            QStyle.CT_ComboBox: lambda: QSize(base.width(), max(option.fontMetrics.height() + 8, FIELD_HEIGHT)),
            QStyle.CT_SpinBox: lambda: QSize(base.width(), max(base.height(), FIELD_HEIGHT)),
            QStyle.CT_PushButton: lambda: push_button_size(option, base),
            QStyle.CT_ToolButton: lambda: tool_button_size(base, captioned(option, widget)),
            QStyle.CT_MenuBar: lambda: menu_bar_size(base, layout_scale(widget) if widget else 1),
            QStyle.CT_MenuBarItem: lambda: menu_title_size(base, layout_scale(widget) if widget else 1),
        }
        return adjusters.get(contents_type, lambda: base)()


def menu_item_size(option, base):
    is_separator = option.menuItemType == option.MenuItemType.Separator
    return QSize(base.width(), {True: MENU_SEPARATOR_HEIGHT, False: MENU_ROW_HEIGHT}[is_separator])


def push_button_size(option, base):
    has_caption = bool(getattr(option, "text", ""))
    return QSize(max(base.width(), 75 if has_caption else 0), max(base.height(), 23))
