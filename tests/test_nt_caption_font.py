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
# XP's own greys for 0 to 16 of a pixel's 16 samples, read off five guest captures: light lettering, then its shadow.
LIGHT_LEVELS = {0, 104, 124, 140, 154, 167, 178, 189, 199, 208, 217, 225, 233, 240, 248, 255}
SHADOW_LEVELS = {0, 14, 23, 31, 39, 48, 57, 65, 77, 89, 100, 114, 132, 151, 179, 255}
LETTERS = "Log On to Windows Please wait... Controls"
TREBUCHET = Path("~/.local/share/fonts/Chicago95/WindowsXP/trebucbd.ttf").expanduser()


def make_font(folder, *shade):
    if not TREBUCHET.is_file():
        pytest.skip("Import the VM fonts with setup/import-windows-nt-fonts.py")
    font = folder / "Caption-96-Bold.ttf"
    subprocess.run([sys.executable, GENERATOR, TREBUCHET, font, *shade], check=True)
    return font


@pytest.fixture(scope="module")
def caption(tmp_path_factory):
    return make_font(tmp_path_factory.mktemp("caption"))


@pytest.fixture(scope="module")
def shadow(tmp_path_factory):
    return make_font(tmp_path_factory.mktemp("shadow"), "shadow")


def levels(font, size):
    return set(ImageFont.truetype(str(font), size).getmask(LETTERS))


def test_builds_no_font_from_a_file_that_is_not_a_font(tmp_path):
    source = tmp_path / "trebucbd.ttf"
    source.write_bytes(b"not a font")
    result = subprocess.run(
        [sys.executable, GENERATOR, source, tmp_path / "caption.ttf"], check=False, capture_output=True, text=True
    )
    assert (result.returncode, (tmp_path / "caption.ttf").exists()) == (2, False)
    assert "not a font" in result.stderr


def test_refuses_a_shade_other_than_the_shadow(tmp_path):
    result = subprocess.run(
        [sys.executable, GENERATOR, TREBUCHET, tmp_path / "caption.ttf", "glow"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert (result.returncode, (tmp_path / "caption.ttf").exists()) == (2, False)


def test_caption_at_13_pixels_has_only_the_greys_windows_xp_gives_light_lettering(caption):
    assert levels(caption, 13) == LIGHT_LEVELS


def test_shadow_at_13_pixels_has_only_the_greys_windows_xp_gives_dark_lettering(shadow):
    assert levels(shadow, 13) == SHADOW_LEVELS


# GTK asks for slight hinting, which runs no program of a font: it takes the picture of the letter the font carries.
DRAW_AS_GTK = """
import cairo, sys
family, letters, size = sys.argv[1:]
surface = cairo.ImageSurface(cairo.FORMAT_A8, 400, 40)
context = cairo.Context(surface)
options = cairo.FontOptions()
options.set_antialias(cairo.ANTIALIAS_GRAY)
options.set_hint_style(cairo.HINT_STYLE_SLIGHT)
context.set_font_options(options)
context.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
context.set_font_size(float(size))
context.move_to(5, 20)
context.show_text(letters)
surface.flush()
print(*sorted(set(bytes(surface.get_data()))))
"""


def levels_in_gtk(font, folder, family, size):
    rules = folder / "fonts.conf"
    rules.write_text(f"<fontconfig><dir>{font.parent}</dir><cachedir>{folder}/cache</cachedir></fontconfig>")
    shown = subprocess.check_output(
        [sys.executable, "-c", DRAW_AS_GTK, family, LETTERS, str(size)],
        env={**os.environ, "FONTCONFIG_FILE": str(rules)},
        text=True,
    )
    return {int(level) for level in shown.split()}


def test_caption_and_shadow_have_the_same_windows_xp_greys_in_gtk(caption, shadow, tmp_path):
    family = "Chicago95 Windows XP Caption{} 96 DPI"
    assert levels_in_gtk(caption, tmp_path, family.format(""), 13) == LIGHT_LEVELS
    assert levels_in_gtk(shadow, tmp_path, family.format(" Shadow"), 13) == SHADOW_LEVELS


def test_caption_in_gtk_is_smooth_at_another_size(caption, tmp_path):
    assert len(levels_in_gtk(caption, tmp_path, "Chicago95 Windows XP Caption 96 DPI", 20)) > 100


@pytest.mark.parametrize("size", [12, 14, 16, 20, 26])
def test_caption_and_shadow_keep_the_same_smooth_outline_at_every_other_size(caption, shadow, size):
    drawn, cast = (ImageFont.truetype(str(font), size).getmask(LETTERS) for font in (caption, shadow))
    assert bytes(drawn) == bytes(cast)
    assert len(set(drawn)) > 100


def test_letter_n_stands_on_two_solid_stems_with_an_eight_pixel_advance(caption):
    font = ImageFont.truetype(str(caption), 13)
    mask = font.getmask("n")
    width, height = mask.size
    rows = [[mask[y * width + x] for x in range(width)] for y in range(height)]
    inked = [x for x in range(width) if any(row[x] for row in rows)]
    assert [row[inked[0] : inked[-1] + 1] for row in rows[-4:]] == [[255, 255, 0, 0, 255, 255]] * 4
    assert font.getlength("n") == 8


def test_caption_and_shadow_have_families_apart_from_trebuchet(caption, shadow):
    families = []
    for path in (caption, shadow):
        with TTFont(path) as font:
            families.append(font["name"].getDebugName(1))
    assert families == ["Chicago95 Windows XP Caption 96 DPI", "Chicago95 Windows XP Caption Shadow 96 DPI"]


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
    imported = {path.name for path in (data / "fonts/Chicago95/WindowsXP").iterdir()}
    assert imported >= {"arialbi.ttf", "Caption-96-Bold.ttf", "Caption-Shadow-96-Bold.ttf"}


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
