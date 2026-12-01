"""Crop registered client controls and independently measured frame edges from real screenshots."""

import json
import math
from dataclasses import dataclass
from pathlib import Path

from PIL import Image
from plasma_session import COMMON, run_session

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


def pixels(value, scale):
    return math.floor(value * scale + 0.5)


def capture(session, scale, *, views=False):
    work = session.work
    script = work / "gallery.sh"
    script.write_text(COMMON.format() + (HERE / "capture.sh").read_text())
    log = work / ("kwin-gallery.log" if scale == 1 else "kwin-scaled-gallery.log")
    for old in work.glob("gallery-*.png"):
        old.unlink()
    run_session(
        work,
        script,
        {
            **session.environment,
            "GDK_BACKEND": "wayland",
            "GTK_A11Y": "none",
            "GALLERY_LOG": str(log),
            "GALLERY_LOOK": session.look,
            "GALLERY_SCALE": str(scale),
            "GALLERY_PAGE": "views" if views else "controls",
            "GALLERY_GTK3_BUFFER": "1" if scale == 1 and session.look in ("1995", "1998", "2000", "2001") else "0",
        },
        session.screen,
        scale=scale,
    )
    measurements = {}
    for line in log.read_text(errors="replace").splitlines():
        if "gallery-bounds " in line:
            renderer, state, x, y, w, h, borderless = json.loads(line.split("gallery-bounds ", 1)[1])
            measurements[renderer, state] = (x, y, w, h, borderless)
    frames = {}
    for renderer in RENDERERS:
        for state in ("views",) if views else ("active", "inactive", "interaction"):
            png = work / f"gallery-{renderer}-{state}.png"
            if not png.exists():
                app_log = work / f"gallery-{renderer}.log"
                raise AssertionError(
                    f"Missing {png.name}\n{app_log.read_text() if app_log.exists() else ''}\n"
                    + log.read_text(errors="replace")[-2000:]
                )
            x, y, w, h, borderless = measurements[renderer, state]
            if renderer == "qt":
                assert not borderless, "Expected a KWin server-side decoration on the Qt client"
            with Image.open(png) as screenshot:
                if session.look == "aero":
                    assert screenshot.convert("RGB").getpixel((screenshot.width - 2, 2)) == (0, 0, 0), png
                box = [pixels(n, scale) for n in (x, y, x + w, y + h)]
                frame = screenshot.convert("RGB").crop(box)
            left, top = client_origin(frame, scale)
            geometry = json.loads((work / f"gallery-{renderer}-client.json").read_text())
            cw, ch = geometry["size"]
            boxes = {}
            for key, (x, y, width, height) in geometry["controls"].items():
                x1, y1, x2, y2 = (pixels(n, scale) for n in (x, y, x + width, y + height))
                boxes[key] = [x1, y1, x2 - x1, y2 - y1]
            frames[renderer, state] = GalleryFrame(frame, (left, top, pixels(cw, scale), pixels(ch, scale)), boxes)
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
