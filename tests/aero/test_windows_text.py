"""The library behind the Windows 7 text smoothing option, preloaded into programs that draw text with FreeType."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SOURCE = REPO / "runtime/aero/text/windows-text.c"
SELAWIK = next((REPO / "runtime").rglob("selawk.ttf")).parent
INK_LEVELS = {0, 36, 73, 111, 153, 197, 255}

# pycairo reaches FreeType through libraries Python loads privately, as PySide's programs do.
DRAW = """
import cairo, json, sys
antialias, size, hint = sys.argv[1], int(sys.argv[2]), sys.argv[3]
surface = cairo.ImageSurface(cairo.FORMAT_RGB24, 400, 60)
context = cairo.Context(surface)
context.set_source_rgb(1, 1, 1)
context.paint()
context.set_source_rgb(0, 0, 0)
options = cairo.FontOptions()
options.set_antialias(getattr(cairo, f"ANTIALIAS_{antialias}"))
options.set_subpixel_order(cairo.SUBPIXEL_ORDER_RGB)
options.set_hint_style(getattr(cairo, f"HINT_STYLE_{hint}"))
options.set_hint_metrics(cairo.HINT_METRICS_ON)
context.set_font_options(options)
context.select_font_face("Selawik")
context.set_font_size(size)
context.move_to(5, 40)
context.show_text("Hamburgefonstiv Wil")
surface.flush()
print(json.dumps({"pixels": bytes(surface.get_data()).hex(), "advance": context.text_extents("First")[4]}))
"""


@pytest.fixture(scope="module")
def library(tmp_path_factory):
    built = tmp_path_factory.mktemp("windows-text") / "libchicago95windowstext.so"
    flags = subprocess.check_output(["pkg-config", "--cflags", "freetype2"], text=True).split()
    subprocess.run(
        ["cc", "-Wall", "-Wextra", "-Werror", "-O2", "-shared", "-fPIC", *flags, SOURCE, "-o", built], check=True
    )
    return built


@pytest.fixture(scope="module")
def drawn(library, tmp_path_factory):
    folder = tmp_path_factory.mktemp("fonts")
    fonts = folder / "fonts.conf"
    fonts.write_text(f"<fontconfig><dir>{SELAWIK}</dir><cachedir>{folder}/cache</cachedir></fontconfig>")

    def draw(antialias, size=12, hint="SLIGHT", preload=True):
        environment = {**os.environ, "FONTCONFIG_FILE": str(fonts)}
        environment.pop("LD_PRELOAD", None)
        if preload:
            environment["LD_PRELOAD"] = str(library)
        shown = subprocess.run(
            [sys.executable, "-c", DRAW, antialias, str(size), hint],
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        assert (shown.returncode, shown.stderr) == (0, "")
        return json.loads(shown.stdout)

    return draw


def channels(drawing):
    pixels = bytes.fromhex(drawing["pixels"])
    return {255 - level for index, level in enumerate(pixels) if index % 4 != 3}


def test_the_library_brings_no_freetype_of_its_own_into_a_program(library):
    needed = subprocess.check_output(["readelf", "-d", library], text=True)
    assert "freetype" not in needed


def test_a_program_without_freetype_runs_as_before(library):
    shown = subprocess.run(
        ["/bin/echo", "hello"],
        env={**os.environ, "LD_PRELOAD": str(library)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert (shown.returncode, shown.stdout, shown.stderr) == (0, "hello\n", "")


def test_black_and_white_text_is_drawn_as_without_the_library(drawn):
    assert drawn("NONE") == drawn("NONE", preload=False)


def test_unhinted_text_keeps_its_fractional_widths(drawn):
    assert drawn("SUBPIXEL", hint="NONE")["advance"] == drawn("SUBPIXEL", hint="NONE", preload=False)["advance"]


def test_grey_text_stays_without_colour(drawn):
    pixels = bytes.fromhex(drawn("GRAY")["pixels"])
    assert all(pixels[at] == pixels[at + 1] == pixels[at + 2] for at in range(0, len(pixels), 4))


@pytest.mark.parametrize("size", (12, 16, 32))
def test_coloured_text_has_the_seven_ink_levels_windows_7_draws(drawn, size):
    assert channels(drawn("SUBPIXEL", size)) == INK_LEVELS


def test_coloured_text_without_the_library_has_more_than_seven_levels(drawn):
    assert len(channels(drawn("SUBPIXEL", preload=False))) > len(INK_LEVELS)


def test_hinted_text_advances_by_the_black_and_white_widths(drawn):
    assert drawn("SUBPIXEL")["advance"] == drawn("NONE", hint="FULL", preload=False)["advance"]
