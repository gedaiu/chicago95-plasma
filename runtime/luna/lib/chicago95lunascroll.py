"""Windows XP Luna scroll bars and sliders for LunaStyle.

The scroll bar's tiles and the track bar's thumb are vector art shared with the GTK theme (chicago95lunatiles.py,
chicago95lunaslider.py), fitted to luna.msstyles. At 120 DPI both are XP's own, larger resources.
"""

from functools import cache, lru_cache

import chicago95lunaoriginals as originals
import chicago95lunatiles as tiles
from chicago95luna import paint_chevron, window_cells
from chicago95lunaslider import (
    GROOVE_END_GLINT,
    GROOVE_ROWS,
    GROOVES,
    THUMB_120_SIZE,
    THUMB_SIZE,
    TRACK_INSETS,
    thumb_svg,
)
from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPolygonF, QTransform
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QSlider, QStyle

SCROLL_EXTENT = 17
TICK_INK = "#A1A192"


def part_state(option, sub_control):
    if not option.state & QStyle.State_Enabled:
        return "disabled"
    active = bool(option.activeSubControls & sub_control)
    return {
        (True, True): "pressed",
        (True, False): "hover" if option.state & QStyle.State_MouseOver else "normal",
    }.get((active, bool(option.state & QStyle.State_Sunken)), "normal")


@cache
def renderer(svg):
    return QSvgRenderer(svg.encode())


def paint_trough(painter, rect, horizontal, state="normal"):
    if originals.applies(painter):
        name = "scroll-track" if horizontal else "scroll-track-upright"
        originals.paint(painter, rect, name, originals.STATE_FRAMES[state])
        return
    cross = rect.height() if horizontal else rect.width()
    renderer(tiles.scroll_trough_svg(horizontal, cross=cross)).render(painter, QRectF(rect))


def paint_stepper(painter, rect, horizontal, forward, state):
    if originals.applies(painter):
        direction = (("up", "down"), ("left", "right"))[horizontal][forward]
        index = originals.SCROLL_ARROWS[direction] + originals.STATE_FRAMES[state]
        originals.paint(painter, rect, "scroll-button", index)
        place = originals.SCROLL_ARROW_PLACE
        originals.paint_whole(painter, rect.topLeft() + QPoint(place, place), "scroll-arrow", index)
        return
    cross = rect.height() if horizontal else rect.width()
    svg = tiles.scroll_stepper_svg(horizontal, forward, state, cross=cross, include_chevron=False)
    renderer(svg).render(painter, QRectF(rect))
    chevron = tiles.scroll_chevron(cross, horizontal, forward)
    paint_chevron(painter, rect.topLeft(), chevron, tiles.TILE_INKS[state])


def paint_original_thumb(painter, rect, length, turn, state):
    index = originals.STATE_FRAMES[state]
    originals.paint(painter, rect, f"scroll-thumb{turn}", index)
    if length < tiles.SCROLL_GRIPPED_LENGTH:
        return
    grip = originals.frame(f"scroll-grip{turn}", index)
    place = QPoint((rect.width() - len(grip[0])) // 2, (rect.height() - len(grip)) // 2)
    originals.paint_whole(painter, rect.topLeft() + place, f"scroll-grip{turn}", index)


def paint_scroll_slider(painter, rect, horizontal, state):
    length, cross = (rect.width(), rect.height()) if horizontal else (rect.height(), rect.width())
    if originals.applies(painter):
        paint_original_thumb(painter, rect, length, "" if horizontal else "-upright", state)
        return
    renderer(tiles.scroll_thumb_svg(horizontal, max(length, 6), state, cross=cross)).render(painter, QRectF(rect))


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
    enabled = option.state & QStyle.State_Enabled
    paint_trough(painter, option.rect, horizontal, "normal" if enabled else "disabled")
    rtl = horizontal and option.direction == Qt.RightToLeft
    for line, sub_control in ((False, QStyle.SC_ScrollBarSubLine), (True, QStyle.SC_ScrollBarAddLine)):
        forward = line != rtl
        state = part_state(option, sub_control) if scrollable else "disabled"
        paint_stepper(painter, rect_of(sub_control), horizontal, forward, state)
    slider = rect_of(QStyle.SC_ScrollBarSlider)
    if option.state & QStyle.State_Enabled and scrollable:
        paint_scroll_slider(painter, slider, horizontal, part_state(option, QStyle.SC_ScrollBarSlider))


def slider_parts(cells, fraction, size, point="after"):
    """The groove and the thumb of a horizontal track bar as XP places them: the thumb runs between the groove's round
    ends, near the edge it points away from, or in the middle between two rows of marks."""
    inset, gap = TRACK_INSETS[size]
    thumb_width, thumb_height = size
    spare = cells.height() - thumb_height
    top = cells.top() + {"after": gap, "before": spare - gap, None: spare // 2}[point]
    groove_top = top + (thumb_height - GROOVE_ROWS - inset if point == "before" else inset)
    groove = QRect(cells.left() + inset, groove_top, cells.width() - 2 * inset, GROOVE_ROWS)
    channel = groove.adjusted(1, 0, -1, 0)
    travel = max(0, channel.width() - thumb_width)
    start = min(channel.left(), cells.left() + (cells.width() - thumb_width) // 2)
    # XP's 120-DPI thumb rounds to the nearest pixel, its 96-DPI one down.
    travelled = int(fraction * travel + (0.5 if size == THUMB_120_SIZE else 0))
    return groove, QRect(start + travelled, top, thumb_width, thumb_height)


def slider_point(option):
    return {QSlider.TicksAbove: "before", QSlider.TicksBothSides: None}.get(option.tickPosition, "after")


def slider_fraction(option, value):
    fraction = (value - option.minimum) / max(option.maximum - option.minimum, 1)
    return 1 - fraction if option.upsideDown else fraction


def mirrored(rect):
    return QRect(rect.top(), rect.left(), rect.height(), rect.width())


def track_bar_rects(option):
    """Where the channel and the thumb of a track bar lie at 96 DPI, for hits and marks as well as for painting."""
    turn = QRect if option.orientation == Qt.Horizontal else mirrored
    fraction = slider_fraction(option, option.sliderPosition)
    groove, thumb = slider_parts(turn(option.rect), fraction, THUMB_SIZE, slider_point(option))
    return turn(groove.adjusted(1, 0, -1, 0)), turn(thumb)


def paint_groove(painter, groove, orientation):
    """A round-ended groove, lit from its bottom right: a dark line, a two-pixel face and a bright line."""
    edge, face, glint = GROOVES[orientation]
    rows = QLinearGradient(0, groove.top() + 0.5, 0, groove.bottom() + 0.5)
    rows.setStops([(0, QColor(edge)), (1 / 3, QColor(face[0])), (2 / 3, QColor(face[1])), (1, QColor(glint))])
    shade = QLinearGradient(groove.left(), 0, groove.left() + 3, 0)
    shade.setStops([(0, QColor(edge)), (1, QColor(0, 0, 0, 0))])
    ends = QPainterPath()
    ends.addRoundedRect(QRectF(groove), 1.5, 1.5)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.fillPath(ends, rows)
    painter.setClipPath(ends, Qt.IntersectClip)
    painter.fillRect(QRect(groove.left(), groove.top(), 3, groove.height()), shade)
    painter.fillRect(QRect(groove.right() - 1, groove.top(), 2, groove.height()), QColor(GROOVE_END_GLINT))


THUMB_POINTS = {"after": "", "before": "-before", None: "-both"}


def paint_original_track_bar(painter, option, state):
    horizontal, point = option.orientation == Qt.Horizontal, slider_point(option)
    turn = QRect if horizontal else mirrored
    fraction = slider_fraction(option, option.sliderPosition)
    groove, thumb = slider_parts(turn(option.rect), fraction, THUMB_SIZE, point)
    originals.paint(painter, turn(groove), "slider-track")
    name = f"slider-thumb{'' if horizontal else '-upright'}{THUMB_POINTS[point]}"
    originals.paint_whole(painter, turn(thumb).topLeft(), name, originals.THUMB_FRAMES[state])


def paint_track_bar(painter, option, state):
    """The vertical track bar is the horizontal one seen in a mirror on the diagonal."""
    if originals.applies(painter):
        paint_original_track_bar(painter, option, state)
        return
    state = "hover" if state == "focused" else state
    horizontal, point = option.orientation == Qt.Horizontal, slider_point(option)
    size = THUMB_120_SIZE if painter.device().devicePixelRatioF() == 1.25 else THUMB_SIZE
    painter.save()
    cells = window_cells(painter, option.rect)
    if not horizontal:
        painter.setTransform(QTransform(0, 1, 1, 0, 0, 0), True)
        cells = mirrored(cells)
    groove, thumb = slider_parts(cells, slider_fraction(option, option.sliderPosition), size, point)
    painter.save()
    paint_groove(painter, groove, "horizontal" if horizontal else "vertical")
    painter.restore()
    renderer(thumb_svg(True, state, point, size=size)).render(painter, QRectF(thumb))
    painter.restore()


def paint_tick_marks(painter, option, style, widget):
    horizontal = option.orientation == Qt.Horizontal
    turn = QRect if horizontal else mirrored
    channel, handle = (
        turn(style.subControlRect(QStyle.CC_Slider, option, part, widget))
        for part in (QStyle.SC_SliderGroove, QStyle.SC_SliderHandle)
    )
    interval = option.tickInterval or option.pageStep or 1
    # Do not paint the same pixel millions of times for very large ranges.
    interval = max(interval, (option.maximum - option.minimum) // max(channel.width(), 1), 1)
    overhang = 1 if painter.device().devicePixelRatioF() == 1 else 0
    travel = channel.width() - handle.width() + 2 * overhang
    for value in range(option.minimum, option.maximum + 1, interval):
        centre = channel.left() - overhang + round(slider_fraction(option, value) * travel) + handle.width() // 2
        for side, edge in ((QSlider.TicksAbove, handle.top() - 5), (QSlider.TicksBelow, handle.bottom() + 3)):
            if option.tickPosition in (side, QSlider.TicksBothSides):
                painter.fillRect(turn(QRect(centre, edge, 1, 3)), QColor(TICK_INK))


def paint_slider(painter, option, style, widget):
    state = part_state(option, QStyle.SC_SliderHandle)
    focused = widget is not None and widget.property("showTrackbarFocus") and option.state & QStyle.State_HasFocus
    if state == "normal" and focused:
        state = "focused"
    paint_track_bar(painter, option, state)
    if option.subControls & QStyle.SC_SliderTickmarks and option.tickPosition != QSlider.NoTicks:
        paint_tick_marks(painter, option, style, widget)
    if focused:
        from chicago95ui import paint_focus_dots

        painter.save()
        painter.setCompositionMode(QPainter.CompositionMode_Difference)
        paint_focus_dots(painter, QRectF(option.rect), Qt.white)
        painter.restore()
