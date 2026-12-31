"""Windows 7's own control bitmaps, as CSS background layers for a scale of 100%.

Windows stretches the middle of a bitmap by taking, for each pixel, the row or column under the pixel's centre. Bands
of a hard-stopped gradient do the same at any size, where a toolkit would blur a stretched picture.
"""

import functools
import struct
import zlib
from base64 import b64encode
from itertools import groupby
from pathlib import Path
from typing import NamedTuple

from aero_gtk4 import layers_css, solid

FOLDER = Path(__file__).with_name("aero-originals")
SIGNATURE = b"\x89PNG\r\n\x1a\n"
NOTHING = solid("rgba(0, 0, 0, 0)")
NO_COLOUR = (0, 0, 0, 0)


class Part(NamedTuple):
    frames: int = 1
    # Fixed pixels at the left, right, top and bottom.
    margins: tuple = (0, 0, 0, 0)
    # Pixels of the bitmap that lie outside the control's box: left, right, top and bottom.
    outside: tuple = (0, 0, 0, 0)


PARTS = {
    "button": Part(6, (6, 6, 5, 5)),
    "field": Part(4, (2, 2, 2, 2)),
    "list": Part(4, (3, 3, 4, 4)),
    "slider-track": Part(1, (1, 1, 1, 1)),
    "slider-thumb": Part(5),
    "slider-thumb-upright": Part(5),
    "scroll-button": Part(20, (8, 8, 8, 8)),
    "scroll-arrow": Part(20),
    "scroll-track": Part(5, (0, 0, 4, 3)),
    "scroll-track-upright": Part(5, (10, 3, 0, 0)),
    "scroll-thumb": Part(5, (11, 8, 8, 8)),
    "scroll-thumb-upright": Part(5, (8, 8, 5, 5)),
    "scroll-grip": Part(5),
    "scroll-grip-upright": Part(5),
    "progress-trough": Part(1, (9, 9, 7, 6)),
    # Its last middle column differs from the others; an 18-pixel bar shows it once.
    "progress-trough-upright": Part(1, (6, 7, 9, 9)),
    "progress-fill": Part(1, (24, 24, 6, 5), (1, 1, 1, 1)),
    "progress-fill-upright": Part(1, (9, 5, 25, 25), (1, 1, 0, 0)),
    "tree-expander": Part(2),
}


def split(text, separator):
    """The parts of a CSS list, leaving separators inside brackets alone."""
    parts, depth, start = [], 0, 0
    for index, character in enumerate(text):
        depth += (character == "(") - (character == ")")
        if character == separator and not depth:
            parts.append(text[start:index].strip())
            start = index + 1
    return tuple(part for part in (*parts, text[start:].strip()) if part)


def read_strip(path):
    """The (red, green, blue, alpha) rows of a picture tools/import-windows-7-icons.py saved."""
    contents = path.read_bytes()
    width, height = struct.unpack_from(">II", contents, 16)
    stored, at = b"", len(SIGNATURE)
    while at < len(contents):
        length, kind = struct.unpack_from(">I4s", contents, at)
        stored += contents[at + 8 : at + 8 + length] if kind == b"IDAT" else b""
        at += length + 12
    rows, stride = zlib.decompress(stored), 4 * width + 1
    if any(rows[row * stride] for row in range(height)):
        raise ValueError(f"{path.name} has filtered rows")
    return [
        [tuple(rows[row * stride + 1 + 4 * x : row * stride + 5 + 4 * x]) for x in range(width)]
        for row in range(height)
    ]


@functools.cache
def frame(name, state):
    part = PARTS[name]
    if not 0 <= state < part.frames:
        raise IndexError(f"{name} has {part.frames} frames")
    strip = read_strip(FOLDER / f"{name}.png")
    height = len(strip) // part.frames
    left, right, top, bottom = part.outside
    rows = strip[state * height + top : (state + 1) * height - bottom]
    return [row[left : len(row) - right] for row in rows]


def picture(rows):
    width, height = len(rows[0]), len(rows)
    chunks = (
        (b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)),
        (b"IDAT", zlib.compress(b"".join(b"\0" + bytes(sum(row, ())) for row in rows), 9)),
        (b"IEND", b""),
    )
    contents = SIGNATURE + b"".join(
        struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body)) for kind, body in chunks
    )
    return f'url("data:image/png;base64,{b64encode(contents).decode()}")'


def less(pixels):
    """All of the box but these pixels; as a position, this far from its end."""
    return f"calc(100% - {pixels}px)" if pixels else "100%"


def css_colour(colour):
    """Windows holds each channel multiplied by the opacity, which whole numbers cannot give back."""
    *channels, alpha = colour
    if alpha == 255:
        return "#{:02x}{:02x}{:02x}".format(*channels)
    straight = (round(channel * alpha / 255) * 255 / max(alpha, 1) for channel in channels)
    return f"rgba({', '.join(f'{channel:.6g}' for channel in straight)}, {alpha / 255:.6g})"


def bands(colours, direction, lead=0):
    """Equal bands of the colours along the direction, without any blending between them. A lead in percent has a pixel
    whose centre lies between two bands show the later one."""
    if len(set(colours)) == 1:
        return solid(css_colour(colours[0]))
    stops, start = [], 0
    for colour, run in groupby(colours):
        end = start + len(tuple(run))
        stops += [f"{css_colour(colour)} {max(100 * at / len(colours) - lead, 0):.6g}%" for at in (start, end)]
        start = end
    return f"linear-gradient(to {direction}, {', '.join(stops)})"


def strip(colours, _direction="bottom"):
    """The colours as a picture one pixel wide, for a box as tall as it: GTK 4 shows each of its rows exactly."""
    return picture([[colour] for colour in colours])


def lines(colours):
    """Where each run of one colour starts, its length and its colour, leaving out what cannot be seen.

    Every run becomes a layer of its own: GTK 4 smears a gradient's bands when they are a pixel wide.
    """
    start = 0
    for colour, run in groupby(colours):
        length = len(tuple(run))
        if colour[3]:
            yield start, length, solid(css_colour(colour))
        start += length


def nine(rows, margins, middle_rows=bands, room=(0, 0, 0, 0)):
    """The layers of a bitmap stretched over the box, except for the room at its left, right, top and bottom."""
    left, right, top, bottom = margins
    along, down = room[:2], room[2:]
    width, height = len(rows[0]), len(rows)
    columns = list(zip(*rows, strict=True))
    layers = []

    def fixed(start, length, near, whole, spare):
        place = f"{start + spare[0]}px" if start < near else less(whole - start - length + spare[1])
        return place, f"{length}px"

    def add(image, horizontal, vertical):
        layers.append((image, f"{horizontal[0]} {vertical[0]}", f"{horizontal[1]} {vertical[1]}"))

    between = f"{left + along[0]}px", less(left + right + sum(along))
    stretch = f"{top + down[0]}px", less(top + bottom + sum(down))
    sides = [(start, length) for start, length in ((0, left), (width - right, right)) if length]
    ends = [(start, length) for start, length in ((0, top), (height - bottom, bottom)) if length]
    for row, depth in ends:
        end = rows[row : row + depth]
        for start, length in sides:
            corner = picture([line[start : start + length] for line in end])
            add(corner, fixed(start, length, left, width, along), fixed(row, depth, top, height, down))
        inner = [line[left : width - right] for line in end]
        if not inner[0]:
            continue
        varying = [len(set(line)) > 1 for line in inner]
        even = [NO_COLOUR if varies else line[0] for line, varies in zip(inner, varying, strict=True)]
        for start, length, image in lines(even):
            add(image, between, fixed(row + start, length, top, height, down))
        for at, line in enumerate(inner):
            if varying[at]:
                add(bands(line, "right", lead=0.05), between, fixed(row + at, 1, top, height, down))
    middle = rows[top : height - bottom]
    if not middle:
        return layers
    for side, length in sides:
        if len(set(map(tuple, middle))) == 1:
            for start, count, image in lines(middle[0][side : side + length]):
                add(image, fixed(side + start, count, left, width, along), stretch)
            continue
        at = side
        for column, run in groupby(column[top : height - bottom] for column in columns[side : side + length]):
            count = len(tuple(run))
            if any(alpha for *_, alpha in column):
                add(middle_rows(column, "bottom"), fixed(at, count, left, width, along), stretch)
            at += count
    if left + right < width:
        add(middle_rows(columns[left][top : height - bottom], "bottom"), between, stretch)
    return layers


def box(name, state, height=None):
    return at_height(name, frame(name, state), height)


def at_height(name, rows, height):
    """The box for GTK 4, which blends bands that break between two pixels: at this height it is exact."""
    margins = PARTS[name].margins
    if not height:
        return layers_css(nine(rows, margins))
    return layers_css(nine(stretched(rows, margins, len(rows[0]), height), margins, strip))


def whole(name, state, position):
    """A bitmap at its own size, as one layer."""
    rows = frame(name, state)
    return picture(rows), position, f"{len(rows[0])}px {len(rows)}px"


# The default button's glow runs from its first bitmap at step 0 to its second at 255. A button that cannot move keeps
# the step at which the reference caught it.
STILL_STEP = 224


@functools.cache
def pulsing_button(step):
    rest, glow = frame("button", 4), frame("button", 5)
    return [
        [
            (*((a * (255 - step) + b * step + 127) // 255 for a, b in zip(old[:3], new[:3], strict=True)), old[3])
            for old, new in zip(*pair, strict=True)
        ]
        for pair in zip(rest, glow, strict=True)
    ]


def pulsing_box(step, height=None):
    return at_height("button", pulsing_button(step), height)


def field(state, fill):
    """The field's edge and white rim around its fill."""
    return layers_css(
        [(solid(fill), "2px 2px", f"{less(4)} {less(4)}"), *nine(frame("field", state), PARTS["field"].margins)]
    )


SCROLL_ARROWS = {"up": 0, "down": 4, "left": 8, "right": 12}


def scroll_button(direction, state):
    """The arrow and its button, at the end of the bar it belongs to: 17 pixels along it and as deep as the bar."""
    level = direction in ("left", "right")
    far_end = direction in ("right", "down")
    index = SCROLL_ARROWS[direction] + state
    rows = frame("scroll-button", index)
    columns = list(zip(*rows, strict=True))
    inset, end = (less(2), "100%") if far_end else ("2px", "0")
    layers = [whole("scroll-arrow", index, f"{inset} 2px" if level else f"2px {inset}")]
    halves = (rows[:8], rows[9:]) if level else ([row[:8] for row in rows], [row[9:] for row in rows])
    for half, at in zip(halves, ("0", "100%"), strict=True):
        layers.append((picture(half), *((f"{end} {at}", "17px 8px") if level else (f"{at} {end}", "8px 17px"))))
    for start, length, image in lines(rows[8] if level else columns[8]):
        along = less(17 - start - length) if far_end else f"{start}px"
        place = (f"{along} 8px", f"{length}px {less(16)}") if level else (f"8px {along}", f"{less(16)} {length}px")
        layers.append((image, *place))
    return layers


def scroll_grip(level, length):
    """The grip in the middle of the thumb, taking this length along it: none hides it."""
    image, _, _ = whole("scroll-grip" if level else "scroll-grip-upright", 0, "")
    return (image, "50% 4px", f"{length} 9px") if level else (image, "4px 50%", f"9px {length}")


def scroll_grip_cover(level):
    """GTK 3 cannot clamp a length: the middle of the shortest thumb, 17 pixels long, hides the grip instead."""
    name = "scroll-thumb" if level else "scroll-thumb-upright"
    rows = stretched(frame(name, 0), PARTS[name].margins, *((17, 18) if level else (18, 17)))
    along = "calc((18px - 100%) * 11)"
    if level:
        return picture([row[3:14] for row in rows]), "3px 0", f"{along} 18px"
    return picture(rows[3:14]), "0 3px", f"18px {along}"


def stretched(rows, margins, width, height):
    left, right, top, bottom = margins

    def taken(count, near, far, native):
        middle, inner = native - near - far, count - near - far
        return [
            *range(near),
            *(near + int((index + 0.5) * middle / inner) for index in range(inner)),
            *range(native - far, native),
        ]

    columns = taken(width, left, right, len(rows[0]))
    return [[rows[y][x] for x in columns] for y in taken(height, top, bottom, len(rows))]


def fill_columns():
    """Each run of equal columns in the upright bar's fill, with where it lies across the bar."""
    rows = frame("progress-fill-upright", 0)
    left = PARTS["progress-fill-upright"].margins[0]
    columns, at = list(zip(*rows, strict=True)), 0
    for column, run in groupby(columns):
        count = len(tuple(run))
        stretched = at <= left < at + count
        x = f"{at}px" if at <= left else less(len(columns) - at - count)
        yield column, x, less(len(columns) - count) if stretched else f"{count}px"
        at += count


def squeezed_fill():
    """The upright bar's fill: one shorter than its two ends squeezes them evenly, so its bands have no fixed length."""
    *_, top, bottom = PARTS["progress-fill-upright"].margins
    layers = []
    for column, x, width in fill_columns():
        layers += [
            (bands(column[:top], "bottom"), f"{x} 0", f"{width} min({top}px, 50%)"),
            (bands(column[-bottom:], "bottom"), f"{x} 100%", f"{width} min({bottom}px, 50%)"),
            (solid(css_colour(column[top])), f"{x} {top}px", f"{width} {less(top + bottom)}"),
        ]
    return layers_css(layers)


def gtk4_squeezed_fill():
    """GTK 4 blends squeezed bands, but it can round: each row of the bitmap reaches from its first pixel to the last.

    The bitmap's lower half mirrors its upper one, so the rows lie centred in each other. The first cannot be seen.
    """
    rows = frame("progress-fill-upright", 0)
    left, right, top, _ = PARTS["progress-fill-upright"].margins
    layers = []
    for index in range(top, 0, -1):
        row = rows[index]
        if row == rows[index - 1]:
            continue
        start = f"round(up, min({top}px, 50% + 0px) * {index / top:g} - 0.5px, 1px)"
        height = f"calc(100% - 2 * {start})"
        layers += [
            (picture([row[:left]]), "0 50%", f"{left}px {height}"),
            (picture([row[-right:]]), "100% 50%", f"{right}px {height}"),
            (solid(css_colour(row[left])), f"{left}px 50%", f"{less(left + right)} {height}"),
        ]
    return layers_css(layers)


def fixed_rows(colours, direction):
    """One pixel of each colour from the box's end, then nothing."""
    stops = [f"{css_colour(colour)} {at}px" for row, colour in enumerate(colours) for at in (row, row + 1)]
    return f"linear-gradient(to {direction}, {', '.join(stops)}, rgba(0, 0, 0, 0) {len(colours)}px)"


def gtk3_squeezed_fill():
    """GTK 3 has no min(): the ends and middle of a long fill lie over the squeezed ends, and shrink away when short."""
    *_, top, bottom = PARTS["progress-fill-upright"].margins
    middle = less(top + bottom)
    ends = f"calc((100% - {top + bottom}px) * {max(top, bottom)})"
    layers = []
    for column, x, width in fill_columns():
        layers += [
            (fixed_rows(column[:top], "bottom"), f"{x} 0", f"{width} {ends}"),
            (fixed_rows(column[: -bottom - 1 : -1], "top"), f"{x} 100%", f"{width} {ends}"),
            (solid(css_colour(column[top])), f"{x} {top}px", f"{width} {middle}"),
            (bands(column[:top], "bottom"), f"{x} 0", f"{width} 50%"),
            (bands(column[-bottom:], "bottom"), f"{x} 100%", f"{width} 50%"),
        ]
    return layers_css(layers)


def at_100_percent(original, drawing):
    """The original's layers where a CSS pixel is a device pixel, the drawing's at every other scale."""
    pairs = ((drawing, "-gtk-scaled({nothing}, {image})"), (original, "-gtk-scaled({image}, {nothing})"))
    layers = [
        (choice.format(image=image, nothing=NOTHING), position, size)
        for box, choice in pairs
        for image, position, size in zip(
            *(split(box[f"background-{name}"], ",") for name in ("image", "position", "size")), strict=True
        )
    ]
    return layers_css(layers)


def without_gradients_at_100_percent(sheet):
    """The sheet for GTK 3, which crashes drawing a gradient that -gtk-scaled picks at 100%: it never resolves one.

    The original's bands stay at every scale instead, under the drawing that covers them at any other.
    """
    start = "-gtk-scaled("
    head, *rest = sheet.split(start)
    written, blank = [head], picture([[(0, 0, 0, 0)]])
    for text in rest:
        depth = end = 0
        while depth >= 0:
            depth += (text[end] == "(") - (text[end] == ")")
            end += 1
        first, second = split(text[: end - 1], ",")
        if first == NOTHING:
            chosen = f"{start}{blank}, {second})"
        elif first.startswith("url("):
            chosen = f"{start}{first}, {second})"
        else:
            chosen = first
        written.append(chosen + text[end:])
    return "".join(written)
