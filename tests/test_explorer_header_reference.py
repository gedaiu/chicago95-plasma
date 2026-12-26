"""Explorer's bands at the top of the Control Panel, against the 96-DPI guest captures of each classic look."""

import numpy as np
import pytest
from conftest import REPO, load_script
from PIL import Image
from reference import LOOK_2000_KDEGLOBALS, installed_look, qimage_to_pil, rgb555

THEMES = {"1998": "win98", "2000": "win2k", "2001": "winxp-classic"}
HEADER_ROWS = {"1998": 95, "2000": 77, "2001": 81}


@pytest.fixture
def panel(request, qt_app, tmp_path, monkeypatch):
    control_panel = load_script("chicago95-control-panel")
    monkeypatch.setattr(control_panel.chicago95ui, "widget_style", lambda: "classic")
    settings = tmp_path / "setup.conf"
    control_panel.write_settings(settings, {"LOOK": request.param})
    with installed_look(qt_app, "", "" if request.param == "1998" else LOOK_2000_KDEGLOBALS):
        window = control_panel.ControlPanel(settings_path=settings)
        window.look_name = request.param
        window.show()
        qt_app.processEvents()
        yield window
        window.close()


def native(look):
    with Image.open(REPO.parent / f"tests/references/themes/{THEMES[look]}/control-panel.png") as capture:
        return capture.convert("RGB")


@pytest.mark.parametrize("panel", ["1998"], indirect=True)
def test_the_disabled_back_arrow_has_no_colour_of_its_own(panel):
    back = panel.toolbar_buttons["Back"]
    pixels = np.asarray(qimage_to_pil(back.grab().toImage()).convert("RGB"))

    assert not back.isEnabled()
    assert len(np.unique(pixels.reshape(-1, 3), axis=0)) == 3


@pytest.mark.parametrize("panel", ["1998", "2000"], indirect=True)
def test_up_opens_my_computer_when_the_window_shows_the_control_panel(panel, monkeypatch):
    started = []
    monkeypatch.setattr(panel.actions, "start_process", lambda program, arguments: started.append((program, arguments)))
    panel.toolbar_buttons["Up"].click()

    assert started == [("xdg-open", ["computer:/"])]


@pytest.mark.parametrize("panel", list(THEMES), indirect=True)
def test_the_header_is_as_tall_as_the_guests(panel):
    assert panel.header.height() == HEADER_ROWS[panel.look_name]


@pytest.mark.parametrize("panel", list(THEMES), indirect=True)
def test_the_header_matches_the_guests_left_of_the_address_text(panel):
    look = panel.look_name
    expected = native(look)
    panel.resize(*expected.size)
    panel.grab()
    ours = qimage_to_pil(panel.header.grab().toImage()).convert("RGB")
    if look == "1998":
        ours = rgb555(ours, expected.crop((0, 0, *ours.size)))
    # The grips, the frame and the etched lines, clear of any text or icon.
    strip = (0, 0, 7 if look != "2001" else 3, HEADER_ROWS[look])

    np.testing.assert_array_equal(np.asarray(ours.crop(strip)), np.asarray(expected.crop(strip)))
