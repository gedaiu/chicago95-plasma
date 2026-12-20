"""The desktop icons component: the links Setup puts in ~/Desktop and the Folder View layout it asks Plasma for."""

import configparser
import inspect
import re
import subprocess

import chicago95appliers
import pytest
from chicago95appliers import DESKTOP_SCRIPT, desktop_icons_chosen
from chicago95setup import Choices, apply_look
from conftest import REPO, load_script
from js_library import call, load_js_library
from test_install import dry_run_log, run_setup

ICON_THEME = REPO.parent.parent / "Chicago95/Icons/Chicago95"


def chosen(**overrides):
    choices = Choices()
    apply_look(choices, REPO, "1995")
    choices.values.update(overrides)
    return desktop_icons_chosen(choices)


def link(name):
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(REPO / "config/desktop" / name)
    return dict(parser["Desktop Entry"])


def test_desktop_script_asks_folder_view_for_32px_icons_with_narrow_two_line_labels_in_left_columns():
    assert " ".join(DESKTOP_SCRIPT.split()) == (
        "desktops().forEach(desktop => { "
        'if (desktop.type !== "org.kde.plasma.folder") { print("desktop " + desktop.id + " is " + desktop.type + '
        '", not a Folder View: no desktop icons"); return; } '
        'desktop.currentConfigGroup = ["General"]; desktop.writeConfig("iconSize", 1); '
        'desktop.writeConfig("labelWidth", 0); desktop.writeConfig("textLines", 2); '
        'desktop.writeConfig("arrangement", 1); desktop.writeConfig("alignment", 0); desktop.reloadConfig(); });'
    )


def test_aero_desktop_asks_folder_view_for_its_48px_size_and_every_other_look_for_32px():
    # themes/win7/desktop.png: the guest's Recycle Bin picture is 48 pixels, Windows 7's Medium icons.
    assert [chicago95appliers.folder_view_icon_size(style) for style in ("1995", "2001", "luna", "aero")] == [
        1,
        1,
        1,
        2,
    ]


def test_desktop_script_parses_as_javascript(qt_app):
    from PySide6.QtQml import QJSEngine, QJSValue

    assert QJSEngine().evaluate(DESKTOP_SCRIPT).errorType() == QJSValue.ErrorType.ReferenceError


def test_1995_shows_my_computer_inbox_and_the_recycle_bin_and_later_looks_add_my_documents():
    assert (
        chosen(),
        chosen(START_MENU_STYLE="1998"),
        chosen(START_MENU_STYLE="2000"),
    ) == (
        ["computer", "inbox", "recycle"],
        ["computer", "documents", "network", "recycle"],
        ["computer", "documents", "network", "recycle"],
    )


def test_a_saved_choice_picks_the_icons_and_an_empty_choice_or_an_unknown_name_gives_none():
    assert (
        chosen(DESKTOP_ICONS="recycle,computer"),
        chosen(DESKTOP_ICONS=""),
        chosen(DESKTOP_ICONS="evil;rm -rf"),
    ) == (["recycle", "computer"], [], [])


def test_xp_defaults_to_the_recycle_bin_and_preserves_chosen_icons():
    for look in ("2001", "luna"):
        assert chosen(START_MENU_STYLE=look) == ["recycle"]
        assert chosen(START_MENU_STYLE=look, DESKTOP_ICONS="computer,documents") == ["computer", "documents"]


def test_win95_installs_the_native_inbox_icon_and_a_local_inbox(tmp_path):
    result = run_setup(tmp_path, "--components=desktop", "--look=1995")
    assert result.returncode == 0, result.stderr
    icon = tmp_path / ".local/share/chicago95/desktop-icons/1995/inbox.png"
    assert icon.read_bytes() == (REPO / "data/desktop-icons/native/1995/inbox.png").read_bytes()
    inbox = tmp_path / "Mail/Inbox"
    assert inbox.is_dir()
    assert f"URL=file://{inbox}" in (tmp_path / "Desktop/Inbox.desktop").read_text()


def test_dry_run_of_the_desktop_component_copies_the_links_under_their_names_into_the_desktop_folder(tmp_path):
    log = dry_run_log(tmp_path, "--components=desktop", "--look=1998")

    assert sorted(re.findall(r"would: cp \S+ (\S+/Desktop/.+\.desktop)", log)) == sorted(
        f"{tmp_path}/Desktop/{name}.desktop"
        for name in ("My Computer", "My Documents", "Network Neighborhood", "Recycle Bin")
    )


def test_the_2000_look_calls_the_network_my_network_places(tmp_path):
    log = dry_run_log(tmp_path, "--components=desktop", "--look=2000")

    assert ("my-network-places.desktop" in log, "Network Neighborhood" in log) == (True, False)


def test_a_settings_file_limits_the_icons_to_the_saved_ones(tmp_path):
    saved = tmp_path / "setup.conf"
    saved.write_text("DESKTOP_ICONS=recycle\n")
    log = dry_run_log(tmp_path, "--components=desktop", f"--settings={saved}")

    assert re.findall(r"would: cp \S+ \S+/Desktop/(.+)\.desktop", log) == ["Recycle Bin"]


def test_setup_installs_both_native_recycle_bin_bitmaps(tmp_path):
    result = run_setup(tmp_path, "--components=desktop", "--look=1998")
    assert result.returncode == 0, result.stderr
    section = configparser.ConfigParser(interpolation=None)
    section.read(tmp_path / "Desktop/Recycle Bin.desktop")
    for key, name in (("Icon", "recycle-full.png"), ("EmptyIcon", "recycle.png")):
        installed = tmp_path / ".local/share/chicago95/desktop-icons/1998" / name
        assert section["Desktop Entry"][key] == str(installed)
        assert installed.read_bytes() == (REPO / "data/desktop-icons/native/1998" / name).read_bytes()


def test_my_documents_link_points_into_the_home_folder_once_installed(tmp_path):
    (tmp_path / "stubs").mkdir()
    for command in ("systemctl", "gdbus", "kwriteconfig6"):
        (tmp_path / "stubs" / command).write_text("#!/bin/sh\nexit 0\n")
        (tmp_path / "stubs" / command).chmod(0o755)
    subprocess.run(
        [str(REPO / "install.sh"), "--plain", "--yes", "--components=desktop", "--look=1998"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=120,
        env={
            "PATH": f"{tmp_path / 'stubs'}:/usr/bin:/bin",
            "SETUP_OS_RELEASE": "/dev/null",
            "HOME": str(tmp_path),
            "TMPDIR": str(tmp_path),
        },
        check=False,
    )

    assert f"URL=file://{tmp_path}/Documents" in (tmp_path / "Desktop/My Documents.desktop").read_text()


@pytest.mark.parametrize(
    "name, expected",
    [
        ("my-computer.desktop", {"type": "Link", "name": "My Computer", "icon": "computer", "url": "file:///"}),
        (
            "network-neighborhood.desktop",
            {"type": "Link", "name": "Network Neighborhood", "icon": "network-workgroup", "url": "remote:/"},
        ),
        (
            "my-network-places.desktop",
            {"type": "Link", "name": "My Network Places", "icon": "network-workgroup", "url": "remote:/"},
        ),
        (
            "trash.desktop",
            {
                "type": "Link",
                "name": "Recycle Bin",
                "icon": "user-trash-full",
                "emptyicon": "user-trash",
                "url": "trash:/",
            },
        ),
        (
            "my-documents.desktop",
            {"type": "Link", "name": "My Documents", "icon": "folder-documents", "url": "file://@HOME@/Documents"},
        ),
    ],
)
def test_each_link_names_its_place_and_a_chicago95_icon(name, expected):
    entry = link(name)
    icons = {key: value for key, value in entry.items() if key in ("icon", "emptyicon")}

    assert (
        {key: entry[key] for key in expected},
        [icon for icon in icons.values() if ICON_THEME.exists() and not list(ICON_THEME.glob(f"*/32/{icon}.png"))],
    ) == (expected, [])


def test_an_auto_choice_takes_the_looks_own_icons():
    assert chosen(DESKTOP_ICONS="auto", START_MENU_STYLE="1998") == [
        "computer",
        "documents",
        "network",
        "recycle",
    ]


def test_every_control_panel_choice_is_one_setup_understands():
    control_panel = load_script("chicago95-control-panel")

    assert [chosen(DESKTOP_ICONS=value) for _label, value in control_panel.DESKTOP_ICON_CHOICES] == [
        ["computer", "inbox", "recycle"],
        [],
        ["computer", "inbox", "recycle"],
        ["computer", "network", "recycle"],
        ["computer", "documents", "network", "recycle"],
    ]


def test_effects_tab_offers_the_desktop_icon_sets_and_reports_the_saved_one(qt_app):
    control_panel = load_script("chicago95-control-panel")
    saved = control_panel.build_tab(
        "Display", "Effects", {"DESKTOP_ICONS": "computer,network,recycle"}, control_panel.Actions()
    )
    unset = control_panel.build_tab("Display", "Effects", {}, control_panel.Actions())

    assert (saved.values()["DESKTOP_ICONS"], unset.values()["DESKTOP_ICONS"]) == ("computer,network,recycle", "auto")


@pytest.mark.parametrize(
    ("look", "scale", "expected"),
    [
        ("2000", 1.25, "Chicago95 Windows XP Menu 120 DPI"),
        ("2001", 1.25, "Chicago95 Windows XP Menu 120 DPI"),
        ("luna", 1.25, "Chicago95 Windows XP Menu 120 DPI"),
        ("luna", 1, ""),
        ("1998", 1.25, ""),
        ("aero", 1.25, ""),
    ],
)
def test_desktop_menu_takes_the_measured_tahoma_menu_strike_for_nt_looks_at_120_dpi(qt_app, look, scale, expected):
    library = load_js_library(REPO / "data/desktop-icons/classicFonts.js")
    families = ["Chicago95 Windows 98 120 DPI", "Chicago95 Windows XP Menu 120 DPI", "Tahoma"]
    assert call(library, "menuStrikeFamily", look, scale, families) == expected
    assert call(library, "menuStrikeFamily", look, scale, ["Tahoma"]) == ""


def test_folder_view_patch_installs_every_file_the_desktop_qml_loads_at_run_time():
    loaded = {file.name for file in (REPO / "data/desktop-icons").iterdir() if file.suffix in (".qml", ".js", ".qsb")}
    installed = set(re.findall(r'"([\w.-]+\.(?:qml|js|qsb))"', inspect.getsource(chicago95appliers)))
    assert loaded - installed == set()


def test_folder_view_patch_installs_the_aero_selection_and_gutter_art_the_desktop_menu_draws():
    menu = (REPO / "data/desktop-icons/DesktopContextMenu.qml").read_text()
    drawn = set(re.findall(r'"(aero-menu-[a-z]+\.svg)"', menu))
    installed = set(re.findall(r'"(aero-menu-[a-z]+\.svg)"', inspect.getsource(chicago95appliers)))
    assert (drawn, installed) == ({"aero-menu-selection.svg", "aero-menu-gutter.svg"},) * 2


@pytest.mark.parametrize("column", (28, 29, 30), ids=["gutter", "gutter-line", "gutter-highlight"])
def test_aero_menu_selection_is_glass_that_shows_the_native_gutter_through(qt_app, column):
    from PIL import Image
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QColor, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    with Image.open(REPO.parent / "tests/references/themes/win7/desktop/context-menu.png") as reference:
        native = reference.convert("RGB")

    def focused_over(backdrop):
        canvas = QImage(12, 22, QImage.Format.Format_RGB32)
        canvas.fill(QColor(*backdrop))
        painter = QPainter(canvas)
        QSvgRenderer(str(REPO / "aero/plasma-style/menu-selection.svg")).render(painter, QRectF(0, 0, 12, 22))
        painter.end()
        return [canvas.pixelColor(6, row).getRgb()[:3] for row in range(22)]

    def gutter_minus_face(gutter, face):
        return [tuple(a - b for a, b in zip(*pixels, strict=True)) for pixels in zip(gutter, face, strict=True)]

    # Row 150 is an idle command, rows 159 to 180 the focused one. Column 150 is the plain menu face.
    drawn = gutter_minus_face(focused_over(native.getpixel((column, 150))), focused_over(native.getpixel((150, 150))))
    rows = range(159, 181)
    assert drawn == gutter_minus_face(
        [native.getpixel((column, row)) for row in rows], [native.getpixel((150, row)) for row in rows]
    )
