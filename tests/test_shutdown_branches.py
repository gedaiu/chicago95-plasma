import sys

import pytest
from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

LOOK_2000 = {"style": "2000", "osName": "Windows 2000", "osCompany": "Microsoft", "edition": "Professional"}
LOOK_1998 = {"style": "1998", "osName": "Windows 98", "osCompany": "", "edition": "Second Edition"}


def write_png(path, width=40, height=20):
    image = QImage(width, height, QImage.Format_ARGB32)
    image.fill(QColor("#336699"))
    image.save(str(path))
    return str(path)


def write_svg(path):
    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20"><rect width="40" height="20" fill="red"/></svg>'
    )
    return str(path)


def make_sound(sound_root, theme, extension="wav"):
    stereo = sound_root / theme / "stereo"
    stereo.mkdir(parents=True)
    sound = stereo / f"system-shutdown.{extension}"
    sound.write_text("")
    return str(sound)


@pytest.fixture
def sound_root(shutdown, tmp_path, monkeypatch):
    root = tmp_path / "sounds"
    monkeypatch.setattr(shutdown, "SOUND_ROOTS", (str(root),))
    return root


@pytest.fixture
def app_for_main(shutdown, qt_app, monkeypatch):
    monkeypatch.setattr(shutdown.chicago95ui, "make_app", lambda _name: qt_app)
    return qt_app


def run_main(shutdown, monkeypatch, *arguments):
    monkeypatch.setattr(sys, "argv", ["chicago95-shutdown", *arguments])
    return shutdown.main()


def test_stand_by_command_suspends_through_systemctl(shutdown):
    assert shutdown.shutdown_command(shutdown.STAND_BY, ["gdbus"]) == ["systemctl", "suspend"]


def test_hibernate_command_hibernates_through_systemctl(shutdown):
    assert shutdown.shutdown_command(shutdown.HIBERNATE, ["gdbus"]) == ["systemctl", "hibernate"]


def test_dos_mode_command_opens_konsole(shutdown):
    assert shutdown.shutdown_command(shutdown.DOS_MODE) == ["konsole"]


def test_shut_down_command_falls_back_to_systemctl_poweroff_without_dbus(shutdown):
    assert shutdown.shutdown_command(shutdown.SHUT_DOWN) == ["systemctl", "poweroff"]


def test_sound_theme_is_chicago95_when_kdeglobals_is_missing(shutdown, tmp_path):
    assert shutdown.chosen_sound_theme(tmp_path / "missing") == "Chicago95"


def test_sound_theme_is_chicago95_when_kdeglobals_has_no_sounds_group(shutdown, tmp_path):
    kdeglobals = tmp_path / "kdeglobals"
    kdeglobals.write_text("[General]\nTheme=Other\n")

    assert shutdown.chosen_sound_theme(kdeglobals) == "Chicago95"


def test_sound_theme_is_chicago95_when_sounds_group_has_no_theme(shutdown, tmp_path):
    kdeglobals = tmp_path / "kdeglobals"
    kdeglobals.write_text("[Sounds]\nEnable=true\n")

    assert shutdown.chosen_sound_theme(kdeglobals) == "Chicago95"


def test_sound_theme_is_the_sounds_group_theme_when_set(shutdown, tmp_path):
    kdeglobals = tmp_path / "kdeglobals"
    kdeglobals.write_text("[General]\nTheme=Other\n[Sounds]\nTheme= Classic \n")

    assert shutdown.chosen_sound_theme(kdeglobals) == "Classic"


def test_shutdown_sound_file_is_the_given_themes_sound(shutdown, sound_root):
    classic_sound = make_sound(sound_root, "Classic")

    assert shutdown.shutdown_sound_file("Classic") == classic_sound


def test_shutdown_sound_file_is_none_when_no_theme_has_a_sound(shutdown, sound_root):
    sound_root.mkdir()

    assert shutdown.shutdown_sound_file("Classic") is None


def test_sound_player_is_pw_play_when_both_players_are_installed(shutdown, path_with, tmp_path):
    path_with("pw-play", "paplay")

    assert shutdown.sound_player() == str(tmp_path / "pw-play")


def test_sound_player_is_paplay_when_only_paplay_is_installed(shutdown, path_with, tmp_path):
    path_with("paplay")

    assert shutdown.sound_player() == str(tmp_path / "paplay")


def test_sound_player_is_none_when_no_player_is_installed(shutdown, path_with):
    path_with()

    assert shutdown.sound_player() is None


def test_safe_font_family_is_monospace_when_no_preferred_font_is_installed(shutdown, qt_app, monkeypatch):
    monkeypatch.setattr(shutdown, "SAFE_FONT_PREFERENCES", ("No Such Font", "Another Missing One"))

    assert shutdown.pick_safe_font_family() == "Monospace"


def test_safe_font_family_is_the_first_installed_preference(shutdown, qt_app, monkeypatch):
    installed_family = shutdown.QFontDatabase.families()[0]
    monkeypatch.setattr(shutdown, "SAFE_FONT_PREFERENCES", ("No Such Font", installed_family))

    assert shutdown.pick_safe_font_family() == installed_family


def test_safe_font_doubles_in_size_when_the_screen_is_twice_as_wide(shutdown, qt_app):
    narrow = shutdown.fit_safe_font("Monospace", 800)
    wide = shutdown.fit_safe_font("Monospace", 1600)

    assert wide.pointSizeF() == pytest.approx(2 * narrow.pointSizeF())


def test_virtual_screen_geometry_is_the_union_of_every_screen(shutdown, qt_app):
    expected = QRect()
    for screen in qt_app.screens():
        expected = expected.united(screen.geometry())

    assert shutdown.virtual_screen_geometry(qt_app) == expected


def test_safe_screen_closes_on_key_press_when_held_until_input(shutdown, qt_app):
    safe_screen = shutdown.SafeScreen(QRect(0, 0, 640, 360), hold_until_input=True)
    safe_screen.show()

    QTest.keyClick(safe_screen, Qt.Key_Space)

    assert safe_screen.isVisible() is False


def test_safe_screen_closes_on_mouse_press_when_held_until_input(shutdown, qt_app):
    safe_screen = shutdown.SafeScreen(QRect(0, 0, 640, 360), hold_until_input=True)
    safe_screen.show()

    QTest.mouseClick(safe_screen, Qt.LeftButton)

    assert safe_screen.isVisible() is False


def test_safe_screen_stays_open_on_key_and_mouse_when_not_held(shutdown, qt_app):
    safe_screen = shutdown.SafeScreen(QRect(0, 0, 640, 360), hold_until_input=False)
    safe_screen.show()

    QTest.keyClick(safe_screen, Qt.Key_Space)
    QTest.mouseClick(safe_screen, Qt.LeftButton)

    assert safe_screen.isVisible() is True
    safe_screen.hold_until_input = True
    safe_screen.close()


def test_dialog_centres_on_the_available_screen_area(shutdown, qt_app):
    dialog = shutdown.LogOffDialog(LOOK_2000)

    shutdown.centre_on_screen(dialog)

    offset = dialog.geometry().center() - dialog.screen().availableGeometry().center()
    assert max(abs(offset.x()), abs(offset.y())) <= 1


def test_log_off_dialog_title_names_the_short_os(shutdown, qt_app):
    assert shutdown.LogOffDialog(LOOK_2000).windowTitle() == "Log Off Windows"


def test_log_off_dialog_asks_the_question_and_rejects_through_no(shutdown, qt_app):
    dialog = shutdown.LogOffDialog(LOOK_2000)
    question_texts = [label.text() for label in dialog.findChildren(shutdown.QLabel)]
    no_button = next(button for button in dialog.findChildren(shutdown.QPushButton) if button.text() == "&No")

    no_button.click()

    assert (shutdown.LogOffDialog.QUESTION in question_texts, dialog.result()) == (True, shutdown.QDialog.Rejected)


def test_shut_down_dialog_2000_chooses_shut_down_when_accepted_with_it_selected(shutdown, qt_app):
    dialog = shutdown.ShutDownDialog(LOOK_2000)
    dialog.combo.setCurrentIndex(1)
    dialog.accept()

    assert dialog.choice == shutdown.SHUT_DOWN


def test_shut_down_dialog_2000_describes_the_selected_choice(shutdown, qt_app):
    dialog = shutdown.ShutDownDialog(LOOK_2000)

    dialog.combo.setCurrentIndex(3)

    assert dialog.description.text() == shutdown.DESCRIPTIONS[shutdown.STAND_BY]


def test_shut_down_dialog_1998_chooses_the_checked_radio_when_accepted(shutdown, qt_app):
    dialog = shutdown.ShutDownDialog(LOOK_1998, include_optional_radio=True)
    dialog.radios[3].setChecked(True)

    dialog.accept()

    assert dialog.choice == shutdown.DOS_MODE


def test_shut_down_dialog_with_unknown_style_lists_the_1995_choices(shutdown, qt_app):
    dialog = shutdown.ShutDownDialog({"style": "3000", "osName": "Windows 95"}, include_optional_radio=True)

    assert dialog.choices == shutdown.CHOICES["1995"]


@pytest.mark.parametrize(
    "style,users,suspend,expected",
    [
        ("1995", ["one"], "yes", False),
        ("1995", ["one", "two"], "yes", True),
        ("1998", [], "na", False),
        ("1998", [], "no", False),
        ("1998", [], "yes", True),
        ("1998", [], "challenge", True),
    ],
)
def test_classic_optional_power_choices_follow_desktop_capability(
    shutdown, monkeypatch, style, users, suspend, expected
):
    from types import SimpleNamespace

    services = SimpleNamespace(ListCachedUsers=lambda **kwargs: users, CanSuspend=lambda **kwargs: suspend)
    monkeypatch.setattr(shutdown.dbus, "SystemBus", lambda: SimpleNamespace(get_object=lambda *args, **kw: services))
    assert shutdown.optional_radio_available(style) is expected


def test_missing_capability_service_keeps_the_optional_action(shutdown, monkeypatch):
    def offline():
        raise shutdown.dbus.DBusException("system bus unavailable")

    monkeypatch.setattr(shutdown.dbus, "SystemBus", offline)
    assert all(shutdown.optional_radio_available(style) for style in ("1995", "1998"))


@pytest.mark.parametrize("style", ["1995", "1998"])
def test_three_choice_dialog_keyboard_selection_agrees_with_help(shutdown, qt_app, monkeypatch, style):
    monkeypatch.setattr(shutdown, "optional_radio_available", lambda _style: False)
    messages = []
    monkeypatch.setattr(shutdown.QMessageBox, "information", lambda _parent, _title, text: messages.append(text))
    dialog = shutdown.ShutDownDialog({"style": style, "osName": "Windows"})
    dialog.show()
    qt_app.processEvents()

    QTest.keyClick(dialog.radios[0], Qt.Key_Down)
    assert dialog.radios[1].isChecked()
    next(button for button in dialog.findChildren(shutdown.QPushButton) if button.text() == "&Help").click()
    assert messages == ["Ends your session, shuts down Windows, and starts Windows again."]
    assert dialog.choice is None and dialog.isVisible()
    QTest.keyClick(dialog.radios[1], Qt.Key_Return)
    assert dialog.choice == shutdown.RESTART


def test_banner_load_is_null_when_path_is_empty(shutdown, qt_app):
    assert shutdown.BrandBanner.load("", 20).isNull() is True


def test_banner_load_is_null_when_path_does_not_exist(shutdown, qt_app, tmp_path):
    assert shutdown.BrandBanner.load(str(tmp_path / "gone.png"), 20).isNull() is True


def test_banner_load_scales_a_png_to_the_given_height(shutdown, qt_app, tmp_path):
    logo = shutdown.BrandBanner.load(write_png(tmp_path / "logo.png"), 10)

    assert (logo.width(), logo.height()) == (20, 10)


def test_banner_load_renders_an_svg_at_the_given_height(shutdown, qt_app, tmp_path):
    logo = shutdown.BrandBanner.load(write_svg(tmp_path / "logo.svg"), 10)

    assert (logo.width(), logo.height()) == (20, 10)


def banner_look(**overrides):
    return {
        "osName": "Windows 2000",
        "osCompany": "Microsoft",
        "edition": "Professional",
        "tagline": "Built on NT",
        "osLogo": "",
        "companyLogo": "",
        **overrides,
    }


def banner_pixels(banner):
    banner.resize(411, 93)
    return banner.grab().toImage()


def test_banner_paints_company_logo_in_the_corner_when_one_is_set(shutdown, qt_app, tmp_path):
    with_logo = shutdown.BrandBanner(banner_look(companyLogo=write_png(tmp_path / "company.png")))
    without_logo = shutdown.BrandBanner(banner_look())

    assert banner_pixels(with_logo) != banner_pixels(without_logo)


def test_banner_paints_login_tagline_and_offset_when_login(shutdown, qt_app):
    look = banner_look()

    assert banner_pixels(shutdown.BrandBanner(look, login=True)) != banner_pixels(shutdown.BrandBanner(look))


def test_banner_paints_no_company_wordmark_when_company_is_empty(shutdown, qt_app):
    named = banner_pixels(shutdown.BrandBanner(banner_look()))
    anonymous = banner_pixels(shutdown.BrandBanner(banner_look(osCompany="")))

    assert named != anonymous


def test_banner_skips_blank_name_parts_between_numbers(shutdown, qt_app):
    banner = shutdown.BrandBanner(banner_look(osName="Win 1 2"))
    banner.resize(411, 93)

    assert banner.grab().isNull() is False


def test_run_command_prints_the_command_when_dry_run(shutdown, capsys):
    shutdown.run_command(["systemctl", "poweroff"], dry_run=True)

    assert capsys.readouterr().out == "dry-run, would run: systemctl poweroff\n"


def test_run_command_starts_the_process_when_not_dry_run(shutdown, tmp_path):
    marker = tmp_path / "started"

    shutdown.run_command(["touch", str(marker)], dry_run=False)

    QTest.qWait(300)
    assert marker.exists() is True


def test_first_restart_waits_for_the_kde_call_to_finish(shutdown, tmp_path, monkeypatch):
    caller = tmp_path / "gdbus"
    reply = tmp_path / "reply"
    caller.write_text('#!/bin/sh\nsleep 0.1\nprintf "%s\\n" "$@" > "$RESTART_REPLY"\n')
    caller.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin")
    monkeypatch.setenv("RESTART_REPLY", str(reply))

    shutdown.run_command(shutdown.shutdown_command(shutdown.RESTART, shutdown.dbus_caller()), dry_run=False)

    assert reply.read_text().splitlines()[-1] == "org.kde.Shutdown.logoutAndReboot"


def test_shutdown_sound_plays_through_the_player_when_both_exist(shutdown, sound_root, path_with, tmp_path, capsys):
    path_with("pw-play")
    sound = make_sound(sound_root, "Chicago95")

    shutdown.play_shutdown_sound(dry_run=True)

    assert capsys.readouterr().out == f"dry-run, would run: {tmp_path / 'pw-play'} {sound}\n"


def test_shutdown_sound_is_silent_when_no_player_is_installed(shutdown, sound_root, path_with, capsys):
    path_with()
    make_sound(sound_root, "Chicago95")

    shutdown.play_shutdown_sound(dry_run=True)

    assert capsys.readouterr().out == ""


def test_login_banner_renders_a_png_scaled_by_the_given_factor(shutdown, qt_app, tmp_path):
    path = tmp_path / "banner.png"

    saved = shutdown.render_login_banner(banner_look(), path, scale=2)

    assert (saved, QImage(str(path)).size().toTuple()) == (True, (822, 186))


def test_grab_widget_saves_the_widget_and_reports_the_path(shutdown, qt_app, tmp_path, capsys):
    path = str(tmp_path / "dialog.png")

    shutdown.grab_widget(shutdown.LogOffDialog(LOOK_2000), path)

    assert (QImage(path).isNull(), capsys.readouterr().out) == (False, f"saved {path}\n")


def test_main_saves_the_shut_down_dialog_for_screenshot(shutdown, app_for_main, monkeypatch, tmp_path, capsys):
    path = str(tmp_path / "shutdown.png")

    exit_code = run_main(shutdown, monkeypatch, "--screenshot", path)

    assert (exit_code, QImage(path).isNull(), capsys.readouterr().out) == (0, False, f"saved {path}\n")


def test_main_saves_the_log_off_dialog_for_screenshot_with_log_off(shutdown, app_for_main, monkeypatch, tmp_path):
    path = str(tmp_path / "logoff.png")

    exit_code = run_main(shutdown, monkeypatch, "--screenshot", path, "--log-off")

    assert (exit_code, QImage(path).isNull()) == (0, False)


def test_main_saves_the_login_banner_and_exits_zero(shutdown, app_for_main, monkeypatch, tmp_path):
    path = tmp_path / "login.png"

    exit_code = run_main(shutdown, monkeypatch, "--login-banner", str(path))

    assert (exit_code, path.exists()) == (0, True)


def test_main_fails_to_save_the_luna_dialog_frame_into_a_missing_folder(shutdown, app_for_main, monkeypatch, tmp_path):
    exit_code = run_main(shutdown, monkeypatch, "--luna-dialog-frame", str(tmp_path / "missing" / "frame.png"))

    assert exit_code == 1


def test_main_saves_the_luna_dialog_frame_with_its_blue_title_and_clear_corner(
    shutdown, app_for_main, monkeypatch, tmp_path
):
    path = tmp_path / "frame.png"

    exit_code = run_main(shutdown, monkeypatch, "--luna-dialog-frame", str(path))

    frame = QImage(str(path))
    assert (
        exit_code,
        (frame.width(), frame.height()),
        frame.pixelColor(60, 0).name(),
        frame.pixelColor(0, 0).alpha(),
        frame.pixelColor(60, 40).alpha(),
    ) == (0, (417, 63), "#0058eb", 0, 0)


def test_main_saves_the_inactive_luna_dialog_frame_beside_the_active_one_with_a_paler_title(
    shutdown, app_for_main, monkeypatch, tmp_path
):
    run_main(shutdown, monkeypatch, "--luna-dialog-frame", str(tmp_path / "frame.png"))

    active, inactive = QImage(str(tmp_path / "frame.png")), QImage(str(tmp_path / "frame-inactive.png"))
    assert (
        (inactive.width(), inactive.height()),
        inactive.pixelColor(200, 10).lightness() > active.pixelColor(200, 10).lightness(),
    ) == ((417, 63), True)


def test_main_saves_the_614_pixel_luna_message_frame_beside_the_dialog_one_with_a_red_close_button(
    shutdown, app_for_main, monkeypatch, tmp_path
):
    run_main(shutdown, monkeypatch, "--luna-dialog-frame", str(tmp_path / "frame.png"))

    message = QImage(str(tmp_path / "frame-message.png"))
    button = message.pixelColor(590, 14)
    assert (
        (message.width(), message.height()),
        button.red() > 150 and button.blue() < 120,
        message.pixelColor(300, 10).name(),
    ) == ((614, 63), True, QImage(str(tmp_path / "frame.png")).pixelColor(300, 10).name())


@pytest.mark.parametrize("style,name", [("2000", "Windows 2000"), ("2001", "Windows XP")])
def test_unlock_banner_preserves_the_native_resource_and_honors_custom_branding(
    shutdown, app_for_main, monkeypatch, tmp_path, style, name
):
    native_path = tmp_path / "native.png"
    custom_path = tmp_path / "custom.png"
    settings = banner_look(style=style, osName=name)
    monkeypatch.setattr(shutdown.chicago95ui, "look_settings", lambda: settings)
    assert run_main(shutdown, monkeypatch, "--lock-banner", str(native_path)) == 0
    settings["osName"] = "Custom workstation"
    assert run_main(shutdown, monkeypatch, "--lock-banner", str(custom_path)) == 0
    native, custom = QImage(str(native_path)), QImage(str(custom_path))
    assert native.size().toTuple() == custom.size().toTuple() == (413, 77)
    assert native != custom


def test_main_exits_one_when_the_login_banner_cannot_be_saved(shutdown, app_for_main, monkeypatch, tmp_path):
    exit_code = run_main(shutdown, monkeypatch, "--login-banner", str(tmp_path / "missing" / "login.png"))

    assert exit_code == 1


def test_main_saves_the_safe_screen_for_screenshot_safe(shutdown, app_for_main, monkeypatch, tmp_path):
    path = str(tmp_path / "safe.png")

    exit_code = run_main(shutdown, monkeypatch, "--screenshot-safe", path)

    assert (exit_code, QImage(path).size().toTuple()) == (0, (1280, 720))


def answer_modal_dialog(accept, choose_radio=None):
    def answer():
        dialog = next(widget for widget in QApplication.topLevelWidgets() if widget.isVisible() and widget.isModal())
        if choose_radio is not None:
            dialog.radios[choose_radio].setChecked(True)
        dialog.accept() if accept else dialog.reject()

    QTimer.singleShot(200, answer)


def test_main_logs_off_when_the_log_off_question_is_confirmed(shutdown, app_for_main, monkeypatch, path_with, capsys):
    path_with("gdbus")
    answer_modal_dialog(accept=True)

    exit_code = run_main(shutdown, monkeypatch, "--log-off", "--dry-run")

    assert (exit_code, capsys.readouterr().out) == (
        0,
        "dry-run, would run: gdbus " + " ".join(shutdown.dbus_caller()[1:]) + " org.kde.Shutdown.logout\n",
    )


def test_switch_user_commands_lock_the_session_then_show_the_greeter_of_the_seat(shutdown, monkeypatch):
    monkeypatch.setenv("XDG_SEAT_PATH", "/org/freedesktop/DisplayManager/Seat1")

    assert shutdown.switch_user_commands() == [
        ["loginctl", "lock-session"],
        [
            "gdbus",
            "call",
            "--system",
            "--dest",
            "org.freedesktop.DisplayManager",
            "--object-path",
            "/org/freedesktop/DisplayManager/Seat1",
            "--method",
            "org.freedesktop.DisplayManager.Seat.SwitchToGreeter",
        ],
    ]


@pytest.mark.parametrize("arguments,chooser", [(("--log-off",), "log_off_choice"), ((), "turn_off_choice")])
def test_main_switches_user_without_logging_off_when_switch_user_is_chosen(
    shutdown, app_for_main, monkeypatch, capsys, arguments, chooser
):
    monkeypatch.setattr(shutdown, chooser, lambda: shutdown.SWITCH_USER)

    exit_code = run_main(shutdown, monkeypatch, *arguments, "--dry-run")

    assert (exit_code, capsys.readouterr().out) == (
        0,
        "".join("dry-run, would run: " + " ".join(command) + "\n" for command in shutdown.switch_user_commands()),
    )


def test_main_runs_nothing_when_log_off_is_cancelled(shutdown, app_for_main, monkeypatch, capsys):
    monkeypatch.setattr(shutdown, "log_off_choice", lambda: None)

    exit_code = run_main(shutdown, monkeypatch, "--log-off", "--dry-run")

    assert (exit_code, capsys.readouterr().out) == (0, "")


def test_main_runs_nothing_when_shut_down_is_cancelled(shutdown, app_for_main, monkeypatch, capsys):
    answer_modal_dialog(accept=False)

    exit_code = run_main(shutdown, monkeypatch, "--dry-run")

    assert (exit_code, capsys.readouterr().out) == (0, "")


def test_main_opens_konsole_when_dos_mode_is_chosen(shutdown, app_for_main, monkeypatch, capsys):
    answer_modal_dialog(accept=True, choose_radio=2)

    exit_code = run_main(shutdown, monkeypatch, "--dry-run")

    assert (exit_code, capsys.readouterr().out) == (0, "dry-run, would run: konsole\n")


def test_main_requests_shutdown_without_claiming_power_is_safe(shutdown, app_for_main, monkeypatch, path_with, capsys):
    path_with()
    answer_modal_dialog(accept=True)
    monkeypatch.setattr(shutdown, "shutting_down_screen", lambda *a, **k: pytest.fail("Premature safe screen"))

    exit_code = run_main(shutdown, monkeypatch, "--dry-run")

    assert (exit_code, capsys.readouterr().out) == (0, "dry-run, would run: systemctl poweroff\n")


@pytest.mark.parametrize("choice", [0, 1])
@pytest.mark.parametrize("dry_run", [False, True])
def test_classic_power_request_never_displays_safe_before_services_stop(
    shutdown, app_for_main, monkeypatch, choice, dry_run
):
    requests = []
    monkeypatch.setattr(shutdown, "turn_off_choice", lambda: choice)
    monkeypatch.setattr(shutdown, "luna_dialogs_wanted", lambda: False)
    monkeypatch.setattr(shutdown, "play_shutdown_sound", lambda dry: None)
    monkeypatch.setattr(shutdown, "shutting_down_screen", lambda *a, **kw: pytest.fail("Premature safe screen"))
    monkeypatch.setattr(shutdown, "run_command", lambda command, dry: requests.append((command, dry)))
    assert run_main(shutdown, monkeypatch, *(["--dry-run"] if dry_run else [])) == 0
    assert requests == [(shutdown.shutdown_command(choice, shutdown.dbus_caller()), dry_run)]


@pytest.mark.parametrize(("flag", "method"), [("--power-off", "logoutAndShutdown"), ("--restart", "logoutAndReboot")])
@pytest.mark.parametrize("accept", [False, True])
def test_aero_power_menu_requires_confirmation(shutdown, app_for_main, monkeypatch, capsys, flag, method, accept):
    monkeypatch.setattr(shutdown, "dbus_caller", lambda: ["mock-session-bus"])
    answer_modal_dialog(accept=accept)
    assert run_main(shutdown, monkeypatch, flag, "--dry-run") == 0
    expected = f"dry-run, would run: mock-session-bus org.kde.Shutdown.{method}\n" if accept else ""
    assert capsys.readouterr().out == expected


def test_luna_dialog_frame_sides_are_the_rows_of_windows_own_border_bitmaps(shutdown, app_for_main):
    from chicago95lunaoriginals import frame as original

    frame = shutdown.luna_dialog_frame(shutdown.LUNA_DIALOG_FRAME_PICTURE)
    sides = {"frame-left": 0, "frame-right": frame.width() - 3}
    for name, left in sides.items():
        rows = original(name, 0)
        shown = [[frame.pixelColor(left + x, 29 + y).getRgb()[:3] for x in range(3)] for y in range(len(rows))]
        # A dialog's three-pixel border leaves out the bitmap's first and third columns.
        assert shown == [[tuple(row[column][:3]) for column in (1, 3, 4)] for row in rows]


def test_luna_dialog_button_pictures_are_windows_own_button_at_75_by_23(shutdown, app_for_main, tmp_path):
    from chicago95lunaoriginals import image

    assert shutdown.save_luna_dialog_frames(str(tmp_path / "luna-dialog-frame.png"))
    for name, state in (("normal", 0), ("pressed", 2), ("disabled", 3), ("default", 4)):
        picture = QImage(str(tmp_path / f"luna-dialog-button-{name}.png"))
        expected = image("button", state, 75, 23).convertToFormat(QImage.Format_RGB32)
        assert picture.convertToFormat(QImage.Format_RGB32) == expected, name


@pytest.mark.parametrize(
    "place, colour",
    [((4, 3), (80, 61, 46)), ((3, 6), (89, 39, 43)), ((71, 6), (88, 39, 43)), ((70, 19), (101, 68, 60))],
)
def test_focus_dot_of_the_luna_dialog_button_has_the_colour_of_the_xp_capture(
    shutdown, app_for_main, tmp_path, place, colour
):
    shutdown.save_luna_dialog_frames(str(tmp_path / "luna-dialog-frame.png"))

    picture = QImage(str(tmp_path / "luna-dialog-button-focused.png"))
    assert picture.pixelColor(*place).getRgb()[:3] == colour


def test_please_wait_caption_of_luna_is_drawn_without_smoothing_like_the_sign_in_dialog(shutdown, app_for_main):
    assert shutdown.LunaStatusDialog.caption_font().styleStrategy() == QFont.NoAntialias
