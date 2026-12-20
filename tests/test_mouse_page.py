"""The Control Panel's Mouse pages after Windows 98's Mouse Properties: the settings are the button configuration,
the double-click speed (with the test area) and, on Motion, the pointer speed; the pictures are the guest's."""

import pytest
from conftest import REPO, load_script
from PIL import Image
from PySide6.QtWidgets import QRadioButton

FACE = (192, 192, 192)


@pytest.fixture(scope="session")
def control_panel():
    module = load_script("chicago95-control-panel")
    module.CHICAGO95_DATA = REPO / "data"
    return module


def buttons_tab(control_panel, settings=None, **actions):
    return control_panel.build_tab("Mouse", "Buttons", settings or {}, control_panel.Actions(**actions))


def test_the_mouse_sheet_has_the_originals_three_tabs(control_panel):
    assert control_panel.PAGE_TABS["Mouse"] == ("Buttons", "Pointers", "Motion")


def test_buttons_tab_fields_default_to_right_handed_and_a_500_ms_double_click(control_panel, qt_app):
    assert buttons_tab(control_panel).values() == {"MOUSE_HAND": "right", "DOUBLE_CLICK_MS": "500"}


def test_choosing_left_handed_and_a_slower_double_click_reports_both(control_panel, qt_app):
    tab = buttons_tab(control_panel)
    next(button for button in tab.findChildren(QRadioButton) if button.text() == "&Left-handed").setChecked(True)
    tab.speed.setValue(tab.speed.maximum())

    assert tab.values() == {"MOUSE_HAND": "left", "DOUBLE_CLICK_MS": "900"}


def test_the_slider_runs_from_slow_900_ms_on_the_left_to_fast_100_ms_on_the_right(control_panel, qt_app):
    tab = buttons_tab(control_panel, {"DOUBLE_CLICK_MS": "100"})

    assert (tab.speed.value(), tab.speed.maximum(), tab.speed.invertedAppearance()) == (tab.speed.minimum(), 900, True)


def test_the_test_area_opens_its_box_on_a_double_click_within_the_chosen_time_and_not_on_a_slow_one(
    control_panel, qt_app
):
    tab = buttons_tab(control_panel, {"DOUBLE_CLICK_MS": "300"})
    area = tab.test_area
    area.clicked_at(1000)
    area.clicked_at(1200)
    opened = area.open
    area.clicked_at(2000)
    area.clicked_at(2400)

    assert (opened, area.open) == (True, True)


def test_the_test_area_closes_the_box_again_on_the_next_double_click(control_panel, qt_app):
    area = buttons_tab(control_panel).test_area
    for at in (0, 100, 1000, 1100):
        area.clicked_at(at)

    assert area.open is False


def test_motion_tab_sets_the_pointer_speed_between_slow_and_fast(control_panel, qt_app):
    tab = control_panel.build_tab("Mouse", "Motion", {"POINTER_SPEED": "0.4"}, control_panel.Actions())

    assert (tab.values(), tab.pointer_speed.minimum(), tab.pointer_speed.maximum()) == (
        {"POINTER_SPEED": "0.4"},
        -10,
        10,
    )


def test_pointer_trails_are_shown_but_off_because_wayland_cannot_draw_them(control_panel, qt_app):
    tab = control_panel.build_tab("Mouse", "Motion", {}, control_panel.Actions())

    assert (tab.trails.isEnabled(), tab.trails.text(), "POINTER_TRAIL" in tab.fields) == (
        False,
        "Show pointer trails",
        False,
    )


def test_pointers_tab_keeps_the_pointer_size_choice(control_panel, qt_app):
    assert control_panel.build_tab("Mouse", "Pointers", {}, control_panel.Actions()).values() == {"CURSOR": "32"}


def test_mouse_keys_are_applied_by_the_mouse_component(control_panel):
    assert [control_panel.COMPONENTS_BY_KEY[key] for key in ("MOUSE_HAND", "DOUBLE_CLICK_MS", "POINTER_SPEED")] == [
        ("mouse",)
    ] * 3 and "mouse" in control_panel.INSTALL_ORDER


@pytest.mark.parametrize("name", ["mouse-right", "mouse-left", "jack-open", "jack-closed"])
@pytest.mark.parametrize("background", ["#c0c0c0", "#35254e", "#e4f5c1"])
def test_mouse_art_composites_only_the_guest_object(control_panel, qt_app, name, background):
    from PIL import ImageDraw
    from PySide6.QtGui import QColor, QImage, QPainter
    from reference import qimage_to_pil, screenshot

    native = screenshot("win98-se-" + name).convert("RGB")
    # Only face-coloured pixels connected to the outside belong to the dialog.
    # The mouse body and the open box also contain the same grey.
    expected = Image.new("RGB", (native.width + 2, native.height + 2), FACE)
    expected.paste(native, (1, 1))
    ImageDraw.floodfill(expected, (0, 0), QColor(background).getRgb()[:3])
    expected = expected.crop((1, 1, native.width + 1, native.height + 1))

    svg = control_panel.control_panel_picture(name + ".svg")
    image = QImage(svg.defaultSize(), QImage.Format_RGB32)
    image.fill(QColor(background))
    painter = QPainter(image)
    svg.render(painter)
    painter.end()
    assert qimage_to_pil(image).tobytes() == expected.tobytes()


@pytest.mark.parametrize(
    ("opened", "name", "offset"), [(False, "jack-closed", (31, 43)), (True, "jack-open", (25, 20))]
)
def test_double_click_art_sits_at_the_native_position(control_panel, qt_app, opened, name, offset):
    from reference import qimage_to_pil, screenshot

    tab = buttons_tab(control_panel)
    area = tab.test_area
    if opened:
        area.clicked_at(0)
        area.clicked_at(100)
    actual = qimage_to_pil(area.grab().toImage())
    native = screenshot("win98-se-" + name)
    x, y = offset
    assert actual.crop((x, y, x + native.width, y + native.height)).tobytes() == native.tobytes()
