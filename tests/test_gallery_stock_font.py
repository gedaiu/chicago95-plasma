"""Verify the native stock-font choice separately from widget positioning."""

import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

REFERENCES = Path(__file__).parent / "references/themes"


def native_ink(theme, control, page):
    folder = REFERENCES / theme / "widget-gallery"
    geometry = json.loads((folder / ("views-geometry.json" if page == "views" else "geometry.json")).read_text())
    left, top, _, _ = geometry["client"]
    x, y, width, height = geometry["controls"][control]
    with Image.open(folder / f"{page}.png") as image:
        pixels = np.asarray(image.convert("RGB").crop((left + x, top + y, left + x + width, top + y + height)))
    # Exclude the checkbox well or field bevel; the question here is which
    # glyphs DEFAULT_GUI_FONT draws, independent of the native placement.
    if control == "checkbox/labelled":
        pixels = pixels[:, 22 if theme == "winxp-classic" else 18 :]
    elif control.startswith(("entry/", "button/")):
        pixels = pixels[4:-4, 4:-4]
    ink = pixels.max(axis=2) < 100
    rows, columns = np.where(ink)
    return ink[rows.min() : rows.max() + 1, columns.min() : columns.max() + 1]


@pytest.mark.parametrize("theme", ("win2k", "winxp-classic", "winxp"))
@pytest.mark.parametrize(
    ("control", "page"),
    (
        ("label/rest", "active"),
        ("button/rest", "active"),
        ("entry/text", "active"),
        ("checkbox/labelled", "views"),
    ),
)
def test_stock_font_has_the_same_native_glyphs_at_120_dpi(theme, control, page):
    np.testing.assert_array_equal(native_ink(theme, control, page), native_ink("win98", control, page))
