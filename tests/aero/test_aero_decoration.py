"""The Chicago95Aero Aurorae theme: generated, complete, and shaped like the Windows 7 frame it was measured from."""

import configparser
import importlib.util
import re

import pytest
from conftest import REPO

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
        path.name: path.read_bytes() for path in THEME.iterdir()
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
    assert call(theme_library, "metrics", 3, 1, 1)["borderLeft"] == 6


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
