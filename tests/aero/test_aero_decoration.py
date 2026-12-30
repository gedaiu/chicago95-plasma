"""The Chicago95Aero Aurorae theme: generated, complete, and shaped like the Windows 7 frame it was measured from."""

import configparser
import importlib.util
import re

import pytest
from aero_sprites import part, requires_sprites, sprite_dir
from conftest import REPO, run_bash_with_steps
from PIL import Image

THEME = REPO / "aero/aurorae/theme"
spec = importlib.util.spec_from_file_location("make_aero_aurorae", REPO / "aero/aurorae/make_aero_aurorae.py")
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)
AURORAE_STATES = (
    "active",
    "hover",
    "pressed",
    "deactivated",
    "inactive",
    "hover-inactive",
    "pressed-inactive",
    "deactivated-inactive",
)


def element_ids(path):
    return set(re.findall(r'id="([^"]+)"', path.read_text()))


def test_committed_theme_equals_generator_output(tmp_path):
    generator.write_theme(tmp_path)

    assert {path.name: path.read_bytes() for path in tmp_path.iterdir()} == {
        path.name: path.read_bytes() for path in THEME.iterdir() if path.is_file()
    }


@pytest.mark.parametrize(
    "prefix", ["decoration-", "decoration-inactive-", "decoration-maximized-", "decoration-maximized-inactive-"]
)
def test_decoration_has_all_nine_pieces_for(prefix):
    assert {f"{prefix}{piece}" for piece in generator.PIECES} - element_ids(THEME / "decoration.svg") == set()


def test_mask_covers_the_frame_so_kwin_blurs_behind_the_glass():
    assert {f"mask-{piece}" for piece in generator.PIECES} - element_ids(THEME / "decoration.svg") == set()


@pytest.mark.parametrize(
    "button", ["minimize", "maximize", "restore", "close", "help", "shade", "keepabove", "keepbelow", "alldesktops"]
)
def test_button_draws_every_aurorae_state(button):
    assert {f"{state}-center" for state in AURORAE_STATES} - element_ids(THEME / f"{button}.svg") == set()


def test_layout_is_the_measured_windows_7_frame():
    rc = configparser.ConfigParser()
    rc.optionxform = str
    rc.read(THEME / "Chicago95Aerorc")
    layout = rc["Layout"]

    assert {
        key: int(layout[key])
        for key in (
            "BorderLeft",
            "BorderRight",
            "BorderBottom",
            "TitleEdgeTop",
            "TitleHeight",
            "TitleEdgeRight",
            "ButtonHeight",
            "ButtonWidthMinimize",
            "ButtonWidthMaximizeRestore",
            "ButtonWidthClose",
            "ButtonSpacing",
        )
    } == {
        "BorderLeft": 8,
        "BorderRight": 8,
        "BorderBottom": 8,
        "TitleEdgeTop": 1,
        "TitleHeight": 29,
        "TitleEdgeRight": 6,
        "ButtonHeight": 20,
        "ButtonWidthMinimize": 29,
        "ButtonWidthMaximizeRestore": 27,
        "ButtonWidthClose": 49,
        "ButtonSpacing": 0,
    }


@pytest.fixture
def theme_library(qt_app, tmp_path):
    import json
    from shutil import copyfile

    from js_library import load_js_library

    rc = configparser.ConfigParser()
    rc.optionxform = str
    rc.read(THEME / "Chicago95Aerorc")
    values = {key[0].lower() + key[1:]: int(value) for key, value in rc["Layout"].items()}
    (tmp_path / "Layout.js").write_text("var values = " + json.dumps(values))
    copyfile(REPO / "aurorae/Theme.js", tmp_path / "Theme.js")
    engine = load_js_library(tmp_path / "Theme.js")
    engine.evaluate("var Qt = { AlignLeft: 1, AlignVCenter: 128 }")
    return engine


def test_kwin_restored_frame_takes_whole_logical_borders_around_the_vm_margins_at_144_dpi(theme_library):
    from js_library import call

    frame = call(theme_library, "metrics", 3, 1, 1.5)
    assert {key: frame[key] for key in ("borderLeft", "borderRight", "borderBottom", "borderTop")} == {
        "borderLeft": 7,
        "borderRight": 8,
        "borderBottom": 8,
        "borderTop": 29,
    }
    assert frame["borderLeftMaximized"] == 0
    assert call(theme_library, "metrics", 0, 1, 1.5)["borderLeft"] == 0


def test_kwin_restored_frame_keeps_the_8_pixel_borders_and_30_row_top_of_the_vm_at_96_dpi(theme_library):
    from js_library import call

    edges = ("borderLeft", "borderRight", "borderBottom", "borderTop")
    assert [call(theme_library, "metrics", 0, 1, 1)[edge] for edge in edges] == [0, 0, 0, 30]
    assert [call(theme_library, "metrics", 1, 1, 1)[edge] for edge in edges] == [0, 0, 4, 30]
    assert [call(theme_library, "metrics", 4, 1, 1)[edge] for edge in edges] == [8, 8, 8, 30]


@pytest.mark.parametrize(
    ("decoration", "dpi", "preset"),
    [("classic", 96, "Normal"), ("luna", 96, "Normal"), ("aero", 144, "Normal"), ("aero", 96, "Large")],
)
def test_setup_gives_the_decoration_the_border_preset_its_frame_fits(tmp_path, decoration, dpi, preset):
    script = f"SETUP_DECORATION={decoration}; SETUP_DPI={dpi}; decoration_border_size"
    assert run_bash_with_steps(tmp_path, script) == [preset]


def test_setup_keeps_kwin_from_choosing_the_aero_border_preset(tmp_path):
    (tmp_path / ".config").mkdir()
    script = "SETUP_DECORATION=aero; SETUP_DPI=96; SETUP_DRY_RUN=0; apply_decoration_border"
    run_bash_with_steps(tmp_path, script)
    settings = configparser.ConfigParser()
    settings.optionxform = str
    settings.read(tmp_path / ".config/kwinrc")
    assert dict(settings["org.kde.kdecoration2"]) == {"BorderSize": "Large", "BorderSizeAuto": "false"}


@pytest.mark.parametrize(
    ("scale", "device_pixels"),
    [(1, (29, 27, 49)), (1.5, (45, 40, 75))],
    ids=["96-dpi-atlas-cells", "144-dpi-guest-cells"],
)
def test_kwin_caption_cells_abut_at_the_native_device_widths(theme_library, scale, device_pixels):
    from js_library import call

    frame = call(theme_library, "metrics", 3, 1, scale)
    widths = [frame["buttonWidth" + kind] * scale for kind in ("Minimize", "MaximizeRestore", "Close")]
    assert (frame["buttonSpacing"], widths) == (0, [pytest.approx(pixels) for pixels in device_pixels])


def test_kwin_caption_row_starts_one_device_pixel_down_at_the_client_edge_at_144_dpi(theme_library):
    from js_library import call

    frame = call(theme_library, "metrics", 3, 1, 1.5)
    assert (frame["aeroFrameAt144Dpi"], frame["titleEdgeTop"] * 1.5, frame["titleEdgeLeft"] * 1.5) == (
        True,
        pytest.approx(1),
        pytest.approx(11),
    )
    assert "aeroFrameAt144Dpi" not in call(theme_library, "metrics", 3, 2, 1.5)


@pytest.mark.parametrize(
    ("client_width", "frame_pixels", "edge_pixels"),
    [(472, 730.5, 9.5), (385, 600, 9)],
    ids=["even-width-half-pixel-remainder", "odd-width-no-remainder"],
)
def test_kwin_caption_buttons_end_nine_pixels_inside_the_painted_frame_at_144_dpi(
    theme_library, client_width, frame_pixels, edge_pixels
):
    from js_library import call

    frame_width = 7 + client_width + 8
    assert frame_width * 1.5 == frame_pixels
    assert call(theme_library, "aeroTitleEdgeRightAt144Dpi", frame_width, client_width) * 1.5 == pytest.approx(
        edge_pixels
    )


def test_device_frame_pieces_put_the_11_pixel_border_and_44_row_top_around_a_472_by_320_client_at_144_dpi(
    theme_library,
):
    from js_library import call

    pieces = call(theme_library, "aeroFramePiecesAt144Dpi", 472, 320)
    assert {piece["name"]: (piece["left"], piece["top"], piece["width"], piece["height"]) for piece in pieces} == {
        "topleft": (0, 0, 11, 44),
        "top": (11, 0, 708, 44),
        "topright": (719, 0, 11, 44),
        "left": (0, 44, 11, 480),
        "right": (719, 44, 11, 480),
        "bottomleft": (0, 524, 11, 11),
        "bottom": (11, 524, 708, 11),
        "bottomright": (719, 524, 11, 11),
    }


def test_device_frame_pieces_follow_the_client_kwin_rounds_up_to_578_pixels_for_385_logical_at_144_dpi(theme_library):
    from js_library import call

    pieces = {piece["name"]: piece for piece in call(theme_library, "aeroFramePiecesAt144Dpi", 385, 263)}
    assert (pieces["right"]["left"], pieces["bottom"]["top"]) == (589, 439)


def frame_piece_pixels(qt_app, element, backdrop, artwork="decoration-native.svg"):
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QColor, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    renderer = QSvgRenderer(str(THEME / artwork))
    bounds = renderer.boundsOnElement(element)
    image = QImage(round(bounds.width()), round(bounds.height()), QImage.Format_RGB32)
    image.fill(QColor(backdrop))
    painter = QPainter(image)
    renderer.render(painter, element, QRectF(0, 0, image.width(), image.height()))
    painter.end()
    return image


def test_96_dpi_maximized_glass_matches_the_recorded_restore_row(qt_app):
    glass = frame_piece_pixels(qt_app, "decoration-maximized-center", "#6E93BA", "decoration.svg")
    # Frame zero of win7/motion/caption-restore.png has 27 columns of exposed glass at row 19.
    assert glass.pixelColor(0, 19).getRgb()[:3] == (98, 128, 159)


# The active glass and its lines over the VM's black backdrop, in tests/references/themes/win7/widget-gallery.
VM_GLASS, VM_OUTER, VM_HIGHLIGHT, VM_CLIENT_LIGHT, VM_CLIENT_DARK = "#090f14", "#020304", 207, 150, 20


def test_144_dpi_frame_top_is_44_rows_with_one_pixel_lines_around_40_rows_of_glass(qt_app):
    top = frame_piece_pixels(qt_app, "decoration-144-top", VM_GLASS)
    column = [top.pixelColor(0, y) for y in range(top.height())]

    assert (top.height(), column[0].name(), [colour.name() for colour in column[2:42]]) == (
        44,
        VM_OUTER,
        [VM_GLASS] * 40,
    )
    assert [colour.green() for colour in (column[1], column[42], column[43])] == pytest.approx(
        [VM_HIGHLIGHT, VM_CLIENT_LIGHT, VM_CLIENT_DARK], abs=1
    )


def test_144_dpi_frame_side_is_11_pixels_with_7_of_glass(qt_app):
    left = frame_piece_pixels(qt_app, "decoration-144-left", VM_GLASS)
    row = [left.pixelColor(x, 0) for x in range(left.width())]

    assert (left.width(), row[0].name(), [colour.name() for colour in row[2:9]]) == (11, VM_OUTER, [VM_GLASS] * 7)
    assert [colour.green() for colour in (row[1], row[9], row[10])] == pytest.approx(
        [VM_HIGHLIGHT, VM_CLIENT_LIGHT, VM_CLIENT_DARK], abs=1
    )


def test_144_dpi_frame_rounds_the_client_lines_at_the_bottom_left_corner_like_the_vm(qt_app):
    corner = frame_piece_pixels(qt_app, "decoration-144-bottomleft", VM_GLASS)

    # The VM's light line turns the corner through a partly covered pixel: 76 between the glass's 15 and its own 150.
    assert 15 < corner.pixelColor(9, 1).green() < 100
    assert corner.pixelColor(8, 2).name() == VM_GLASS


@pytest.mark.parametrize("state", ["", "inactive-"])
def test_frame_for_the_glass_effect_adds_no_tint_of_its_own(qt_app, state):
    piece = frame_piece_pixels(qt_app, f"decoration-{state}top", "#446688")
    assert piece.pixelColor(piece.width() // 2, 15).name() == "#446688"


@pytest.mark.parametrize("artwork", ["decoration.svg", "decoration-native.svg"])
def test_decoration_lacks_no_corner_glow_or_side_reflection(artwork):
    lights = {
        f"{light}-{state}" for light in ("glow-left", "glow-right", "reflection") for state in ("active", "inactive")
    }
    assert lights - element_ids(THEME / artwork) == set()


# The widget gallery's side border at 96 DPI, 358 rows high: 210 at row 106, 127 at row 108 and 73 at row 110.
def side_light_height(window_height):
    return generator.TOP + generator.palette.SIDE_REFLECTION_SHARE * (window_height - generator.TOP - generator.SIDE)


def test_side_reflection_is_not_cut_off_at_full_light(qt_app):
    height = side_light_height(358)
    light = frame_piece_pixels(qt_app, "reflection-active", "black", "decoration.svg")
    tint = generator.palette.FRAME_GLASS["active"][1] / 255
    levels = [
        light.pixelColor(1, round((row + 0.5) / height * light.height() - 0.5)).green() * (1 - tint) + 15
        for row in (106, 108)
    ]
    assert round(height) == 109
    assert levels[0] > 185
    assert 40 < levels[1] < 125
    assert light.pixelColor(1, light.height() - 1).green() < 55
    main = (REPO / "aero/aurorae/caption/contents/ui/main.qml").read_text()
    share = generator.palette.SIDE_REFLECTION_SHARE
    assert f"{generator.TOP} + (frame.height - {generator.TOP + generator.SIDE}) * {share:g})" in main


# Glass (10, 15, 20) or (4, 7, 9) lit by DWM on the widget gallery's right side, mirrored, in the green channel. The
# light falls faster down the caption's 30 rows than along the side border.
@pytest.mark.parametrize(
    ("state", "glass", "measured"),
    [
        (
            "active",
            15,
            {
                (3, 45): 115,
                (111, 2): 86,
                (147, 2): 57,
                (174, 2): 35,
                (111, 26): 52,
                (138, 26): 26,
                (3, 124): 57,
                (3, 148): 30,
            },
        ),
        (
            "inactive",
            7,
            {
                (3, 45): 65,
                (111, 2): 42,
                (147, 2): 27,
                (174, 2): 16,
                (111, 26): 25,
                (138, 26): 12,
                (3, 124): 31,
                (3, 148): 18,
            },
        ),
    ],
)
def test_corner_glow_lights_the_glass_within_6_levels_of_the_vm(qt_app, state, glass, measured):
    glow = frame_piece_pixels(qt_app, f"glow-left-{state}", "black", "decoration.svg")
    tint = generator.palette.FRAME_GLASS[state][1] / 255
    lit = {at: glow.pixelColor(*at).green() * (1 - tint) + glass for at in measured}
    assert (glow.width(), glow.height()) == (224, 224)
    assert max(abs(lit[at] - level) for at, level in measured.items()) <= 6, lit
    assert glow.pixelColor(0, 0).green() == 0
    assert glow.pixelColor(199, 60).green() == 0


def dwm_corner_light(state):
    """The original corner light's opacity at a pixel, as DWM lays it on a window in this state."""
    index = ("active", "inactive").index(state)
    light = part("DWMWindow", "LEFTHIGHLIGHTCORNER")
    left, top, right, bottom = light.atlas_rect
    height = (bottom - top) // light.image_count
    share = part("DWMWindow", "LEFTHIGHLIGHTCORNER", str(index + 1)).properties["OPACITY"] / 100
    with Image.open(sprite_dir() / light.image_file) as atlas:
        alpha = atlas.convert("RGBA").crop((left, top + index * height, right, top + (index + 1) * height))
    return lambda x, y: alpha.getpixel((x, y))[3] * share


@requires_sprites
@pytest.mark.parametrize("state", ["active", "inactive"])
def test_corner_light_over_the_glass_effect_is_within_4_levels_of_the_original(qt_app, state):
    original = dwm_corner_light(state)
    drawn = frame_piece_pixels(qt_app, f"glow-left-{state}", "black", "decoration-native.svg")
    points = [(x, y) for y in (5, 14, 26) for x in range(12, 220, 8)] + [(4, y) for y in range(34, 172, 6)]
    far = {at: (drawn.pixelColor(*at).green(), original(*at)) for at in points}
    assert {at: levels for at, levels in far.items() if abs(levels[0] - levels[1]) > 4} == {}


# The light in the green channel on the widget gallery's side borders, in rows of its 358, without the glass under it.
@pytest.mark.parametrize(
    ("state", "measured"),
    [
        ("active", {31: 92, 61: 110, 73: 117, 91: 171, 103: 198, 121: 35, 151: 8}),
        ("inactive", {31: 47, 61: 51, 73: 51, 91: 53, 103: 53, 121: 18, 151: 5}),
    ],
)
def test_side_light_over_the_glass_effect_is_within_4_levels_of_the_vm(qt_app, state, measured):
    glow = frame_piece_pixels(qt_app, f"glow-left-{state}", "black")
    reflection = frame_piece_pixels(qt_app, f"reflection-{state}", "black")
    height = side_light_height(358)

    def lit(row):
        rise = round((row + 0.5) / height * reflection.height() - 0.5)
        side = reflection.pixelColor(2, rise).green() if rise < reflection.height() else 0
        corner = glow.pixelColor(4, row).green()
        return corner + side - corner * side / 255

    far = {row: (round(lit(row)), level) for row, level in measured.items() if abs(lit(row) - level) > 4}
    assert far == {}


def test_corner_glow_leaves_the_opaque_dark_line_around_the_client_unlit(qt_app):
    # The VM's dark line is 21 where the glass beside it is 118 and 15 alike; the light line outside it brightens.
    glow = frame_piece_pixels(qt_app, "glow-left-active", "black", "decoration.svg")
    assert [glow.pixelColor(x, 60).green() for x in (7, 8)] == [0, 0]
    assert [glow.pixelColor(60, y).green() for y in (29, 30)] == [0, 0]
    assert min(glow.pixelColor(6, 60).green(), glow.pixelColor(60, 28).green()) > 80


def test_side_reflection_is_no_narrower_than_the_glass_and_both_light_lines_beside_it(qt_app):
    # Columns 1 to 6 of the VM's border brighten; the outer line and the client's dark one do not.
    main = (REPO / "aero/aurorae/caption/contents/ui/main.qml").read_text()
    assert frame_piece_pixels(qt_app, "reflection-active", "black").width() == 6
    assert "onSide ? 6 : 224" in main
    assert "(onSide ? 1 : 0)" in main


def test_corner_glow_is_not_bluer_than_the_warm_white_of_the_vm(qt_app):
    # 5 rows down, the lit glass gains (102, 100, 98) over its own (10, 15, 20).
    red, green, blue, _ = (
        frame_piece_pixels(qt_app, "glow-left-active", "black", "decoration.svg").pixelColor(30, 10).getRgb()
    )
    assert 1 <= red - green <= 4
    assert 1 <= green - blue <= 4


@pytest.mark.parametrize(
    ("piece", "measured"),
    [
        # The VM's line in the corner over black: covered pixels, and the ones it leaves to the desktop or the glass.
        ("decoration-topleft", {(3, 1): 4, (4, 1): 18, (5, 1): 127, (6, 1): 226, (1, 3): 4, (1, 5): 127}),
        ("decoration-bottomleft", {(1, 1): 207, (1, 2): 129, (1, 3): 19, (3, 6): 4, (4, 6): 19, (5, 6): 127}),
    ],
)
def test_restored_frame_outline_turns_its_corner_24_levels_or_less_from_the_vm_on_average(qt_app, piece, measured):
    corner = frame_piece_pixels(qt_app, piece, "black")
    drawn = {at: corner.pixelColor(*at).green() for at in measured}
    assert sum(abs(drawn[at] - level) for at, level in measured.items()) / len(measured) <= 24, drawn


@pytest.mark.parametrize(
    ("piece", "joint", "light_at", "native_share"),
    [
        ("decoration-topleft", (7, 29), (6, 28), (118 - 20) / (192 - 20)),
        ("decoration-bottomleft", (7, 0), (6, 1), (81 - 20) / (153 - 20)),
    ],
)
def test_restored_frame_softens_the_joint_of_the_client_lines_like_the_vm(qt_app, piece, joint, light_at, native_share):
    side = frame_piece_pixels(qt_app, "decoration-left", VM_GLASS)
    light, dark = (side.pixelColor(x, 0).green() for x in (6, 7))
    corner = frame_piece_pixels(qt_app, piece, VM_GLASS)
    share = (corner.pixelColor(*joint).green() - dark) / (light - dark)
    assert share == pytest.approx(native_share, abs=0.25)
    assert corner.pixelColor(*light_at).green() < light
