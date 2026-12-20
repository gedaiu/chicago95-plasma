"""Crop registered client controls and independently measured frame edges from real screenshots."""

import json
from dataclasses import dataclass
from pathlib import Path

from classic_theme import CLASSIC_LOOKS
from gtk_geometry import GTK3_FRAME_CLEAR_120, GTK3_FRAME_CLEAR_TOP_120, GTK3_LUNA_CLEAR_BORDER_120
from PIL import Image
from plasma_session import COMMON, run_session

from .geometry import device_bounds, pixels, whole_device_pixels
from .registration import client_origin

HERE = Path(__file__).parent
LAYOUT = json.loads((HERE / "controls.json").read_text())
VIEWS = json.loads((HERE / "views.json").read_text())
RENDERERS = ("gtk3", "gtk4", "qt")
FRAME_PARTS = (
    "title-bar",
    "left-border",
    "right-border",
    "bottom-border",
    "top-left",
    "top-right",
    "bottom-left",
    "bottom-right",
)


@dataclass
class GalleryFrame:
    image: Image.Image
    client: tuple
    controls: dict

    def control(self, key):
        x, y, w, h = self.controls[key]
        left, top = x + self.client[0], y + self.client[1]
        return self.image.crop((left, top, left + w, top + h))


INTERACTIONS = {
    "button/hover": "button/rest",
    "button/pressed-interaction": "button/pressed",
    "entry/selected": "entry/text",
}


# Device pixels of the classic KWin frame's right and bottom borders past their artwork at 120 DPI.
CLASSIC_KWIN_REMAINDER_120 = (1, 2)
# The Luna KWin frame's right border passes its artwork; its bottom border ends with it.
LUNA_KWIN_REMAINDER_120 = (1, 0)


def painted_bottom(screenshot, bounds):
    """Include the outer bevel row when GTK paints past KWin's rounded edge."""
    left, _, right, bottom = bounds
    if left < 3 or bottom + 1 >= screenshot.height:
        return bottom
    first = left + (right - left) // 4
    last = right - (right - left) // 4
    matte = screenshot.getpixel((left - 3, bottom))
    if screenshot.getpixel((left - 3, bottom + 1)) != matte:
        return bottom
    outer = screenshot.crop((first, bottom, last, bottom + 1))
    below = screenshot.crop((first, bottom + 1, last, bottom + 2))
    if all(pixel != matte for pixel in outer.get_flattened_data()) and set(below.get_flattened_data()) == {matte}:
        return bottom + 1
    return bottom


def capture(session, scale, *, views=False, native_geometry=None, renderers=RENDERERS, states=None, icon=None):
    states = states or (("views",) if views else ("active", "inactive", "interaction"))
    work = session.work
    classic = session.look in CLASSIC_LOOKS
    luna = session.look == "luna"
    aero = session.look == "aero"
    script = work / "gallery.sh"
    script.write_text(COMMON.format() + (HERE / "capture.sh").read_text())
    (work / "gallery-native.json").write_text(json.dumps(native_geometry or {}))
    log = work / ("kwin-gallery.log" if scale == 1 else "kwin-scaled-gallery.log")
    for old in work.glob("gallery-*.png"):
        old.unlink()
    # A native frame is rarely a whole number of four-pixel steps: the gallery declares its overhang instead.
    kwinrc = work / "home/.config/kwinrc"
    installed_kwinrc = kwinrc.read_text()
    kwinrc.write_text(installed_kwinrc + "\n[Script-chicago95windows]\nDeviceGrid=false\n")
    run_session(
        work,
        script,
        {
            **session.environment,
            "GDK_BACKEND": "wayland",
            "GTK_A11Y": "none",
            "GALLERY_LOG": str(log),
            "GALLERY_SOURCE": str(HERE),
            "GALLERY_LOOK": session.look,
            "GALLERY_SCALE": str(scale),
            "GALLERY_PAGE": "views" if views else "controls",
            "GALLERY_RENDERERS": " ".join(renderers),
            "GALLERY_STATES": " ".join(states),
            "GALLERY_GTK3_BUFFER": "1" if classic else "0",
            **({"GALLERY_ICON": str(icon)} if icon else {}),
        },
        session.screen,
        scale=scale,
    )
    kwinrc.write_text(installed_kwinrc)
    measurements = {}
    for line in log.read_text(errors="replace").splitlines():
        if "gallery-bounds " in line:
            renderer, state, *bounds = json.loads(line.split("gallery-bounds ", 1)[1])
            measurements[renderer, state] = bounds
    frames = {}
    for renderer in renderers:
        for state in states:
            png = work / f"gallery-{renderer}-{state}.png"
            if not png.exists():
                app_log = work / f"gallery-{renderer}.log"
                raise AssertionError(
                    f"Missing {png.name}\n{app_log.read_text() if app_log.exists() else ''}\n"
                    + log.read_text(errors="replace")[-2000:]
                )
            x, y, w, h, borderless, surface_x, surface_y = measurements[renderer, state]
            if renderer == "qt":
                assert not borderless, "Expected a KWin server-side decoration on the Qt client"
            if luna and scale == 1.25 and renderer == "gtk3":
                # Exclude the clear pixel beside and below the GTK 3 decoration.
                clear = GTK3_LUNA_CLEAR_BORDER_120
                x, w, h = x + clear, w - 2 * clear, h - clear
            device_grid = renderer == "gtk4" and (classic and scale == 1.25 or aero and scale == 1.5)
            # The Aero KWin frame's whole logical borders end in half a device pixel past its artwork at 144 DPI.
            whole_pixel_frame = device_grid or renderer == "qt" and aero and scale == 1.5
            with Image.open(png) as image:
                screenshot = image.convert("RGB")
                if aero:
                    assert screenshot.getpixel((screenshot.width - 2, 2)) == (0, 0, 0), png
                box = [pixels(n, scale) for n in (x, y, x + w, y + h)]
                if classic and scale == 1.25 and renderer == "gtk3":
                    # The frame's rings start whole device pixels inside the buffer, clear for resizing.
                    clear = GTK3_FRAME_CLEAR_120
                    box = [box[0] + clear, box[1] + GTK3_FRAME_CLEAR_TOP_120, box[2] - clear, box[3] - clear]
                if (classic or luna) and scale == 1.25 and renderer == "qt":
                    # Leave out the transparent remainder of KWin's right and bottom borders.
                    across, down = CLASSIC_KWIN_REMAINDER_120 if classic else LUNA_KWIN_REMAINDER_120
                    box[2] -= across
                    box[3] -= down
                if whole_pixel_frame:
                    # KWin rounds the frame out to device pixels; the theme paints the whole ones of its own size.
                    box[2:] = (
                        start + whole_device_pixels(round(extent), scale)
                        for start, extent in zip(box, (w, h), strict=False)
                    )
                if luna and scale == 1.25 and renderer == "gtk4":
                    box[3] = painted_bottom(screenshot, box)
                frame = screenshot.crop(box)
            left, top = client_origin(frame, scale)
            sample = f"{renderer}-{state}" if renderer.startswith("gtk") and (luna or scale != 1) else renderer
            geometry = json.loads((work / f"gallery-{sample}-client.json").read_text())
            # Qt snaps to its window's backing store, including the menu's height.
            logical_x, logical_y = geometry["origin"] if renderer == "qt" else (0, 0)
            if scale != 1 and renderer.startswith("gtk"):
                # The compositor scales the GTK surface as a whole. Round control edges
                # on that surface's device grid, including its fractional client phase.
                offset_x, offset_y = geometry["origin"]
                logical_x, logical_y = surface_x + offset_x, surface_y + offset_y
                position = (pixels(logical_x, scale) - box[0], pixels(logical_y, scale) - box[1])
                if classic or luna or device_grid:
                    assert abs(position[0] - left) <= 1 and abs(position[1] - top) <= 1, (position, (left, top))
                    left, top = position

            origin = (logical_x, logical_y)
            cw, ch = geometry["size"]
            _, _, width, height = device_bounds((0, 0, cw, ch), scale, origin)
            boxes = {key: device_bounds(rect, scale, origin) for key, rect in geometry["controls"].items()}
            frames[renderer, state] = GalleryFrame(frame, (left, top, width, height), boxes)
    return frames


def frame_crop(capture, scale, name):
    frame, client = capture.image, capture.client
    w, h = frame.size
    left, top, cw, ch = client
    # Include a narrow client strip so an absent border produces measurable pixels.
    edge = pixels(2, scale)
    corner = pixels(20, scale)
    rect = {
        "title-bar": (0, 0, w, top),
        "left-border": (0, top, left + edge, min(h, top + ch)),
        "right-border": (min(w - edge, left + cw - edge), top, w, min(h, top + ch)),
        "bottom-border": (0, min(h - edge, top + ch - edge), w, h),
        "top-left": (0, 0, corner, corner),
        "top-right": (w - corner, 0, w, corner),
        "bottom-left": (0, h - corner, corner, h),
        "bottom-right": (w - corner, h - corner, w, h),
    }[name]
    return frame.crop(rect)
