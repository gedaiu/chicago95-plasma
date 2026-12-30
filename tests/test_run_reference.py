"""Our Run dialog: with its frame and title it is 347x163, as the 1995 original's, and it is compared with the
guests' own Run dialogs; Setup installs it with the originals' keys.
"""

import numpy as np
import pytest
from conftest import REPO
from reference import qimage_to_pil, screenshot
from test_install import dry_run_log, kwriteconfig

SIZE = (347, 163)
LIGHT, FACE = (223, 223, 223), (192, 192, 192)


@pytest.fixture(scope="module")
def ours(qt_app, tmp_path_factory):
    import chicago95ui
    from aurorae_model import build_theme
    from conftest import load_script
    from showcase import themed

    chicago95ui.DECORATION = build_theme(tmp_path_factory.mktemp("aurorae-1995"), "1995")
    run = load_script("chicago95-run")
    with themed(qt_app, "1995"):
        dialog = run.RunDialog({"style": "1995", "osName": "Windows"}, [], [], history=[])
        dialog.show()
        qt_app.processEvents()
        image = qimage_to_pil(dialog.grab().toImage())
        dialog.close()
    image.save(tmp_path_factory.getbasetemp() / "ours-run-1995.png")
    return image


def without_light(image):
    mapped = image.copy()
    pixels = mapped.load()
    for x in range(mapped.width):
        for y in range(mapped.height):
            if pixels[x, y] == LIGHT:
                pixels[x, y] = FACE
    return mapped


def test_the_dialog_is_347_by_163_like_the_original(ours):
    assert ours.size == SIZE


def test_setup_installs_run_with_its_place_above_the_taskbar_and_the_originals_keys(tmp_path):
    log = dry_run_log(tmp_path, "--components=startmenu", "--screen=1280x1024@1")
    files = log.replace(str(tmp_path), "~")
    assert "lib/chicago95aerobutton.py -> ~/.local/lib/chicago95/chicago95aerobutton.py" in files
    assert "data/run/aero-down.svg -> ~/.local/share/chicago95/run/aero-down.svg" in files

    assert (
        "bin/chicago95-run -> ~/.local/bin/chicago95-run" in files,
        "would: write kwin rule [chicago95-run]" in log,
        "would: kwriteconfig6 --file kglobalshortcutsrc --group services --group chicago95-run.desktop "
        "--key _launch Meta+R" in log,
        "would: kwriteconfig6 --file kglobalshortcutsrc --group services --group chicago95-startmenu.desktop "
        "--key _launch Ctrl+Esc" in log,
        "--group chicago95-showdesktop.desktop --key _launch Meta+D\tMeta+M" in log,
        "--group thunar.desktop --key _launch Meta+E" in log,
        kwriteconfig(
            "kwinrc",
            "ModifierOnlyShortcuts",
            "Meta",
            "org.kde.kglobalaccel,/component/chicago95_startmenu_desktop,org.kde.kglobalaccel.Component,invokeShortcut,_launch",
        )
        in log,
    ) == (True, True, True, True, True, True, True)


@pytest.mark.parametrize(("scale", "height"), [("1", 163), ("1.25", 160)])
def test_setup_measures_the_windows_98_run_dialog_at_the_selected_scale(tmp_path, scale, height):
    from chicago95appliers import run_window_height
    from chicago95setup import Setup

    setup = Setup(
        {"WIDGET_STYLE": "classic", "START_MENU_STYLE": "1998", "SCALE": scale},
        repo=REPO,
        home=tmp_path,
        environment={},
    )
    assert run_window_height(setup) == height


@pytest.mark.parametrize("edition", ["win95-osr2-run", "win98-se-run"])
def test_classic_run_controls_match_guest_geometry(ours, edition):
    native = screenshot(edition)
    assert native.size == ours.size
    # The combo box and buttons share a layout on 95 and 98. Compare their
    # outlines separately from focus, the text cursor and the selected font.
    actual = without_light(ours)
    for band in ((57, 82, 332, 84), (57, 100, 332, 103), (93, 124, 333, 127), (93, 144, 333, 147)):
        assert actual.crop(band).tobytes() == native.crop(band).tobytes(), (edition, band)


@pytest.mark.parametrize(("style", "guest"), [("2000", "win2000-pro"), ("2001", "xp-sp3-classic")])
def test_nt_classic_run_matches_guest(qt_app, tmp_path, monkeypatch, style, guest):
    import chicago95ui
    from aurorae_model import build_theme
    from conftest import load_script
    from showcase import themed

    native = screenshot(guest + "-run")
    monkeypatch.setattr(chicago95ui, "DECORATION", build_theme(tmp_path, style))
    with themed(qt_app, style):
        dialog = load_script("chicago95-run").RunDialog({"style": style, "widgetStyle": "classic"}, [], [], [])
        image = qimage_to_pil(dialog.grab().toImage())
        dialog.close()
    assert image.size == native.size
    # XP's dialog stretches the icon to 33 rows.
    icon = (14, 40, 46, 73)
    assert image.crop(icon).tobytes() == native.crop(icon).tobytes()
    for x in (75, 190, 266):
        for y in (81, 82, 83, 84, 100, 101, 102, 103):
            assert image.getpixel((x, y)) == native.getpixel((x, y)), (x, y)
    for x in (190, 266):
        for y in (135, 136, 137, 156, 157, 158, 159):
            assert image.getpixel((x, y)) == native.getpixel((x, y)), (x, y)


@pytest.mark.parametrize(("style", "guest"), [("2000", "win2000-pro"), ("2001", "xp-sp3-classic")])
def test_nt_classic_run_insertion_caret_starts_at_column_63_like_the_guest(qt_app, tmp_path, monkeypatch, style, guest):
    import chicago95ui
    from aurorae_model import build_theme
    from conftest import load_script
    from reference import LOOK_2000_KDEGLOBALS, installed_look

    monkeypatch.setattr(chicago95ui, "DECORATION", build_theme(tmp_path, style))
    with installed_look(qt_app, f"[StartMenu]\nstyle={style}\n[Look]\nbevel=2000\n", LOOK_2000_KDEGLOBALS):
        dialog = load_script("chicago95-run").RunDialog({"style": style, "widgetStyle": "classic"}, [], [], [])
        dialog.show()
        dialog.activateWindow()
        qt_app.processEvents()
        image = qimage_to_pil(dialog.grab().toImage())
        dialog.close()
    # The white of the empty field between its bevel and the history button, with the caret in it.
    field = (59, 84, 90, 100)
    assert image.crop(field).tobytes() == screenshot(guest + "-run").crop(field).tobytes()


def test_luna_run_insertion_caret_stands_on_column_63_and_rows_92_to_104_like_the_guest(qt_app):
    from conftest import load_script
    from showcase import themed

    flash_time = qt_app.cursorFlashTime()
    # A caret that never blinks is in every grab, whatever blink phase earlier tests left behind.
    qt_app.setCursorFlashTime(0)
    with themed(qt_app, "luna"):
        dialog = load_script("chicago95-run").RunDialog({"style": "luna", "osName": "Windows"}, [], [], history=[])
        dialog.show()
        dialog.activateWindow()
        dialog.field.lineEdit().setFocus()
        qt_app.processEvents()
        image = qimage_to_pil(dialog.grab().toImage())
        dialog.close()
    qt_app.setCursorFlashTime(flash_time)
    # Our dialog is the guest's client area, which starts at 3,29 of the capture: the white of the empty field
    # between its border and the drop button, with the caret in it.
    field = (59, 91, 93, 108)
    ours = tuple(edge - offset for edge, offset in zip(field, (3, 29, 3, 29), strict=True))
    assert image.crop(ours).tobytes() == screenshot("themes/winxp/run").crop(field).tobytes()


def test_gdi_blend_truncates_each_channel_of_0a246a_to_a6caf0_over_305_columns():
    import chicago95ui
    from PySide6.QtGui import QColor

    row = chicago95ui.gdi_blend_row(QColor("#0a246a"), QColor("#a6caf0"), 305)

    # Columns 3 to 6 and 307 of the XP Classic guest's Run caption.
    assert [row.pixelColor(column, 0).name() for column in (0, 1, 2, 3, 304)] == [
        "#0a246a",
        "#0a246a",
        "#0b256a",
        "#0b256b",
        "#a5c9ef",
    ]


def test_xp_classic_run_caption_blends_from_column_3_to_the_help_button_at_column_308_like_the_guest(
    qt_app, tmp_path, monkeypatch
):
    import chicago95ui
    from aurorae_model import build_theme
    from conftest import load_script
    from reference import LOOK_2000_KDEGLOBALS, installed_look

    monkeypatch.setattr(chicago95ui, "DECORATION", build_theme(tmp_path, "2001"))
    with installed_look(qt_app, "[StartMenu]\nstyle=2001\n[Look]\nbevel=2000\n", LOOK_2000_KDEGLOBALS):
        dialog = load_script("chicago95-run").RunDialog({"style": "2001", "widgetStyle": "classic"}, [], [], [])
        dialog.show()
        dialog.activateWindow()
        qt_app.processEvents()
        image = qimage_to_pil(dialog.grab().toImage())
        dialog.close()
    # The title's first row, above the caption and its buttons.
    blend = (3, 3, 344, 4)
    assert image.crop(blend).tobytes() == screenshot("xp-sp3-classic-run").crop(blend).tobytes()


def test_classic_run_hourglass_matches_96_and_120_dpi_guests(ours):
    icon = ours.crop((14, 40, 46, 72))
    for guest in ("win95-osr2-run", "win98-se-run"):
        assert icon.tobytes() == screenshot(guest).crop((14, 40, 46, 72)).tobytes()
    for guest in ("win95-osr2", "win98-se"):
        assert icon.tobytes() == screenshot(guest + "-120dpi-run-icon").tobytes()


@pytest.mark.parametrize("guest", ["xp-sp3", "xp-sp3-classic"])
def test_xp_run_svg_at_120_dpi_matches_the_sp3_guest(qt_app, guest):
    from conftest import REPO
    from PIL import Image, ImageChops, ImageStat
    from PySide6.QtCore import QSize
    from PySide6.QtGui import QIcon, QImage

    native = screenshot(guest + "-120dpi-run-icon")
    icon = QIcon(str(REPO / "data/run/xp-run.svg")).pixmap(QSize(32, 32), 1.25)
    assert icon.width() == icon.height() == 40
    pixels = icon.toImage().convertToFormat(QImage.Format_RGBA8888)
    rgba = Image.frombytes("RGBA", (40, 40), bytes(pixels.constBits()))
    actual = Image.new("RGBA", rgba.size, native.getpixel((0, 0)) + (255,))
    actual.alpha_composite(rgba)
    diff = ImageChops.difference(actual.convert("RGB"), native)
    # Exclude the empty top and bottom margins of the native 40-pixel icon.
    assert max(ImageStat.Stat(diff.crop((0, 8, 39, 32))).mean) < 25


def test_windows_98_run_help_button_is_the_guests_21_by_19_face_two_pixels_left_of_close_at_120_dpi(tmp_path):
    import subprocess
    import sys

    from PIL import Image
    from reference import REFERENCES, sixteen_colours

    folder = REFERENCES / "themes" / "win98"
    with Image.open(folder / "run" / "120dpi-empty.png") as capture:
        native = capture.convert("RGB")
    output = tmp_path / "run.png"
    subprocess.run(
        [
            sys.executable,
            str(REPO.parent / "tests/visual/render_properties.py"),
            str(folder / "manifest.json"),
            "run-empty",
            str(output),
            *(str(length) for length in native.size),
            "1.25",
        ],
        check=True,
        timeout=60,
    )
    with Image.open(output) as rendered:
        ours = sixteen_colours(rendered)
    # The help face on columns 411-431 and rows 5-23, with the title's two columns to the close button.
    button = (411, 5, 434, 24)

    assert ours.crop(button).tobytes() == native.crop(button).tobytes()


@pytest.fixture(scope="module")
def aero_run_difference(qt_app):
    """Channel differences between our Run dialog with "regedit" typed and the Windows 7 guest's, per pixel."""
    import chicago95ui
    from conftest import load_script
    from showcase import installed_look

    flash_time = qt_app.cursorFlashTime()
    qt_app.setCursorFlashTime(0)
    with installed_look(qt_app, "[StartMenu]\nstyle=aero\n[Look]\nwidgetStyle=aero\n", ""):
        chicago95ui.apply_style(qt_app)
        settings = {"style": "aero", "widgetStyle": "aero", "osName": "Windows"}
        dialog = load_script("chicago95-run").RunDialog(settings, [], [], history=[])
        dialog.show()
        dialog.activateWindow()
        dialog.field.lineEdit().setText("regedit")
        dialog.field.lineEdit().setFocus()
        qt_app.processEvents()
        image = qimage_to_pil(dialog.grab().toImage())
        dialog.close()
    chicago95ui.apply_style(qt_app)
    qt_app.setCursorFlashTime(flash_time)
    pairs = (np.asarray(source.convert("RGB")).astype(int) for source in (image, screenshot("themes/win7/run")))
    ours, native = pairs
    return np.abs(ours - native).max(2)


@pytest.mark.parametrize(
    ("columns", "rows"),
    (((12, 44), (21, 53)), ((63, 383), (69, 72)), ((63, 383), (89, 92))),
    ids=("icon", "field-top-and-caret-top", "field-bottom"),
)
def test_aero_run_has_0_wrong_pixels_outside_its_lettering_at_96_dpi(aero_run_difference, columns, rows):
    assert aero_run_difference[slice(*rows), slice(*columns)].max() == 0
