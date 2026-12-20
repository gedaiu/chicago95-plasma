"""The classic dialog frame at 120 DPI against the VM captures: Windows keeps each frame ring one device
pixel wide, the title on device rows 3-25 and a 21x19 close button two pixels inside the title's corner."""

import subprocess
import sys

import numpy as np
import pytest
from conftest import REPO
from PIL import Image
from reference import REFERENCES, rgb565, sixteen_colours

CAPTURES_120_DPI = {
    "win95": ("shutdown.png", sixteen_colours),
    "win98": ("shutdown-120dpi.png", sixteen_colours),
    "win2k": ("shutdown-120dpi.png", rgb565),
    "winxp-classic": ("shutdown.png", rgb565),
}


def rendered_shutdown(theme, source, scale, directory):
    folder = REFERENCES / "themes" / theme
    with Image.open(folder / source) as capture:
        native = capture.convert("RGB")
    output = directory / "shutdown.png"
    subprocess.run(
        [
            sys.executable,
            str(REPO.parent / "tests/visual/render_properties.py"),
            str(folder / "manifest.json"),
            "shutdown",
            str(output),
            *(str(length) for length in native.size),
            str(scale),
        ],
        check=True,
        timeout=60,
    )
    with Image.open(output) as rendered:
        return native, rendered.convert("RGB")


@pytest.fixture(scope="module", params=CAPTURES_120_DPI)
def native_and_ours(request, tmp_path_factory):
    source, as_captured = CAPTURES_120_DPI[request.param]
    native, ours = rendered_shutdown(request.param, source, 1.25, tmp_path_factory.mktemp(request.param))
    return native, as_captured(ours)


def caption_ink_bounds(image):
    rows, columns = np.nonzero(np.all(np.asarray(image.crop((3, 3, 200, 26))) == 255, axis=2))
    return (columns.min() + 3, rows.min() + 3, columns.max() + 4, rows.max() + 4)


def test_frame_rings_are_one_device_pixel_wide_at_120_dpi(native_and_ours):
    native, ours = native_and_ours
    width, height = native.size
    for band in ((0, 0, width, 3), (0, height - 3, width, height), (0, 0, 3, height), (width - 3, 0, width, height)):
        assert ours.crop(band).tobytes() == native.crop(band).tobytes(), band


def test_title_covers_device_rows_3_to_25_at_120_dpi(native_and_ours):
    native, ours = native_and_ours
    face = native.getpixel((2, 2))
    column = (native.width - 4, 0, native.width - 3, 27)
    native_rows, our_rows = (np.any(np.asarray(image.crop(column)) != face, axis=2) for image in (native, ours))
    np.testing.assert_array_equal(our_rows, native_rows)


def test_close_button_is_21_by_19_device_pixels_at_120_dpi(native_and_ours):
    native, ours = native_and_ours
    button = (native.width - 26, 5, native.width - 5, 24)
    assert ours.crop(button).tobytes() == native.crop(button).tobytes()


def test_caption_starts_on_the_native_device_pixels_at_120_dpi(native_and_ours):
    native, ours = native_and_ours
    assert caption_ink_bounds(ours) == caption_ink_bounds(native)


def true_colour(image):
    return image


# The 96 DPI captures ran 24-bit colour, the 120 DPI ones the Cirrus 5:6:5 mode.
NT_CAPTURES = [
    ("win2k", "shutdown.png", 1, 22, true_colour),
    ("win2k", "shutdown-120dpi.png", 1.25, 27, rgb565),
    ("winxp-classic", "shutdown-96dpi.png", 1, 22, true_colour),
    ("winxp-classic", "shutdown.png", 1.25, 27, rgb565),
]


@pytest.fixture(scope="module", params=NT_CAPTURES, ids=lambda capture: f"{capture[0]}-{round(capture[2] * 96)}dpi")
def nt_native_and_ours(request, tmp_path_factory):
    theme, source, scale, top, as_captured = request.param
    native, ours = rendered_shutdown(theme, source, scale, tmp_path_factory.mktemp(theme))
    return native, as_captured(ours), top


def test_stock_banner_fills_the_client_width_with_the_original_bitmap(nt_native_and_ours):
    native, ours, top = nt_native_and_ours
    # The 72 picture rows and the 5 strip rows, from the frame's third ring to the opposite one.
    banner = (3, top, native.width - 3, top + 77)
    assert ours.crop(banner).tobytes() == native.crop(banner).tobytes()


def picture_bounds(image, box):
    face = np.array(image.getpixel((box[0], box[1])), dtype=int)
    rows, columns = np.nonzero(np.abs(np.asarray(image.crop(box), dtype=int) - face).max(axis=2) > 24)
    return (box[0] + columns.min(), box[1] + rows.min(), box[0] + columns.max() + 1, box[1] + rows.max() + 1)


def test_computer_picture_keeps_its_96_dpi_size_on_the_native_pixels(nt_native_and_ours):
    native, ours, top = nt_native_and_ours
    left_of_the_question = (8, top + 80, 58, top + 130)
    assert picture_bounds(ours, left_of_the_question) == picture_bounds(native, left_of_the_question)


def test_default_button_wears_the_black_ring_of_the_capture(nt_native_and_ours):
    native, ours, _top = nt_native_and_ours
    black = np.all(np.asarray(native) == 0, axis=2)
    # The ring's top edge is the first black run as long as the OK button is wide.
    width = 75 if native.width == 417 else 88
    y, x = next(
        (y, x) for y in range(native.height) for x in range(native.width - width) if black[y, x : x + width].all()
    )
    ring_top = (x, y, x + width, y + 1)
    assert ours.crop(ring_top).tobytes() == native.crop(ring_top).tobytes()


def test_question_choice_and_description_stand_on_the_native_rows(nt_native_and_ours):
    native, ours, top = nt_native_and_ours
    text_block = (60, top + 80, 330, top + 175 if native.width == 417 else top + 170)
    native_rows, our_rows = (
        np.all(np.asarray(image.crop(text_block)) == 0, axis=2).sum(axis=1) for image in (native, ours)
    )
    np.testing.assert_array_equal(our_rows, native_rows)
