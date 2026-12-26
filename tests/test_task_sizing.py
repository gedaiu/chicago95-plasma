import xml.etree.ElementTree as ElementTree

import pytest
from conftest import REPO
from js_library import call, load_js_library

TASKS_APPLET = REPO / "plasmoids/org.chicago95.tasks/contents"


@pytest.fixture(scope="module")
def sizing(qt_app):
    return load_js_library(TASKS_APPLET / "ui/sizing.js")


@pytest.mark.parametrize(
    "configured, expected",
    [(0, 160), (220, 220), (60, 60)],
)
def test_max_button_width_is_the_configured_width_or_the_guests_160(sizing, configured, expected):
    assert call(sizing, "maxButtonWidth", configured) == expected


def test_tasks_applet_stores_the_max_button_width_with_zero_meaning_the_looks_own():
    kcfg = "{http://www.kde.org/standards/kcfg/1.0}"
    entry = next(
        entry
        for entry in ElementTree.parse(TASKS_APPLET / "config/main.xml").iter(f"{kcfg}entry")
        if entry.get("name") == "maxButtonWidth"
    )

    assert (entry.get("type"), entry.findtext(f"{kcfg}default")) == ("Int", "0")


def test_tasks_applet_sizes_its_buttons_with_the_sizing_library():
    main_qml = (TASKS_APPLET / "ui/main.qml").read_text()

    assert "Sizing.maxButtonWidth(Plasmoid.configuration.maxButtonWidth)" in main_qml


@pytest.mark.parametrize("configured", [0, 220])
def test_superbar_buttons_are_sixty_pixels_whatever_width_is_configured(sizing, configured):
    assert call(sizing, "styledButtonWidth", 160, configured, {"style": "aero"}) == 60
