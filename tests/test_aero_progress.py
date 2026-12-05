"""Aero progress fill geometry is shared between the installed renderers."""

import xml.etree.ElementTree as ET

import pytest
from aero_progress import FILL, TROUGH, VERTICAL_FILL, VERTICAL_TROUGH, aero_progress_css, css_gradient, progress_svg

NS = {"svg": "http://www.w3.org/2000/svg"}


@pytest.mark.parametrize("fraction,expected", [(0, 0), (0.5, 56), (1, 112)])
def test_progress_fill_keeps_native_frame_and_variable_width(fraction, expected):
    root = ET.fromstring(progress_svg(114, 27, fraction))
    rects = root.findall("svg:rect", NS)
    assert rects[0].get("width") == "114"
    assert rects[1].get("height") == "25"
    fills = [rect for rect in rects if rect.get("fill") == "url(#fill)"]
    if expected:
        assert fills[0].get("width") == str(expected)
        assert fills[0].get("height") == "25"
    else:
        assert not fills
    assert not root.findall(".//svg:image", NS)


def test_progress_inverted_fill_begins_at_trailing_edge():
    root = ET.fromstring(progress_svg(114, 27, 0.5, inverted=True))
    fill = next(rect for rect in root.findall("svg:rect", NS) if rect.get("fill") == "url(#fill)")
    assert fill.get("x") == "57"


def test_gtk_progress_shares_native_gradients_with_svg():
    stylesheet = aero_progress_css()
    for stops in (TROUGH, FILL):
        assert css_gradient(stops, "bottom") in stylesheet
    for stops in (VERTICAL_TROUGH, VERTICAL_FILL):
        assert css_gradient(stops, "right") in stylesheet


def test_progress_shadows_are_fixed_width_scalable_gradients():
    root = ET.fromstring(progress_svg(207, 27, 0.5))
    rects = root.findall("svg:rect", NS)
    fill_shadow = [r for r in rects if r.get("fill", "").startswith("url(#fillShade")]
    assert len(fill_shadow) == 2
    assert all(r.get("width") == "21" for r in fill_shadow)
    assert "rgba(0, 0, 0, 0.18)" in aero_progress_css()


def test_progress_end_shades_do_not_overlap_on_short_fill():
    root = ET.fromstring(progress_svg(114, 27, 0.03))
    rects = root.findall("svg:rect", NS)
    fill = next(r for r in rects if r.get("fill") == "url(#fill)")
    shadows = [r for r in rects if r.get("fill", "").startswith("url(#fillShade")]
    assert float(shadows[0].get("width")) + float(shadows[1].get("width")) == float(fill.get("width"))
    assert float(shadows[0].get("x")) + float(shadows[0].get("width")) == float(shadows[1].get("x"))


def test_gtk4_full_fill_insets_do_not_expand_empty_or_pulsing_bars():
    gtk4 = aero_progress_css()
    assert "progressbar.horizontal > trough.full > progress:not(.pulse)" in gtk4
    assert "margin-left: -1px;" in gtk4
    assert "margin-left: -1px;" not in aero_progress_css(gtk3=True)
