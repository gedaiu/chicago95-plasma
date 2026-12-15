"""The Turn Off chooser's middle panel against the 24-bit capture tests/references/xpshutdowndialog.png.

The panel is rows 46..155, columns 1..312. The three icons (32x32 from y=81 round x=71, 157 and 242) and the
rows of their white labels (119..135) are left out; the guest's 16-bit capture
tests/references/themes/winxp/shutdown-96dpi.png is this same panel in 5:6:5.
"""

import numpy as np
import pytest
from PIL import Image
from reference import REFERENCES, qimage_to_pil, rgb565

PANEL = (1, 46, 313, 156)
ICON_CENTRES = (71, 157, 242)


@pytest.fixture(scope="module")
def gradient_only():
    keep = np.ones((PANEL[3] - PANEL[1], PANEL[2] - PANEL[0]), dtype=bool)
    for centre in ICON_CENTRES:
        keep[78 - PANEL[1] : 118 - PANEL[1], centre - 20 - PANEL[0] : centre + 21 - PANEL[0]] = False
    keep[119 - PANEL[1] : 136 - PANEL[1]] = False
    return keep


@pytest.fixture(scope="module")
def drawn_panel(qt_app):
    import chicago95lunadialogs

    return qimage_to_pil(chicago95lunadialogs.drawn_turn_off_dialog()).convert("RGB").crop(PANEL)


def pixels(image):
    return np.asarray(image.convert("RGB")).astype(int)


def test_turn_off_panel_averages_within_three_quarters_of_a_level_of_the_24_bit_capture(drawn_panel, gradient_only):
    with Image.open(REFERENCES / "xpshutdowndialog.png") as capture:
        error = np.abs(pixels(drawn_panel) - pixels(capture.crop(PANEL)))[gradient_only]

    assert (float(error.mean()) <= 0.75, int(error.max()) <= 8) == (True, True)


def test_turn_off_panel_shows_the_guests_16_bit_colour_on_three_quarters_of_its_gradient(drawn_panel, gradient_only):
    with Image.open(REFERENCES / "themes/winxp/shutdown-96dpi.png") as capture:
        same = (pixels(rgb565(drawn_panel)) == pixels(capture.crop(PANEL))).all(axis=2)[gradient_only]

    assert float(same.mean()) >= 0.75


@pytest.mark.parametrize("centre", [(184, 84), (29, 144)], ids=["glow-centre", "lower-left"])
def test_panel_glow_matches_the_local_average_within_one_rgb_level(drawn_panel, centre):
    x, y = centre
    with Image.open(REFERENCES / "xpshutdowndialog.png") as capture:
        native = pixels(capture.crop((x - 2, y - 2, x + 3, y + 3))).mean(axis=(0, 1))
    px, py = x - PANEL[0], y - PANEL[1]
    actual = pixels(drawn_panel.crop((px - 2, py - 2, px + 3, py + 3))).mean(axis=(0, 1))
    assert np.abs(actual - native).max() <= 1
