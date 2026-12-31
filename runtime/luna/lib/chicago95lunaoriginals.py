"""Windows XP's own control bitmaps for a scale of 100%, painted by Qt or layered for the GTK sheets.

Windows gives each pixel of a stretched middle the bitmap's line under its centre: between two rows the earlier one,
between two columns the later one.
"""

from functools import cache
from itertools import groupby
from pathlib import Path
from typing import NamedTuple

from aero_gtk4 import layers_css
from aero_originals import NOTHING, bands, nine, picture, read_strip, strip
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QImage

WINDOW = (236, 233, 216)
FOLDER = Path(__file__).with_name("luna-originals")


class Part(NamedTuple):
    frames: int = 1
    # Fixed pixels at the left, right, top and bottom.
    margins: tuple = (0, 0, 0, 0)
    tiled: bool = False


PARTS = {
    "button": Part(5, (8, 8, 9, 9)),
    "check": Part(12),
    "radio": Part(8),
    "combo-button": Part(4, (3, 3, 3, 3)),
    "combo-arrow": Part(4),
    "spin-up": Part(4, (4, 4, 4, 4)),
    "spin-down": Part(4, (4, 4, 4, 4), tiled=True),
    "spin-up-arrow": Part(4),
    "spin-down-arrow": Part(4),
    "scroll-button": Part(16, (5, 5, 5, 5)),
    "scroll-arrow": Part(16),
    "scroll-track": Part(4, (0, 0, 1, 1)),
    "scroll-track-upright": Part(4, (1, 1, 0, 0)),
    "scroll-thumb": Part(4, (5, 5, 5, 5)),
    "scroll-thumb-upright": Part(4, (5, 5, 5, 5)),
    "scroll-grip": Part(4),
    "scroll-grip-upright": Part(4),
    "progress-trough": Part(1, (4, 4, 3, 3), tiled=True),
    "progress-trough-upright": Part(1, (3, 3, 4, 4), tiled=True),
    "progress-chunk": Part(1, (0, 0, 6, 5), tiled=True),
    "progress-chunk-upright": Part(1, (6, 5, 0, 0), tiled=True),
    "group": Part(1, (4, 4, 4, 4), tiled=True),
    "slider-track": Part(1, (2, 2, 2, 2)),
    "slider-thumb": Part(5),
    "slider-thumb-before": Part(5),
    "slider-thumb-both": Part(5),
    "slider-thumb-upright": Part(5),
    "slider-thumb-upright-before": Part(5),
    "slider-thumb-upright-both": Part(5),
    "tree-expander": Part(2),
    "tab": Part(5, (6, 6, 6, 6)),
    "tab-first": Part(5, (6, 6, 6, 6)),
    "tab-last": Part(5, (6, 6, 6, 6)),
    "tab-lone": Part(5, (6, 6, 6, 6)),
    "tab-page": Part(1, (2, 4, 2, 4)),
    "tab-body": Part(1),
    "status-bar": Part(1, (50, 17, 5, 9), tiled=True),
    "status-pane": Part(1, (0, 2, 2, 2), tiled=True),
    "frame-title": Part(2, (28, 35, 9, 17)),
    "frame-left": Part(2, (2, 2, 0, 0)),
    "frame-right": Part(2, (2, 2, 0, 0)),
    "frame-bottom": Part(2, (5, 5, 2, 2)),
    "start-user": Part(1, (59, 60, 62, 0)),
    "start-programs": Part(1, (2, 153, 3, 0)),
    "start-places": Part(1, (172, 7, 3, 1)),
    "start-more": Part(1, (3, 0, 0, 1)),
    "start-log-off": Part(1, (49, 47, 0, 38)),
    "start-programs-line": Part(),
    "start-places-line": Part(),
    "start-more-arrow": Part(2),
    "user-frame": Part(1, (6, 8, 6, 8)),
    "tool-band": Part(1, (0, 0, 0, 4)),
    "tool-button": Part(6, (4, 4, 4, 4)),
    "tool-split-button": Part(6, (4, 2, 4, 4)),
    "tool-split-arrow": Part(6, (2, 4, 4, 4)),
    "task-header-primary": Part(),
    "task-header-secondary": Part(),
    "task-arrow-primary": Part(4),
    "task-arrow-secondary": Part(4),
}
BUTTON_FRAMES = {"normal": 0, "hover": 1, "pressed": 2, "disabled": 3, "default": 4}
STATE_FRAMES = {"normal": 0, "hover": 1, "pressed": 2, "disabled": 3}
THUMB_FRAMES = {"normal": 0, "hover": 1, "pressed": 2, "focused": 3, "disabled": 4}
TOOL_FRAMES = {"hover": 1, "pressed": 2, "checked": 4, "checked-hover": 5}
SELECTIONS = {"off": 0, "on": 4, "mixed": 8}
SCROLL_ARROWS = {"up": 0, "down": 4, "left": 8, "right": 12}
SCROLL_ARROW_PLACE = 4


@cache
def frame(name, state):
    part = PARTS[name]
    if not 0 <= state < part.frames:
        raise IndexError(f"{name} has {part.frames} frames")
    rows = read_strip(FOLDER / f"{name}.png")
    height = len(rows) // part.frames
    return rows[state * height : (state + 1) * height]


def lines_shown(native, near, far, wanted, tiled, tie=0):
    """The bitmap's line under each of the wanted ones."""
    middle, room = native - near - far, wanted - near - far
    if room < 0:
        return [((2 * line + 1) * native - 1) // (2 * wanted) for line in range(wanted)]
    if tiled:
        shown = [near + line % middle for line in range(room)]
    else:
        shown = [near + ((2 * line + 1) * middle - 1 + tie) // (2 * room) for line in range(room)]
    return [*range(near), *shown, *range(native - far, native)]


@cache
def sized(name, state, width, height):
    """The rows of the bitmap at another size."""
    rows = frame(name, state)
    _, (left, right, top, bottom), tiled = PARTS[name]
    columns = lines_shown(len(rows[0]), left, right, width, tiled, tie=1)
    return [[rows[row][column] for column in columns] for row in lines_shown(len(rows), top, bottom, height, tiled)]


@cache
def blended_like_windows(pixel, surface=WINDOW):
    """The premultiplied pixel. Qt rounds what shows through it a level down at times: it holds that level itself, for
    the colour the part stands on."""
    *colour, alpha = pixel
    levels = []
    for channel, under in zip(colour, surface, strict=True):
        through = under * (255 - alpha)
        rounded_by_qt = (through + (through >> 8) + 128) >> 8
        levels.append(round(channel * alpha / 255) + (round(through / 255) - rounded_by_qt if alpha else 0))
    return bytes((*levels, alpha))


def premultiplied_image(rows, surface=WINDOW):
    width, height = len(rows[0]), len(rows)
    pixels = b"".join(blended_like_windows(pixel, surface) for row in rows for pixel in row)
    return QImage(pixels, width, height, 4 * width, QImage.Format_RGBA8888_Premultiplied).convertToFormat(
        QImage.Format_ARGB32_Premultiplied
    )


@cache
def image(name, state, width, height, surface=WINDOW):
    return premultiplied_image(sized(name, state, width, height), surface)


def pixel_over(pixel, under):
    *colour, alpha = pixel
    levels = (round(c * alpha / 255) + round(u * (255 - alpha) / 255) for c, u in zip(colour, under[:3], strict=True))
    return (*levels, 255) if alpha else under


@cache
def task_header(kind, arrow, width, height, arrow_left, arrow_top):
    """A task pane's header with its arrow on it."""
    rows = [list(row) for row in sized(f"task-header-{kind}", 0, width, height)]
    for top, arrow_row in enumerate(frame(f"task-arrow-{kind}", arrow), arrow_top):
        for left, pixel in enumerate(arrow_row, arrow_left):
            rows[top][left] = pixel_over(pixel, rows[top][left])
    return premultiplied_image(rows)


def image_over(backdrop, name, state=0):
    """The bitmap at the backdrop's size, mixed with it: for one that stands on a gradient. Its clear pixels stay."""
    shown = QImage(backdrop.size(), QImage.Format_ARGB32)
    shown.fill(Qt.transparent)
    for top, row in enumerate(sized(name, state, backdrop.width(), backdrop.height())):
        for left, pixel in enumerate(row):
            if not pixel[3]:
                continue
            shown.setPixelColor(left, top, QColor(*pixel_over(pixel, backdrop.pixelColor(left, top).getRgb())))
    return shown


def applies(painter):
    return painter.device().devicePixelRatioF() == 1


def paint(painter, rect, name, state=0, surface=WINDOW):
    if rect.width() > 0 and rect.height() > 0:
        painter.drawImage(rect.topLeft(), image(name, state, rect.width(), rect.height(), surface))


def paint_across(painter, width, height, name):
    """A band as wide as its window. Its columns are repeated here: a picture kept for every width a window is dragged
    through would fill the memory."""
    native = len(frame(name, 0)[0])
    band = image(name, 0, native, height)
    left = 0
    for column, repeated in groupby(lines_shown(native, 0, 0, width, tiled=False, tie=1)):
        columns = len(list(repeated))
        painter.drawImage(QRect(left, 0, columns, height), band, QRect(column, 0, 1, height))
        left += columns


def paint_whole(painter, place, name, state=0):
    rows = frame(name, state)
    painter.drawImage(place, image(name, state, len(rows[0]), len(rows)))


def whole(name, state, position):
    """A bitmap at its own size, as one CSS layer."""
    return fitted(name, state, position, (len(frame(name, state)[0]), len(frame(name, state))))


def fitted(name, state, position, size, css_size=None):
    """A bitmap at the size its box has at 96 DPI, as one CSS layer."""
    return picture(sized(name, state, *size)), position, css_size or "{}px {}px".format(*size)


def box(name, state, width=None, height=None, *, fixed="", gtk3=False, room=(0, 0, 0, 0)):
    """The CSS layers of a bitmap over its box, exact where the box has the given sides. A side named in fixed never
    has another length. GTK 4 smears thin bands, GTK 3 fades the ends of a stretched picture."""
    native = frame(name, state)
    rows = sized(name, state, width or len(native[0]), height or len(native))
    left, right, top, bottom = PARTS[name].margins
    if "x" in fixed:
        left, right = len(rows[0]), 0
    if "y" in fixed:
        top, bottom = len(rows), 0
    return nine(rows, (left, right, top, bottom), bands if gtk3 or not height else strip, room)


def along(name, state, cross, *, level, gtk3):
    """A bitmap that is the same all along its box, as one layer."""
    if level:
        colours = [row[0] for row in sized(name, state, 1, cross)]
        return (bands if gtk3 else strip)(colours, "bottom"), "0 0", "100% 100%"
    colours = sized(name, state, cross, 1)[0]
    return bands(colours, "right") if gtk3 else picture([colours]), "0 0", "100% 100%"


def scaled(original, drawing):
    """The original's layers at 100%, the drawing's at every other scale."""
    return [
        *((f"-gtk-scaled({NOTHING}, {image})", position, size) for image, position, size in drawing),
        *((f"-gtk-scaled({image}, {NOTHING})", position, size) for image, position, size in original),
    ]


def scaled_css(original, drawing):
    return layers_css(scaled(original, drawing))
