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
    ]
    assert parity.radio_cases(themes) == [
        (state, version, "radio-only") for state in ("normal", "checked", "hovered") for version in ("3.0", "4.0")
    ]


@pytest.mark.parametrize(
    ("key", "expected"),
    [
        ("caption_scale", []),
        ("caption_cluster_scale", ["win95"]),
        ("radio_scale", ["win95"]),
        ("properties_scale", []),
        ("control_panel_hover_scale", ["win7"]),
        ("display_resolution_picker.scale", ["win7"]),
        ("shutdown_scale", ["win2k", "win7", "win98"]),
        ("shutdown_combo_states.scale", ["win7"]),
        ("shutdown_radio_states.scale", []),
        ("start_menu_interaction.scale", ["win7"]),
        ("desktop_samples.scale", ["win7"]),
        ("desktop_menu_96dpi.scale", ["win95"]),
        ("start_button.scale", ["win95"]),
        ("taskbar_truecolor.scale", ["win95"]),
        ("device_manager_scale", ["win7", "win95", "win98", "winxp", "winxp-classic"]),
        ("device_manager_actions_scale", []),
        ("device_manager_console_states.scale", ["win7"]),
        ("file_manager_scale", ["win7"]),
        ("run_states.scale", []),
    ],
)
def test_feature_cases_include_only_themes_with_a_scale_one_capture(key, expected):
    assert sorted(parity.feature_themes(key)) == expected


def test_shutdown_buttons_inherit_the_chooser_scale_and_run_dialogs_default_to_one():
    assert sorted(parity.feature_themes("shutdown_button_scale", fallback="shutdown_scale")) == ["win7", "win95"]
    assert sorted(parity.feature_themes("run_scale", default=1)) == ["win2k", "win95", "win98", "winxp", "winxp-classic"]


def test_lock_screen_cases_select_the_96_dpi_resolution_even_after_a_120_dpi_capture():
    metadata = {
        "mixed": {"session_screens": {"lock-screen": {"1280x1024": {"scale": 1.25}, "640x480": {}}}},
        "large": {"session_screens": {"lock-screen": {"800x600": {"scale": 1.5}}}},
    }
    assert parity.session_cases(metadata) == [("mixed", "lock-screen", "640x480")]


def test_shutdown_chooser_prefers_the_standard_primary_then_the_named_96_dpi_capture():
    metadata = {
        "primary": {"shutdown_scale": 1, "shutdown_120dpi": "large.png"},
        "alternate": {"shutdown_scale": 1.25, "shutdown_standard_dpi": "small.png"},
        "large": {"shutdown_scale": 1.5},
    }
    assert parity.shutdown_cases(metadata) == [("primary", "shutdown.png"), ("alternate", "small.png")]


def test_sixteen_colour_cases_keep_the_standard_run_dialog_and_exclude_large_state_and_properties_captures():
    assert parity.STANDARD_SIXTEEN_COLOUR_CAPTURES == [("win95", "run.png"), ("win98", "run.png")]


def test_lock_screen_compositor_uses_the_first_standard_resolution_per_theme():
    cases = [("mixed", "lock-screen", "640x480"), ("mixed", "lock-screen", "800x600"), ("other", "sign-in", "640x480")]
    assert parity.installed_lock_cases(cases) == [("mixed", "640x480")]


def test_title_strip_cases_check_native_dpi_even_when_the_renderer_supports_scale_one():
    specs = {
        "win98": {"render_scales": [1, 1.25]},
        "recaptured": {"native_scale": 1, "render_scales": [1, 1.5]},
        "large": {"native_scale": 1.5, "render_scales": [1]},
    }
    assert parity.title_strip_cases(specs) == [("recaptured", 1)]
