"""Luna's own bitmaps at 100% scale: how they are imported, and that no other scale picks them."""

import importlib.util
import subprocess
import sys

import numpy as np
import pytest
from conftest import REPO
from PIL import Image, ImageChops
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from reference import qimage_to_pil

from .luna_model import build_luna_theme
from .luna_sprites import requires_sprites, sprite_dir

ROOT = REPO.parent
IMPORTER = ROOT / "tools/import-windows-xp-luna.py"
ORIGINALS = REPO / "luna/aurorae/originals"
CONTROL_ORIGINALS = REPO / "luna/lib/luna-originals"
PIECES_OF_TITLE = ("topleft", "top", "topright")
KINDS = ("minimize", "maximize", "restore", "close", "help")


def importer():
    spec = importlib.util.spec_from_file_location("windows_xp_luna_import", IMPORTER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_refuses_to_import_an_unknown_kind_named_wallpaper(tmp_path):
    command = [sys.executable, IMPORTER, "wallpaper", tmp_path, tmp_path / "output"]
    finished = subprocess.run(command, check=False, capture_output=True, text=True)

    assert finished.returncode == 1
    assert [kind for kind in importer().IMPORTERS if f"\n  {kind} " not in finished.stderr] == []
    assert not (tmp_path / "output").exists()


def test_refuses_a_folder_that_holds_no_caption_button_bitmap(tmp_path):
    with pytest.raises(SystemExit, match="holds no BLUE_CAPTIONBUTTON_BMP.png"):
        importer().import_captions(tmp_path, tmp_path)


def test_refuses_a_folder_that_holds_no_push_button_bitmap(tmp_path):
    with pytest.raises(SystemExit, match="holds no BLUE_BUTTON_BMP.png"):
        importer().import_controls(tmp_path, tmp_path)


def test_magenta_is_transparent_and_a_colour_is_multiplied_by_its_alpha_rounding_down(tmp_path):
    pixels = np.array([[(255, 0, 255, 255), (200, 100, 50, 153)]], dtype=np.uint8)
    Image.fromarray(pixels, "RGBA").save(tmp_path / "BLUE_SAMPLE_BMP.png")

    assert importer().bitmap(tmp_path, "SAMPLE").tolist() == [[[0, 0, 0, 0], [120, 60, 30, 153]]]


@pytest.mark.parametrize("level", [(119, 7), (1, 3), (0, 0), (238, 239)])
def test_stored_colour_multiplies_back_to_the_same_level_with_one_rounding(level):
    premultiplied, alpha = level
    pixels = np.array([[[premultiplied] * 3 + [alpha]]]) if premultiplied <= alpha else np.array([[[alpha] * 4]])
    stored = importer().straight(pixels)

    assert np.rint(stored[..., :3] * stored[..., 3:] / 255).tolist() == pixels[..., :3].tolist()


def test_hover_corner_keeps_the_resting_corner_under_it():
    faces = {"active": np.array([[[60, 60, 60, 128]]]), "hover": np.array([[[100, 90, 80, 128]]])}

    assert importer().as_shown("active", faces).tolist() == [[[60, 60, 60, 128]]]
    assert importer().as_shown("hover", faces).tolist() == [[[130, 120, 110, 192]]]


def test_clear_and_solid_pixels_keep_their_colours_on_any_title():
    clear, solid = np.array([[[0, 0, 0, 0]]]), np.array([[[9, 9, 9, 255]]])

    for shown in (clear, solid):
        assert (
            importer().settled(shown, np.array([[[0, 0, 0]]]), np.array([[[200, 200, 200]]])).tolist() == shown.tolist()
        )


def test_soft_corner_lands_on_the_level_windows_reaches_in_two_blends():
    first, second = np.array([[[60, 60, 60, 128]]]), np.array([[[100, 90, 80, 128]]])
    title = np.array([[[0, 85, 229]]])
    over = importer().over
    on_screen = over(over(np.append(title, [[[255]]], axis=2), first), second)[..., :3]
    settled = importer().settled(over(first, second), on_screen, title)

    assert over(np.append(title, [[[255]]], axis=2), settled)[..., :3].tolist() == on_screen.tolist()


CAPTURED_STATES = {"active": 0, "hover": 1, "pressed": 2}
CAPTURED_COLUMNS = {"minimize": 407, "maximize": 430, "close": 453}


@pytest.mark.parametrize("state", CAPTURED_STATES)
@pytest.mark.parametrize("kind", CAPTURED_COLUMNS)
def test_button_blends_onto_the_title_as_in_the_guests_capture(kind, state):
    """All but the last corner, where the guest's own title is a level off."""
    title = np.concatenate(
        [np.array(Image.open(ORIGINALS / f"frame-active-{piece}.png").convert("RGB")) for piece in PIECES_OF_TITLE],
        axis=1,
    )
    left, top = CAPTURED_COLUMNS[kind], 6
    button = np.array(Image.open(ORIGINALS / f"{kind}-{state}.png").convert("RGBA")).astype(int)
    button[..., :3] = np.rint(button[..., :3] * button[..., 3:] / 255)
    through = title[top : top + 21, left : left + 21] * (255 - button[..., 3:]) / 255
    shown = button[..., :3] + np.rint(through).astype(int)
    index, row = list(CAPTURED_COLUMNS).index(kind), CAPTURED_STATES[state]
    with Image.open(ROOT / "tests/references/themes/winxp/caption-states.png") as sheet:
        native = np.array(sheet.convert("RGB"))[21 * row : 21 * (row + 1), 1 + 21 * index : 22 + 21 * index].astype(int)

    differs = (shown != native).any(axis=2)
    differs[20, 20] = False
    assert differs.sum() == 0


@requires_sprites
@pytest.mark.parametrize(
    ("kind", "folder"),
    [("captions", ORIGINALS), ("frames", ORIGINALS), ("controls", CONTROL_ORIGINALS), ("panels", CONTROL_ORIGINALS)]
    + [("task-buttons", ROOT / "themes/luna/widgets/task-button/originals")],
)
def test_committed_pictures_equal_a_fresh_import(kind, folder, tmp_path):
    importer().IMPORTERS[kind](sprite_dir() / "images", tmp_path)

    assert {path.name: (folder / path.name).read_bytes() for path in tmp_path.iterdir()} == {
        path.name: path.read_bytes() for path in tmp_path.iterdir()
    }


@pytest.fixture(scope="module")
def theme(tmp_path_factory):
    return build_luna_theme(tmp_path_factory.mktemp("luna-originals"))


def drawn(path, element, width, height):
    image = QImage(width, height, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.white)
    painter = QPainter(image)
    QSvgRenderer(str(path)).render(painter, element, QRectF(0, 0, width, height))
    painter.end()
    return qimage_to_pil(image).convert("RGB")


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("state", ["active", "hover", "pressed", "deactivated", "hover-inactive"])
def test_21_by_22_button_is_windows_own_picture(theme, kind, state):
    with Image.open(ORIGINALS / f"{kind}-{state}.png") as original:
        expected = Image.new("RGBA", (21, 22), "white")
        expected.alpha_composite(original.convert("RGBA"), (0, 1))
    actual = drawn(theme / f"{kind}.svg", f"21-22-{state}-center", 21, 22)
    difference = np.abs(np.asarray(actual).astype(int) - np.asarray(expected.convert("RGB")))

    assert difference.max() <= 1


@pytest.mark.parametrize("kind", KINDS)
def test_button_of_any_other_size_keeps_the_drawing(theme, kind):
    markup = (theme / f"{kind}.svg").read_text()
    drawing = markup.partition('<g id="active-center"')[2].partition("</g>\n")[0]

    assert (drawing != "", "<image" in drawing) == (True, False)


PIECES = {
    "topleft": (28, 30),
    "top": (417, 30),
    "topright": (35, 30),
    "left": (28, 320),
    "right": (35, 320),
    "bottomleft": (28, 4),
    "bottom": (417, 4),
    "bottomright": (35, 4),
}


@pytest.mark.parametrize("state", ["active", "inactive"])
@pytest.mark.parametrize("piece", PIECES)
def test_frame_piece_of_any_length_is_windows_own_picture(theme, piece, state):
    width, height = PIECES[piece]
    named = f"{9999 if piece in ('top', 'bottom') else width}-{9999 if piece in ('left', 'right') else height}"
    with Image.open(ORIGINALS / f"frame-{state}-{piece}.png") as original:
        expected = Image.new("RGBA", (width, height), "white")
        expected.alpha_composite(original.convert("RGBA"), (width - original.width if piece == "right" else 0, 0))
    prefix = "decoration" if state == "active" else "decoration-inactive"
    actual = drawn(theme / "decoration.svg", f"{named}-{prefix}-{piece}", width, height)

    assert ImageChops.difference(actual, expected.convert("RGB")).getbbox() is None


@pytest.mark.parametrize("state", ["active", "inactive"])
def test_maximized_title_of_26_rows_is_windows_own_picture(theme, state):
    prefix = "decoration-maximized" if state == "active" else "decoration-maximized-inactive"
    with Image.open(ORIGINALS / f"frame-{state}-maximized.png") as original:
        expected = original.convert("RGB")
    actual = drawn(theme / "decoration.svg", f"9999-26-{prefix}-center", *expected.size)

    assert (expected.size, ImageChops.difference(actual, expected).getbbox()) == ((417, 26), None)


def test_frame_of_120_dpi_and_the_plain_frame_pieces_hold_no_picture(theme):
    drawing = (theme / "decoration.svg").read_text()
    plain = drawing.partition('<g id="decoration-topleft"')[2].partition('id="28-30-decoration-topleft"')[0]

    assert (plain != "", "<image" in plain) == (True, False)
    assert "<image" not in (theme / "decoration-120.svg").read_text()


@pytest.mark.parametrize("version", ["3.0", "4.0"])
def test_gtk_button_is_the_picture_at_100_percent_and_the_drawing_above(version):
    rules = (REPO / f"luna/gtk/Chicago95Luna/gtk-{version}/gtk.css").read_text()

    for kind in ("minimize", "maximize", "restore", "close"):
        assert f"{kind}-hover.png" in rules
        assert f"{kind}-hover@2.svg" in rules


def test_gtk_sheet_for_120_dpi_names_no_picture():
    command = [sys.executable, REPO / "luna/gtk/make_luna_gtk.py", "--titlebar", "--dpi", "120"]
    rules = subprocess.run(command, check=True, capture_output=True, text=True).stdout

    assert ("close-active" in rules, ".png" in rules) == (True, False)
