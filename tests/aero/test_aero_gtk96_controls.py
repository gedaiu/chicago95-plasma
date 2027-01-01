"""Windows 7 GTK controls at 96 DPI, measured on the VM's widget gallery."""

import re
import subprocess
import sys
from base64 import b64decode

import aero_gtk4
import aero_gtk96
import pytest
from conftest import REPO
from test_aero_gtk4_controls import LAYERED, embedded, layers
from test_aero_gtk4_controls import rules as written_rules


def rules(sheet):
    """The sheet's rules by the selectors of a focused window, without GTK 3's backdrop twins."""

    def plain(selectors):
        return ", ".join(name for name in selectors.split(", ") if not name.endswith(":backdrop"))

    return {plain(selectors): declarations for selectors, declarations in written_rules(sheet).items()}


TOOLKITS = pytest.mark.parametrize("gtk3", (True, False), ids=("gtk3", "gtk4"))


@TOOLKITS
def test_96_dpi_sheet_never_measures_a_device_overhang(gtk3, tmp_path):
    assert "var(" not in aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3)


def test_gtk3_sheet_has_no_filter_which_gtk3_rejects(tmp_path):
    assert "filter:" not in aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=True)


def test_standard_grid_leaves_the_144_dpi_lengths_as_they_were():
    with aero_gtk4.on_grid(aero_gtk4.STANDARD):
        assert aero_gtk4.device(3) == "3px"
        assert aero_gtk4.far("x") == "100%"
        assert aero_gtk4.far("y", 2) == "calc(100% - 2px)"
        assert aero_gtk4.span("x", 3) == "calc(100% - 3px)"
    assert aero_gtk4.device(3) == "2px"


def test_gtk3_sheet_embeds_no_drawing_which_gtk3_never_paints(tmp_path):
    sheet = aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=True)
    assert "data:image" not in sheet
    drawings = {path.as_uri() for path in tmp_path.iterdir()}
    assert drawings and drawings == set(re.findall(r'url\("([^"]+)"\)', sheet))


def test_gtk3_picks_no_gradient_at_100_percent_since_drawing_one_crashes_it(tmp_path):
    sheet = aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=True)
    assert set(re.findall(r"-gtk-scaled\(([a-z-]+)\(", sheet)) == {"url"}


@TOOLKITS
def test_every_drawing_shown_above_100_percent_holds_two_pixels_for_each_one_it_covers(gtk3, tmp_path):
    sheet = aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3)
    drawing = r'url\("(?:file://[^"]+/([^"/]+\.svg)|data:image/svg\+xml;base64,([^"]+))"\)'
    picked = re.findall(rf", {drawing}\)", sheet)
    unpicked = re.findall(rf"(?<!-gtk-scaled\(){drawing}(?!\))", sheet)
    named = r'width="([\d.]+)" height="([\d.]+)" viewBox="\S+ \S+ (\S+) (\S+)"'
    densities = set()
    for name, data in picked:
        art = (tmp_path / name).read_text() if name else b64decode(data).decode()
        width, height, columns, rows = map(float, re.search(named, art).groups())
        densities.add((width / columns, height / rows))

    assert (len(picked) > 100, unpicked, densities) == (True, [], {(2.0, 2.0)})


@TOOLKITS
def test_every_96_dpi_rule_places_each_background_layer(gtk3, tmp_path):
    for selector, properties in rules(aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3)).items():
        counts = {len(layers(properties[name])) for name in LAYERED if name in properties}
        assert len(counts) <= 1, selector


@TOOLKITS
@pytest.mark.parametrize(
    "selector",
    (
        "box.chicago95-stacked-spin > box > button.up",
        "notebook > header.top > tabs > tab:checked",
        "progressbar.horizontal > trough",
        "frame",
    ),
)
def test_structural_controls_have_a_96_dpi_rule(gtk3, selector, tmp_path):
    assert selector in rules(aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3))


@TOOLKITS
def test_selected_tab_covers_two_pixels_of_each_neighbour(gtk3, tmp_path):
    sheet = rules(aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3))
    assert sheet["notebook > header.top > tabs > tab:checked"]["margin"] == "0 -2px -1px"


def test_default_button_glows_30d4ff_inside_its_3c7fb1_edge():
    rings, _ = aero_gtk96.BUTTON_STATES[aero_gtk4.DEFAULT_BUTTON]
    assert [ring[0] for ring in rings] == ["#3c7fb1", "#30d4ff", "#98e7fd"]


def test_check_box_is_thirteen_pixels_wide():
    drawing = embedded(re.search(r"url\([^)]*\)", aero_gtk96.check_face("", "")).group())
    assert (drawing.get("width"), drawing.get("height")) == ("13", "13")


@pytest.mark.parametrize("name", ("check_face", "slider_thumb"))
def test_vector_artwork_has_no_crisp_edges(name):
    drawing = aero_gtk96.check_face("", ":checked") if name == "check_face" else aero_gtk96.slider_thumb("", True)
    assert "crispEdges" not in drawing


@TOOLKITS
@pytest.mark.parametrize("state", ("", ":hover", ":active", ":disabled"))
@pytest.mark.parametrize(
    ("node", "marks"),
    (("check", ("", ":checked", ":indeterminate")), ("radio", ("", ":checked"))),
    ids=("check", "radio"),
)
def test_indicator_is_the_theme_bitmap_at_100_percent_and_a_drawing_above(gtk3, state, node, marks, tmp_path):
    sheet = written_rules(aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3))
    for mark in marks:
        name = f"checkbutton{state} > {node}{mark}"
        face = next(
            rule["background"]
            for selectors, rule in sheet.items()
            if name in selectors.split(", ") and "background" in rule
        )
        bitmap, drawing = re.fullmatch(
            r"-gtk-scaled\((url\([^)]+\)), (url\([^)]+\))\) 0 0 / 13px 13px no-repeat", face
        ).groups()
        assert ("image/png" in bitmap, "image/svg+xml" in drawing) == (not gtk3, not gtk3)
        assert (".png" in bitmap, ".svg" in drawing) == (gtk3, gtk3)


def test_setup_adds_the_96_dpi_controls_to_both_gtk_sheets():
    steps = (REPO / "setup/steps.sh").read_text()
    start = steps.index('if sys.argv[3] == "Chicago95Aero" and sys.argv[7] == "96":')
    block = steps[start : steps.index('if sys.argv[3] == "Chicago95Aero" and sys.argv[7] == "144":')]
    assert 'block += aero_gtk96_controls_css(assets, gtk3=sys.argv[4] == "3.0")' in block


@TOOLKITS
def test_vertical_bar_never_borrows_the_level_bar_shades(gtk3, tmp_path):
    sheet = rules(aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3))
    level, upright = (
        layers(sheet[f"progressbar.{axis} > trough > progress"]["background-image"])
        for axis in ("horizontal", "vertical")
    )
    assert "#9ceeac" in "".join(upright)
    assert not {layer for layer in level if "0.0125" in layer} & set(upright)


@TOOLKITS
@pytest.mark.parametrize(("state", "fill"), (("", "#ffffff"), (":disabled", "#f0f0f0")), ids=("rest", "disabled"))
def test_spin_box_has_the_frame_of_a_text_field(gtk3, state, fill):
    with aero_gtk4.on_grid(aero_gtk4.STANDARD):
        sheet = rules(aero_gtk96.spin_css(gtk3))
        frame = aero_gtk96.field_box(state, fill)
    assert {name: sheet[aero_gtk96.SPIN + state][name] for name in LAYERED} == {name: frame[name] for name in LAYERED}


@TOOLKITS
def test_vertical_fill_covers_the_bottom_edge_of_its_trough(gtk3, tmp_path):
    sheet = rules(aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3))
    assert sheet["progressbar.vertical > trough > progress"]["margin"] == "0 0 -1px"


def test_menu_bar_glaze_breaks_after_seven_rows():
    assert "#e5eaf5 7px, #d4dbed 7px" in aero_gtk96.MENU_GLAZE


@TOOLKITS
@pytest.mark.parametrize(
    ("editor", "left"),
    (("list > row", "2px"), (f"{aero_gtk96.SPIN} > spinbutton:not(.vertical) > {{text}}", "3px")),
    ids=("list", "spin-box"),
)
def test_text_starts_on_the_column_windows_starts_it_on(gtk3, tmp_path, editor, left):
    selector = editor.format(text="entry" if gtk3 else "text")
    sheet = rules(aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3))
    padding = next(found["padding"] for name, found in sheet.items() if name.split(", ")[0] == selector)
    assert padding.split()[-1] == left


@TOOLKITS
def test_report_header_is_twenty_two_rows_over_its_line(gtk3, tmp_path):
    with aero_gtk4.on_grid(aero_gtk4.STANDARD):
        assert [size for _, _, size in aero_gtk96.header_band()] == ["100% 1px", "100% 1px", "100% 22px"]
        assert aero_gtk96.header_band()[0][1] == "0 22px"


@TOOLKITS
def test_disabled_static_text_is_etched_and_disabled_button_text_is_not(gtk3, tmp_path):
    sheet = rules(aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3))
    assert sheet["label:disabled"]["text-shadow"] == "1px 1px #ffffff"
    assert any("button label:disabled" in name and body.get("text-shadow") == "none" for name, body in sheet.items())


PARSE = """
import sys, gi
gi.require_version("Gtk", sys.argv[1])
from gi.repository import Gtk
provider = Gtk.CssProvider()
provider.connect("parsing-error", lambda _, section, error: print(error.message))
try:
    provider.load_from_path(sys.argv[2])
except Exception as error:
    print(error)
"""


@TOOLKITS
def test_toolkit_parses_the_96_dpi_sheet_without_an_error(gtk3, tmp_path):
    sheet = tmp_path / "gtk.css"
    sheet.write_text(aero_gtk96.aero_gtk96_controls_css(tmp_path / "art", gtk3=gtk3))
    version = "3.0" if gtk3 else "4.0"
    parsed = subprocess.run(
        [sys.executable, "-c", PARSE, version, str(sheet)], capture_output=True, text=True, check=True
    )
    assert parsed.stdout == ""


def test_gtk3_controls_of_a_background_window_keep_their_faces_since_every_selector_has_a_backdrop_twin(tmp_path):
    sheet = aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=True)
    selectors = [selectors.split(",") for selectors in re.findall(r"([^{};]+)\{", sheet)]
    assert selectors
    for group in selectors:
        names = [name.strip() for name in group]
        plain = [name for name in names if not name.endswith(":backdrop")]
        assert names == plain + [f"{name}:backdrop" for name in plain]


def test_gtk4_controls_need_no_backdrop_rules(tmp_path):
    assert ":backdrop" not in aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=False)


@pytest.mark.parametrize("gtk3", [True, False], ids=["gtk3", "gtk4"])
def test_plain_window_text_is_black(tmp_path, gtk3):
    sheet = aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3)
    assert re.search(r"window\.background[^{}]*\{\s*color: #000000;", sheet)


@pytest.mark.parametrize(
    ("gtk3", "selector", "absent"),
    ((True, "entry:focus", "entry:focus-within"), (False, "entry:focus-within", "entry:focus")),
    ids=("gtk3", "gtk4"),
)
def test_focused_entry_edge_is_3d7bad_by_the_state_the_toolkit_sets(tmp_path, gtk3, selector, absent):
    sheet = rules(aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3))
    assert absent not in sheet and "#3d7bad" in str(sheet[selector])


def test_gtk3_entry_highlights_its_text_in_3399ff(tmp_path):
    sheet = rules(aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=True))
    assert "#3399ff" in str(sheet["entry selection"])


@TOOLKITS
def test_only_the_last_resting_tab_ends_2_pixels_before_its_own_box(gtk3, tmp_path):
    sheet = rules(aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3))
    tab = "notebook > header.top > tabs > tab"
    widths = [str(sheet[selector]["background-size"]).split(",")[0] for selector in (tab, f"{tab}:last-child")]
    assert widths == ["100% 1px", "calc(100% - 2px) 1px"]


def arrow_columns(direction):
    points = embedded(aero_gtk96.scroll_arrow(direction, False)).find("{*}polygon").get("points")
    return sorted({float(point.split(",")[0]) for point in points.split()})


@pytest.mark.parametrize(("direction", "columns"), (("left", [6, 10]), ("right", [7, 11])))
def test_level_scroll_arrow_is_four_columns_deep(direction, columns):
    assert arrow_columns(direction) == columns


def test_slider_thumb_point_ends_on_the_nineteenth_row():
    assert "V13.45L5 18.35L0 13.45z" in aero_gtk96.pointer(0)


@TOOLKITS
@pytest.mark.parametrize(("axis", "along"), (("horizontal", "min-width"), ("vertical", "min-height")))
def test_slider_box_holds_the_shadow_beside_its_ten_pixel_thumb(gtk3, axis, along, tmp_path):
    sheet = rules(aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3))
    child = " " if gtk3 else " > "
    assert sheet[f"scale.{axis}{child}trough{child}slider"][along] == "11px"


@TOOLKITS
def test_96_dpi_sheet_has_no_length_in_thirds_of_a_pixel(gtk3, tmp_path):
    assert not re.findall(r"\d*\.(?:3333|6666)\d*px", aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3))


def test_gtk4_disabled_check_box_is_not_greyed_twice(tmp_path):
    sheet = rules(aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=False))
    assert sheet["checkbutton:disabled > check"]["filter"] == "none"


def test_gtk3_grip_cover_leaves_the_shortest_thumb_its_bottom_rim():
    with aero_gtk4.on_grid(aero_gtk4.STANDARD):
        assert aero_gtk96.grip_cover(False, "right")[2] == "calc(100% - 4px) calc((16px - 100%) * 11)"


@pytest.mark.parametrize("level", (True, False), ids=("horizontal", "vertical"))
def test_scroll_thumb_edge_is_979797_down_both_sides(level):
    with aero_gtk4.on_grid(aero_gtk4.STANDARD):
        images = layers(aero_gtk96.scroll_thumb(level)["background-image"])
    assert images[:2] == [aero_gtk4.solid("#979797")] * 2


def test_header_after_the_last_column_opens_with_a_divider():
    with aero_gtk4.on_grid(aero_gtk4.STANDARD):
        assert aero_gtk96.header_filler()[0] == (aero_gtk96.FILLER_DIVIDER, "0 0", "1px 22px")


def test_gtk4_header_band_stays_inside_the_white_padding(tmp_path):
    sheet = rules(aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=False))
    table = sheet["columnview.view:not(.navigation-sidebar)"]
    assert layers(table["background-position"])[:3] == ["2px 24px", "2px 25px", "2px 2px"]
    assert layers(table["background-size"])[0] == "calc(100% - 4px) 1px"


def test_combo_gloss_breaks_half_a_pixel_above_the_middle():
    with aero_gtk4.on_grid(aero_gtk4.STANDARD):
        faces = aero_gtk96.combo_box(aero_gtk96.RESTING)["background-image"]
    assert "calc(50% + -0.5px)" in faces


@pytest.mark.parametrize("name", ("FILL_ENDS", "VERTICAL_FILL_ENDS"))
def test_shade_at_the_end_of_a_fill_weakens_towards_its_outer_edge(name):
    shades = [stops for _, _, stops in getattr(aero_gtk96, name) if stops.startswith("rgba(0, 0, 0")]
    first_opacities = [float(re.match(r"rgba\(0, 0, 0, ([\d.]+)\)", stops).group(1)) for stops in shades]
    assert first_opacities[0] < first_opacities[1]
    assert first_opacities[-1] < first_opacities[-2] < first_opacities[-3]


@pytest.mark.parametrize(
    ("shift", "held"),
    (
        (-1, "#ebebeb calc(50% + -1px), #dddddd calc(50% + -1px), #dddddd calc(50% + 0px)"),
        (1, "#ebebeb calc(50% + 0px), #ebebeb calc(50% + 1px), #dddddd calc(50% + 1px)"),
    ),
    ids=("resting", "pressed"),
)
def test_gloss_holds_one_row_on_the_far_side_of_its_break(shift, held):
    with aero_gtk4.on_grid(aero_gtk4.STANDARD):
        face = aero_gtk4.glossy("#f2f2f2", "#ebebeb", "#dddddd", "#cfcfcf", shift, hold=1)
    assert held in face and "#f2f2f2 1.5px" in face
