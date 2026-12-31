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


def test_120dpi_title_face_keeps_one_device_row_per_bitmap_row_and_stretches_after_the_tenth():
    face = generator.title_120_svg("title-active")
    stops = re.findall(r'<stop offset="([^"]+)" stop-color="([^"]+)"/>', face)
    assert face.startswith('<svg xmlns="http://www.w3.org/2000/svg" width="8" height="36">')
    assert stops[:2] == [("0.013889", "#0058EE"), ("0.041667", "#3F97FF")]
    assert stops[8:10] == [("0.26389", "#0054E3"), ("0.45833", "#0055E5")]
    assert stops[-1] == ("0.98611", "#0043CF")


def test_120dpi_gtk4_title_bar_paints_the_device_row_face_under_its_side_shading():
    css = generator.titlebar_block("title-active", "title-inactive", generator.INACTIVE_CAPTION, dpi=120)
    assert re.findall(r'url\("\.\./caption/(title-[a-z]+\.svg)"\);\n  background-color: transparent;', css) == [
        "title-active.svg",
        "title-inactive.svg",
    ]
    assert css.count("  background-size: auto, auto, 100% 28.8px;\n  background-repeat: no-repeat;\n") == 2


def test_120dpi_gtk4_title_side_shading_is_measured_in_device_pixels_as_xp_does_not_scale_the_bitmap_ends():
    css = generator.titlebar_block("title-active", "title-inactive", generator.INACTIVE_CAPTION, dpi=120)
    assert "linear-gradient(to right, rgba(0, 5, 177, 0.78) 0px, rgba(0, 74, 218, 0.7) 2.4px, " in css
    assert "rgba(22, 135, 250, 0.12) 22.4px, transparent 22.4px)" in css


def test_120dpi_gtk4_title_bar_reaches_over_the_frame_sides_and_ends_at_the_frame_overhang():
    css = generator.window_frame_css(False, 120)
    restored = generator.restored_csd(False)
    assert rule_bodies(css, f"{restored} headerbar.titlebar") == [
        "  padding: 1px 5px 2px 4px;\n  margin: 0 -3px;\n"
        "  transform: translateX(calc(0.2px - var(--frame-overhang-x, 0.4px)));"
    ]


def test_120dpi_gtk4_caption_row_keeps_its_place_in_the_window_while_the_title_bar_steps_back():
    css = generator.window_frame_css(False, 120)
    restored = generator.restored_csd(False)
    assert rule_bodies(css, f"{restored} headerbar windowcontrols") == ["  transform: translate(0.2px, 1.6px);"]
    assert rule_bodies(css, f"{restored} headerbar.titlebar box.start") == [
        "  transform: translate(calc(1.4px + var(--frame-overhang-x, 0.4px)), 1.6px);"
    ]


FRAME_OVERHANG = ("var(--frame-overhang-x, 0.4px)", "var(--frame-overhang-y, 0px)")


def layer_values(body, name):
    """The layers of a background property, whose overhang fallbacks hold commas of their own."""
    return re.split(r", (?![0-9.]+px\))", re.search(rf"background-{name}: ([^;]+);", body).group(1))


def test_120dpi_gtk4_frame_is_device_pixel_layers_that_end_at_the_frame_overhang_of_0_4px_across_and_none_down():
    across, down = FRAME_OVERHANG
    body = rule_bodies(generator.window_frame_css(False, 120), generator.restored_csd(False))[0]
    positions = layer_values(body, "position")
    sizes = layer_values(body, "size")
    assert "  padding: 0 3.2px 3px;\n" in body
    assert "  box-shadow: none;\n  background-color: transparent;" in body
    assert "  background-repeat: no-repeat;" in body
    assert positions[:6] == [
        f"calc(100% - 0px - {across}) 0",
        "0px 0",
        f"0 calc(100% - 0px - {down})",
        f"calc(100% - 0.8px - {across}) 0",
        "0.8px 0",
        f"0 calc(100% - 0.8px - {down})",
    ]
    assert sizes[:3] == [f"0.8px calc(100% - 0px - {down})"] * 2 + [f"calc(100% - 0px - {across}) 0.8px"]
    assert len(positions) == len(sizes) == 16


def test_120dpi_gtk4_frame_face_keeps_clear_of_the_top_corners_which_are_eight_device_pixel_patches():
    across, down = FRAME_OVERHANG
    body = rule_bodies(generator.window_frame_css(False, 120), generator.restored_csd(False))[0]
    assert list(zip(layer_values(body, "position")[12:], layer_values(body, "size")[12:], strict=True)) == [
        ("0 0", "6.4px 6.4px"),
        (f"calc(100% - 0px - {across}) 0", "6.4px 6.4px"),
        ("6.4px 0", f"calc(100% - 12.8px - {across}) calc(100% - 0px - {down})"),
        ("0 6.4px", f"calc(100% - 0px - {across}) calc(100% - 6.4px - {down})"),
    ]


@pytest.mark.parametrize(
    ("state", "far", "near", "face"),
    [
        ("", ["#00138C", "#001EA0", "#003DDD", "#0048F1"], ["#0019CF", "#0831D9", "#166AEE", "#0855DD"], "#ECE9D8"),
        (
            ":backdrop",
            ["#4F53BC", "#6D74CD", "#7587DD", "#7586DC"],
            ["#5B68CD", "#7480DC", "#758CDD", "#758CDC"],
            "#ECE9D8",
        ),
    ],
)
def test_120dpi_gtk4_frame_layers_run_from_the_outer_band_in_over_corners_in_the_inner_bands_colours(
    state, far, near, face
):
    body = rule_bodies(generator.window_frame_css(False, 120), generator.restored_csd(False) + state)[0]
    assert "  box-shadow: none;\n" in body
    colours = re.findall(
        r"linear-gradient\((#[0-9A-F]{6}), \1\)", re.search(r"background-image: ([^;]+);", body).group(1)
    )
    assert colours == [colour for band in zip(far, near, far, strict=True) for colour in band] + [
        near[-1],
        far[-1],
        face,
        face,
    ]


def test_120dpi_gtk3_frame_keeps_its_inset_bands():
    css = generator.window_frame_css(True, 120)

    assert css.count("box-shadow: inset 0 -") == 2
    assert "frame-overhang" not in css.split("headerbar")[0]


@pytest.mark.parametrize(("gtk3", "padding"), [(True, "0 2px 0 3px"), (False, "0 3px")])
def test_96dpi_maximized_title_bar_is_26_rows_without_padding_above_or_below_the_buttons(gtk3, padding):
    body = rule_bodies(generator.window_frame_css(gtk3, 96), "window.maximized headerbar.titlebar")[0]

    assert f"padding: {padding};" in body
    assert "min-height: 26px;" in body


@pytest.mark.parametrize(("gtk3", "copies"), [(True, 2), (False, 1)])
def test_96dpi_frame_is_windows_eight_pictures_and_gtk3_lays_each_strip_twice(gtk3, copies):
    css = generator.window_frame_css(gtk3, 96)

    assert "inset" not in css
    for state in ("active", "inactive"):
        corners = [css.count(f"frame-{state}-{piece}.png") for piece in ("topleft", "topright", "bottomleft")]
        strips = [css.count(f"frame-{state}-{piece}.png") for piece in ("top", "left", "right", "bottom")]
        assert (corners, strips) == ([1] * 3, [copies] * 4)


def test_120dpi_gtk3_frame_sides_are_four_logical_pixels_across_and_down_with_one_clear_outside_the_bands():
    decoration = generator.window_frame_css(True, 120).split("}")[0]
    assert "padding: 0 3px 3px;" in decoration
    assert "border-width: 0 1px 1px;" in decoration
    assert "border: 0 solid transparent;" in decoration
    assert "background-clip: padding-box;" in decoration
    assert "border-radius: 7px 7px 0 0 / 6px 6px 0 0;" in decoration
    assert "border-width" not in generator.window_frame_css(True, 96)


@pytest.mark.parametrize(("gtk3", "depths"), [(True, (3, 3, 3))])
def test_120dpi_window_frame_bands_fit_inside_the_allocated_padding(gtk3, depths):
    side_bands, bottom_bands, bottom_padding = depths
    css = generator.window_frame_css(gtk3, 120)
    side, bottom = map(float, re.search(r"padding: 0 ([0-9.]+)px ([0-9.]+)px;", css).groups())

    assert (side, bottom) == (side_bands, bottom_padding)
    for shadow in re.findall(r"box-shadow: ([^;]+);", css):
        bands = re.findall(r"inset (?:-?([0-9.]+)px 0|0 -?([0-9.]+)px) #", shadow)
        assert max(float(horizontal) for horizontal, _ in bands if horizontal) == side_bands
        assert max(float(vertical) for _, vertical in bands if vertical) == bottom_bands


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
            .replace(generator.view_backend_rules(version), "")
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


def test_titlebar_block_is_a_vertical_gradient_from_the_palette_with_eight_pixel_corners():
    block = subprocess.run(
        [sys.executable, str(GENERATOR), "--titlebar"], capture_output=True, text=True, check=True
    ).stdout
    active = rule_bodies(block, "headerbar.titlebar")[0]

    assert (
        "linear-gradient(to bottom, #0058EE 0.5px" in active,
        active.rstrip().count("#0043CF 29.5px") == 1,
        "border-radius: 8px 8px 0 0;" in active,
        'font-family: "Chicago95 Windows XP Caption 96 DPI", "Trebuchet MS"' in active,
        "font-weight: bold;" in active,
        "color: #FFFFFF;" in active,
        "text-shadow: 1px 1px 0 #0A1883;" in active,
    ) == (True,) * 7


def test_inactive_titlebar_uses_the_inactive_palette_column():
    block = subprocess.run(
        [sys.executable, str(GENERATOR), "--titlebar"], capture_output=True, text=True, check=True
    ).stdout

    assert "linear-gradient(to bottom, #688DE0 0.5px" in block.split("\nheaderbar.titlebar:backdrop")[1]


def titlebar_text():
    return subprocess.run(
        [sys.executable, str(GENERATOR), "--titlebar"], capture_output=True, text=True, check=True
    ).stdout


def titlebar_rules():
    block = titlebar_text()
    return re.findall(r"(?:^|\n)([^\n{]+) \{\n(.*?)\n\}", block, re.S)


def caption_text_rules():
    return [
        body
        for selectors, body in titlebar_rules()
        if selectors.startswith("headerbar.titlebar") and selectors.strip().endswith(" .title")
    ]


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
        ("background" in body, "color:" in body, "text-shadow: 1px 1px 0 #0A1883;" in body)
        for body in caption_text_rules()
    ] == [(False, True, True), (False, True, False)]


def test_title_labels_use_the_13_pixel_caption_kwin_draws_luna_windows_with():
    assert ["font-size: 9.75pt;" in body for body in caption_text_rules()] == [True] * 2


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


@pytest.mark.parametrize("reference", ["xprun.png"])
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

    assert re.search(r"^CORNER_W, .* = (\d+),", aurorae, re.M).group(1) == str(generator.SIDE_SHADING_WIDTH)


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
    sheets = css(version) + ((COMMITTED / "controls-120dpi-gtk4.css").read_text() if version == "4.0" else "")
    referenced = set(re.findall(r'url\("assets/([^"]+)"\)', sheets))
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


def test_120dpi_gtk4_files_location_entry_pads_2px_below_its_text_like_the_address_field():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    assert rule_bodies(rules, ".nautilus-window headerbar entry") == ["  padding: 2px 3px 2px 2px;"]


@pytest.mark.parametrize(
    ("state", "rim"), [("normal", "#245584"), ("hover", "#245584"), ("pressed", "#245584"), ("disabled", "#d3d1c4")]
)
def test_120dpi_radio_rim_is_a_soft_ring_that_fades_on_both_sides(state, rim):
    face = (COMMITTED / "radio-120dpi" / f"face-{state}.svg").read_text()
    assert "stroke=" not in face
    assert (
        '<radialGradient id="radioRim" gradientUnits="userSpaceOnUse" cx="8" cy="8" r="9">'
        f'<stop offset="0.7111" stop-color="{rim}" stop-opacity="0"/>'
        f'<stop offset="0.8222" stop-color="{rim}" stop-opacity="1"/>'
        f'<stop offset="0.8278" stop-color="{rim}" stop-opacity="1"/>'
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


@pytest.mark.parametrize(
    ("orientation", "extent", "sizes", "positions"),
    [
        (
            "horizontal",
            "min-height: 19px",
            "16.8px 18.4px, 16.8px 18.4px, calc(100% - var(--device-overhang-x, 0px)) 18.4px",
            "left top, calc(100% - var(--device-overhang-x, 0px)) top, left top",
        ),
        (
            "vertical",
            "min-width: 19px",
            "18.4px 16.8px, 18.4px 16.8px, 18.4px calc(100% - var(--device-overhang-y, 0px))",
            "left top, left calc(100% - var(--device-overhang-y, 0px)), left top",
        ),
    ],
)
def test_120dpi_gtk4_scrollbar_art_is_anchored_to_whole_device_pixels(orientation, extent, sizes, positions):
    rules = (COMMITTED / "scrollbar-120dpi.css").read_text()
    for trough in rule_bodies(rules, f"scrollbar.{orientation} trough") + rule_bodies(
        rules, f"scrollbar.{orientation}:disabled trough"
    ):
        assert f"  background-size: {sizes};\n  background-position: {positions};\n" in trough
        assert f"  {extent};" in trough
        assert "  background-repeat: no-repeat;" in trough
    slider = rule_bodies(rules, f"scrollbar.{orientation} slider:not(:disabled):not(:hover):not(:active)")[0]
    assert f"  {extent};" in slider
    assert sizes.rsplit(", ", 1)[1] + ";" in slider


def test_120dpi_scroll_stepper_is_a_closed_white_outline_over_one_offset_shadow_in_both_orientations():
    marks = generator.kvantum.marks
    across = marks.scrollbar_120_stepper_svg(True, False, "normal", include_arrow=False)
    down = marks.scrollbar_120_stepper_svg(False, False, "normal", include_arrow=False)
    assert 'width="21" height="23" viewBox="0 0 21 23"' in across
    assert 'width="23" height="21" viewBox="0 0 23 21"' in down
    assert (
        '<g transform="translate(0 1)"><rect x="1" y="1" width="20" height="21" rx="2" fill="url(#shadow)"/>'
        '<rect width="20" height="21" rx="2" fill="white"/>'
    ) in across
    assert (
        '<g transform="translate(1 0)"><rect x="1" y="1" width="21" height="20" rx="2" fill="url(#shadow)"/>'
        '<rect width="21" height="20" rx="2" fill="white"/>'
    ) in down
    assert '<stop offset="0" stop-color="#9cb6d6"/><stop offset="1" stop-color="#7b9ed6"/>' in across
    assert "stop-opacity" not in across


def test_120dpi_horizontal_scroll_thumb_is_the_vertical_one_transposed():
    marks = generator.kvantum.marks
    down = marks.scrollbar_120_thumb_svg(18, False, "normal")
    across = marks.scrollbar_120_thumb_svg(18, True, "normal")
    assert 'width="23" height="18" viewBox="0 0 23 18"' in down
    assert 'width="18" height="23" viewBox="0 0 18 23"' in across
    assert down.split("<g ")[1].split(">", 1)[1] == across.split("<g ")[1].split(">", 1)[1]
    assert '<g transform="translate(1 0)">' in down
    assert '<g transform="matrix(0 1 1 0 0 1)">' in across


def test_120dpi_scroll_grip_is_four_light_ridges_each_with_a_dark_one_down_and_right():
    marks = generator.kvantum.marks
    assert marks.scrollbar_120_ridges(7, 5) == (
        '<path d="M7 5h6v7h-6v-1h1v-1h-1v-1h1v-1h-1v-1h1v-1h-1z" fill="#eef4fe"/>'
        '<path d="M8 6.5h6M8 8.5h6M8 10.5h6M8 12.5h6" stroke="#8cb1fe"/>'
    )
    assert 'width="7" height="8" viewBox="0 0 7 8"' in marks.scrollbar_120_grip_svg(False)
    assert 'width="8" height="7" viewBox="0 0 8 7"' in marks.scrollbar_120_grip_svg(True)


@pytest.mark.parametrize("state", ["normal", "hover", "pressed", "disabled"])
def test_120dpi_scroll_tile_gradients_are_smooth_at_any_resolution(state):
    marks = generator.kvantum.marks
    for art in (marks.scrollbar_120_stepper_svg(True, True, state), marks.scrollbar_120_thumb_svg(28, True, state)):
        for body in re.findall(r"<linearGradient[^>]*>(.*?)</linearGradient>", art):
            offsets = [float(offset) for offset in re.findall(r'offset="([^"]+)"', body)]
            assert offsets == sorted(set(offsets)), "two stops at one offset are a hard edge"


@pytest.mark.parametrize(
    ("orientation", "size", "position"),
    [
        ("horizontal", "6.4px 5.6px", "calc(50% - var(--device-overhang-x, 0px) / 2) 6.4px, left top"),
        ("vertical", "5.6px 6.4px", "6.4px calc(50% - var(--device-overhang-y, 0px) / 2), left top"),
    ],
)
def test_120dpi_gtk4_scroll_grip_sits_on_whole_device_pixels(orientation, size, position):
    rules = (COMMITTED / "scrollbar-120dpi.css").read_text()
    slider = rule_bodies(rules, f"scrollbar.{orientation} slider:not(:disabled):not(:hover):not(:active)")[0]
    assert f"  background-size: {size}, " in slider
    assert f"  background-position: {position};" in slider


def test_120dpi_slider_thumb_is_one_pointed_outline_around_its_body_without_pixel_stripes():
    thumb = generator.slider.thumb_svg(True, "normal", size=generator.slider.THUMB_120_SIZE)
    assert 'width="13" height="26" viewBox="0 0 13 26"' in thumb
    assert '<path d="M1.5 0H11.5Q13 0 13 1.5V20L6.5 26.5L0 20V1.5Q0 0 1.5 0Z" fill="url(#edge)"/>' in thumb
    assert '<path d="M1 17.5L6.5 23L12 17.5V19L6.5 24.5L1 19Z" fill="url(#tip)"/>' in thumb
    assert "crispEdges" not in thumb
    assert thumb.count("<path") == 3, "the outline, the body and the accent along the point"


def test_120dpi_vertical_slider_thumb_is_the_horizontal_one_transposed():
    across = generator.slider.thumb_svg(True, "disabled", size=generator.slider.THUMB_120_SIZE)
    down = generator.slider.thumb_svg(False, "disabled", size=generator.slider.THUMB_120_SIZE)
    assert 'width="26" height="13" viewBox="0 0 26 13"' in down
    assert down.split("</defs>")[1] == '<g transform="matrix(0 1 1 0 0 0)">' + across.split("</defs>")[1].replace(
        "</svg>", "</g></svg>"
    )
    assert 'stop-color="#bfbcad"' in across


@pytest.mark.parametrize(
    ("orientation", "padding", "trough", "slider"),
    [
        (
            "horizontal",
            "0 9px",
            "  margin: 0 -1px 3px;\n"
            "  background-image: linear-gradient(#9d9c99, #9d9c99), linear-gradient(to bottom, #f2f1e9, #f0ede0), "
            "linear-gradient(#ffffff, #ffffff);\n"
            "  background-size: calc(100% - var(--device-overhang-x, 0px)) 0.8px, "
            "calc(100% - var(--device-overhang-x, 0px)) 1.6px, calc(100% - var(--device-overhang-x, 0px)) 0.8px;\n"
            "  background-position: 0 0.8px, 0 1.6px, 0 3.2px;\n  background-repeat: no-repeat;",
            "  min-width: 11px;\n  min-height: 22px;\n  margin: -8px 0 -10px;\n"
            '  background-image: url("slider-120dpi/horizontal-normal.svg");\n'
            "  background-size: 10.4px 20.8px;\n  background-position: left 0.8px;",
        ),
        (
            "vertical",
            "9px 0",
            "  margin: -1px 5px -1px 0;\n"
            "  background-image: linear-gradient(#989794, #989794), linear-gradient(to right, #ecebe4, #f3f2ea), "
            "linear-gradient(#fefefe, #fefefe);\n"
            "  background-size: 0.8px calc(100% - var(--device-overhang-y, 0px)), "
            "1.6px calc(100% - var(--device-overhang-y, 0px)), 0.8px calc(100% - var(--device-overhang-y, 0px));\n"
            "  background-position: 0.8px 0, 1.6px 0, 3.2px 0;\n  background-repeat: no-repeat;",
            "  min-width: 22px;\n  min-height: 11px;\n  margin: 0 -10px 0 -8px;\n"
            '  background-image: url("slider-120dpi/vertical-normal.svg");\n'
            "  background-size: 20.8px 10.4px;\n  background-position: 0.8px top;",
        ),
    ],
)
def test_120dpi_gtk4_scale_draws_its_groove_and_pointed_thumb_one_device_pixel_into_whole_pixel_nodes(
    orientation, padding, trough, slider
):
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    assert rule_bodies(rules, f"scale.{orientation}") == [f"  padding: {padding};"]
    assert rule_bodies(rules, f"scale.{orientation} > trough") == [trough]
    plain, marked = f"scale.{orientation} > trough > slider", f"scale.{orientation}.marks-after:not(.marks-before)"
    assert rule_bodies(rules, f"{plain}, {marked} > trough > slider") == [slider]
    assert (COMMITTED / "slider-120dpi" / f"{orientation}-hover.svg").exists()


def test_120dpi_gtk4_list_is_a_field_box_whose_selected_row_fills_sixteen_device_rows():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    (box,) = rule_bodies(rules, "list")
    assert box.startswith("  padding: 2px 1px 2px 2px;\n  border: none;")
    assert "linear-gradient(#7F9DB9, #7F9DB9)" in box and "linear-gradient(#ffffff, #ffffff)" in box
    assert rule_bodies(rules, "list > row") == [
        "  min-height: 13px;\n  padding: 0 0 0 1px;\n  border: none;\n  box-shadow: none;\n  outline: none;"
    ]
    assert rule_bodies(rules, "list > row:selected") == [
        "  background-color: transparent;\n"
        "  background-image: linear-gradient(#316AC5, #316AC5);\n"
        "  background-size: calc(100% - var(--device-overhang-x, 0px)) calc(100% - var(--device-overhang-y, 0px));\n"
        "  background-repeat: no-repeat;"
    ]


@pytest.mark.parametrize(("state", "face"), [("", "#ffffff"), (":disabled", "#ECE9D8")])
def test_120dpi_gtk4_text_view_is_a_field_box_two_pixels_around_its_text(state, face):
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    (box,) = rule_bodies(rules, f"textview.view{state}")
    assert ("  padding: 2px;\n  border: none;\n  box-shadow: none;" in box) == (state == "")
    assert "linear-gradient(#7F9DB9, #7F9DB9)" in box and f"linear-gradient({face}, {face})" in box
    assert rule_bodies(rules, "textview > text") == ["  background-color: transparent;"]


def test_120dpi_gtk4_status_bar_shades_its_top_four_and_bottom_nine_device_rows_under_a_left_highlight():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    glow = (
        "linear-gradient(to right, rgba(238, 240, 234, 0.3), rgba(238, 240, 234, 0.16) 4px, "
        "rgba(238, 240, 234, 0.14) 20px, rgba(238, 240, 234, 0) 32px)"
    )
    assert rule_bodies(rules, ".statusbar, statusbar > box, statusbar > frame") == [
        "  background-image: linear-gradient(to right, #eef0ea, rgba(238, 240, 234, 0.44) 23.2px, "
        f"rgba(238, 240, 234, 0) 32.8px), {glow}, {glow}, "
        "linear-gradient(to left, rgba(236, 233, 176, 0.12), rgba(236, 233, 176, 0.12) 8.8px, "
        "rgba(236, 233, 176, 0) 10.4px), "
        "linear-gradient(to bottom, #84786b 0px, #a9ada2 0.8px, #c8ccbf 1.6px, "
        "#e5e0cb 2.4px, #ECE9D8 3.2px), linear-gradient(to bottom, #eeead6 0px, #edebd6 0.8px, #ecead6 1.6px, "
        "#eae7d5 2.4px, #e7e6d3 3.2px, #e4e4ce 4px, #e0ddc8 4.8px, #ddd5c5 5.6px, #dad8c7 6.4px, #d7e1ca 7.2px);\n"
        "  background-size: 32.8px calc(100% - 8px - var(--device-overhang-y, 0px)), 32px 3.2px, 32px 4.8px, "
        "10.4px calc(100% - 8px - var(--device-overhang-y, 0px)), 100% 3.2px, 100% 7.2px;\n"
        "  background-position: left 3.2px, left top, left calc(100% - var(--device-overhang-y, 0px)), "
        "calc(100% - var(--device-overhang-x, 0px)) 3.2px, left top, "
        "left calc(100% - var(--device-overhang-y, 0px));\n"
        "  background-repeat: no-repeat;"
    ]


def test_120dpi_gtk4_status_pane_ends_in_a_separator_between_the_shaded_rows():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    assert rule_bodies(rules, ".statusbar > .status-pane:last-child, .statusbar > .status-pane:not(:last-child)") == [
        "  background-image: linear-gradient(#ffffff, #ffffff), linear-gradient(#CAC6B2, #CAC6B2);\n"
        "  background-size: 0.8px calc(100% - 4.8px - var(--device-overhang-y, 0px));\n"
        "  background-position: calc(100% - var(--device-overhang-x, 0px)) 3.2px, "
        "calc(100% - 0.8px - var(--device-overhang-x, 0px)) 3.2px;\n"
        "  background-repeat: no-repeat;"
    ]


def test_120dpi_gtk4_menu_bar_item_draws_the_fourteen_pixel_menu_strike_six_pixels_from_its_sides():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    assert rule_bodies(rules, "menubar > item") == ["  padding: 0 6px;"]
    assert rule_bodies(rules, "menubar > item > label") == [
        '  font-family: "Chicago95 Windows XP Menu 120 DPI", Tahoma, "Wine Tahoma", "DejaVu Sans Condensed", '
        "sans-serif;\n  font-size: 8.25pt;"
    ]


def test_120dpi_gtk4_toolbar_button_is_its_caption_plus_ten_device_pixels_and_at_least_thirty_eight():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    assert rule_bodies(rules, ".toolbar > button.text-below") == ["  min-width: 23px;\n  padding: 0 3px;"]
    assert rule_bodies(rules, ".toolbar > button.text-below > box > label") == ["  margin-top: 2px;"]


def test_120dpi_gtk4_selected_tab_grows_two_pixels_over_the_tab_before_it_and_keeps_its_caption_in_place():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    tab = "notebook > header.top > tabs > tab"
    (plain,) = rule_bodies(rules, tab)
    (selected,) = rule_bodies(rules, f"{tab}:checked")
    (following,) = rule_bodies(rules, f"{tab}:checked + tab")
    assert plain.startswith("  min-height: 20px;\n  margin: 0 -1px 0 0;\n  padding: 0 6px 0 4px;\n")
    assert selected.startswith("  min-height: 20px;\n  margin: 0 -1px 0 -2px;\n  padding: 0 7px 0 6px;\n")
    assert following.startswith("  min-height: 20px;\n  margin: 0;\n  padding: 0 5px 0 3px;\n")
    assert rule_bodies(rules, f"{tab}:first-child") == ["  margin-left: 2px;"]
    assert rule_bodies(rules, f"{tab}:first-child:checked") == ["  margin-left: 0;"]
    assert rule_bodies(rules, f"{tab}:checked label") == ["  padding: 0 0 2px;"]
    for body in (rule_bodies(rules, "notebook > header.top")[0], plain, selected, following):
        assert "  background-repeat: no-repeat;" in body


def test_120dpi_gtk4_tab_page_draws_its_frame_bevel_and_two_pixel_shadow_as_device_layers():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    (page,) = rule_bodies(rules, "notebook > header.top + stack")
    assert page.startswith("  padding: 0 1px 1px;\n  border: none;\n")
    assert "linear-gradient(to bottom, #ffffff, #fefcfd 6.25%, #f9faf8 27.1%," in page
    assert "  background-repeat: no-repeat;" in page


def test_120dpi_gtk4_tree_rows_are_fourteen_pixels_with_a_fifteen_pixel_indent_inside_a_field_box():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    (view,) = rule_bodies(rules, "listview.view")
    (row,) = rule_bodies(rules, "listview.view > row")
    assert view.startswith("  padding: 2px 1px 1px;\n")
    assert row.startswith("  min-height: 14px;\n  padding: 0;\n")
    assert rule_bodies(rules, "treeexpander > indent") == ["  min-width: 15px;\n  -gtk-icon-size: 14px;"]


def test_120dpi_gtk4_tree_branch_box_is_a_drawn_ring_with_a_minus_that_gains_a_plus_bar_when_collapsed():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    (collapsed,) = rule_bodies(rules, "treeexpander > expander")
    (expanded,) = rule_bodies(rules, "treeexpander > expander:checked")
    bar = "linear-gradient(#000000, #000000)"
    assert "  -gtk-icon-source: none;\n" in collapsed
    assert (collapsed.count(bar), expanded.count(bar)) == (2, 1)
    assert "linear-gradient(165deg, #ffffff 20%, #f7f7f7 45%, #c6baa5)" in expanded
    assert expanded.count("radial-gradient(circle at ") == 4


def test_120dpi_gtk4_tree_selection_is_the_label_alone_in_face_colour_until_the_view_has_the_focus():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    (label,) = rule_bodies(rules, "treeexpander > label")
    assert rule_bodies(rules, "listview.view > row > treeexpander") == [
        "  background-color: #ffffff;\n  color: #000000;"
    ]
    assert label.startswith("  margin: 0 0 0 -3px;\n  padding: 0 2px 0 8px;\n  --tree-selection: transparent;\n")
    assert "linear-gradient(var(--tree-selection), var(--tree-selection))" in label
    assert rule_bodies(rules, "row:selected > treeexpander > label") == ["  --tree-selection: #ECE9D8;"]
    assert rule_bodies(rules, "listview:focus-within > row:selected > treeexpander > label") == [
        "  color: #ffffff;\n  --tree-selection: #316AC5;"
    ]


def test_120dpi_gtk4_tree_leaf_hangs_from_a_dotted_elbow_that_ends_in_its_label():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    dots = "(to {}, #ACA899 0, #ACA899 0.8px, transparent 0.8px, transparent 1.6px)"
    (elbow,) = rule_bodies(rules, "treeexpander > indent:nth-last-child(2)")
    (label,) = rule_bodies(rules, "treeexpander > indent + label")
    assert "repeating-linear-gradient" + dots.format("bottom") in elbow
    assert "repeating-linear-gradient" + dots.format("right") in elbow
    assert "repeating-linear-gradient" + dots.format("right") in label


def test_120dpi_gtk4_table_paints_a_white_ring_and_the_header_band_across_its_whole_width():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    (view,) = rule_bodies(rules, "columnview.view")
    assert view.startswith("  padding: 2px;\n  border: none;\n")
    assert "linear-gradient(to bottom, #ECE9D8 0px, #D8D3C2 0.8px, #D4D1C2 1.6px, #C2BDAE 2.4px)" in view
    assert rule_bodies(rules, "columnview > listview.view") == ["  padding: 0;\n  background: none;"]
    assert rule_bodies(rules, "columnview > listview.view > row") == ["  min-height: 13px;"]
    assert rule_bodies(rules, "columnview > listview.view > row > cell") == ["  padding: 0 4px;"]


def test_120dpi_gtk4_table_header_button_is_flat_and_ends_in_a_dark_and_a_white_device_column():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    (button,) = rule_bodies(rules, "columnview > header > button")
    (hot,) = rule_bodies(rules, "columnview > header > button:hover")
    assert button.startswith("  min-height: 19px;\n  padding: 0 7px;\n  border: none;\n  box-shadow: none;\n")
    assert "  background-image: linear-gradient(#C7C5B2, #C7C5B2), linear-gradient(#ffffff, #ffffff);\n" in button
    assert "  background-size: 0.8px 13.6px, 0.8px 13.6px;\n" in button
    assert "linear-gradient(to bottom, #F9A900 0px, #F9B93E 0.8px, #F9C654 1.6px, #E3911F 2.4px)" in hot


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
        "  min-width: 17px;\n  margin: 0 0 -4px;\n"
        '  background-image: url("assets/combo-rest.svg");\n'
        "  background-position: 0 1.6px;\n  background-size: 15.2px 16px;"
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
        '  background-image: url("assets/spin-up.svg");\n  background-position: 0 1.6px;'
    ]
    assert rule_bodies(rules, "box.chicago95-stacked-spin > box > button.down") == [
        '  background-image: url("assets/spin-down.svg");\n  background-position: 0 0;'
    ]
    assert rule_bodies(rules, "box.chicago95-stacked-spin > box > button.down:disabled") == [
        '  background-image: url("assets/spin-down-disabled.svg");'
    ]
    assert (
        "  min-width: 17px;\n  min-height: 12px;\n"
        in rule_bodies(rules, "box.chicago95-stacked-spin > box > button")[0]
    )
    assert "  background-size: 15.2px 10.4px;" in rule_bodies(rules, "box.chicago95-stacked-spin > box > button")[0]


@pytest.mark.parametrize(("state", "ink"), [("normal", "#4D6185"), ("disabled", "#CAC9C2")])
def test_120dpi_spin_plate_is_a_closed_outline_and_face_under_a_chevron_and_the_lower_half_is_turned_over(state, ink):
    upper, lower = (generator.spin_120_svg(direction, state) for direction in ("up", "down"))
    turned = ' transform="translate(0 14) scale(1 -1)"'
    assert upper.startswith('<svg xmlns="http://www.w3.org/2000/svg" width="19" height="13">')
    assert f'<path d="M9.5 5L13.5 9H10L9.5 8L9 9H5.5Z" fill="{ink}"/>' in upper
    assert f'<path{turned} d="M9.5 5L13.5 9H10L9.5 8L9 9H5.5Z" fill="{ink}"/>' in lower
    assert (upper.count("<path"), re.findall(r' d="[^"]+"', upper)[0][-2]) == (3, "Z")
    assert "crispEdges" not in upper + lower


@pytest.mark.parametrize(("state", "ink"), [("rest", "#4D6185"), ("disabled", "#CAC9C2")])
def test_120dpi_combo_plate_is_a_round_cornered_outline_and_face_under_a_two_pixel_thick_chevron(state, ink):
    plate = generator.combo_120_svg(state)
    assert plate.startswith('<svg xmlns="http://www.w3.org/2000/svg" width="19" height="20">')
    assert f'<path d="M6.5 7L9.5 10L12.5 7L14 8.5L9.5 13L5 8.5Z" fill="{ink}"/>' in plate
    assert plate.count("<rect") == 2
    assert plate.count('x1="0" y1="0" x2="1" y2="1"') == 2
    assert "crispEdges" not in plate


@pytest.mark.parametrize(
    ("state", "name"), [("", "rest"), (":hover", "hover"), (":checked", "pressed"), (":disabled", "disabled")]
)
def test_120dpi_gtk4_dropdown_arrow_is_the_device_pixel_plate_in_every_state(state, name):
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    assert f'  background-image: url("assets/combo-{name}.svg");' in (
        rule_bodies(rules, f"dropdown > button.toggle{state} > box > arrow")[0].splitlines()
    )


def test_120dpi_gtk4_disabled_spin_box_keeps_a_white_compartment_around_its_plates():
    rules = (COMMITTED / "controls-120dpi-gtk4.css").read_text()
    field = rule_bodies(rules, "box.chicago95-stacked-spin:disabled")[0]
    assert "  background-image: linear-gradient(#ffffff, #ffffff), linear-gradient(#7F9DB9, #7F9DB9), " in field
    assert "  background-size: 16.8px calc(100% - 1.6px - var(--device-overhang-y, 0px)), " in field


def test_120dpi_progress_chunk_is_a_smooth_ramp_at_any_resolution():
    offsets = gradient_offsets(generator.kvantum.marks.progress_120_tile_svg(), "chunk")
    assert offsets == [0.04, 0.46, 0.54, 0.63, 0.96]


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
        "linear-gradient(to bottom, #abedac 4%, #35d538 46%, #28d22b 54%, #2ed331 63%, #8fe890 96%);\n"
        "  background-size: 100% 13.6px;\n  background-position: left 0.8px;\n  background-repeat: no-repeat;"
    ]


def test_120dpi_gtk4_vertical_progress_stacks_four_pixel_chunks_under_a_pale_band_from_the_bottom():
    rules = (COMMITTED / "progress-120dpi-gtk4.css").read_text()
    assert rule_bodies(rules, "progressbar.vertical > trough") == ["  padding: 0 2px 3px 2px;", "  min-width: 15px;"]
    assert rule_bodies(rules, "progressbar.vertical > trough > progress:not(.pulse)") == [
        "  background-image: repeating-linear-gradient(to top, transparent 0px, transparent 3.2px, "
        "#f7f3f7 3.2px, #f7f3f7 4.8px, #ffffff 4.8px, #ffffff 6.4px), "
        "linear-gradient(to right, #abedac 4%, #35d538 46%, #28d22b 54%, #2ed331 63%, #8fe890 96%);\n"
        "  background-size: 13.6px calc(100% - var(--device-overhang-y, 0px));\n"
        "  background-position: 0.8px top;\n  background-repeat: no-repeat;"
    ]


def test_120dpi_gtk4_right_to_left_progress_mirrors_the_trough_and_runs_chunks_from_the_right():
    rules = (COMMITTED / "progress-120dpi-gtk4.css").read_text()
    assert rule_bodies(rules, "progressbar.horizontal:dir(rtl) > trough") == ["  padding: 2px 3px 2px 0;"]
    assert rule_bodies(rules, "progressbar.horizontal:dir(rtl) > trough > progress:not(.pulse)") == [
        "  background-image: repeating-linear-gradient(to left, transparent 0px, transparent 4.8px, "
        "#ffffff 4.8px, #ffffff 6.4px), "
        "linear-gradient(to bottom, #abedac 4%, #35d538 46%, #28d22b 54%, #2ed331 63%, #8fe890 96%);\n"
        "  background-size: calc(100% - var(--device-overhang-x, 0px)) 13.6px;\n"
        "  background-position: left 0.8px;"
    ]


@pytest.mark.parametrize("sheet", ["controls-120dpi-gtk4.css", "progress-120dpi-gtk4.css"])
def test_120dpi_gtk4_round_corners_have_softened_edges(sheet):
    rings = re.findall(r"radial-gradient\(circle at [^,]+, ([^)]+)\)", (COMMITTED / sheet).read_text())
    assert rings
    for ring in rings:
        radii = [float(stop.rsplit(" ", 1)[1].removesuffix("px")) for stop in ring.split(", ")]
        assert radii == sorted(set(radii)), "two stops at one radius are a hard edge"


def test_120dpi_gtk4_progress_trough_corner_fades_from_frame_to_white():
    rules = (COMMITTED / "progress-120dpi-gtk4.css").read_text()
    assert "transparent 1.4px, #686868 1.8px, #686868 2.2px, #ffffff 2.6px)" in rules


def test_gtk3_disabled_and_read_only_fields_keep_the_field_border_and_lose_the_white_ring():
    fields = "entry:disabled, spinbutton:disabled, entry.chicago95-read-only:not(:disabled)"
    assert rule_bodies(css("3.0"), fields) == ["  border-color: #7F9DB9;\n  box-shadow: none;"]
    assert rule_bodies(css("4.0"), fields) == []


def test_gtk3_text_view_paints_the_field_border_gtk3_leaves_out_as_four_background_edges():
    edge = "linear-gradient(#7F9DB9, #7F9DB9)"
    assert rule_bodies(css("3.0"), "textview.view") == [
        "  padding: 2px 3px;\n"
        f"  background-image: {edge}, {edge}, {edge}, {edge};\n"
        "  background-position: left top, left bottom, left top, right top;\n"
        "  background-size: 100% 1px, 100% 1px, 1px 100%, 1px 100%;\n"
        "  background-repeat: no-repeat;"
    ]


def test_gtk3_disabled_text_view_is_face_coloured():
    assert rule_bodies(css("3.0"), "textview.view:disabled") == ["  background-color: #ECE9D8;"]


def test_gtk3_tree_view_has_no_border_or_ring_because_gtk3_would_paint_them_around_every_cell():
    assert rule_bodies(css("3.0"), "treeview.view, textview.view") == ["  border: none;\n  box-shadow: none;"]


def test_gtk3_framed_scrolled_window_has_the_field_border_and_draws_it_for_the_text_view_and_list_it_holds():
    assert rule_bodies(css("3.0"), "scrolledwindow.frame") == ["  border: 1px solid #7F9DB9;"]
    assert rule_bodies(css("3.0"), "scrolledwindow.frame textview.view") == ["  background-image: none;"]
    assert rule_bodies(css("3.0"), "scrolledwindow.frame list") == ["  border: none;"]


def test_gtk3_list_box_is_white_with_a_white_ring_inside_the_field_border():
    assert rule_bodies(css("3.0"), "list") == [
        "  padding: 1px;\n  border: 1px solid #7F9DB9;\n  background-color: #FFFFFF;"
    ]


@pytest.mark.parametrize("version", ["3.0", "4.0"])
def test_spin_stepper_scales_away_the_plus_and_minus_icon_an_icon_theme_without_symbolic_ones_paints_in_colour(
    version,
):
    steppers = css(version).split("spinbutton:not(.vertical) button:disabled {", 1)[1].split("}", 1)[0]
    assert "-gtk-icon-source: none; -gtk-icon-transform: scale(0);" in steppers


@pytest.mark.parametrize("version", ["3.0", "4.0"])
@pytest.mark.parametrize(
    ("state", "border", "colours"),
    [
        ("hover", "#CECEC3", ["#FDFDFB", "#F6F6F1", "#F1F1EA", "#D7D2C6"]),
        ("checked", "#7A98AF", ["#FFFFFF"]),
        ("active", "#9D9D92", ["#E7E6E0", "#E2E1D9", "#E0E0D7", "#EBEAE5"]),
    ],
)
def test_flat_button_has_the_border_and_face_of_windows_xps_tool_button(version, state, border, colours):
    sheet = (REPO / f"luna/gtk/Chicago95Luna/gtk-{version}/gtk.css").read_text()
    body = sheet.split(f"button.flat:{state}, toolbar button:{state} {{")[1].split("}")[0]

    assert [colour for colour in [f"border-color: {border}", *colours] if colour not in body] == []
