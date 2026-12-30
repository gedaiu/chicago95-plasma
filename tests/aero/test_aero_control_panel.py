"""The Control Panel shell and independent Taskbar property sheet at two desktop scales."""

import os
import shutil
import subprocess
import sys
from math import ceil

import chicago95aerotaskbar
import numpy as np
import pytest
from conftest import REPO, load_script
from PIL import Image
from reference import screenshot


def control_panel_config(tmp_path, aero_icons="Windows-7-SVG"):
    config = tmp_path / ".config"
    config.mkdir()
    (config / "chicago95rc").write_text("[Look]\nwidgetStyle=aero\n")
    from test_aero_imported_art import CACHE

    kvantum = config / "Kvantum"
    theme = kvantum / "Windows7Aero"
    source = CACHE / "kvantum-f51ca15"
    if not (source / "Windows7Aero-paths.svg").is_file():
        pytest.skip("needs the converted Windows7Aero Kvantum theme from Setup")
    theme.mkdir(parents=True)
    (theme / "Windows7Aero.svg").symlink_to(source / "Windows7Aero-paths.svg")
    (theme / "Windows7Aero.kvconfig").symlink_to(source / "Windows7Aero.kvconfig")
    (kvantum / "kvantum.kvconfig").write_text("[General]\ntheme=Windows7Aero\n")
    shutil.copyfile(REPO / "aero/Chicago95Aero.colors", config / "kdeglobals")
    with (config / "kdeglobals").open("a") as settings:
        settings.write(f"\n[Icons]\nTheme={aero_icons}\n")
    return config


@pytest.mark.parametrize("scale", [1, 1.5])
def test_control_panel_and_taskbar_against_windows_7(tmp_path, scale):
    config = control_panel_config(tmp_path)
    env = {**os.environ, "XDG_CONFIG_HOME": str(config), "QT_SCALE_FACTOR": str(scale)}
    tool = str(REPO / "bin/chicago95-control-panel")

    def render(name, args):
        out = tmp_path / f"{name}.png"
        subprocess.run([sys.executable, tool, *args, "--screenshot", str(out)], env=env, check=True, timeout=30)
        return Image.open(out).convert("RGB")

    home = render("home", [])

    def heading_origin(image):
        red, green, blue = np.moveaxis(np.asarray(image, dtype=int), 2, 0)
        y, x = np.where((green > red + 40) & (green > blue + 40))
        assert x.size > 50
        # Reducing the picture leaves a lone fringe pixel above the letters.
        rows, pixels = np.unique(y, return_counts=True)
        return (x.min(), rows[pixels > 1].min())

    glass_home = Image.open(REPO.parent / "tests/references/themes/win7/control-panel.png").convert("RGB")
    size = tuple(round(length / scale) for length in home.size)
    reduced = home.resize(size, Image.Resampling.LANCZOS)
    if scale == 1:
        band = (0, 0, 220, 34)
        ours, native = (np.asarray(image.crop(band), dtype=int) for image in (reduced, glass_home))
        assert np.abs(ours - native).mean() < 15
    for left in (129, 449):
        region = (left, 97, left + 180, 127)
        assert heading_origin(reduced.crop(region)) == pytest.approx(heading_origin(glass_home.crop(region)), abs=6)

    device_sheet = render("taskbar", ["--page", "taskbar"])
    assert device_sheet.size == (ceil(398 * scale), ceil(423 * scale))
    sheet = device_sheet.resize((398, 423), Image.Resampling.LANCZOS)
    native_sheet = screenshot("win7-sp1-aero-taskbar-properties").convert("RGB").crop((0, 0, 398, 423))
    # Compare both bands and locate the long top outlines of all three action buttons.
    for top in (0, 392):
        band = (0, top, 398, top + 32)
        actual = np.asarray(sheet.convert("RGB").crop(band), dtype=float)
        assert np.abs(actual - np.asarray(native_sheet.crop(band))).mean() < 32

    def action_centres(band, band_scale=1):
        for row in np.asarray(band.convert("L"))[: round(9 * band_scale)]:
            edges = np.diff(np.pad((row < 205).astype(int), 1))
            centres = [
                (a + b) / 2 / band_scale
                for a, b in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1), strict=True)
                if 60 * band_scale <= b - a <= 80 * band_scale
            ]
            if len(centres) == 3:
                return centres
        pytest.fail("missing OK, Cancel or Apply outline")

    # A disabled outline is one device pixel wide, so it is located before the sheet is scaled down.
    ours = action_centres(device_sheet.crop((0, round(392 * scale), device_sheet.width, device_sheet.height)), scale)
    assert ours == pytest.approx(action_centres(native_sheet.crop((0, 392, 398, 423))), abs=3)


def test_aero_search_navigation_and_taskbar_sheet(qt_app, tmp_path, monkeypatch):
    panel = load_script("chicago95-control-panel")
    monkeypatch.setattr(panel.chicago95ui, "widget_style", lambda: "aero")
    window = panel.ControlPanel(settings_path=tmp_path / "setup.conf")
    window.show()
    try:
        from PySide6.QtWidgets import QToolButton

        arrow = next(
            b
            for b in window.address_bar.findChildren(QToolButton)
            if b.accessibleName() == "Locations in Control Panel"
        )
        next(a for a in arrow.menu().actions() if a.text() == "Hardware and Sound").trigger()
        assert window.history.current == panel.HOME_PAGE + ("Hardware and Sound",)
        window.back_action.trigger()
        window.search_applets("Taskbar")
        assert not window.icon_view.item(next(i for i, a in enumerate(panel.APPLETS) if a.name == "Taskbar")).isHidden()
        assert window.icon_view.item(0).isHidden()
        window.search.setText("Taskbar")
        refresh = window.address_bar.findChild(QToolButton, "aeroAddressRefresh")
        assert not refresh.icon().isNull()
        refresh.click()
        assert window.history.current == panel.HOME_PAGE and window.icon_view.item(0).isHidden()
        window.search.clear()
        window.search_applets("")
        window.open_applet("Taskbar")
        sheet = window.applet_windows["Taskbar"]
        assert sheet.isVisible() and window.history.current == panel.HOME_PAGE
        assert sheet.page.tab_names() == ["Taskbar", "Start Menu", "Toolbars"]
        assert "TASKBAR_AUTOHIDE" in sheet.page.settings_tabs[0].fields
        assert "TASK_BUTTON_WIDTH" in sheet.page.settings_tabs[2].fields
        sheet.reject()
        window.navigate(panel.HOME_PAGE + ("Taskbar",))
        assert window.applet_windows["Taskbar"] is sheet and sheet.isVisible()
        window.open_applet("Explorer")
        assert window.back_action.isEnabled()
        window.back_action.trigger()
        assert window.history.current == panel.HOME_PAGE
    finally:
        window.close()


def test_aero_taskbar_sheet_chrome_sits_on_the_guests_rows_and_columns(qt_app, tmp_path, monkeypatch):
    panel = load_script("chicago95-control-panel")
    from aero_qt96 import AeroStandardStyle
    from PySide6.QtWidgets import QStyleFactory

    monkeypatch.setattr(panel.chicago95ui, "widget_style", lambda: "aero")
    window = panel.ControlPanel(settings_path=tmp_path / "setup.conf")
    window.show()
    try:
        window.open_applet("Taskbar")
        sheet = window.applet_windows["Taskbar"]
        style = AeroStandardStyle(QStyleFactory.create("Fusion"))
        for part in (sheet.page.tabs, sheet.page.tabs.tabBar()):
            part.setStyle(style)
        qt_app.processEvents()
        page = sheet.page
        bar = page.tabs.tabBar()
        # win7-sp1-aero-taskbar-properties: the selected tab's border starts at row 7 and column 6, the other tabs'
        # at row 9, the page's border runs from row 27 to row 385 and column 389 with one white row and two white
        # columns after it,
        # and the buttons' borders span rows 394 to 414 at columns 156 to 228, 237 to 309 and 318 to 390, one
        # pixel inside each 75 by 23 control.
        origin = bar.mapTo(sheet, bar.rect().topLeft())
        corner = page.tabs.mapTo(sheet, page.tabs.rect().bottomRight())
        assert {
            "selected tab": bar.tabRect(0).translated(origin).getCoords()[:2],
            "tab strip rows": (origin.y(), origin.y() + bar.height() - 1),
            "page corner": (corner.x(), corner.y()),
            "buttons": [
                button.geometry().getRect() for button in (page.ok_button, page.cancel_button, page.apply_button)
            ],
        } == {
            "selected tab": (6, 7),
            "tab strip rows": (7, 27),
            "page corner": (391, 386),
            "buttons": [(155, 393, 75, 23), (236, 393, 75, 23), (317, 393, 75, 23)],
        }
    finally:
        window.close()


def test_taskbar_sheet_captions_ask_for_the_windows_7_tahoma_first(qt_app):
    assert chicago95aerotaskbar.taskbar_dialog_font().families()[:2] == ["Chicago95 Windows 7 Tahoma", "Tahoma"]


@pytest.mark.parametrize("widget_style", ["classic", "aero"])
def test_icon_only_taskbar_hides_sizing_rows(qt_app, monkeypatch, widget_style):
    panel = load_script("chicago95-control-panel")
    monkeypatch.setattr(panel.chicago95ui, "widget_style", lambda: widget_style)
    builder = panel.quick_launch_tab if widget_style == "aero" else panel.taskbar_options_tab
    tab = builder({"TASKBAR_STYLE": "aero", "PANEL": "44", "TASK_BUTTON_WIDTH": "156"}, panel.Actions())
    tab.show()
    try:
        from PySide6.QtWidgets import QComboBox, QFormLayout, QLabel

        style = next(box for box in tab.findChildren(QComboBox) if box.findData("aero") >= 0)
        width = tab.findChild(panel.ButtonWidthField)
        form = next(layout for layout in tab.findChildren(QFormLayout) if layout.labelForField(width))
        labels = [
            label for label in tab.findChildren(QLabel) if label.text() in ("Taskbar height:", "Taskbar button width:")
        ]
        assert len(labels) == 2
        for look in ("aero", "classic", "aero"):
            style.setCurrentIndex(style.findData(look))
            qt_app.processEvents()
            for label in labels:
                row, _ = form.getWidgetPosition(label)
                field = form.itemAt(row, QFormLayout.FieldRole).widget()
                assert field.isVisible() == label.isVisible() == (look != "aero")
            assert tab.values()["TASK_BUTTON_WIDTH"] == "156"
            assert tab.values()["PANEL"] == "44"
    finally:
        tab.close()


def test_aero_navigation_glow_and_applet_hover(qt_app, monkeypatch, tmp_path):
    from PySide6.QtCore import QEvent, QPointF
    from PySide6.QtGui import QEnterEvent
    from PySide6.QtTest import QTest

    panel = load_script("chicago95-control-panel")
    monkeypatch.setattr(panel.chicago95ui, "widget_style", lambda: "aero")
    window = panel.ControlPanel(settings_path=tmp_path / "setup.conf")
    window.show()
    try:
        window.open_applet("Explorer")
        button = window.toolbar_buttons["Back"]
        assert button.isEnabled()
        qt_app.sendEvent(button, QEnterEvent(QPointF(3, 3), QPointF(3, 3), QPointF(3, 3)))
        button.glow.pause()
        frames = []
        for time in (0, 70, 140):
            button.glow.setCurrentTime(time)
            frames.append(button.grab().toImage())
        assert frames[0] != frames[1] != frames[2]
        qt_app.sendEvent(button, QEvent(QEvent.Leave))
        button.glow.setCurrentTime(0)
        assert button.grab().toImage() == frames[0]
        button.click()
        window.set_view("Large Icons")
        view = window.icon_view
        rect = view.visualItemRect(view.item(0))
        QTest.mouseMove(view.viewport(), view.visualItemRect(view.item(1)).center())
        idle = view.viewport().grab(rect).toImage()
        QTest.mouseMove(view.viewport(), rect.center())
        assert view.viewport().grab(rect).toImage() != idle
    finally:
        window.close()


def test_navigation_recess_at_96_dpi_shows_a_resting_a_plain_a_lit_and_a_held_history_arrow(
    qt_app, monkeypatch, tmp_path
):
    panel = load_script("chicago95-control-panel")
    monkeypatch.setattr(panel.chicago95ui, "widget_style", lambda: "aero")
    window = panel.ControlPanel(settings_path=tmp_path / "setup.conf")
    window.show()
    try:
        well = window.findChild(panel.AeroNavigationWell)
        states = [well.state()]
        window.open_applet("Explorer")
        states.append(well.state())
        monkeypatch.setattr(well.history, "underMouse", lambda: True)
        states.append(well.state())
        well.history.setDown(True)
        states.append(well.state())
        assert states == [0, 1, 2, 3]
    finally:
        window.close()


HOME_LINKS_OF_WINDOWS_7 = {
    "System and Security": ["Review your computer's status", "Back up your computer", "Find and fix problems"],
    "Network and Internet": [
        "Connect to the Internet",
        "View network status and tasks",
        "Choose homegroup and sharing options",
    ],
    "Hardware and Sound": [
        "View devices and printers",
        "Add a device",
        "Connect to a projector",
        "Adjust commonly used mobility settings",
    ],
    "Programs": ["Uninstall a program"],
    "User Accounts and Family Safety": ["Add or remove user accounts", "Set up parental controls for any user"],
    "Appearance and Personalization": [
        "Change the theme",
        "Change desktop background",
        "Adjust screen resolution",
    ],
    "Clock, Language, and Region": ["Change keyboards or other input methods"],
    "Ease of Access": ["Let Windows suggest settings", "Optimize visual display"],
}


@pytest.fixture
def aero_home(qt_app, monkeypatch, tmp_path):
    panel = load_script("chicago95-control-panel")
    monkeypatch.setattr(panel.chicago95ui, "widget_style", lambda: "aero")
    launched, messages = [], []
    actions = panel.Actions(
        start_process=lambda program, arguments: launched.append((program, *arguments)),
        program_installed=lambda program: program != "plasma-discover",
        show_message=lambda parent, title, text: messages.append(text),
    )
    window = panel.ControlPanel(settings_path=tmp_path / "setup.conf", actions=actions)
    window.show()
    qt_app.processEvents()
    yield window, launched, messages
    for sheet in window.applet_windows.values():
        sheet.reject()
    window.close()


def home_cards(window):
    from PySide6.QtWidgets import QFrame, QPushButton

    cards = window.category_view.findChildren(QFrame, "categoryCard")
    return [card.findChildren(QPushButton) for card in cards]


def test_home_link_to_a_program_that_is_not_installed_reports_it_and_starts_nothing(aero_home):
    window, launched, messages = aero_home
    uninstall = next(link for card in home_cards(window) for link in card if link.text() == "Uninstall a program")
    uninstall.click()
    assert (launched, messages) == ([], ["plasma-discover is unavailable on this desktop."])


def test_home_lists_the_links_windows_7_lists_under_each_category(aero_home):
    window, _, _ = aero_home
    assert {
        heading.text(): [link.text() for link in links] for heading, *links in home_cards(window)
    } == HOME_LINKS_OF_WINDOWS_7


def test_only_the_two_user_account_links_carry_the_blue_and_yellow_administrator_shield(aero_home):
    window, _, _ = aero_home

    def yellow_pixels(link):
        image = link.grab().toImage()
        colours = (image.pixelColor(x, y) for x in range(16) for y in range(image.height()))
        return sum(colour.red() > 200 and colour.green() > 180 and colour.blue() < 100 for colour in colours)

    shielded = [link.text() for card in home_cards(window) for link in card if yellow_pixels(link) > 20]
    assert shielded == HOME_LINKS_OF_WINDOWS_7["User Accounts and Family Safety"]


@pytest.mark.parametrize("label", [label for labels in HOME_LINKS_OF_WINDOWS_7.values() for label in labels])
def test_home_link_opens_a_page_a_sheet_or_a_program(aero_home, label):
    window, launched, messages = aero_home
    page = window.pages.currentWidget()
    next(link for card in home_cards(window) for link in card if link.text() == label).click()
    assert launched or messages or window.applet_windows or window.pages.currentWidget() is not page


def test_aero_categories_open_applets_and_restore_home(qt_app, monkeypatch, tmp_path):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QPushButton

    panel = load_script("chicago95-control-panel")
    monkeypatch.setattr(panel.chicago95ui, "widget_style", lambda: "aero")
    launched = []
    actions = panel.Actions(start_process=lambda program, arguments: launched.append(program))
    window = panel.ControlPanel(settings_path=tmp_path / "setup.conf", actions=actions)
    window.show()
    try:
        buttons = {button.text(): button for button in window.category_view.findChildren(QPushButton)}
        assert window.pages.currentWidget() is window.category_view
        assert {name for _, tasks in panel.AERO_CATEGORIES.values() for _, name, _ in tasks} == set(
            panel.APPLET_BY_NAME
        )
        category = "Appearance and Personalization"
        link = buttons["Change the theme"]
        QTest.mouseMove(window.toolbar, window.toolbar.rect().center())
        qt_app.processEvents()
        idle = link.grab().toImage()
        QTest.mouseMove(link, link.rect().center())
        qt_app.processEvents()
        assert link.grab().toImage() != idle
        buttons[category].setFocus()
        QTest.keyClick(buttons[category], Qt.Key_Return)
        assert window.address_bar.crumbs() == ["Control Panel", category]
        detail = window.pages.currentWidget()
        links = {button.text(): button for button in detail.findChildren(QPushButton)}
        assert {"Personalization", "Display", "Taskbar and Start Menu", "Fonts"} <= links.keys()
        links["Customize the Start menu"].click()
        taskbar = window.applet_windows["Taskbar"]
        assert taskbar.page.tabs.tabText(taskbar.page.tabs.currentIndex()) == "Start Menu"
        taskbar.reject()
        links["Hardware and Sound"].click()
        assert window.address_bar.crumbs()[-1] == "Hardware and Sound"
        window.back_action.trigger()
        assert window.pages.currentWidget() is detail
        window.back_action.trigger()
        assert window.pages.currentWidget() is window.category_view
        window.forward_action.trigger()
        window.up_action.trigger()
        QTest.mouseClick(buttons["Adjust screen resolution"], Qt.LeftButton)
        assert window.address_bar.crumbs() == ["Control Panel", "Screen Resolution"]
        display = window.pages.currentWidget()
        assert display is window.screen_resolution and display.isVisible()
        display.cancel_button.click()
        assert window.pages.currentWidget() is window.category_view
        buttons["Change the theme"].click()
        assert window.history.current == panel.HOME_PAGE + ("Themes",)
        window.back_action.trigger()
        window.search.setFocus()
        QTest.keyClicks(window.search, "Taskbar")
        assert window.pages.currentWidget() is window.icon_view
        window.search.selectAll()
        QTest.keyClick(window.search, Qt.Key_Backspace)
        assert window.pages.currentWidget() is window.category_view
        for action in window.view_menu.actions():
            action.trigger()
            assert window.pages.currentWidget() is (
                window.category_view if action.text() == "Category" else window.icon_view
            )
        window.set_view("Category")
        for category, (_, tasks) in panel.AERO_CATEGORIES.items():
            for label, name, tab in tasks:
                window.navigate((*panel.HOME_PAGE, category))
                detail = window.pages.currentWidget()
                next(button for button in detail.findChildren(QPushButton) if button.text() == label).click()
                applet = panel.APPLET_BY_NAME[name]
                if applet.external_tool:
                    assert launched[-1] == panel.tool_path(applet.external_tool)
                    continue
                if name == "Display" and tab == "Settings":
                    assert window.pages.currentWidget() is window.screen_resolution
                    window.screen_resolution.cancel_button.click()
                    continue
                sheet = window.applet_sheet(name)
                assert sheet.isVisible()
                if tab:
                    assert sheet.tab_names()[sheet.tabs.currentIndex()] == tab
                if name in window.applet_windows:
                    window.applet_windows[name].reject()
                else:
                    window.navigate(panel.HOME_PAGE)
    finally:
        window.close()


def test_category_hover_fill_matches_clean_sp1(qt_app, monkeypatch, tmp_path):
    from PySide6.QtCore import QEvent, QPoint
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QFrame, QPushButton

    panel = load_script("chicago95-control-panel")
    monkeypatch.setattr(panel.chicago95ui, "widget_style", lambda: "aero")
    window = panel.ControlPanel(settings_path=tmp_path / "setup.conf")
    window.show()
    try:
        card = window.category_view.findChild(QFrame, "categoryCard")
        heading = card.findChild(QPushButton)
        native = screenshot("win7-sp1-category-hover")
        motion = screenshot("win7-sp1-category-hover-opening")
        patch = card.mapTo(window, QPoint(card.width() - 8, card.height() // 2))
        QTest.mouseMove(window.toolbar, window.toolbar.rect().center())
        assert window.grab().toImage().pixelColor(patch).getRgb()[:3] == motion.getpixel((4, 4))
        QTest.mouseMove(heading, QPoint(12, 6))
        qt_app.processEvents()
        for frame in range(1, 5):
            actual = window.grab().toImage().pixelColor(patch).getRgb()[:3]
            assert actual == pytest.approx(motion.getpixel((frame * 8 + 4, 4)), abs=3)
            QTest.qWait(17)
        image = card.grab().toImage()
        for fraction in (0, 0.2, 0.5, 0.8, 1):
            actual = image.pixelColor(image.width() - 8, round(fraction * (image.height() - 1))).getRgb()[:3]
            expected = native.getpixel((native.width - 8, round(fraction * (native.height - 1))))
            assert actual == pytest.approx(expected, abs=3)
        qt_app.sendEvent(card, QEvent(QEvent.Leave))
        qt_app.processEvents()
        idle = window.grab().toImage()
        point = card.mapTo(window, QPoint(card.width() - 8, card.height() // 2))
        assert idle.pixelColor(point).name() == "#ffffff"
    finally:
        window.close()


def test_category_heading_is_its_text_cell_one_row_below_the_card_top_with_the_first_task_right_under_it_at_96_dpi(
    qt_app, monkeypatch, tmp_path
):
    from PySide6.QtWidgets import QFrame, QPushButton

    panel = load_script("chicago95-control-panel")
    monkeypatch.setattr(panel.chicago95ui, "widget_style", lambda: "aero")
    window = panel.ControlPanel(settings_path=tmp_path / "setup.conf")
    window.show()
    qt_app.processEvents()
    try:
        card = window.category_view.findChild(QFrame, "categoryCard")
        heading, first_task = card.findChildren(QPushButton)[:2]
        # win7-sp1-category-hover: the heading's capitals span rows 6 to 16 below the card's outline row, so its
        # text sits one row up in a 20-row cell at row 1, and the first task's ink starts at row 25, in a button
        # that overlaps the cell's last row.
        assert (
            heading.y(),
            heading.height() - heading.fontMetrics().height(),
            first_task.y() - heading.geometry().bottom() - 1,
        ) == (1, 0, -1)
    finally:
        window.close()


@pytest.mark.parametrize("scale", [1, 1.5])
def test_display_pages_fit_without_changing_pixels_when_scrollbars_are_hidden(tmp_path, scale):
    config = control_panel_config(tmp_path)
    subprocess.run(
        [sys.executable, str(REPO.parent / "tests/aero/render_display_pages.py"), str(tmp_path)],
        env={
            **os.environ,
            "XDG_CONFIG_HOME": str(config),
            "QT_SCALE_FACTOR": str(scale),
            "QT_QPA_PLATFORM": "offscreen",
        },
        check=True,
        timeout=45,
    )


@pytest.mark.parametrize("scale", [1, 1.5])
def test_category_detail_sidebar_and_heading_against_sp1(tmp_path, scale, exact_original):
    config = control_panel_config(tmp_path)
    program = """
import runpy, sys
from PySide6.QtWidgets import QScrollArea
panel = runpy.run_path(sys.argv[1])
app = panel['chicago95ui'].make_app('Control Panel')
window = panel['ControlPanel']()
window.show()
window.navigate(panel['HOME_PAGE'] + ('Appearance and Personalization',))
app.processEvents()
page = window.pages.currentWidget()
area = page.findChild(QScrollArea)
assert area.horizontalScrollBar().maximum() == area.verticalScrollBar().maximum() == 0
assert page.grab().save(sys.argv[2])
"""
    current = tmp_path / "category-detail.png"
    subprocess.run(
        [sys.executable, "-c", program, str(REPO / "bin/chicago95-control-panel"), str(current)],
        env={**os.environ, "XDG_CONFIG_HOME": str(config), "QT_SCALE_FACTOR": str(scale)},
        check=True,
        timeout=30,
    )
    original = screenshot("win7-sp1-aero-category-detail")
    image = Image.open(current).convert("RGB")
    image = image.resize(tuple(round(length / scale) for length in image.size), Image.Resampling.LANCZOS)
    for picture in (image, original):
        row = np.asarray(picture)[350, :250]
        assert np.flatnonzero(row.min(axis=1) > 249)[0] == pytest.approx(199, abs=1)

    def heading_origin(picture):
        r, g, b = np.moveaxis(np.asarray(picture.crop((256, 10, 425, 44))), 2, 0).astype(int)
        y, x = np.where((g - r > 45) & (g - b > 45))
        return x.min(), y.min()

    assert heading_origin(image) == pytest.approx(heading_origin(original), abs=5)
    if scale == 1:
        sidebar = (10, 310, 190, 454)
        exact_original(original.crop(sidebar), image.crop(sidebar))


@pytest.fixture
def taskbar_sheet(qt_app, tmp_path, monkeypatch):
    panel = load_script("chicago95-control-panel")
    monkeypatch.setattr(panel.chicago95ui, "widget_style", lambda: "aero")
    panel.write_settings(tmp_path / "setup.conf", {**panel.LOOK_PRESETS["aero"], "LOOK": "aero"})
    window = panel.ControlPanel(settings_path=tmp_path / "setup.conf")
    window.open_applet("Taskbar")
    qt_app.processEvents()
    yield window.applet_windows["Taskbar"].page.settings_tabs[0]
    window.close()


def test_taskbar_appearance_shows_the_three_sp1_checkboxes_and_two_combos(taskbar_sheet):
    from PySide6.QtWidgets import QCheckBox, QComboBox, QGroupBox

    group = next(box for box in taskbar_sheet.findChildren(QGroupBox) if box.title() == "Taskbar appearance")
    assert (
        [(box.text(), box.isChecked()) for box in group.findChildren(QCheckBox)],
        [combo.currentText() for combo in group.findChildren(QComboBox)],
    ) == (
        [("&Lock the taskbar", True), ("A&uto-hide the taskbar", False), ("Use small &icons", False)],
        ["Bottom", "Always combine, hide labels"],
    )


def test_notification_area_offers_customize_beside_the_two_line_sp1_description(taskbar_sheet):
    from PySide6.QtWidgets import QGroupBox, QLabel, QPushButton

    group = next(box for box in taskbar_sheet.findChildren(QGroupBox) if box.title() == "Notification area")
    assert (
        [label.text() for label in group.findChildren(QLabel)],
        [button.text() for button in group.findChildren(QPushButton)],
    ) == (["Customize which icons and notifications appear in the notification area."], ["&Customize..."])


def test_preview_desktop_with_aero_peek_is_checked_below_the_sp1_description(taskbar_sheet):
    from PySide6.QtWidgets import QCheckBox, QGroupBox, QLabel

    group = taskbar_sheet.findChildren(QGroupBox)[-1]
    assert (
        group.title(),
        [label.text() for label in group.findChildren(QLabel)],
        [(box.text(), box.isChecked()) for box in group.findChildren(QCheckBox)],
    ) == (
        "Preview desktop with Aero Peek",
        ["Temporarily view the desktop when you move your mouse to the Show desktop button at end of the taskbar."],
        [("Use Aero &Peek to preview the desktop", True)],
    )


def test_taskbar_help_link_reads_how_do_i_customize_the_taskbar(taskbar_sheet):
    from PySide6.QtWidgets import QLabel

    assert any("How do I customize the taskbar?" in label.text() for label in taskbar_sheet.findChildren(QLabel))


@pytest.fixture(scope="module")
def taskbar_capture(tmp_path_factory):
    output = tmp_path_factory.mktemp("sp1-taskbar") / "taskbar.png"
    subprocess.run(
        [
            sys.executable,
            str(REPO.parent / "tests/visual/render_properties.py"),
            str(REPO.parent / "tests/references/themes/win7/manifest.json"),
            "taskbar-properties",
            str(output),
            "398",
            "423",
            "1",
        ],
        check=True,
    )
    with Image.open(output) as image:
        return image.convert("RGB")


def test_taskbar_page_at_96_dpi_has_the_sp1_group_outlines_and_combo_corners(taskbar_capture):
    native = screenshot("win7-sp1-aero-taskbar-properties")
    points = [(150, y) for y in (46, 186, 201, 248, 333)] + [(210, y) for y in (127, 147, 156, 176)]
    # The break falls between the same rows; the ramps on either side are fitted within a level.
    drawn, expected = (
        np.array([image.convert("RGB").getpixel(p) for p in points], int) for image in (taskbar_capture, native)
    )
    assert np.abs(drawn - expected).max() <= 1


@pytest.mark.parametrize(
    ("row", "break_columns"),
    ((46, (28, 129)), (201, (28, 110)), (263, (28, 185))),
    ids=("Taskbar appearance", "Notification area", "Preview desktop with Aero Peek"),
)
def test_group_outline_resumes_after_its_title_at_the_sp1_column(taskbar_capture, row, break_columns):
    native = screenshot("win7-sp1-aero-taskbar-properties").convert("RGB")
    outline = native.getpixel((break_columns[1] + 1, row))
    for image in (native, taskbar_capture):
        line = [x for x in range(23, 376) if image.getpixel((x, row)) == outline]
        assert next((a + 1, b - 1) for a, b in zip(line, line[1:], strict=False) if b - a > 10) == break_columns


def test_taskbar_sheet_is_the_sp1_client_398_by_423(taskbar_sheet):
    assert taskbar_sheet.window().size().toTuple() == (398, 423)


def best_column_shift(drawn, native, box):
    left, top, right, bottom = box
    expected = np.asarray(native.convert("RGB").crop(box), int)

    def difference(shift):
        moved = drawn.crop((left - shift, top, right - shift, bottom))
        return np.abs(np.asarray(moved, int) - expected).mean()

    return min(range(-3, 4), key=difference)


@pytest.mark.parametrize(
    "box",
    [(46, 84, 156, 96), (190, 132, 232, 145), (190, 161, 325, 174), (300, 219, 358, 233), (20, 356, 178, 367)],
    ids=["auto-hide", "location", "grouping", "customize", "help link"],
)
def test_taskbar_page_caption_matches_windows_best_without_a_shift(taskbar_capture, box):
    assert best_column_shift(taskbar_capture, screenshot("win7-sp1-aero-taskbar-properties"), box) == 0


def test_lock_the_taskbar_opens_with_the_sp1_keyboard_focus_rectangle(taskbar_capture):
    native = screenshot("win7-sp1-aero-taskbar-properties")
    assert taskbar_capture.crop((47, 58, 120, 59)).tobytes() == native.crop((47, 58, 120, 59)).tobytes()


def test_location_and_grouping_labels_offer_the_sp1_t_and_b_shortcuts(taskbar_sheet):
    from PySide6.QtWidgets import QComboBox, QLabel

    assert {
        label.text(): label.buddy().currentText()
        for label in taskbar_sheet.findChildren(QLabel)
        if isinstance(label.buddy(), QComboBox)
    } == {"&Taskbar location on screen:": "Bottom", "Taskbar &buttons:": "Always combine, hide labels"}


def test_lock_caption_focus_ends_at_column_125_at_96_dpi(taskbar_capture):
    ink = np.asarray(taskbar_capture)[59, 45:150, :].min(axis=1)
    assert np.flatnonzero(ink < 32).tolist() == [0, 80]


def test_21_pixel_faces_cross_the_native_gloss_boundary_between_the_two_middle_rows(taskbar_capture):
    native = screenshot("win7-sp1-aero-taskbar-properties")
    points = [(248, 403), (248, 404), (310, 136), (310, 137)]
    # The break falls between the same rows; the ramps on either side are fitted within a level.
    drawn, expected = (np.array([image.getpixel(p) for p in points], int) for image in (taskbar_capture, native))
    assert np.abs(drawn - expected).max() <= 1


def test_auto_hide_has_its_indicator_on_row_82_and_its_u_underlined_on_row_94(taskbar_capture):
    pixels = np.asarray(taskbar_capture)
    assert np.where(pixels[78:100, 30].min(axis=1) < 200)[0].tolist() == list(range(4, 17))
    assert np.where(pixels[94, 45:151].max(axis=1) < 32)[0].tolist() == list(range(8, 14))


def test_customize_opens_the_system_tray_configuration_on_the_chicago95_panel(qt_app):
    from PySide6.QtQml import QJSEngine
    from PySide6.QtWidgets import QPushButton

    panel = load_script("chicago95-control-panel")
    requests = []
    tab = panel.AeroTaskbarTab({}, panel.Actions(start_process=lambda name, args: requests.append([name, *args])))
    tab.findChild(QPushButton).click()
    command = requests.pop()
    engine = QJSEngine()
    result = engine.evaluate(
        "const opened = [];"
        "function widgets(name, type) {"
        "  if (type === 'org.kde.plasma.systemtray') return [{showConfigurationInterface: () => opened.push(name)}];"
        "  return name === 'Chicago95' && type === 'org.chicago95.tasks' ? [{}] : [];"
        "}"
        "function panels() { return ['other', 'Chicago95'].map(name => ({widgets: type => widgets(name, type)})); }"
        + command[-1]
        + "opened.join(',')"
    )
    assert (command[0], command[-2], result.toString()) == ("gdbus", "org.kde.PlasmaShell.evaluateScript", "Chicago95")


def test_taskbar_location_shows_its_six_pixel_keyboard_cue_on_row_143(taskbar_capture):
    row = np.asarray(taskbar_capture)[143, 28:170]
    assert np.flatnonzero(row.max(axis=1) < 32).tolist() == list(range(2, 8))


def test_notification_and_peek_descriptions_have_the_sp1_last_ink_rows_236_and_299(taskbar_capture):
    pixels = np.asarray(taskbar_capture)
    assert [
        top + np.where(pixels[top:bottom, 30:285].min(axis=2) < 100)[0].max()
        for top, bottom in ((211, 245), (273, 304))
    ] == [236, 299]


def test_small_icons_and_taskbar_buttons_underline_the_sp1_i_and_b_columns(taskbar_capture):
    pixels = np.asarray(taskbar_capture)
    assert [
        (left + np.flatnonzero(pixels[row, left:right].max(axis=1) < 32)).tolist()
        for row, left, right in ((117, 45, 122), (173, 29, 119))
    ] == [[93, 94], list(range(71, 77))]


def test_group_titles_start_on_sp1_rows_42_197_and_259(taskbar_capture):
    pixels = np.asarray(taskbar_capture)
    assert [top + np.where(pixels[top : top + 18, 30:110].min(axis=2) < 100)[0].min() for top in (38, 193, 255)] == [
        42,
        197,
        259,
    ]


def test_bottom_on_the_location_combo_occupies_sp1_rows_134_through_141(taskbar_capture):
    rows = np.where(np.asarray(taskbar_capture)[129:145, 189:230].min(axis=2) < 100)[0] + 129
    assert (rows.min(), rows.max()) == (134, 141)


def test_customize_underlines_c_at_sp1_columns_299_through_305(taskbar_capture):
    row = np.asarray(taskbar_capture)[230, 296:362]
    assert (296 + np.flatnonzero(row.max(axis=1) < 32)).tolist() == list(range(299, 306))


def test_taskbar_appearance_title_exposes_the_white_page_above_its_letters(taskbar_capture):
    assert taskbar_capture.getpixel((110, 40)) == (255, 255, 255)


def test_taskbar_and_start_menu_tab_borders_reach_sp1_columns_59_and_122(taskbar_capture):
    row = np.asarray(taskbar_capture)[24, 6:124]
    assert (6 + np.where(np.all(row == (137, 140, 149), axis=1))[0]).tolist() == [6, 59, 122, 123]


def render_category_state(directory, state):
    references = REPO.parent / "tests/references/themes/win7"
    output = directory / f"{state}.png"
    with Image.open(references / "control-panel" / output.name) as native:
        width, height = native.size
    subprocess.run(
        [
            sys.executable,
            str(REPO.parent / "tests/visual/render_properties.py"),
            str(references / "manifest.json"),
            f"control-panel-{state}",
            str(output),
            str(width),
            str(height),
        ],
        check=True,
    )
    return output


def test_focused_system_and_security_capitals_start_85_pixels_apart_at_96_dpi(tmp_path):
    press = render_category_state(tmp_path, "category-press")
    with Image.open(press.with_name("category-focus.png")) as image:
        capitals = np.asarray(image.convert("RGB"))[6, :, 0] < 180
    assert [left + np.flatnonzero(capitals[left : left + 12])[0] for left in (11, 96)] == [14, 99]


@pytest.fixture(scope="module")
def highlighted_category_at_96_dpi(tmp_path_factory):
    output = render_category_state(tmp_path_factory.mktemp("category-hover"), "hover")
    with Image.open(output) as image:
        return image.convert("RGB")


def test_category_face_fades_from_pale_blue_to_rgb_237_245_255_at_96_dpi(highlighted_category_at_96_dpi):
    card = highlighted_category_at_96_dpi
    assert [card.getpixel((card.width - 8, y)) for y in (3, 20, 40, 60, 76)] == [
        (251, 253, 255),
        (249, 251, 255),
        (244, 249, 255),
        (240, 247, 255),
        (237, 245, 255),
    ]


def test_category_inner_bevel_fades_to_rgb_243_248_255_at_96_dpi(highlighted_category_at_96_dpi):
    card = highlighted_category_at_96_dpi
    assert [card.getpixel((card.width - 2, y)) for y in (10, 30, 50, 70, 76)] == [
        (252, 253, 255),
        (249, 252, 255),
        (246, 250, 255),
        (244, 249, 255),
        (243, 248, 255),
    ]


def test_focus_rectangle_of_a_category_never_passes_row_20_at_96_dpi(tmp_path):
    press = render_category_state(tmp_path, "category-press")
    with Image.open(press.with_name("category-focus.png")) as image:
        dots = np.asarray(image.convert("RGB"))[:, 9:152, 1] == 0
    assert np.flatnonzero(dots.sum(axis=1) > 40).tolist() == [0, 20]


WIN7_REFERENCES = REPO.parent / "tests/references/themes/win7"


def rendered_page(component, folder):
    output = folder / f"{component}.png"
    with Image.open(WIN7_REFERENCES / f"{component}.png") as native:
        size = [str(side) for side in native.size]
    render = [sys.executable, str(REPO.parent / "tests/visual/render_properties.py")]
    subprocess.run(
        [*render, str(WIN7_REFERENCES / "manifest.json"), component, str(output), *size], check=True, timeout=30
    )
    with Image.open(output) as image:
        return image.convert("RGB")


@pytest.fixture(scope="module")
def home_at_96_dpi(tmp_path_factory):
    return np.asarray(rendered_page("control-panel", tmp_path_factory.mktemp("home")), dtype=int)


@pytest.fixture(scope="module")
def native_home():
    with Image.open(WIN7_REFERENCES / "control-panel.png") as image:
        return np.asarray(image.convert("RGB"), dtype=int)


@pytest.mark.parametrize(
    "box",
    (
        (131, 130, 298, 143),
        (131, 147, 261, 160),
        (131, 164, 251, 177),
        (131, 210, 260, 220),
        (131, 227, 294, 237),
        (131, 244, 351, 257),
        (131, 290, 270, 303),
        (131, 307, 205, 317),
        (131, 395, 241, 408),
        (452, 212, 610, 225),
        (451, 229, 584, 242),
        (452, 283, 681, 296),
        (452, 329, 613, 342),
        (579, 62, 628, 75),
    ),
    ids=(
        "review status",
        "back up",
        "fix problems",
        "connect to the internet",
        "network status",
        "homegroup",
        "devices and printers",
        "add a device",
        "uninstall a program",
        "desktop background",
        "screen resolution",
        "keyboards",
        "optimize display",
        "view by",
    ),
)
def test_home_text_matches_windows_best_without_a_shift(home_at_96_dpi, box):
    drawn = Image.fromarray(home_at_96_dpi.astype(np.uint8))
    with Image.open(WIN7_REFERENCES / "control-panel.png") as native:
        assert best_column_shift(drawn, native, box) == 0


def solid_ink(image, box):
    left, top, right, bottom = box
    letters = np.asarray(image)[top:bottom, left:right].reshape(-1, 3).astype(int)
    darkness = letters.sum(axis=1)
    colours, counts = np.unique(letters[darkness <= darkness.min() + 40], axis=0, return_counts=True)
    return "#{:02x}{:02x}{:02x}".format(*colours[counts.argmax()])


@pytest.mark.parametrize(
    ("box", "colour"),
    (((131, 108, 280, 126), "#006e12"), ((131, 268, 285, 284), "#006e12"), ((578, 60, 628, 76), "#5a6779")),
    ids=("System and Security", "Hardware and Sound", "View by"),
)
def test_home_caption_has_the_ink_windows_gives_it(home_at_96_dpi, native_home, box, colour):
    assert [solid_ink(image, box) for image in (home_at_96_dpi, native_home)] == [colour, colour]


@pytest.fixture(scope="module")
def display_page_at_96_dpi(tmp_path_factory):
    return rendered_page("display-properties", tmp_path_factory.mktemp("display"))


@pytest.mark.parametrize(
    "box",
    (
        (114, 23, 389, 40),
        (114, 289, 235, 304),
        (236, 289, 305, 304),
        (305, 287, 324, 304),
        (325, 289, 405, 304),
        (114, 316, 344, 329),
        (113, 341, 322, 354),
        (612, 70, 652, 84),
        (607, 101, 657, 117),
    ),
    ids=(
        "heading",
        "projector link",
        "or press the",
        "Windows key",
        "key and tap P",
        "larger text",
        "help link",
        "Detect",
        "Identify",
    ),
)
def test_display_page_text_matches_windows_best_without_a_shift(display_page_at_96_dpi, box):
    with Image.open(WIN7_REFERENCES / "display-properties.png") as native:
        assert best_column_shift(display_page_at_96_dpi, native, box) == 0


@pytest.mark.parametrize(
    ("picture", "box"),
    (("refresh", (513, 7, 530, 26)), ("search", (763, 8, 780, 26)), ("address", (73, 6, 91, 26))),
)
def test_navigation_band_pictures_match_best_without_any_shift(home_at_96_dpi, native_home, picture, box):
    left, top, right, bottom = box
    native = native_home[top:bottom, left:right]
    errors = {
        (across, down): np.abs(
            native - home_at_96_dpi[top + down : bottom + down, left + across : right + across]
        ).mean()
        for across in range(-2, 3)
        for down in range(-2, 3)
    }
    assert min(errors, key=errors.get) == (0, 0)


@pytest.mark.parametrize(("x", "y"), ((72, 16), (533, 8), (300, 6), (300, 25)), ids=("left", "right", "top", "bottom"))
def test_address_box_has_a_light_line_inside_its_edge(home_at_96_dpi, native_home, x, y):
    assert np.abs(home_at_96_dpi[y, x] - native_home[y, x]).max() <= 6


def ink_columns(image, box, darkest):
    left, top, right, bottom = box
    dark = (image[top:bottom, left:right].mean(axis=2) < darkest).any(axis=0)
    return left + np.where(dark)[0]


@pytest.mark.parametrize(
    ("box", "darkest"),
    (((60, 50, 430, 78), 150), ((108, 8, 188, 26), 90)),
    ids=("page heading", "address"),
)
def test_text_ends_within_one_pixel_of_the_guest_at_96_dpi(home_at_96_dpi, native_home, box, darkest):
    ours, native = (ink_columns(image, box, darkest) for image in (home_at_96_dpi, native_home))
    assert (ours[0], ours[-1]) == pytest.approx((native[0], native[-1]), abs=1)


def test_address_text_is_smoothed_in_grey_without_colour_fringes(home_at_96_dpi):
    letters = home_at_96_dpi[8:26, 110:180]
    ink = letters[letters.mean(axis=2) < 150]
    assert ink.size and (ink.max(axis=1) - ink.min(axis=1)).max() <= 40


@pytest.mark.parametrize("column", (2, 30), ids=("back", "forward"))
def test_resting_navigation_button_at_96_dpi_is_within_10_levels_of_windows_where_it_hides_the_glass(
    home_at_96_dpi, native_home, column
):
    with Image.open(REPO / "data/control-panel/native/win7/navigation-disabled.png") as faces:
        left = 27 * (column == 30)
        hides_glass = np.asarray(faces.convert("RGBA").getchannel("A"))[:, left : left + 27] >= 180
    box = (slice(2, 29), slice(column, column + 27))
    difference = np.abs(home_at_96_dpi[box] - native_home[box]).max(axis=2)
    assert (hides_glass.sum() > 60, difference[hides_glass].max() <= 10) == (True, True)


@pytest.mark.parametrize("ring", (15, 43), ids=("back", "forward"))
def test_resting_navigation_ring_closes_on_the_guests_row_28_at_96_dpi(home_at_96_dpi, native_home, ring):
    ours, native = (image[20:32, ring].mean(axis=1) for image in (home_at_96_dpi, native_home))
    assert (20 + ours.argmin(), 20 + native.argmin()) == (28, 28)


def arrow_ink(image, box):
    left, top, right, bottom = box
    dark = image[top:bottom, left:right].mean(axis=2) < 60
    return {
        top + row: (int(columns[0]) + left, int(columns[-1]) + left)
        for row, ink in enumerate(dark)
        if (columns := np.where(ink)[0]).size
    }


@pytest.mark.parametrize(
    ("box", "rows"),
    (
        ((494, 11, 507, 21), {15: (496, 502), 16: (497, 501), 17: (498, 500), 18: (499, 499)}),
        (
            (96, 9, 105, 23),
            {13: (98, 98), 14: (98, 99), 15: (98, 100), 16: (98, 101), 17: (98, 100), 18: (98, 99), 19: (98, 98)},
        ),
        (
            (190, 9, 201, 23),
            {
                13: (193, 193),
                14: (193, 194),
                15: (193, 195),
                16: (193, 196),
                17: (193, 195),
                18: (193, 194),
                19: (193, 193),
            },
        ),
    ),
    ids=("drop-down", "after the icon", "after Control Panel"),
)
def test_address_box_arrow_has_the_guests_rows_of_ink_at_96_dpi(home_at_96_dpi, native_home, box, rows):
    assert [arrow_ink(image, box) for image in (home_at_96_dpi, native_home)] == [rows, rows]


def test_search_hint_is_smoothed_in_grey_without_colour_fringes(home_at_96_dpi):
    letters = home_at_96_dpi[8:26, 548:662]
    ink = letters[letters.mean(axis=2) < 200]
    assert ink.size and (ink.max(axis=1) - ink.min(axis=1)).max() <= 2


def test_rule_above_the_display_links_spans_the_guests_columns_115_to_679(display_page_at_96_dpi):
    with Image.open(WIN7_REFERENCES / "display-properties.png") as image:
        native = image.convert("RGB")
    lines = [
        np.where(np.asarray(page, dtype=int)[279].mean(axis=1) < 230)[0] for page in (display_page_at_96_dpi, native)
    ]
    assert [(line.min(), line.max()) for line in lines] == [(115, 679), (115, 679)]


@pytest.mark.parametrize(
    ("picture", "x", "y"),
    (("shield", 451, 127), ("shield", 451, 145), ("search", 763, 8), ("address", 74, 7), ("refresh", 514, 9)),
    ids=("first shield", "second shield", "search", "address", "refresh"),
)
def test_small_picture_at_96_dpi_is_the_guests_own_where_it_hides_the_glass(home_at_96_dpi, native_home, picture, x, y):
    with Image.open(REPO / f"data/control-panel/native/win7/{picture}.png") as image:
        solid = np.asarray(image.convert("RGBA").getchannel("A")) >= 250
    box = (slice(y, y + 16), slice(x, x + 16))
    difference = np.abs(home_at_96_dpi[box] - native_home[box]).max(axis=2)
    assert (solid.sum() > 20, difference[solid].max() <= 1) == (True, True)


def test_windows_key_picture_at_96_dpi_is_within_1_level_of_the_guests(display_page_at_96_dpi):
    with Image.open(WIN7_REFERENCES / "display-properties.png") as native:
        ours, theirs = (
            np.asarray(page.convert("RGB").crop((306, 288, 322, 304)), int) for page in (display_page_at_96_dpi, native)
        )
    assert np.abs(ours - theirs).max() <= 1


@pytest.mark.parametrize(
    ("x", "y"),
    ((70, 4), (70, 25), (533, 4), (533, 25), (540, 4), (540, 25)),
    ids=(
        "address top left",
        "address bottom left",
        "address top right",
        "address bottom right",
        "search top left",
        "search bottom left",
    ),
)
def test_navigation_box_corner_is_as_soft_as_the_guests_at_96_dpi(home_at_96_dpi, native_home, x, y):
    # The see-through glass around the boxes is fitted within 24 levels.
    corner = (slice(y, y + 3), slice(x, x + 3))
    assert np.abs(home_at_96_dpi[corner] - native_home[corner]).max() <= 24


def test_navigation_boxes_end_in_the_guests_grey_line_at_96_dpi(home_at_96_dpi, native_home):
    assert [np.abs(home_at_96_dpi[26, x] - native_home[26, x]).max() <= 8 for x in (150, 300, 600)] == [True] * 3
