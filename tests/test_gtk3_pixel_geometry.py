"""GTK3 paints artwork on the integer backing grid before compositing."""

from xml.etree import ElementTree

import pytest
from gtk_geometry import gtk3_backing_half_pixel
from gtk_inputs import classic_checkbox_svg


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
        ("Chicago95", 120, "@border_shade", "0.625px"),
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
