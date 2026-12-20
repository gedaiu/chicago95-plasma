import json
import sys

import showcase
from conftest import REPO

sys.path.insert(0, str(REPO.parent / "tests/luna"))

SP3_PROGRAMS = [
    "Internet Explorer",
    "Outlook Express",
    "MSN",
    "Windows Media Player",
    "Windows Messenger",
    "Tour Windows XP",
    "Files and Settings Transfer Wizard",
]


def test_windows_xp_manifest_names_the_captures_user_ref_its_chess_portrait_and_its_seven_programs():
    manifest = json.loads((REPO.parent / "tests/references/themes/winxp/manifest.json").read_text())
    described = {key: manifest.get(key) for key in ("start_menu_user", "start_menu_portrait", "start_menu_programs")}

    assert described == {
        "start_menu_user": "ref",
        "start_menu_portrait": "lock-screen/chess.png",
        "start_menu_programs": SP3_PROGRAMS,
    }


def test_luna_fixture_lists_the_captures_seven_programs_with_the_browser_and_the_mail_client_first():
    apps = showcase.luna_start_menu_apps(SP3_PROGRAMS)

    assert [(app["name"], app["categories"]) for app in apps] == [
        ("Internet Explorer", ["WebBrowser"]),
        ("Outlook Express", ["Email"]),
        *((name, ["Utility"]) for name in SP3_PROGRAMS[2:]),
    ]


def test_luna_fixture_without_a_capture_keeps_the_showcases_firefox_thunderbird_and_six_most_used():
    assert [app["name"] for app in showcase.luna_start_menu_apps()][:8] == [
        "Firefox",
        "Thunderbird",
        "Documents",
        "Pictures",
        "Music",
        "Calculator",
        "Notepad",
        "Terminal",
    ]


def test_sp3_programs_use_the_xp_themes_butterfly_media_player_messenger_tour_and_wizard_icons():
    apps = showcase.luna_start_menu_apps(SP3_PROGRAMS)
    assert [(app["name"], app["icon"]) for app in apps[2:]] == [
        ("MSN", "im-msn"),
        ("Windows Media Player", "emblem-videos"),
        ("Windows Messenger", "empathy"),
        ("Tour Windows XP", "tour"),
        ("Files and Settings Transfer Wizard", "wizard"),
    ]
