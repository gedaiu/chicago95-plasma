from runpy import run_path

from conftest import REPO
from fontTools.pens.pointInsidePen import PointInsidePen

glyph_outline = run_path(str(REPO / "setup/font_strikes.py"))["glyph_outline"]


def test_stroke_outline_preserves_hole_diagonal_contact_and_bold_advance():
    # A ring and a detached dot that touches its corner. The strike stores
    # one column of eight bits for each scanline of this four-pixel-wide glyph.
    rows = ("1110", "1010", "1110", "0001")
    strike = bytearray(122)
    strike[95] = 65
    strike[118:122] = bytes((4, 0, 122, 0))
    strike.extend(int(row.ljust(8, "0"), 2) for row in rows)
    for bold in (False, True):
        glyph, metrics = glyph_outline(strike, 65, 4, 4, 64, bold)
        assert metrics == ((4 + bold) * 64, 0)
        # Regular has an outside contour, a counter, and a separate dot.
        if not bold:
            assert glyph.numberOfContours == 3
        for y, row in enumerate(rows):
            for x in range(5):
                expected = (x < 4 and row[x] == "1") or (bold and x > 0 and row[x - 1] == "1")
                pen = PointInsidePen(None, ((x + 0.5) * 64, (3.5 - y) * 64))
                glyph.draw(pen, None)
                assert pen.getResult() == expected


def test_blank_glyph_keeps_its_advance():
    strike = bytearray(123)
    strike[95] = 32
    strike[118:122] = bytes((4, 0, 122, 0))
    glyph, metrics = glyph_outline(strike, 32, 1, 1, 64, False)
    assert glyph.numberOfContours == 0
    assert metrics == (256, 0)


def test_xp_field_strike_has_the_six_pixel_bullet_on_an_eight_pixel_advance(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    import pytest
    from fontTools.ttLib import TTFont

    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    tahoma = data / "fonts/Chicago95/WindowsXP/tahoma.ttf"
    if not tahoma.is_file():
        pytest.skip("Import the VM fonts with setup/import-windows-nt-fonts.py")
    strike = tmp_path / "Tahoma-120-Regular.ttf"
    subprocess.run([sys.executable, REPO / "setup/make_nt_field_font.py", tahoma, strike], check=True)
    with TTFont(strike) as font:
        bullet = font.getBestCmap()[0x25CF]
        glyphs = font.getGlyphSet()
        pixel = 64

        def inked(x, y):
            pen = PointInsidePen(glyphs, ((x + 0.5) * pixel, (y + 0.5) * pixel))
            glyphs[bullet].draw(pen)
            return pen.getResult()

        rows = ["".join("#" if inked(x, y) else "." for x in range(8)) for y in range(7, -1, -1)]
        assert (font["name"].getDebugName(1), font["hmtx"][bullet][0], rows) == (
            "Chicago95 Windows XP Tahoma 120 DPI",
            8 * pixel,
            ["........", "..####..", ".######.", ".######.", ".######.", ".######.", "..####..", "........"],
        )


def test_xp_96_dpi_field_strike_has_the_five_pixel_bullet_on_a_seven_pixel_advance(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    import pytest
    from fontTools.ttLib import TTFont

    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    tahoma = data / "fonts/Chicago95/WindowsXP/tahoma.ttf"
    if not tahoma.is_file():
        pytest.skip("Import the VM fonts with setup/import-windows-nt-fonts.py")
    strike = tmp_path / "Tahoma-96-Regular.ttf"
    subprocess.run([sys.executable, REPO / "setup/make_nt_field_font.py", tahoma, strike, "field-96"], check=True)
    with TTFont(strike) as font:
        bullet = font.getBestCmap()[0x25CF]
        glyphs = font.getGlyphSet()
        pixel = 64

        def inked(x, y):
            pen = PointInsidePen(glyphs, ((x + 0.5) * pixel, (y + 0.5) * pixel))
            glyphs[bullet].draw(pen)
            return pen.getResult()

        rows = ["".join("#" if inked(x, y) else "." for x in range(7)) for y in range(6, -1, -1)]
        assert (
            font["name"].getDebugName(1),
            font["head"].unitsPerEm,
            font["hhea"].ascent,
            font["hhea"].descent,
            font["hmtx"][bullet][0],
            rows,
        ) == (
            "Chicago95 Windows XP Tahoma 96 DPI",
            11 * pixel,
            11 * pixel,
            -2 * pixel,
            7 * pixel,
            [".......", "..###..", ".#####.", ".#####.", ".#####.", "..###..", "......."],
        )


def test_xp_96_dpi_caption_strike_is_the_bold_face_of_the_field_strike_family(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    import pytest
    from fontTools.ttLib import TTFont

    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    tahoma = data / "fonts/Chicago95/WindowsXP/tahomabd.ttf"
    if not tahoma.is_file():
        pytest.skip("Import the VM fonts with setup/import-windows-nt-fonts.py")
    strike = tmp_path / "Tahoma-96-Bold.ttf"
    subprocess.run([sys.executable, REPO / "setup/make_nt_field_font.py", tahoma, strike, "caption-96"], check=True)
    with TTFont(strike) as font:
        assert (
            font["name"].getDebugName(1),
            font["name"].getDebugName(2),
            font["OS/2"].usWeightClass,
            font["hmtx"][font.getBestCmap()[ord("o")]][0],
        ) == ("Chicago95 Windows XP Tahoma 96 DPI", "Bold", 700, 7 * 64)


def test_xp_menu_strike_draws_tahoma_fourteen_pixels_high_with_a_ten_pixel_capital(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    import pytest
    from fontTools.ttLib import TTFont

    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    tahoma = data / "fonts/Chicago95/WindowsXP/tahoma.ttf"
    if not tahoma.is_file():
        pytest.skip("Import the VM fonts with setup/import-windows-nt-fonts.py")
    strike = tmp_path / "Menu-120-Regular.ttf"
    subprocess.run([sys.executable, REPO / "setup/make_nt_field_font.py", tahoma, strike, "menu"], check=True)
    with TTFont(strike) as font:
        capital = font.getBestCmap()[ord("F")]
        glyphs = font.getGlyphSet()
        pixel = 64

        def inked(x, y):
            pen = PointInsidePen(glyphs, ((x + 0.5) * pixel, (y + 0.5) * pixel))
            glyphs[capital].draw(pen)
            return pen.getResult()

        rows = ["".join("#" if inked(x, y) else "." for x in range(8)) for y in range(10, -1, -1)]
        assert (font["name"].getDebugName(1), rows) == (
            "Chicago95 Windows XP Menu 120 DPI",
            [
                "........",
                "######..",
                "#.......",
                "#.......",
                "#.......",
                "######..",
                "#.......",
                "#.......",
                "#.......",
                "#.......",
                "#.......",
            ],
        )


def test_xp_menu_strike_keeps_gdi_bearings_of_v_and_y_and_the_measured_bowl_of_g(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    import pytest
    from fontTools.ttLib import TTFont

    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    tahoma = data / "fonts/Chicago95/WindowsXP/tahoma.ttf"
    if not tahoma.is_file():
        pytest.skip("Import the VM fonts with setup/import-windows-nt-fonts.py")
    strike = tmp_path / "Menu-120-Regular.ttf"
    subprocess.run([sys.executable, REPO / "setup/make_nt_field_font.py", tahoma, strike, "menu"], check=True)
    with TTFont(strike) as font:
        glyphs = font.getGlyphSet()
        names = font.getBestCmap()
        pixel = 64

        def row(character, y, columns):
            def inked(x):
                pen = PointInsidePen(glyphs, ((x + 0.5) * pixel, (y + 0.5) * pixel))
                glyphs[names[ord(character)]].draw(pen)
                return pen.getResult()

            return "".join("#" if inked(x) else "." for x in range(-1, columns))

        # The desktop menus of the 2000 and XP guests ("Active Desktop", "Arrange Icons By") show these rows.
        assert (row("v", 7, 7), row("y", 7, 7), row("g", 0, 7)) == (".#.....#", ".#.....#", "...###.#")
