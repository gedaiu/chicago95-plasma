"""Windows XP Luna scroll bars and sliders for LunaStyle.

Measured from the B00merang Windows XP Luna theme's bitmaps (averaged, not copied) and the XP notepad reference
(tests/references/xpnotepad.png, x=577..592 y=53..380 is a disabled scroll bar):

  trough       17px wide, a gradient across the bar #EEEDE5 .. #F4F3EE .. #FEFEFB
  stepper      17x17, rounded 2.5, vertical gradient; arrow #245CAB, 7x4
               normal #E1EBF8 #CADBF3 #B6CEEF   hover #FBFCFE #DDE8F8 #CADBF3   pressed #79A5E2 #93B6E8 #B6CEEF
               disabled gradient #EEEEE7 .. #E6E6DC, border #C9C9B6, arrow #C9C9C2
  slider       same family, the gradient across the bar: normal #CADBF3 .. #B6CEEF, hover #DDE8F8 .. #D2E1F5,
               pressed #B3CCEE .. #97B9E8; a grip of four #98BAE9 lines each over a #ECF2FB line
  track bar    1px neutral-grey groove, with no white highlight; thumb 11x21 gradient #F7F7F4 #F3F3EF #DCDCD9 #C3C3C0,
               border #B5C4CD top and left, #778892 bottom and right; green normal caps, orange hover caps;
               a pointed end faces a single row of tick marks, a rectangular thumb serves unmarked/two-sided ranges
"""

from functools import cache, lru_cache

from chicago95luna import blend_rows, fill_rows, half_up, rounded_path, stroke_rounded, window_cells
from chicago95lunaslider import GROOVE_120, GROOVE_ROWS, THUMB_120_SIZE, thumb_120_svg, thumb_pixels
from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QTransform
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QSlider, QStyle

SCROLL_EXTENT = 17
GROOVE_120_INSET = 10
GROOVE_120_ROWS = 4
THUMB_120_TOP = 3
TROUGH_STOPS = ("#EEEDE5", "#FEFEFB")
ARROW = "#245CAB"
ARROW_DISABLED = "#C9C9C2"
STEPPER_FACES = {
    "normal": ("#E1EBF8", "#CADBF3", "#B6CEEF"),
    "hover": ("#FBFCFE", "#DDE8F8", "#CADBF3"),
    "pressed": ("#79A5E2", "#93B6E8", "#B6CEEF"),
    "disabled": ("#EEEEE7", "#EBEBE3", "#E6E6DC"),
}
STEPPER_BORDERS = {"normal": "#89B0E6", "hover": "#89B0E6", "pressed": "#6D9DE0", "disabled": "#C9C9B6"}
SLIDER_FACES = {"normal": ("#CADBF3", "#B6CEEF"), "hover": ("#DDE8F8", "#D2E1F5"), "pressed": ("#B3CCEE", "#97B9E8")}
GRIP_DARK, GRIP_LIGHT = "#98BAE9", "#ECF2FB"
GRIP_LINES = 4
ARROW_POINTS = {
    "up": ((-3.5, 2), (0, -2), (3.5, 2)),
    "down": ((-3.5, -2), (3.5, -2), (0, 2)),
    "left": ((2, -3.5), (-2, 0), (2, 3.5)),
    "right": ((-2, -3.5), (2, 0), (-2, 3.5)),
}


def part_state(option, sub_control):
    if not option.state & QStyle.State_Enabled:
        return "disabled"
    active = bool(option.activeSubControls & sub_control)
    return {
        (True, True): "pressed",
        (True, False): "hover" if option.state & QStyle.State_MouseOver else "normal",
    }.get((active, bool(option.state & QStyle.State_Sunken)), "normal")


def fill_stripes(painter, rect, horizontal, colours):
    for index, colour in enumerate(colours):
        stripe = (
            QRect(rect.left(), rect.top() + index, rect.width(), 1)
            if horizontal
            else QRect(rect.left() + index, rect.top(), 1, rect.height())
        )
        painter.fillRect(stripe, QColor(colour))


def paint_trough(painter, rect, horizontal):
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, False)
    fill_stripes(painter, rect, horizontal, blend_rows(*TROUGH_STOPS, rect.height() if horizontal else rect.width()))
    painter.restore()


def paint_arrow(painter, rect, direction, colour):
    centre = QPointF(rect.center()) + QPointF(0.5, 0.5)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, False)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(colour))
    painter.drawPolygon(QPolygonF([centre + QPointF(*point) for point in ARROW_POINTS[direction]]))
    painter.restore()


def paint_stepper(painter, rect, direction, state):
    stops = STEPPER_FACES[state]
    half = max(rect.height() // 2, 1)
    colours = blend_rows(stops[0], stops[1], half) + blend_rows(stops[1], stops[2], rect.height() - half)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setClipPath(rounded_path(rect, 2.5), Qt.IntersectClip)
    painter.setRenderHint(QPainter.Antialiasing, False)
    fill_rows(painter, rect, colours)
    painter.restore()
    stroke_rounded(painter, rect, 2.5, STEPPER_BORDERS[state])
    paint_arrow(painter, rect, direction, ARROW_DISABLED if state == "disabled" else ARROW)


def paint_grip(painter, rect, horizontal):
    thickness = GRIP_LINES * 2
    long_side, short_side = (rect.width(), rect.height()) if horizontal else (rect.height(), rect.width())
    if long_side < thickness + 6:
        return
    start = (short_side - thickness) // 2
    for line in range(GRIP_LINES):
        for shade, offset in ((GRIP_DARK, 0), (GRIP_LIGHT, 1)):
            across = start + line * 2 + offset
            band = (
                QRect(
                    rect.left() + (rect.width() - thickness) // 2 + line * 2 + offset,
                    rect.top() + 3,
                    1,
                    rect.height() - 6,
                )
                if horizontal
                else QRect(rect.left() + 3, rect.top() + across, rect.width() - 6, 1)
            )
            painter.fillRect(band, QColor(shade))


def paint_scroll_slider(painter, rect, horizontal, state):
    stops = SLIDER_FACES[state]
    across = rect.height() if horizontal else rect.width()
    shades = blend_rows(*stops, across)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setClipPath(rounded_path(rect, 2.5), Qt.IntersectClip)
    painter.setRenderHint(QPainter.Antialiasing, False)
    fill_stripes(painter, rect, horizontal, shades)
    painter.restore()
    stroke_rounded(painter, rect, 2.5, STEPPER_BORDERS[state])
    paint_grip(painter, rect, horizontal)


def stepper_direction(horizontal, line):
    return {(True, "sub"): "left", (True, "add"): "right", (False, "sub"): "up", (False, "add"): "down"}[
        (horizontal, line)
    ]


@lru_cache(maxsize=128)
def scroll_120_renderer(part, horizontal, state="normal", forward=False, length=0):
    from chicago95lunamarks import scrollbar_120_stepper_svg, scrollbar_120_thumb_svg, scrollbar_120_trough_svg

    if part == "trough":
        svg = scrollbar_120_trough_svg(horizontal)
    elif part == "stepper":
        svg = scrollbar_120_stepper_svg(horizontal, forward, state, include_arrow=False, square_top=True)
    else:
        svg = scrollbar_120_thumb_svg(length, horizontal, state, square_top=True)
    return QSvgRenderer(svg.encode())


def paint_scroll_bar_120(painter, option):
    from chicago95lunamarks import SCROLL_120_CROSS, SCROLL_120_STEPPER, scrollbar_120_arrow_points
    from chicago95ui import begin_device_pixel_paint

    rect = begin_device_pixel_paint(painter, option.rect)
    horizontal = bool(option.state & QStyle.State_Horizontal)
    length, cross = (rect.width(), rect.height()) if horizontal else (rect.height(), rect.width())
    extent = min(SCROLL_120_STEPPER, length // 2)

    def part_rect(start, size):
        return QRectF(start, 0, size, cross) if horizontal else QRectF(0, start, cross, size)

    scroll_120_renderer("trough", horizontal).render(painter, QRectF(rect))
    scrollable = option.maximum > option.minimum
    rtl = horizontal and option.direction == Qt.RightToLeft
    for forward, control in ((False, QStyle.SC_ScrollBarSubLine), (True, QStyle.SC_ScrollBarAddLine)):
        state = part_state(option, control) if scrollable else "disabled"
        trailing = forward != rtl
        destination = part_rect(length - extent if trailing else 0, extent)
        scroll_120_renderer("stepper", horizontal, state, trailing).render(painter, destination)
        # QtSVG antialiases polygons even with crispEdges. Draw the shared
        # chevron on the native grid without smoothing the diagonal arms.
        painter.save()
        painter.translate(destination.topLeft())
        if not horizontal:
            from PySide6.QtGui import QTransform

            painter.setTransform(QTransform(0, 1, 1, 0, 0, 0), True)
        painter.scale(extent / SCROLL_120_STEPPER, cross / SCROLL_120_CROSS)
        painter.setRenderHint(QPainter.Antialiasing, False)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#cecbc6" if state == "disabled" else "#4b6083"))
        painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in scrollbar_120_arrow_points(horizontal, trailing)]))
        painter.restore()
    if option.state & QStyle.State_Enabled and scrollable:
        track = max(0, length - 2 * extent)
        span = option.maximum - option.minimum
        thumb = min(track, max(8, round(track * option.pageStep / max(1, span + option.pageStep))))
        position = QStyle.sliderPositionFromValue(
            option.minimum, option.maximum, option.sliderPosition, track - thumb, option.upsideDown
        )
        state = part_state(option, QStyle.SC_ScrollBarSlider)
        scroll_120_renderer("thumb", horizontal, state, length=thumb).render(
            painter, part_rect(extent + position, thumb)
        )
    painter.restore()


def paint_scroll_bar(painter, option, style, widget):
    if abs(painter.device().devicePixelRatioF() - 1.25) < 0.001:
        paint_scroll_bar_120(painter, option)
        return
    horizontal = bool(option.state & QStyle.State_Horizontal)
    rect_of = lambda sub_control: style.subControlRect(QStyle.CC_ScrollBar, option, sub_control, widget)  # noqa: E731
    scrollable = option.maximum > option.minimum
    paint_trough(painter, option.rect, horizontal)
    for line, sub_control in (("sub", QStyle.SC_ScrollBarSubLine), ("add", QStyle.SC_ScrollBarAddLine)):
        state = part_state(option, sub_control) if scrollable else "disabled"
        paint_stepper(painter, rect_of(sub_control), stepper_direction(horizontal, line), state)
    slider = rect_of(QStyle.SC_ScrollBarSlider)
    if option.state & QStyle.State_Enabled and scrollable:
        paint_scroll_slider(painter, slider, horizontal, part_state(option, QStyle.SC_ScrollBarSlider))


def paint_slider_groove(painter, rect, horizontal):
    thickness = len(GROOVE_ROWS)
    centre = rect.center()
    groove = (
        QRect(rect.left(), centre.y() - thickness // 2, rect.width(), thickness)
        if horizontal
        else QRect(centre.x() - thickness // 2, rect.top(), thickness, rect.height())
    )
    fill_stripes(painter, groove, horizontal, GROOVE_ROWS)


def paint_thumb(painter, rect, horizontal, state, point=None):
    """The thumb's pixel art at the device's own scale, so a HiDPI pointer is a straight diagonal."""
    scale = max(1, round(painter.device().devicePixelRatio()))
    pixels = thumb_pixels(rect.width(), rect.height(), horizontal, state, point, scale)
    art = QImage(len(pixels[0]), len(pixels), QImage.Format_ARGB32)
    art.fill(Qt.transparent)
    for y, row in enumerate(pixels):
        for x, colour in enumerate(row):
            if colour is not None:
                art.setPixelColor(x, y, QColor(colour))
    art.setDevicePixelRatio(scale)
    painter.drawImage(rect.topLeft(), art)


@cache
def thumb_120(horizontal, state):
    return QSvgRenderer(thumb_120_svg(horizontal, state).encode())


def slider_120_parts(cells, fraction):
    """The groove and the thumb of a horizontal 120-DPI track bar in device pixels, as XP places them: the groove
    ten pixels in from both ends, the thumb from three pixels under the top and ten above the groove."""
    groove = QRect(cells.left() + GROOVE_120_INSET, cells.top() + THUMB_120_TOP + GROOVE_120_INSET, 0, GROOVE_120_ROWS)
    groove.setWidth(cells.width() - 2 * GROOVE_120_INSET)
    thumb_width, thumb_height = THUMB_120_SIZE
    channel = groove.adjusted(1, 0, -1, 0)
    travel = max(0, channel.width() - thumb_width)
    start = min(channel.left(), cells.left() + (cells.width() - thumb_width) // 2)
    thumb = QRect(start + half_up(fraction * travel), cells.top() + THUMB_120_TOP, thumb_width, thumb_height)
    return groove, thumb


def paint_groove_120(painter, groove, orientation):
    """A round-ended groove, lit from its bottom right: a dark line, a two-pixel face and a bright line."""
    edge, face, glint = GROOVE_120[orientation]
    rows = QLinearGradient(0, groove.top() + 0.5, 0, groove.bottom() + 0.5)
    rows.setStops([(0, QColor(edge)), (1 / 6, QColor(face[0])), (5 / 6, QColor(face[1])), (1, QColor(glint))])
    shade = QLinearGradient(groove.left(), 0, groove.left() + 3, 0)
    shade.setStops([(0, QColor(edge)), (1, QColor(0, 0, 0, 0))])
    ends = QPainterPath()
    ends.addRoundedRect(QRectF(groove), 1.5, 1.5)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.fillPath(ends, rows)
    painter.setClipPath(ends, Qt.IntersectClip)
    painter.fillRect(QRect(groove.left(), groove.top(), 3, groove.height()), shade)


def paint_slider_120(painter, option, point, state):
    """XP's 120-DPI track bar in device pixels. The vertical one is the horizontal one seen in a mirror on the
    diagonal; so is a thumb that points up, in a mirror on its own middle."""
    horizontal = option.orientation == Qt.Horizontal
    span = max(option.maximum - option.minimum, 1)
    fraction = (option.sliderPosition - option.minimum) / span
    painter.save()
    cells = window_cells(painter, option.rect)
    painter.translate(cells.topLeft())
    if not horizontal:
        painter.setTransform(QTransform(0, 1, 1, 0, 0, 0), True)
    extent = QRect(0, 0, *(cells.size() if horizontal else cells.size().transposed()).toTuple())
    groove, thumb = slider_120_parts(extent, 1 - fraction if option.upsideDown else fraction)
    painter.save()
    paint_groove_120(painter, groove, "horizontal" if horizontal else "vertical")
    painter.restore()
    if point == "before":
        painter.translate(0, 2 * thumb.center().y() + 1)
        painter.scale(1, -1)
    thumb_120(True, state).render(painter, QRectF(thumb))
    painter.restore()


def paint_slider(painter, option, style, widget):
    horizontal = option.orientation == Qt.Horizontal
    state = part_state(option, QStyle.SC_SliderHandle)
    focused = widget is not None and widget.property("showTrackbarFocus") and option.state & QStyle.State_HasFocus
    if state == "normal" and focused:
        state = "hover"
    point = {QSlider.TicksAbove: "before", QSlider.TicksBelow: "after"}.get(option.tickPosition)
    groove = style.subControlRect(QStyle.CC_Slider, option, QStyle.SC_SliderGroove, widget)
    handle = style.subControlRect(QStyle.CC_Slider, option, QStyle.SC_SliderHandle, widget)
    if painter.device().devicePixelRatioF() == 1.25 and option.tickPosition != QSlider.TicksBothSides:
        paint_slider_120(painter, option, point, state)
    else:
        groove.adjust(5 if horizontal else 0, 0 if horizontal else 5, -5 if horizontal else 0, 0 if horizontal else -5)
        paint_slider_groove(painter, groove, horizontal)
        paint_thumb(painter, handle, horizontal, state, point)
    if option.subControls & QStyle.SC_SliderTickmarks and option.tickPosition != QSlider.NoTicks:
        interval = option.tickInterval or option.pageStep or 1
        span = max(option.maximum - option.minimum, 1)
        # Do not paint the same pixel millions of times for very large ranges.
        extent = option.rect.width() if horizontal else option.rect.height()
        interval = max(interval, span // max(extent, 1), 1)
        for value in range(option.minimum, option.maximum + 1, interval):
            fraction = (value - option.minimum) / span
            if option.upsideDown:
                fraction = 1 - fraction
            start = option.rect.left() if horizontal else option.rect.top()
            length = option.rect.width() - handle.width() if horizontal else option.rect.height() - handle.height()
            centre = start + round(fraction * length) + (handle.width() if horizontal else handle.height()) // 2
            for before, side in ((True, QSlider.TicksAbove), (False, QSlider.TicksBelow)):
                if option.tickPosition in (side, QSlider.TicksBothSides):
                    edge = (
                        (handle.top() - 5 if before else handle.bottom() + 3)
                        if horizontal
                        else (handle.left() - 5 if before else handle.right() + 3)
                    )
                    tick = QRect(centre, edge, 1, 3) if horizontal else QRect(edge, centre, 3, 1)
                    painter.fillRect(tick, QColor("#ACA899"))
    if focused:
        painter.save()
        painter.setPen(QPen(QColor("#333333"), 0, Qt.DotLine))
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(option.rect.adjusted(0, 0, -1, -1))
        painter.restore()
