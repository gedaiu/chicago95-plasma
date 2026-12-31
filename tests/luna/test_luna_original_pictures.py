"""XP's own start button, flags, monitor and shut-down buttons at 100% scale, against the guest's captures; every other
scale keeps the drawings."""

import chicago95lunacontrolpanel as luna_explorer
import chicago95lunadialogs as luna_dialogs
import chicago95ui
import numpy as np
import pytest
from conftest import REPO, load_script
from PIL import Image
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap
from reference import qimage_to_pil, rgb565

from .test_luna_originals import importer
from .test_luna_taskbar import installed, qml_root, render  # noqa: F401 - fixtures

REFERENCES = REPO.parent / "tests/references/themes/winxp"
CAPTION_COLUMN = 33  # the lettering's shadow starts here
EXPLORER_WIDTH = 792
SHUT_DOWN_BUTTONS = {"stand_by": (55, 81), "turn_off": (141, 81), "restart": (226, 81)}


def levels(image):
    return np.asarray(image.convert("RGB")).astype(int)


def reference(name):
    with Image.open(REFERENCES / name) as image:
        return image.convert("RGB")


def painted(paint, width, height, ratio=1):
    image = QImage(round(width * ratio), round(height * ratio), QImage.Format_RGB32)
    image.setDevicePixelRatio(ratio)
    image.fill(Qt.white)
    with QPainter(image) as painter:
        paint(painter)
    return qimage_to_pil(image).convert("RGB")


@pytest.mark.parametrize(
    ("kind", "missing"),
    [("start", "BLUE_STARTBUTTON_BMP.png"), ("start-flag", "explorer.exe"), ("monitor", "themeui.dll")]
    + [("explorer-flag", "shell32.dll"), ("shut-down-flag", "msgina.dll")]
    + [("wallpaper-icons", "shell32.dll"), ("recycle-bin", "shell32.dll")],
)
def test_refuses_a_folder_without_the_file_a_picture_comes_from(kind, missing, tmp_path):
    with pytest.raises(SystemExit, match=f"holds no {missing}"):
        importer().IMPORTERS[kind](tmp_path, tmp_path)


@pytest.mark.parametrize("kind", ["wallpaper-icons", "recycle-bin", "monitor", "start-flag"])
def test_refuses_a_file_without_the_resource(kind, tmp_path):
    for name in ("shell32.dll", "shimgvw.dll", "themeui.dll", "explorer.exe"):
        (tmp_path / name).write_bytes(b"MZ")
    with pytest.raises(SystemExit, match="holds no"):
        importer().IMPORTERS[kind](tmp_path, tmp_path)


def test_solid_level_of_a_picture_viewer_icon_over_129_is_a_level_darker():
    icon = np.array([[[130, 129, 1, 255], [0, 0, 0, 9]]])

    assert importer().as_blended(icon, solid_lift=0).tolist() == [[[129, 129, 2, 255], [1, 1, 1, 9]]]


def test_start_bitmap_of_33_rows_loses_row_16_and_its_last_two():
    assert importer().start_rows().tolist() == [*range(16), *range(17, 31)]


def test_flag_level_is_rounded_and_one_higher_and_takes_its_alpha_along():
    flag = np.array([[[128, 129, 255, 255], [200, 0, 255, 100], [9, 9, 9, 0], [255, 255, 255, 1]]])

    assert importer().as_blended(flag).tolist() == [
        [[129, 129, 255, 255], [79, 1, 101, 101], [0, 0, 0, 0], [2, 2, 2, 2]]
    ]


@pytest.mark.parametrize(("held", "capture", "top"), [(False, "idle", 0), (True, "held-outside", 5)])
def test_start_button_is_the_guests_own_outside_its_lettering(  # noqa: PLR0913
    qt_app,
    qml_root,  # noqa: F811
    installed,  # noqa: F811
    tmp_path,
    held,
    capture,
    top,
):
    properties = {"held": held, "width": 98}
    strip = render(qt_app, qml_root, installed, tmp_path, "org.chicago95.start", "StartButton", 99, properties)
    image = levels(strip)
    native = levels(reference(f"taskbar/start-button/{capture}.png"))
    differs = np.abs(image[top:] - native[top:, :99]).max(axis=2)
    face = differs[:, :CAPTION_COLUMN]

    # The guest's Start menu throws its shadow on the first five rows of the held button.
    # No stored colour gives two pixels of the flag's top edge their level on both faces.
    assert (int((face > 0).sum()) <= 2, int(face.max()) <= 1, int(differs[10:20, 75:].max())) == (True, True, 0)


def test_turn_off_dialog_wears_the_guests_flag_with_its_trademark_at_100_percent(qt_app):
    commands = luna_dialogs.silent_commands("stand_by", "turn_off", "restart")
    image = qimage_to_pil(luna_dialogs.grab_image(luna_dialogs.TurnOffDialog(commands)))
    box = (265, 2, 313, 42)

    assert (levels(rgb565(image).crop(box)) == levels(reference("shutdown-96dpi.png").crop(box))).all()


@pytest.mark.parametrize("command", SHUT_DOWN_BUTTONS)
@pytest.mark.parametrize(("column", "state"), [(0, "idle"), (1, "hovered"), (2, "held")])
def test_shut_down_button_is_the_guests_own_in_each_state(qt_app, command, column, state):
    spec = next(spec for spec in luna_dialogs.TURN_OFF_SPECS if spec.command == command)
    row = list(SHUT_DOWN_BUTTONS).index(command)
    native = levels(reference("shutdown/button-states.png"))[row * 35 + 1 : row * 35 + 34, column * 35 + 1 :][:, :33]

    def paint(painter):
        painter.fillRect(0, 0, 33, 33, Qt.magenta)
        luna_dialogs.paint_original_power_button(painter, spec, state == "held", state == "hovered", True)

    image = levels(painted(paint, 33, 33))
    solid = (image != (255, 0, 255)).any(axis=2)
    # Windows starts with the keyboard on Stand By, so its first tile is already lit.
    lit_first = command == "stand_by" and state == "idle"
    assert (int((~solid).sum()) <= 16, bool((image[solid] == native[solid]).all())) == (True, not lit_first)


def test_disabled_stand_by_is_the_tenth_picture_of_the_strip(qt_app):
    strip = luna_dialogs.power_strip(luna_dialogs.TURN_OFF_STRIP)
    disabled = luna_dialogs.power_frame("stand_by", False, False, False)

    assert disabled == strip.copy(0, 9 * 32, 32, 32)


@pytest.mark.parametrize("ratio", [1, 1.5])
def test_explorer_corner_flag_is_the_guests_own_at_100_percent_only(qt_app, ratio):
    rows = luna_explorer.LUNA_EXPLORER_ROWS_96

    def paint(painter):
        luna_explorer.paint_luna_explorer_bands(painter, EXPLORER_WIDTH, rows)

    image = painted(paint, EXPLORER_WIDTH, rows.height, ratio)
    box = (753, 0, 792, 22)
    shown = image.crop(tuple(round(edge * ratio) for edge in box))
    native = reference("control-panel/end.png").crop(box).resize(shown.size, Image.Resampling.NEAREST)

    assert bool((levels(shown) == levels(native)).all()) == (ratio == 1)


@pytest.mark.parametrize("ratio", [1, 1.5])
def test_display_properties_monitor_is_the_guests_own_around_its_screen_at_100_percent_only(luna_look, ratio):
    control_panel = load_script("chicago95-control-panel")
    monitor = control_panel.MonitorPreview("#004e98", original=True)
    box = QRect(106, 45, 185, 163)
    native = levels(reference("display-properties/desktop.png"))[45:208, 106:291]
    image = levels(painted(lambda painter: monitor.render(painter, QPoint()), 185, 163, ratio))
    with Image.open(control_panel.control_panel_asset("native/winxp/monitor.png")) as picture:
        solid = np.asarray(picture.convert("RGBA"))[..., 3] == 255
    solid[17:129, 16:168] = False

    assert (monitor.size(), monitor.screen_rect()) == (box.size(), QRect(16, 17, 152, 112))
    if ratio == 1:
        assert (image[solid] == native[solid]).all()
    else:
        enlarged = np.asarray(Image.fromarray(native.astype(np.uint8)).resize(image.shape[1::-1], 0))
        assert (image != enlarged).any()


@pytest.mark.parametrize(
    ("size", "wanted", "shown"), [(4, 2, [1, 3]), (10, 4, [1, 3, 6, 8]), (3, 5, [0, 0, 1, 2, 2]), (4, 4, [0, 1, 2, 3])]
)
def test_squeezed_picture_shows_the_later_of_two_columns_and_rows_at_equal_distance(qt_app, size, wanted, shown):
    picture = QImage(size, size, QImage.Format_RGB32)
    for x in range(size):
        for y in range(size):
            picture.setPixelColor(x, y, QColor(x, y, 0))
    squeezed = chicago95ui.squeezed_picture(QPixmap.fromImage(picture), wanted, wanted).toImage()

    assert [squeezed.pixelColor(line, line).getRgb()[:2] for line in range(wanted)] == [(line, line) for line in shown]


def test_stretched_wallpaper_on_the_monitor_is_the_guests_miniature_pixel_for_pixel(luna_look):
    control_panel = load_script("chicago95-control-panel")
    monitor = control_panel.MonitorPreview("#004e98", original=True)
    monitor.show_desktop("#004e98", None, REPO / "data/wallpapers/Bliss.png", "stretch")
    image = painted(lambda painter: monitor.render(painter, QPoint()), 185, 163)

    assert (levels(image)[17:129, 16:168] == levels(reference("display-properties/desktop.png"))[62:174, 122:274]).all()


ICON_ROWS = {"none": 237, "picture": 254, "bitmap": 322}
SELECTED_ROW = 305
LUNA_HIGHLIGHT = "#316AC5"


@pytest.mark.parametrize(
    ("name", "row", "selected", "off_by"),
    [*((name, row, False, int(name != "none")) for name, row in ICON_ROWS.items()), ("bitmap", SELECTED_ROW, True, 1)],
)
def test_wallpaper_list_icon_is_the_guests_and_keeps_a_grey_shadow_when_selected(  # noqa: PLR0913
    luna_look, name, row, selected, off_by
):
    control_panel = load_script("chicago95-control-panel")
    icon = QPixmap(str(control_panel.control_panel_asset(f"native/winxp/wallpaper-{name}-16px.png")))
    if selected:
        icon = control_panel.selected_icon(icon, QColor(LUNA_HIGHLIGHT), QColor("white"))
    native = levels(reference("display-properties/desktop.png"))[row : row + 16, 27 : 27 + 16]
    image = levels(painted(lambda painter: painter.drawPixmap(0, 0, icon), 16, 16))

    assert np.abs(image - native).max() <= off_by


@pytest.mark.parametrize(
    ("capture", "name", "row", "highlight", "missed"),
    [
        ("winxp/display-properties/desktop.png", "bitmap", SELECTED_ROW, LUNA_HIGHLIGHT, 2),
        ("winxp-classic/display-properties/desktop.png", "none", ICON_ROWS["none"], "#0A246A", 0),
    ],
    ids=["Luna", "XP Classic"],
)
def test_selected_icon_misses_at_most_2_pixels_of_the_guests(luna_look, capture, name, row, highlight, missed):  # noqa: PLR0913
    control_panel = load_script("chicago95-control-panel")
    icon = QPixmap(str(control_panel.control_panel_asset(f"native/winxp/wallpaper-{name}-16px.png")))
    icon = control_panel.selected_icon(icon, QColor(highlight), QColor("white"))
    native = levels(reference(f"../{capture}"))[row : row + 16, 27 : 27 + 16]
    image = levels(painted(lambda painter: painter.drawPixmap(0, 0, icon), 16, 16))

    assert (image != native).any(axis=2).sum() <= missed


def test_recycle_bin_of_the_themes_sample_has_no_blue_edge_over_the_wallpaper(luna_look):
    control_panel = load_script("chicago95-control-panel")
    wallpaper = QPixmap(str(REPO / "data/wallpapers/Bliss.png"))
    sample = control_panel.chicago95ui.squeezed_picture(wallpaper, 347, 219)
    recycle_bin = QPixmap(str(control_panel.control_panel_asset("native/winxp-recycle-bin.png")))

    def paint(painter):
        painter.drawPixmap(0, 0, sample)
        left, top = control_panel.THEME_SAMPLE_BIN
        painter.drawPixmap(left - 5, top - 5, recycle_bin)  # the wallpaper starts five pixels into the sample

    image = levels(painted(paint, 347, 219))[176:216, 290:330]
    native = levels(reference("display-properties/themes.png"))[148 + 176 : 148 + 216, 26 + 290 : 26 + 330]

    assert np.abs(image - native).max() == 0
