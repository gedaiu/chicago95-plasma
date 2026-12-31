"""The Windows XP two-column Start menu, drawn with QPainter at 1x.

Measured from tests/references/xpdesktop.png, box (0,93)-(380,570), 380x477, coordinates below are
inside that box (xpstartmenu.png is a 282px downscale and is not used for pixels):

  header            rows 0..63, a top bevel and vertical gradient (HEADER_BEVEL_STOPS, HEADER_STOPS)
  orange rule       rows 64..65, a horizontal gradient (RULE_STOPS)
  left column       white, x 2..189, rows 66..435 (370 rows)
  divider           x=190, #95BDEE, rows 66..435 (palette.py's x=198 and #B5BDCC are a text pixel, not the divider)
  right column      #D3E5FA, x 191..377, with a fade to #A6C2E6 at its right edge (RIGHT_FADE_STOPS)
  outer edges       x=0 and x=379 #1854C2; the header's and the footer's side shading are HEADER_SHADES and
                    FOOTER_LEFT_SHADES, FOOTER_RIGHT_SHADE_STOPS; x=1 a vertical gradient beside the header
                    (HEADER_LEFT_LINE_STOPS), #91A4DA and x=378 #2B6DD1 beside the body, #396FC2 and x=379 #2657B8
                    beside the rule, and vertical gradients beside the footer (FOOTER_*_LINE_STOPS)
  header row 63     #1969D0 over x 2..36, #1B6BD1 from x=43, darkening from x=347 to #1765CA at x=378
                    (HEADER_BOTTOM_LINE_STOPS, HEADER_BOTTOM_LINE_END_STOPS); columns 54..83 are #1C6BD1 in the
                    capture, a level this leaves out
  footer            row 436 #1865CD under the programs, #2773D3 under the divider, #1B69CE under the places;
                    rows 437..476 a vertical gradient (FOOTER_STOPS) with side shading
                    (FOOTER_LEFT_SHADES, FOOTER_RIGHT_SHADE_STOPS)
  corners           top corners are circular arcs of CORNER_RADIUS; bottom square
  avatar            frame 52x52 at (7,6), 2px #CCD6EB; picture 48x48 at (9,8)
  user name         14 point Franklin Gothic Medium smoothed in grey levels, ink x 68..122, rows 24..36
  pinned rows       32px icon at x=10, tops 70 and 110 (pitch 40), icon 4px below the row top, text x=46,
                    title baseline 18px and subtitle baseline 31px below the row top
  separators        left rows 155 and 400, a horizontal fade white, #D3D3C8, white over x 15..185
  most used rows    32px icons, tops 159 + 40 * n (pitch 40), six slots, single-line baseline 23px below the top;
                    a title wider than its row wraps to two lines, baselines 17px and 30px below the top
  All Programs      row 402..435, text x=46 on baseline 21px below the top, green arrow 16x24 at (129,407), 11px
                    after the title's advance
  right rows        the SP3 capture's eleven: 24px icon at x=198 3px below the row top, text x=226, pitch 30, tops
                    70, 100, 130, 160, 190 (bold #0A246A), 228, 258, 288 (regular), 326, 356, 386 (regular);
                    baseline 19px below the top, a wrapped title's baselines 13px and 26px below it
  right separators  rows 225 (#81B6FF at the centre, x 219..352) and 226 (#EDEDED), and 323 and 324
  submenu arrow     4x7 triangle over x 365..368, rows 111..117 in My Recent Documents
  footer buttons    24px icons at y=444; Log Off icon x=176 and text x=204, Turn Off Computer icon x=251 and
                    text x=279, its advance ending before x=370, 11px between a title's advance and the next icon,
                    plain white text on a baseline 16px below the icon top
  text              Tahoma 11px unsmoothed and unkerned, as GDI sets it: #373738 on the left, #0A246A on the right
  avatar shadow     black, 23%, 17%, 8.5% and 3% on the four pixels right of and below the frame, from 6px in

Fitted gradients, to the luna.msstyles bitmaps (tests/luna/luna_sprites.py; positions are pixels in the box, colours
"#RRGGBB" or "#AARRGGBB"), each reduced to the fewest linear stops that stay within 5 per channel; the header's
and the footer's centre columns are instead within 1 and 3 of themes/winxp/start-menu.png, whose footer is dithered:

  HEADER_STOPS            StartPanel.UserPane (StartUserPanel.bmp) centre columns, bitmap rows 1..62 as box rows 0..61
  HEADER_SHADES           themes/winxp/start-menu.png rows 0..62 less its centre column, columns 2..66 outside the
                          avatar and 320..378: flat colours whose alpha is a horizontal profile times a vertical one,
                          fitted by least squares. On the left a dark shade, the frame's highlight and the glow under
                          the top edge, which keeps its 56 columns on every row and so is no ellipse; on the right
                          the edge shade, which starts at column 334, and the darker top corner over rows 0..20
  RULE_STOPS              StartPanel.ProgList and StartPanel.PlacesList row 1 (x 2..189 and 190..), the bitmaps
                          stretched to their column, within 1.5 of the capture's row 64
  FOOTER_STOPS            StartPanel.Logoff (StartPanelLogoffBackground.bmp) centre columns, bitmap rows 0..38 as box
                          rows 437..475
  FOOTER_LEFT_SHADES      themes/winxp/start-menu.png columns 2..51 less column 100, fitted like HEADER_SHADES
  FOOTER_RIGHT_SHADE_STOPS
                          the bitmap's outer columns as one flat colour at a horizontal alpha profile, fitted by
                          random-perturbation hill climbing for the fewest pixels more than 12 off
  RIGHT_FADE_STOPS        StartPanel.PlacesList row 3, columns 372..377
CORNER_RADIUS             a circle tangent to both edges whose cut matches the reference's 3, 2, 1, 1 transparent
                          pixels on rows 0..3 of the top corners
"""

import getpass
import importlib.util
import json
import math
import os
import weakref
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import chicago95lunaoriginals as originals
import chicago95ui
from chicago95explorer import blended, image_list_blend
from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QFontMetrics,
    QFontMetricsF,
    QIcon,
    QIconEngine,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget

PALETTE_CANDIDATES = (
    Path(__file__).resolve().with_name("chicago95lunapalette.py"),
    Path(__file__).resolve().parents[1] / "palette.py",
)
_palette_spec = importlib.util.spec_from_file_location(
    "luna_palette", next(path for path in PALETTE_CANDIDATES if path.is_file())
)
_palette_module = importlib.util.module_from_spec(_palette_spec)
_palette_spec.loader.exec_module(_palette_module)
START_MENU_PALETTE = _palette_module.PALETTE["start_menu"]

WIDTH = 380
HEADER_HEIGHT = 64
RULE_HEIGHT = 2
BODY_TOP = HEADER_HEIGHT + RULE_HEIGHT
FOOTER_HEIGHT = 41
LEFT_COLUMN = QRect(2, BODY_TOP, 188, 370)
DIVIDER_X = 190
RIGHT_COLUMN = QRect(191, BODY_TOP, 187, 370)
HEIGHT = BODY_TOP + LEFT_COLUMN.height() + FOOTER_HEIGHT
FOOTER_TOP = HEIGHT - FOOTER_HEIGHT

ROW_PITCH_LEFT = 40
ROW_PITCH_RIGHT = 30
MOST_USED_SLOTS = 6
PINNED_TOP = 70
MOST_USED_TOP = 159
LEFT_SEPARATOR_ROWS = (155, 400)
ALL_PROGRAMS_RECT = QRect(2, 402, 188, 34)
ALL_PROGRAMS_POPUP_X = 130
ALL_PROGRAMS_ARROW_GAP = 11
SUBMENU_HOVER_MS = 800  # measured on XP SP3 for All Programs and My Recent Documents
RIGHT_ROW_TOPS = [70, 100, 130, 160, 190, 228, 258, 288, 326, 356, 386]
RIGHT_BOLD_ROWS = 5
RIGHT_SEPARATOR_ROWS = (225, 323)
FOOTER_ICON_TOP = 444
FOOTER_TEXT_END = 370
FOOTER_BUTTON_GAP = 11
TEXT_MARGIN = 4

OUTER_EDGE = QColor("#1854C2")
FOOTER_LINE = QColor("#1865CD")
FOOTER_LINE_DIVIDER = QColor("#2773D3")
FOOTER_LINE_PLACES_STOPS = [(191, "#1B69CE"), (373, "#1B69CE"), (377, "#1865C9")]
HOVER_FILL = QColor("#316AC5")
LEFT_TEXT = QColor("#373738")
SUBTITLE_TEXT = QColor("#808080")
RIGHT_TEXT = QColor("#0A246A")
WHITE = QColor("#FFFFFF")
HEADER_BEVEL_STOPS = [
    (0, "#66A2E7"),
    (1, "#74ABE8"),
    (2, "#3980D9"),
    (3, "#1A69D2"),
]
HEADER_STOPS = [
    HEADER_BEVEL_STOPS[-1],
    (4, "#1666CE"),
    (8, "#0E60CB"),
    (11, "#0C5FCB"),
    (18, "#1063CD"),
    (23, "#1668D0"),
    (28, "#1A6CD2"),
    (30, "#1B6DD4"),
    (36, "#2173DA"),
    (39, "#2577DC"),
    (49, "#3383E5"),
    (57, "#408CE8"),
    (61, "#4792EC"),
    (62, "#4792EC"),
]
HEADER_BOTTOM_LINE_STOPS = [
    (2, "#1969D0"),
    (36, "#1969D0"),
    (43, "#1B6BD1"),
    (347, "#1B6BD1"),
    (356, "#1B6ACF"),
    (373, "#1B6ACF"),
]
# Its own gradient: one over the whole row has under three table entries a pixel and misses the last colour.
HEADER_BOTTOM_LINE_END_STOPS = [(373, "#1B6ACF"), (376, "#1967CD"), (378, "#1765CA")]
HEADER_LEFT_LINE_STOPS = [
    (2, "#5183D3"),
    (3, "#4B7FD1"),
    (4, "#658AD4"),
    (6, "#5F80D0"),
    (9, "#6A88D3"),
    (12, "#708DD5"),
    (22, "#6E8DD6"),
    (40, "#7191D8"),
    (63, "#7997DB"),
]
RULE_STOPS = [
    (2, "#FFFFFF"),
    (36, "#FFFFFF"),
    (49, "#FFF5EC"),
    (65, "#FFE2C8"),
    (108, "#FFA652"),
    (123, "#FF9530"),
    (138, "#FF8A1B"),
    (150, "#FF8716"),
    (174, "#FF8A1B"),
    (189, "#FF8F25"),
    (190, "#F88A24"),
    (191, "#FC8D25"),
    (215, "#F89539"),
    (251, "#F1A661"),
    (327, "#DECEC3"),
    (347, "#D9D7D8"),
    (362, "#CFD5DF"),
    (373, "#CED5DF"),
    (374, "#CBD3DF"),
    (375, "#C4CEDC"),
    (376, "#B9C6D8"),
    (377, "#ABBAD3"),
]
RULE_RIGHT_LINE = QColor("#396FC2")
RULE_RIGHT_EDGE = QColor("#2657B8")
FOOTER_STOPS = [
    (FOOTER_TOP + 1 + row, colour)
    for row, colour in (
        (0, "#438BE3"),
        (7, "#3E89E3"),
        (15, "#307FE3"),
        (17, "#2A7BE2"),
        (21, "#2274DE"),
        (25, "#1B6FDC"),
        (28, "#176CDA"),
        (32, "#1367D5"),
        (35, "#1164D1"),
        (36, "#1062CF"),
        (37, "#0F60CC"),
        (39, "#0C56C0"),
    )
]
RIGHT_FADE_STOPS = [
    (372, "#D3E5FA"),
    (373, "#D2E4FA"),
    (374, "#CFE2F8"),
    (375, "#C5DAF4"),
    (376, "#B8D0EE"),
    (377, "#A6C2E6"),
]


@dataclass(frozen=True)
class Shade:
    """A flat colour whose alpha, of 255, is a profile across the columns times a profile down the rows."""

    colour: str
    across: tuple
    down: tuple


HEADER_SHADES = (
    Shade(
        "#034CCE",
        ((2, 118), (3, 129), (6, 171), (10, 183), (15, 118), (21, 63), (28, 18), (36, 0)),
        ((0, 221), (3, 236), (6, 243), (30, 255), (62, 223)),
    ),
    Shade(
        "#A4A9DB",
        ((2, 151), (3, 126), (4, 102), (5, 77), (6, 58), (7, 48), (8, 36), (9, 27), (10, 23), (12, 0)),
        ((0, 93), (1, 164), (2, 255), (3, 255), (4, 241), (5, 232), (6, 245), (30, 230), (62, 224)),
    ),
    Shade(
        "#FEFFF3",
        ((2, 31), (4, 74), (6, 101), (8, 112), (12, 111), (16, 96), (25, 71), (35, 32), (44, 13), (58, 3)),
        ((0, 245), (1, 255), (2, 154), (3, 76), (4, 43), (5, 32), (6, 15), (8, 0)),
    ),
    Shade(
        "#072266",
        ((334, 0), (346, 1), (356, 8), (364, 19), (368, 24), (372, 26), (374, 29), (376, 49), (377, 65), (378, 80)),
        ((0, 247), (4, 255), (30, 239), (62, 198)),
    ),
    Shade(
        "#03489C",
        ((334, 0), (346, 2), (356, 0), (364, 27), (368, 56), (372, 89), (375, 112), (378, 94)),
        ((0, 255), (1, 217), (2, 192), (3, 230), (4, 253), (8, 188), (12, 94), (16, 44), (20, 0)),
    ),
)
FOOTER_LEFT_SHADES = (
    Shade(
        "#0037C6",
        ((2, 81), (3, 77), (5, 94), (7, 113), (9, 105), (12, 92), (15, 80), (22, 50), (31, 19), (40, 3), (48, 0)),
        ((437, 196), (447, 214), (457, 211), (467, 227), (476, 255)),
    ),
    Shade(
        "#9766B0",
        ((2, 60), (3, 44), (4, 28), (5, 22), (6, 14), (8, 0)),
        ((437, 93), (447, 140), (457, 212), (467, 255), (476, 169)),
    ),
)
FOOTER_RIGHT_SHADE_STOPS = [
    (350, "#000A1943"),
    (366, "#060A1943"),
    (370, "#0B0A1943"),
    (375, "#1F0A1943"),
    (377, "#320A1943"),
]
CORNER_RADIUS = 6
BODY_LEFT_LINE = QColor("#91A4DA")
ALL_PROGRAMS_LEFT_LINE = (QRect(1, 407, 1, 29), QColor("#738BD0"))
BODY_RIGHT_LINE = QColor("#2B6DD1")
FOOTER_LEFT_LINE_STOPS = [
    (FOOTER_TOP, "#506CC4"),
    (FOOTER_TOP + 1, "#4D69C2"),
    (FOOTER_TOP + 21, "#3956B8"),
    (FOOTER_TOP + 35, "#324EB4"),
    (HEIGHT - 1, "#1D3AAB"),
]
FOOTER_RIGHT_LINE_STOPS = [
    (FOOTER_TOP, "#1763C8"),
    (FOOTER_TOP + 1, "#2E69BF"),
    (FOOTER_TOP + 10, "#2E69BF"),
    (FOOTER_TOP + 19, "#1B60BF"),
    (HEIGHT - 1, "#0B4CAA"),
]
FOOTER_RIGHT_EDGE_STOPS = [(FOOTER_TOP, "#1854C2"), (FOOTER_TOP + 1, "#205EC9"), (HEIGHT - 1, "#1654C1")]
DIVIDER_COLOUR = QColor("#95BDEE")
LEFT_SEPARATOR_COLOUR = QColor("#D3D3C8")
LEFT_SEPARATOR_STOPS = [
    (16, "#FFFFFF"),
    (18, "#FEFEFE"),
    (45, "#E0E0D8"),
    (61, "#D6D6CC"),
    (85, LEFT_SEPARATOR_COLOUR),
    (125, "#D4D4C9"),
    (144, "#DBDBD2"),
    (159, "#E9E9E4"),
    (176, "#FDFDFD"),
    (179, "#FFFFFF"),
]
LEFT_SEPARATOR_GLINT = (QRect(18, 1, 160, 1), QColor("#FEFEFE"))
RIGHT_SEPARATOR_COLOURS = (QColor("#81B6FF"), QColor("#EDEDED"))
RIGHT_SEPARATOR_STOPS = (
    [
        (219, "#B9D6FC"),
        (228, "#A5CAFD"),
        (240, "#90BFFE"),
        (254, "#85B8FF"),
        (271, RIGHT_SEPARATOR_COLOURS[0]),
        (310, "#82B6FF"),
        (328, "#8BBCFE"),
        (338, "#98C3FE"),
        (348, "#ABCEFC"),
        (352, "#B5D3FC"),
    ],
    [
        (219, "#DBE7F6"),
        (237, "#E6EAF0"),
        (255, "#EBECED"),
        (305, RIGHT_SEPARATOR_COLOURS[1]),
        (332, "#E8EBEF"),
        (348, "#DFE8F3"),
        (352, "#DCE7F5"),
    ],
)

# XP's own panels and lines at 100%, on the box above; the first one starts a row over it.
ORIGINAL_PANELS = {
    "start-user": QRect(0, -1, WIDTH, 64),
    "start-programs": QRect(0, 63, 190, 344),
    "start-places": QRect(190, 63, 190, 374),
    "start-more": QRect(0, 407, 190, 30),
    "start-log-off": QRect(0, 437, WIDTH, 40),
}
ORIGINAL_LINES = (
    ("start-programs-line", QRect(12, 0, 172, 2), LEFT_SEPARATOR_ROWS, (255, 255, 255)),
    ("start-places-line", QRect(219, 0, 134, 2), RIGHT_SEPARATOR_ROWS, (211, 229, 250)),
)

AVATAR_FRAME = QRect(7, 6, 52, 52)
AVATAR_PICTURE = QRect(9, 8, 48, 48)
ORIGINAL_USER_FRAME = QRect(1, 0, 62, 62)  # with its shadow and the clear room at its left and top
AVATAR_SHADOW_CORE = AVATAR_FRAME.adjusted(6, 6, 1, 1)
AVATAR_SHADOW_LAYERS = (18, 24, 14, 8)  # black alphas, the core then each ring a pixel wider: 23%, 17%, 8.5%, 3%
USER_NAME_X = 67
TEXT_PIXELS = 11

BROWSER_CATEGORY = "WebBrowser"
MAIL_CATEGORY = "Email"
RIGHT_ITEMS = [
    ("My Documents", "folder-documents", "my_documents"),
    ("My Recent Documents", "document-open-recent", None),
    ("My Pictures", "folder-pictures", "my_pictures"),
    ("My Music", "folder-music", "my_music"),
    ("My Computer", "computer", "my_computer"),
    ("Control Panel", "preferences-system", "control_panel"),
    ("Set Program Access and Defaults", "preferences-desktop-default-applications", "defaults"),
    ("Printers and Faxes", "printer", "printers"),
    ("Help and Support", "help-contents", "help"),
    ("Search", "system-search", "search"),
    ("Run...", "system-run", "run"),
]
FOOTER_ITEMS = [("Log Off", "system-log-out", "log_off"), ("Turn Off Computer", "system-shutdown", "shut_down")]
# The titles' access keys, shown once the menu is driven from the keyboard.
ACCESS_KEYS = {
    "My Recent Documents": "D",
    "Control Panel": "C",
    "Help and Support": "H",
    "Search": "S",
    "Run...": "R",
    "All Programs": "P",
    "Log Off": "L",
    "Turn Off Computer": "u",
}
COMMAND_NAMES = [name for _text, _icon, name in RIGHT_ITEMS + FOOTER_ITEMS if name]


@dataclass(frozen=True)
class NameFace:
    family: str
    pixels: int
    weight: QFont.Weight
    stretch: int
    baseline: int


# The guest's 14 point Franklin Gothic Medium; Setup's Libre Franklin is wider, lighter and taller, so it is set
# semibold at 93% and a pixel smaller for the same 10px x-height and ink x 68..122; Trebuchet where neither is here.
USER_NAME_FACES = (
    NameFace("Franklin Gothic Medium", 19, QFont.Normal, 100, 37),
    NameFace("Libre Franklin", 18, QFont.DemiBold, 93, 37),
    NameFace("Trebuchet MS", 17, QFont.Bold, 100, 37),
)


@dataclass(frozen=True)
class RowLook:
    icon_size: QSize
    icon_offset: QPoint
    text_x: int
    baseline: int
    subtitle_baseline: int
    colour: QColor
    highlights: bool = True
    wrapped_baselines: tuple[int, ...] = ()


LEFT_LOOK = RowLook(QSize(32, 32), QPoint(8, 3), 44, 23, 31, LEFT_TEXT, wrapped_baselines=(17, 30))
PINNED_LOOK = RowLook(QSize(32, 32), QPoint(8, 4), 44, 18, 31, LEFT_TEXT)
ALL_PROGRAMS_LOOK = RowLook(QSize(16, 24), QPoint(0, 5), 44, 21, 21, LEFT_TEXT)
RIGHT_LOOK = RowLook(QSize(24, 24), QPoint(6, 3), 34, 19, 19, RIGHT_TEXT, wrapped_baselines=(13, 26))
FOOTER_LOOK = RowLook(QSize(24, 24), QPoint(0, 0), 28, 16, 16, WHITE, highlights=False)


class ImageListIcon(QIcon):
    """An icon with its pictures by size, for the image lists' blending: a QPixmap would round their soft colours."""

    def __init__(self, icon, pictures):
        super().__init__(icon)
        self.pictures = pictures


@dataclass
class Row:
    rect: QRect
    text: str
    subtitle: str
    icon: QIcon
    bold: bool
    action: object
    submenu: object
    look: RowLook
    original_icons: dict = field(default_factory=dict)


def ui_font(bold=False):
    font = QFont("Tahoma")
    font.setPixelSize(TEXT_PIXELS)
    font.setBold(bold)
    if chicago95ui.window_scale() != 1:
        font.setStyleStrategy(QFont.PreferAntialias)
        return font
    # XP draws its 8-point Tahoma unsmoothed on the pixel grid at 96 DPI, and GDI applies no kerning pairs.
    chicago95ui.font_rendering(font, QFont.NoAntialias)
    font.setHintingPreference(QFont.PreferFullHinting)
    font.setKerning(False)
    return font


def user_name_face():
    return next((face for face in USER_NAME_FACES if QFontDatabase.hasFamily(face.family)), USER_NAME_FACES[-1])


def header_name_font(face):
    """Smoothed in grey levels, as XP's standard smoothing does."""
    font = QFont(face.family)
    font.setPixelSize(face.pixels)
    font.setWeight(face.weight)
    font.setStretch(face.stretch)
    font.setStyleStrategy(QFont.PreferAntialias | QFont.NoSubpixelAntialias)
    return font


def root_menu_height(apps=None, recent=None):
    return HEIGHT


def first_with_category(apps, category):
    return next((app for app in apps if category in app["categories"]), None)


def most_used(apps, usage, excluded):
    candidates = [app for app in apps if app not in excluded]
    counted = sorted((app for app in candidates if usage.get(app["path"], 0) > 0), key=lambda app: -usage[app["path"]])
    unused = [app for app in candidates if app not in counted]
    return (counted + unused)[:MOST_USED_SLOTS]


def read_usage(path):
    if path is None or not Path(path).exists():
        return {}
    return json.loads(Path(path).read_text())


def write_usage(path, usage):
    if path is None:
        return
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(usage))


def left_rows(apps, usage, icon, launch_app):
    pinned = [
        ("Internet", first_with_category(apps, BROWSER_CATEGORY)),
        ("E-mail", first_with_category(apps, MAIL_CATEGORY)),
    ]
    pinned = [(title, app) for title, app in pinned if app is not None]
    rows = [
        Row(
            QRect(LEFT_COLUMN.left(), PINNED_TOP + ROW_PITCH_LEFT * index, LEFT_COLUMN.width(), ROW_PITCH_LEFT),
            title, app["name"], icon(app), True, lambda app=app: launch_app(app), None, PINNED_LOOK,
        )
        for index, (title, app) in enumerate(pinned)
    ]  # fmt: skip
    frequent = most_used(apps, usage, [app for _title, app in pinned])
    rows += [
        Row(
            QRect(LEFT_COLUMN.left(), MOST_USED_TOP + ROW_PITCH_LEFT * index, LEFT_COLUMN.width(), ROW_PITCH_LEFT),
            app["name"], "", icon(app), False, lambda app=app: launch_app(app), None, LEFT_LOOK,
        )
        for index, app in enumerate(frequent)
    ]  # fmt: skip
    return rows


def all_programs_row(fill_menu):
    return Row(ALL_PROGRAMS_RECT, "All Programs", "", green_arrow_icon(), True, None, fill_menu, ALL_PROGRAMS_LOOK)


def right_rows(icon, run_command, fill_recent_menu):
    rows = []
    for index, (text, icon_name, command_name) in enumerate(RIGHT_ITEMS):
        rect = QRect(RIGHT_COLUMN.left() + 1, RIGHT_ROW_TOPS[index], 181, ROW_PITCH_RIGHT)
        action = (lambda name=command_name: run_command(name)) if command_name else None
        submenu = None if command_name else fill_recent_menu
        rows.append(Row(rect, text, "", icon(icon_name), index < RIGHT_BOLD_ROWS, action, submenu, RIGHT_LOOK))
    return rows


def footer_rows(icon, run_command, metrics):
    rows = []
    right = FOOTER_TEXT_END
    for text, icon_name, command_name in reversed(FOOTER_ITEMS):
        width = FOOTER_LOOK.text_x + math.ceil(metrics.horizontalAdvance(text))
        rect = QRect(right - width, FOOTER_ICON_TOP, width, FOOTER_LOOK.icon_size.height())
        rows.append(
            Row(rect, text, "", icon(icon_name), False, lambda name=command_name: run_command(name), None, FOOTER_LOOK)
        )
        right -= width + FOOTER_BUTTON_GAP
    return rows[::-1]


ARROW_DESIGN = QSize(16, 24)  # the original's arrow box; the arrow is drawn at the screen's resolution from it


def paint_green_arrow(painter, rect):
    """The All Programs arrow, a shaded green triangle in the 16x24 design box, scaled to rect as vector paths."""
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.translate(rect.x(), rect.y())
    painter.scale(rect.width() / ARROW_DESIGN.width(), rect.height() / ARROW_DESIGN.height())
    gradient = QRadialGradient(QPointF(4.8, 7.8), 11)
    gradient.setColorAt(0, QColor("#C0E9C0"))
    gradient.setColorAt(0.45, QColor("#85D785"))
    gradient.setColorAt(1, QColor("#00B400"))
    path = QPainterPath()
    path.moveTo(0.5, 2.5)
    path.quadTo(0.5, 0, 2.5, 1.5)
    path.lineTo(14.2, 10.5)
    path.quadTo(15.9, 12, 14.2, 13.5)
    path.lineTo(2.5, 22.5)
    path.quadTo(0.5, 24, 0.5, 21.5)
    path.closeSubpath()
    painter.fillPath(path, gradient)
    painter.setPen(QPen(QColor(0, 180, 0, 130), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.save()
    painter.setClipPath(path)
    painter.drawPath(path)
    painter.restore()
    painter.setPen(QPen(QColor("#207420"), 1, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.drawPath(path)
    painter.restore()


class GreenArrowEngine(QIconEngine):
    def paint(self, painter, rect, _mode, _state):
        paint_green_arrow(painter, rect)

    def scaledPixmap(self, size, _mode, _state, scale):  # noqa: N802
        pixmap = QPixmap(round(size.width() * scale), round(size.height() * scale))
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        paint_green_arrow(painter, QRect(0, 0, pixmap.width(), pixmap.height()))
        painter.end()
        pixmap.setDevicePixelRatio(scale)
        return pixmap

    def pixmap(self, size, mode, state):
        return self.scaledPixmap(size, mode, state, 1.0)

    def clone(self):
        return GreenArrowEngine()


def green_arrow_icon():
    return QIcon(GreenArrowEngine())


def rounded_top_outline():
    radius = CORNER_RADIUS
    outline = QPainterPath()
    outline.moveTo(0, HEIGHT)
    outline.lineTo(0, radius)
    outline.arcTo(0, 0, 2 * radius, 2 * radius, 180, -90)
    outline.lineTo(WIDTH - radius, 0)
    outline.arcTo(WIDTH - 2 * radius, 0, 2 * radius, 2 * radius, 90, -90)
    outline.lineTo(WIDTH, HEIGHT)
    outline.closeSubpath()
    return outline


def corner_cutouts():
    window = QPainterPath()
    window.addRect(0, 0, WIDTH, HEIGHT)
    return window.subtracted(rounded_top_outline())


def stops_gradient(start, end, stops, vertical=False):
    first, last = start + 0.5, end + 0.5
    gradient = QLinearGradient(0, first, 0, last) if vertical else QLinearGradient(first, 0, last, 0)
    for position, colour in stops:
        gradient.setColorAt((position - start) / (end - start), QColor(colour))
    return gradient


def alpha_stops(colour, profile):
    return [(position, QColor(colour.red(), colour.green(), colour.blue(), alpha)) for position, alpha in profile]


def paint_shade(painter, shade):
    """The colour at its profile across, cut by its profile down on a layer of the device's own resolution."""
    left, right = shade.across[0][0], shade.across[-1][0]
    top, bottom = shade.down[0][0], shade.down[-1][0]
    rect = QRect(left, top, right - left + 1, bottom - top + 1)
    scale = painter.device().devicePixelRatioF()
    layer = QImage(
        math.ceil(rect.width() * scale), math.ceil(rect.height() * scale), QImage.Format_ARGB32_Premultiplied
    )
    layer.setDevicePixelRatio(scale)
    layer.fill(Qt.transparent)
    cut = QPainter(layer)
    cut.translate(-rect.topLeft())
    cut.fillRect(rect, stops_gradient(left, right, alpha_stops(QColor(shade.colour), shade.across)))
    cut.setCompositionMode(QPainter.CompositionMode_DestinationIn)
    cut.fillRect(rect, stops_gradient(top, bottom, alpha_stops(QColor(Qt.black), shade.down), vertical=True))
    cut.end()
    painter.drawImage(rect.topLeft(), layer)


def paint_side_lines(painter, top, bottom, left_colour, right_colour, right_edge=OUTER_EDGE):
    painter.fillRect(0, top, 1, bottom - top, OUTER_EDGE)
    painter.fillRect(WIDTH - 1, top, 1, bottom - top, right_edge)
    painter.fillRect(1, top, 1, bottom - top, left_colour)
    painter.fillRect(WIDTH - 2, top, 1, bottom - top, right_colour)


def footer_line_gradient(stops):
    return stops_gradient(FOOTER_TOP, HEIGHT - 1, stops, vertical=True)


def paint_header(painter):
    bevel_end = HEADER_BEVEL_STOPS[-1][0]
    painter.fillRect(0, 0, WIDTH, HEADER_HEIGHT, stops_gradient(bevel_end, HEADER_HEIGHT - 2, HEADER_STOPS, True))
    painter.fillRect(
        QRectF(0, 0, WIDTH, bevel_end + 0.5), stops_gradient(0, bevel_end, HEADER_BEVEL_STOPS, vertical=True)
    )
    for shade in HEADER_SHADES:
        paint_shade(painter, shade)
    paint_stops_row(painter, HEADER_HEIGHT - 1, HEADER_BOTTOM_LINE_STOPS)
    paint_stops_row(painter, HEADER_HEIGHT - 1, HEADER_BOTTOM_LINE_END_STOPS)
    painter.fillRect(1, 2, 1, HEADER_HEIGHT - 2, stops_gradient(2, HEADER_HEIGHT - 1, HEADER_LEFT_LINE_STOPS, True))
    painter.fillRect(0, 0, 1, HEADER_HEIGHT, OUTER_EDGE)
    painter.fillRect(WIDTH - 1, 0, 1, HEADER_HEIGHT, OUTER_EDGE)
    painter.fillRect(0, HEADER_HEIGHT, WIDTH, RULE_HEIGHT, stops_gradient(2, 377, RULE_STOPS))
    paint_side_lines(painter, HEADER_HEIGHT, BODY_TOP, BODY_LEFT_LINE, RULE_RIGHT_LINE, RULE_RIGHT_EDGE)


def paint_body(painter):
    painter.fillRect(LEFT_COLUMN, QColor(START_MENU_PALETTE["left_column"]))
    painter.fillRect(DIVIDER_X, BODY_TOP, 1, LEFT_COLUMN.height(), DIVIDER_COLOUR)
    painter.fillRect(RIGHT_COLUMN, QColor(START_MENU_PALETTE["right_column"]))
    painter.fillRect(372, BODY_TOP, 6, LEFT_COLUMN.height(), stops_gradient(372, 378, RIGHT_FADE_STOPS))
    paint_side_lines(painter, BODY_TOP, FOOTER_TOP, BODY_LEFT_LINE, BODY_RIGHT_LINE)
    painter.fillRect(*ALL_PROGRAMS_LEFT_LINE)


def paint_footer(painter):
    painter.fillRect(0, FOOTER_TOP, WIDTH, 1, FOOTER_LINE)
    painter.fillRect(DIVIDER_X, FOOTER_TOP, 1, 1, FOOTER_LINE_DIVIDER)
    paint_stops_row(painter, FOOTER_TOP, FOOTER_LINE_PLACES_STOPS)
    footer = QRect(0, FOOTER_TOP + 1, WIDTH, HEIGHT - FOOTER_TOP - 1)
    painter.fillRect(footer, stops_gradient(FOOTER_TOP + 1, HEIGHT - 1, FOOTER_STOPS, vertical=True))
    for shade in FOOTER_LEFT_SHADES:
        paint_shade(painter, shade)
    painter.fillRect(350, footer.top(), 28, footer.height(), stops_gradient(350, 378, FOOTER_RIGHT_SHADE_STOPS))
    paint_side_lines(
        painter,
        FOOTER_TOP,
        HEIGHT,
        footer_line_gradient(FOOTER_LEFT_LINE_STOPS),
        footer_line_gradient(FOOTER_RIGHT_LINE_STOPS),
        footer_line_gradient(FOOTER_RIGHT_EDGE_STOPS),
    )


def paint_panels(painter):
    if not originals.applies(painter):
        paint_header(painter)
        paint_body(painter)
        paint_footer(painter)
        return
    for name, rect in ORIGINAL_PANELS.items():
        originals.paint(painter, rect, name)


def paint_stops_row(painter, row, stops):
    first, last = stops[0][0], stops[-1][0]
    painter.fillRect(first, row, last - first + 1, 1, stops_gradient(first, last, stops))


def paint_separators(painter):
    if originals.applies(painter):
        for name, line, rows, surface in ORIGINAL_LINES:
            for row in rows:
                originals.paint(painter, line.translated(0, row), name, surface=surface)
        return
    glint, glint_colour = LEFT_SEPARATOR_GLINT
    for row in LEFT_SEPARATOR_ROWS:
        paint_stops_row(painter, row, LEFT_SEPARATOR_STOPS)
        painter.fillRect(glint.translated(0, row), glint_colour)
    for row in RIGHT_SEPARATOR_ROWS:
        for offset, stops in enumerate(RIGHT_SEPARATOR_STOPS):
            paint_stops_row(painter, row + offset, stops)


def paint_avatar_shadow(painter):
    """The frame's soft shadow: translucent rounded rects, each a pixel wider, shown only outside the frame."""
    outside = QPainterPath()
    outside.addRect(QRectF(0, 0, WIDTH, HEADER_HEIGHT))
    frame = QPainterPath()
    frame.addRect(QRectF(AVATAR_FRAME))
    painter.save()
    painter.setClipPath(outside.subtracted(frame))
    painter.setPen(Qt.NoPen)
    for growth, alpha in enumerate(AVATAR_SHADOW_LAYERS):
        painter.setBrush(QColor(0, 0, 0, alpha))
        layer = QRectF(AVATAR_SHADOW_CORE).adjusted(-growth, -growth, growth, growth)
        painter.drawRoundedRect(layer, growth + 1, growth + 1)
    painter.restore()


@lru_cache(maxsize=1)
def original_user_frame():
    return originals.image_over(original_backdrop().copy(ORIGINAL_USER_FRAME), "user-frame")


def paint_avatar(painter, picture):
    if originals.applies(painter):
        painter.drawImage(ORIGINAL_USER_FRAME.topLeft(), original_user_frame())
        painter.drawPixmap(AVATAR_PICTURE, picture)
        return
    painter.setRenderHint(QPainter.Antialiasing)
    paint_avatar_shadow(painter)
    painter.setPen(QPen(QColor("#CCD6EB"), 2))
    painter.setBrush(Qt.NoBrush)
    left, top, width, height = AVATAR_FRAME.adjusted(1, 1, -1, -1).getRect()
    right, bottom = left + width, top + height
    # The straight edges of the XP frame start five pixels in and end four pixels in.
    outline = QPainterPath()
    outline.moveTo(left + 5, top)
    outline.arcTo(right - 8, top, 8, 10, 90, -90)
    outline.arcTo(right - 8, bottom - 8, 8, 8, 0, -90)
    outline.arcTo(left, bottom - 8, 10, 8, 270, -90)
    outline.arcTo(left, top, 10, 10, 180, -90)
    outline.closeSubpath()
    painter.drawPath(outline)
    painter.drawPixmap(AVATAR_PICTURE, picture)
    painter.setRenderHint(QPainter.Antialiasing, False)


def paint_user_name(painter, name):
    face = user_name_face()
    origin = QPoint(USER_NAME_X, face.baseline)
    painter.setFont(header_name_font(face))
    shadow = QPainterPath()
    shadow.addText(QPointF(origin + QPoint(1, 1)), painter.font(), name)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    for width, alpha in ((4, 24), (2, 36)):
        painter.strokePath(shadow, QPen(QColor(0, 30, 75, alpha), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.fillPath(shadow, QColor(0, 30, 75, 96))
    painter.restore()
    painter.setPen(WHITE)
    painter.drawText(origin, name)


def paint_submenu_arrow(painter, row, colour):
    left = row.rect.right() - 7
    painter.setPen(Qt.NoPen)
    painter.setBrush(colour)
    middle = row.rect.top() + 15
    tip = QPointF(left + 4, middle - 0.5)
    painter.drawPolygon(QPolygonF([QPointF(left, middle - 4), tip, QPointF(left, middle + 3)]))


SUBMENU_ARROW_ROOM = 8  # the arrow's 3 pixels, 4 in from the row's right edge, and a pixel between it and the text


def row_room(row):
    """The width the row's text may take: up to the submenu arrow, else the row's own margin."""
    return (
        row.rect.right()
        + 1
        - (row.rect.left() + row.look.text_x)
        - (SUBMENU_ARROW_ROOM if row.submenu is not None else TEXT_MARGIN)
    )


def row_title(row, metrics, room):
    """The row's text, cut to its room; the footer's two buttons are sized to their text and always show it whole,
    whatever the fonts measure at the screen's scale."""
    return row.text if row.look is FOOTER_LOOK else metrics.elidedText(row.text, Qt.ElideRight, room)


def wrapped_title(text, metrics, room):
    """The words that fit the row, then the rest cut to it."""
    words = text.split(" ")
    fitting = [count for count in range(1, len(words)) if metrics.horizontalAdvance(" ".join(words[:count])) <= room]
    first = max(fitting, default=1)
    return " ".join(words[:first]), metrics.elidedText(" ".join(words[first:]), Qt.ElideRight, room)


def row_lines(row, metrics, room):
    """(baseline, text) of each line of the title: where the look wraps, a title wider than its row takes two."""
    wraps = row.look.wrapped_baselines and " " in row.text and metrics.horizontalAdvance(row.text) > room
    if wraps:
        return list(zip(row.look.wrapped_baselines, wrapped_title(row.text, metrics, room), strict=True))
    return [(row.look.baseline, row_title(row, metrics, room))]


def access_key_index(title):
    key = ACCESS_KEYS.get(title)
    return None if key is None else title.index(key)


def paint_access_key(painter, row, metrics, colour):
    index = access_key_index(row.text)
    if index is None:
        return
    left = row.rect.left() + row.look.text_x + metrics.horizontalAdvance(row.text[:index])
    width = metrics.horizontalAdvance(row.text[index])
    painter.fillRect(QRect(left, row.rect.top() + row.look.baseline + 1, width, 1), colour)


def programs_popup_x(row):
    text_end = row.rect.x() + row.look.text_x + QFontMetrics(ui_font(row.bold)).horizontalAdvance(row.text)
    return max(ALL_PROGRAMS_POPUP_X, text_end + ALL_PROGRAMS_ARROW_GAP + row.look.icon_size.width())


def highlight_rect(row):
    if row.look is ALL_PROGRAMS_LOOK:
        left = row.rect.x() + 4
        return QRect(left, row.rect.y() + 5, programs_popup_x(row) - left, row.rect.height() - 10)
    if row.look is RIGHT_LOOK:
        return row.rect.adjusted(2, 2, 1, -2)
    return row.rect


@lru_cache(maxsize=1)
def original_backdrop():
    backdrop = QImage(WIDTH, HEIGHT, QImage.Format_RGB32)
    painter = QPainter(backdrop)
    paint_panels(painter)
    painter.end()
    return backdrop


def original_icon(row, place, selected):
    if selected not in row.original_icons:
        backdrop = HOVER_FILL if selected else original_backdrop().copy(place)
        picture = row.icon.pictures[place.size().toTuple()]
        row.original_icons[selected] = blended(picture, backdrop, image_list_blend)
    return row.original_icons[selected]


def paint_icon(painter, row, place, selected):
    if originals.applies(painter) and row.look is ALL_PROGRAMS_LOOK:
        surface = (HOVER_FILL if selected else WHITE).getRgb()[:3]
        originals.paint(painter, place, "start-more-arrow", int(selected), surface)
    elif originals.applies(painter) and place.size().toTuple() in getattr(row.icon, "pictures", {}):
        painter.drawImage(place.topLeft(), original_icon(row, place, selected))
    else:
        row.icon.paint(painter, place)


def paint_row(painter, row, hovered, access_keys=False):
    look = row.look
    selected = hovered and look.highlights
    if selected:
        painter.fillRect(highlight_rect(row), HOVER_FILL)
    colour = WHITE if selected else look.colour
    icon_rect = QRect(row.rect.topLeft() + look.icon_offset, look.icon_size)
    if look is ALL_PROGRAMS_LOOK:
        icon_rect.moveLeft(programs_popup_x(row) - icon_rect.width())
    paint_icon(painter, row, icon_rect, selected)
    font = ui_font(row.bold)
    painter.setFont(font)
    text_x = row.rect.left() + look.text_x
    room = row_room(row)
    metrics = QFontMetrics(font)
    painter.setPen(colour)
    for baseline, line in row_lines(row, metrics, room):
        painter.drawText(QPoint(text_x, row.rect.top() + baseline), line)
    if access_keys:
        paint_access_key(painter, row, metrics, colour)
    if row.subtitle:
        painter.setFont(ui_font(False))
        painter.setPen(WHITE if selected else SUBTITLE_TEXT)
        subtitle = QFontMetrics(ui_font(False)).elidedText(row.subtitle, Qt.ElideRight, room)
        painter.drawText(QPoint(text_x, row.rect.top() + look.subtitle_baseline), subtitle)
    if row.submenu is not None and look is RIGHT_LOOK:
        paint_submenu_arrow(painter, row, colour)


def default_user_picture(icon):
    return icon("user-identity").pixmap(AVATAR_PICTURE.size())


def load_user_picture(path, icon):
    pixmap = QPixmap(str(path)) if path is not None and Path(path).exists() else QPixmap()
    if pixmap.isNull():
        return default_user_picture(icon)
    return pixmap.scaled(AVATAR_PICTURE.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)


def weakly(method):
    """The bound method without a hold on its menu: rows in a cycle with the menu left their icons to the collector,
    which freed a Python icon engine before its QIcon and crashed Qt."""
    weak = weakref.WeakMethod(method)

    def call(*arguments):
        return weak()(*arguments)

    return call


class LunaMenu(QWidget):
    """Rows are Row values; apps rows call launch(app), command rows call launch(command_list) or the callable."""

    def __init__(
        self,
        apps,
        recent,
        launch,
        icon,
        retro_menu_factory,
        click_shield_factory,
        user_name=None,
        user_picture=None,
        commands=None,
        parent=None,
        recent_path=None,
        programs_filler=None,
    ):
        # A frameless top-level, as the classic root menu: Wayland refuses a grabbing popup that has no parent window,
        # and KWin's chicago95-startmenu-root rule places the window above the Start button.
        super().__init__(
            parent, Qt.Window | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint | Qt.WindowStaysOnTopHint
        )
        self.setWindowTitle("chicago95-startmenu-root")
        self.setProperty("lunaStartMenuCascade", True)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFixedSize(WIDTH, root_menu_height(apps, recent))
        self.apps, self.recent, self.launch, self.icon = apps, recent, launch, icon
        self.retro_menu_factory, self.click_shield_factory = retro_menu_factory, click_shield_factory
        self.recent_path = recent_path
        self.programs_filler = programs_filler  # the classic menu's folders; else one flat list
        self.commands = commands or {}
        self.user_name = user_name or getpass.getuser()
        self.user_picture = load_user_picture(user_picture or Path.home() / ".face", icon)
        self.shield = None
        self.submenu = None
        self.submenu_row = None
        self.hovered = None
        self.rows = self.build_rows()
        self.submenu_timer = QTimer(self, singleShot=True, timerType=Qt.PreciseTimer)
        self.submenu_timer.timeout.connect(self.open_hovered_submenu)

    def build_rows(self):
        usage = read_usage(self.recent_path)
        run_command = weakly(self.run_command)
        rows = left_rows(self.apps, usage, self.icon, weakly(self.launch_app))
        rows.append(all_programs_row(weakly(self.fill_programs_menu)))
        rows += right_rows(self.icon, run_command, weakly(self.fill_recent_menu))
        rows += footer_rows(self.icon, run_command, QFontMetricsF(ui_font()))
        return rows

    def sizeHint(self):
        return QSize(WIDTH, root_menu_height(self.apps, self.recent))

    def launch_app(self, app):
        usage = read_usage(self.recent_path)
        usage[app["path"]] = usage.get(app["path"], 0) + 1
        write_usage(self.recent_path, usage)
        self.launch(app)
        self.close()

    def run_command(self, name):
        command = self.commands.get(name)
        self.close()
        if callable(command):
            command()
        elif command:
            self.launch(command)

    def fill_programs_menu(self, menu):
        if self.programs_filler is not None:
            self.programs_filler(menu)
            return
        for app in sorted(self.apps, key=lambda app: app["name"].lower()):
            action = menu.addAction(self.icon(app), app["name"])
            action.triggered.connect(lambda _checked=False, app=app: self.launch_app(app))

    def fill_recent_menu(self, menu):
        if not self.recent:
            menu.addAction("(Empty)").setEnabled(False)
        for location in self.recent:
            action = menu.addAction(self.icon("text-x-generic"), os.path.basename(location.rstrip("/")))
            action.triggered.connect(lambda _checked=False, loc=location: self.launch(["xdg-open", loc]))

    def open_submenu(self, row):
        self.submenu_timer.stop()
        if self.retro_menu_factory is None or row is self.submenu_row:
            return
        if self.submenu is not None:
            self.submenu.close()
        menu = self.retro_menu_factory("", self)
        menu.setProperty("lunaStartMenuCascade", True)
        row.submenu(menu)
        if menu.isEmpty():
            menu.deleteLater()
            return
        self.submenu = menu
        self.submenu_row = self.hovered = row
        menu.aboutToHide.connect(self.release_submenu)
        menu.triggered.connect(self.close)
        # All Programs unfolds upward from its arrow. Recent Documents opens beside the right pane.
        selection = highlight_rect(row)
        if row.look is ALL_PROGRAMS_LOOK:
            anchor = QPoint(selection.right() + 1, selection.bottom() + 1 - menu.sizeHint().height())
        else:
            anchor = QPoint(WIDTH - 6, selection.top())
        menu.popup(self.mapToGlobal(anchor))
        self.update()

    def release_submenu(self):
        self.submenu.deleteLater()
        self.submenu = self.submenu_row = None
        self.update()

    def open_hovered_submenu(self):
        if self.isVisible() and self.hovered is not None and self.hovered.submenu is not None:
            self.open_submenu(self.hovered)

    def activate(self, row):
        if row.submenu is not None:
            self.open_submenu(row)
            return
        row.action()

    def row_at(self, point):
        return next((row for row in self.rows if row.rect.contains(point)), None)

    def highlightable_rows(self):
        return [row for row in self.rows if row.look.highlights]

    def paintEvent(self, _event):
        painter = QPainter(self)
        paint_panels(painter)
        paint_separators(painter)
        paint_avatar(painter, self.user_picture)
        paint_user_name(painter, self.user_name)
        for row in self.rows:
            paint_row(painter, row, row is (self.submenu_row or self.hovered), bool(self.property("lunaShowMnemonics")))
        if originals.applies(painter):
            return
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setCompositionMode(QPainter.CompositionMode_Clear)
        painter.fillPath(corner_cutouts(), Qt.transparent)

    def update_hover(self, position):
        hovered = self.row_at(position)
        if hovered is not self.hovered:
            self.submenu_timer.stop()
            self.hovered = hovered
            if hovered is not None and hovered.submenu is not None and hovered is not self.submenu_row:
                self.submenu_timer.start(SUBMENU_HOVER_MS)
            self.update()

    def enterEvent(self, event):
        self.update_hover(event.position().toPoint())

    def mouseMoveEvent(self, event):
        self.update_hover(event.position().toPoint())

    def leaveEvent(self, _event):
        self.submenu_timer.stop()
        self.hovered = self.submenu_row
        self.update()

    def mouseReleaseEvent(self, event):
        row = self.row_at(event.position().toPoint())
        if event.button() == Qt.LeftButton and row is not None:
            self.activate(row)

    def keyPressEvent(self, event):
        steps = {Qt.Key_Down: 1, Qt.Key_Up: -1}
        rows = self.highlightable_rows()
        self.setProperty("lunaShowMnemonics", True)
        self.update()
        if event.key() == Qt.Key_Escape:
            self.close()
        elif event.key() in steps:
            self.submenu_timer.stop()
            current = rows.index(self.hovered) if self.hovered in rows else (-1 if event.key() == Qt.Key_Down else 0)
            self.hovered = rows[(current + steps[event.key()]) % len(rows)]
            self.update()
        elif event.key() in (Qt.Key_Return, Qt.Key_Enter) and self.hovered is not None:
            self.activate(self.hovered)
        elif event.key() == Qt.Key_Right and self.hovered is not None and self.hovered.submenu is not None:
            self.open_submenu(self.hovered)

    def showEvent(self, event):
        super().showEvent(event)
        if self.click_shield_factory is None or os.environ.get("QT_QPA_PLATFORM") == "wayland":
            return
        self.shield = self.click_shield_factory(self.close)
        self.shield.setGeometry(self.screen().geometry())
        self.shield.show()
        self.raise_()

    def hideEvent(self, event):
        super().hideEvent(event)
        self.submenu_timer.stop()
        if self.submenu is not None:
            self.submenu.close()
        self.hovered = None
        if self.shield is None:
            return
        self.shield.hide()
        self.shield.deleteLater()
        self.shield = None


def drawn_root_menu(apps, recent, icon, **options):
    menu = LunaMenu(apps, recent, lambda _item: None, icon, None, None, **options)
    menu.adjustSize()
    return menu.grab().toImage()
