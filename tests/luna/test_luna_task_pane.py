"""The Control Panel's blue task pane beside the guest's own window at 96 DPI."""

import chicago95lunaexplorer
import numpy as np
import pytest
from conftest import REPO
from PIL import Image

PANE_TOP, PANE_HEIGHT = 86, 480
WINDOW = REPO.parent / "tests/references/themes/winxp/control-panel/category.png"


def pane_column(column, height=PANE_HEIGHT):
    pane = chicago95lunaexplorer.LunaTaskPane(lambda name: name, lambda _address: None)
    pane.beside_categories = True
    pane.resize(pane.width(), height)
    image = pane.grab().toImage()
    return [image.pixelColor(column, row).getRgb()[:3] for row in range(height)]


@pytest.mark.parametrize("height", [1, 2])
def test_pane_too_low_to_fade_is_painted_without_failing(qt_app, height):
    assert len(pane_column(5, height)) == height


@pytest.mark.parametrize("column", [5, 210], ids=["pane", "bright line beside the categories"])
def test_blue_fades_down_the_pane_exactly_as_in_the_guest(qt_app, column):
    native = np.asarray(Image.open(WINDOW).convert("RGB"))[PANE_TOP : PANE_TOP + PANE_HEIGHT - 1, column]

    assert pane_column(column)[:-1] == [tuple(level) for level in native.tolist()]
