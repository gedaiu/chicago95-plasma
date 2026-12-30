"""The corners of Windows 7's own window frame, which the theme uses at 100% scale."""

import importlib.util
import io
import re
import shutil
import subprocess

import numpy as np
import pytest
from conftest import REPO
from PIL import Image

THEME = REPO / "aero/aurorae/theme"
WINDOW = REPO.parent / "tests/references/themes/win7/widget-gallery"
CORNERS = ("topleft", "topright", "bottomleft", "bottomright")
needs_rsvg = pytest.mark.skipif(not shutil.which("rsvg-convert"), reason="needs rsvg-convert")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, REPO / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


generator = load("make_aero_aurorae", "aero/aurorae/make_aero_aurorae.py")
gtk_caption = load("gtk_caption", "aero/gtk/caption.py")


def rasterized(markup):
    drawn = subprocess.run(["rsvg-convert"], input=markup.encode(), capture_output=True, check=True).stdout
    pixels = np.asarray(Image.open(io.BytesIO(drawn)).convert("RGBA")).astype(float)
    alpha = pixels[..., 3:] / 255
    return np.dstack([pixels[..., :3] * alpha, alpha])


def over(layer, below):
    return layer[..., :3] + below * (1 - layer[..., 3:])


def corner_of(pixels, corner):
    rows = slice(None, 8) if corner.startswith("top") else slice(-8, None)
    return pixels[rows, slice(None, 8) if corner.endswith("left") else slice(-8, None)]


def recorded_corner(corner, state):
    with Image.open(WINDOW / f"{state}.png") as window:
        return corner_of(np.asarray(window.convert("RGB")).astype(float), corner)


def drawn_window(state, artwork="decoration-100.svg"):
    """The nine pieces around their stretchable middle, over the reference's black desktop and under no light."""
    markup = (THEME / artwork).read_text()
    offset = 0 if state == "active" else generator.FRAME_W + generator.GAP
    window = rasterized(markup)[: generator.RESTORED.height, offset : offset + generator.RESTORED.width]
    return over(window, np.zeros(3))


@pytest.mark.parametrize("artwork", ["decoration.svg", "decoration-native.svg"])
def test_other_scales_keep_the_drawn_corners(artwork):
    assert "<image" not in (THEME / artwork).read_text()


@needs_rsvg
@pytest.mark.parametrize("state", ["active", "inactive"])
def test_unlit_bottom_right_corner_is_within_2_levels_of_the_recorded_one(state):
    drawn = corner_of(drawn_window(state), "bottomright")
    assert np.abs(drawn - recorded_corner("bottomright", state)).max() <= 2


@needs_rsvg
@pytest.mark.parametrize("state", ["active", "inactive"])
@pytest.mark.parametrize("corner", CORNERS)
def test_corner_pixels_outside_the_light_are_within_3_levels_of_the_recorded_ones(corner, state):
    # DWM lights the glass from this many pixels in on each row; the tint alone lies further out.
    unlit = np.arange(8) < np.array([8, 6, 4, 3, 2, 2, 2, 1])[:, None]
    unlit = unlit if corner.endswith("left") else unlit[:, ::-1]
    unlit = unlit if corner.startswith("top") else unlit[::-1]
    # The caption buttons cover the upper right corner's first three columns.
    unlit = unlit & (np.arange(8) >= 3) if corner == "topright" else unlit
    error = np.abs(corner_of(drawn_window(state), corner) - recorded_corner(corner, state)).max(axis=2)
    assert error[unlit].max() <= 3


def corner_light(side, state):
    markup = (THEME / "decoration-100.svg").read_text()
    group = re.search(rf'<g id="glow-{side}-{state}">.*?</g>', markup).group()
    x0 = int(re.search(r'<rect x="(\d+)"', group).group(1))
    size = generator.palette.CORNER_GLOW_SIZE
    return rasterized(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="{x0} 0 {size} {size}">{group}</svg>'
    )


@needs_rsvg
@pytest.mark.parametrize("state", ["active", "inactive"])
def test_corner_light_starts_on_the_recorded_pixel_of_each_row(state):
    light = corner_light("left", state)
    lit = light[:9, :9, 3] > 0
    assert not lit[0].any()
    assert [int(np.argmax(row)) for row in lit[1:]] == [6, 4, 3, 2, 2, 2, 1, 1]


@needs_rsvg
@pytest.mark.parametrize("state", ["active", "inactive"])
@pytest.mark.parametrize("side", ["left", "right"])
def test_corner_light_in_row_29_ends_on_column_7_where_the_clients_lines_join(side, state):
    row = corner_light(side, state)[29, :, 3]
    row = row if side == "left" else row[::-1]
    assert (row[7] > 0.1, row[8:].max()) == (True, 0)


@needs_rsvg
@pytest.mark.parametrize("state", ["active", "inactive"])
def test_gtk_frame_has_the_original_corners_at_100_percent_only(state):
    frame = rasterized(gtk_caption.whole_frame_svg(state, originals=True))
    drawn = over(frame, np.zeros(3))
    error = np.abs(corner_of(drawn, "bottomright") - recorded_corner("bottomright", state)).max(axis=2)
    # The client's joint stays drawn: GTK 4 smears its edge pixels along the client.
    error[:2, :2] = 0
    assert error.max() <= 2
    assert "<image" not in gtk_caption.whole_frame_svg(state)


@needs_rsvg
@pytest.mark.parametrize(("state", "colour"), (("active", (10, 15, 20)), ("inactive", (4, 7, 9))))
@pytest.mark.parametrize("originals", (True, False), ids=("100-percent", "other-scales"))
def test_gtk_glass_over_black_is_the_guests_own_colour(state, colour, originals):
    window = over(rasterized(gtk_caption.whole_frame_svg(state, originals=originals)), np.zeros(3))
    assert tuple(np.rint(window[4, 20]).astype(int)) == colour
