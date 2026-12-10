import configparser
import importlib.util
import re
import subprocess
import sys

import pytest
from conftest import REPO
from PIL import Image

GENERATOR = REPO / "luna/gtk/make_luna_gtk.py"
COMMITTED = REPO / "luna/gtk/Chicago95Luna"
spec = importlib.util.spec_from_file_location("make_luna_gtk", GENERATOR)
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)

KEY_SELECTORS = [
    "button",
    "button:hover",
    "button:active",
    "button:disabled",
    "button.default",
    "entry",
    "entry:disabled",
    "check",
    "check:checked",
    "check:hover",
    "check:disabled",
    "radio",
    "radio:checked",
    "radio:disabled",
    "notebook > header > tabs > tab",
    "notebook > header.top > tabs > tab:checked",
    "menu",
    "menuitem:hover",
    "scrollbar slider",
    "scrollbar slider:hover",
    "progressbar > trough > progress",
    "scale slider",
    "headerbar.titlebar",
    "headerbar.titlebar:backdrop",
    "tooltip",
    "treeview header button",
    "spinbutton button",
    "switch",
    "switch:checked",
    "switch slider",
]
KEY_COLOURS = [
    "#003C74",
    "#FFC73C",
    "#7F9DB9",
    "#919B9C",
    "#ACA899",
    "#316AC5",
    "#FFFFE1",
    "#ECE9D8",
    "#1C5180",
    "#FFF0CF",
    "#E59700",
]


def css(version):
    return (COMMITTED / f"gtk-{version}" / "gtk.css").read_text()


def rule_bodies(text, selector):
    return re.findall(rf"(?:^|\n){re.escape(selector)}(?:, [^{{]+)? \{{\n(.*?)\n\}}", text, re.S)


def test_committed_theme_equals_generator_output(tmp_path):
    generator.write_theme(tmp_path)

    assert {
        path.relative_to(tmp_path).as_posix(): path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()
    } == {path.relative_to(COMMITTED).as_posix(): path.read_bytes() for path in COMMITTED.rglob("*") if path.is_file()}


@pytest.mark.parametrize("gtk3", (True, False))
def test_120dpi_window_frame_bands_fit_inside_the_allocated_padding(gtk3):
    css = generator.window_frame_css(gtk3, 120)
    side, bottom = map(float, re.search(r"padding: 0 ([0-9.]+)px ([0-9.]+)px;", css).groups())

    for shadow in re.findall(r"box-shadow: ([^;]+);", css):
        bands = re.findall(r"inset (?:-?([0-9.]+)px 0|0 -?([0-9.]+)px) #", shadow)
        assert max(float(horizontal) for horizontal, _ in bands if horizontal) == side
        assert max(float(vertical) for _, vertical in bands if vertical) == bottom


@pytest.mark.parametrize("version", ["3.0", "4.0"])
def test_css_has_a_rule_for_every_key_selector(version):
    text = css(version)

    assert [
        selector for selector in KEY_SELECTORS if not re.search(rf"(?:^|\n|, ){re.escape(selector)}(?:,| \{{)", text)
    ] == []


@pytest.mark.parametrize("version", ["3.0", "4.0"])
def test_theme_carries_the_measured_luna_colours(version):
    assets = COMMITTED / f"gtk-{version}" / "assets"
    text = css(version).upper() + (assets / "radio-face-normal.svg").read_text().upper()

    assert [colour for colour in KEY_COLOURS if colour not in text] == []


def test_css_sets_tahoma_at_eight_points():
    assert "font-family: Tahoma" in css("3.0") and "font-size: 8pt" in css("3.0")


def test_button_has_a_one_pixel_blue_border_rounded_three():
    body = rule_bodies(css("3.0"), "button")[0]

    assert [line in body for line in ("border: 1px solid #003C74;", "border-radius: 3px;", "color: #000000;")] == [
        True
    ] * 3


def test_hover_button_gets_the_orange_light_and_dark_bands():
    body = rule_bodies(css("3.0"), "button:hover")[0]

    assert ("#FFF0CF" in body, "#E59700" in body, "#FDD889" in body, "#F8B330" in body) == (True, True, True, True)


def test_scroll_bar_trough_paints_a_stepper_arrow_at_each_end_and_keeps_the_slider_off_them():
    vertical, horizontal = (
        rule_bodies(css("4.0"), "scrollbar.vertical trough")[0],
        rule_bodies(css("4.0"), "scrollbar.horizontal trough")[0],
    )

    assert (
        vertical.count("assets/stepper-"),
        "padding: 17px 0;" in vertical,
        "background-position: center top, center bottom, center;" in vertical,
        horizontal.count("assets/stepper-"),
        "padding: 0 17px;" in horizontal,
    ) == (2, True, True, 2, True)


def test_scroll_bar_is_17_pixels_through_bar_range_and_trough_with_nothing_painted_beside_the_trough():
    text = css("4.0")
    bar, parts = (
        rule_bodies(text, "scrollbar")[0],
        rule_bodies(text, "scrollbar > range, scrollbar > range > trough, scrollbar contents, scrollbar trough")[0],
    )

    assert (
        "background-color: transparent;" in bar and "padding: 0;" in bar and "margin: 0;" in bar,
        "min-width: 17px;" in parts and "margin: 0;" in parts and "padding: 0;" in parts and "border: none;" in parts,
    ) == (True, True)


def test_scroll_bar_trough_gradient_runs_across_the_bar():
    vertical = rule_bodies(css("4.0"), "scrollbar.vertical trough")[0]

    assert "linear-gradient(to right, #EEEDE5 0%, #F4F3EE 50%, #FEFEFB 100%)" in vertical


def test_stepper_icon_is_the_blue_17_pixel_button_with_the_navy_arrow():
    svg = generator.stepper_svg("up")

    assert ('width="17" height="17"' in svg, "#245CAB" in svg, "#89B0E6" in svg, 'rx="2.5"' in svg) == (True,) * 4


def test_popover_contents_and_arrow_are_white_inside_the_menu_border_and_the_popover_itself_paints_nothing():
    text = css("4.0")
    contents, arrow, popover = (
        rule_bodies(text, selector)[0] for selector in ("popover > contents", "popover > arrow", "popover.background")
    )

    assert (
        "background-color: #FFFFFF;" in contents and "border: 1px solid #ACA899;" in contents,
        "background-color: #FFFFFF;" in arrow,
        "background-color: transparent;" in popover and "background-image: none;" in popover,
    ) == (True, True, True)


def test_gtk_three_and_four_share_the_widget_rules():
    def shared(version):
        return (
            css(version)
            .replace(f"GTK {version}", "GTK")
            .replace(generator.indicator_backend_rules(version), "")
            .replace(generator.scrollbar_backend_rules(version), "")
            .replace(generator.scale_backend_rules(version), "")
            .replace(generator.input_backend_rules(version), "")
            .replace(generator.notebook_backend_rules(version), "")
            .replace(generator.libadwaita_block(), "")
            .removesuffix(
                generator.titlebar_block(
                    "title-active", "title-inactive", generator.INACTIVE_CAPTION, gtk3=version == "3.0"
                )
            )
        )

    assert shared("3.0") == shared("4.0")


def test_gtk_four_feeds_libadwaita_the_luna_face_view_accent_and_corner_as_custom_properties():
    text = css("4.0")
    root = text[text.index(":root {") : text.index("}", text.index(":root {"))]

    assert [
        f"--{name}: {value};" in root
        for name, value in (
            ("window-bg-color", "#ECE9D8"),
            ("view-bg-color", "#FFFFFF"),
            ("headerbar-bg-color", "#ECE9D8"),
            ("popover-bg-color", "#FFFFFF"),
            ("accent-bg-color", "#316AC5"),
            ("border-color", "#D0D0BF"),
            ("window-radius", "6px"),
        )
    ] == [True] * 7


def test_gtk_four_shims_the_same_colours_for_plain_gtk_programs():
    assert (
        "@define-color window_bg_color #ECE9D8;" in css("4.0"),
        "@define-color accent_bg_color #316AC5;" in css("4.0"),
    ) == (True, True)


def test_gtk_three_gets_no_libadwaita_block():
    assert ":root" not in css("3.0")


def test_index_theme_parses_and_names_the_theme():
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(COMMITTED / "index.theme")

    assert (parser["Desktop Entry"]["Name"], parser["X-GNOME-Metatheme"]["GtkTheme"]) == (
        "Chicago95Luna",
        "Chicago95Luna",
    )


def test_titlebar_block_is_a_vertical_gradient_from_the_palette_with_six_pixel_corners():
    block = subprocess.run(
        [sys.executable, str(GENERATOR), "--titlebar"], capture_output=True, text=True, check=True
    ).stdout
    active = rule_bodies(block, "headerbar.titlebar")[0]

    assert (
        "linear-gradient(to bottom, #0058EE 0%" in active,
        active.rstrip().count("#0043CF 100%") == 1,
        "border-radius: 6px 6px 0 0;" in active,
        'font-family: "Trebuchet MS"' in active,
        "font-weight: bold;" in active,
        "color: #FFFFFF;" in active,
        "text-shadow: 1px 1px 0 #0A246A;" in active,
    ) == (True,) * 7


def test_inactive_titlebar_uses_the_inactive_palette_column():
    block = subprocess.run(
        [sys.executable, str(GENERATOR), "--titlebar"], capture_output=True, text=True, check=True
    ).stdout

    assert "linear-gradient(to bottom, #688DE0 0%" in block.split("\nheaderbar.titlebar:backdrop")[1]


def titlebar_text():
    return subprocess.run(
        [sys.executable, str(GENERATOR), "--titlebar"], capture_output=True, text=True, check=True
    ).stdout


def titlebar_rules():
    block = titlebar_text()
    return re.findall(r"(?:^|\n)([^\n{]+) \{\n(.*?)\n\}", block, re.S)


def test_titlebar_block_paints_the_message_dialog_title_box_active_and_backdrop():
    selectors = {selector.strip() for line, _ in titlebar_rules() for selector in line.split(",")}

    assert {
        "messagedialog .titlebar",
        "messagedialog .titlebar .title",
        "messagedialog .titlebar:backdrop",
        "messagedialog .titlebar:backdrop .title",
    } <= selectors


def test_title_labels_get_the_caption_text_but_no_second_gradient_of_their_own():
    assert [
        ("background" in body, "color:" in body, "text-shadow: 1px 1px 0 #0A246A;" in body)
        for selectors, body in titlebar_rules()
        if selectors.strip().endswith(" .title")
    ] == [(False, True, True)] * 2


def test_title_labels_use_the_ten_point_caption_kwin_draws_luna_windows_with():
    assert [
        "font-size: 10pt;" in body for selectors, body in titlebar_rules() if selectors.strip().endswith(" .title")
    ] == [True] * 2


@pytest.mark.parametrize("version", ["3.0", "4.0"])
def test_message_dialog_buttons_stand_six_pixels_apart_inside_an_eleven_pixel_margin(version):
    text = css(version)

    assert (
        rule_bodies(text, "messagedialog .dialog-action-area > button:not(:first-child)"),
        rule_bodies(text, "messagedialog .dialog-action-box"),
    ) == (["  margin-left: 6px;"], ["  padding: 0 11px 11px 11px;"])


def frame_bands(body):
    bands = dict(re.findall(r"inset (-?\d+px 0|0 -\d+px) (#[0-9A-F]{6})", body))
    return {
        "left": [bands[f"{depth}px 0"] for depth in (1, 2, 3)],
        "right": [bands[f"-{depth}px 0"] for depth in (1, 2, 3)],
        "bottom": [bands[f"0 -{depth}px"] for depth in (1, 2, 3)],
        "depth": max(int(re.search(r"\d+", offset).group()) for offset in bands),
    }


def reference_frame(name):
    from reference import reference_path

    image = Image.open(reference_path(name)).convert("RGB")
    width, height = image.size
    colour = "#{:02X}{:02X}{:02X}".format
    return {
        "left": [colour(*image.getpixel((x, height // 2))) for x in (0, 1, 2)],
        "right": [colour(*image.getpixel((width - 1 - x, height // 2))) for x in (0, 1, 2)],
        "bottom": [colour(*image.getpixel((width // 2, height - 1 - y))) for y in (0, 1, 2)],
        "depth": 3,
    }


def within(colour, reference, tolerance=2):
    return all(abs(int(colour[i : i + 2], 16) - int(reference[i : i + 2], 16)) <= tolerance for i in (1, 3, 5))


@pytest.mark.parametrize("reference", ["xprun.png", "xpfont.png", "xpcolour.png"])
def test_message_dialog_frame_is_the_three_pixel_frame_of_xp_fixed_dialogs(reference):
    frame = frame_bands(rule_bodies(css("3.0"), "messagedialog .dialog-vbox")[0])
    expected = reference_frame(reference)

    assert (
        frame["depth"],
        [
            within(colour, want)
            for side in ("left", "right", "bottom")
            for colour, want in zip(frame[side], expected[side], strict=True)
        ],
    ) == (3, [True] * 9)


def test_inactive_message_dialog_frame_keeps_the_same_bands_of_the_inactive_window_frame():
    assert frame_bands(rule_bodies(css("3.0"), "messagedialog .dialog-vbox:backdrop")[0]) == {
        "left": ["#7480DC", "#758CDD", "#758CDC"],
        "right": ["#4F53BC", "#6D74CD", "#7587DD"],
        "bottom": ["#4F53BC", "#6D74CD", "#7586DC"],
        "depth": 3,
    }


def test_message_dialog_title_is_the_29_pixel_caption_of_xp_dialogs():
    assert "min-height: 29px;" in rule_bodies(css("3.0"), "messagedialog .titlebar")[0]


@pytest.mark.parametrize(
    ("state", "outer_left"), [("", "rgba(0, 5, 177, 0.78) 0px"), (":backdrop", "rgba(96, 100, 201, 1.0) 0px")]
)
def test_title_bar_darkens_towards_both_frame_edges_over_aurorae_corner_width(state, outer_left):
    body = rule_bodies(titlebar_text(), f"headerbar.titlebar{state}")[0]

    assert (
        f"linear-gradient(to right, {outer_left}" in body,
        "linear-gradient(to left, " in body,
        body.count("transparent 28px") == 2,
        body.index("to right") < body.index("to left") < body.index("to bottom"),
    ) == (True,) * 4


def test_title_side_shading_spans_the_aurorae_corner_width():
    aurorae = (REPO / "luna/aurorae/make_luna_aurorae.py").read_text()

    assert re.search(r"^CORNER_W, \w+, \w+ = (\d+),", aurorae, re.M).group(1) == str(generator.SIDE_SHADING_WIDTH)


def test_band_shadow_lists_the_deepest_band_first_because_gtk_paints_the_last_shadow_on_top():
    assert generator.band_shadow(None, None, ["#OUTER", "#INNER"], None) == "inset 2px 0 #INNER, inset 1px 0 #OUTER"


def test_message_dialog_body_keeps_its_content_off_the_frame():
    assert "padding: 0 3px 3px 3px;" in rule_bodies(css("3.0"), "messagedialog .dialog-vbox")[0]


PARSE_SCRIPT = """
import sys
try:
    import gi
    gi.require_version("Gtk", sys.argv[1])
    from gi.repository import Gtk
except (ImportError, ValueError):
    sys.exit(77)
errors = []
provider = Gtk.CssProvider()
def record(_provider, section, error):
    errors.append((error.message))
provider.connect("parsing-error", record)
provider.load_from_path(sys.argv[2])
print(errors)
"""


@pytest.mark.parametrize("version", ["3.0", "4.0"])
def test_gtk_parses_the_css_without_errors(version):
    result = subprocess.run(
        [sys.executable, "-c", PARSE_SCRIPT, version, str(COMMITTED / f"gtk-{version}" / "gtk.css")],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if result.returncode == 77:
        pytest.skip(f"GTK {version} is not available to PyGObject")

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "[]"


@pytest.mark.parametrize("version", ["3.0", "4.0"])
def test_all_gtk_control_assets_are_referenced_vectors(version):
    from xml.etree import ElementTree as ET

    assets = COMMITTED / f"gtk-{version}" / "assets"
    shipped = {p.name for p in assets.iterdir()}
    referenced = set(re.findall(r'url\("assets/([^"]+)"\)', css(version)))
    assert shipped == referenced
    for name in shipped:
        assert name.endswith(".svg")
        root = ET.parse(assets / name).getroot()
        assert root.get("viewBox") or root.get("width")
        assert all(node.tag.rsplit("}", 1)[-1] not in {"image", "feImage"} for node in root.iter())


def test_120dpi_gtk3_push_button_edges_use_native_vector_regions():
    import xml.etree.ElementTree as ET

    rules = (COMMITTED / "button-120dpi-gtk3.css").read_text()
    normal = rule_bodies(rules, "button.text-button:not(.flat):not(.combo):not(.titlebutton)")[0]
    assert "border-image-source: none;" in normal
    assert "background-size: 4px 4px, 4px 4px, 4px 4px, 4px 4px" in normal
    assert "calc(100% - 8px) 4px" in normal
    root = ET.parse(COMMITTED / "button-120dpi" / "normal-tl@2.svg").getroot()
    # The leading corner compensates the renderer's fractional sampling phase.
    assert (root.attrib["viewBox"], root.attrib["width"]) == ("0.2 0 5 5", "8")
    assert not root.findall(".//{http://www.w3.org/2000/svg}image")
    toggle = ET.parse(COMMITTED / "button-120dpi" / "pressed-tl-toggle@2.svg").getroot()
    assert toggle.attrib["viewBox"] == "0 0 5 5"
    assert "pressed-tl-toggle@2.svg" in rules


def test_120dpi_gtk4_push_button_is_nine_device_slices_ending_at_the_last_whole_pixel():
    import xml.etree.ElementTree as ET

    rules = (COMMITTED / "button-120dpi.css").read_text()
    normal = rule_bodies(rules, "button.text-button:not(.flat):not(.combo):not(.titlebutton)")[0]
    parts = ("tl", "tr", "bl", "br", "top", "bottom", "left", "right", "centre")
    assert [line for line in normal.splitlines() if "background-image" in line] == [
        "  background-image: " + ", ".join(f'url("button-120dpi/normal-{part}-device.svg")' for part in parts) + ";"
    ]
    assert "calc(100% - var(--device-overhang-x, 0px)) calc(100% - var(--device-overhang-y, 0px))" in normal
    assert (
        "calc(100% - 8px - var(--device-overhang-x, 0px)) calc(100% - 9.6px - var(--device-overhang-y, 0px));" in normal
    )
    corner = ET.parse(COMMITTED / "button-120dpi" / "normal-tl-device.svg").getroot()
    assert (corner.attrib["viewBox"], corner.attrib["width"], corner.attrib["height"]) == ("0 0 5 7", "10", "14")
    assert not corner.findall(".//{http://www.w3.org/2000/svg}image")
    assert sorted(path.name for path in (COMMITTED / "button-120dpi").glob("*.svg") if "@2" not in path.name) == sorted(
        f"{state}-{part}-device.svg"
        for state in ("normal", "default", "hover", "pressed", "disabled")
        for part in parts
    )


def test_120dpi_gtk4_fields_draw_one_device_pixel_frames_ending_at_the_last_whole_pixel():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    entry = rule_bodies(rules, "entry")[0]
    assert "  border: none;\n" in entry
    assert "  padding: 2px 3px 9px 2px;\n" in entry
    assert "linear-gradient(#7F9DB9, #7F9DB9), " * 4 + "linear-gradient(#ffffff, #ffffff);" in entry
    assert (
        "  background-size: calc(100% - 0px - var(--device-overhang-x, 0px)) 0.8px, "
        "calc(100% - 0px - var(--device-overhang-x, 0px)) 0.8px, "
        "0.8px calc(100% - 0px - var(--device-overhang-y, 0px)), "
        "0.8px calc(100% - 0px - var(--device-overhang-y, 0px)), "
        "calc(100% - 1.6px - var(--device-overhang-x, 0px)) calc(100% - 1.6px - var(--device-overhang-y, 0px));"
    ) in entry
    disabled = rule_bodies(rules, "entry.chicago95-read-only:not(:disabled), entry:disabled")[0]
    assert "linear-gradient(#ECE9D8, #ECE9D8);" in disabled
    assert rule_bodies(rules, "entry:disabled > text") == ["  color: #ACA899;"]


@pytest.mark.parametrize(
    ("state", "rim"), [("normal", "#245584"), ("hover", "#245584"), ("pressed", "#245584"), ("disabled", "#d3d1c4")]
)
def test_120dpi_radio_rim_is_a_soft_ring_that_fades_on_both_sides(state, rim):
    face = (COMMITTED / "radio-120dpi" / f"face-{state}.svg").read_text()
    assert "stroke=" not in face
    assert (
        '<radialGradient id="radioRim" gradientUnits="userSpaceOnUse" cx="8" cy="8" r="9">'
        f'<stop offset="0.7111" stop-color="{rim}" stop-opacity="0"/>'
        f'<stop offset="0.8222" stop-color="{rim}"/>'
        f'<stop offset="0.8278" stop-color="{rim}"/>'
        f'<stop offset="0.9222" stop-color="{rim}" stop-opacity="0"/></radialGradient>'
    ) in face
    assert face.endswith('<circle cx="8" cy="8" r="9" fill="url(#radioRim)"/></svg>\n')


def test_120dpi_radio_face_gradient_fills_a_disc_under_the_rim():
    face = (COMMITTED / "radio-120dpi" / "face-normal.svg").read_text()
    assert '<circle cx="8" cy="8" r="7.7" fill="url(#radioFaceNormal)"/>' in face
    assert "radioFace" not in (COMMITTED / "radio-120dpi" / "face-disabled.svg").read_text()


@pytest.mark.parametrize(
    ("state", "fill"),
    [("normal", 'url(#radioMark)" mask="url(#radioMarkEdge)'), ("disabled", '#c0bcb5" mask="url(#radioMarkEdge)')],
)
def test_120dpi_radio_mark_is_a_disc_with_a_feathered_edge(state, fill):
    mark = (COMMITTED / "radio-120dpi" / f"mark-{state}.svg").read_text()
    assert (
        '<radialGradient id="radioMarkFeather" gradientUnits="userSpaceOnUse" cx="8" cy="8" r="4.7">'
        '<stop offset="0.7234" stop-color="#fff"/><stop offset="1" stop-color="#000"/></radialGradient>'
        '<mask id="radioMarkEdge"><circle cx="8" cy="8" r="4.7" fill="url(#radioMarkFeather)"/></mask>'
    ) in mark
    assert f'<circle cx="8" cy="8" r="4.7" fill="{fill}"/></svg>' in mark


def test_120dpi_radio_mark_gloss_is_lit_from_the_upper_left():
    mark = (COMMITTED / "radio-120dpi" / "mark-normal.svg").read_text()
    assert (
        '<radialGradient id="radioMark" cx="0.27" cy="0.29" r="0.58"><stop offset="0" stop-color="#64e46a"/>'
        '<stop offset="0.5" stop-color="#4dcb46"/><stop offset="1" stop-color="#25a625"/></radialGradient>'
    ) in mark


def test_120dpi_gtk4_radio_art_starts_on_the_indicator_first_pixel():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    assert rule_bodies(rules, "checkbutton > radio") == ["  background-position: left top;"]


def gradient_offsets(svg, name):
    body = re.search(rf'<linearGradient id="{name}"[^>]*>(.*?)</linearGradient>', svg).group(1)
    return [float(offset) for offset in re.findall(r'offset="([^"]+)"', body)]


@pytest.mark.parametrize("state", ["normal", "default", "hover", "pressed"])
def test_120dpi_button_is_smooth_at_any_resolution(state):
    face = generator.kvantum.marks.button_120_svg(103, 30, state)
    offsets = gradient_offsets(face, "face")
    assert offsets == sorted(set(offsets)), "a repeated offset is a hard colour band"
    assert 'rx="3"' in face and 'rx="2"' in face
    assert "<path" not in face
    assert face.count("<rect") <= 6, "the outline and halo are whole rounded rectangles, not pixel runs"


def test_120dpi_gtk4_disabled_static_text_is_embossed_one_device_pixel():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    assert rule_bodies(rules, ":not(button):not(checkbutton):not(frame) > label:disabled") == [
        "  color: #ACA899;\n  text-shadow: 0.8px 0.8px #ffffff;"
    ]


def test_120dpi_gtk4_group_box_frame_runs_through_the_middle_of_its_blue_title():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    frame = rule_bodies(rules, "frame")[0]
    assert "  border: none;\n" in frame
    assert (
        "radial-gradient(circle at 100% 100%, transparent 2.2px, #D0D0BF 2.6px, #D0D0BF 3px, transparent 3.4px)"
        in frame
    )
    assert "3.2px 6.4px, 3.2px calc(100% - var(--device-overhang-y, 0px))" in frame
    assert "calc(100% - 6.4px - var(--device-overhang-x, 0px)) 0.8px" in frame
    assert rule_bodies(rules, "frame > label, frame > label:disabled") == [
        "  margin: 0 0 0 7px;\n  padding: 0;\n  background-color: #ECE9D8;\n"
        "  box-shadow: -1.6px 0 #ECE9D8, calc(1.6px - var(--device-overhang-x, 0px)) 0 #ECE9D8;\n"
        "  color: #0046D5;\n  text-shadow: none;"
    ]


def test_120dpi_gtk4_dropdown_holds_a_19_by_20_device_pixel_arrow_button_inside_a_one_pixel_frame():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    field = rule_bodies(rules, "dropdown > button.toggle")[0]
    assert "  border: none;\n" in field
    assert "  padding: 0 0 4px 3px;\n" in field
    assert "linear-gradient(#7F9DB9, #7F9DB9), " * 4 + "linear-gradient(#ffffff, #ffffff);" in field
    assert rule_bodies(rules, "dropdown > button.toggle > box > arrow") == [
        "  min-width: 17px;\n  margin: 0 0 -4px;\n  background-position: 0 1.6px;\n  background-size: 15.2px 16px;"
    ]
    assert rule_bodies(rules, "dropdown > button > box > stack > row") == ["  padding: 0;"]


def test_120dpi_gtk4_disabled_dropdown_keeps_a_white_compartment_around_its_arrow_button():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    field = rule_bodies(rules, "dropdown:disabled > button.toggle")[0]
    assert (
        "  background-image: linear-gradient(#ffffff, #ffffff), linear-gradient(#F7F7EF, #F7F7EF), "
        + "linear-gradient(#C9C7BA, #C9C7BA), " * 4
        + "linear-gradient(#F7F7EF, #F7F7EF), " * 4
        + "linear-gradient(#ECE9D8, #ECE9D8);"
    ) in field
    assert "  background-position: calc(100% - 0.8px - var(--device-overhang-x, 0px)) 0.8px, " in field
    assert (
        "  background-size: 16.8px calc(100% - 1.6px - var(--device-overhang-y, 0px)), "
        "0.8px calc(100% - 1.6px - var(--device-overhang-y, 0px)), "
    ) in field
    assert rule_bodies(rules, "dropdown > button > box > stack > row label:disabled") == ["  text-shadow: none;"]


def test_120dpi_gtk4_stacked_spin_box_holds_two_19_by_13_device_pixel_buttons():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    field = rule_bodies(rules, "box.chicago95-stacked-spin")[0]
    assert "linear-gradient(#7F9DB9, #7F9DB9), " * 4 + "linear-gradient(#ffffff, #ffffff);" in field
    assert rule_bodies(rules, "box.chicago95-stacked-spin > spinbutton:not(.vertical) > text") == [
        "  min-height: 13px;\n  padding: 2px 3px 9px 2px;"
    ]
    assert rule_bodies(rules, "box.chicago95-stacked-spin > box > button.up") == [
        '  background-image: url("assets/stepper-up.svg");\n  background-position: 0 1.6px;'
    ]
    assert rule_bodies(rules, "box.chicago95-stacked-spin > box > button.down") == [
        '  background-image: url("assets/stepper-down.svg");\n  background-position: 0 0;'
    ]
    assert (
        "  min-width: 17px;\n  min-height: 12px;\n"
        in rule_bodies(rules, "box.chicago95-stacked-spin > box > button")[0]
    )
    assert "  background-size: 15.2px 10.4px;" in rule_bodies(rules, "box.chicago95-stacked-spin > box > button")[0]


def test_120dpi_progress_chunk_is_a_smooth_ramp_at_any_resolution():
    offsets = gradient_offsets(generator.kvantum.marks.progress_120_tile_svg(), "chunk")
    assert offsets == [0, 0.35, 0.73, 1]


def test_120dpi_gtk4_progress_trough_is_layered_rings_with_round_corners_ending_at_the_last_whole_pixel():
    rules = (COMMITTED / "progress-120dpi-gtk4.css").read_text()
    trough = rule_bodies(rules, "progressbar > trough")[0]
    assert "  border: none;\n" in trough
    assert "  padding: 2px 0 2px 3px;\n" in trough
    assert trough.count("radial-gradient(circle at ") == 4
    assert "linear-gradient(#686868, #686868), " * 4 + "linear-gradient(#BEBEBE, #BEBEBE), " in trough
    assert "calc(100% - 0.8px - var(--device-overhang-x, 0px)) 0.8px" in trough
    assert rule_bodies(rules, "progressbar.horizontal > trough, progressbar.horizontal > trough > progress") == [
        "  min-height: 15px;"
    ]


def test_120dpi_gtk4_progress_chunks_are_gap_stripes_over_the_smooth_ramp_without_a_repeated_texture():
    rules = (COMMITTED / "progress-120dpi-gtk4.css").read_text()
    assert rule_bodies(rules, "progressbar.horizontal > trough > progress:not(.pulse)") == [
        "  background-image: repeating-linear-gradient(to right, transparent 0px, transparent 4.8px, "
        "#ffffff 4.8px, #ffffff 6.4px), "
        "linear-gradient(to bottom, #b6f0b9 0%, #28d32f 35%, #28d02f 73%, #95ea94 100%);\n"
        "  background-size: 100% 13.6px;\n  background-position: left 0.8px;\n  background-repeat: no-repeat;"
    ]


def test_120dpi_gtk4_vertical_progress_stacks_four_pixel_chunks_under_a_pale_band_from_the_bottom():
    rules = (COMMITTED / "progress-120dpi-gtk4.css").read_text()
    assert rule_bodies(rules, "progressbar.vertical > trough") == ["  padding: 0 2px 3px 2px;", "  min-width: 15px;"]
    assert rule_bodies(rules, "progressbar.vertical > trough > progress:not(.pulse)") == [
        "  background-image: repeating-linear-gradient(to top, transparent 0px, transparent 3.2px, "
        "#f7f3f7 3.2px, #f7f3f7 4.8px, #ffffff 4.8px, #ffffff 6.4px), "
        "linear-gradient(to right, #b6f0b9 0%, #28d32f 35%, #28d02f 73%, #95ea94 100%);\n"
        "  background-size: 13.6px calc(100% - var(--device-overhang-y, 0px));\n"
        "  background-position: 0.8px top;\n  background-repeat: no-repeat;"
    ]


def test_120dpi_gtk4_right_to_left_progress_mirrors_the_trough_and_runs_chunks_from_the_right():
    rules = (COMMITTED / "progress-120dpi-gtk4.css").read_text()
    assert rule_bodies(rules, "progressbar.horizontal:dir(rtl) > trough") == ["  padding: 2px 3px 2px 0;"]
    assert rule_bodies(rules, "progressbar.horizontal:dir(rtl) > trough > progress:not(.pulse)") == [
        "  background-image: repeating-linear-gradient(to left, transparent 0px, transparent 4.8px, "
        "#ffffff 4.8px, #ffffff 6.4px), "
        "linear-gradient(to bottom, #b6f0b9 0%, #28d32f 35%, #28d02f 73%, #95ea94 100%);\n"
        "  background-size: calc(100% - var(--device-overhang-x, 0px)) 13.6px;\n"
        "  background-position: left 0.8px;"
    ]


@pytest.mark.parametrize("sheet", ["controls-120dpi-gtk4.css", "progress-120dpi-gtk4.css"])
def test_120dpi_gtk4_round_corners_have_softened_edges(sheet):
    rings = re.findall(r"radial-gradient\(circle at [^,]+, ([^)]+)\)", (COMMITTED / sheet).read_text())
    assert len(rings) == 4
    for ring in rings:
        radii = [float(stop.rsplit(" ", 1)[1].removesuffix("px")) for stop in ring.split(", ")]
        assert radii == sorted(set(radii)), "two stops at one radius are a hard edge"


def test_120dpi_gtk4_progress_trough_corner_fades_from_frame_to_white():
    rules = (COMMITTED / "progress-120dpi-gtk4.css").read_text()
    assert "transparent 1.4px, #686868 1.8px, #686868 2.2px, #ffffff 2.6px)" in rules
