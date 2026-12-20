"""Build TrueType outlines and metrics from native monochrome glyphs."""

import struct
from collections import defaultdict

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen


def draw_strike_contours(pen, pixels, grid):
    # Follow the exposed edges clockwise, keeping ink on the right. Internal
    # scanline edges cause the monochrome rasterizer to drop parts of stems.
    edges = defaultdict(set)
    for x, y in sorted(pixels):
        if (x - 1, y) not in pixels:
            edges[x, y].add((x, y + 1))
        if (x, y + 1) not in pixels:
            edges[x, y + 1].add((x + 1, y + 1))
        if (x + 1, y) not in pixels:
            edges[x + 1, y + 1].add((x + 1, y))
        if (x, y - 1) not in pixels:
            edges[x + 1, y].add((x, y))

    while edges:
        previous = current = next(iter(edges))
        path = {}
        while current not in path:
            options = edges[current]
            x, y = current
            dx, dy = x - previous[0], y - previous[1]
            right_turn = (x + dy, y - dx)
            # At a diagonal contact, turn around this pixel to keep the two
            # strokes separate. Everywhere else there is just one way onward.
            following = right_turn if right_turn in options else min(options)
            path[current] = following
            previous, current = current, following

        # Two outlines can touch at a corner. Consume just the closed loop,
        # leaving any leading edges for the other contour.
        contour = []
        while current in path:
            contour.append(current)
            following = path.pop(current)
            edges[current].remove(following)
            if not edges[current]:
                del edges[current]
            current = following

        corners = []
        for i, (x, y) in enumerate(contour):
            before, after = contour[i - 1], contour[(i + 1) % len(contour)]
            if before[0] != after[0] and before[1] != after[1]:
                corners.append((x * grid, y * grid))
        pen.moveTo(corners[0])
        for point in corners[1:]:
            pen.lineTo(point)
        pen.closePath()


def strike_glyph(pixels, width, grid):
    pen = TTGlyphPen(None)
    draw_strike_contours(pen, pixels, grid)
    bearing = min((x for x, _ in pixels), default=0)
    return pen.glyph(), (width * grid, bearing * grid)


def save_font(destination, family, bold, glyphs, characters, metrics, em, top, bottom, grid, copyright_text):
    builder = FontBuilder(em, isTTF=True)
    builder.font["head"].macStyle = int(bold)
    builder.setupGlyphOrder(list(glyphs))
    builder.setupCharacterMap(characters)
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics(metrics)
    builder.setupHorizontalHeader(ascent=top, descent=bottom)
    style = "Bold" if bold else "Regular"
    builder.setupNameTable(
        {
            "familyName": family,
            "styleName": style,
            "uniqueFontIdentifier": f"{family} {style}",
            "fullName": f"{family} {style}",
            "psName": f"{family.replace(' ', '')}-{style}",
            "copyright": copyright_text,
        }
    )
    builder.setupOS2(
        sTypoAscender=top,
        sTypoDescender=bottom,
        usWinAscent=top,
        usWinDescent=-bottom,
        usWeightClass=700 if bold else 400,
        fsSelection=32 if bold else 64,
    )
    builder.setupPost(underlinePosition=-grid, underlineThickness=grid)
    builder.save(destination)


def word(data, offset):
    return struct.unpack_from("<H", data, offset)[0]


def ansi_strike(path, dpi, point_size=8, face=b"MS Sans Serif"):
    """Read a CP1252 font strike from a Windows NE font library."""
    data = path.read_bytes()
    header = struct.unpack_from("<I", data, 0x3C)[0]
    if data[:2] != b"MZ" or data[header : header + 2] != b"NE":
        raise ValueError(f"{path.name} is not a Windows NE font library")
    table = header + word(data, header + 0x24)
    offset_shift = word(data, table)
    entry = table + 2
    while kind := word(data, entry):
        count = word(data, entry + 2)
        entry += 8
        if kind == 0x8008:  # RT_FONT
            for index in range(count):
                offset, length = struct.unpack_from("<HH", data, entry + index * 12)
                start = offset << offset_shift
                strike = data[start : start + (length << offset_shift)]
                face_offset = struct.unpack_from("<I", strike, 105)[0]
                if (
                    word(strike, 0) == 0x0200
                    and struct.unpack_from("<4H", strike, 66) == (0, point_size, dpi, dpi)
                    and strike[85] == 0
                    and strike[face_offset:].startswith(face + b"\0")
                ):
                    return strike
        entry += count * 12
    raise ValueError(f"{path.name} has no {point_size}-point {face.decode()} strike at {dpi} DPI")


def glyph_outline(strike, code, height, ascent, grid, bold):
    width, offset = struct.unpack_from("<HH", strike, 118 + 4 * (code - strike[95]))
    if offset + (width + 7) // 8 * height > len(strike):
        raise ValueError("Incomplete FON glyph bitmap")
    pixels = {
        (x, ascent - row - 1)
        for row in range(height)
        for x in range(width)
        if strike[offset + x // 8 * height + row] & (0x80 >> (x % 8))
    }
    if bold:
        # The GDI bitmap bold face expands the ink and advance one pixel to the right.
        pixels |= {(x + 1, y) for x, y in pixels}
    return strike_glyph(pixels, width + int(bold), grid)


def write_font(strike, destination, family, dpi, bold, pixel_size=11):
    # Use integer font units for that em and for each pixel of the native strike.
    grid = 64
    em = pixel_size * dpi * grid // 96
    ascent, height = word(strike, 74), word(strike, 88)
    top, bottom = ascent * grid, (ascent - height) * grid
    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    metrics = {".notdef": (em, 0)}
    characters = {}
    for code in range(strike[95], strike[96] + 1):
        try:
            character = ord(bytes([code]).decode("cp1252"))
        except UnicodeDecodeError:
            continue
        name = f"uni{character:04X}"
        characters[character] = name
        glyphs[name], metrics[name] = glyph_outline(strike, code, height, ascent, grid, bold)
    copyright_text = strike[6:66].split(b"\0", 1)[0].decode("cp1252")
    save_font(destination, family, bold, glyphs, characters, metrics, em, top, bottom, grid, copyright_text)
