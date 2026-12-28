"""Windows 7's own control bitmaps as CSS layers: fixed corners, and bands stretched the way Windows stretches rows."""

import re

import aero_gtk96
import aero_originals as originals
import numpy as np
import pytest
from aero_gtk4 import STANDARD, on_grid
from aero_qt96 import paint_box
from PIL import Image
from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QImage, QPainter
from reference import qimage_to_pil


def painted(layers, width, height, ratio=1):
    image = QImage(width * ratio, height * ratio, QImage.Format_RGB32)
    image.setDevicePixelRatio(ratio)
    image.fill(QColor("#f0f0f0"))
    with QPainter(image) as painter:
        paint_box(painter, QRect(0, 0, width, height), layers)
    return np.asarray(qimage_to_pil(image).convert("RGB")).astype(int)


def stretched(name, state, width, height):
    """The bitmap at another size over the window colour, by Windows' rule: each pixel's centre picks its row."""
    part = originals.PARTS[name]
    frame = np.array(originals.frame(name, state))
    left, right, top, bottom = part.margins

    def taken(count, near, far, native):
        middle = native - near - far
        inner = count - near - far
        return [
            index
            if index < near
            else native - count + index
            if index >= count - far
            else near + int((index - near + 0.5) * middle / inner)
            for index in range(count)
        ]

    pixels = frame[taken(height, top, bottom, frame.shape[0])][:, taken(width, left, right, frame.shape[1])]
    alpha = pixels[..., 3:] / 255
    return pixels[..., :3] * alpha + 240 * (1 - alpha)


def test_refuses_a_picture_whose_rows_are_filtered(tmp_path):
    path = tmp_path / "filtered.png"
    Image.effect_noise((40, 40), 60).convert("RGBA").save(path)
    with pytest.raises(ValueError, match="filtered.png has filtered rows"):
        originals.read_strip(path)


@pytest.mark.parametrize("name", sorted(originals.PARTS))
def test_every_part_has_its_frames(name):
    part = originals.PARTS[name]
    frame = originals.frame(name, part.frames - 1)
    assert len({len(row) for row in frame}) == 1
    with pytest.raises(IndexError):
        originals.frame(name, part.frames)


@pytest.mark.parametrize(
    ("name", "state", "width", "height"),
    (
        ("button", 0, 83, 24),
        ("button", 1, 60, 23),
        ("button", 2, 75, 31),
        ("field", 0, 104, 23),
        ("list", 0, 136, 21),
        ("list", 2, 136, 27),
        ("scroll-button", 8, 17, 18),
        ("scroll-track", 0, 146, 18),
        ("scroll-track-upright", 0, 18, 104),
        ("scroll-thumb", 0, 42, 18),
        ("scroll-thumb-upright", 0, 18, 42),
        ("progress-trough", 0, 76, 18),
        ("progress-fill", 0, 67, 16),
    ),
)
def test_box_has_the_pixels_of_the_stretched_bitmap(qt_app, name, state, width, height):
    drawn = painted(originals.box(name, state), width, height)
    # A see-through pixel rounds differently in Qt, which premultiplies it first.
    assert np.abs(drawn - stretched(name, state, width, height)).max() <= 1


def test_short_upright_fill_squeezes_both_ends_to_eight_of_sixteen_rows(qt_app):
    drawn = painted(originals.squeezed_fill(), 16, 16)
    column = [row[8][:3] for row in originals.frame("progress-fill-upright", 0)]
    expected = [column[index] for index in (1, 4, 7, 10, 14, 17, 20, 23)]
    assert np.abs(drawn[:8, 8] - expected).max() <= 1


def test_original_is_used_at_100_percent_and_the_drawing_at_200(qt_app):
    drawing = {
        "background-image": "linear-gradient(#ff0000, #ff0000)",
        "background-position": "0 0",
        "background-size": "100% 100%",
        "background-repeat": "no-repeat",
    }
    layers = originals.at_100_percent(originals.box("button", 0), drawing)
    assert not (painted(layers, 40, 24)[12, 20] == (255, 0, 0)).all()
    assert (painted(layers, 40, 24, 2) == (255, 0, 0)).all()
    assert all(re.match(r"-gtk-scaled\(", image) for image in originals.split(layers["background-image"], ","))


def test_upright_trough_18_columns_wide_turns_c1c1c1_on_its_twelfth(qt_app):
    trough = painted(originals.box("progress-trough-upright", 0), 18, 32)[5, :, 0].tolist()
    assert trough[10:13] == [213, 193, 194]


def test_see_through_colour_multiplies_back_to_the_whole_number_windows_holds():
    red = float(re.match(r"rgba\(([\d.]+)", originals.css_colour((201, 0, 0, 100))).group(1))
    assert red * 100 / 255 == pytest.approx(79, abs=1e-3)


GTK3_BOXES = {
    "button": (lambda: aero_gtk96.button_box(""), (80, 23)),
    "pressed-button": (lambda: aero_gtk96.button_box(aero_gtk96.PRESSED), (80, 23)),
    "default-button": (lambda: aero_gtk96.button_box(aero_gtk96.DEFAULT_BUTTON), (80, 23)),
    "drop-down": (lambda: aero_gtk96.combo_box(aero_gtk96.RESTING), (136, 21)),
    "field": (lambda: aero_gtk96.field_box("", "#ffffff"), (120, 23)),
    "groove": (aero_gtk96.slider_groove, (100, 4)),
    "track": (lambda: aero_gtk96.scroll_track(level=True), (100, 17)),
    "trough": (lambda: aero_gtk96.progress_boxes(level=True)[0], (138, 15)),
    "fill": (lambda: aero_gtk96.progress_boxes(level=True)[1], (67, 13)),
}


@pytest.mark.parametrize("name", GTK3_BOXES)
def test_gtk3_bands_look_the_same_at_100_percent_and_stay_under_the_drawing_at_200(qt_app, name):
    box, size = GTK3_BOXES[name]
    with on_grid(STANDARD):
        layers = box()
    sheet = originals.without_gradients_at_100_percent(layers["background-image"])
    assert sheet != layers["background-image"]
    for ratio in (1, 2):
        assert (painted({**layers, "background-image": sheet}, *size, ratio) == painted(layers, *size, ratio)).all()
