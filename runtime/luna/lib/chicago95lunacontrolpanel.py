"""The Control Panel window's Windows XP chrome: Explorer's header bands, tool buttons, status bar and logo box,
the progress bar and the Appearance preview's mock windows.

  header band   Explorer rebar gradients with etched separators, or the window face on generic Luna bands
  tool button   the icon in colour, no grips; hover and pressed are LunaStyle's rounded tool button; "Back" keeps
                its label beside the icon (xpmenu.png)
  status bar    flat #ECE9D8 with the 1px #ACA899 line on top (LunaStyle's PE_PanelStatusBar), panes without frames
  logo box      the XP flag on white at the right of the menu band (xpmenu.png)
  preview       windows drawn from luna/palette.py: title rows (30), left border rows (4), bottom border rows (4),
                the close, maximize and minimize buttons of luna/aurorae/theme/*.svg
"""

import importlib.util
from collections import namedtuple
from functools import partial
from itertools import pairwise
from math import ceil, floor
from pathlib import Path

import chicago95lunaoriginals as originals
import chicago95lunaplates
import chicago95ui
from chicago95explorer import blended, disabled_blend, disabled_levels, image_list_blend
from chicago95luna import (
    FIELD_BORDER,
    LunaStyle,
    paint_drop_tile,
    paint_push_button,
)
from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QIcon,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPolygonF,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QHBoxLayout,
    QProgressBar,
    QStatusBar,
    QStyle,
    QStyleOptionButton,
    QStyleOptionToolButton,
    QToolButton,
    QWidget,
)

HERE = Path(__file__).resolve()
PALETTE_CANDIDATES = (HERE.with_name("chicago95lunapalette.py"), HERE.parents[1] / "palette.py")
FLAG_CANDIDATES = (HERE.parent / "images" / "windows-xp-flag.svg", HERE.parents[1] / "images" / "windows-xp-flag.svg")
# Explorer's own flag at 100% scale, white around it like the box.
NATIVE_FLAG = HERE.parent / "images" / "windows-xp-explorer-flag.png"
BUTTON_THEMES = (
    HERE.parent / "images",
    HERE.parents[1] / "aurorae" / "theme",
    Path.home() / ".local/share/aurorae/themes/Chicago95Luna",
)
_palette_spec = importlib.util.spec_from_file_location(
    "luna_control_panel_palette", next(path for path in PALETTE_CANDIDATES if path.is_file())
)
PALETTE = importlib.util.module_from_spec(_palette_spec)
_palette_spec.loader.exec_module(PALETTE)
PALETTE = PALETTE.PALETTE

FACE, BAND_LINE_TOP, STATUS_LINE = "#ECE9D8", "#FFFFFF", "#ACA899"
TOOL_ICON_SIZE = 24
LOGO_BOX_FACE = "#FFFFFF"
STATUS_PANE_SEPARATOR = "#D8D2BD"
PREVIEW_TITLE_HEIGHT = 22
PREVIEW_BORDER = 3
PREVIEW_RADIUS = 6
PREVIEW_BUTTON_SIZE = 18
PREVIEW_BUTTON_FILES = (
    ("minimize.svg", "active-center"),
    ("maximize.svg", "active-center"),
    ("close.svg", "active-center"),
)


def paint_caption_button(painter, renderer, element, face):
    """The window decoration's button on a square face; its drawing may hold clear rows above its own.
    At 100% the decoration has Windows' own picture, named after its size."""
    original = f"21-22-{element}"
    if face.width() * painter.device().devicePixelRatioF() <= 21 and renderer.elementExists(original):
        element = original
    bounds = renderer.boundsOnElement(element)
    lead = (bounds.height() - bounds.width()) * face.width() / bounds.width()
    renderer.render(painter, element, face.adjusted(0, -lead, 0, 0))


def paint_original_borders(painter, rect, state, title, border):
    sides = QRect(rect.left(), rect.top() + title, border, rect.height() - title - border)
    originals.paint(painter, sides, "frame-left", state)
    originals.paint(painter, sides.translated(rect.width() - border, 0), "frame-right", state)
    bottom = QRect(rect.left(), rect.bottom() + 1 - border, rect.width(), border)
    originals.paint(painter, bottom, "frame-bottom", state)


def first_existing(candidates):
    return next(path for path in candidates if path.is_file())


class LunaHeaderBand(QWidget):
    def __init__(self, content=None, content_height=22, grip=True, trailing=None):
        super().__init__()
        self.setFixedHeight(1 + content_height)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 1, 0 if trailing else 2, 0)
        layout.setSpacing(0)
        if content is not None:
            layout.addWidget(content, 1)
        if trailing is not None:
            layout.addWidget(trailing)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), self.palette().window())
        painter.fillRect(0, 0, self.width(), 1, QColor(BAND_LINE_TOP))


ExplorerRows = namedtuple("ExplorerRows", "menu toolbar address height")
LUNA_EXPLORER_ROWS_96 = ExplorerRows((0, 22), (24, 38), (64, 22), 86)
# Device rows (top, height) of Explorer's bands at 120 DPI (tests/references/themes/winxp/control-panel.png).
LUNA_EXPLORER_ROWS = ExplorerRows((0, 23), (25, 38), (65, 26), 91)
BAND_SEPARATOR = "#D8D2BD"
# Horizontal faces sampled across the top of the rebar and the lower address band.
REBAR_TOP_STOPS = ("#F3F5F7", "#F2F2F1", "#F1F0E8", "#F0EDDF", "#EEEAD8")
REBAR_BOTTOM_STOPS = ("#EDEDE5", "#EDEDE2", "#EDE9DA", "#EBE8D3", "#EAE6D0")
REBAR_SHADOW, REBAR_SHADOW_ROWS = "#CDCABB", 4
REBAR_SHADOW_OPACITIES = (0.03, 0.125, 0.4, 1)
LOGO_BOX_DEVICE_WIDTH, LOGO_FLAG_ROWS = 39, 19


def across(width, colours):
    gradient = QLinearGradient(0, 0, width, 0)
    for index, colour in enumerate(colours):
        gradient.setColorAt(index / (len(colours) - 1), QColor(colour))
    return gradient


def paint_drawn_bands(painter, width, rows):
    """The header's faces on the device grid: lighter at the left, and darker down the toolbar and address bands."""
    menu_top, menu_height = rows.menu
    rebar_top = rows.toolbar[0]
    rebar_height = rows.height - rebar_top
    painter.fillRect(0, menu_top, width, menu_height, across(width, REBAR_TOP_STOPS))
    painter.fillRect(0, rebar_top, width, rebar_height, across(width, REBAR_TOP_STOPS))
    lower = QImage(width, rebar_height, QImage.Format_ARGB32_Premultiplied)
    lower.fill(Qt.transparent)
    shade = QPainter(lower)
    shade.fillRect(lower.rect(), across(width, REBAR_BOTTOM_STOPS))
    fade_height = rebar_height - REBAR_SHADOW_ROWS
    if rows == LUNA_EXPLORER_ROWS_96:
        fade_height = rows.address[0] + rows.address[1] / 2 - rebar_top
    fade = QLinearGradient(0, 0, 0, fade_height)
    fade.setColorAt(0, Qt.transparent)
    fade.setColorAt(1, Qt.black)
    shade.setCompositionMode(QPainter.CompositionMode_DestinationIn)
    shade.fillRect(lower.rect(), fade)
    shade.end()
    painter.drawImage(0, rebar_top, lower)
    shadow = QLinearGradient(0, rows.height - REBAR_SHADOW_ROWS, 0, rows.height)
    stops = [((row + 0.5) / REBAR_SHADOW_ROWS, opacity) for row, opacity in enumerate(REBAR_SHADOW_OPACITIES)]
    if rows == LUNA_EXPLORER_ROWS_96:
        shadow = QLinearGradient(0, rows.height - 3.5, 0, rows.height - 0.5)
        stops = [(0, 0), (0.5, 0.25), (1, 1)]
    for position, opacity in stops:
        colour = QColor(REBAR_SHADOW)
        colour.setAlphaF(opacity)
        shadow.setColorAt(position, colour)
    painter.fillRect(0, rows.height - REBAR_SHADOW_ROWS, width, REBAR_SHADOW_ROWS, shadow)


def paint_luna_explorer_bands(painter, width, rows):
    menu_top, menu_height = rows.menu
    if rows == LUNA_EXPLORER_ROWS_96 and painter.deviceTransform().m11() == 1:
        originals.paint_across(painter, width, rows.height, "tool-band")
    else:
        paint_drawn_bands(painter, width, rows)
    for top, height in (rows.menu, rows.toolbar):
        painter.fillRect(0, top + height, width, 1, QColor(BAND_SEPARATOR))
        painter.fillRect(0, top + height + 1, width, 1, Qt.white)
    logo_left = width - LOGO_BOX_DEVICE_WIDTH - 1
    painter.fillRect(logo_left, menu_top, 1, menu_height, QColor(BAND_SEPARATOR))
    logo_box = QRect(logo_left + 1, menu_top, LOGO_BOX_DEVICE_WIDTH, menu_height)
    paint_logo_box(painter, logo_box, 20 if rows == LUNA_EXPLORER_ROWS_96 else None)
    painter.fillRect(logo_left + 1, menu_top + menu_height, 1, 1, Qt.white)


def paint_logo_box(painter, box, flag_width=None):
    """The flag on white: Explorer's own at 100%, else 19 device rows tall, a row below the box's top, centred."""
    painter.fillRect(box, QColor(LOGO_BOX_FACE))
    if flag_width is not None and painter.deviceTransform().m11() == 1:
        original = QImage(str(NATIVE_FLAG))
        painter.drawImage(box.left() + (box.width() - original.width() + 1) // 2, box.top(), original)
        return
    flag = QSvgRenderer(str(first_existing(FLAG_CANDIDATES)))
    size = flag.defaultSize()
    width = flag_width or LOGO_FLAG_ROWS * size.width() / size.height()
    left = box.center().x() + 0.5 - width / 2
    painter.save()
    if flag_width is not None:
        left = box.left() + (box.width() - flag_width + 1) // 2
        painter.setClipRect(QRect(left, box.top() + 1, flag_width, LOGO_FLAG_ROWS), Qt.IntersectClip)
    painter.setRenderHint(QPainter.Antialiasing)
    flag.render(painter, QRectF(left, box.top() + 1, width, LOGO_FLAG_ROWS))
    painter.restore()


def on_native_band(widget, place, picture, blend, paint_face=None):
    """A picture in the guest's rounding over the header's own band at 100%, at a place in the widget. A lit button's
    face comes between the two."""
    header = widget.parentWidget()
    while not isinstance(header, XpExplorerHeader):
        header = header.parentWidget()
    backdrop = QImage(picture.size(), QImage.Format_RGB32)
    painter = QPainter(backdrop)
    painter.translate(-widget.mapTo(header, place))
    paint_luna_explorer_bands(painter, header.width(), LUNA_EXPLORER_ROWS_96)
    if paint_face:
        painter.resetTransform()
        painter.translate(-place)
        paint_face(painter)
    painter.end()
    return blended(picture, backdrop, blend)


def device_columns(widget):
    """The whole device columns a widget covers: a 792-pixel window is 633.6 logical pixels wide at 120 DPI."""
    return floor(widget.width() * widget.devicePixelRatioF())


class XpExplorerHeader(QWidget):
    """Explorer's interactive controls over the device-grid rebar."""

    def __init__(self, rows, paint_bands, menu_bar, toolbar, address_row):
        super().__init__()
        self.rows = rows
        self.paint_bands = paint_bands
        scale = self.devicePixelRatioF()
        # At 120 DPI the menu extends over the separator and the framed page starts one logical row lower.
        extra_row = int(scale != 1)
        menu_inset = LOGO_BOX_DEVICE_WIDTH + 1 if scale == 1 else 0
        self.bands = (
            (menu_bar, rows.menu[0], rows.menu[1] + extra_row, menu_inset),
            (toolbar, *rows.toolbar, 0),
            (address_row, *rows.address, 0),
        )
        for band in (menu_bar, toolbar, address_row):
            band.setParent(self)
        self.setFixedHeight(floor(rows.height / scale + 0.5) + extra_row)

    def resizeEvent(self, _event):
        scale = self.devicePixelRatioF()
        for band, top, height, right_inset in self.bands:
            first = floor(top / scale)
            band.setGeometry(0, first, self.width() - right_inset, ceil((top + height) / scale) - first)

    def paintEvent(self, _event):
        painter = QPainter(self)
        chicago95ui.begin_device_pixel_paint(painter, QRectF(self.rect()))
        self.paint_bands(painter, device_columns(self), self.rows)
        painter.restore()


MENU_BAND_LEFT = 2  # device pixels between the header's left edge and the first menu title's cell


class ExplorerMenuBand:
    """A menu bar style for Explorer's XP menu band, mixed in before the look's style: the band shows
    through the bar, and a resting title is Tahoma on the device grid with its mnemonic hidden until Alt, in a
    cell 8 device pixels wider than its text on each side (chicago95ui.MENU_TITLE_PADDING_120)."""

    FLUSH_METRICS = (QStyle.PM_MenuBarPanelWidth, QStyle.PM_MenuBarItemSpacing, QStyle.PM_MenuBarVMargin)

    def pixelMetric(self, metric, option=None, widget=None):
        if metric == QStyle.PM_MenuBarHMargin:
            return MENU_BAND_LEFT
        if metric in self.FLUSH_METRICS:
            return 0
        return super().pixelMetric(metric, option, widget)

    def sizeFromContents(self, contents, option, size, widget=None):
        grown = super().sizeFromContents(contents, option, size, widget)
        if contents != QStyle.CT_MenuBarItem or widget is None:
            return grown
        scale = chicago95ui.window_scale(widget)
        left, right = menu_title_cell(widget, option.text)
        return QSize(round(right / scale) - round(left / scale), widget.height())

    def drawControl(self, element, option, painter, widget=None):
        if element == QStyle.CE_MenuBarEmptyArea:
            return
        if element != QStyle.CE_MenuBarItem or option.state & (QStyle.State_Selected | QStyle.State_Sunken):
            super().drawControl(element, option, painter, widget)
            return
        font = explorer_font(widget)
        metrics = QFontMetrics(font)
        left = menu_title_cell(widget, option.text)[0] + chicago95ui.MENU_TITLE_PADDING_120
        rows = chicago95ui.begin_device_pixel_paint(painter, widget.rect())
        # The cell's logical rectangle rounds a device column off the title's first or last glyph.
        painter.setClipping(False)
        painter.setFont(font)
        painter.setPen(option.palette.buttonText().color())
        baseline = (rows.height() - 1 - metrics.height()) // 2 + metrics.ascent()
        painter.drawText(MENU_BAND_LEFT + left, baseline, chicago95ui.without_mnemonic(option.text))
        painter.restore()


def unkerned(font):
    """GDI sets Tahoma's glyphs at their own advances."""
    plain = QFont(font)
    plain.setKerning(False)
    return plain


def explorer_font(widget):
    font = chicago95ui.nt_menu_title_font_120(unkerned(widget.font()))
    if widget.devicePixelRatioF() == 1:
        font.setPixelSize(11)
    return font


def menu_title_cell(bar, title):
    """(left, right) of a menu title's cell in device pixels from the first cell's left edge."""
    metrics = QFontMetrics(explorer_font(bar))
    left = 0
    for action in bar.actions():
        width = metrics.horizontalAdvance(chicago95ui.without_mnemonic(action.text()))
        right = left + width + 2 * chicago95ui.MENU_TITLE_PADDING_120
        if action.text() == title:
            return left, right
        left = right
    return 0, 0


class LunaMenuBandStyle(ExplorerMenuBand, LunaStyle):
    pass


TOOL_ICON_DEVICE_SIZE = 24  # Explorer keeps its 24-pixel toolbar bitmaps at 120 DPI
TOOL_LABEL_GAP, DROP_ARROW_GAP, SPLIT_ARROW_INSET = 4, 2, 9


class LunaToolbarLook:
    """Explorer's Luna toolbar at 120 DPI in device pixels from the band's top left corner
    (tests/references/themes/winxp/control-panel.png): each button's (left, right) columns, the separator columns,
    where a button's icon, label baseline and drop-down arrows (width, top) sit."""

    BUTTONS = {
        "Back": (4, 89),
        "Forward": (93, 144),
        "Up": (144, 178),
        "Search": (181, 262),
        "Folders": (262, 347),
        "Views": (351, 396),
    }
    SEPARATORS, ROWS = (179, 348), 38
    ICON_INSET, ICON_TOP, BASELINE = 5, 7, 24
    SPLIT_ARROW, DROP_ARROW = (5, 17), (9, 16)
    DISABLED_DROP_SHADOW = None
    DISABLED_INK, DISABLED_ARROW, ARROW_EMBOSSED = "#ACA899", "#CBC9C4", False
    # A held button moves its icon and label right and down.
    HELD_INK, HELD_SHIFT = "#FFFFFF", 1
    FACES = {}

    @staticmethod
    def paint_separator(painter, column, rows):
        painter.fillRect(column, 0, 1, rows, QColor("#CAC6AF"))


class LunaToolbarLook96(LunaToolbarLook):
    """Explorer's standard buttons at 96 DPI (tests/references/themes/winxp/control-panel.png)."""

    BUTTONS = {
        "Back": (4, 80),
        "Forward": (82, 131),
        "Up": (129, 163),
        "Search": (166, 238),
        "Folders": (238, 315),
        "Views": (319, 364),
    }
    # The columns of the guest's own faces; a split one's arrow starts at the middle one.
    FACES = {
        "Back": (2, 66, 79),
        "Forward": (79, 117, 130),
        "Up": (130, 162),
        "Search": (168, 240),
        "Folders": (240, 314),
        "Views": (320, 359),
    }
    SEPARATORS = (164, 316)
    BASELINE = 23
    DROP_ARROW = (5, 18)
    # The guest embosses a disabled Views arrow in black where the other captions get white.
    DISABLED_DROP_SHADOW = "#000000"
    DISABLED_ARROW = "#C9C9C2"

    @staticmethod
    def paint_separator(painter, column, rows):
        painter.fillRect(column, 2, 1, rows - 3, QColor("#CAC6AF"))


def paint_drop_arrow(painter, centre_column, top, width, colour):
    """A down arrow whose rows narrow by a pixel on each side: width, width - 2, … 1."""
    reach = (width + 1) / 2
    centre = centre_column + 0.5
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(colour))
    painter.drawPolygon(
        QPolygonF([QPointF(centre - reach, top), QPointF(centre + reach, top), QPointF(centre, top + reach)])
    )


class XpToolbarButton(QToolButton):
    """An Explorer toolbar button on the device grid: its bitmap unscaled, its label in hinted Tahoma, a
    disabled label embossed, and its drop-down arrow."""

    def __init__(self, look):
        super().__init__()
        self.look = look
        self.setAutoRaise(True)
        self.setAttribute(Qt.WA_Hover)
        self.pictures = {}

    def show_pictures(self, pictures):
        """The icon's own pictures by mode: a QPixmap would round their soft colours."""
        self.pictures = pictures

    def paint_icon(self, painter, place, mode, paint_face):
        """At a place in the toolbar."""
        picture = self.pictures.get(mode)
        if picture is None or self.devicePixelRatioF() != 1:
            side = TOOL_ICON_DEVICE_SIZE
            painter.drawPixmap(place, self.icon().pixmap(QSize(side, side), 1.0, mode))
            return
        blend = image_list_blend
        if mode == QIcon.Disabled:
            picture, blend = disabled_levels(self.pictures[QIcon.Normal]), disabled_blend
        painter.drawImage(place, on_native_band(self.parentWidget(), place, picture, blend, paint_face))

    def paintEvent(self, _event):
        painter = QPainter(self)
        option = QStyleOptionToolButton()
        self.initStyleOption(option)
        enabled = self.isEnabled()
        held = option.activeSubControls if option.state & QStyle.State_Sunken else QStyle.SC_None
        look = self.look
        faces = look.FACES.get(self.text())
        paint_face = None
        hot = enabled and (self.underMouse() or bool(held))
        if hot:
            if faces and originals.applies(painter):
                paint_face = partial(self.paint_original_face, columns=faces, held=held)
            else:
                self.style().drawPrimitive(QStyle.PE_PanelButtonTool, option, painter, self)
        left, right = look.BUTTONS[self.text()]
        chicago95ui.begin_device_pixel_paint(painter, QRectF(self.parentWidget().rect().translated(-self.pos())))
        if paint_face:
            paint_face(painter)
        icon_left = left + look.ICON_INSET
        side = TOOL_ICON_DEVICE_SIZE
        mode = QIcon.Active if hot else QIcon.Normal if enabled else QIcon.Disabled
        moved = QPoint(look.HELD_SHIFT, look.HELD_SHIFT) if held & QStyle.SC_ToolButton else QPoint()
        self.paint_icon(painter, QPoint(icon_left, look.ICON_TOP) + moved, mode, paint_face)
        ink = self.palette().buttonText().color() if enabled else QColor(look.DISABLED_INK)
        if self.toolButtonStyle() == Qt.ToolButtonTextBesideIcon:
            painter.setFont(explorer_font(self))
            label_ink = QColor(look.HELD_INK) if held & QStyle.SC_ToolButton else ink
            label = QPoint(icon_left + side + TOOL_LABEL_GAP, look.BASELINE) + moved
            self.paint_embossed(painter, enabled, label_ink, self.paint_label, label)
        split = self.popupMode() == QToolButton.MenuButtonPopup
        if split or self.popupMode() == QToolButton.InstantPopup:
            width, top = look.SPLIT_ARROW if split else look.DROP_ARROW
            centre = right - SPLIT_ARROW_INSET if split else icon_left + side + DROP_ARROW_GAP + width // 2
            arrow_ink = ink if enabled else QColor(look.DISABLED_ARROW)
            flat = enabled or not look.ARROW_EMBOSSED
            if not (enabled or split) and look.DISABLED_DROP_SHADOW:
                self.paint_arrow(painter, QColor(look.DISABLED_DROP_SHADOW), centre + 1, top + 1, width)
                arrow_ink = QColor(look.DISABLED_INK)
            if not split:
                centre, top = centre + moved.x(), top + moved.y()
            self.paint_embossed(painter, flat, arrow_ink, self.paint_arrow, centre, top, width)
        painter.restore()

    def paint_original_face(self, painter, columns, held):
        """At its columns in the toolbar. Holding the arrow of a split button leaves its other half lit."""
        hover, pressed = originals.TOOL_FRAMES["hover"], originals.TOOL_FRAMES["pressed"]
        frames = [pressed if held & QStyle.SC_ToolButton else hover, pressed if held else hover]
        halves = ("tool-split-button", "tool-split-arrow") if len(columns) == 3 else ("tool-button",)
        for (left, right), name, frame in zip(pairwise(columns), halves, frames[-len(halves) :], strict=True):
            originals.paint(painter, QRect(left, 0, right - left, self.look.ROWS), name, frame)

    @staticmethod
    def paint_embossed(painter, flat, ink, paint, *where):
        if not flat:
            painter.save()
            painter.translate(1, 1)
            paint(painter, QColor("#FFFFFF"), *where)
            painter.restore()
        paint(painter, ink, *where)

    def paint_label(self, painter, colour, place):
        painter.setPen(colour)
        painter.drawText(place, self.text())

    @staticmethod
    def paint_arrow(painter, colour, centre, top, width):
        paint_drop_arrow(painter, centre, top, width, colour)


class XpToolbar(QWidget):
    """Explorer's toolbar band: its buttons at the look's device columns, between its separators."""

    def __init__(self, look):
        super().__init__()
        self.look = look
        self.buttons = []

    def add_button(self):
        button = XpToolbarButton(self.look)
        button.setParent(self)
        self.buttons.append(button)
        return button

    def resizeEvent(self, _event):
        scale = self.devicePixelRatioF()
        for button in self.buttons:
            columns = self.look.FACES.get(button.text()) or self.look.BUTTONS[button.text()]
            left, right = columns[0], columns[-1]
            first = floor(left / scale)
            button.setGeometry(first, 0, ceil(right / scale) - first, self.height())

    def paintEvent(self, _event):
        painter = QPainter(self)
        chicago95ui.begin_device_pixel_paint(painter, QRectF(self.rect()))
        for column in self.look.SEPARATORS:
            self.look.paint_separator(painter, column, self.look.ROWS)
        painter.restore()


class LunaAddressDrop(QToolButton):
    def __init__(self):
        super().__init__()
        self.setFixedSize(15, 18)
        self.setPopupMode(QToolButton.InstantPopup)

    def paintEvent(self, _event):
        painter = QPainter(self)
        state = "pressed" if self.isDown() else "hover" if self.underMouse() else "normal"
        paint_drop_tile(painter, self.rect(), state)


class LunaAddressLook:
    """Explorer's Luna address band at 120 DPI in device pixels (tests/references/themes/winxp/control-panel.png);
    a negative column counts from the band's right edge. BOX is the field's (left, right), DROP its drop-down
    button's (left, top, width, height)."""

    LABEL_INK = "#7F7C73"
    BOX, DROP = (58, -57), (-78, 2, 19, 22)
    GO_ICON_LEFT, GO_LABEL_LEFT = -52, -28

    @staticmethod
    def paint_box(painter, box):
        painter.fillRect(box, QColor(FIELD_BORDER))
        painter.fillRect(box.adjusted(1, 1, -1, -1), Qt.white)

    @staticmethod
    def paint_drop_button(painter, button):
        QSvgRenderer(chicago95lunaplates.combo_120_svg("rest").encode()).render(painter, QRectF(button))


ADDRESS_LABEL_LEFT, ADDRESS_LABEL_BASELINE = 6, 18
ADDRESS_ICON = QRectF(62, 5.5, 16, 14.5)
CRUMB_LEFT, CRUMB_BASELINE, CRUMB_SEPARATOR = 81, 19, " > "
GO_ICON_TOP, GO_ICON_SIZE, GO_LABEL_BASELINE = 3, 20, 18


class XpAddressBand(QWidget):
    """Explorer's address band at 120 DPI on the device grid: the Address label, the field with the place's icon
    and its path (each part goes there when clicked), the drop-down button that lists the pages, and Go."""

    navigate = Signal(tuple)
    go = Signal()

    def __init__(self, look, icon, go_icon, pages_menu):
        super().__init__()
        self.look = look
        self.icon = QSvgRenderer(str(icon))
        self.go_icon = QSvgRenderer(str(go_icon))
        self.pages_menu = pages_menu
        self.page = ()
        self.setAccessibleName("Address")

    def show_page(self, page):
        self.page = tuple(page)
        self.update()

    def crumbs(self):
        return list(self.page)

    def text_font(self):
        return chicago95ui.nt_menu_title_font_120(unkerned(self.font()))

    def column(self, position):
        return position if position >= 0 else device_columns(self) + position

    def crumb_cells(self):
        """(left, right, page) of each part of the path, in device columns."""
        metrics = QFontMetrics(self.text_font())
        cells, left = [], CRUMB_LEFT
        for depth, part in enumerate(self.page, start=1):
            right = left + metrics.horizontalAdvance(part)
            cells.append((left, right, self.page[:depth]))
            left = right + metrics.horizontalAdvance(CRUMB_SEPARATOR)
        return cells

    def drop_button(self):
        left, top, width, height = self.look.DROP
        return QRect(self.column(left), top, width, height)

    def mousePressEvent(self, event):
        column = event.position().x() * self.devicePixelRatioF()
        if self.drop_button().left() <= column <= self.drop_button().right():
            box_left = self.look.BOX[0] / self.devicePixelRatioF()
            self.pages_menu.exec(self.mapToGlobal(QPointF(box_left, self.height()).toPoint()))
            return
        if column >= self.column(self.look.GO_ICON_LEFT):
            self.go.emit()
            return
        for left, right, page in self.crumb_cells():
            if left <= column < right:
                self.navigate.emit(page)

    def paintEvent(self, _event):
        painter = QPainter(self)
        rows = chicago95ui.begin_device_pixel_paint(painter, QRectF(self.rect())).height()
        look = self.look
        painter.setFont(self.text_font())
        painter.setPen(QColor(look.LABEL_INK))
        painter.drawText(ADDRESS_LABEL_LEFT, ADDRESS_LABEL_BASELINE, "Address")
        left, right = (self.column(edge) for edge in look.BOX)
        look.paint_box(painter, QRect(left, 0, right - left, rows))
        painter.setRenderHint(QPainter.Antialiasing)
        self.icon.render(painter, ADDRESS_ICON)
        painter.setRenderHint(QPainter.Antialiasing, False)
        painter.setPen(self.palette().text().color())
        for (cell_left, cell_right, _page), last in zip(
            self.crumb_cells(), [False] * (len(self.page) - 1) + [True], strict=True
        ):
            painter.drawText(cell_left, CRUMB_BASELINE, self.page[len(_page) - 1])
            if not last:
                painter.drawText(cell_right, CRUMB_BASELINE, CRUMB_SEPARATOR)
        look.paint_drop_button(painter, self.drop_button())
        go_left = self.column(look.GO_ICON_LEFT)
        self.go_icon.render(painter, QRectF(go_left, GO_ICON_TOP, GO_ICON_SIZE, GO_ICON_SIZE))
        painter.setPen(self.palette().buttonText().color())
        painter.drawText(self.column(look.GO_LABEL_LEFT), GO_LABEL_BASELINE, "Go")
        painter.restore()


class BandPicture(QWidget):
    """A picture standing on the header's band, clear to the mouse."""

    def __init__(self, picture):
        super().__init__()
        self.picture = picture
        self.setFixedSize(picture.size())
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def paintEvent(self, _event):
        painter = QPainter(self)
        if self.devicePixelRatioF() == 1:
            painter.drawImage(0, 0, on_native_band(self, QPoint(0, 0), self.picture, image_list_blend))
        else:
            painter.drawImage(0, 0, self.picture)


class LunaToolbarButton(QToolButton):
    def __init__(self, action, has_menu=False):
        super().__init__()
        self.setDefaultAction(action)
        self.has_menu = has_menu
        self.setAutoRaise(True)
        self.setIconSize(QSize(TOOL_ICON_SIZE, TOOL_ICON_SIZE))
        self.setToolButtonStyle(Qt.ToolButtonTextBesideIcon if action.text() == "Back" else Qt.ToolButtonIconOnly)
        self.setFixedHeight(40)
        self.setAttribute(Qt.WA_Hover)
        if has_menu and action.menu() is not None:
            self.setPopupMode(QToolButton.MenuButtonPopup)


class LunaStatusPane(QWidget):
    def __init__(self, *contents):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 0, 1, 0)
        layout.setSpacing(4)
        for widget in contents:
            layout.addWidget(widget, 1 if widget is contents[-1] else 0)

    def paintEvent(self, _event):
        QPainter(self).fillRect(self.width() - 1, 3, 1, self.height() - 6, QColor(STATUS_PANE_SEPARATOR))


class LunaStatusBar(QStatusBar):
    def __init__(self, panes):
        super().__init__()
        self.setSizeGripEnabled(True)
        self.setFixedHeight(22)
        self.panes = panes
        for pane, stretch in zip(panes, (5, 2, 3), strict=True):
            self.addWidget(pane, stretch)


class LunaLogoBox(QWidget):
    def __init__(self):
        super().__init__()
        self.flag = QSvgRenderer(str(first_existing(FLAG_CANDIDATES)))
        self.setFixedWidth(38)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor(LOGO_BOX_FACE))
        height = self.height() - 6
        width = height * 296 / 261.5
        self.flag.render(painter, QRectF((self.width() - width) / 2, 3, width, height))


class LunaProgressBar(QProgressBar):
    def __init__(self):
        super().__init__()
        self.setTextVisible(False)


def title_gradient(rows, top, height):
    gradient = QLinearGradient(0, top, 0, top + height)
    for index, colour in enumerate(rows):
        gradient.setColorAt(index / (len(rows) - 1), QColor(colour))
    return gradient


class LunaAppearancePreview(QWidget):
    SIZE = QSize(358, 178)
    INACTIVE, ACTIVE, MESSAGE = QRect(10, 9, 302, 112), QRect(16, 29, 300, 126), QRect(22, 90, 212, 80)
    SHEET_SIZE = QSize(376, 188)
    SHEET_WINDOWS = QRect(8, 8, 347, 146), QRect(16, 26, 352, 144), QRect(128, 66, 120, 80)

    def __init__(self, *, property_sheet=False):
        super().__init__()
        self.property_sheet = property_sheet
        self.desktop = "#004E98"
        self.active_title = QRect()
        self.button_renderers = [
            QSvgRenderer(str(first_existing([theme / name for theme in BUTTON_THEMES])))
            for name, _element in PREVIEW_BUTTON_FILES
        ]
        self.setFixedSize(self.SHEET_SIZE if property_sheet else self.SIZE)

    def show_colors(self, active, inactive, desktop, look):
        self.desktop = desktop.split(",")[0]
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor(self.desktop))
        if self.property_sheet:
            painter.setPen(QColor("#b4b3a4"))
            painter.drawRect(self.rect().adjusted(0, 0, -1, -1))
        inactive, active, message = (
            self.SHEET_WINDOWS if self.property_sheet else (self.INACTIVE, self.ACTIVE, self.MESSAGE)
        )
        self.window(painter, inactive, "Inactive Window", PALETTE["title_inactive"], 3, False)
        self.active_title = self.window(painter, active, "Active Window", PALETTE["title_active"], 3, True)
        if self.property_sheet:
            self.sheet_window_text(painter, active)
        else:
            self.menu_and_text(painter, active)
        self.window(painter, message, "Message Box", PALETTE["title_active"], 1, True)
        self.message(painter, message)

    def window(self, painter, rect, caption, title_rows, buttons, active):
        frame = QPainterPath()
        frame.addRoundedRect(QRectF(rect), PREVIEW_RADIUS, PREVIEW_RADIUS)
        painter.save()
        painter.setClipPath(frame)
        painter.fillRect(rect, QColor(PALETTE["border_left"][1]))
        painter.fillRect(rect.left(), rect.bottom() - 2, rect.width(), 3, QColor(PALETTE["border_bottom"][1]))
        title_height = 27 if self.property_sheet else PREVIEW_TITLE_HEIGHT
        title = QRect(rect.left(), rect.top(), rect.width(), title_height)
        painter.fillRect(title, title_gradient(title_rows, title.top(), title.height()))
        body = rect.adjusted(PREVIEW_BORDER, title_height, -PREVIEW_BORDER, -PREVIEW_BORDER)
        painter.fillRect(body, QColor(PALETTE["face"]))
        painter.restore()
        painter.setPen(QColor("#FFFFFF"))
        font = QFont("Trebuchet MS")
        if self.property_sheet:
            font.setFamilies(["Trebuchet MS", "Liberation Sans", "Noto Sans"])
        font.setPixelSize(11 if self.property_sheet else 13)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(title.adjusted(8, 0, 0, 0), Qt.AlignVCenter, caption)
        self.paint_buttons(painter, title, buttons, active)
        return title

    def paint_buttons(self, painter, title, count, active=True):
        size = 21 if self.property_sheet else PREVIEW_BUTTON_SIZE
        inset = 2 if self.property_sheet else 4
        top = title.top() + (4 if self.property_sheet else 2)
        for index, renderer in enumerate(self.button_renderers[-count:][::-1]):
            left = title.right() - inset - size * (index + 1) - 2 * index
            paint_caption_button(
                painter,
                renderer,
                "active-center" if active else "inactive-center",
                QRectF(left, top, size, size),
            )

    def menu_and_text(self, painter, rect):
        menu = QRect(
            rect.left() + PREVIEW_BORDER, rect.top() + PREVIEW_TITLE_HEIGHT, rect.width() - 2 * PREVIEW_BORDER, 18
        )
        painter.setFont(QFont("Tahoma", 8))
        left = menu.left() + 4
        for word, kind in (("Normal", "normal"), ("Disabled", "disabled"), ("Selected", "selected")):
            width = painter.fontMetrics().horizontalAdvance(word) + 12
            cell = QRect(left, menu.top(), width, menu.height())
            if kind == "selected":
                painter.fillRect(cell, QColor(PALETTE["selection"]))
            painter.setPen(QColor({"normal": "#000000", "disabled": "#ACA899", "selected": "#FFFFFF"}[kind]))
            painter.drawText(cell, Qt.AlignCenter, word)
            left += width
        text = QRect(menu.left() + 2, menu.bottom() + 3, menu.width() - 4, rect.bottom() - menu.bottom() - 8)
        painter.fillRect(text, QColor("#FFFFFF"))
        painter.setPen(QColor(FIELD_BORDER))
        painter.drawRect(text.adjusted(0, 0, -1, -1))
        painter.setPen(QColor("#000000"))
        painter.drawText(text.adjusted(4, 2, -20, 0), Qt.AlignTop | Qt.AlignLeft, "Window Text")

    def sheet_window_text(self, painter, rect):
        from chicago95lunascroll import paint_scroll_slider, paint_stepper, paint_trough

        body = rect.adjusted(PREVIEW_BORDER, PREVIEW_TITLE_HEIGHT + 5, -PREVIEW_BORDER, -PREVIEW_BORDER)
        painter.fillRect(body, Qt.white)
        painter.setFont(QFont("Tahoma", 8))
        painter.setPen(Qt.black)
        painter.drawText(body.adjusted(1, 0, -16, 0), Qt.AlignLeft | Qt.AlignTop, "Window Text")
        track = QRect(body.right() - 15, body.top(), 16, body.height())
        paint_trough(painter, track, False)
        for y, forward in ((track.top(), False), (track.bottom() - 15, True)):
            paint_stepper(painter, QRect(track.left(), y, 16, 16), False, forward, "normal")
        paint_scroll_slider(painter, QRect(track.left(), track.top() + 16, 16, 17), False, "normal")

    def message(self, painter, rect):
        painter.setFont(QFont("Tahoma", 8))
        painter.setPen(QColor("#000000"))
        option = QStyleOptionButton()
        if self.property_sheet:
            option.rect = QRect(rect.left() + 29, rect.top() + 42, 62, 22)
        else:
            painter.drawText(
                rect.adjusted(10, PREVIEW_TITLE_HEIGHT + 6, 0, 0), Qt.AlignTop | Qt.AlignLeft, "Message Text"
            )
            option.rect = QRect(rect.center().x() - 37, rect.bottom() - 30, 75, 23)
        option.state = QStyle.State_Enabled
        option.features = QStyleOptionButton.DefaultButton
        painter.save()
        paint_push_button(painter, option)
        painter.restore()
        painter.drawText(option.rect, Qt.AlignCenter, "OK")


SampleLayout = namedtuple("SampleLayout", "frame inactive active message button")
APPEARANCE_SAMPLE_96 = SampleLayout(
    QRect(2, 2, 353, 191),
    QRect(13, 13, 314, 137),
    QRect(23, 35, 321, 135),
    QRect(103, 63, 150, 100),
    QRect(138, 111, 80, 30),
)
THEME_SAMPLE_96 = SampleLayout(QRect(2, 2, 353, 225), QRect(), QRect(35, 37, 217, 127), QRect(), QRect())
SAMPLE_BEVEL = (("#ECE9D8", "#ECE9D8"), ("#ACA899", "#FFFFFF"), ("#716F64", "#F1EFE2"))
CAPTION_FAMILIES = ["Chicago95 Windows XP Caption 96 DPI", "Trebuchet MS", "Liberation Sans", "Noto Sans"]
SAMPLE_BUTTON, SAMPLE_BUTTON_GAP, SAMPLE_SCROLL = 21, 2, 17


class LunaSheetSample(QWidget):
    """themeui.dll's sample at 96 DPI: windows in the decoration's own frame parts, on a colour or a wallpaper."""

    def __init__(self, layout, *, wallpaper=None, icon=None):
        super().__init__()
        self.layout_96, self.wallpaper, self.icon = layout, wallpaper, icon
        self.desktop = "#004E98"
        self.active_title = QRect()
        self.decoration = QSvgRenderer(str(first_existing([theme / "decoration.svg" for theme in BUTTON_THEMES])))
        self.buttons = [
            QSvgRenderer(str(first_existing([theme / name for theme in BUTTON_THEMES])))
            for name, _element in PREVIEW_BUTTON_FILES
        ]
        self.setFixedSize(357, layout.frame.height() + 4)

    def show_colors(self, active, inactive, desktop, look):
        self.desktop = desktop.split(",")[0]
        self.update()

    def paintEvent(self, _event):  # noqa: N802
        self.paint_sample(QPainter(self))

    def paint_sample(self, painter):
        painter.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        screen = self.layout_96.frame
        for top_left, bottom_right in SAMPLE_BEVEL:
            painter.fillRect(screen, QColor(bottom_right))
            painter.fillRect(screen.adjusted(0, 0, -1, -1), QColor(top_left))
            screen = screen.adjusted(1, 1, -1, -1)
        painter.fillRect(screen, QColor(self.desktop))
        if self.wallpaper is not None:
            chicago95ui.paint_stretched_picture(painter, screen, self.wallpaper)
        _frame, inactive, active, message, _button = self.layout_96
        if not inactive.isEmpty():
            self.window(painter, inactive, "Inactive Window", "decoration-inactive-", 3)
        self.active_title = self.window(painter, active, "Active Window", "decoration-", 3)
        self.scroll_bar(painter, active.adjusted(4, 30, -4, -4))
        if not message.isEmpty():
            self.window(painter, message, "Message Box", "decoration-", 1)
            self.message_button(painter)
        if self.icon is not None:
            painter.drawPixmap(300, 184, self.icon)

    def window(self, painter, rect, caption, prefix, button_count):
        message = button_count == 1
        title, border = (29, 3) if message else (30, 4)
        active = "inactive" not in prefix
        if originals.applies(painter):
            originals.paint(painter, QRect(rect.topLeft(), QSize(rect.width(), title)), "frame-title", int(not active))
        else:
            self.drawn_band(painter, rect, prefix + "top", rect.top(), title, border)
        if originals.applies(painter) and not message:
            paint_original_borders(painter, rect, int(not active), title, border)
        else:
            self.drawn_borders(painter, rect, prefix, title, border)
        body = rect.adjusted(border, title, -border, -border)
        painter.fillRect(body, QColor("#ECE9D8" if message else "#FFFFFF"))
        self.caption(painter, rect.topLeft() + QPoint(7 if message else 8, 21 if message else 22), caption, active)
        state = "active-center" if active else "inactive-center"
        left = rect.right() + 1 - (5 if message else 6)
        for renderer in self.buttons[-button_count:][::-1]:
            left -= SAMPLE_BUTTON
            top = rect.top() + (5 if message else 6)
            paint_caption_button(painter, renderer, state, QRectF(left, top, SAMPLE_BUTTON, SAMPLE_BUTTON))
            left -= SAMPLE_BUTTON_GAP
        return QRect(rect.topLeft(), QSize(rect.width(), title))

    def drawn_borders(self, painter, rect, prefix, title, border):
        top, bottom = rect.top() + title, rect.bottom() + 1 - border
        self.drawn_band(painter, rect, prefix, top, bottom - top, border)
        painter.save()
        painter.setClipRect(QRect(rect.left(), bottom, rect.width(), 1))
        self.drawn_band(painter, rect, prefix + "bottom", bottom, 4, border)
        # A dialog's three rows go without the second of a window's four.
        painter.setClipRect(QRect(rect.left(), bottom + 1, rect.width(), border - 1))
        self.drawn_band(painter, rect, prefix + "bottom", bottom + border - 4, 4, border)
        painter.restore()

    def drawn_band(self, painter, rect, element, y, height, border):
        """The two ends of a row of the frame and, but beside the window's body, the stretched middle."""
        left_end, right_end = 28, 35
        painter.save()
        painter.setClipRect(rect, Qt.IntersectClip)
        self.decoration.render(painter, element + "left", QRectF(rect.left() + border - 4, y, left_end, height))
        self.decoration.render(painter, element + "right", QRectF(rect.right() + 1 - right_end, y, right_end, height))
        if not element.endswith("-"):
            span = QRectF(rect.left() + left_end - 1, y, rect.width() - left_end - right_end + 1, height)
            self.decoration.render(painter, element, span)
        painter.restore()

    @staticmethod
    def caption(painter, at, caption, active):
        font = QFont()
        font.setFamilies(CAPTION_FAMILIES)
        font.setPixelSize(13)
        font.setBold(True)
        font.setStyleStrategy(QFont.PreferAntialias | QFont.NoSubpixelAntialias)
        painter.setFont(font)
        if active:
            painter.setPen(QColor("#0A1883"))
            painter.drawText(at + QPoint(1, 1), caption)
        painter.setPen(QColor("#FFFFFF" if active else "#D8E4F8"))
        painter.drawText(at, caption)

    @staticmethod
    def words(painter, at, caption):
        from chicago95ui import dialog_strike, paint_win9x_bitmap_text

        painter.setPen(Qt.black)
        painter.setBrush(Qt.black)
        font = dialog_strike("2001", 1)
        if font is None:
            painter.setFont(QFont("Tahoma", 8))
            painter.drawText(at, caption)
        else:
            paint_win9x_bitmap_text(painter, caption, font, at.x(), at.y())

    def scroll_bar(self, painter, body):
        from chicago95lunascroll import paint_scroll_slider, paint_stepper, paint_trough

        self.words(painter, body.topLeft() + QPoint(0, 11), "Window Text")
        size = SAMPLE_SCROLL
        track = QRect(body.right() + 1 - size, body.top(), size, body.height())
        paint_trough(painter, track, False)
        for y, forward in ((track.top(), False), (track.bottom() + 1 - size, True)):
            paint_stepper(painter, QRect(track.left(), y, size, size), False, forward, "normal")
        paint_scroll_slider(painter, QRect(track.left(), track.top() + size, size, size), False, "normal")

    def message_button(self, painter):
        option = QStyleOptionButton()
        option.rect = self.layout_96.button
        option.state = QStyle.State_Enabled
        option.features = QStyleOptionButton.DefaultButton
        painter.save()
        paint_push_button(painter, option)
        painter.restore()
        self.words(painter, option.rect.topLeft() + QPoint(32, 19), "OK")


CHROME_FIELDS = (
    LunaHeaderBand,
    LunaToolbarButton,
    LunaStatusBar,
    LunaStatusPane,
    LunaLogoBox,
    LunaProgressBar,
    LunaAppearancePreview,
)
