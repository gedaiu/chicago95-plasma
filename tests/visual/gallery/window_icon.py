"""The application icon Windows drew in a reference caption, for the gallery fixture to show as its own."""

from PIL import Image

# The icon box starts two pixels inside the four-pixel frame, centred in the title rows: the row above it is title.
ORIGIN = (6, 5)
# Luna centres it in a 25 pixel caption.
LUNA_ORIGIN = (6, 8)
# Aero puts it at the client's left edge. Its title's halo starts right after the icon: the clear glass is before it.
AERO_ORIGIN = (8, 7)
TITLE_ROW = 4
SMALL_ICON = 16


def share(value, alpha):
    """The rounded 255th share the toolkits keep of a channel when they blend."""
    return (value * alpha + 127) // 255


def over(pixel, title):
    *color, alpha = pixel
    return tuple(
        share(channel, alpha) + share(behind, 255 - alpha) for channel, behind in zip(color, title, strict=True)
    )


def uncomposited(over_active, over_inactive, active, inactive):
    """The RGBA pixel a toolkit blends closest to both captured pixels over the two title colours: the most
    opaque of the closest ones, since a faint pixel has several. Windows truncates its blend and XORs some
    pixels of its 9x icons onto the title, so a few pixels have no exact one."""
    captures = list(zip((over_active, over_inactive), (active, inactive), strict=True))

    def candidate(alpha):
        left = [
            [seen - share(behind, 255 - alpha) for seen, behind in zip(capture, title, strict=True)]
            for capture, title in captures
        ]
        premultiplied = [min(alpha, max(0, round(sum(pair) / 2))) for pair in zip(*left, strict=True)]
        error = sum(
            abs(kept - wanted) for wanted_row in left for kept, wanted in zip(premultiplied, wanted_row, strict=True)
        )
        return error, -alpha, premultiplied

    error, opacity, premultiplied = min(candidate(alpha) for alpha in range(256))
    if not opacity:
        return (0, 0, 0, 0)
    return (*(min(255, round(255 * channel / -opacity)) for channel in premultiplied), -opacity)


def native_window_icon(active, inactive, scale, origin=ORIGIN, titles=None):
    """The icon in both captions. Known bare titles give the colour behind each pixel, else its neighbours do."""
    size = round(SMALL_ICON * scale)
    icon = Image.new("RGBA", (size, size))
    for y in range(size):
        for x in range(size):
            at = (origin[0] + x, origin[1] + y)
            # Luna's title runs down its rows; a classic one runs across them.
            beside = origin[0] - 1 if origin == AERO_ORIGIN else origin[0] + size
            behind = at if titles else (at[0], TITLE_ROW) if origin == ORIGIN else (beside, at[1])
            colours = (title.getpixel(behind) for title in titles or (active, inactive))
            icon.putpixel((x, y), uncomposited(active.getpixel(at), inactive.getpixel(at), *colours))
    return icon
