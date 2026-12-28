"""Windows 7 controls in Qt at 96 DPI: the measured boxes of the GTK sheet, painted by QPainter."""

import functools
import math
import re
from base64 import b64decode
from itertools import pairwise

import aero_gtk96 as art
import aero_originals as originals
from aero_gtk4 import (
    DEFAULT_BUTTON,
    EDIT_EDGES,
    STANDARD,
    edit_frame,
    group_frame,
    layers_css,
    on_grid,
)
from chicago95aerobutton import DefaultPulse
from chicago95ui import AeroDeviceStyle
from PySide6.QtCore import QByteArray, QPoint, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QLinearGradient, QPainter, QPalette
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QAbstractItemView,
    QAbstractSpinBox,
    QComboBox,
    QCommonStyle,
    QFrame,
    QHeaderView,
    QLineEdit,
    QMenuBar,
    QPlainTextEdit,
    QPushButton,
    QScrollBar,
    QSlider,
    QStyle,
    QStyleOptionButton,
    QStyleOptionFrame,
    QStyleOptionGroupBox,
    QStyleOptionToolButton,
    QStyleOptionViewItem,
    QTabBar,
    QTextEdit,
    QToolBar,
    QToolButton,
    QTreeView,
)

LENGTH_TOKEN = re.compile(r"\s*(?:(?P<number>\d*\.?\d+)(?P<unit>px|%)?|(?P<symbol>calc|min|[-+*/(),]))")
DIRECTIONS = {"bottom": (0, 0, 0, 1), "top": (0, 1, 0, 0), "right": (0, 0, 1, 0), "left": (1, 0, 0, 0)}


def evaluate_length(text, whole):
    """A CSS length in pixels, percentages of whole included."""
    tokens, at = [], 0
    while at < len(text):
        token = LENGTH_TOKEN.match(text, at)
        if token is None:
            raise ValueError(f"not a length: {text}")
        at = token.end()
        if token["number"]:
            tokens.append(float(token["number"]) * (whole / 100 if token["unit"] == "%" else 1))
        elif token["symbol"] != "calc":
            tokens.append(token["symbol"])
    value, rest = _sum(tokens)
    if rest:
        raise ValueError(f"not a length: {text}")
    return value


def _factor(tokens):
    if not tokens or tokens[0] in ("+", "*", "/", ")"):
        raise ValueError("a length is missing")
    head, *rest = tokens
    if head == "-":
        value, rest = _factor(rest)
        return -value, rest
    if head == "min":
        first, rest = _sum(rest[1:])
        second, rest = _sum(rest[1:])
        return min(first, second), rest[1:]
    if head != "(":
        return head, rest
    value, rest = _sum(rest)
    if rest[:1] != [")"]:
        raise ValueError("a bracket is open")
    return value, rest[1:]


def _product(tokens):
    value, rest = _factor(tokens)
    while rest[:1] in (["*"], ["/"]):
        operator, *rest = rest
        other, rest = _factor(rest)
        value = value * other if operator == "*" else value / other
    return value, rest


def _sum(tokens):
    value, rest = _product(tokens)
    while rest[:1] in (["+"], ["-"]):
        operator, *rest = rest
        other, rest = _product(rest)
        value += other if operator == "+" else -other
    return value, rest


split_outside_brackets = functools.lru_cache(maxsize=512)(originals.split)


def css_colour(text):
    if not text.startswith("rgba("):
        return QColor(text)
    red, green, blue, alpha = (float(part) for part in text[5:-1].split(","))
    return QColor.fromRgbF(red / 255, green / 255, blue / 255, alpha)


def linear_gradient(image, box):
    direction, stops = "bottom", list(split_outside_brackets(image[len("linear-gradient(") : -1], ","))
    if stops[0].startswith("to "):
        direction = stops.pop(0)[3:]
    x1, y1, x2, y2 = DIRECTIONS[direction]
    gradient = QLinearGradient(
        box.x() + x1 * box.width(),
        box.y() + y1 * box.height(),
        box.x() + x2 * box.width(),
        box.y() + y2 * box.height(),
    )
    extent = box.height() if direction in ("bottom", "top") else box.width()
    placed = []
    for index, stop in enumerate(stops):
        colour, *position = split_outside_brackets(stop, " ")
        offset = evaluate_length(position[0], extent) / extent if position else index / (len(stops) - 1)
        placed.append((offset, css_colour(colour)))
    return with_stops(gradient, placed)


def with_stops(gradient, placed):
    """Qt drops stops outside 0 to 1 and a second one at the same offset: both are resolved here."""
    inside = [(offset, colour) for offset, colour in placed if 0 <= offset <= 1]
    for (start, first), (end, last) in pairwise(placed):
        for border in (0, 1):
            if start < border < end:
                inside.append((border, mixed(first, last, (border - start) / (end - start))))
    previous = -1.0
    for offset, colour in sorted(inside, key=lambda stop: stop[0]):
        previous = offset if offset > previous else previous + 1e-6
        gradient.setColorAt(min(previous, 1), colour)
    return gradient


def mixed(first, last, share):
    pairs = zip(first.getRgbF(), last.getRgbF(), strict=True)
    return QColor.fromRgbF(*(start + (end - start) * share for start, end in pairs))


def pixel_centres(renderer, size, samples=9):
    """An unantialiased drawing, which Qt's renderer cannot make: every pixel takes the colour at its centre."""
    fine = QImage(size * samples, QImage.Format_ARGB32_Premultiplied)
    fine.fill(Qt.transparent)
    painter = QPainter(fine)
    renderer.render(painter)
    painter.end()
    return fine.scaled(size)


def paint_layer(painter, image, box):
    if image.startswith('url("data:image/png'):
        picture = QImage.fromData(b64decode(image[image.index(",") + 1 : -2]))
        return painter.drawImage(QPoint(math.floor(box.x()), math.floor(box.y())), picture)
    if image.startswith("url("):
        document = b64decode(image[image.index(",") + 1 : -2])
        # Qt also draws what lies outside the drawing's view.
        painter.save()
        painter.setClipRect(box)
        renderer = QSvgRenderer(QByteArray(document))
        if b"crispEdges" in document:
            painter.drawImage(box, pixel_centres(renderer, box.size().toSize()))
        else:
            renderer.render(painter, box)
        painter.restore()
        return
    colours = split_outside_brackets(image[len("linear-gradient(") : -1], ",")
    painter.fillRect(box, css_colour(colours[0]) if len(set(colours)) == 1 else linear_gradient(image, box))


@functools.lru_cache(maxsize=256)
def box_picture(images, positions, sizes, width, height, scaled):
    picture = QImage(width, height, QImage.Format_ARGB32_Premultiplied)
    picture.fill(Qt.transparent)
    painter = QPainter(picture)
    layers = zip(*(split_outside_brackets(text, ",") for text in (images, positions, sizes)), strict=True)
    for image, position, size in reversed(tuple(layers)):
        if image.startswith("-gtk-scaled("):
            chosen = split_outside_brackets(image[len("-gtk-scaled(") : -1], ",")[scaled]
        else:
            chosen = image
        if chosen == originals.NOTHING:
            continue
        across, down = (
            evaluate_length(part, whole)
            for part, whole in zip(split_outside_brackets(size, " "), (width, height), strict=True)
        )
        if across <= 0 or down <= 0:
            continue
        x, y = (
            evaluate_length(part, whole)
            for part, whole in zip(split_outside_brackets(position, " "), (width - across, height - down), strict=True)
        )
        paint_layer(painter, chosen, QRectF(x, y, across, down))
    painter.end()
    return picture


def paint_box(painter, rect, properties):
    """Paint a sheet's background layers over a control's rectangle."""
    if rect.isEmpty():
        return
    parts = (properties[f"background-{name}"] for name in ("image", "position", "size"))
    painter.drawImage(
        rect.topLeft(), box_picture(*parts, rect.width(), rect.height(), painter.deviceTransform().isScaling())
    )


def paint_default_button(painter, rect, glow):
    """The default button's face, its glow from 0 at rest to 1 at the height of the pulse."""
    if not painter.deviceTransform().isScaling():
        return paint_box(painter, rect, pulsing_box(round(glow * 255)))
    if glow < 1:
        paint_box(painter, rect, resting_default_box())
    painter.save()
    painter.setOpacity(painter.opacity() * glow)
    paint_box(painter, rect, button_box(DEFAULT_BUTTON))
    painter.restore()


def measured(draw):
    """A control's boxes keep their 96 DPI lengths; each is built once."""

    @functools.cache
    def built(*arguments):
        with on_grid(STANDARD):
            return draw(*arguments)

    return built


button_box = measured(art.button_box)
pulsing_box = measured(originals.pulsing_box)
resting_default_box = measured(art.resting_default_box)
combo_box = measured(art.combo_box)
spin_button = measured(art.spin_button)
slider_groove = measured(art.slider_groove)
resting_tab = measured(art.resting_tab)
selected_tab = measured(art.selected_tab)
tab_pane = measured(art.tab_pane)
group_box = measured(lambda: group_frame(0))
header_filler = measured(lambda: layers_css(art.header_filler()))
header_button = measured(art.header_button)
edit_box = measured(art.field_box)
spin_frame = measured(lambda state, fill: edit_frame(EDIT_EDGES[state], fill))


@measured
def drawing(name, *arguments):
    """A single picture at its own size."""
    width, height = {"check_face": (13, 13), "radio_face": (13, 13), "tree_expander": (9, 9)}[name]
    return layers_css([(getattr(art, name)(*arguments), "0 0", f"{width}px {height}px")])


@functools.cache
def indicator_bitmap(control, state, mark):
    return QImage.fromData(art.indicator_bitmap(control, state, mark))


@measured
def slider_thumb(state, level):
    return layers_css([(art.slider_thumb(state, level), "0 0", "11px 19px" if level else "19px 11px")])


@measured
def progress_boxes(level):
    trough, fill = art.progress_boxes(level)
    return trough, fill if level else originals.at_100_percent(originals.squeezed_fill(), fill)


@measured
def scroll_track(level):
    return art.scroll_track(level)


@measured
def scroll_button(direction, state):
    drawing = drawn_scroll_button(direction, state == ":disabled")
    return originals.at_100_percent(layers_css(originals.scroll_button(direction, art.ORIGINAL_STATES[state])), drawing)


def drawn_scroll_button(direction, disabled):
    size = f"{art.SCROLL_BUTTON}px {art.SCROLL_BUTTON}px"
    layers = [(art.scroll_arrow(direction, disabled), "0 0", size)]
    if direction == "left" and not disabled:
        layers.append((art.LEAD_SHADE, "0 1px", f"{art.SCROLL_BUTTON}px calc(100% - 1px)"))
    if direction in ("right", "down"):
        layers.append(art.end_glow(direction == "right"))
    return layers_css(layers)


@measured
def scroll_thumb(level, gripped):
    width, depth = art.GRIP if level else art.GRIP[::-1]
    return art.scroll_thumb(level, (f"{width}px", f"{depth}px") if gripped else ())


@measured
def scroll_thumb_original(level, gripped):
    return art.scroll_thumb_original(level, "10px" if gripped else "")


@measured
def menu_glaze():
    return art.menu_box()


def centred_line(rect, width):
    """The box a centred line fills from its left edge: Qt would start an odd remainder on half a pixel."""
    return rect.adjusted((rect.width() - width) // 2, 0, 0, 0)


def line_top(rect, height):
    """Where a line starts in its box: the odd pixel is left below it."""
    return rect.top() + (rect.height() - height) // 2


def draw_centred(painter, rect, flags, text):
    width = painter.fontMetrics().size(Qt.TextSingleLine | Qt.TextShowMnemonic, text).width()
    painter.drawText(centred_line(rect, width), Qt.AlignLeft | Qt.TextDontClip | flags, text)


def pseudo_class(option):
    """The sheet's name for a control's state."""
    if not option.state & QStyle.State_Enabled:
        return ":disabled"
    if option.state & QStyle.State_Sunken:
        return ":active"
    return ":hover" if option.state & QStyle.State_MouseOver else ""


def button_state(option):
    state = pseudo_class(option)
    if state == ":disabled":
        return state
    if state == ":active" or option.state & QStyle.State_On:
        return art.PRESSED
    if not state and option.features & QStyleOptionButton.DefaultButton:
        return DEFAULT_BUTTON
    return state


def scroll_parts(option):
    """The offsets and lengths of a bar's thumb and track along it."""
    level = option.orientation == Qt.Horizontal
    length = option.rect.width() if level else option.rect.height()
    button = min(art.SCROLL_BUTTON, length // 2)
    track, span = length - 2 * button, option.maximum - option.minimum
    if span <= 0 or track < 15:
        return button, track, button, 0
    share = track * option.pageStep / (span + option.pageStep)
    thumb = max(15, math.floor(share) - 2)
    reverse = option.upsideDown != (level and option.direction == Qt.RightToLeft)
    start = math.ceil((track - thumb) * (option.sliderPosition - option.minimum) / span)
    return button, track, button + (track - thumb - start if reverse else start), thumb


# A window opened from the keyboard underlines its access keys at once.
KEYBOARD_CUES = "keyboardCues"
# A tool button with a paintEvent of its own.
OWN_PAINT = "ownPaint"
TAB_PADDING = 6
TAB_REACH = 2


class AeroStandardStyle(AeroDeviceStyle):
    """Windows 7's 96 DPI controls; every other density keeps the device style's drawing."""

    @staticmethod
    def measured_painter(painter):
        return painter.deviceTransform().m11() == 1

    @staticmethod
    def measured_widget(widget):
        return widget is not None and widget.devicePixelRatioF() == 1

    def polish(self, target):
        result = super().polish(target)
        drawn_here = isinstance(target, QComboBox) or (isinstance(target, QToolButton) and target.property(OWN_PAINT))
        if drawn_here and self.measured_widget(target):
            # Under a style sheet Kvantum's event filter paints these itself, past this drawing.
            target.removeEventFilter(self.baseStyle())
        if isinstance(target, QPushButton) and target.findChild(DefaultPulse) is None:
            DefaultPulse(target)
        return result

    def styleHint(self, hint, option=None, widget=None, data=None):
        if hint == QStyle.SH_LineEdit_PasswordCharacter and self.measured_widget(widget):
            return 0x25CF
        if hint == QStyle.SH_ComboBox_PopupFrameStyle and self.measured_widget(widget):
            return int(QFrame.Box) | int(QFrame.Plain)
        if hint == QStyle.SH_UnderlineShortcut and widget is not None and widget.window().property(KEYBOARD_CUES):
            return 1
        return super().styleHint(hint, option, widget, data)

    def pixelMetric(self, metric, option=None, widget=None):
        if not self.measured_widget(widget):
            return super().pixelMetric(metric, option, widget)
        if metric == QStyle.PM_TreeViewIndentation and isinstance(widget, QTreeView):
            return 19
        if metric == QStyle.PM_DefaultFrameWidth and isinstance(widget, (QPlainTextEdit, QTextEdit)):
            return 3
        if (
            metric == QStyle.PM_DefaultFrameWidth
            and isinstance(widget, QAbstractItemView)
            and widget.frameShape() == QFrame.StyledPanel
        ):
            return 2
        if isinstance(widget, QScrollBar):
            known = {QStyle.PM_ScrollBarExtent: art.SCROLL_BUTTON, QStyle.PM_ScrollBarSliderMin: 15}
            if metric in known:
                return known[metric]
        if metric == QStyle.PM_FocusFrameHMargin and isinstance(widget, QAbstractItemView):
            report = isinstance(widget, QTreeView) and widget.header().isVisible()
            return 3 if report else 2 if isinstance(widget, QTreeView) else -1
        if isinstance(widget, QMenuBar) and metric in (
            QStyle.PM_MenuBarHMargin,
            QStyle.PM_MenuBarVMargin,
            QStyle.PM_MenuBarPanelWidth,
            QStyle.PM_MenuBarItemSpacing,
        ):
            return 0
        if metric in (QStyle.PM_IndicatorWidth, QStyle.PM_IndicatorHeight):
            return art.CHECK_SIDE
        if metric in (QStyle.PM_ExclusiveIndicatorWidth, QStyle.PM_ExclusiveIndicatorHeight):
            return art.CHECK_SIDE
        if metric in (QStyle.PM_CheckBoxLabelSpacing, QStyle.PM_RadioButtonLabelSpacing):
            return 2
        return super().pixelMetric(metric, option, widget)

    def sizeFromContents(self, contents, option, size, widget=None):
        hint = super().sizeFromContents(contents, option, size, widget)
        if not self.measured_widget(widget):
            return hint
        if contents == QStyle.CT_TabBarTab and self.plain_tab(option):
            ends = {option.TabPosition.Beginning: 1, option.TabPosition.End: 1, option.TabPosition.OnlyOneTab: 2}
            hint.setWidth(
                option.fontMetrics.horizontalAdvance(option.text.replace("&", ""))
                + 2 * TAB_PADDING
                + TAB_REACH * ends.get(option.position, 0)
            )
            hint.setHeight(art.TAB_STRIP + 1)
        if contents == QStyle.CT_ComboBox:
            hint.setHeight(option.fontMetrics.height() + 8)
        if contents == QStyle.CT_MenuBarItem and option.icon.isNull():
            hint = QSize(option.fontMetrics.horizontalAdvance(option.text.replace("&", "")) + 14, art.MENU_HEIGHT)
        if (
            contents == QStyle.CT_ToolButton
            and option.toolButtonStyle == Qt.ToolButtonTextUnderIcon
            and isinstance(widget.parentWidget(), QToolBar)
        ):
            hint += QSize(5, 3)
        if contents == QStyle.CT_HeaderSection and option.orientation == Qt.Horizontal:
            hint.setHeight(24)
        if contents == QStyle.CT_ItemViewItem and isinstance(widget, QTreeView):
            hint.setHeight(max(17 if widget.header().isVisible() else 16, option.fontMetrics.height()))
        return hint

    @staticmethod
    def plain_tab(option):
        return option.shape == QTabBar.RoundedNorth and option.icon.isNull() and not option.documentMode

    def subElementRect(self, element, option, widget=None):
        rect = super().subElementRect(element, option, widget)
        if not self.measured_widget(widget):
            return rect
        if element in (QStyle.SE_CheckBoxIndicator, QStyle.SE_RadioButtonIndicator):
            box = option.rect.adjusted(0, (option.rect.height() - art.CHECK_SIDE) // 2, 0, 0)
            box.setSize(QSize(art.CHECK_SIDE, art.CHECK_SIDE))
            return QStyle.visualRect(option.direction, option.rect, box)
        if element in (QStyle.SE_CheckBoxContents, QStyle.SE_RadioButtonContents):
            return QStyle.visualRect(option.direction, option.rect, option.rect.adjusted(art.CHECK_SIDE + 2, 0, 0, 0))
        if element == QStyle.SE_HeaderLabel and option.orientation == Qt.Horizontal:
            return QRect(option.rect.left() + 1, rect.top(), option.rect.width() - 7, rect.height())
        if element == QStyle.SE_LineEditContents and isinstance(widget.parentWidget(), QAbstractSpinBox):
            return option.rect.adjusted(1, 0, 0, 0)
        if element == QStyle.SE_LineEditContents and isinstance(widget, QLineEdit) and widget.hasFrame():
            return rect.adjusted(1, 0, -1, 0)
        if element in (QStyle.SE_TabWidgetTabPane, QStyle.SE_TabWidgetTabContents):
            pane = option.rect.adjusted(0, option.tabBarSize.height() - 1, 0, 0)
            return pane if element == QStyle.SE_TabWidgetTabPane else pane.adjusted(5, 5, -5, -5)
        if element == QStyle.SE_TabWidgetTabBar:
            rect.moveLeft(option.rect.left())
        return rect

    def subControlRect(self, control, option, part, widget=None):
        if not self.measured_widget(widget):
            return super().subControlRect(control, option, part, widget)
        if control == QStyle.CC_ScrollBar:
            return self.scroll_rect(option, part)
        if control == QStyle.CC_Slider and option.tickPosition == QSlider.NoTicks:
            return self.slider_rect(option, part)
        if control == QStyle.CC_SpinBox and option.frame:
            return self.spin_rect(option, part)
        if control == QStyle.CC_GroupBox and part == QStyle.SC_GroupBoxFrame:
            return option.rect.adjusted(0, 6, 0, 0)
        rect = super().subControlRect(control, option, part, widget)
        if (
            control == QStyle.CC_GroupBox
            and part == QStyle.SC_GroupBoxLabel
            and not option.subControls & QStyle.SC_GroupBoxCheckBox
        ):
            width = option.fontMetrics.horizontalAdvance(option.text.replace("&", "")) + 4
            rect = QRect(option.rect.left() + 7, option.rect.top(), width, option.fontMetrics.height())
            return QStyle.visualRect(option.direction, option.rect, rect)
        return rect

    def drawItemText(self, painter, rect, flags, palette, enabled, text, role=QPalette.NoRole):
        # GDI gives a centred line's odd pixel to the space below it, Qt to the space above.
        if flags & Qt.AlignVCenter and self.measured_painter(painter) and "\n" not in text:
            spare = rect.height() - painter.fontMetrics().height()
            rect = rect.adjusted(0, 0, 0, -(spare % 2))
        if role == QPalette.WindowText and not enabled and self.measured_painter(painter):
            # Windows etches static text: a white copy a pixel below and to the right.
            for offset, ink in ((1, "#ffffff"), (0, art.DISABLED_INK)):
                painter.setPen(QColor(ink))
                painter.drawText(rect.translated(offset, offset), flags, text)
            return
        super().drawItemText(painter, rect, flags, palette, enabled, text, role)

    @staticmethod
    def scroll_rect(option, part):
        level = option.orientation == Qt.Horizontal
        button, track, start, thumb = scroll_parts(option)
        length = option.rect.width() if level else option.rect.height()
        reverse = option.upsideDown != (level and option.direction == Qt.RightToLeft)
        end = button + track
        spans = {
            QStyle.SC_ScrollBarSubLine: (0, button),
            QStyle.SC_ScrollBarAddLine: (length - button, button),
            QStyle.SC_ScrollBarSubPage: (button, start - button),
            QStyle.SC_ScrollBarAddPage: (start + thumb, end - start - thumb),
            QStyle.SC_ScrollBarSlider: (start, thumb),
            QStyle.SC_ScrollBarGroove: (button, track),
        }
        if reverse:
            swaps = {
                QStyle.SC_ScrollBarSubLine: QStyle.SC_ScrollBarAddLine,
                QStyle.SC_ScrollBarSubPage: QStyle.SC_ScrollBarAddPage,
            }
            part = {**swaps, **{end: start for start, end in swaps.items()}}.get(part, part)
        at, extent = spans.get(part, (0, 0))
        cross = option.rect.height() if level else option.rect.width()
        rect = QRect(at, 0, extent, cross) if level else QRect(0, at, cross, extent)
        return rect.translated(option.rect.topLeft())

    @staticmethod
    def slider_rect(option, part):
        level = option.orientation == Qt.Horizontal
        length = option.rect.width() if level else option.rect.height()
        # Win32 drops the half pixel that Qt rounds up.
        half_pixels = QStyle.sliderPositionFromValue(
            option.minimum, option.maximum, option.sliderPosition, 2 * max(0, length - 26), option.upsideDown
        )
        travel = half_pixels // 2
        rect = {
            QStyle.SC_SliderHandle: QRect(8 + travel, 2, 11, 19),
            QStyle.SC_SliderGroove: QRect(8, 8, max(0, length - 16), 4),
        }.get(part, QRect())
        if not level:
            rect = QRect(rect.y(), rect.x(), rect.height(), rect.width())
        return rect.translated(option.rect.topLeft())

    @staticmethod
    def spin_rect(option, part):
        width, height = option.rect.width(), option.rect.height()
        half = height // 2
        rect = {
            QStyle.SC_SpinBoxUp: QRect(width - 18, 0, 18, half),
            QStyle.SC_SpinBoxDown: QRect(width - 18, half, 18, height - half),
            QStyle.SC_SpinBoxEditField: QRect(0, 1, max(0, width - 18), max(0, height - 7)),
            QStyle.SC_SpinBoxFrame: QRect(0, 0, width, height),
        }[part]
        return QStyle.visualRect(option.direction, option.rect, rect.translated(option.rect.topLeft()))

    def hitTestComplexControl(self, control, option, position, widget=None):
        if control != QStyle.CC_ScrollBar or not self.measured_widget(widget):
            return super().hitTestComplexControl(control, option, position, widget)
        parts = (
            QStyle.SC_ScrollBarSubLine,
            QStyle.SC_ScrollBarAddLine,
            QStyle.SC_ScrollBarSlider,
            QStyle.SC_ScrollBarSubPage,
            QStyle.SC_ScrollBarAddPage,
        )
        return next((part for part in parts if self.scroll_rect(option, part).contains(position)), QStyle.SC_None)

    def draw_scroll_bar(self, option, painter):
        level = option.orientation == Qt.Horizontal
        enabled = bool(option.state & QStyle.State_Enabled) and option.maximum > option.minimum
        paint_box(painter, option.rect, scroll_track(level))
        lines = (QStyle.SC_ScrollBarSubLine, QStyle.SC_ScrollBarAddLine)
        reverse = option.upsideDown != (level and option.direction == Qt.RightToLeft)
        directions = ("left", "right") if level else ("up", "down")
        for part, direction in zip(lines, directions[::-1] if reverse else directions, strict=True):
            area = self.scroll_rect(option, part)
            state = "" if enabled else ":disabled"
            if enabled and option.activeSubControls & part and option.state & QStyle.State_MouseOver:
                state = ":active" if option.state & QStyle.State_Sunken else ":hover"
                painter.fillRect(area, QColor("#b8d5eb" if state == ":active" else "#dcebf6"))
            paint_box(painter, area, scroll_button(direction, state))
        thumb = self.scroll_rect(option, QStyle.SC_ScrollBarSlider)
        if not enabled or thumb.isEmpty():
            return
        inset = (0, 1, 0, -1) if level else (1, 0, -1, 0)
        # Windows leaves the grip off a thumb shorter than its margins and the grip together.
        gripped = (thumb.width() if level else thumb.height()) > 16
        face = thumb.adjusted(*inset)
        if painter.deviceTransform().isScaling():
            paint_box(painter, face, scroll_thumb(level, gripped))
        else:
            paint_box(painter, face.adjusted(-1, -1, 1, 1), scroll_thumb_original(level, gripped))

    def draw_slider(self, option, painter):
        if option.subControls & QStyle.SC_SliderGroove:
            paint_box(painter, self.slider_rect(option, QStyle.SC_SliderGroove), slider_groove())
        if option.subControls & QStyle.SC_SliderHandle:
            level = option.orientation == Qt.Horizontal
            thumb = self.slider_rect(option, QStyle.SC_SliderHandle)
            paint_box(painter, thumb, slider_thumb(pseudo_class(option), level))

    def draw_spin_box(self, option, painter):
        enabled = bool(option.state & QStyle.State_Enabled)
        paint_box(painter, option.rect, spin_frame("" if enabled else ":disabled", "#ffffff" if enabled else "#f0f0f0"))
        if option.buttonSymbols == QAbstractSpinBox.NoButtons:
            return
        halves = (
            (QStyle.SC_SpinBoxUp, QAbstractSpinBox.StepUpEnabled, True),
            (QStyle.SC_SpinBoxDown, QAbstractSpinBox.StepDownEnabled, False),
        )
        for part, step, up in halves:
            held = option.activeSubControls & part
            state = pseudo_class(option) if held or not enabled else ""
            box = spin_button(state if option.stepEnabled & step else ":disabled", up)
            paint_box(painter, self.spin_rect(option, part), box)

    def drawComplexControl(self, control, option, painter, widget=None):
        if not self.measured_painter(painter):
            return super().drawComplexControl(control, option, painter, widget)
        if (
            control == QStyle.CC_ToolButton
            and option.toolButtonStyle == Qt.ToolButtonTextUnderIcon
            and isinstance(widget.parentWidget(), QToolBar)
            and not widget.menu()
        ):
            face = QStyleOptionToolButton(option)
            face.text, face.icon = "", QIcon()
            super().drawComplexControl(control, face, painter, widget)
            return self.draw_tool_label(option, painter)
        if control == QStyle.CC_GroupBox:
            # Windows never greys the title.
            option = QStyleOptionGroupBox(option)
            option.state |= QStyle.State_Enabled
        if control == QStyle.CC_ScrollBar:
            return self.draw_scroll_bar(option, painter)
        if control == QStyle.CC_Slider and option.tickPosition == QSlider.NoTicks:
            return self.draw_slider(option, painter)
        if control == QStyle.CC_SpinBox and option.frame:
            return self.draw_spin_box(option, painter)
        if control == QStyle.CC_ComboBox and not option.editable:
            state = pseudo_class(option)
            box = {"": art.RESTING, ":active": art.PRESSED}.get(state, state)
            drop = widget.property("chicago95-arrow-drop") if widget else None
            return paint_box(painter, option.rect, combo_box(box, drop or 0))
        return super().drawComplexControl(control, option, painter, widget)

    def drawPrimitive(self, element, option, painter, widget=None):
        if not self.measured_painter(painter):
            return super().drawPrimitive(element, option, painter, widget)
        if element in (QStyle.PE_IndicatorCheckBox, QStyle.PE_IndicatorRadioButton):
            return self.draw_indicator(element, option, painter)
        if element == QStyle.PE_IndicatorBranch and isinstance(widget, QTreeView):
            return self.draw_branch(option, painter)
        if element == QStyle.PE_FrameTabWidget and option.shape == QTabBar.RoundedNorth:
            strip = art.TAB_STRIP
            return paint_box(painter, option.rect.adjusted(0, -strip, 0, 0), tab_pane())
        if element == QStyle.PE_FrameGroupBox and not option.features & QStyleOptionFrame.Flat:
            return paint_box(painter, option.rect, group_box())
        if element == QStyle.PE_PanelLineEdit and isinstance(widget, QLineEdit) and widget.hasFrame():
            enabled = bool(option.state & QStyle.State_Enabled)
            fill = "#ffffff" if enabled and not widget.isReadOnly() else "#f0f0f0"
            return paint_box(painter, option.rect, edit_box(self.edit_state(option), fill))
        if element == QStyle.PE_Frame and isinstance(widget, (QPlainTextEdit, QTextEdit)):
            fill = option.palette.base().color().name()
            return paint_box(painter, option.rect, edit_box(self.edit_state(option), fill))
        return super().drawPrimitive(element, option, painter, widget)

    @staticmethod
    def edit_state(option):
        if option.state & QStyle.State_Enabled and option.state & QStyle.State_HasFocus:
            return ":focus-within"
        state = pseudo_class(option)
        return "" if state == ":active" else state

    @staticmethod
    def draw_indicator(element, option, painter):
        control = "check" if element == QStyle.PE_IndicatorCheckBox else "radio"
        mark = ":checked" if option.state & QStyle.State_On else ""
        if option.state & QStyle.State_NoChange:
            mark = ":indeterminate"
        state = pseudo_class(option)
        if painter.deviceTransform().isScaling():
            paint_box(painter, option.rect, drawing(f"{control}_face", state, mark))
        else:
            painter.drawImage(option.rect.topLeft(), indicator_bitmap(control, state, mark))

    @staticmethod
    def draw_branch(option, painter):
        rect = option.rect
        x, y = rect.left() + 12, rect.top() + 8
        item = bool(option.state & QStyle.State_Item)
        children = bool(option.state & QStyle.State_Children)
        dots = [(x, line) for line in range(rect.top(), y, 2)] if item and (not children or rect.top() > 0) else []
        if option.state & QStyle.State_Sibling:
            dots += [(x, line) for line in range(y if item else rect.top(), rect.bottom() + 1, 2)]
        if item:
            dots += [(line, y) for line in range(x, rect.right() + 1, 2)]
        for dot in dots:
            painter.fillRect(*dot, 1, 1, QColor("#6d6d6d"))
        if children:
            box = QRect(x - 4, y - 4, 9, 9)
            paint_box(painter, box, drawing("tree_expander", bool(option.state & QStyle.State_Open)))

    def drawControl(self, element, option, painter, widget=None):
        if not self.measured_painter(painter):
            return super().drawControl(element, option, painter, widget)
        if element == QStyle.CE_ShapedFrame and widget is not None and widget.inherits("QComboBoxPrivateContainer"):
            painter.setPen(QColor("#646464"))
            return painter.drawRect(option.rect.adjusted(0, 0, -1, -1))
        plain_button = QStyleOptionButton.Flat | QStyleOptionButton.HasMenu
        if element == QStyle.CE_PushButtonBevel and not option.features & plain_button:
            state = button_state(option)
            pulse = widget.findChild(DefaultPulse) if widget is not None else None
            if state == DEFAULT_BUTTON and pulse is not None:
                return paint_default_button(painter, option.rect, pulse.currentValue())
            return paint_box(painter, option.rect, button_box(state))
        if element == QStyle.CE_PushButtonLabel and option.icon.isNull() and not option.features & plain_button:
            return self.draw_caption(painter, option, option.rect.translated(0, -1), art.DISABLED_INK)
        if element in (QStyle.CE_MenuBarEmptyArea, QStyle.CE_MenuBarItem) and isinstance(widget, QMenuBar):
            painter.save()
            painter.setClipRect(option.rect, Qt.IntersectClip)
            paint_box(painter, QRect(0, 0, widget.width(), art.MENU_HEIGHT), menu_glaze())
            painter.restore()
            if element == QStyle.CE_MenuBarEmptyArea:
                return None
            if option.state & QStyle.State_Enabled and not option.state & (QStyle.State_Selected | QStyle.State_Sunken):
                painter.setPen(QColor(art.INK))
                flags = Qt.AlignTop
                shown = self.styleHint(QStyle.SH_UnderlineShortcut, option, widget)
                flags |= Qt.TextShowMnemonic if shown else Qt.TextShowMnemonic | Qt.TextHideMnemonic
                return draw_centred(painter, option.rect.adjusted(0, 1, 0, 0), flags, option.text)
        if element == QStyle.CE_ItemViewItem and isinstance(widget, QTreeView) and not widget.header().isVisible():
            return self.draw_tree_item(option, painter, widget)
        if (
            element == QStyle.CE_ItemViewItem
            and isinstance(widget, QTreeView)
            and not option.state & QStyle.State_Selected
        ):
            return QCommonStyle.drawControl(self, element, option, painter, widget)
        if element in (QStyle.CE_CheckBoxLabel, QStyle.CE_RadioButtonLabel) and option.icon.isNull():
            top = (option.rect.height() - option.fontMetrics.height()) // 2
            return self.draw_line(painter, option, option.rect.adjusted(0, top, 0, 0), option.text, art.DISABLED_INK)
        if element in (QStyle.CE_CheckBox, QStyle.CE_RadioButton):
            return QCommonStyle.drawControl(self, element, option, painter, widget)
        if element == QStyle.CE_ComboBoxLabel and not option.editable and option.currentIcon.isNull():
            field = option.rect.adjusted(3, 0, -17, 0)
            field.setTop(line_top(option.rect, option.fontMetrics.height()))
            return self.draw_line(painter, option, field, option.currentText, art.DISABLED_INK)
        if element == QStyle.CE_TabBarTabShape and self.plain_tab(option):
            return self.draw_tab(option, painter)
        if element == QStyle.CE_TabBarTabLabel and self.plain_tab(option):
            leading = option.position in (option.TabPosition.Beginning, option.TabPosition.OnlyOneTab)
            left = TAB_PADDING + (TAB_REACH if leading else 0)
            top = 3 if option.state & QStyle.State_Selected else 5
            return self.draw_line(painter, option, option.rect.adjusted(left, top, 0, 0), option.text, art.DISABLED_INK)
        if element == QStyle.CE_ProgressBar and option.maximum > option.minimum:
            self.draw_progress(option, painter)
            return (
                super().drawControl(QStyle.CE_ProgressBarLabel, option, painter, widget) if option.textVisible else None
            )
        if (
            element in (QStyle.CE_HeaderSection, QStyle.CE_HeaderEmptyArea)
            and isinstance(widget, QHeaderView)
            and widget.orientation() == Qt.Horizontal
            and not option.state & (QStyle.State_Sunken | QStyle.State_MouseOver)
        ):
            box = header_button() if element == QStyle.CE_HeaderSection else header_filler()
            return paint_box(painter, option.rect, box)
        return super().drawControl(element, option, painter, widget)

    @staticmethod
    def draw_tool_label(option, painter):
        """The caption keeps its place under the image row, whatever height the bar leaves the button."""
        enabled = bool(option.state & QStyle.State_Enabled)
        size = option.iconSize
        image = QRect(
            option.rect.center().x() + 1 - size.width() // 2, option.rect.top() + 2, size.width(), size.height()
        )
        option.icon.paint(painter, image, Qt.AlignCenter, QIcon.Normal if enabled else QIcon.Disabled)
        painter.setPen(QColor(art.INK if enabled else art.DISABLED_INK))
        line = option.rect.adjusted(0, size.height() + 4, 0, 0)
        draw_centred(painter, line, Qt.AlignTop | Qt.TextShowMnemonic, option.text)

    def draw_tree_item(self, option, painter, widget):
        """A tree marks the caption alone, grey without the focus, and sets its text above the row's middle."""
        item = QStyleOptionViewItem(option)
        if option.state & QStyle.State_Selected and not widget.allColumnsShowFocus():
            width = min(option.rect.width(), option.fontMetrics.horizontalAdvance(option.text) + 4)
            size = QSize(width, option.rect.height())
            focused = option.state & QStyle.State_Active and widget.hasFocus()
            inset = QPoint(3 if option.direction == Qt.LeftToRight else -3, 0)
            caption = QStyle.alignedRect(option.direction, option.displayAlignment, size, option.rect).translated(inset)
            painter.fillRect(caption, QColor("#3399ff" if focused else "#f0f0f0"))
            item.state &= ~QStyle.State_Selected
            item.palette.setColor(QPalette.Text, QColor("#ffffff" if focused else art.INK))
        if widget.rootIsDecorated() and option.index.column() == 0 and option.direction == Qt.LeftToRight:
            # The branch guide runs on to the caption, past the edge of Qt's branch area.
            painter.fillRect(option.rect.left() + 1, option.rect.top() + 8, 1, 1, QColor("#6d6d6d"))
        spare = option.rect.height() - option.fontMetrics.height()
        item.rect = option.rect.adjusted(0, 0, 0, -(spare % 2))
        QCommonStyle.drawControl(self, QStyle.CE_ItemViewItem, item, painter, widget)

    @staticmethod
    def draw_caption(painter, option, rect, disabled_ink):
        painter.setPen(QColor(art.INK if option.state & QStyle.State_Enabled else disabled_ink))
        draw_centred(painter, rect, Qt.AlignVCenter | Qt.TextShowMnemonic, option.text)

    @staticmethod
    def draw_line(painter, option, rect, text, disabled_ink):
        painter.setPen(QColor(art.INK if option.state & QStyle.State_Enabled else disabled_ink))
        painter.drawText(rect, Qt.AlignLeft | Qt.AlignTop | Qt.TextShowMnemonic, text)

    @staticmethod
    def draw_tab(option, painter):
        positions = option.TabPosition
        first = option.position in (positions.Beginning, positions.OnlyOneTab)
        last = option.position in (positions.End, positions.OnlyOneTab)
        body = option.rect.adjusted(TAB_REACH if first else 0, 0, -TAB_REACH if last else 0, 0)
        if option.state & QStyle.State_Selected:
            return paint_box(painter, body.adjusted(-TAB_REACH, 0, TAB_REACH, 0), selected_tab())
        # Only the last tab stops short of its own box; the pane's top line runs on below them all.
        paint_box(painter, body.adjusted(0, 0, 0, -1), resting_tab(0, 2 if last else 0))
        painter.fillRect(option.rect.left(), option.rect.bottom(), option.rect.width(), 1, QColor(art.TAB_EDGE))

    @staticmethod
    def draw_progress(option, painter):
        level = bool(option.state & QStyle.State_Horizontal)
        trough, fill = progress_boxes(level)
        paint_box(painter, option.rect, trough)
        share = (option.progress - option.minimum) / (option.maximum - option.minimum)
        inside = option.rect.adjusted(1, 1, -1, -1)
        length = inside.width() if level else inside.height()
        # Windows floors a level bar's half one pixel short of the middle.
        extent = length if share >= 1 else math.floor((length - int(level)) * max(0, share))
        if extent == 0:
            return
        reverse = option.invertedAppearance != (level and option.direction == Qt.RightToLeft)
        if level:
            left = inside.right() + 1 - extent if reverse else inside.left()
            return paint_box(painter, QRect(left, inside.top(), extent, inside.height()), fill)
        top = inside.top() if reverse else inside.bottom() + 1 - extent
        paint_box(painter, QRect(inside.left(), top, inside.width(), extent + (0 if reverse else 1)), fill)
