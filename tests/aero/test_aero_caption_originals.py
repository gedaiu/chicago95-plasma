"""Windows 7's own caption buttons, as the theme stores them for 100% scale."""

import re

import numpy as np
import pytest
from PIL import Image
from conftest import REPO

ORIGINALS = REPO / "aero/aurorae/theme/originals"
MOTION = REPO.parent / "tests/references/themes/win7/motion"
WIDTHS = {"minimize": 29, "maximize": 27, "restore": 27, "close": 49}
STATES = ("active", "hover", "pressed", "deactivated")
# The first cell column in each recording, and the recording's frame with the settled glow.
RECORDED_FROM = {"minimize": 1, "maximize": 1, "close": 0}
SETTLED_HOVER = 55
GLOW_REACH = 10


def original(name):
    with Image.open(ORIGINALS / f"{name}.png") as image:
        pixels = np.asarray(image.convert("RGBA")).astype(float)
    alpha = pixels[..., 3:] / 255
    return np.dstack([pixels[..., :3] * alpha, alpha])


def over(top, bottom):
    return top[..., :3] + bottom * (1 - top[..., 3:])


def recorded(kind, frame):
    with Image.open(MOTION / f"caption-{kind}.png") as sheet:
        width = sheet.width // 10
        x, y = frame % 10 * width, frame // 10 * 25
        tile = np.asarray(sheet.convert("RGB").crop((x, y + 2, x + width, y + 22))).astype(float)
    return tile[:, : WIDTHS[kind] - RECORDED_FROM[kind]]


def glass_behind(face, kind):
    """The glass a resting button stood on, from the pixels that let it through."""
    clear = 1 - face[..., 3:]
    glass = np.where(clear > 0.25, (recorded(kind, 0) - face[..., :3]) / np.maximum(clear, 1e-9), np.nan)
    return np.nanmedian(glass, axis=(0, 1))


def own_columns(pixels, kind):
    return pixels[:, RECORDED_FROM[kind] : WIDTHS[kind]]


@pytest.mark.parametrize("kind", WIDTHS)
def test_every_state_fills_its_cell(kind):
    sizes = {
        (state, window): Image.open(ORIGINALS / f"{kind}-{state}{window}.png").size
        for state in STATES
        for window in ("", "-inactive")
        if (state, window) != ("active", "-inactive")
    }
    assert set(sizes.values()) == {(WIDTHS[kind], 20)}
    assert Image.open(ORIGINALS / f"{kind}-inactive.png").size == (WIDTHS[kind], 20)


@pytest.mark.parametrize("kind", RECORDED_FROM)
def test_resting_button_over_flat_glass_is_the_recorded_one(kind):
    face = own_columns(original(f"{kind}-active"), kind)
    error = np.abs(over(face, glass_behind(face, kind)) - recorded(kind, 0)).max(axis=2)
    assert np.median(error) < 1
    assert np.percentile(error, 95) < 4


@pytest.mark.parametrize("kind", RECORDED_FROM)
def test_glow_over_the_hot_button_is_the_recorded_hover(kind):
    glass = glass_behind(own_columns(original(f"{kind}-active"), kind), kind)
    glow = original(f"{kind}-glow")[GLOW_REACH : GLOW_REACH + 20, GLOW_REACH : GLOW_REACH + WIDTHS[kind]]
    face = over(own_columns(original(f"{kind}-hover"), kind), glass)
    error = np.abs(over(own_columns(glow, kind), face) - recorded(kind, SETTLED_HOVER)).max(axis=2)
    assert np.median(error) < 1
    assert np.percentile(error, 95) < 3


def test_sources_name_the_importer_of_the_caption_buttons():
    sources = (REPO.parent / "tests/references/SOURCES.md").read_text()
    assert re.search(r"import-windows-7-icons\.py captions", sources)
