"""Explorer's 96 DPI toolbar geometry and glass in the installed GTK styles."""

import re
import shutil
from base64 import b64decode
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

import pytest
from conftest import REPO, run_bash_with_steps_result
from PIL import Image

HISTORY = ".nautilus-window headerbar box.start > stack > widget > box > button.image-button"
THUNAR_FORWARD = ".thunar toolbar > toolbutton:nth-child(2) button"
TOOLBAR = {3: ".thunar toolbar", 4: ".nautilus-window .top-bar headerbar"}
FIELD = {3: ".thunar toolbar .path-bar", 4: ".nautilus-window .nautilus-pathbar"}


@pytest.fixture(scope="module")
def navigation_styles(tmp_path_factory):
    home = tmp_path_factory.mktemp("aero-navigation")
    theme = home / ".themes/Chicago95Aero"
    shutil.copytree(REPO / "aero/gtk/Chicago95Aero", theme)
    result = run_bash_with_steps_result(home, "SETUP_DPI=96 import_gtk_progress Chicago95Aero")
    assert result.returncode == 0, result.stderr
    return {3: theme / "gtk-3.0/gtk.css", 4: home / ".config/gtk-4.0/gtk.css"}


def declarations(sheet, selector):
    css = re.sub(r"/\*.*?\*/", "", sheet.read_text(), flags=re.S)
    blocks = re.findall(rf"^{re.escape(selector)}\s*\{{([^}}]*)\}}", css, re.M)
    return dict(re.findall(r"^\s*([\w-]+): (.*);$", "\n".join(blocks), re.M))


def native_colours(points):
    with Image.open(REPO.parent / "tests/references/themes/win7/file-manager/navigation.png") as capture:
        rgb = capture.convert("RGB")
        return [f"#{bytes(rgb.getpixel(point)).hex()}" for point in points]


def test_gtk4_centres_the_24px_history_faces_at_row_15(navigation_styles):
    face = declarations(navigation_styles[4], HISTORY)
    assert [face[key] for key in ("min-width", "min-height", "background-size", "margin-bottom")] == [
        "24px",
        "24px",
        "24px 24px",
        "12px",
    ]


def test_gtk4_places_the_22px_address_field_at_row_4_of_the_42px_header(navigation_styles):
    assert declarations(navigation_styles[4], FIELD[4])["margin-bottom"] == "12px"


@pytest.mark.parametrize("version", [4, 3])
def test_address_glass_uses_the_native_top_and_bottom_strokes_at_column_450(navigation_styles, version):
    field = declarations(navigation_styles[version], FIELD[version])
    assert [field["border-top-color"], field["border-bottom-color"]] == native_colours([(450, 4), (450, 25)])


def test_thunar_starts_the_address_border_at_column_71_after_the_history_buttons(navigation_styles):
    assert declarations(navigation_styles[3], THUNAR_FORWARD)["min-width"] == "26px"


@pytest.mark.parametrize("version", [4, 3])
def test_navigation_glass_runs_from_the_light_leading_edge_to_blue_at_column_200(navigation_styles, version):
    left, middle = native_colours([(0, 0), (200, 0)])
    background = declarations(navigation_styles[version], TOOLBAR[version])["background-image"]
    assert f"linear-gradient(to right, {left} 11px, {middle} 200px," in background


def test_gtk4_places_the_24px_faces_at_columns_3_and_31_in_the_content_header(navigation_styles):
    sheet = navigation_styles[4]
    content = ".nautilus-window .content-pane headerbar > windowhandle > box:dir(ltr)"
    forward = declarations(sheet, f"{HISTORY}:last-child:dir(ltr)")
    assert [declarations(sheet, content)["padding-left"], forward["margin-left"], forward["margin-right"]] == [
        "3px",
        "-2px",
        "10px",
    ]


@pytest.mark.parametrize(("child", "asset"), [("first", "go-previous"), ("last", "go-next")])
def test_enabled_history_button_paints_the_24px_aero_face_at_its_intrinsic_size(navigation_styles, child, asset):
    button = declarations(navigation_styles[4], f"{HISTORY}:{child}-child:not(:disabled)")
    graphic = button["background-image"].removeprefix('url("data:image/svg+xml;base64,').removesuffix('")')
    assert b64decode(graphic) == (REPO / f"aero/icons/{asset}.svg").read_bytes()


@pytest.mark.parametrize("version", [4, 3])
def test_history_faces_share_the_native_glass_recess_at_column_29(navigation_styles, version):
    sheet = navigation_styles[version]
    background = declarations(sheet, TOOLBAR[version])["background-image"]
    url = re.match(r'url\("([^"]+)"\)', background)[1]
    asset = sheet.parent / Path(unquote(urlsplit(url).path))
    gradient = ElementTree.parse(asset).find('.//{*}linearGradient[@id="glass"]')
    assert [stop.get("stop-color") for stop in gradient] == native_colours([(29, 4), (29, 15), (29, 26)])


def test_thunar_keeps_the_24px_history_faces_centred_at_columns_15_and_43_in_the_33px_cells(navigation_styles):
    sheet = navigation_styles[3]
    buttons = (".thunar toolbar > toolbutton:first-child button", THUNAR_FORWARD)
    assert [declarations(sheet, f"{button} image")["-gtk-icon-transform"] for button in buttons] == [
        "translate(-1px, 0.5px)",
        "translate(-6px, 0.5px)",
    ]
    assert [declarations(sheet, f"{button}:disabled")["background-position"] for button in buttons] == [
        "calc(50% - 1px) calc(50% + 0.5px)",
        "calc(50% - 6px) calc(50% + 0.5px)",
    ]


@pytest.mark.parametrize("version", [4, 3])
def test_the_address_fill_transmits_the_toolbar_glass_at_columns_380_and_450(navigation_styles, version):
    background = declarations(navigation_styles[version], FIELD[version])["background"]
    with Image.open(REPO.parent / "tests/references/themes/win7/file-manager/navigation.png") as capture:
        native = capture.convert("RGB")
        glass = [native.getpixel((x, 0))[0] for x in (380, 450)]
        fill = [native.getpixel((x, 15))[0] for x in (380, 450)]
    opacity = sum((face - base) / (255 - base) for face, base in zip(fill, glass, strict=True)) / len(fill)
    assert f"rgba(255, 255, 255, {opacity:.2f})" in background


@pytest.mark.parametrize("version", [4, 3])
def test_resting_breadcrumb_text_uses_the_darkest_ink_in_windows(navigation_styles, version):
    selector = f"{FIELD[version]} button:not(:disabled):not(:hover):not(:active) label"
    assert declarations(navigation_styles[version], selector)["color"] == native_colours([(303, 13)])[0]


def test_switching_from_96_to_120_dpi_restores_both_navigation_styles(tmp_path):
    theme = tmp_path / ".themes/Chicago95Aero"
    shutil.copytree(REPO / "aero/gtk/Chicago95Aero", theme)
    result = run_bash_with_steps_result(
        tmp_path, "SETUP_DPI=96 import_gtk_progress Chicago95Aero && SETUP_DPI=120 import_gtk_progress Chicago95Aero"
    )
    assert result.returncode == 0, result.stderr
    for sheet in (theme / "gtk-3.0/gtk.css", tmp_path / ".config/gtk-4.0/gtk.css"):
        assert "history-glass.svg" not in sheet.read_text()


@pytest.mark.parametrize("version", [4, 3])
def test_address_side_strokes_match_explorer_at_row_15(navigation_styles, version):
    # The 520px parity crop ends before the address field's right edge.
    with Image.open(REPO.parent / "tests/references/win7explorer1.png") as capture:
        native = capture.convert("RGB")
        sides = [f"#{bytes(native.getpixel((7 + x, 31 + 15))).hex()}" for x in (71, 555)]
    field = declarations(navigation_styles[version], FIELD[version])
    assert [field["border-left-color"], field["border-right-color"]] == sides


@pytest.mark.parametrize("version", [4, 3])
def test_band_has_no_shade_below_the_field_where_explorer_keeps_5dabe9_at_column_300(navigation_styles, version):
    assert native_colours([(300, row) for row in range(27, 32)]) == ["#5dabe9"] * 5
    assert "rgba(0, 0, 0" not in declarations(navigation_styles[version], TOOLBAR[version])["background-image"]


def test_history_recess_shades_row_31_by_5_to_10_percent_from_column_6_to_60_and_leaves_column_66_clear():
    from test_aero_buttons import rendered

    recess = REPO / "aero/gtk/Chicago95Aero/history-glass.svg"
    width, height = (int(ElementTree.parse(recess).getroot().get(side)) for side in ("width", "height"))
    art = rendered(recess.read_text(), (width, height))
    # Explorer's band loses 12 to 21 of its 157 to 229 levels below the recess, and nothing past it.
    shade = [art.getpixel((column, 31))[3] / 255 if column < width else 0 for column in (6, 30, 60, 66)]
    assert [0.05 <= share <= 0.10 for share in shade[:3]] == [True] * 3, shade
    assert shade[3] == 0
