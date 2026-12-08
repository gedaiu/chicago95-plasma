"""The application icon Windows drew in a reference caption, for the gallery fixture to show as its own."""

from PIL import Image

# The icon box starts two pixels inside the four-pixel frame, centred in the title rows.
ORIGIN = (6, 5)
TITLE_SAMPLE = (4, 5)
SMALL_ICON = 16


def over(pixel, title):
    *color, alpha = pixel
    return tuple(
        round((alpha * channel + (255 - alpha) * behind) / 255) for channel, behind in zip(color, title, strict=True)
    )


def uncomposited(over_active, over_inactive, active, inactive):
    """The RGBA pixel that gives both captured pixels over the two title colours. Windows XORs some pixels of
    its 9x icons onto the title, which no RGBA pixel does: those keep the active capture's colour."""
    channel = max(range(3), key=lambda index: abs(active[index] - inactive[index]))
    title_share = (over_active[channel] - over_inactive[channel]) / (active[channel] - inactive[channel])
    alpha = min(1, max(0, 1 - title_share))
    color = (
        min(255, max(0, round((seen - (1 - alpha) * title) / (alpha or 1))))
        for seen, title in zip(over_active, active, strict=True)
    )
    blended = (*color, round(alpha * 255)) if round(alpha * 255) else (0, 0, 0, 0)
    if (over(blended, active), over(blended, inactive)) == (over_active, over_inactive):
        return blended
    return (*over_active, 255)


def native_window_icon(active, inactive, scale):
    size = round(SMALL_ICON * scale)
    titles = active.getpixel(TITLE_SAMPLE), inactive.getpixel(TITLE_SAMPLE)
    icon = Image.new("RGBA", (size, size))
    for y in range(size):
        for x in range(size):
            at = (ORIGIN[0] + x, ORIGIN[1] + y)
            icon.putpixel((x, y), uncomposited(active.getpixel(at), inactive.getpixel(at), *titles))
    return icon
