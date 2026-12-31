import pytest
from conftest import load_script
from PIL import ImageChops
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QProgressBar, QTabWidget

from .luna_tools_support import CLASSIC_BEVEL_COLOURS, grab_picture, hex_rgb, save_preview

FACE = "#ECE9D8"


@pytest.fixture
def control_panel(luna_look):
    return load_script("chicago95-control-panel")


@pytest.fixture
def window(control_panel, tmp_path):
    actions = control_panel.Actions(
        start_process=lambda program, arguments: None,
        run_setup=lambda parent, command: None,
        show_message=lambda parent, title, text: None,
        ask_to_apply=lambda parent: "cancel",
    )
    panel = control_panel.ControlPanel(settings_path=tmp_path / "setup.conf", actions=actions)
    panel.resize(700, 520)
    panel.show()
    yield panel
    panel.close()


@pytest.fixture
def picture(window):
    image = grab_picture(window)
    save_preview("controlpanel", image)
    return image


def colours_of(image):
    return {colour for _count, colour in image.getcolors(maxcolors=1 << 22)}


def test_luna_window_chrome_is_the_xp_one(control_panel):
    names = [
        type(part).__name__ if not isinstance(part, type) else part.__name__ for part in control_panel.window_chrome()
    ]
    assert names[:5] == ["LunaHeaderBand", "LunaToolbarButton", "LunaStatusBar", "LunaStatusPane", "LunaLogoBox"]


def test_classic_look_keeps_the_classic_window_chrome(qt_app):
    chrome = load_script("chicago95-control-panel").window_chrome()
    assert [part.__name__ for part in chrome[:5]] == [
        "HeaderBand",
        "ToolbarButton",
        "ClassicStatusBar",
        "StatusPane",
        "LogoBox",
    ]


@pytest.fixture
def xp_window(control_panel, tmp_path):
    settings = tmp_path / "xp.conf"
    settings.write_text("LOOK=luna\n")
    panel = control_panel.ControlPanel(settings_path=settings)
    panel.resize(800, 574)
    panel.show()
    yield panel
    panel.close()


def test_menu_toolbar_and_address_occupy_rows_0_24_64_and_end_at_86(xp_window):
    header = xp_window.header
    bands = (xp_window.menu_bar, xp_window.toolbar, xp_window.address_bar)
    geometry = [(band.mapTo(header, band.rect().topLeft()).y(), band.height()) for band in bands]
    assert (header.devicePixelRatioF(), geometry, header.height(), xp_window.centralWidget().y()) == (
        1,
        [(0, 22), (24, 38), (64, 22)],
        86,
        86,
    )


def test_rows_48_49_and_88_89_are_d8d2bd_then_white(xp_window):
    image = grab_picture(xp_window)
    dark, white = hex_rgb("#D8D2BD"), hex_rgb("#FFFFFF")
    rows = [[image.getpixel((x, y - 26)) for x in range(800)] for y in (48, 49, 88, 89)]
    assert rows == [[dark] * 761 + [white] + [dark] * 38, [white] * 800, [dark] * 800, [white] * 800]


def test_toolbar_dividers_at_164_and_316_and_logo_box_at_761(xp_window):
    image = grab_picture(xp_window)
    divider = hex_rgb("#CAC6AF")
    assert [[y for y in range(50, 88) if image.getpixel((x, y - 26)) == divider] for x in (164, 316)] == [
        list(range(52, 87)),
        list(range(52, 87)),
    ]


def test_menu_flag_covers_columns_771_to_790_and_rows_1_to_19(xp_window):
    box = grab_picture(xp_window).crop((761, 0, 800, 22))
    assert ImageChops.invert(box).getbbox() == (10, 1, 30, 20)


def test_search_and_folders_captions_start_at_199_and_271_on_row_64(xp_window):
    image = grab_picture(xp_window)
    starts = []
    for left, right in ((196, 235), (269, 313)):
        ink = [(x, y) for x in range(left, right) for y in range(52, 85) if image.getpixel((x, y - 26)) == (0, 0, 0)]
        columns, rows = zip(*ink, strict=True)
        starts.append((min(columns), min(rows)))
    assert starts == [(199, 64), (271, 64)]


def test_address_caption_occupies_header_rows_70_to_78(xp_window):
    image = grab_picture(xp_window)
    rows = [y for y in range(64, 86) for x in range(49) if max(image.getpixel((x, y))) < 150]
    assert (min(rows), max(rows)) == (70, 78)


def test_control_panel_crumb_starts_at_72_and_dropdown_plate_at_726(xp_window):
    image = grab_picture(xp_window)
    crumb = [x for x in range(69, 150) for y in range(69, 81) if image.getpixel((x, y)) == (0, 0, 0)]
    plate = [x for x in range(718, 742) if image.getpixel((x, 74))[2] - image.getpixel((x, 74))[0] > 50]
    assert (min(crumb), min(plate, default=None), max(plate, default=None)) == (72, 726, 740)


def test_go_icon_occupies_columns_749_to_766(xp_window):
    image = grab_picture(xp_window)
    columns = [
        x
        for x in range(743, 777)
        for y in range(64, 86)
        for red, green, blue in [image.getpixel((x, y))]
        if green - max(red, blue) > 35
    ]
    assert (min(columns), max(columns)) == (749, 766)


def test_go_text_starts_at_column_772_and_occupies_header_rows_71_to_78(xp_window):
    image = grab_picture(xp_window)
    ink = [(x, y) for x in range(768, 800) for y in range(64, 86) if max(image.getpixel((x, y))) < 150]
    columns, rows = zip(*ink, strict=True)
    assert (min(columns), sorted(set(rows))) == (772, list(range(71, 79)))


def test_row_111_has_the_cdcabb_shadow_around_the_694_pixel_address_field(xp_window):
    image = grab_picture(xp_window)
    shadow = hex_rgb("#CDCABB")
    assert [image.getpixel((x, 85)) for x in range(800)] == [shadow] * 49 + [hex_rgb("#7F9DB9")] * 694 + [shadow] * 57


def test_status_bar_edges_draw_no_classic_bevel_colours(window):
    image = grab_picture(window.statusBar())
    edge = {image.getpixel((x, y)) for x in (1, 2, image.width // 2) for y in range(image.height)}
    assert edge & (CLASSIC_BEVEL_COLOURS - {(0xC0, 0xC0, 0xC0)}) == set()


def test_status_bar_is_xp_face_under_the_959385_top_line_of_the_guests_console(window, picture):
    status = window.statusBar()
    image = grab_picture(status)
    assert [image.getpixel((200, 0)), image.getpixel((200, 10))] == [hex_rgb("#959385"), hex_rgb(FACE)]


def test_status_bar_keeps_the_three_panes(window):
    assert len(window.status_panes) == 3


def test_toolbar_buttons_show_colour_icons_with_no_grip_and_rounded_light_hover(window):
    button = window.toolbar_buttons["Back"]
    assert (button.autoRaise(), button.iconSize().width()) == (True, 24)


def test_logo_box_is_white_with_the_flag(window):
    image = grab_picture(window.logo_box)
    colours = colours_of(image)
    assert (image.getpixel((1, 1)), len(colours) > 20) == (hex_rgb("#FFFFFF"), True)


def test_menu_bar_uses_the_luna_style(window):
    assert type(window.menu_bar.style()).__name__ == "LunaStyle"


def test_progress_bar_is_a_plain_progress_bar_under_luna(control_panel):
    bar = control_panel.window_chrome().progress_bar()
    assert type(bar) is not control_panel.ClassicProgressBar and isinstance(bar, QProgressBar)


def test_property_sheet_tabs_are_a_tab_widget_under_luna(control_panel, qt_app):
    assert control_panel.window_chrome().tab_control is QTabWidget


def test_appearance_preview_is_the_luna_mock_with_xp_title_rows(control_panel, qt_app):
    preview = control_panel.window_chrome().appearance_preview()
    preview.show_colors("#000080", "#808080", "#004E98", "luna")
    image = grab_picture(preview)
    save_preview("appearance-preview", image)
    active = preview.ACTIVE
    red, green, blue = image.getpixel((active.left() + 120, active.top() + 2))
    assert (blue > 200 and red < 100 and green > 90, (0, 0, 128) in colours_of(image)) == (True, False)


def test_appearance_preview_close_button_is_the_luna_red(control_panel, qt_app):
    preview = control_panel.window_chrome().appearance_preview()
    preview.show_colors("#000080", "#808080", "#004E98", "luna")
    image = grab_picture(preview)
    box = preview.ACTIVE
    reds = [image.getpixel((x, box.top() + 11)) for x in range(box.right() - 24, box.right() - 4)]
    assert any(red > 180 and green < 110 for red, green, _blue in reds)


def test_appearance_message_text_fits_above_its_ok_button(qt_app):
    from chicago95lunacontrolpanel import PREVIEW_TITLE_HEIGHT, LunaAppearancePreview
    from PySide6.QtGui import QFont, QFontMetrics

    message = LunaAppearancePreview.MESSAGE
    text_bottom = message.top() + PREVIEW_TITLE_HEIGHT + 6 + QFontMetrics(QFont("Tahoma", 8)).height()
    button_top = message.bottom() - 30
    assert text_bottom < button_top


@pytest.mark.parametrize(("scale", "look"), [(1.25, None), (1.5, None), (1, "2001")])
def test_native_sheet_look_of_luna_at_a_scale(control_panel, monkeypatch, scale, look):
    monkeypatch.setattr(control_panel.chicago95ui, "window_scale", lambda *_: scale)
    assert control_panel.native_sheet_look({"LOOK": "luna"}) == look


def test_selection_veil_leaves_white_clear_and_covers_red_with_half_of_the_highlight(control_panel):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor, QPainter, QPixmap

    picture = QPixmap(2, 1)
    picture.fill(Qt.white)
    painter = QPainter(picture)
    painter.fillRect(1, 0, 1, 1, QColor("#FF0000"))
    painter.drawPixmap(0, 0, control_panel.selection_veil(picture.copy(), QColor("#0000FF")))
    painter.end()
    image = picture.toImage()

    assert image.pixelColor(0, 0).getRgb()[:3] == (255, 255, 255)
    assert image.pixelColor(1, 0).getRgb()[:3] == pytest.approx((127, 0, 128), abs=1)


def test_message_box_at_96_dpi_has_a_75x23_ok_button_and_a_32_pixel_warning_sign(control_panel, monkeypatch):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QMessageBox, QWidget

    monkeypatch.setattr(control_panel.chicago95ui, "window_scale", lambda *_: 1)
    parent, seen = QWidget(), []

    def look_at_the_box():
        box = QApplication.activeModalWidget()
        button = box.button(QMessageBox.Ok)
        seen.append((button.width(), button.height(), box.iconPixmap().width(), box.font().family()))
        box.done(0)

    QTimer.singleShot(0, look_at_the_box)
    control_panel.show_message(parent, "Blank Screen Saver", "This screen saver has no options that you can set.")
    assert seen == [(75, 23, 32, "Tahoma")]


@pytest.mark.parametrize("folder", ["", "48x48/status"])
def test_status_bitmap_is_none_when_the_theme_has_no_32_pixel_one(control_panel, tmp_path, monkeypatch, folder):
    (tmp_path / "Theme" / folder).mkdir(parents=True)
    monkeypatch.setattr(control_panel.QIcon, "themeSearchPaths", lambda: [str(tmp_path)])
    monkeypatch.setattr(control_panel.QIcon, "themeName", lambda: "Theme")

    assert control_panel.status_bitmap("dialog-warning", 32) is None


def test_message_icon_keeps_the_colours_of_its_file_under_a_low_alpha(control_panel, tmp_path, monkeypatch):
    folder = tmp_path / "Theme/32x32/status"
    folder.mkdir(parents=True)
    faint = QImage(32, 32, QImage.Format_ARGB32)
    faint.fill(QColor(240, 240, 0, 15))
    faint.save(str(folder / "dialog-warning.png"))
    monkeypatch.setattr(control_panel.QIcon, "themeSearchPaths", lambda: [str(tmp_path)])
    monkeypatch.setattr(control_panel.QIcon, "themeName", lambda: "Theme")

    picture = control_panel.warning_picture(QColor(236, 233, 216)).toImage()

    # 240 * 15 // 255 is 14; Qt would have rounded the colour up to 15 first.
    assert picture.pixelColor(0, 0).getRgb()[:3] == (14 + 222, 14 + 219, 203)
