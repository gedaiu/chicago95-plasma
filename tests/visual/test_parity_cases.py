import json

import parity
import pytest
from PIL import Image
from reference import rgb555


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
    "key",
    [
        "caption_scale",
        "caption_cluster_scale",
        "radio_scale",
        "properties_scale",
        "control_panel_hover_scale",
        "display_resolution_picker.scale",
        "shutdown_scale",
        "shutdown_combo_states.scale",
        "shutdown_radio_states.scale",
        "start_menu_interaction.scale",
        "desktop_samples.scale",
        "desktop_menu_96dpi.scale",
        "start_button.scale",
        "taskbar_truecolor.scale",
        "device_manager_scale",
        "device_manager_actions_scale",
        "device_manager_console_states.scale",
        "file_manager_scale",
        "run_states.scale",
        "motion.caption_scale",
    ],
)
def test_feature_cases_include_only_themes_with_a_scale_one_capture(key):
    path = key.split(".")
    expected = []
    for theme, metadata in parity.THEME_METADATA.items():
        value = metadata
        for field in path:
            value = value.get(field, {})
        if value == 1:
            expected.append(theme)
    assert parity.feature_themes(key) == expected


def test_shutdown_buttons_inherit_the_chooser_scale_and_run_dialogs_default_to_one(monkeypatch):
    metadata = {
        "alternate": {"shutdown_button_scale": 1, "shutdown_scale": 1.25, "run_scale": 1.5},
        "inherited": {"shutdown_scale": 1},
        "large": {"shutdown_scale": 1.25},
    }
    monkeypatch.setattr(parity, "THEME_METADATA", metadata)
    assert parity.feature_themes("shutdown_button_scale", metadata, fallback="shutdown_scale") == [
        "alternate",
        "inherited",
    ]
    assert parity.feature_themes("run_scale", metadata, default=1) == ["inherited", "large"]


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
    captures = [
        (theme, name, metadata)
        for theme, metadata in parity.THEME_METADATA.items()
        for name in metadata.get("sixteen_colour_captures", ())
    ]
    expected = []
    for theme, name, metadata in captures:
        scale = metadata["properties_scale"]
        if name == "run.png":
            scale = metadata.get("run_scale", 1)
        if name.startswith("run/"):
            scale = int(name.split("/")[1].split("dpi-")[0]) / 96
        if scale == 1:
            expected.append((theme, name))
    assert parity.STANDARD_SIXTEEN_COLOUR_CAPTURES == expected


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


def test_scale_one_caption_alternates_supply_only_the_buttons_and_states_they_captured():
    classic = {"caption_scale": 1.25, "look": "1995", "caption_cluster_scale": 1}
    aero = {"caption_scale": 1.5, "look": "aero", "motion": {"caption": {"close": 50, "restore": 27}}}
    assert [parity.caption_source(classic, state, 0) for state in ("rest", "hover")] == ["caption/cluster.png", None]
    assert [parity.caption_source(aero, state, 2) for state in ("rest", "hover", "disabled")] == [
        "motion/caption-close.png",
        "motion/caption-close.png",
        None,
    ]
    assert [
        (theme, state, index)
        for theme, renderer, state, index in parity.caption_cases({"95": classic, "7": aero})
        if renderer == "svg"
    ] == [
        ("95", "rest", 0),
        ("95", "rest", 1),
        ("95", "rest", 2),
        ("7", "rest", 2),
        ("7", "hover", 2),
        ("7", "restore", 1),
    ]


def test_caption_alternates_crop_16_by_14_classic_buttons_and_the_19_row_aero_restore():
    for theme, state, index, filename, box in [
        ("win95", "rest", 2, "caption/cluster.png", (39, 0, 55, 14)),
        ("win7", "restore", 1, "motion/caption-restore.png", (0, 0, 27, 19)),
        # The 50th recorded column is the glass right of Close's light outline.
        ("win7", "hover", 2, "motion/caption-close.png", (250, 127, 299, 147)),
    ]:
        face, _ = parity.native_caption_face(theme, state, index, filename)
        with Image.open(parity.THEMES[theme][0] / filename) as reference:
            assert face == reference.convert("RGB").crop(box)


def aero_recording(button):
    with Image.open(parity.THEMES["win7"][0] / f"motion/caption-{button}.png") as sheet:
        return sheet.convert("RGB")


def test_aero_recordings_hold_minimize_after_its_outline_and_maximize_from_its_seam():
    minimize, maximize = aero_recording("minimize"), aero_recording("maximize")
    faces = {
        (state, index): parity.native_caption_face("win7", state, index, f"motion/caption-{button}.png")[0]
        for state, index, button in (("rest", 0, "minimize"), ("rest", 1, "maximize"), ("hover", 1, "maximize"))
    }
    seam_then_face = Image.new("RGB", (27, 20))
    seam_then_face.paste(minimize.crop((28, 2, 29, 22)), (0, 0))
    seam_then_face.paste(maximize.crop((0, 2, 26, 22)), (1, 0))
    assert faces == {
        ("rest", 0): minimize.crop((0, 2, 28, 22)),
        ("rest", 1): seam_then_face,
        ("hover", 1): maximize.crop((135, 127, 161, 147)),
    }
    assert [
        parity.aero_recorded_columns(button, state)
        for button, state in (
            ("minimize", "rest"),
            ("maximize", "rest"),
            ("maximize", "hover"),
            ("close", "hover"),
            ("restore", "restore"),
        )
    ] == [(1, 29), (0, 27), (1, 27), (0, 49), (0, 27)]


@pytest.mark.parametrize("state", ("rest", "hover"))
def test_aero_recorded_glass_repeats_the_resting_row_below_each_face_column(state):
    _, glass = parity.native_caption_face("win7", state, 2, "motion/caption-close.png")
    below = aero_recording("close").crop((0, 22, 49, 23))
    assert glass == below.resize((49, 20), Image.Resampling.NEAREST)


def test_aero_recorded_maximized_glass_is_the_row_between_restore_and_the_client_line():
    face, glass = parity.native_caption_face("win7", "restore", 1, "motion/caption-restore.png")
    assert glass == aero_recording("restore").crop((0, 19, 27, 20)).resize(face.size, Image.Resampling.NEAREST)


def test_aero_caption_desktop_under_tint_and_corner_glow_is_the_median_recorded_glass_within_one_level():
    import importlib.util

    import numpy as np

    spec = importlib.util.spec_from_file_location("aero_palette", parity.REPO / "aero/palette.py")
    palette = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(palette)
    colour, alpha = palette.FRAME_GLASS["active"]
    desktop = np.array(list(bytes.fromhex(parity.AERO_CAPTION_BACKGROUND[1:])))
    tint = np.array(list(bytes.fromhex(colour[1:])))
    glass = desktop + (tint - desktop) * alpha / 255
    recorded = np.concatenate(
        [
            np.asarray(parity.native_caption_face("win7", "rest", index, f"motion/caption-{button}.png")[1])[0]
            for index, button in enumerate(parity.BUTTONS)
        ]
    )
    glass_row, close_inset = 22, 6
    columns_from_edge = close_inset + np.arange(len(recorded))[::-1]
    from_corner = columns_from_edge + palette.CORNER_GLOW_LEAN["caption"] * glass_row
    glow = np.interp(from_corner, *zip(*palette.CORNER_GLOW["active"], strict=True))[:, None]
    light = np.array(list(bytes.fromhex(palette.LIGHT[1:])))
    ours = np.median(glass + (light - glass) * glow, axis=0)
    assert np.abs(ours - np.median(recorded, axis=0)).max() <= 1


def test_scale_one_state_sheet_places_classic_close_after_two_16_pixel_faces():
    sheet = Image.new("RGB", (49, 84))
    sheet.paste("red", (33, 14, 49, 28))
    face, _ = parity.face_region(sheet, "1995", "hover", 2)
    assert face == Image.new("RGB", (16, 14), "red")


def test_standard_caption_svg_uses_the_normal_size_asset_and_clips_the_classic_close_gap(qt_app, tmp_path):
    (tmp_path / "close.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="16"><g id="active-center">'
        '<rect width="18" height="16" fill="blue"/><rect x="2" y="1" width="16" height="14" fill="red"/></g></svg>'
    )
    actual = parity.caption_pixels(tmp_path, "close", "rest", "1995", Image.new("RGB", (16, 14)))
    assert actual == Image.new("RGB", (16, 14), "red")


def test_luna_uses_the_96_dpi_close_art_even_with_a_120_dpi_caption_sheet(qt_app, tmp_path_factory):
    themes = parity.svg_themes.__wrapped__(qt_app, tmp_path_factory)
    assert (themes["luna"] / "close.svg").read_bytes() == (parity.REPO / "luna/aurorae/theme/close.svg").read_bytes()


def test_win95_render_keeps_dfdfdf_for_the_true_colour_caption_captures_and_shows_c0c0c0_on_the_16_colour_run():
    light = Image.new("RGB", (1, 1), (223, 223, 223))
    shown = [
        parity.on_capture_display("win95", capture, light).getpixel((0, 0))
        for capture in ("caption/cluster.png", "caption-states.png", "run.png")
    ]
    assert shown == [(223, 223, 223), (223, 223, 223), (192, 192, 192)]


def test_classic_caption_svg_keeps_its_dfdfdf_light_until_the_capture_display_is_applied(qt_app, tmp_path):
    (tmp_path / "minimize.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><g id="active-center">'
        '<rect width="16" height="16" fill="#DFDFDF"/></g></svg>'
    )
    actual = parity.caption_pixels(tmp_path, "minimize", "rest", "1995", Image.new("RGB", (16, 14)))
    assert actual == Image.new("RGB", (16, 14), (223, 223, 223))


def test_installed_lock_screen_compares_neither_the_account_picture_nor_the_account_name_band():
    capture = {"exclude": [1, 0, 3, 1], "account_name": [0, 2, 4, 3]}
    assert parity.compared_pixels((4, 3), capture, ("exclude", "account_name")).tolist() == [
        [True, False, False, True],
        [True, True, True, True],
        [False, False, False, False],
    ]


def test_a_capture_without_excluded_boxes_compares_every_pixel():
    assert parity.compared_pixels((4, 3), {"frame": "lock.png"}, ("exclude", "account_name")) is None


def test_rgb555_shows_navy_192_grey_and_white_as_120_184_and_248():
    source = Image.new("RGB", (4, 1))
    source.putdata([(0, 0, 128), (192, 192, 192), (223, 223, 223), (255, 255, 255)])
    assert list(rgb555(source).getdata()) == [
        (0, 0, 120),
        (184, 184, 184),
        (216, 216, 216),
        (248, 248, 248),
    ]


@pytest.mark.parametrize(
    ("value", "native", "shown"),
    [
        (223, 200, 216),
        (51, 56, 48),
        (51, 32, 48),
        (223, 216, 216),
        (192, 192, 192),
        (192, 184, 184),
        (51, 48, 48),
        (51, 40, 40),
        (66, 56, 56),
        (102, 96, 96),
        (102, 88, 96),
        (127, 136, 120),
        (127, 128, 128),
    ],
)
def test_rgb555_beside_a_capture_takes_only_a_level_the_98_guest_gives_that_value(value, native, shown):
    render, capture = (Image.new("RGB", (1, 1), (level,) * 3) for level in (value, native))

    assert rgb555(render, capture).getpixel((0, 0)) == (shown,) * 3
