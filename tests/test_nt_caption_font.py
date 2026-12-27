"""Windows XP sets a caption in Trebuchet, grid-fitted across the pixel as well as up it."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from fontTools.ttLib import TTFont
from PIL import ImageFont

REPO = Path(__file__).resolve().parents[1] / "runtime"
GENERATOR = REPO / "setup/make_nt_caption_font.py"
TREBUCHET = Path("~/.local/share/fonts/Chicago95/WindowsXP/trebucbd.ttf").expanduser()


@pytest.fixture(scope="module")
def caption(tmp_path_factory):
    if not TREBUCHET.is_file():
        pytest.skip("Import the VM fonts with setup/import-windows-nt-fonts.py")
    font = tmp_path_factory.mktemp("caption") / "Caption-96-Bold.ttf"
    subprocess.run([sys.executable, GENERATOR, TREBUCHET, font], check=True)
    return font


def test_builds_no_font_from_a_file_that_is_not_a_font(tmp_path):
    source = tmp_path / "trebucbd.ttf"
    source.write_bytes(b"not a font")
    result = subprocess.run(
        [sys.executable, GENERATOR, source, tmp_path / "caption.ttf"], check=False, capture_output=True, text=True
    )
    assert (result.returncode, (tmp_path / "caption.ttf").exists()) == (2, False)
    assert "not a font" in result.stderr


def test_carries_no_hinting_program_of_its_own(caption):
    with TTFont(caption) as font:
        assert not {"fpgm", "prep", "cvt "} & set(font.keys())


def test_letter_n_stands_on_two_solid_stems_with_an_eight_pixel_advance(caption):
    font = ImageFont.truetype(str(caption), 13)
    mask = font.getmask("n")
    width, height = mask.size
    rows = [[mask[y * width + x] for x in range(width)] for y in range(height)]
    inked = [x for x in range(width) if any(row[x] for row in rows)]
    assert [row[inked[0] : inked[-1] + 1] for row in rows[-4:]] == [[255, 255, 0, 0, 255, 255]] * 4
    assert font.getlength("n") == 8


def test_names_its_family_apart_from_trebuchet(caption):
    with TTFont(caption) as font:
        assert font["name"].getDebugName(1) == "Chicago95 Windows XP Caption 96 DPI"


def test_xp_import_copies_arial_bold_italic_for_the_welcome_screen_when_the_folder_has_it(tmp_path):
    fonts = TREBUCHET.parent
    if not TREBUCHET.is_file():
        pytest.skip("Import the VM fonts with setup/import-windows-nt-fonts.py")
    source = tmp_path / "Fonts"
    source.mkdir()
    for name in ("tahoma.ttf", "tahomabd.ttf", "trebuc.ttf", "trebucbd.ttf"):
        (source / name).write_bytes((fonts / name).read_bytes())
    (source / "ARIALBI.TTF").write_bytes((fonts / "arial.ttf").read_bytes())
    data = tmp_path / "data"
    subprocess.run(
        [sys.executable, REPO / "setup/import-windows-nt-fonts.py", "xp", source],
        check=True,
        env={**os.environ, "XDG_DATA_HOME": str(data)},
        capture_output=True,
    )
    assert (data / "fonts/Chicago95/WindowsXP/arialbi.ttf").is_file()


def import_windows_7(tmp_path, **extra):
    source = tmp_path / "Fonts"
    source.mkdir()
    for name in ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf"):
        (source / name).write_bytes((REPO / "sddm/Chicago95Plasma/fonts/selawik/selawk.ttf").read_bytes())
    for name, font in extra.items():
        (source / f"{name.lower()}.ttf").unlink(missing_ok=True)
        (source / f"{name}.TTF").write_bytes(font.read_bytes())
    data = tmp_path / "data"
    subprocess.run(
        [sys.executable, REPO / "setup/import-windows-nt-fonts.py", "7", source],
        check=True,
        env={**os.environ, "XDG_DATA_HOME": str(data)},
        capture_output=True,
    )
    return data / "fonts/Chicago95/Windows7/MS-Sans-Serif-96-Regular.ttf"


def test_windows_7_import_succeeds_without_microsoft_sans_serif_and_tahoma(tmp_path):
    stock_font = import_windows_7(tmp_path)
    assert not stock_font.exists()
    assert not stock_font.with_name("Tahoma-96-Regular.ttf").exists()


def test_windows_7_stock_font_stands_eleven_pixels_over_the_baseline_and_two_under_it(tmp_path, segoe):
    with TTFont(import_windows_7(tmp_path, MICROSS=segoe)) as font:
        pixel = font["head"].unitsPerEm / 11
        assert (
            font["name"].getDebugName(1),
            font["hhea"].ascent / pixel,
            round(-font["hhea"].descent / pixel, 2),
            font["hhea"].lineGap,
        ) == ("Chicago95 Windows 7 MS Sans Serif", 11, 2, 0)


@pytest.fixture
def segoe():
    source = TREBUCHET.parent.parent / "Windows7/segoeui.ttf"
    if not source.is_file():
        pytest.skip("Import the VM fonts with setup/import-windows-nt-fonts.py")
    return source


@pytest.mark.parametrize(
    ("replaced", "name", "family", "size"),
    [
        ("MICROSS", "MS-Sans-Serif-96-Regular.ttf", "Chicago95 Windows 7 MS Sans Serif", 11),
        ("SEGOEUI", "Segoe-UI-96-Regular.ttf", "Chicago95 Windows 7 Segoe UI", 12),
        ("TAHOMA", "Tahoma-96-Regular.ttf", "Chicago95 Windows 7 Tahoma", 11),
    ],
)
def test_windows_7_dialog_font_spaces_letters_by_the_whole_pixels_windows_gives_them(
    tmp_path, segoe, replaced, name, family, size
):
    folder = import_windows_7(tmp_path, **{replaced: segoe}).parent
    with TTFont(segoe) as original, TTFont(folder / name) as font:
        pixel = font["head"].unitsPerEm / size
        letters = [original.getBestCmap()[ord(letter)] for letter in "SampleFirst"]
        windows = [original["hdmx"].hdmx[size][glyph] for glyph in letters]
        assert [round(font["hmtx"][glyph][0] / pixel, 2) for glyph in letters] == windows
        assert font["name"].getDebugName(1) == family
        assert "GPOS" not in font


@pytest.mark.parametrize(
    ("replaced", "name", "size", "pixels_left"),
    [("SEGOEUI", "Segoe-UI-96-Regular.ttf", 12, 0), ("TAHOMA", "Tahoma-96-Regular.ttf", 11, 0.5)],
)
def test_only_the_dialog_tahoma_stands_half_a_pixel_left_as_windows_7_draws_it(
    tmp_path, segoe, replaced, name, size, pixels_left
):
    folder = import_windows_7(tmp_path, **{replaced: segoe}).parent
    with TTFont(segoe) as original, TTFont(folder / name) as font:
        glyph = original.getBestCmap()[ord("n")]
        moved = original["glyf"][glyph].xMin - font["glyf"][glyph].xMin
        assert moved == round(pixels_left * font["head"].unitsPerEm / size)
        assert font["hmtx"][glyph][1] == font["glyf"][glyph].xMin
