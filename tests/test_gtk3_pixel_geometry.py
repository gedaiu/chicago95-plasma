"""GTK3 paints artwork on the integer backing grid before compositing."""

from xml.etree import ElementTree

import pytest
from gtk_geometry import gtk3_backing_edge, gtk3_backing_half_pixel, gtk3_device_bevel, gtk3_device_strokes
from gtk_inputs import classic_checkbox_svg


@pytest.mark.parametrize(
    ("device_pixels", "css_pixels"),
    [(0, 0), (1, 1), (2, 1.5), (3, 2.5), (4, 3), (5, 4), (23, 18.5), (-1, -1), (-2, -1.5), (-3, -2.5)],
)
def test_a_device_pixel_edge_at_120_dpi_is_the_edge_of_the_first_backing_pixel_centred_past_it(
    device_pixels, css_pixels
):
    assert gtk3_backing_edge(device_pixels, 120) == css_pixels


@pytest.mark.parametrize(
    ("phase", "trailing", "strokes"),
    [
        (0, False, [(0, 1, 0), (1, 1.5, -1), (1.5, 2.5, 0)]),
        (2, False, [(0, 1, 1), (1, 2, 0), (2, 3, 0)]),
        (0, True, [(0, 1, 0), (1, 1.5, -1), (1.5, 2.5, 0)]),
        (1, True, [(0, 1, 0), (1, 2, 0), (2, 2.5, -1)]),
        (3, True, [(0, 0.5, -1), (0.5, 1.5, 0), (1.5, 2, 1)]),
        (2, True, [(0, 0.5, 0), (0.5, 1, 1), (1, 2, 0)]),
    ],
)
def test_gtk3_strokes_at_120_dpi_cover_the_backing_pixels_of_each_device_pixel_from_an_edge(phase, trailing, strokes):
    assert gtk3_device_strokes(phase, 3, trailing=trailing) == strokes


def test_gtk3_bevel_at_120_dpi_recovers_a_single_backing_pixel_from_the_stroke_outside_it():
    bevel = gtk3_device_bevel([("grey", "white"), ("black", "silver")], {"top": 0, "bottom": 3, "left": 0, "right": 0})
    assert bevel.split(",\n")[:2] == [
        "linear-gradient(to top, transparent 0px, white 0px, white 0.5px, transparent 0.5px)",
        "linear-gradient(to left, transparent 0px, white 0px, white 1px, transparent 1px)",
    ]
    recovered = "mix(grey, black, 1.1111)"
    assert (
        f"linear-gradient(to bottom, transparent 1px, {recovered} 1px, {recovered} 1.5px, transparent 1.5px)" in bevel
    )
    assert "linear-gradient(to top, transparent 0.5px, silver 0.5px, silver 1.5px, transparent 1.5px)" in bevel


@pytest.mark.parametrize(
    ("look", "view_box", "size"), [("1998", "-1 -3 13.75 15", "11px 12px"), ("2001", "-1 -3 15 17.5", "12px 14px")]
)
def test_gtk3_radio_at_120_dpi_keeps_one_device_pixel_clear_across_and_three_down_inside_its_artwork(
    tmp_path, look, view_box, size
):
    from gtk_inputs import classic_radio_css

    css = classic_radio_css(tmp_path, look, gtk3=True, dpi=120)
    artwork = ElementTree.fromstring((tmp_path / "radio-checked@2x.svg").read_text())
    assert (artwork.get("viewBox"), artwork.get("shape-rendering")) == (view_box, "crispEdges")
    assert f"background-size: {size}; background-position: left top;" in css
    assert "1px 2px" not in css


@pytest.mark.parametrize("look,y", [("1998", -0.3125), ("2000", -0.3125), ("2001", 0)])
@pytest.mark.parametrize("state", ["off", "on", "mixed"])
def test_fractional_checkbox_backing_phase(look, y, state):
    _, svg = classic_checkbox_svg(look, state, dpi=120, gtk3_2x=True)
    root = ElementTree.fromstring(svg)
    group = root.find("{http://www.w3.org/2000/svg}g")
    assert group.get("transform") == f"translate({gtk3_backing_half_pixel(120):g} {y:g})"
    _, single_density = classic_checkbox_svg(look, state, dpi=120)
    assert "translate(0.3125" not in single_density


@pytest.mark.parametrize(
    "theme,dpi,shade,width",
    [
        ("Chicago95", 120, "mix(white, @border_shade, 1.1111)", "1px"),
        ("Chicago95Luna", 120, "#aca899", "0.8px"),
        ("Chicago95Aero", 144, "#a0a0a0", "0.5px"),
    ],
)
def test_fractional_etched_separator(theme, dpi, shade, width):
    from gtk_geometry import gtk3_etched_separator_css

    css = gtk3_etched_separator_css(theme, dpi)
    assert f"{shade} {width}, white {width}" in css
    assert ":not(menu):not(popover):not(paned) > separator.horizontal" in css
    assert not gtk3_etched_separator_css(theme, 96)


def test_gtk3_scrollbar_tile_uses_whole_backing_period(tmp_path):
    from gtk_inputs import classic_gtk3_scrollbar_css, classic_toggle_fill_asset

    checker = classic_toggle_fill_asset(tmp_path)
    css = classic_gtk3_scrollbar_css(tmp_path, checker, dpi=120)
    tile = tmp_path / "scrollbar-checker-gtk3-120.svg"
    root = ElementTree.parse(tile).getroot()
    assert (root.get("width"), root.get("height"), root.get("viewBox")) == ("20", "20", "0 0 10 10")
    assert "background-size: 8px 8px;" in css
    assert "background-position: 0px 0.5px;" in css
    disabled = tmp_path / "scrollbar-checker-gtk3-120-disabled.svg"
    assert ElementTree.parse(disabled).getroot().get("width") == "16"
    assert disabled.as_uri() in css and "background-position: 0.5px 0px;" in css
    assert tile.as_uri() in css
    assert tile.as_uri() not in classic_gtk3_scrollbar_css(tmp_path, checker, dpi=96)


@pytest.mark.parametrize(
    ("field", "phases"),
    [
        (":not(spinbutton) > entry:not(.flat)", {"top": 0, "bottom": 3, "left": 0, "right": 0}),
        ("combobox > box > button.combo", {"top": 3, "bottom": 2, "left": 2, "right": 2}),
        ("box.chicago95-stacked-spin", {"top": 2, "bottom": 2, "left": 0, "right": 3}),
        (":not(scrolledwindow) > textview.view", {"top": 3, "bottom": 2, "left": 3, "right": 0}),
        ("list.view", {"top": 0, "bottom": 2, "left": 2, "right": 0}),
    ],
)
def test_gtk3_sunken_field_at_120_dpi_paints_its_rings_as_device_pixel_strokes(tmp_path, field, phases):
    from gtk_inputs import CLASSIC_SUNKEN_RINGS, ENTRIES_120, ENTRY_120, classic_gtk3_controls_css

    bevel = gtk3_device_bevel(CLASSIC_SUNKEN_RINGS, phases)
    css = classic_gtk3_controls_css(tmp_path, dpi=120)
    assert f"{field} {{\n  box-shadow: none;\n  background-image: {bevel};\n}}" in css.replace(ENTRIES_120, ENTRY_120)
    assert bevel not in classic_gtk3_controls_css(tmp_path, dpi=96)


def test_fractional_combo_arrow_has_native_strokes_and_separate_canvas(tmp_path):
    from gtk_inputs import classic_combo_arrow_assets, classic_gtk3_controls_css

    normal, disabled = classic_combo_arrow_assets(tmp_path, gtk3_120=True)
    original = classic_combo_arrow_assets(tmp_path)
    assert normal not in original and disabled not in original
    root = ElementTree.parse(normal).getroot()
    assert (root.get("width"), root.get("height"), root.get("viewBox")) == ("32", "34", "0 0 20 21.25")
    assert "translate(0.625 0.3125)" in normal.read_text()
    assert normal.as_uri() in classic_gtk3_controls_css(tmp_path, dpi=120)
    assert normal.as_uri() not in classic_gtk3_controls_css(tmp_path, dpi=96)


def test_fractional_scrollbar_steppers_keep_exact_native_geometry(tmp_path):
    from gtk_scrollbars import classic_scrollbar_glyph

    for direction, expected in (("left", ("32", "38", "0 0 20 23.75")), ("up", ("38", "32", "0 0 23.75 20"))):
        for disabled in (False, True):
            asset = classic_scrollbar_glyph(tmp_path, direction, disabled=disabled, dpi=120, gtk3=True)
            root = ElementTree.parse(asset).getroot()
            assert (root.get("width"), root.get("height"), root.get("viewBox")) == expected
            assert asset != classic_scrollbar_glyph(tmp_path, direction, disabled=disabled, dpi=120)
