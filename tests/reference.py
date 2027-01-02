"""Shared helpers for the tests that compare our renders with screenshots of the originals.

The screenshots live in tests/references (see SOURCES.md there); several are 256-colour, so colours
are compared with a tolerance.
"""

import io
import json
from functools import cache
from pathlib import Path

from PIL import Image

REFERENCES = Path(__file__).parent / "references"
TOLERANCE = 12
MASK_COLOUR = (255, 0, 255)


@cache
def theme_references(root):
    """The canonical per-theme directories and their metadata."""
    return tuple(
        (manifest.parent, json.loads(manifest.read_text()))
        for manifest in sorted((root / "themes").glob("*/manifest.json"))
    )


def reference_path(filename):
    path = REFERENCES / filename
    if not path.is_file():
        for folder, metadata in theme_references(REFERENCES):
            if migrated := metadata.get("aliases", {}).get(filename):
                return folder / migrated
    return path


def screenshot(name):
    """The reference screenshot <name>.png as RGB."""
    return Image.open(reference_path(f"{name}.png")).convert("RGB")


def close(a, b, tolerance=TOLERANCE):
    return all(abs(x - y) <= tolerance for x, y in zip(a, b, strict=False))


def bounding_box(image, keep, x_range=None, y_range=None):
    """(left, top, right, bottom) of the pixels for which keep(colour) is true, or None."""
    xs, ys = [], []
    for x in range(*(x_range or (0, image.width))):
        for y in range(*(y_range or (0, image.height))):
            if keep(image.getpixel((x, y))):
                xs.append(x)
                ys.append(y)
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def qimage_to_pil(qimage):
    from PySide6.QtCore import QBuffer, QIODevice

    buffer = QBuffer()
    buffer.open(QIODevice.WriteOnly)
    qimage.save(buffer, "PNG")
    return Image.open(io.BytesIO(bytes(buffer.data()))).convert("RGB")


def grab_client(widget, reference_size):
    """Capture the client on its device grid, excluding a trailing half-pixel.

    Qt rounds the backing store up at a half-pixel. A native capture may
    end before that partial pixel. Other size differences remain visible.
    """
    from math import isclose

    shot = widget.grab()
    ratio = shot.devicePixelRatio()
    width, height = (
        wanted if painted == wanted + 1 and isclose(logical * ratio, wanted + 0.5) else painted
        for wanted, painted, logical in zip(
            reference_size,
            (shot.width(), shot.height()),
            (widget.width(), widget.height()),
            strict=True,
        )
    )
    return shot.toImage().copy(0, 0, width, height)


def differing_pixels(reference, ours, masks, diff_path, threshold=0.1):
    """pixelmatch count of differing pixels outside the masked boxes; the diff image is saved for failures."""
    from pixelmatch.contrib.PIL import pixelmatch

    masked_reference, masked_ours = reference.copy(), ours.copy()
    for image in (masked_reference, masked_ours):
        for box in masks:
            image.paste(MASK_COLOUR, box)
    diff = Image.new("RGBA", reference.size)
    count = pixelmatch(
        masked_reference.convert("RGBA"), masked_ours.convert("RGBA"), diff, threshold=threshold, includeAA=True
    )
    diff.save(diff_path)
    side_by_side = Image.new("RGB", (reference.width * 3, reference.height), "white")
    side_by_side.paste(reference, (0, 0))
    side_by_side.paste(ours, (reference.width, 0))
    side_by_side.paste(diff.convert("RGB"), (reference.width * 2, 0))
    side_by_side.save(Path(diff_path).with_suffix(".side-by-side.png"))
    return count


def render_start_menu(
    startmenu,
    app,
    settings_dir,
    chicago95rc,
    kdeglobals="",
    without=("&Log Off...", "Suspe&nd"),
    active=None,
    extra_top=(),
):
    """Our root Start menu at 1x with the given settings files, as a PIL image.

    extra_top adds plain items above the rest, then a separator: the originals' Office and Windows
    Update entries, so the menu reaches the same height."""
    import chicago95ui

    (settings_dir / "chicago95rc").write_text(chicago95rc)
    (settings_dir / "kdeglobals").write_text(kdeglobals)
    previous = startmenu.SETTINGS_FILE, chicago95ui.CHICAGO95RC, chicago95ui.KDEGLOBALS
    startmenu.SETTINGS_FILE = chicago95ui.CHICAGO95RC = settings_dir / "chicago95rc"
    chicago95ui.KDEGLOBALS = str(settings_dir / "kdeglobals")
    try:
        startmenu.apply_retro_look(app)
        return grab_root_menu(startmenu, without, active, extra_top)
    finally:  # the menu's colours and palette stay its own: the tests after this one see the defaults again
        startmenu.SETTINGS_FILE, chicago95ui.CHICAGO95RC, chicago95ui.KDEGLOBALS = previous
        chicago95ui.apply_style(app)


def grab_root_menu(startmenu, without, active, extra_top):
    menu = startmenu.build_root_menu()
    menu.banner = startmenu.banner_settings()
    for action in menu.actions():
        if action.text() in without:
            menu.removeAction(action)
    if extra_top:
        first = menu.actions()[0]
        for text in extra_top:
            menu.insertAction(first, startmenu.QAction(startmenu.themed_icon("text-x-generic"), text, menu))
        menu.insertSeparator(first)
    menu.adjustSize()
    if active is not None:
        menu.setActiveAction(menu.actions()[active])
    return qimage_to_pil(menu.grab().toImage())


LOOK_2000_KDEGLOBALS = (
    "[Colors:Window]\nBackgroundNormal=212,208,200\n\n[Colors:Button]\nBackgroundNormal=212,208,200\n\n"
    "[Colors:Selection]\nBackgroundNormal=10,36,106\n\n"
    "[WM]\nactiveBackground=10,36,106\nactiveBlend=166,202,240\nactiveForeground=255,255,255\n"
)  # as Setup writes them


class installed_look:
    """Context manager: writes chicago95rc and kdeglobals into the tests' settings folder and applies the
    palette, as Setup would; removes both and restores the default palette on exit."""

    def __init__(self, app, chicago95rc, kdeglobals=""):
        self.app, self.chicago95rc, self.kdeglobals = app, chicago95rc, kdeglobals

    def __enter__(self):
        import chicago95ui

        # Long-running visual suites may outlive the private config folder's
        # temporary-directory owner. Restore the isolated path before rendering.
        for path in (chicago95ui.CHICAGO95RC, chicago95ui.KDEGLOBALS):
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(chicago95ui.CHICAGO95RC).write_text(self.chicago95rc)
        Path(chicago95ui.KDEGLOBALS).write_text(self.kdeglobals)
        self.app.setPalette(chicago95ui.retro_palette(chicago95ui.read_scheme()))
        return self

    def __exit__(self, *_):
        import chicago95ui

        Path(chicago95ui.CHICAGO95RC).unlink(missing_ok=True)
        Path(chicago95ui.KDEGLOBALS).unlink(missing_ok=True)
        self.app.setPalette(chicago95ui.retro_palette(chicago95ui.read_scheme()))


RGB5_LEVELS = [(value & 248) | (value >> 5) for value in range(256)]


def rgb565(image):
    """Quantize an RGB capture to the Cirrus guest's 5:6:5 display modes."""
    from PIL import Image

    r, g, b = image.convert("RGB").split()
    six = [(v & 252) | (v >> 6) for v in range(256)]
    return Image.merge("RGB", (r.point(RGB5_LEVELS), g.point(six), b.point(RGB5_LEVELS)))


def rgb555(image, native=None):
    """Quantize an RGB render to the Windows 98 guest's 800x600 mode, which keeps five bits a channel.

    GDI scales a solid colour. The guest cuts a true-colour bitmap's low bits instead, and takes 0.3 of a level off a
    256-colour icon's palette before it cuts. Inverting navy happens in the guest's five bits, where 15 becomes 16.
    One capture mixes the four, so beside it a channel takes the native level only when one of these gives it."""
    render = image.convert("RGB")
    solid = [value * 31 // 255 * 8 for value in range(256)]
    if native is None:
        return render.point(solid * 3)
    import numpy as np
    from PIL import Image

    cut = [value & 0xF8 for value in range(256)]
    icon = [max(0, int(value * 31 / 255 - 0.3)) * 8 for value in range(256)]
    inverted_navy = [128 if value == 255 - 128 else solid[value] for value in range(256)]
    pixels, expected = np.asarray(render), np.asarray(native.convert("RGB"))
    shown = np.array(solid, np.uint8)[pixels]
    for levels in (cut, icon, inverted_navy):
        shown = np.where(np.array(levels, np.uint8)[pixels] == expected, expected, shown)
    return Image.fromarray(shown)


def sixteen_colours(image):
    """Show Windows' 3D light as the face, the way a 16-colour guest display does: DFDFDF is not in its palette."""
    import numpy as np
    from PIL import Image

    pixels = np.asarray(image.convert("RGB")).copy()
    pixels[(pixels == (223, 223, 223)).all(axis=2)] = (192, 192, 192)
    return Image.fromarray(pixels)
