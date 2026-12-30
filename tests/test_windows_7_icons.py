"""The icons from the guest's own files, stored so that Qt draws them with Windows 7's own rounding."""

import importlib.util
import shutil
import subprocess
import sys

import numpy as np
import pytest
from conftest import REPO

ROOT = REPO.parent


def importer():
    path = ROOT / "tools/import-windows-7-icons.py"
    spec = importlib.util.spec_from_file_location("windows_7_icon_import", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_refuses_to_import_an_unknown_kind_named_wallpaper(tmp_path):
    command = [sys.executable, ROOT / "tools/import-windows-7-icons.py", "wallpaper", tmp_path, tmp_path / "output"]
    finished = subprocess.run(command, check=False, capture_output=True, text=True)
    assert finished.returncode == 1
    assert [kind for kind in importer().IMPORTERS if f"\n  {kind} " not in finished.stderr] == []
    assert not (tmp_path / "output").exists()


@pytest.mark.skipif(shutil.which("wrestool") is None, reason="needs wrestool from icoutils")
def test_refuses_a_file_that_holds_no_icon_group_195(tmp_path):
    library = tmp_path / "imageres.dll"
    library.write_bytes(b"MZ")
    with pytest.raises(SystemExit, match="holds no icon group 195"):
        importer().icon_frames(library, 195)


@pytest.mark.parametrize(
    ("colour", "alpha", "drawn"),
    ((127, 255, 126), (128, 255, 128), (89, 10, 2), (114, 10, 4), (176, 3, 2), (255, 255, 255), (200, 0, 0)),
)
def test_windows_multiplies_a_colour_by_its_alpha_with_three_roundings_down(colour, alpha, drawn):
    assert importer().windows_premultiplied(np.array([colour]), np.array([alpha])).tolist() == [drawn]


@pytest.mark.parametrize(("colour", "alpha", "level"), ((229, 10, 8), (148, 19, 11), (182, 251, 179), (200, 0, 0)))
def test_run_dialog_multiplies_a_colour_by_its_alpha_with_one_rounding_down(colour, alpha, level):
    pixels = np.array([[[colour, colour, colour, alpha]]])
    assert importer().premultiplied_once(pixels).tolist() == [[[level, level, level, alpha]]]


@pytest.mark.skipif(shutil.which("wrestool") is None, reason="needs wrestool from icoutils")
def test_refuses_a_theme_that_holds_no_check_box_image_508(tmp_path):
    (tmp_path / "aero.msstyles").write_bytes(b"MZ")
    with pytest.raises(SystemExit, match="holds no IMAGE resource 508"):
        importer().import_indicators(tmp_path, tmp_path)


@pytest.mark.skipif(shutil.which("wrestool") is None, reason="needs wrestool from icoutils")
def test_refuses_a_theme_that_holds_no_button_image_516(tmp_path):
    (tmp_path / "aero.msstyles").write_bytes(b"MZ")
    with pytest.raises(SystemExit, match="holds no IMAGE resource 516"):
        importer().import_controls(tmp_path, tmp_path)


@pytest.mark.skipif(shutil.which("wrestool") is None, reason="needs wrestool from icoutils")
def test_refuses_a_library_that_holds_no_administrator_shield_78(tmp_path):
    (tmp_path / "imageres.dll").write_bytes(b"MZ")
    with pytest.raises(SystemExit, match="holds no icon group 78"):
        importer().IMPORTERS["details"](tmp_path, tmp_path)


@pytest.mark.skipif(shutil.which("wrestool") is None, reason="needs wrestool from icoutils")
def test_refuses_a_theme_that_holds_no_taskbar_button_image_1014(tmp_path):
    (tmp_path / "aero.msstyles").write_bytes(b"MZ")
    with pytest.raises(SystemExit, match="holds no IMAGE resource 1014"):
        importer().IMPORTERS["task-button"](tmp_path, tmp_path)


@pytest.mark.skipif(shutil.which("wrestool") is None, reason="needs wrestool from icoutils")
@pytest.mark.parametrize(
    ("kind", "library", "bitmap"), (("navigation", "ExplorerFrame.dll", 280), ("monitor", "Display.dll", 116))
)
def test_refuses_a_library_that_holds_no_bitmap_of_the_kind(tmp_path, kind, library, bitmap):
    (tmp_path / library).write_bytes(b"MZ")
    with pytest.raises(SystemExit, match=f"{library} holds no 2 resource {bitmap}"):
        importer().IMPORTERS[kind](tmp_path, tmp_path)


def test_premultiplied_level_survives_storing_it_as_a_straight_colour():
    levels, alphas = (side.ravel() for side in np.meshgrid(np.arange(256), np.arange(1, 256)))
    levels, alphas = levels[levels <= alphas], alphas[levels <= alphas]
    straight = importer().from_premultiplied(np.stack([levels, levels, levels, alphas], axis=-1))[..., 0]
    np.testing.assert_array_equal((2 * straight * alphas + 255) // 510, levels)


def test_stored_colour_premultiplies_in_qt_to_the_level_windows_draws(qt_app):
    from PySide6.QtGui import QColor, QImage

    module = importer()
    colours, alphas = (side.ravel() for side in np.meshgrid(np.arange(0, 256, 5), np.arange(1, 256)))
    expected = module.windows_premultiplied(colours, alphas)
    stored = module.stored_colour(colours, alphas)
    image = QImage(len(colours), 1, QImage.Format_ARGB32)
    for x, (level, alpha) in enumerate(zip(stored.tolist(), alphas.tolist(), strict=True)):
        image.setPixelColor(x, 0, QColor(level, level, level, alpha))
    premultiplied = image.convertToFormat(QImage.Format_ARGB32_Premultiplied)
    drawn = np.frombuffer(premultiplied.constBits(), np.uint8).reshape(-1, 4)[:, 0]
    np.testing.assert_array_equal(drawn, expected)
