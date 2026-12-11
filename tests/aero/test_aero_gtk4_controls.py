import re
import xml.etree.ElementTree as ET
from base64 import b64decode

import aero_gtk4
import pytest
from conftest import REPO

LAYERED = ("background-image", "background-position", "background-size")


def rules(sheet):
    return {
        selector.strip(): dict(line.strip().rstrip(";").split(": ", 1) for line in body.strip().splitlines())
        for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", sheet)
    }


def layers(value):
    """A comma-separated background value, ignoring the commas inside functions."""
    parts, depth, start = [], 0, 0
    for index, character in enumerate(value):
        depth += (character == "(") - (character == ")")
        if character == "," and not depth:
            parts.append(value[start:index].strip())
            start = index + 1
    return [*parts, value[start:].strip()]


def embedded(image):
    return ET.fromstring(b64decode(image.split("base64,")[1].rstrip('")')))


def test_device_lengths_are_two_thirds_of_a_logical_pixel_at_144_dpi():
    assert [aero_gtk4.device(pixels) for pixels in (0, 1, 3, 27)] == ["0", "0.666667px", "2px", "18px"]


def test_far_layers_stop_at_the_declared_overhang():
    assert aero_gtk4.far("x") == "calc(100% - var(--device-overhang-x, 0px))"
    assert aero_gtk4.far("y", 2) == "calc(100% - 1.33333px - var(--device-overhang-y, 0px))"
    assert aero_gtk4.span("x", 3) == "calc(100% - 2px - var(--device-overhang-x, 0px))"


@pytest.mark.parametrize("selector", sorted(rules(aero_gtk4.aero_gtk4_controls_css())))
def test_every_rule_gives_each_background_layer_a_position_and_a_size(selector):
    properties = rules(aero_gtk4.aero_gtk4_controls_css())[selector]
    counts = {len(layers(properties[name])) for name in LAYERED if name in properties}
    assert len(counts) <= 1


def test_push_button_keeps_one_clear_device_pixel_around_two_rings():
    button = rules(aero_gtk4.button_css())[aero_gtk4.PUSH_BUTTON]
    positions = layers(button["background-position"])
    assert positions[0] == "0.666667px 0.666667px"
    assert positions[-1] == "2px 2px"
    assert layers(button["background-size"])[-1] == (
        "calc(100% - 4px - var(--device-overhang-x, 0px)) calc(100% - 4px - var(--device-overhang-y, 0px))"
    )
    assert button["transition"] == "none"


def test_default_button_has_three_rings_before_its_face():
    default = ".default:not(:hover):not(:active):not(:checked):not(:disabled)"
    button = rules(aero_gtk4.button_css())[aero_gtk4.PUSH_BUTTON + default]
    assert layers(button["background-position"])[-1] == "2.66667px 2.66667px"


def test_ring_corner_is_a_device_pixel_vector_crop():
    rings = aero_gtk4.BUTTON_STATES[""][0]
    corner = embedded(aero_gtk4.ring_corner(rings, 2.5, 3, 1, 1))
    assert (corner.get("width"), corner.get("height"), corner.get("viewBox")) == ("3", "3", "9 9 3 3")
    assert [path.get("fill") for path in corner] == ["#707070", "#f3f3f3"]


def test_gloss_breaks_one_device_pixel_above_the_middle_of_a_push_button():
    assert aero_gtk4.glossy("#f2f2f2", "#ebebeb", "#dddddd", "#cfcfcf") == (
        "linear-gradient(to bottom, #f2f2f2 0.333333px, #ebebeb calc(50% + -0.666667px), "
        "#dddddd calc(50% + -0.666667px), #cfcfcf calc(100% - 0.333333px))"
    )


def test_entry_edges_take_the_four_native_colours_per_state():
    sheet = rules(aero_gtk4.entry_css())
    resting = layers(sheet["entry"]["background-image"])
    assert resting[4:8] == [aero_gtk4.solid(colour) for colour in ("#abadb3", "#e3e9ef", "#e2e3ea", "#dbdfe6")]
    assert resting[8] == aero_gtk4.solid("#ffffff")
    assert layers(sheet["entry:disabled"]["background-image"])[8] == aero_gtk4.solid("#f0f0f0")
    assert layers(sheet["entry.chicago95-read-only:not(:disabled)"]["background-image"])[8] == aero_gtk4.solid(
        "#f0f0f0"
    )


def test_near_paddings_of_placed_controls_are_whole_logical_pixels():
    sheet = rules(aero_gtk4.aero_gtk4_controls_css())
    for selector in ("entry", "list", "textview.view", "progressbar.horizontal > trough", "scale.horizontal"):
        top, *others = sheet[selector]["padding"].split()
        left = others[-1] if len(others) == 3 else (others[0] if others else top)
        assert all(re.fullmatch(r"\d+(px)?", length) for length in (top, left)), selector


def test_crisp_triangle_loses_a_pixel_at_each_end_of_every_row():
    arrow = ET.fromstring(aero_gtk4.crisp_triangle(11, 6, "#010101"))
    assert arrow.get("points") == "-0.25,0 11.25,0 5.5,5.75"
    assert arrow.get("shape-rendering") == "crispEdges"


def test_combo_arrow_sits_eight_device_pixels_inside_the_far_edge():
    resting = aero_gtk4.COMBO + ":not(:hover):not(:active):not(:checked):not(:disabled)"
    combo = rules(aero_gtk4.combo_css())[resting]
    assert layers(combo["background-position"])[0] == (
        "calc(100% - 5.33333px - var(--device-overhang-x, 0px)) calc(50% - var(--device-overhang-y, 0px) / 2)"
    )
    assert layers(combo["background-size"])[0] == "7.33333px 4px"


def test_check_box_is_twenty_device_pixels_and_radio_nineteen_from_one_below():
    sheet = rules(aero_gtk4.indicator_css())
    assert sheet["checkbutton > check"]["background"].endswith("0 0 / 13.3333px 13.3333px no-repeat")
    assert sheet["checkbutton > radio"]["background"].endswith("0 0.666667px / 12.6667px 12.6667px no-repeat")
    well = embedded(sheet["checkbutton > check:checked"]["background"].split(" 0 0 / ")[0])
    assert (well.get("width"), well.get("height")) == ("20", "20")
    assert sheet["checkbutton:disabled > check"] != sheet["checkbutton > check"]


def test_radio_reuses_the_theme_artwork_for_every_state():
    sheet = rules(aero_gtk4.indicator_css())
    faces = {
        sheet[f"checkbutton{state} > radio{mark}"]["background"]
        for state in aero_gtk4.RADIO_STATES
        for mark in ("", ":checked")
    }
    assert len(faces) == 8


def test_spin_buttons_stack_inside_the_field_edge():
    sheet = rules(aero_gtk4.spin_css())
    up = sheet[f"{aero_gtk4.SPIN_BUTTON}.up"]
    down = sheet[f"{aero_gtk4.SPIN_BUTTON}.down"]
    assert layers(up["background-position"])[-3] == "0.666667px 1.33333px"
    assert layers(down["background-position"])[-3] == "0.666667px 0"
    assert layers(up["background-image"])[-1] == aero_gtk4.solid("#abadb3")
    assert sheet[f"{aero_gtk4.SPIN} > spinbutton:not(.vertical) > button > image"]["opacity"] == "0"


def test_group_line_starts_ten_device_pixels_down_and_ends_one_row_before_its_light():
    frame = rules(aero_gtk4.group_css())["frame"]
    positions = layers(frame["background-position"])
    assert positions[:4] == [
        "1.33333px 6.66667px",
        "1.33333px 7.33333px",
        "1.33333px calc(100% - 0.666667px - var(--device-overhang-y, 0px))",
        "1.33333px calc(100% - var(--device-overhang-y, 0px))",
    ]


def test_glaze_draws_bevel_lines_then_gradient_caps_around_a_flat_middle():
    near, middle, far_side = aero_gtk4.PROGRESS_TROUGH
    images = [image for image, _, _ in aero_gtk4.glazed(near, middle, far_side, 1)]
    assert images[:2] == [aero_gtk4.solid("#f3f3f3"), aero_gtk4.solid("#fcfcfc")]
    assert images[2].startswith("linear-gradient(to bottom, #efefef 0.333333px")
    assert images[3] == aero_gtk4.solid("#eaeaea")
    assert images[4].startswith("linear-gradient(to top, #d5d5d5 0.333333px")
    assert images[5] == aero_gtk4.solid("#c9c9c9")


def test_scrollbar_reserves_27_device_pixels_for_each_arrow_and_one_beside_the_thumb():
    sheet = rules(aero_gtk4.scrollbar_css())
    assert sheet["scrollbar.horizontal > range > trough"]["padding"] == "0 18px"
    assert sheet["scrollbar.vertical > range > trough"]["padding"] == "18px 0"
    assert sheet["scrollbar.horizontal slider"]["margin"] == "1px 0 0"
    assert sheet["scrollbar.vertical slider"]["margin"] == "0 0 0 1px"
    assert sheet["scrollbar.horizontal slider"]["transition"] == "none"


def test_trackbar_groove_is_six_device_pixels_and_the_pointer_fifteen_by_twenty_eight():
    sheet = rules(aero_gtk4.slider_css())
    groove = sheet["scale.horizontal > trough"]
    assert layers(groove["background-size"])[-1].endswith(" 4px")
    assert sheet["scale.horizontal > trough > slider"]["background"].endswith("/ 10px 18.6667px no-repeat")
    assert sheet["scale.vertical > trough > slider"]["background"].endswith("/ 18.6667px 10px no-repeat")
    thumb = embedded(sheet["scale.horizontal > trough > slider"]["background"].split(" 0 ")[0])
    assert (thumb.get("width"), thumb.get("height")) == ("15", "28")


def test_notebook_pane_starts_under_the_tab_strip_and_selected_tab_reaches_into_it():
    sheet = rules(aero_gtk4.notebook_css())
    assert layers(sheet["notebook"]["background-position"])[0] == "0 18px"
    assert sheet["notebook > header.top > tabs > tab:checked"]["margin-bottom"] == "-1px"
    assert layers(sheet["notebook > header.top > tabs > tab"]["background-position"])[0] == "0 1.33333px"


def test_setup_adds_the_device_controls_to_the_gtk4_sheet_only():
    steps = (REPO / "setup/steps.sh").read_text()
    block = steps[steps.index('if sys.argv[3] == "Chicago95Aero" and sys.argv[7] == "144":') :]
    assert 'if sys.argv[4] == "4.0":\n        from aero_gtk4 import aero_gtk4_controls_css' in block[:700]
