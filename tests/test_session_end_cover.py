"""While a confirmed shut down closes the session, 98, 2000 and XP Classic leave the desktop's colour on the screen
and 2000 says what it is doing in a status dialog; 95 shows nothing. tests/visual/parity.py compares the pixels
with the guests' frames."""

import sys
from types import SimpleNamespace

import chicago95ui
import pytest
from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QPalette

BRANDING = {**chicago95ui.look_settings(), "osCompany": "Microsoft", "osLogo": ""}
LOOK_2000 = {**BRANDING, "style": "2000", "osName": "Windows 2000"}
LOOK_1998 = {**BRANDING, "style": "1998", "osName": "Windows 98"}
LOOK_XP_CLASSIC = {**BRANDING, "style": "2001", "osName": "Windows XP"}
SCREEN = QRect(0, 0, 1024, 768)


@pytest.fixture
def loading_settings(shutdown, tmp_path, monkeypatch):
    path = tmp_path / "settings.js"
    monkeypatch.setattr(shutdown, "SPLASH_SETTINGS", str(path))
    return path


@pytest.fixture
def cover(shutdown, qt_app, loading_settings):
    covers = []

    def build(look, colour="#3a6ea5"):
        loading_settings.write_text(f'.pragma library\nvar desktopColor = "{colour}"\n')
        covers.append(shutdown.ClearedDesktop(SCREEN, look))
        return covers[-1]

    yield build
    for shown in covers:
        shown.close()


def test_desktop_colour_is_teal_without_loading_screen_settings(shutdown, loading_settings):
    assert shutdown.desktop_colour() == QColor("#008080")


def test_desktop_colour_is_teal_when_the_loading_screen_settings_name_blue_instead_of_a_hex_colour(
    shutdown, loading_settings
):
    loading_settings.write_text('.pragma library\nvar desktopColor = "blue"\n')
    assert shutdown.desktop_colour() == QColor("#008080")


def test_desktop_colour_is_3a6ea5_when_the_loading_screen_settings_say_3a6ea5(shutdown, loading_settings):
    loading_settings.write_text('.pragma library\nvar style = "2000"\nvar desktopColor = "#3a6ea5"\n')
    assert shutdown.desktop_colour() == QColor("#3a6ea5")


@pytest.mark.parametrize("style", ["1995", "aero"])
def test_session_end_cover_is_none_in_a_look_whose_guest_shows_nothing(shutdown, monkeypatch, style):
    monkeypatch.setattr(shutdown, "luna_dialogs_wanted", lambda: False)
    monkeypatch.setattr(shutdown.chicago95ui, "look_settings", lambda: {"style": style, "osName": "Windows"})
    assert shutdown.session_end_cover(SimpleNamespace()) is None


def test_98_cover_is_the_desktop_colour_without_a_status_dialog(cover):
    cleared = cover(LOOK_1998, "#008080")
    assert (cleared.palette().color(QPalette.Window), cleared.status) == (QColor("#008080"), None)


def test_xp_classic_cover_starts_as_the_desktop_colour_without_a_status_dialog(cover):
    cleared = cover(LOOK_XP_CLASSIC)
    assert (cleared.palette().color(QPalette.Window), cleared.status) == (QColor("#3a6ea5"), None)


def test_xp_classic_cover_turns_black_when_it_says_windows_is_shutting_down(cover):
    cleared = cover(LOOK_XP_CLASSIC)
    cleared.say(0)
    assert (cleared.palette().color(QPalette.Window), cleared.statuses, cleared.status.label.text()) == (
        QColor("#000000"),
        ["Windows is shutting down..."],
        "Windows is shutting down...",
    )


def test_xp_classic_status_dialog_is_417x144_centred_a_third_of_the_way_down_1024x768(cover):
    cleared = cover(LOOK_XP_CLASSIC)
    cleared.show()
    cleared.say(0)
    assert cleared.status.geometry() == QRect(303, 208, 417, 144)


def test_xp_classic_status_dialog_frame_is_luna_blue_with_clear_rounded_top_corners(cover):
    cleared = cover(LOOK_XP_CLASSIC)
    cleared.say(0)
    frame = cleared.status.frame
    assert (
        frame.size().toTuple(),
        frame.pixelColor(0, 0).alpha(),
        frame.pixelColor(200, 0),
        frame.pixelColor(200, 143),
    ) == (
        (417, 144),
        0,
        QColor("#0058ee"),
        QColor("#00138c"),
    )


def test_2000_cover_keeps_the_desktop_colour_when_it_says_windows_is_shutting_down(cover):
    cleared = cover(LOOK_2000)
    cleared.say(1)
    assert (cleared.palette().color(QPalette.Window), cleared.status.label.text()) == (
        QColor("#3a6ea5"),
        "Windows is shutting down...",
    )


def test_2000_cover_says_saving_your_settings_then_windows_is_shutting_down(cover):
    cleared = cover(LOOK_2000)
    assert (cleared.statuses, cleared.status.label.text()) == (
        ["Saving your settings...", "Windows is shutting down..."],
        "Saving your settings...",
    )


def test_2000_cover_names_fedora_shutting_down_when_branded_fedora_linux_44(cover):
    cleared = cover({**LOOK_2000, "osName": "Fedora Linux 44"})
    assert cleared.statuses[1] == "Fedora Linux is shutting down..."


def test_2000_status_dialog_is_417x144_centred_a_third_of_the_way_down_1024x768(cover):
    cleared = cover(LOOK_2000)
    cleared.show()
    assert cleared.status.geometry() == QRect(303, 208, 417, 144)


def test_2000_status_dialog_has_no_close_button_and_an_active_title(cover):
    status = cover(LOOK_2000).status
    assert (status.close_rect(), status.title_state()) == (QRect(), "active")


def test_dialog_without_a_close_button_ignores_a_press_where_the_button_would_be(qt_app):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    dialog = chicago95ui.ClassicDialog("Please wait...", "2000", (409, 120), 4, close_button=False)
    dialog.show()
    QTest.mouseClick(dialog, Qt.LeftButton, pos=QPoint(dialog.width() - 12, 10))
    assert (dialog.held, dialog.isVisible()) == (False, True)
    dialog.close()


def test_2000_banner_strip_at_410_advances_5_pixels_and_wraps_to_4_at_the_411_pixel_client(cover):
    status = cover(LOOK_2000).status
    status.strip_timer.stop()
    status.banner.strip_travel = 410
    status.banner.advance_strip()
    assert status.banner.strip_travel == 4


def test_2000_status_dialog_keeps_the_drawn_banner_and_a_still_strip_when_branded_fedora(cover):
    status = cover({**LOOK_2000, "osName": "Fedora Linux 44", "osCompany": "Fedora"}).status
    assert (hasattr(status, "banner"), status.strip_timer.isActive()) == (False, False)


@pytest.mark.parametrize("action", ["poweroff", "restart"])
def test_2000_shut_down_shows_the_cover_before_the_backend_request(shutdown, monkeypatch, action):
    events, timers = [], []

    class Cover:
        STATUSES = shutdown.ClearedDesktop.STATUSES

        def __init__(self, geometry, look):
            events.append(("cover", geometry, look["style"]))

        def showFullScreen(self):
            events.append("shown")

    def event_loop():
        for _delay, callback in sorted(timers, key=lambda item: item[0]):
            callback()
        return 0

    app = SimpleNamespace(exec=event_loop, quit=lambda: events.append("quit"))
    monkeypatch.setattr(shutdown.chicago95ui, "make_app", lambda name: app)
    monkeypatch.setattr(shutdown.chicago95ui, "look_settings", lambda: LOOK_2000)
    monkeypatch.setattr(shutdown, "virtual_screen_geometry", lambda app: SCREEN)
    monkeypatch.setattr(shutdown, "ClearedDesktop", Cover)
    monkeypatch.setattr(shutdown, "luna_dialogs_wanted", lambda: False)
    monkeypatch.setattr(shutdown, "play_shutdown_sound", lambda dry_run: None)
    monkeypatch.setattr(shutdown, "dbus_caller", lambda: ["mock-dbus"])
    monkeypatch.setattr(shutdown, "run_command", lambda command, dry_run: events.append(command))
    monkeypatch.setattr(shutdown, "QTimer", SimpleNamespace(singleShot=lambda delay, cb: timers.append((delay, cb))))
    choice = {"poweroff": shutdown.SHUT_DOWN, "restart": shutdown.RESTART}[action]
    monkeypatch.setattr(shutdown, "turn_off_choice", lambda: choice)
    monkeypatch.setattr(sys, "argv", ["chicago95-shutdown"])
    assert shutdown.main() == 0
    assert events == [("cover", SCREEN, "2000"), "shown", shutdown.shutdown_command(choice, ["mock-dbus"]), "quit"]
    assert [delay for delay, _callback in timers] == [shutdown.SAFE_SCREEN_DELAY_MS]
