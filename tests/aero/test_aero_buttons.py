"""The vector caption button faces against the aero.msstyles states they were fitted to."""

import importlib.util

import pytest
from aero_sprites import requires_sprites
from conftest import REPO
from fit_aero_stops import FACES, STATES, band_tint, glyph_image, state_image
from PIL import Image
from reference import screenshot
from test_caption_states_reference import caption_pixels, caption_reference, face_region

spec = importlib.util.spec_from_file_location("make_aero_aurorae", REPO / "aero/aurorae/make_aero_aurorae.py")
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)
GLASS = (82, 139, 185, 255)
# The 96-DPI recordings' restored tiles start at desktop x 758, 787 and 813 (SOURCES.md); the atlas cells DWM draws
# start on Minimize's outline at 757 and on the seams at 786 and 813, so the first two tiles lack a cell's column 0.
# Each entry: the cell's width, then the half-open range of its columns that the tile holds.
RECORDED_CELLS = {"minimize": (29, 1, 29), "maximize": (27, 1, 27), "close": (49, 0, 49), "restore": (27, 0, 27)}


def recorded_cell(kind, frame):
    """All 25 rows of one frame of a recording, cut to the columns of its own cell."""
    sheet = screenshot(f"win7-sp1-caption-{kind}-motion")
    _, first, last = RECORDED_CELLS[kind]
    x, y = frame % 10 * (sheet.width // 10), frame // 10 * 25
    return sheet.crop((x, y, x + last - first, y + 25))


def rendered(svg, size):
    from PySide6.QtCore import QByteArray, Qt
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    image = QImage(*size, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    rgba = image.convertToFormat(QImage.Format_RGBA8888)
    return Image.frombuffer("RGBA", size, bytes(rgba.constBits()), "raw", "RGBA", rgba.bytesPerLine(), 1)


def over_glass(image):
    base = Image.new("RGBA", image.size, GLASS)
    base.alpha_composite(image)
    return base.convert("RGB")


@requires_sprites
@pytest.mark.parametrize("state", range(len(STATES)))
@pytest.mark.parametrize("window", ["active", "inactive"])
@pytest.mark.parametrize("face", sorted(FACES))
def test_vector_face_matches_its_sprite_over_glass_within_six_levels(qt_app, face, window, state, exact_original):
    sprite = state_image(FACES[face][window == "inactive"], state)
    fitted = generator.stops.FACES[face][window][STATES[state]]
    ours = over_glass(rendered(generator.face_svg(fitted), sprite.size))
    theirs = over_glass(sprite)
    exact_original(theirs, ours)
    differences = [
        abs(a - b)
        for p, q in zip(ours.get_flattened_data(), theirs.get_flattened_data(), strict=True)
        for a, b in zip(p, q, strict=True)
    ]

    assert sum(differences) / len(differences) < 6


@requires_sprites
@pytest.mark.parametrize("state", range(len(STATES)))
@pytest.mark.parametrize("glyph", ["close", "minimize", "maximize", "restore"])
def test_vector_glyph_matches_its_96_dpi_sprite_over_glass_within_twelve_levels(qt_app, glyph, state, exact_original):
    sprite = glyph_image(glyph, state)
    ours = over_glass(rendered(generator.glyph_svg(glyph, generator.stops.GLYPHS[glyph][STATES[state]]), sprite.size))
    theirs = over_glass(sprite)
    exact_original(theirs, ours)
    differences = [
        abs(a - b)
        for p, q in zip(ours.get_flattened_data(), theirs.get_flattened_data(), strict=True)
        for a, b in zip(p, q, strict=True)
    ]

    assert sum(differences) / len(differences) < 12


@pytest.mark.parametrize(
    ("kind", "left", "width"), [("minimize", 0, 45), ("maximize", 45, 40), ("close", 85, 75), ("restore", 0, 40)]
)
def test_large_caption_glyph_matches_144_dpi_guest(qt_app, kind, left, width):
    import numpy as np

    native = Image.open(REPO.parent / "tests/references/win7-sp1-144dpi-caption.png").convert("RGB")
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    from reference import qimage_to_pil

    asset = REPO / f"aero/aurorae/theme/{kind}-large.svg"
    renderer = QSvgRenderer(str(asset))
    assert renderer.elementExists("active-center")
    pixels = QImage(width, 30, QImage.Format_RGB32)
    pixels.fill(Qt.black)
    painter = QPainter(pixels)
    renderer.render(painter, "active-center", QRectF(0, 0, width, 30))
    painter.end()
    actual = qimage_to_pil(pixels)
    expected = native.crop((left, 0, left + width, 30))

    if kind == "restore":
        expected = Image.open(REPO.parent / "tests/references/win7-sp1-144dpi-restore.png").convert("RGB")
        # The maximized caption clips the topmost row at the screen edge.
        actual = actual.crop((0, 1, width, 30))
        observed, guest = (np.asarray(im, dtype=int)[4:25, 7:33] for im in (actual, expected))
        bright, native_bright = [(im.min(2) > 198) & (np.ptp(im, axis=2) < 12) for im in (observed, guest)]
        assert np.array_equal(bright, native_bright)
        assert np.array_equal(observed[native_bright], guest[native_bright])
        return

    # Isolate the bright glyph body from the bevel and translucent glass.
    def body(im):
        return np.asarray(im)[4:25, 6:-6].min(axis=2) > 198

    a, b = body(actual), body(expected)
    assert (a & b).sum() / (a | b).sum() > 0.82


@pytest.mark.parametrize(
    ("kind", "width", "left", "dpi96_limit", "dpi144_limit"),
    [("minimize", 30, 0, 4, 17), ("maximize", 27, 45, 2, 18), ("close", 50, 85, 4, 17), ("restore", 27, 0, 3, 5)],
)
@pytest.mark.parametrize("large", [False, True], ids=["96dpi", "144dpi"])
def test_complete_caption_face_against_guest(
    qt_app, exact_original, kind, width, left, dpi96_limit, dpi144_limit, large
):
    import numpy as np
    from test_aero_imported_art import render

    theme = REPO / "aero/aurorae/theme"
    restore = kind == "restore"
    if large:
        width = 40 if kind in ("maximize", "restore") else round(width * 1.5)
        height, matte, limit = 30, (62, 106, 148), dpi144_limit
        name = "144dpi-restore" if restore else "144dpi-caption"
        top = 0
    else:
        width, first, last = RECORDED_CELLS[kind]
        height, limit = 20, dpi96_limit
    if large and restore:
        expected, glass = face_region(caption_reference("aero"), "aero", "restore", 1)
        actual = caption_pixels(theme, kind, "restore", "aero", glass.resize(expected.size))
    elif large:
        expected = screenshot(f"win7-sp1-{name}").crop((left, top, left + width, top + height))
        button = render((theme / f"{kind}-large.svg").read_bytes(), (width, height), "active-center")
        glass = Image.new("RGBA", button.size, matte)
        glass.alpha_composite(button)
        actual = glass.convert("RGB")
    else:
        # A restored face fills tile rows 2..21 over the glass of row 22; the screen edge clips a maximized one to
        # rows 0..18 over the glass of row 19.
        top, rows = (0, 19) if restore else (2, 20)
        tile = recorded_cell(kind, 0)
        expected = tile.crop((0, top, tile.width, top + rows))
        glass = tile.crop((0, top + rows, tile.width, top + rows + 1)).resize(expected.size).convert("RGBA")
        button = render((theme / f"{kind}.svg").read_bytes(), (width, height), "active-center")
        glass.alpha_composite(button.crop((first, int(restore), last, height)))
        actual = glass.convert("RGB")
    exact_original(expected, actual)
    difference = np.abs(np.asarray(actual, dtype=int) - np.asarray(expected, dtype=int))
    assert difference.mean() < limit
    if kind == "maximize" and not large:
        assert difference[:17, 0].mean() < 16


SETTLED_HOVER = 55


def restored_face(kind, frame, element):
    """A 96-DPI face as a recording's frame shows it and as the theme draws it over that recording's resting glass."""
    import numpy as np
    from test_aero_imported_art import render

    width, first, last = RECORDED_CELLS[kind]
    recorded = recorded_cell(kind, frame).crop((0, 2, last - first, 22))
    drawn = recorded_cell(kind, 0).crop((0, 22, last - first, 23)).resize(recorded.size).convert("RGBA")
    button = render((REPO / f"aero/aurorae/theme/{kind}.svg").read_bytes(), (width, 20), element)
    drawn.alpha_composite(button.crop((first, 0, last, 20)))
    return np.asarray(recorded.convert("RGB"), dtype=int), np.asarray(drawn.convert("RGB"), dtype=int)


@pytest.mark.parametrize("kind", ["minimize", "maximize", "close"])
def test_settled_hover_matches_the_recording_within_six_levels_on_rows_17_to_19(qt_app, kind):
    import numpy as np

    recorded, drawn = restored_face(kind, SETTLED_HOVER, "hover-center")

    assert np.abs(drawn - recorded)[17:20].mean() < 6


def test_hot_maximize_highlight_row_17_pales_from_10_254_251_at_the_centre_to_149_212_233_at_the_seam(qt_app):
    import numpy as np

    recorded, drawn = restored_face("maximize", SETTLED_HOVER, "hover-center")
    # The recording starts at the cell's column 1: these are the cell's columns 2, 4, 6, 7 and 13.
    columns = [1, 3, 5, 6, 12]

    assert recorded[17, columns].tolist() == [
        [149, 212, 233],
        [149, 226, 239],
        [117, 239, 245],
        [58, 245, 247],
        [10, 254, 251],
    ]
    # The ramp keeps a stop where the row bends by more than four levels, and lies over the face at the atlas' 98%.
    assert np.abs(drawn - recorded)[17, columns].max() <= 6


def test_hot_maximize_lip_row_18_darkens_from_45_134_149_at_the_centre_to_44_105_131_towards_the_seam(qt_app):
    import numpy as np

    recorded, drawn = restored_face("maximize", SETTLED_HOVER, "hover-center")
    # The cell's columns 4, 6 and 13, clear of the glow's rounded corners.
    columns = [3, 5, 12]

    assert recorded[18, columns].tolist() == [[44, 105, 131], [47, 119, 142], [45, 134, 149]]
    assert np.abs(drawn - recorded)[18, columns].max() <= 6


@pytest.mark.parametrize(
    ("kind", "column", "lip", "rim"),
    [
        ("minimize", 13, [45, 134, 149], [104, 206, 249]),
        ("maximize", 12, [45, 134, 149], [105, 206, 249]),
        ("close", 24, [139, 89, 42], [240, 151, 130]),
    ],
)
def test_hover_glow_lights_the_dark_lip_and_the_bottom_rim_at_the_centre_of_the_cell(qt_app, kind, column, lip, rim):
    import numpy as np

    recorded, drawn = restored_face(kind, SETTLED_HOVER, "hover-center")

    assert recorded[18:20, column].tolist() == [lip, rim]
    assert np.abs(drawn - recorded)[18:20, column].max() <= 4


def test_hover_glow_fades_along_the_maximize_rim_to_135_209_241_beside_the_seam(qt_app):
    import numpy as np

    recorded, drawn = restored_face("maximize", SETTLED_HOVER, "hover-center")

    assert recorded[19, [0, 4]].tolist() == [[135, 209, 241], [116, 208, 247]]
    assert np.abs(drawn - recorded)[19, [0, 4]].max() <= 6


def test_pressed_maximize_highlight_row_17_pales_from_10_253_250_at_the_centre_to_141_196_210_beside_the_lines(qt_app):
    import numpy as np
    from test_aero_imported_art import render

    # BUTTONACTIVECAPTION's pressed state, atlas row 18, columns 4, 7, 8 and 14: the cell's 3, 6, 7 and 13.
    native = [[141, 196, 210], [110, 231, 234], [52, 239, 239], [10, 253, 250]]
    button = render((REPO / "aero/aurorae/theme/maximize.svg").read_bytes(), (27, 20), "pressed-center")
    drawn = np.asarray(button.convert("RGB"), dtype=int)[17, [3, 6, 7, 13]]

    assert np.abs(drawn - native).max() <= 3


def test_squeezed_cell_keeps_the_columns_at_both_ends_and_drops_the_middle():
    assert generator.squeezed(list(range(7)), 5) == [0, 1, 2, 5, 6]


def test_stretched_column_keeps_6_top_and_8_bottom_rows_and_samples_the_6_between_from_5_texels():
    greys = [*range(0, 72, 12), 77, 87, 97, 107, 117, 127, *range(144, 240, 12)]

    stretched = generator.dwm_stretched([(f"#{12 * row:02X}{12 * row:02X}{12 * row:02X}", 255) for row in range(20)])

    assert stretched == [(f"#{grey:02X}{grey:02X}{grey:02X}", 255) for grey in greys]


def test_stretched_column_blends_a_clear_row_into_an_opaque_one_by_its_coverage():
    column = [("#FFFFFF", 255)] * 9 + [("#000000", 0)] * 11

    assert generator.dwm_stretched(column)[8:10] == [("#FFFFFF", 234), ("#FFFFFF", 21)]


def test_settled_hover_close_matches_the_recording_within_2_levels_on_rows_6_8_and_9_at_columns_14_to_17(qt_app):
    import numpy as np

    recorded, drawn = restored_face("close", SETTLED_HOVER, "hover-center")

    assert np.abs(drawn - recorded)[[6, 8, 9], 14:18].max() <= 2


@pytest.mark.parametrize(
    ("kind", "columns", "limit"),
    [
        ("minimize", [*range(2, 9), *range(21, 27)], 4.5),
        ("maximize", [*range(1, 7), *range(19, 25)], 5),
        ("close", [*range(2, 17), *range(32, 44)], 1.5),
    ],
)
def test_settled_hover_shading_beside_the_glyph_averages_under_its_limit_from_the_recording_on_rows_9_to_16(
    qt_app, kind, columns, limit
):
    import numpy as np

    recorded, drawn = restored_face(kind, SETTLED_HOVER, "hover-center")

    assert np.abs(drawn - recorded)[9:17][:, columns].mean() < limit


def test_band_tint_recovers_ff0000_at_0_50_and_100_percent_over_an_opaque_grey_centre():
    import numpy as np

    centre = np.array([[100.0, 100.0, 100.0, 255.0]] * 2)
    red = np.array([255.0, 0.0, 0.0, 255.0])
    target = np.stack([[centre[row] + share * (red - centre[row]) for share in (0, 0.5, 1)] for row in range(2)])

    assert band_tint(centre, target) == ("#FF0000", [0.0, 0.5, 1.0])


@pytest.mark.parametrize("face", sorted(FACES))
def test_fitted_caption_face_has_a_tint_for_each_2_row_band_then_for_the_highlight_and_the_lip_rows(face):
    tints = generator.stops.FACES[face]["active"]["hot"]["tints"]

    assert [tint["rows"] for tint in tints] == [*((top, top + 2) for top in range(1, 17, 2)), (17, 18), (18, 19)]


def test_resting_close_face_averages_under_1_7_levels_from_the_recording_beside_the_cross_on_rows_1_to_16(qt_app):
    import numpy as np

    recorded, drawn = restored_face("close", 0, "active-center")

    assert np.abs(drawn - recorded)[1:17][:, [*range(2, 17), *range(32, 44)]].mean() < 1.7


def test_resting_close_lip_stays_within_6_levels_of_the_recording_on_row_18_at_columns_2_to_43(qt_app):
    import numpy as np

    recorded, drawn = restored_face("close", 0, "active-center")

    assert np.abs(drawn - recorded)[18, 2:44].max() <= 6


@pytest.mark.parametrize(("kind", "column"), [("minimize", 1), ("close", 46)])
def test_settled_hover_inner_line_stays_within_36_levels_of_the_recording_on_rows_15_and_16_above_its_turn(
    qt_app, kind, column
):
    import numpy as np

    recorded, drawn = restored_face(kind, SETTLED_HOVER, "hover-center")

    assert np.abs(drawn - recorded)[15:17, column].max() <= 36


@pytest.mark.parametrize("band", range(3), ids=("dark", "light", "blue"))
def test_maximize_sheen_matches_native_glass(qt_app, band):
    import numpy as np

    y = 30 * band
    with Image.open(REPO.parent / "tests/references/win7-sp1-144dpi-caption-mattes.png") as reference:
        glass = reference.crop((1, y, 2, y + 30)).convert("RGB")
        # The sheet begins with the backdrop and glass columns, then the 45px Minimize cell.
        expected = reference.crop((47, y, 87, y + 30)).convert("RGB")
    actual = caption_pixels(REPO / "aero/aurorae/theme", "maximize", "rest", "aero", glass.resize(expected.size))
    difference = np.abs(np.asarray(actual, dtype=int) - np.asarray(expected, dtype=int))
    assert difference.mean() < 2, difference.mean()


@pytest.mark.parametrize(
    ("kind", "tile_width", "ink_pixels"), [("minimize", 30, 56), ("maximize", 27, 108), ("restore", 27, 126)]
)
@pytest.mark.parametrize(("state", "frame"), [("active", 0), ("hover", 55)])
def test_96dpi_caption_glyph_matches_native_ink(qt_app, kind, tile_width, ink_pixels, state, frame):
    import numpy as np
    from test_aero_imported_art import render

    restore = kind == "restore"
    reference = screenshot(f"win7-sp1-caption-{kind}-motion")
    x, y = frame % 10 * tile_width, frame // 10 * 25 + (0 if restore else 2)
    native = np.asarray(reference.crop((x + 5, y + 2, x + tile_width - 5, y + 16)))
    asset = REPO / f"aero/aurorae/theme/{kind}.svg"
    width, shift, _ = RECORDED_CELLS[kind]
    layer = np.asarray(render(asset.read_bytes(), (width, 20), state + "-center"))
    glyph = layer[2 + int(restore) : 16 + int(restore), 5 + shift : tile_width - 5 + shift]

    def ink(rgb):
        return np.all(rgb == (83, 86, 102), axis=2) | ((rgb.min(axis=2) > 210) & (np.ptp(rgb, axis=2) < 4))

    mask = ink(native)
    assert mask.sum() == ink_pixels
    assert np.array_equal(mask, ink(glyph[..., :3]) & (glyph[..., 3] == 255))
    assert np.array_equal(native[mask], glyph[mask, :3])


@pytest.mark.parametrize(
    ("kind", "corner", "native_alpha"),
    [("minimize", (1, 7), 189), ("minimize", (12, 11), 183), ("maximize", (3, 2), 150), ("restore", (3, 1), 150)],
)
def test_96dpi_glyph_outline_corner_keeps_the_native_share_of_its_pixel(qt_app, kind, corner, native_alpha):
    # BUTTON<KIND>GLYPH96's alpha at the corner, which frame 0 of each recording shows blended over the face:
    # Minimize's #535D71 on #517090, Maximize's #7A8391 on #B2C2D2, Restore's #7D8491 on #B8C5D2.
    (width, height), _ = generator.GLYPH_SHAPES[kind]
    gradient, shapes = generator.glyph_markup(kind, generator.stops.GLYPHS[kind]["normal"], optical=True)
    size = f'width="{width}" height="{height}"'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" {size}><defs>{gradient}</defs>{shapes}</svg>'
    red, green, blue, alpha = rendered(svg, (width, height)).getpixel(corner)
    assert max(abs(red - 83), abs(green - 86), abs(blue - 102)) <= 1
    assert abs(alpha - native_alpha) <= 4


@pytest.mark.parametrize(
    ("kind", "left", "width", "limit", "joined_edges"),
    [
        ("minimize", 0, 45, 2, [-1]),
        ("maximize", 45, 40, 6, [0, -1]),
        ("close", 85, 75, 6, []),
    ],
)
@pytest.mark.parametrize("top", [0, 30, 60], ids=["dark", "light", "blue"])
def test_144dpi_resting_caption_over_native_glass(qt_app, exact_original, kind, left, width, limit, joined_edges, top):
    import numpy as np
    from test_aero_imported_art import render

    capture = Image.open(REPO.parent / "tests/references/win7-sp1-144dpi-caption-mattes.png")
    asset = REPO / f"aero/aurorae/theme/{kind}-large.svg"
    button = render(asset.read_bytes(), (width, 30), "active-center")
    glass = capture.crop((1, top, 2, top + 30)).resize(button.size, Image.Resampling.NEAREST).convert("RGBA")
    glass.alpha_composite(button)
    expected = capture.crop((2 + left, top, 2 + left + width, top + 30))
    actual = glass.convert("RGB")
    exact_original(expected, actual)
    native = np.asarray(expected, dtype=int)
    difference = np.abs(np.asarray(actual, dtype=int) - native)
    # The customized Minimize arc occupies the lower-left 8×8 pixels at 144 DPI.
    # Check its contour below and compare the glass colors everywhere else.
    if kind == "minimize":
        color_samples = np.ones(difference.shape[:2], dtype=bool)
        color_samples[-8:, :8] = False
        assert difference[color_samples].mean() < limit
    else:
        assert difference.mean() < limit
    if joined_edges:
        assert np.all(difference[:, joined_edges].mean(axis=(0, 2)) < 4.5)
    if kind == "minimize":
        # The outer highlight, dark divider and inner highlight are separate
        # optical bands. Measure their straight portions and the opposite join.
        assert np.all(difference[1:22, [0, 1, 2, -2]].mean(axis=(0, 2)) < 7)
        assert difference[13:15, 5:15].mean() < 2
    if kind == "maximize":
        # Compare the gloss transition in the face area clear of the glyph.
        assert difference[13:15, 3:9].mean() < 2.5
        # The bright left and right stems are four whole pixels on the
        # 40-pixel cell. Compare their exact RGB without the glass.
        assert not np.any(difference[11:17, [11, 12, 13, 14, 25, 26, 27, 28]])
    if top == 0 and kind in ("minimize", "maximize"):
        # On dark glass the opaque glyph is the only bright neutral paint inside the face.
        interior = native[5:23, 7:-7]
        ink = (interior.min(axis=2) > 198) & (np.ptp(interior, axis=2) < 12)
        assert ink.sum() == {"minimize": 64, "maximize": 172}[kind]
        assert not np.any(difference[5:23, 7:-7][ink])
    if kind == "close":
        # The inset highlights and red bevel are visible above the rounded corners.
        assert not np.any(difference[0, 5:-5])
        assert difference[:, 0].max() <= 5
        assert np.all(difference[:25, [1, -3, -2]].mean(axis=(0, 2)) < 7)
        assert difference[2:23, -1].max() <= 2
        assert difference[-1, 6:-7].mean() < 5
        assert difference[[5, 22], 27:47].mean() < 4


@pytest.mark.parametrize("state", ("hover", "pressed"))
def test_close_highlight_and_lip_match_native_colors(qt_app, state):
    import numpy as np

    expected, glass = face_region(caption_reference("aero"), "aero", state, 2)
    face = caption_pixels(REPO / "aero/aurorae/theme", "close", state, "aero", glass.resize(expected.size))
    # Compare the straight part of both bands, between the rounded corners.
    band = (7, 27, 67, 29)
    error = np.abs(np.asarray(face.crop(band), dtype=int) - np.asarray(expected.crop(band), dtype=int))
    assert error.max() <= 2


@pytest.mark.parametrize("large", [False, True], ids=["96dpi", "144dpi"])
def test_close_bevel_retains_glass_transparency_in_each_state(qt_app, large):
    from test_aero_imported_art import render
    from test_caption_states_reference import caption_reference, face_region

    asset = REPO / "aero/aurorae/theme" / ("close-large.svg" if large else "close.svg")
    width, height = (75, 30) if large else (49, 20)
    for state in generator.AURORAE_STATES:
        button = render(asset.read_bytes(), (width, height), state + "-center")
        # BUTTONACTIVECLOSE's lower rim runs to the seam with Maximize (alpha 169) and its outer end is rounded.
        corner = button.getpixel((0 if large else width - 1, height - 1))
        lower_rim = button.getpixel((width // 2, height - 1))
        glowing = not large and state.startswith("hover")
        if large and state == "deactivated":
            assert corner == lower_rim
        elif large and state == "active":
            # The square join has a translucent lower highlight in the VM mattes.
            assert 188 <= corner[3] <= 192
        elif glowing:
            # The settled hover of the 96-DPI recording lights the glass outside the rounded end from
            # (109, 141, 175) to (165, 136, 146): the glow's 41% there.
            # #FF805E through the premultiplied raster's rounding.
            assert corner == (255, 129, 95, 105)
        else:
            assert corner[3] == 0
        top = button.getpixel((width // 2, 0))
        assert min(top[:3]) >= 248
        if state in ("active", "hover", "pressed"):
            assert top == (252, 252, 252, 255)
        if large and state in ("hover", "pressed"):
            # Both interaction states share the warm bottom reflection in the 144-DPI capture.
            expected, _ = face_region(caption_reference("aero"), "aero", state, 2)
            assert lower_rim == (*expected.getpixel((width // 2, height - 1)), 255)
            continue
        red, green, blue, alpha = lower_rim
        if glowing:
            # The glow's 73% over the rim's 66%, or an inactive window's 50%; the hover glow tests pin the
            # colours the recording shows.
            assert alpha == {"hover": 232, "hover-inactive": 220}[state]
            continue
        assert max(red, green, blue) - min(red, green, blue) < 5
        if large and state == "active":
            assert 193 <= alpha <= 199
        else:
            assert 80 <= alpha <= 180


@pytest.mark.parametrize(
    ("kind", "width", "large", "outer_radius"),
    [
        # The atlas cells turn their outline about a centre five columns in, on row 15 of 20.
        ("minimize", 29, False, 5),
        ("close", 49, False, 5),
        ("minimize", 30, True, 7.85 / 1.5),
        ("close", 50, True, 4.5 / 1.5),
    ],
)
def test_caption_lower_corner_keeps_its_circular_rim_when_enlarged(qt_app, kind, width, large, outer_radius):
    import numpy as np
    from test_aero_imported_art import render

    suffix = "-large" if large else ""
    asset = REPO / f"aero/aurorae/theme/{kind}{suffix}.svg"
    scale = 16
    alpha = np.asarray(render(asset.read_bytes(), (width * scale, 20 * scale), "active-center"))[:, :, 3]
    side = int(scale * outer_radius)
    # Sample the outer edge around the quarter circle and leave one sample
    # either side of the boundary for the renderer's antialiasing.
    y, x = np.indices((side, side))
    distance = np.hypot((x + 0.5) / scale - outer_radius, (y + 0.5) / scale)
    if kind == "close":
        alpha = alpha[:, ::-1]
    corner = alpha[-side:, :side]
    assert np.all(corner[distance < outer_radius - 1 / scale] > 40)
    rim = (distance > outer_radius - 0.6) & (distance < outer_radius - 0.125)
    if not large:
        assert np.all((160 <= corner[rim]) & (corner[rim] <= 175))
    assert np.all(corner[distance > outer_radius + 1 / scale] <= 4)


@pytest.mark.parametrize("state_index", range(8))
def test_optional_commands_have_distinct_visible_symbols_in_each_state(qt_app, state_index):
    import xml.etree.ElementTree as ET

    from PIL import ImageChops

    masks = set()
    theme = REPO / "aero/aurorae/theme"
    for name in ("help", "shade", "keepabove", "keepbelow", "alldesktops"):
        tree = ET.parse(theme / f"{name}.svg").getroot()
        size = int(tree.get("width")), int(tree.get("height"))
        group = tree.findall("{*}g")[state_index]
        x = state_index * (generator.palette.BUTTON_WIDTHS["maximize"] + generator.GAP)
        area = (x, 0, x + generator.palette.BUTTON_WIDTHS["maximize"], size[1])
        face = over_glass(rendered(ET.tostring(tree, encoding="unicode"), size)).crop(area)
        group.remove(group[-1])
        background = over_glass(rendered(ET.tostring(tree, encoding="unicode"), size)).crop(area)
        mask = ImageChops.difference(face, background).convert("L").point(lambda value: 255 if value > 2 else 0)
        assert mask.histogram()[255] >= 12, name
        masks.add(mask.tobytes())
    assert len(masks) == 5


@pytest.mark.parametrize(("kind", "columns"), [("minimize", [2, 3]), ("close", [44, 45])])
def test_hot_highlight_reaches_the_rounded_end_on_row_17(qt_app, kind, columns):
    import numpy as np

    recorded, drawn = restored_face(kind, SETTLED_HOVER, "hover-center")
    assert np.abs(drawn - recorded)[17, columns].max() <= 6


@pytest.mark.parametrize(("kind", "x", "rgb"), [("minimize", 4, (134, 155, 172)), ("close", 44, (175, 150, 109))])
def test_pressed_highlight_reaches_the_rounded_end_on_row_17(qt_app, kind, x, rgb):
    from test_aero_imported_art import render

    width = RECORDED_CELLS[kind][0]
    button = render(generator.button_svg(kind).encode(), (width, 20), "pressed-center")
    assert max(abs(a - b) for a, b in zip(button.getpixel((x, 17))[:3], rgb, strict=True)) <= 3


@pytest.mark.parametrize("kind", ["minimize", "maximize", "close", "restore"])
def test_hover_spills_onto_the_first_three_glass_rows_and_fades_toward_the_seam(qt_app, kind):
    import numpy as np
    from test_aero_imported_art import render

    width, first, last = RECORDED_CELLS[kind]
    top = 19 if kind == "restore" else 22
    region = (0, top, last - first, top + 3)
    rest = recorded_cell(kind, 0).crop(region).convert("RGBA")
    hot = recorded_cell(kind, SETTLED_HOVER).crop(region).convert("RGB")
    halo = render(generator.button_svg(kind).encode(), (width + 24, 44), "hover-glow")
    rest.alpha_composite(halo.crop((12 + first, 32, 12 + last, 35)))
    assert (
        np.abs(np.asarray(rest.convert("RGB"), dtype=int) - np.asarray(hot))[:, [1, width // 2, last - first - 2]].max()
        <= 6
    )


def test_gtk4_hot_caption_casts_a_blue_shadow_and_hot_close_casts_a_warm_shadow(tmp_path):
    spec = importlib.util.spec_from_file_location("gtk_caption", REPO / "aero/gtk/caption.py")
    gtk_caption = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gtk_caption)
    css = gtk_caption.caption_css(tmp_path, True)
    for kind, colour in (("maximize", "#60D2FF"), ("close", "#FF805E")):
        selector = f"headerbar windowcontrols button.{kind}:hover"
        hover = css.split(selector, 1)[1].split("}", 1)[0]
        assert "box-shadow:" in hover and colour in hover


@pytest.mark.parametrize(("kind", "column", "rgb"), [("minimize", 1, (35, 74, 97)), ("close", 46, (101, 59, 37))])
def test_row_17_highlight_ends_in_the_dark_inner_line(qt_app, kind, column, rgb):
    recorded, drawn = restored_face(kind, SETTLED_HOVER, "hover-center")
    assert tuple(recorded[17, column]) == rgb
    assert abs(drawn[17, column] - recorded[17, column]).max() <= 6


@pytest.mark.parametrize(("frame", "element"), [(0, "active-center"), (SETTLED_HOVER, "hover-center")])
def test_close_cross_uses_the_maximize_silver_ramp_from_white_to_218(qt_app, frame, element):
    recorded, drawn = restored_face("close", frame, element)
    rows = range(5, 13)
    columns = [21, 22, 23, 24, 24, 23, 22, 21]
    silver = [[level] * 3 for level in (255, 255, 255, 240, 232, 227, 222, 218)]
    assert recorded[rows, columns].tolist() == silver
    assert drawn[rows, columns].tolist() == silver


def test_close_cross_has_slate_end_caps_at_columns_19_and_29(qt_app):
    recorded, drawn = restored_face("close", 0, "active-center")
    ends = ([5, 5, 12, 12], [19, 29, 19, 29])
    slate = [[83, 86, 102]] * 4
    assert recorded[ends].tolist() == slate
    assert drawn[ends].tolist() == slate


@pytest.fixture(scope="module")
def gtk_caption():
    spec = importlib.util.spec_from_file_location("gtk_caption", REPO / "aero/gtk/caption.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("state", "column"),
    [
        ("active", ["#020304", "#d1d1d2", *["#0a0f14"] * 26, "#949698", "#121417"]),
        ("inactive", ["#010203", "#9c9d9e", *["#040709"] * 26, "#919393", "#0f1111"]),
    ],
)
def test_gtk_frame_top_at_96_dpi_is_two_outer_lines_26_rows_of_glass_and_two_client_lines(
    qt_app, gtk_caption, state, column
):
    from PySide6.QtCore import QByteArray
    from PySide6.QtGui import QColor, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    renderer = QSvgRenderer(QByteArray(gtk_caption.frame_slice_svg(state, 96).encode()))
    image = QImage(renderer.defaultSize(), QImage.Format_RGB32)
    image.fill(QColor("black"))
    painter = QPainter(image)
    renderer.render(painter)
    painter.end()
    assert (image.width(), image.height()) == (8 + 16 + 8, 30 + 16 + 8)
    painted = [image.pixelColor(8, row).getRgb()[:3] for row in range(30)]
    expected = [QColor(colour).getRgb()[:3] for colour in column]
    assert (
        max(abs(a - b) for one, other in zip(painted, expected, strict=True) for a, b in zip(one, other, strict=True))
        <= 4
    )


def test_gtk_frame_keeps_the_client_joint_dark_because_gtk4_smears_it_along_the_stretched_line(qt_app, gtk_caption):
    from PySide6.QtCore import QByteArray
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    renderer = QSvgRenderer(QByteArray(gtk_caption.frame_slice_svg("active", 96).encode()))
    image = QImage(renderer.defaultSize(), QImage.Format_RGB32)
    image.fill("black")
    with QPainter(image) as painter:
        renderer.render(painter)
    joint, line = (image.pixelColor(7, row).green() for row in (46, 45))
    assert joint - line <= 24


@pytest.mark.parametrize("gtk4", [False, True], ids=["gtk3", "gtk4"])
def test_gtk_title_glow_is_no_brighter_behind_an_inactive_title_than_3_of_5_layers(gtk_caption, tmp_path, gtk4):
    css = gtk_caption.caption_css(tmp_path, gtk4)
    titles = css.split(".title {")[1:]
    glows = [body.split("text-shadow: ", 1)[1].split(";", 1)[0] for body in titles if "text-shadow" in body]
    layer = f"0 0 {11 if gtk4 else 7}px white"
    assert glows[-2:] == [", ".join([layer] * 5), ", ".join([layer] * 3)]


@pytest.mark.parametrize("gtk4", [False, True], ids=["gtk3", "gtk4"])
def test_gtk_restored_caption_at_96_dpi_leaves_its_30_rows_to_the_frame_image(gtk_caption, tmp_path, gtk4):
    css = gtk_caption.caption_css(tmp_path, gtk4)
    header = css.rsplit("> headerbar.titlebar:backdrop {", 1)[1].split("}", 1)[0]
    borders = "0 6px 8px 8px" if gtk4 else "0 8px 8px 8px"
    frame = css[css.rindex(f"border-width: {borders};") :].split("}", 1)[0]
    # GTK 4 clips the caption to the padding box, which reaches Close's edge.
    assert ("padding: 0 2px 0 0;" in css) == gtk4
    assert "background: none;" in header
    assert "box-shadow: none;" in header
    assert "min-height: 30px;" in header
    assert "border-bottom: none;" in header
    assert " 30 8 8 8 stretch;" in frame
    assert "border-image-width: 30px 8px 8px 8px;" in frame


def test_gtk4_restored_caption_at_96_dpi_keeps_an_undimmed_black_title_and_ends_close_two_pixels_into_the_border(
    gtk_caption, tmp_path
):
    css = gtk_caption.caption_css(tmp_path, True)
    title = css[css.rindex("headerbar.titlebar .title {") :].split("}", 1)[0]
    controls = css[css.rindex("> headerbar.titlebar windowcontrols {") :].split("}", 1)[0]
    assert "color: #000000;" in title
    assert "filter: none;" in title
    assert "transform: translateX(2px);" in controls


def test_gtk3_restored_caption_at_96_dpi_starts_faces_on_row_1_and_ends_close_two_pixels_into_the_border(
    gtk_caption, tmp_path
):
    css = gtk_caption.caption_css(tmp_path, False)
    title = css[css.rindex("headerbar.titlebar .title {") :].split("}", 1)[0]
    header = css.rsplit("> headerbar.titlebar:backdrop {", 1)[1].split("}", 1)[0]
    assert "filter" not in title
    assert "margin-right: -2px;" in header
    assert "headerbar button.titlebutton { margin-top: 1px; margin-bottom: 9px; }" in css


@pytest.mark.parametrize("gtk4", [False, True], ids=["gtk3", "gtk4"])
@pytest.mark.parametrize("state", ["active", "inactive"])
def test_gtk_frame_at_96_dpi_lights_both_corners_and_its_sides_to_row_109_of_358(gtk_caption, tmp_path, gtk4, state):
    css = gtk_caption.caption_css(tmp_path, gtk4)
    lights = ", ".join(
        gtk_caption.scaled_graphic(tmp_path if gtk4 else tmp_path.parent, f"{name}-{state}")
        for name in ("glow-left", "glow-right", "reflection", "reflection")
    )
    assert lights in css
    assert "224px 224px, 224px 224px, 6px calc(24.75% + 20.595px), 6px calc(24.75% + 20.595px)" in css
    assert round(0.2475 * 358 + 20.595) == 109
