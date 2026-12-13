import json

import parity
import pytest


def test_only_scale_one_is_a_standard_dpi_reference():
    assert [parity.is_standard_dpi(scale) for scale in (1, 1.01, 1.25, 1.5)] == [True, False, False, False]


@pytest.mark.parametrize(("views", "expected_theme"), ((False, "controls-at-96"), (True, "views-at-96")))
def test_each_gallery_page_collects_three_renderers_at_96_dpi_and_none_at_120_or_144(tmp_path, views, expected_theme):
    folders = {}
    for theme, controls_dpi, views_dpi in (
        ("controls-at-96", 96, 120),
        ("views-at-96", 120, 96),
        ("both-at-144", 144, 144),
    ):
        folder = tmp_path / theme / "widget-gallery"
        folder.mkdir(parents=True)
        (folder / "geometry.json").write_text(json.dumps({"dpi": controls_dpi}))
        (folder / "views-geometry.json").write_text(json.dumps({"dpi": views_dpi}))
        folders[theme] = (folder.parent, {})
    scales = parity.gallery_scales(folders, views=views)
    assert parity.gallery_cases(scales, parity.gallery.RENDERERS) == [
        (expected_theme, "gtk3"),
        (expected_theme, "gtk4"),
        (expected_theme, "qt"),
    ]


def test_caption_and_radio_select_their_own_reference_scale():
    themes = {
        "caption-only": {"caption_scale": 1, "radio_scale": 1.25},
        "radio-only": {"caption_scale": 1.5, "radio_scale": 1, "radio_extra_states": ["hovered"]},
    }
    captions = parity.caption_cases(themes)
    assert [(theme, renderer) for theme, renderer, state, index in captions if state == "rest" and index == 0] == [
        ("caption-only", "svg"),
        ("caption-only", "kwin"),
        ("caption-only", "gtk3"),
        ("caption-only", "gtk4"),
        ("radio-only", "svg"),
    ]
    assert parity.radio_cases(themes) == [
        (state, version, "radio-only") for state in ("normal", "checked", "hovered") for version in ("3.0", "4.0")
    ]
