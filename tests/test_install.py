import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import chicago95appliers
import pytest
from chicago95setup import Setup
from conftest import REPO, installed_menus_qss, run_bash_with_steps


@pytest.mark.parametrize(
    ("look", "dpi", "family"),
    [
        ("1995", 96, "Chicago95 Windows 95"),
        ("1998", 120, "Chicago95 Windows 98 120 DPI"),
        ("2000", 120, "Chicago95 Windows 2000 Tahoma"),
        ("2001", 96, "Tahoma"),
    ],
)
def test_setup_selects_the_locally_imported_windows_classic_fonts(tmp_path, look, dpi, family):
    output = run_bash_with_steps(
        tmp_path,
        f"SETUP_WIDGET_STYLE=classic; SETUP_START_MENU_STYLE={look}; SETUP_DPI={dpi}; "
        f'fc-list() {{ echo "{family}"; }}; '
        'kconf() { echo "$*"; }; set_gtk_font() { echo "GTK $*"; }; '
        "install_pixel_font_rule() { :; }; step_fonts",
    )
    assert f"kdeglobals General font {family},8.25,-1,5,50,0,0,0,0,0" in output
    assert f"kdeglobals WM activeFont {family},8.25,-1,5,75,0,0,0,0,0" in output
    assert f"GTK {family} 8.25" in output


def test_dry_run_of_sddm_component_writes_the_zz_override_without_asking_for_a_password(tmp_path):
    result = subprocess.run(
        [str(REPO / "install.sh"), "--plain", "--yes", "--dry-run", "--components=sddm"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=60,
        env={"PATH": "/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path), "TMPDIR": str(tmp_path)},
        check=False,
    )
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()

    assert (
        result.returncode,
        "Administrator password" in result.stdout,
        "would: sudo tee /etc/sddm.conf.d/zz-chicago95.conf" in log,
    ) == (0, False, True)


def run_setup(home, *arguments):
    stubs = home / "stubs"
    stubs.mkdir(exist_ok=True)
    for command in (
        "systemctl",
        "gdbus",
        "qdbus",
        "qdbus6",
        "kwriteconfig6",
        "plasma-apply-colorscheme",
        "plasma-apply-desktoptheme",
        "plasma-apply-cursortheme",
        "xrdb",
    ):
        (stubs / command).write_text("#!/bin/sh\nexit 0\n")
        (stubs / command).chmod(0o755)
    (stubs / "plasmashell").write_text("#!/bin/sh\necho plasmashell 6.8.2\n")
    (stubs / "plasmashell").chmod(0o755)
    return subprocess.run(
        [str(REPO / "install.sh"), "--plain", "--yes", *arguments],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=120,
        env={"PATH": f"{stubs}:/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(home), "TMPDIR": str(home)},
        check=False,
    )


@pytest.mark.parametrize("install_succeeds", [True, False])
def test_setup_continues_after_requesting_missing_font_packages(tmp_path, install_succeeds):
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    scripts = {
        "dnf": "exit 0",
        "sudo": 'echo "$*" >> "$HOME/sudo.log"\n'
        + ('test "$1" != dnf || touch "$HOME/font-ready"' if install_succeeds else 'test "$1" = -n'),
        "python3": 'case "$2" in *fontTools.fontBuilder*) test -f "$HOME/font-ready"; exit $?;; esac\n'
        'case "$1" in */make_nt_dialog_fonts.py) touch "$HOME/dialog-generator-ran"; '
        'test -f "$HOME/font-ready"; exit $?;; esac\n'
        'exec /usr/bin/python3 "$@"',
    }
    for name, script in scripts.items():
        executable = stubs / name
        executable.write_text(f"#!/bin/sh\n{script}\n")
        executable.chmod(0o755)
    result = run_setup(tmp_path, "--components=lockscreen", "--look=2000")
    assert result.returncode == 0, result.stderr
    assert "dnf install -y python3-fonttools python3-pillow" in (tmp_path / "sudo.log").read_text()
    assert ("Font preparation skipped" in result.stdout) == (not install_succeeds)
    assert (tmp_path / "dialog-generator-ran").exists() == install_succeeds


def test_reinstall_keeps_the_original_file_as_the_only_backup_and_lists_it_once(tmp_path):
    launcher = tmp_path / ".local/share/applications/qmmp.desktop"
    launcher.parent.mkdir(parents=True)
    launcher.write_text("original launcher\n")

    first, second = (
        run_setup(tmp_path, "--components=winamp"),
        (time.sleep(1.1), run_setup(tmp_path, "--components=winamp"))[1],
    )
    backups = sorted(
        path.read_text()
        for path in (tmp_path / ".local/share/chicago95").glob("backup-*/.local/share/applications/qmmp.desktop")
    )
    manifest = (tmp_path / ".local/share/chicago95/installed-files.txt").read_text().splitlines()

    assert (first.returncode, second.returncode, backups, manifest.count(str(launcher))) == (
        0,
        0,
        ["original launcher\n"],
        1,
    )


def test_dry_run_of_the_2000_look_uses_the_vector_flag_for_the_loading_screen(tmp_path):
    subprocess.run(
        [str(REPO / "install.sh"), "--plain", "--yes", "--dry-run", "--look=2000", "--components=splash"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=60,
        env={"PATH": "/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path), "TMPDIR": str(tmp_path)},
        check=False,
    )
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()

    assert f"{REPO}/sddm/Chicago95Plasma/Windows2000Flag.svg" in log
    assert "fetch-waving-flag.py" not in log


def test_login_theme_settings_carry_title_message_and_picture_without_banner_texts(tmp_path):
    script = (
        f'REPO={REPO}; source {REPO}/setup/steps.sh; SETUP_LOGIN_TITLE="Welcome to %h"; '
        'SETUP_LOGIN_MESSAGE="Hi & welcome"; SETUP_LOGIN_ICON=padlock; sddm_theme_conf'
    )
    settings = subprocess.run(
        ["bash", "-c", script],
        capture_output=True,
        text=True,
        timeout=30,
        env={"PATH": "/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path)},
        check=False,
    ).stdout.splitlines()

    assert (
        {"loginTitle=Welcome to %h", "loginMessage=Hi & welcome", "loginIcon=login-icon.svg"} <= set(settings),
        [line for line in settings if line.startswith("brand") and not line.endswith("=")],
    ) == (True, [])


def test_task_fonts_build_the_dialog_strikes_beside_each_imported_tahoma(tmp_path):
    fonts = tmp_path / ".local/share/fonts/Chicago95"
    (fonts / "Windows2000").mkdir(parents=True)
    (fonts / "Windows2000/tahoma.ttf").touch()
    log = tmp_path / "setup.log"
    script = (
        f"REPO={REPO}; source {REPO}/setup/steps.sh; SETUP_DRY_RUN=1; SETUP_LOG={log}; "
        "SETUP_HAS_FONT_TOOLS=1; install_nt_task_fonts"
    )
    subprocess.run(
        ["bash", "-c", script],
        timeout=30,
        env={"PATH": "/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path)},
        check=True,
    )
    built = [line.strip() for line in log.read_text().splitlines() if "make_nt_dialog_fonts.py" in line]

    assert built == [f"would: python3 {REPO}/setup/make_nt_dialog_fonts.py 2000 {fonts}/Windows2000"]


def test_task_fonts_build_the_unsmoothed_field_text_of_the_2000_sign_in_from_its_tahoma(tmp_path):
    fonts = import_tahoma(tmp_path, "Windows2000")
    log = tmp_path / "setup.log"
    run_bash_with_steps(tmp_path, f"SETUP_DRY_RUN=1; SETUP_LOG={log}; SETUP_HAS_FONT_TOOLS=1; install_nt_task_fonts")

    built = f"make_nt_field_font.py {fonts}/tahoma.ttf {fonts}/Tahoma-96-Regular.ttf field-2000"
    assert built in log.read_text()


@pytest.mark.parametrize("name, shade", [("Caption-96-Bold", ""), ("Caption-Shadow-96-Bold", " shadow")])
def test_task_fonts_build_the_luna_caption_and_its_shadow_from_an_imported_trebuchet(tmp_path, name, shade):
    fonts = tmp_path / ".local/share/fonts/Chicago95/WindowsXP"
    fonts.mkdir(parents=True)
    (fonts / "trebucbd.ttf").touch()
    log = tmp_path / "setup.log"
    run_bash_with_steps(tmp_path, f"SETUP_DRY_RUN=1; SETUP_LOG={log}; SETUP_HAS_FONT_TOOLS=1; install_nt_task_fonts")

    generator = f"python3 {REPO}/setup/make_nt_caption_font.py"
    assert f"would: {generator} {fonts}/trebucbd.ttf {fonts}/{name}.ttf{shade}\n" in log.read_text()


def test_dry_run_of_the_2000_login_draws_the_banner_with_the_shut_down_code(tmp_path):
    subprocess.run(
        [str(REPO / "install.sh"), "--plain", "--yes", "--dry-run", "--login-style=2000", "--components=sddm"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=60,
        env={"PATH": "/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path), "TMPDIR": str(tmp_path)},
        check=False,
    )
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()

    assert (
        f"would: env QT_QPA_PLATFORM=offscreen python3 {REPO}/bin/chicago95-shutdown "
        f"--login-banner {tmp_path}/.local/share/chicago95/login-banner.png"
    ) in log


def test_dry_run_of_the_2000_look_alone_writes_the_look_before_redrawing_the_bevels(tmp_path):
    """chicago95-sync-colors draws the decoration and the taskbar with the look's bevel colours, read from
    chicago95rc: the look step writes it even without the Start menu."""
    subprocess.run(
        [str(REPO / "install.sh"), "--plain", "--yes", "--dry-run", "--look=2000", "--components=look"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=60,
        env={"PATH": "/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path), "TMPDIR": str(tmp_path)},
        check=False,
    )
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()
    style = log.find("would: kwriteconfig6 --file chicago95rc --group StartMenu --key style 2000")
    redraw = log.find("chicago95-sync-colors --force")

    assert -1 < style < redraw, (style, redraw)


def test_dry_run_of_the_base_theme_selects_chicago95_for_gtk_3_and_4(tmp_path):
    """GTK programs draw their own widgets, and GTK 4 its own title bars: both take the classic theme."""
    subprocess.run(
        [str(REPO / "install.sh"), "--plain", "--yes", "--dry-run", "--components=base"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=60,
        env={
            "PATH": "/usr/bin:/bin",
            "SETUP_OS_RELEASE": "/dev/null",
            "HOME": str(tmp_path),
            "TMPDIR": str(tmp_path),
            "CHICAGO95_SRC": str(Path.home() / "src/Chicago95"),
        },
        check=False,
    )
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()

    assert [
        f"would: kwriteconfig6 --file {tmp_path}/.config/gtk-{version}/settings.ini "
        "--group Settings --key gtk-theme-name Chicago95" in log
        for version in ("3.0", "4.0")
    ] == [True, True]


def test_dry_run_of_the_windows_2000_sounds_selects_that_theme_for_plasma(tmp_path):
    subprocess.run(
        [str(REPO / "install.sh"), "--plain", "--yes", "--dry-run", "--sounds=Windows2000", "--components=sounds"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=60,
        env={"PATH": "/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path), "TMPDIR": str(tmp_path)},
        check=False,
    )
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()

    assert [
        line in log
        for line in (
            "would: kwriteconfig6 --file kdeglobals --group Sounds --key Theme Windows2000",
            f"would: cp -r {REPO}/data/sound-themes/Windows2000 {tmp_path}/.local/share/sounds/Windows2000",
        )
    ] == [True, True]


def test_dry_run_of_the_2000_look_puts_the_2000_toolbar_buttons_over_its_icon_set(tmp_path):
    subprocess.run(
        [
            str(REPO / "install.sh"),
            "--plain",
            "--yes",
            "--dry-run",
            "--look=2000",
            "--icons=chicago95",
            "--components=look",
        ],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=60,
        env={"PATH": "/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path), "TMPDIR": str(tmp_path)},
        check=False,
    )
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()

    assert [
        line in log
        for line in (
            f"would: cp -r {REPO}/data/toolbar-icons/2000 {tmp_path}/.local/share/icons/Chicago95-Toolbar/actions/22",
            "would: kwriteconfig6 --file kdeglobals --group Icons --key Theme Chicago95-Toolbar",
        )
    ] == [True, True]


@pytest.mark.parametrize(
    ("look", "bevel", "buttons"), (("1995", "1995", "1995"), ("1998", "1995", "1998"), ("2000", "2000", "2000"))
)
def test_each_classic_look_installs_its_own_explorer_buttons(tmp_path, look, bevel, buttons):
    run_bash_with_steps(
        tmp_path, f"SETUP_LOOK={look}; SETUP_START_MENU_STYLE={look}; SETUP_BEVEL={bevel}; install_toolbar_icons SE98"
    )
    installed = tmp_path / ".local/share/icons/Chicago95-Toolbar/actions/22"
    native = REPO / "data/toolbar-icons" / buttons
    assert {icon.name: icon.read_bytes() for icon in installed.iterdir()} == {
        icon.name: icon.read_bytes() for icon in native.iterdir()
    }


def test_every_run_writes_the_look_into_each_taskbar_applet(tmp_path):
    """A taskbar built under one look follows the next: Start, the task list (its Quick Launch shows from
    1998 on), the tray and the clock each take the chosen look."""
    written = taskbar_script_written(tmp_path, "SETUP_START_MENU_STYLE=2000")

    assert [
        f"'{applet}'" in written
        for applet in ("org.chicago95.start", "org.chicago95.tasks", "org.chicago95.trayframe", "org.chicago95.clock")
    ] == [True] * 4
    assert written.count("widget.writeConfig('look', \"2000\")") == 1  # one loop over the four applets


def test_an_empty_quick_launch_gets_the_default_programs_on_a_look_that_shows_it(tmp_path):
    """A taskbar first built under 1995 saved an empty Quick Launch; the defaults come from the task
    list's own settings file."""
    written = taskbar_script_written(tmp_path, "SETUP_START_MENU_STYLE=1998")

    assert 'readConfig("launchers"' in written and '"applications:firefox.desktop"' in written


def test_load_settings_with_saved_login_title_puts_it_in_the_login_theme_conf(tmp_path):
    saved = tmp_path / "setup.conf"
    saved.write_text("LOGIN_TITLE=Hello from settings\n")

    theme_conf = run_bash_with_steps(tmp_path, f"load_settings {saved}; sddm_theme_conf")

    assert "loginTitle=Hello from settings" in theme_conf


@pytest.mark.parametrize(
    ("screen_scale", "line"), [("1", "scale=1"), ("1.25", "scale=1.25"), ("1.5", "scale=1.5"), ("3", "scale=3")]
)
def test_login_theme_conf_preserves_the_session_scale(tmp_path, screen_scale, line):
    theme_conf = run_bash_with_steps(tmp_path, f"SETUP_SCALE={screen_scale}; sddm_theme_conf")
    assert line in theme_conf


def test_boot_and_greeter_use_the_primary_output_geometry_and_fractional_scale(tmp_path, monkeypatch):
    import chicago95setup

    dump = tmp_path / "outputs"
    dump.write_text(
        "Output: 1 HDMI-A-1\n enabled\n priority 2\n Geometry: 0,0 1920x1080\n Scale: 1\n"
        "Output: 2 DP-1\n enabled\n priority 1\n Geometry: 1920,0 2560x1440\n Scale: 1.5\n"
    )
    doctor = tmp_path / "kscreen-doctor"
    doctor.write_text(f'#!/bin/sh\ncat "{dump}"\n')
    doctor.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")
    assert chicago95setup.detect_screen({"DISPLAY": ":1"}) == ("2560", "1440", "1.5")
    lines = run_bash_with_steps(
        tmp_path,
        f"""
        source {REPO}/setup/detect.sh
        export WAYLAND_DISPLAY=wayland-test
        kscreen-doctor() {{ cat {dump}; }}
        detect_screen
        echo "$SETUP_WIDTH $SETUP_HEIGHT $SETUP_DPI"
        sddm_theme_conf
    """,
    )
    assert "2560 1440 144" in lines
    assert "scale=1.5" in lines
    assert "scaleResolution=3840x2160" in lines


def test_headless_install_leaves_the_login_scale_automatic(tmp_path):
    settings = run_bash_with_steps(tmp_path, "SETUP_SCREEN_SOURCE=default SETUP_SCALE=1 sddm_theme_conf")
    assert "scale=0" in settings
    assert "scaleResolution=" in settings


def test_login_theme_conf_without_a_known_scale_leaves_the_theme_to_pick_one(tmp_path):
    theme_conf = run_bash_with_steps(tmp_path, "unset SETUP_SCALE; sddm_theme_conf")
    assert "scale=0" in theme_conf


def test_dry_run_with_settings_file_applies_the_saved_sound_theme(tmp_path):
    saved = tmp_path / "setup.conf"
    saved.write_text("SOUND_THEME=Windows2000\n")
    subprocess.run(
        [str(REPO / "install.sh"), "--plain", "--yes", "--dry-run", f"--settings={saved}", "--components=sounds"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=60,
        env={"PATH": "/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path), "TMPDIR": str(tmp_path)},
        check=False,
    )
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()

    assert "sounds=Windows2000" in log


def test_settings_file_with_command_substitution_and_unknown_keys_runs_nothing(tmp_path):
    saved = tmp_path / "setup.conf"
    saved.write_text(f"EVIL=$(touch {tmp_path}/unknown-key)\nLOGIN_TITLE=$(touch {tmp_path}/known-key)\n")

    theme_conf = run_bash_with_steps(tmp_path, f"load_settings {saved}; sddm_theme_conf")

    assert (
        (tmp_path / "unknown-key").exists(),
        (tmp_path / "known-key").exists(),
        f"loginTitle=$(touch {tmp_path}/known-key)" in theme_conf,
    ) == (False, False, True)


def test_settings_with_look_2000_and_custom_active_title_keep_the_looks_inactive_title(tmp_path):
    saved = tmp_path / "setup.conf"
    saved.write_text("LOOK=2000\nTITLE_ACTIVE=#FF0000\n")
    subprocess.run(
        [str(REPO / "install.sh"), "--plain", "--yes", "--dry-run", f"--settings={saved}", "--components=look"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=60,
        env={"PATH": "/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path), "TMPDIR": str(tmp_path)},
        check=False,
    )
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()

    assert "(title bars: active #FF0000, inactive #808080,#C0C0C0)" in log


def test_settings_with_custom_look_leave_the_default_look_s_colours(tmp_path):
    saved = tmp_path / "setup.conf"
    saved.write_text("LOOK=custom\n")

    look = run_bash_with_steps(
        tmp_path, f"apply_look 1998; load_settings {saved}; echo $SETUP_LOOK $SETUP_TITLE_ACTIVE"
    )

    assert look == ["custom #000080,#1084D0"]


def read_saved_settings(home):
    lines = (home / ".config/chicago95/setup.conf").read_text().splitlines()
    return dict(line.split("=", 1) for line in lines)


def test_install_saves_the_chosen_sound_theme_the_look_and_the_repo_to_setup_conf(tmp_path):
    run_setup(tmp_path, "--components=sounds", "--sounds=Windows98")

    saved = read_saved_settings(tmp_path)

    assert {key: saved.get(key) for key in ("SOUND_THEME", "REPO", "LOOK")} == {
        "SOUND_THEME": "Windows98",
        "REPO": str(REPO),
        "LOOK": "1995",
    }


def test_install_keeps_saved_keys_it_did_not_set_this_time(tmp_path):
    saved_file = tmp_path / ".config/chicago95/setup.conf"
    saved_file.parent.mkdir(parents=True)
    saved_file.write_text("LAUNCHERS=applications:firefox.desktop\n")

    run_setup(tmp_path, "--components=sounds", "--sounds=Windows98")

    assert read_saved_settings(tmp_path)["LAUNCHERS"] == "applications:firefox.desktop"


def test_saved_settings_load_back_to_the_same_values(tmp_path):
    reloaded = run_bash_with_steps(
        tmp_path,
        f"SETUP_DRY_RUN=0; MANIFEST={tmp_path}/manifest; STATE_DIR={tmp_path}; "
        'SETUP_LOGIN_TITLE="Log On = %h"; SETUP_SAVER=maze; save_settings; '
        "unset SETUP_LOGIN_TITLE SETUP_SAVER; "
        f'load_settings {tmp_path}/.config/chicago95/setup.conf; echo "$SETUP_LOGIN_TITLE|$SETUP_SAVER"',
    )

    assert reloaded == ["Log On = %h|maze"]


def taskbar_script_written(tmp_path, assignments=""):
    log = tmp_path / "setup.log"
    gdbus = tmp_path / "gdbus"
    gdbus.write_text('#!/bin/sh\nfor arg do last="$arg"; done\nprintf "%s\\n" "$last"\n')
    gdbus.chmod(0o755)
    script = (
        f"REPO={REPO}; source {REPO}/setup/steps.sh; "
        f"SETUP_IN_PLASMA=1 SETUP_DRY_RUN=0 SETUP_LOG={log} {assignments} apply_taskbar"
    )
    subprocess.run(
        ["bash", "-c", script],
        timeout=30,
        env={"PATH": f"{tmp_path}:/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path)},
        check=False,
    )
    return log.read_text()


def test_task_button_width_220_is_written_to_each_task_list(tmp_path):
    written = taskbar_script_written(tmp_path, "SETUP_TASK_BUTTON_WIDTH=220")

    assert (
        "panel.widgets('org.chicago95.tasks').forEach(widget => { widget.currentConfigGroup = ['General']; "
        "widget.writeConfig('maxButtonWidth', 220); });" in " ".join(written.split())
    )


def test_task_button_width_is_left_alone_when_no_width_was_chosen(tmp_path):
    assert "maxButtonWidth" not in taskbar_script_written(tmp_path)


def test_task_button_width_flag_is_saved_with_the_other_choices(tmp_path):
    run_setup(tmp_path, "--components=sounds", "--task-button-width=220")

    assert read_saved_settings(tmp_path)["TASK_BUTTON_WIDTH"] == "220"


def test_font_smoothing_choice_is_saved_and_can_be_turned_off(tmp_path):
    profile = tmp_path / ".config/fontconfig/conf.d/63-chicago95-font-smoothing.conf"
    enabled = run_setup(tmp_path, "--components=sounds", "--font-smoothing=yes")
    assert enabled.returncode == 0, enabled.stdout + enabled.stderr
    assert read_saved_settings(tmp_path)["FONT_SMOOTHING"] == "yes"
    assert profile.read_bytes() == (REPO / "config/fontconfig" / profile.name).read_bytes()

    disabled = run_setup(tmp_path, "--components=sounds", "--font-smoothing=no")
    assert disabled.returncode == 0, disabled.stdout + disabled.stderr
    assert read_saved_settings(tmp_path)["FONT_SMOOTHING"] == "no"
    assert not profile.exists()


WINDOWS_TEXT_FILES = {
    "environment": ".config/environment.d/chicago95-windows-text.conf",
    "font rule": ".config/fontconfig/conf.d/64-chicago95-windows-text.conf",
}


def windows_text_files(home):
    return {name for name, path in WINDOWS_TEXT_FILES.items() if (home / path).exists()}


def test_windows_text_is_neither_built_nor_loaded_unless_chosen(tmp_path):
    finished = run_setup(tmp_path, "--components=sounds")
    assert finished.returncode == 0, finished.stdout + finished.stderr
    assert read_saved_settings(tmp_path)["WINDOWS_TEXT"] == "no"
    assert windows_text_files(tmp_path) == set()
    assert not (tmp_path / ".local/share/chicago95/text").exists()


def test_windows_text_refuses_a_value_other_than_yes_or_no(tmp_path):
    refused = run_setup(tmp_path, "--components=sounds", "--windows-text=maybe")
    assert (refused.returncode, refused.stderr) == (2, "Expected --windows-text=yes or no\n")


@pytest.mark.parametrize(
    "compiler",
    ["exit 1", 'while [ "$1" != -o ]; do shift; done; echo broken > "$2"'],
    ids=["build-fails", "library-does-not-load"],
)
def test_windows_text_stays_off_when_its_library_does_not_work(tmp_path, compiler):
    (tmp_path / "stubs").mkdir()
    (tmp_path / "stubs/cc").write_text(f"#!/bin/sh\n{compiler}\n")
    (tmp_path / "stubs/cc").chmod(0o755)
    finished = run_setup(tmp_path, "--components=sounds", "--windows-text=yes")
    assert finished.returncode == 0, finished.stdout + finished.stderr
    assert "Windows 7 text smoothing stays off" in finished.stdout
    assert read_saved_settings(tmp_path)["WINDOWS_TEXT"] == "no"
    assert windows_text_files(tmp_path) == set()


def test_windows_text_gives_gtk_programs_coloured_smoothing_and_takes_it_back(tmp_path):
    (tmp_path / "stubs").mkdir()
    (tmp_path / "stubs/gsettings").write_text('#!/bin/sh\necho "$*" >> "$HOME/gsettings.log"\n')
    (tmp_path / "stubs/gsettings").chmod(0o755)

    def smoothing_calls(choice):
        (tmp_path / "gsettings.log").write_text("")
        finished = run_setup(tmp_path, "--components=sounds", f"--windows-text={choice}")
        assert finished.returncode == 0, finished.stdout + finished.stderr
        return [line for line in (tmp_path / "gsettings.log").read_text().splitlines() if "font-" in line]

    interface = "org.gnome.desktop.interface"
    assert smoothing_calls("no") == []
    assert smoothing_calls("yes") == [
        f"set {interface} font-antialiasing rgba",
        f"set {interface} font-rgba-order rgb",
    ]
    assert smoothing_calls("no") == [f"reset {interface} font-antialiasing", f"reset {interface} font-rgba-order"]


def test_applying_windows_text_alone_fails_when_its_library_cannot_be_built(tmp_path):
    (tmp_path / "stubs").mkdir()
    (tmp_path / "stubs/cc").write_text("#!/bin/sh\nexit 1\n")
    (tmp_path / "stubs/cc").chmod(0o755)
    refused = run_setup(tmp_path, "--apply=windows_text", "--windows-text=yes")
    assert refused.returncode == 1
    assert "Windows 7 text smoothing stays off" in refused.stdout
    assert windows_text_files(tmp_path) == set()


def test_windows_text_is_loaded_when_chosen_and_no_longer_once_turned_off(tmp_path):
    enabled = run_setup(tmp_path, "--components=sounds", "--windows-text=yes")
    assert enabled.returncode == 0, enabled.stdout + enabled.stderr
    library = tmp_path / ".local/share/chicago95/text/libchicago95windowstext.so"
    assert read_saved_settings(tmp_path)["WINDOWS_TEXT"] == "yes"
    assert windows_text_files(tmp_path) == set(WINDOWS_TEXT_FILES)
    environment = (tmp_path / WINDOWS_TEXT_FILES["environment"]).read_text()
    assert f"LD_PRELOAD={library}:${{LD_PRELOAD}}\n" in environment
    manifest = (tmp_path / ".local/share/chicago95/installed-files.txt").read_text().splitlines()
    assert {str(library), *(str(tmp_path / path) for path in WINDOWS_TEXT_FILES.values())} <= set(manifest)

    disabled = run_setup(tmp_path, "--components=sounds", "--windows-text=no")
    assert disabled.returncode == 0, disabled.stdout + disabled.stderr
    assert read_saved_settings(tmp_path)["WINDOWS_TEXT"] == "no"
    assert windows_text_files(tmp_path) == set()
    # Programs of the running session still name the library until the next log on.
    assert library.exists()


@pytest.mark.parametrize(("choice", "value"), (("yes", "true"), ("no", "false")))
def test_font_smoothing_is_written_to_the_running_taskbar(tmp_path, choice, value):
    written = taskbar_script_written(tmp_path, f"SETUP_FONT_SMOOTHING={choice}")

    assert f"widget.writeConfig('smoothText', {value});" in written


def test_panel_layout_for_a_new_taskbar_uses_the_chosen_task_button_width(tmp_path):
    layout = run_bash_with_steps(
        tmp_path, f"SETUP_TASK_BUTTON_WIDTH=220 PANEL_HEIGHT=28 panel_layout_script {REPO}/plasmoids/panel-layout.js"
    )

    assert 'tasks.writeConfig("maxButtonWidth", 220);' in layout


def test_panel_layout_for_a_new_taskbar_at_120_dpi_names_120_as_its_reference_dpi(tmp_path):
    layout = run_bash_with_steps(
        tmp_path, f"SETUP_DPI=120 PANEL_HEIGHT=28 panel_layout_script {REPO}/plasmoids/panel-layout.js"
    )

    assert ("const referenceDpi = 120;" in layout, 'tasks.writeConfig("referenceDpi", referenceDpi);' in layout) == (
        True,
        True,
    )


def test_saved_launchers_are_written_to_each_task_list_as_a_list(tmp_path):
    written = taskbar_script_written(
        tmp_path, "SETUP_LAUNCHERS=applications:firefox.desktop,applications:org.kde.konsole.desktop"
    )

    assert (
        'widget.writeConfig(\'launchers\', ["applications:firefox.desktop", "applications:org.kde.konsole.desktop"]);'
        in " ".join(written.split())
    )


def test_empty_saved_launchers_clear_the_quick_launch_instead_of_restoring_the_defaults(tmp_path):
    written = taskbar_script_written(tmp_path, "SETUP_START_MENU_STYLE=1998 SETUP_LAUNCHERS=")

    assert (
        "widget.writeConfig('launchers', []);" in " ".join(written.split()),
        "applications:thunar.desktop" in written,
    ) == (True, False)


def test_new_aero_panel_keeps_show_desktop_at_the_clock_end(tmp_path):
    layout = run_bash_with_steps(
        tmp_path, f"SETUP_TASKBAR_STYLE=aero PANEL_HEIGHT=40 panel_layout_script {REPO}/plasmoids/panel-layout.js"
    )
    pins = next(line for line in layout if 'tasks.writeConfig("launchers"' in line)
    assert "applications:thunar.desktop" in pins and "chicago95-showdesktop.desktop" not in pins


def test_panel_layout_for_a_new_taskbar_starts_with_the_saved_launchers(tmp_path):
    layout = run_bash_with_steps(
        tmp_path,
        "SETUP_LAUNCHERS=applications:firefox.desktop PANEL_HEIGHT=28 "
        f"panel_layout_script {REPO}/plasmoids/panel-layout.js",
    )

    assert 'tasks.writeConfig("launchers", ["applications:firefox.desktop"]);' in layout


@pytest.mark.parametrize(
    "assignments",
    [
        "SETUP_START_MENU_STYLE=1998",
        "SETUP_START_MENU_STYLE=2000 SETUP_LAUNCHERS=applications:a.desktop SETUP_TASK_BUTTON_WIDTH=200",
    ],
)
def test_taskbar_script_parses_as_javascript(qt_app, tmp_path, assignments):
    """plasmashell runs the script; the engine here stops at the first undefined name,
    panels(), once it has parsed it."""
    from PySide6.QtQml import QJSEngine, QJSValue

    engine = QJSEngine()
    outcome = engine.evaluate(taskbar_script_written(tmp_path, assignments))

    assert outcome.errorType() == QJSValue.ErrorType.ReferenceError


def squeezed(text):
    return " ".join(text.split())


@pytest.mark.parametrize(
    "assignments, hiding",
    [
        ("SETUP_TASKBAR_AUTOHIDE=yes", "autohide"),
        ("SETUP_TASKBAR_ON_TOP=no", "windowsgobelow"),
        ("SETUP_TASKBAR_AUTOHIDE=yes SETUP_TASKBAR_ON_TOP=no", "autohide"),
        ("SETUP_TASKBAR_AUTOHIDE=no SETUP_TASKBAR_ON_TOP=yes", "none"),
    ],
)
def test_taskbar_hiding_follows_the_saved_auto_hide_and_always_on_top_choices(tmp_path, assignments, hiding):
    written = squeezed(taskbar_script_written(tmp_path, assignments))

    assert f"if (panel.widgets('org.chicago95.tasks').length > 0) panel.hiding = \"{hiding}\";" in written


def test_taskbar_hiding_is_left_alone_when_nothing_was_chosen(tmp_path):
    assert "panel.hiding" not in taskbar_script_written(tmp_path)


def test_clock_hour_format_24_is_written_to_each_clock(tmp_path):
    written = squeezed(taskbar_script_written(tmp_path, "SETUP_CLOCK_HOURS=24"))

    assert (
        "panel.widgets('org.chicago95.clock').forEach(widget => { widget.currentConfigGroup = ['General']; "
        "widget.writeConfig('hourFormat', \"24\"); });" in written
    )


def test_unknown_clock_hour_format_is_not_written(tmp_path):
    assert "hourFormat" not in taskbar_script_written(tmp_path, "SETUP_CLOCK_HOURS='1); evil('")


def test_hiding_the_clock_removes_it_from_the_taskbar(tmp_path):
    written = squeezed(taskbar_script_written(tmp_path, "SETUP_CLOCK_SHOW=no"))

    assert "panel.widgets('org.chicago95.clock').forEach(widget => widget.remove());" in written


def test_showing_the_clock_adds_one_to_a_taskbar_without_it(tmp_path):
    clock_on_a_2000_taskbar = "SETUP_CLOCK_SHOW=yes SETUP_START_MENU_STYLE=2000 SETUP_TASKBAR_STYLE=classic"
    written = squeezed(taskbar_script_written(tmp_path, clock_on_a_2000_taskbar))

    assert (
        "if (panel.widgets('org.chicago95.tasks').length > 0 && panel.widgets('org.chicago95.clock').length === 0) { "
        "const clock = panel.addWidget('org.chicago95.clock'); clock.currentConfigGroup = ['General']; "
        "clock.writeConfig('look', \"2000\"); clock.writeConfig('taskbarStyle', \"classic\"); "
        "clock.writeConfig('bevel', \"1995\"); }"
    ) in written


def test_panel_layout_for_a_new_taskbar_follows_hiding_clock_and_hour_format(tmp_path):
    layout = run_bash_with_steps(
        tmp_path,
        "SETUP_TASKBAR_AUTOHIDE=yes SETUP_CLOCK_HOURS=24 "
        f"PANEL_HEIGHT=28 panel_layout_script {REPO}/plasmoids/panel-layout.js",
    )

    assert ('panel.hiding = "autohide";' in layout, 'clock.writeConfig("hourFormat", "24");' in layout) == (True, True)


def test_panel_layout_for_a_new_taskbar_leaves_the_clock_out_when_hidden(tmp_path):
    layout = run_bash_with_steps(
        tmp_path,
        "SETUP_CLOCK_SHOW=no SETUP_CLOCK_HOURS=24 PANEL_HEIGHT=28 "
        f"panel_layout_script {REPO}/plasmoids/panel-layout.js",
    )

    assert [line for line in layout if "org.chicago95.clock" in line or line.startswith("clock.")] == []


@pytest.mark.parametrize(
    "assignments",
    [
        "SETUP_TASKBAR_AUTOHIDE=yes SETUP_CLOCK_SHOW=no",
        "SETUP_TASKBAR_ON_TOP=no SETUP_CLOCK_SHOW=yes SETUP_CLOCK_HOURS=12 SETUP_START_MENU_STYLE=2000",
    ],
)
def test_taskbar_script_with_behaviour_choices_parses_as_javascript(qt_app, tmp_path, assignments):
    from PySide6.QtQml import QJSEngine, QJSValue

    engine = QJSEngine()
    outcome = engine.evaluate(taskbar_script_written(tmp_path, assignments))

    assert outcome.errorType() == QJSValue.ErrorType.ReferenceError


@pytest.mark.parametrize("sudo_exit_code, expected", [(0, ("-A -v", "0")), (1, ("-A -v", "1"))])
def test_ui_sudo_with_sudo_askpass_asks_sudo_to_authenticate_through_it(tmp_path, sudo_exit_code, expected):
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    (stubs / "sudo").write_text(f'#!/bin/sh\necho "$@" >> {tmp_path}/sudo-calls\nexit {sudo_exit_code}\n')
    (stubs / "sudo").chmod(0o755)

    status = subprocess.run(
        [
            "bash",
            "-c",
            f'source {REPO}/setup/ui.sh; SETUP_DRY_RUN=0 SUDO_ASKPASS=/bin/true ui_sudo "why" "sudo cp a b"; echo $?',
        ],
        capture_output=True,
        text=True,
        timeout=30,
        env={"PATH": f"{stubs}:/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path)},
        check=False,
    ).stdout.split()[-1]

    assert ((tmp_path / "sudo-calls").read_text().strip(), status) == expected


KWIN_RELEASE = "6.8.4"


def install_effect(plugins, name):
    """A native effect plugin in a Qt plugin folder, naming the KWin release dry_run_log reports as running."""
    plugin = plugins / f"kwin/effects/plugins/{name}.so"
    plugin.parent.mkdir(parents=True, exist_ok=True)
    plugin.write_bytes(b"org.kde.kwin.EffectPluginFactory" + KWIN_RELEASE.encode() + b"\0")


def dry_run_log(tmp_path, *arguments, environment=None):
    subprocess.run(
        [str(REPO / "install.sh"), "--plain", "--yes", "--dry-run", *arguments],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=120,
        env={
            "PATH": "/usr/bin:/bin",
            "SETUP_OS_RELEASE": "/dev/null",
            "HOME": str(tmp_path),
            "TMPDIR": str(tmp_path),
            "SETUP_QT_PLUGIN_DIR": str(tmp_path / "qt-plugins"),
            "SETUP_KWIN_VERSION": f"kwin {KWIN_RELEASE}",
            **(environment or {}),
        },
        check=False,
    )
    return next(tmp_path.glob("chicago95-setup-*.log")).read_text()


def kwriteconfig(file, group, key, value):
    return f"would: kwriteconfig6 --file {file} --group {group} --key {key} {value}"


def plugin(effect, value):
    return kwriteconfig("kwinrc", "Plugins", f"{effect}Enabled", value)


def animations_log(tmp_path, settings):
    saved = tmp_path / "setup.conf"
    saved.write_text(settings)
    return dry_run_log(tmp_path, f"--settings={saved}", "--components=animations")


def written(log, lines):
    return {line: line in log for line in lines}


def test_luna_animation_setup_enables_the_title_strip_at_the_luna_decoration_height(tmp_path):
    log = animations_log(tmp_path, "LOOK=luna\nANIM_MINIMIZE=zoom\n")
    assert kwriteconfig("kwinrc", "Effect-chicago95zoom", "TitleBarHeight", "30") in log
    assert kwriteconfig("kwinrc", "Effect-chicago95zoom", "LunaTitleStrip", "true") in log
    assert kwriteconfig("kwinrc", "Effect-chicago95zoom", "InstantMaximize", "true") in log
    assert "org.kde.kwin.Effects.unloadEffect chicago95zoom" in log
    assert "org.kde.kwin.Effects.loadEffect chicago95zoom" in log


@pytest.mark.parametrize(
    ("look", "speed", "limit", "palette"),
    [
        ("1995", "4.4", "--delete", "#000080"),
        ("1998", "3", "300", "#000080"),
        ("2000", "2.4", "250", "#0A246A,#A6CAF0"),
        ("2001", "2.3", "260", "#0A246A,#A6CAF0"),
    ],
)
def test_classic_animation_setup_uses_each_looks_travelling_title_strip(tmp_path, look, speed, limit, palette):
    log = animations_log(tmp_path, f"LOOK={look}\nANIM_MINIMIZE=zoom\n")
    assert kwriteconfig("kwinrc", "Effect-chicago95zoom", "ClassicStripSpeed", speed) in log
    assert kwriteconfig("kwinrc", "Effect-chicago95zoom", "ClassicStripPalette", palette) in log
    assert kwriteconfig("kwinrc", "Effect-chicago95zoom", "ClassicStripMaxMs", limit) in log
    instant = "true" if look in {"1998", "2001"} else "--delete"
    assert kwriteconfig("kwinrc", "Effect-chicago95zoom", "InstantMaximize", instant) in log


def test_minimize_with_magic_lamp_turns_it_on_and_the_events_other_effects_off(tmp_path):
    log = animations_log(tmp_path, "ANIM_MINIMIZE=magiclamp\n")
    lines = (
        plugin("magiclamp", "true"),
        plugin("squash", "false"),
        plugin("chicago95zoom", "false"),
        kwriteconfig("kwinrc", "Effect-chicago95zoom", "Minimize", "false"),
    )

    assert written(log, lines) == dict.fromkeys(lines, True)


def test_title_bar_zoom_for_minimize_only_keeps_the_zoom_effect_on_and_tells_it_which_events(tmp_path):
    log = animations_log(tmp_path, "ANIM_MINIMIZE=zoom\nANIM_MAXIMIZE=stretch\n")
    lines = (
        plugin("chicago95zoom", "true"),
        kwriteconfig("kwinrc", "Effect-chicago95zoom", "Minimize", "true"),
        kwriteconfig("kwinrc", "Effect-chicago95zoom", "Maximize", "false"),
        plugin("maximize", "true"),
        plugin("fullscreen", "true"),
        plugin("squash", "false"),
    )

    assert (written(log, lines), plugin("chicago95zoom", "false") in log) == (dict.fromkeys(lines, True), False)


def test_an_installed_effect_of_the_events_category_is_a_choice_and_turns_the_others_off(tmp_path):
    fire = tmp_path / ".local/share/kwin/effects/kwin6_effect_fire"
    fire.mkdir(parents=True)
    (fire / "metadata.json").write_text(
        '{"KPlugin": {"Id": "kwin6_effect_fire"}, "X-KWin-Exclusive-Category": "toplevel-open-close-animation"}'
    )
    log = animations_log(tmp_path, "ANIM_WINDOWS=kwin6_effect_fire\n")
    lines = (
        plugin("kwin6_effect_fire", "true"),
        plugin("scale", "false"),
        plugin("glide", "false"),
        plugin("fade", "false"),
    )

    assert written(log, lines) == dict.fromkeys(lines, True)


def test_events_without_a_saved_choice_are_left_as_kde_has_them(tmp_path):
    log = animations_log(tmp_path, "ANIM_MINIMIZE=squash\n")

    assert [
        effect for effect in ("scale", "slide", "slidingpopups", "wobblywindows") if f" {effect}Enabled " in log
    ] == []


def test_speed_off_makes_every_animation_instant(tmp_path):
    assert kwriteconfig("kdeglobals", "KDE", "AnimationDurationFactor", "0") in animations_log(
        tmp_path, "ANIM_SPEED=0\n"
    )


def test_our_own_menus_and_notifications_read_their_choice_from_chicago95rc(tmp_path):
    log = animations_log(tmp_path, "ANIM_MENUS=fade\nANIM_NOTIFICATIONS=none\n")
    lines = (
        kwriteconfig("chicago95rc", "Animations", "ANIM_MENUS", "fade"),
        kwriteconfig("chicago95rc", "Animations", "ANIM_NOTIFICATIONS", "none"),
        plugin("fadingpopups", "true"),
        plugin("slidingpopups", "false"),
        plugin("chicago95notifications", "false"),
    )

    assert written(log, lines) == dict.fromkeys(lines, True)


def test_a_saved_classic_effects_yes_turns_every_animation_off(tmp_path):
    log = animations_log(tmp_path, "CLASSIC_EFFECTS=yes\n")
    lines = (
        kwriteconfig("kdeglobals", "KDE", "AnimationDurationFactor", "0"),
        plugin("scale", "false"),
        plugin("squash", "false"),
        plugin("wobblywindows", "false"),
        plugin("slidingpopups", "false"),
    )

    assert written(log, lines) == dict.fromkeys(lines, True)


def test_animations_alone_reload_kwin_without_restarting_plasma_or_clearing_its_caches(tmp_path):
    log = animations_log(tmp_path, "ANIM_MINIMIZE=squash\n")

    assert ("org.kde.KWin.reconfigure" in log, "qmlcache" in log) == (True, False)


def test_switching_full_themes_updates_the_window_animations(tmp_path):
    values = run_bash_with_steps(
        tmp_path,
        "apply_look luna; SETUP_ANIM_MINIMIZE=zoom; apply_look aero; "
        'echo "$SETUP_ANIM_MINIMIZE $SETUP_ANIM_MAXIMIZE"; apply_look luna; '
        'echo "$SETUP_ANIM_MINIMIZE $SETUP_ANIM_MAXIMIZE"',
    )
    assert values == ["aero aero", "zoom zoom"]


def test_explicit_animations_override_aero_window_motion(tmp_path):
    log = animations_log(tmp_path, "LOOK=aero\nANIM_MINIMIZE=magiclamp\nANIM_MAXIMIZE=stretch\n")
    assert plugin("magiclamp", "true") in log
    assert plugin("chicago95aerominimize", "false") in log
    assert plugin("maximize", "true") in log


def test_the_animations_step_installs_the_title_bar_zoom_effect(tmp_path):
    log = animations_log(tmp_path, "ANIM_MINIMIZE=zoom\n")

    assert "kwin/effects/chicago95zoom" in log


def test_taskbar_buttons_without_animation_are_written_to_each_task_list(tmp_path):
    script = squeezed(taskbar_script_written(tmp_path, "SETUP_ANIM_TASKBAR=none"))

    assert "widget.writeConfig('animateButtons', false);" in script


def test_animations_are_left_alone_when_no_choice_was_saved(tmp_path):
    assert "AnimationDurationFactor" not in dry_run_log(tmp_path, "--components=look")


def test_uninstall_resets_the_gsettings_keys_setup_wrote(tmp_path):
    state = tmp_path / ".local/share/chicago95"
    state.mkdir(parents=True)
    (state / "installed-files.txt").write_text("gsettings:gtk-theme\ngsettings:font-name\ngsettings-wm:button-layout\n")
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    for program in ("gsettings", "kwriteconfig6"):
        (stubs / program).write_text(f'#!/bin/sh\necho "$@" >> {tmp_path}/{program}-calls\n')
        (stubs / program).chmod(0o755)

    subprocess.run(
        [str(REPO / "uninstall.sh")],
        capture_output=True,
        text=True,
        timeout=30,
        stdin=subprocess.DEVNULL,
        env={"PATH": f"{stubs}:/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path)},
        check=False,
    )

    assert (tmp_path / "gsettings-calls").read_text().splitlines() == [
        "reset org.gnome.desktop.interface gtk-theme",
        "reset org.gnome.desktop.interface font-name",
        "reset org.gnome.desktop.wm.preferences button-layout",
    ]


def test_uninstall_deletes_the_animation_settings_setup_wrote(tmp_path):
    state = tmp_path / ".local/share/chicago95"
    state.mkdir(parents=True)
    (state / "installed-files.txt").write_text(
        "kconf:kdeglobals:KDE:AnimationDurationFactor\nkconf:kwinrc:Plugins:kwin6_effect_fireEnabled\n"
        "kconf:kwinrc:Effect-chicago95zoom:Minimize\nkconf:chicago95rc:Animations:ANIM_MENUS\n"
    )
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    (stubs / "kwriteconfig6").write_text(f'#!/bin/sh\necho "$@" >> {tmp_path}/kwriteconfig6-calls\n')
    (stubs / "kwriteconfig6").chmod(0o755)

    subprocess.run(
        [str(REPO / "uninstall.sh")],
        capture_output=True,
        text=True,
        timeout=30,
        stdin=subprocess.DEVNULL,
        env={"PATH": f"{stubs}:/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path)},
        check=False,
    )

    assert sorted((tmp_path / "kwriteconfig6-calls").read_text().splitlines()) == [
        "--file chicago95rc --group Animations --key ANIM_MENUS --delete",
        "--file kdeglobals --group KDE --key AnimationDurationFactor --delete",
        "--file kwinrc --group Effect-chicago95zoom --key Minimize --delete",
        "--file kwinrc --group Plugins --key kwin6_effect_fireEnabled --delete",
    ]


def test_taskbar_height_36_is_written_to_the_panel_that_holds_the_task_list(tmp_path):
    written = squeezed(taskbar_script_written(tmp_path, "SETUP_PANEL=36"))

    assert "if (panel.widgets('org.chicago95.tasks').length > 0) panel.height = 36;" in written


def test_taskbar_height_is_left_alone_when_none_was_chosen(tmp_path):
    assert "panel.height" not in taskbar_script_written(tmp_path)


def test_taskbar_height_keeps_only_its_digits(tmp_path):
    written = squeezed(taskbar_script_written(tmp_path, "SETUP_PANEL='3); evil(6'"))

    assert ("panel.height = 36;" in written, "evil" in written) == (True, False)


@pytest.mark.parametrize("previous", ["aero", "luna"])
def test_explicit_luna_preset_applies_xp_taskbar_defaults_over_saved_settings(tmp_path, previous):
    settings = tmp_path / ".config/chicago95/setup.conf"
    settings.parent.mkdir(parents=True)
    settings.write_text(f"LOOK={previous}\nPANEL=40\nTASK_BUTTON_WIDTH=210\nPREVIEW_SIZE=240\n")

    result = run_setup(tmp_path, "--look=luna", "--screen=2560x1440@1.5", "--components=switcher")

    assert result.returncode == 0, result.stderr
    saved = dict(line.split("=", 1) for line in settings.read_text().splitlines())
    assert (saved["PANEL"], saved["TASK_BUTTON_WIDTH"], saved["PREVIEW_SIZE"]) == ("30", "0", "off")
    switcher = tmp_path / ".local/share/kwin/tabbox/chicago95/contents/ui/settings.js"
    assert "var previewSize = 0;" in switcher.read_text()


def test_luna_taskbar_preset_accepts_explicit_setup_overrides(tmp_path):
    overrides = tmp_path / "overrides.conf"
    overrides.write_text("PREVIEW_SIZE=240\n")

    result = run_setup(
        tmp_path,
        "--look=luna",
        "--panel=36",
        "--task-button-width=190",
        f"--settings={overrides}",
        "--components=switcher",
    )

    assert result.returncode == 0, result.stderr
    saved = dict(line.split("=", 1) for line in (tmp_path / ".config/chicago95/setup.conf").read_text().splitlines())
    assert (saved["PANEL"], saved["TASK_BUTTON_WIDTH"], saved["PREVIEW_SIZE"]) == ("36", "190", "240")


def test_setup_without_a_named_preset_keeps_saved_luna_taskbar_choices(tmp_path):
    settings = tmp_path / ".config/chicago95/setup.conf"
    settings.parent.mkdir(parents=True)
    settings.write_text("LOOK=luna\nPANEL=36\nTASK_BUTTON_WIDTH=190\nPREVIEW_SIZE=240\n")

    result = run_setup(tmp_path, "--components=switcher")

    assert result.returncode == 0, result.stderr
    saved = dict(line.split("=", 1) for line in settings.read_text().splitlines())
    assert (saved["PANEL"], saved["TASK_BUTTON_WIDTH"], saved["PREVIEW_SIZE"]) == ("36", "190", "240")


def test_winamp_rule_drops_the_frame_of_the_skinned_player_only(tmp_path):
    """The skinned player draws its own frame; qmmp's visualizer windows (Goom, ProjectM) do not and keep KWin's."""
    import re

    script = (
        f'REPO={REPO}; source {REPO}/setup/steps.sh; kwin_rule() {{ printf "%s\\n" "$@"; }}; '
        f"put_file() {{ :; }}; run() {{ :; }}; "
        'SETUP_HAS_QMMP=1 SETUP_CHICAGO95_SRC="" step_winamp'
    )
    rule = subprocess.run(
        ["bash", "-c", script],
        capture_output=True,
        text=True,
        timeout=30,
        env={"PATH": "/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path)},
        check=False,
    ).stdout.splitlines()
    settings = dict(line.split("=", 1) for line in rule[1:])
    pattern = re.compile(settings["wmclass"], re.I)

    assert (settings["wmclasscomplete"], settings["wmclassmatch"], settings["noborder"]) == ("true", "3", "true")
    assert [bool(pattern.search(window)) for window in ("player Qmmp", "qmmp qmmp")] == [True, False]


def test_dry_run_of_the_control_panel_component_installs_the_tool_the_password_prompt_and_the_menu_entry(tmp_path):
    log = dry_run_log(tmp_path, "--components=controlpanel")

    assert [
        line in log
        for line in (
            f"would: cp {REPO}/bin/chicago95-control-panel {tmp_path}/.local/bin/chicago95-control-panel",
            f"would: cp {REPO}/bin/chicago95-askpass {tmp_path}/.local/bin/chicago95-askpass",
            f"would: cp {REPO}/config/applications/chicago95-control-panel.desktop "
            f"{tmp_path}/.local/share/applications/chicago95-control-panel.desktop",
            f"would: chmod +x {tmp_path}/.local/bin/chicago95-control-panel",
        )
    ] == [True] * 4


def test_control_panel_desktop_entry_is_a_settings_program_that_starts_the_installed_tool():
    entry = dict(
        line.split("=", 1)
        for line in (REPO / "config/applications/chicago95-control-panel.desktop").read_text().splitlines()
        if "=" in line
    )

    assert (entry["Name"], entry["Exec"], entry["Categories"]) == (
        "Control Panel",
        "@HOME@/.local/bin/chicago95-control-panel",
        "Settings;",
    )


@pytest.mark.parametrize("applet", ["start", "tasks"])
def test_taskbar_applets_offer_a_properties_action_that_opens_the_control_panels_taskbar_page(applet):
    main_qml = (REPO / f"plasmoids/org.chicago95.{applet}/contents/ui/main.qml").read_text()

    assert (
        "Plasmoid.contextualActions" in main_qml,
        "@HOME@/.local/bin/chicago95-control-panel --page taskbar" in main_qml,
    ) == (True, True)


def test_setup_replaces_home_in_the_tasks_applet_as_it_does_in_the_start_applet():
    step_taskbar = (REPO / "setup/steps.sh").read_text().split("step_taskbar() {")[1].split("\n}\n")[0]

    assert "~/.local/share/plasma/plasmoids/org.chicago95.tasks" in next(
        line for line in step_taskbar.splitlines() if "substitute_home" in line
    )


def run_dialog_rule(tmp_path, look, *flags):
    run_setup(tmp_path, "--components=startmenu", f"--look={look}", "--screen=1920x1080@1", *flags)
    rules = (tmp_path / ".config/kwinrulesrc").read_text()
    return dict(
        line.split("=", 1) for line in rules.split("[chicago95-run]")[1].split("\n[")[0].splitlines() if "=" in line
    )


def test_the_run_dialog_is_placed_when_it_opens_and_can_then_be_dragged(tmp_path):
    """positionrule=2 forces the position for as long as the window lives, so it could not be moved; 3 applies
    it once, as the window opens."""
    assert run_dialog_rule(tmp_path, "1995")["positionrule"] == "3"


@pytest.mark.parametrize(
    "look, top",
    [
        ("1995", 1080 - 28 - 163),
        ("luna", 1080 - 30 - (154 + 26 + 4 + 0 + 4)),  # the dialog, then KWin's Luna title (26 + 4 + 0) and border (4)
    ],
)
def test_the_run_dialog_sits_on_the_taskbar_whatever_its_frame(tmp_path, look, top):
    assert run_dialog_rule(tmp_path, look)["position"] == f"0,{top}"


def test_the_run_dialog_with_luna_widgets_in_the_aero_frame_sits_on_the_taskbar(tmp_path):
    top = 1080 - 30 - (154 + 1 + 29 + 0 + 8)  # the dialog, then KWin's Aero title (1 + 29 + 0) and border (8)

    assert run_dialog_rule(tmp_path, "luna", "--decoration=aero")["position"] == f"0,{top}"


def start_menu_rule(tmp_path, look, scale=1):
    """The rule's menu height is measured from chicago95rc, which the stubbed kwriteconfig6 never writes here."""
    (tmp_path / ".config").mkdir(parents=True, exist_ok=True)
    (tmp_path / ".config/chicago95rc").write_text(f"[StartMenu]\nstyle={look}\n")
    run_setup(tmp_path, "--components=look,startmenu", f"--look={look}", f"--screen=1920x1080@{scale}")
    rules = (tmp_path / ".config/kwinrulesrc").read_text()
    rule = rules.split("[chicago95-startmenu]")[1].split("\n[")[0]
    return dict(line.split("=", 1) for line in rule.splitlines() if "=" in line)


def test_the_xp_start_menu_sits_right_on_the_taskbar_with_no_gap(tmp_path):
    assert start_menu_rule(tmp_path, "luna")["position"] == f"0,{1080 - 30 - 477}"


def measured_root_menu_height(tmp_path, scale):
    launcher = tmp_path / ".local/bin/chicago95-startmenu"
    return int(
        subprocess.check_output(
            [sys.executable, str(launcher), "--root-height"],
            env={
                "PATH": "/usr/bin:/bin",
                "HOME": str(tmp_path),
                "XDG_CONFIG_HOME": str(tmp_path / ".config"),
                "QT_QPA_PLATFORM": "offscreen",
                "QT_SCALE_FACTOR": str(scale),
            },
            text=True,
            timeout=30,
        )
    )


def test_classic_start_menu_placement_uses_its_height_at_fractional_scale(tmp_path):
    scale = 1.25
    rule = start_menu_rule(tmp_path, "1998", scale)

    assert rule["position"] == f"0,{1080 - 27 - measured_root_menu_height(tmp_path, scale) - 1}"


@pytest.mark.parametrize("look", ["2000", "2001"])
def test_nt_classic_start_menu_sits_2_pixels_in_and_4_rows_over_the_taskbar_at_96_dpi(tmp_path, look):
    """Measured on the 2000 and XP Classic guests: the menu's last row is the one above the Start button."""
    rule = start_menu_rule(tmp_path, look)

    assert rule["position"] == f"2,{1080 - 28 + 4 - measured_root_menu_height(tmp_path, 1)}"


def test_clippy_window_rule_keeps_it_above_other_windows_by_default(tmp_path):
    run_setup(tmp_path, "--components=clippy")
    rules = (tmp_path / ".config/kwinrulesrc").read_text()
    clippy = rules.split("[chicago95-clippy]")[1].split("\n[")[0]

    assert ("above=true" in clippy, "aboverule=2" in clippy) == (True, True)


def test_clippy_installs_runtime_artwork_without_blender_sources_or_review_videos(tmp_path):
    result = run_setup(tmp_path, "--components=clippy")
    assert result.returncode == 0, result.stdout + result.stderr
    installed = tmp_path / ".local/share/chicago95/clippy"
    assert {path.name for path in installed.iterdir()} == {"agent.js", "map.png", "sounds-ogg.js", "hd-animations"}
    for name in ("agent.js", "map.png", "sounds-ogg.js"):
        assert (installed / name).read_bytes() == (REPO / "data/clippy" / name).read_bytes()
    source_pack = REPO / "data/clippy/hd-animations"
    assert {p.name for p in (installed / "hd-animations").iterdir()} == {p.name for p in source_pack.iterdir()}


def finish_session_calls(tmp_path, shell_changed):
    calls = tmp_path / "calls"
    calls.touch()
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    (stubs / "systemctl").write_text(f'#!/bin/sh\necho "systemctl $*" >> {calls}\n')
    (stubs / "gdbus").write_text("#!/bin/sh\n")
    for stub in stubs.iterdir():
        stub.chmod(0o755)
    script = (
        f"REPO={REPO}; source {REPO}/setup/steps.sh; SETUP_LOG={tmp_path}/log; "
        f"SHELL_CHANGED={shell_changed} SETUP_IN_PLASMA=1 SETUP_DRY_RUN=0 finish_session"
    )
    subprocess.run(
        ["bash", "-c", script],
        timeout=30,
        env={"PATH": f"{stubs}:/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path)},
        check=False,
    )
    return calls.read_text().splitlines()


def test_finishing_after_a_shell_change_restarts_plasma_with_one_queued_job_after_everything_else(tmp_path):
    """Setup may run inside plasmashell's own service (from the Control Panel, opened from the taskbar):
    stopping plasmashell would stop Setup before it starts plasmashell again, leaving no desktop. One
    restart job, queued last and not waited for, is finished by systemd whatever happens to Setup."""
    calls = finish_session_calls(tmp_path, shell_changed=1)
    plasma = [line for line in calls if "plasmashell" in line]

    assert (plasma, calls[-1]) == (["systemctl --user restart --no-block plasma-plasmashell.service"], plasma[0])


def test_finishing_without_a_shell_change_leaves_plasma_running(tmp_path):
    calls = finish_session_calls(tmp_path, shell_changed=0)

    assert [line for line in calls if "plasmashell" in line] == []


def test_detecting_without_a_display_starts_no_graphical_program_that_would_crash(tmp_path):
    """plasmashell --version and kscreen-doctor abort without a display (CI, a headless test): each abort
    is a crash report, which DrKonqi then raises in the user's session. Detection still finds Plasma."""
    calls = tmp_path / "calls"
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    for program in ("plasmashell", "kscreen-doctor"):
        (stubs / program).write_text(
            f'#!/bin/sh\necho "{program} QT_QPA_PLATFORM=$QT_QPA_PLATFORM $*" >> {calls}\necho "{program} 6.8.2"\n'
        )
        (stubs / program).chmod(0o755)
    script = f'source {REPO}/setup/detect.sh; detect_plasma; detect_screen; echo "version=$SETUP_PLASMA_VERSION"'
    output = subprocess.run(
        ["bash", "-c", script],
        capture_output=True,
        text=True,
        timeout=30,
        env={"PATH": f"{stubs}:/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path)},
        check=False,
    ).stdout
    started = calls.read_text().splitlines() if calls.exists() else []

    assert "version=6.8.2" in output
    assert started == ["plasmashell QT_QPA_PLATFORM=offscreen --version"], started


def plymouth_stub(home, current="bgrt"):
    stubs = home / "stubs"
    stubs.mkdir(exist_ok=True)
    (stubs / "plymouth-set-default-theme").write_text(f"#!/bin/sh\necho {current}\n")
    (stubs / "plymouth-set-default-theme").chmod(0o755)


def test_dry_run_of_the_2000_boot_screen_renders_our_loading_screen_into_a_plymouth_theme_of_its_own(tmp_path):
    """The 2000 look's boot screen is not Chicago95's 95 animation: Setup draws the 2000 loading screen at the
    monitor's size, puts it under plymouth/Chicago95-2000's progress blocks and makes that the boot theme."""
    plymouth_stub(tmp_path)
    run_setup(tmp_path, "--dry-run", "--login-style=2000", "--screen=1280x1024@1", "--components=plymouth")
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()
    assert (
        f"would: env QT_QPA_PLATFORM=offscreen python3 {REPO}/bin/chicago95-splash-image --splash" in log,
        "--size 1280x1024 --scale 1 --out" in log,
        "/usr/share/plymouth/themes/Chicago95-2000" in log,
        "would: sudo plymouth-set-default-theme -R Chicago95-2000" in log,
    ) == (True, True, True, True)
    assert "sudo systemctl enable /usr/share/plymouth/themes/Chicago95-2000/chicago95-service-status.service" in log
    assert "--text-loader --out" in log
    assert "/loader.png" in log
    assert any("--progress-strip" in line and "/Chicago95-2000.script" in line for line in log.splitlines())


@pytest.mark.parametrize(
    "assignments, style",
    [("SETUP_BOOT_STYLE=2000 SETUP_LOGIN_STYLE=classic", "2000"), ("SETUP_LOGIN_STYLE=2000", "2000"), ("", "classic")],
)
def test_the_boot_style_is_its_own_setting_and_follows_the_login_style_until_set(tmp_path, assignments, style):
    assert run_bash_with_steps(tmp_path, f"{assignments} boot_style") == [style]


def test_dry_run_of_a_2000_boot_screen_with_a_classic_login_still_builds_the_2000_plymouth_theme(tmp_path):
    plymouth_stub(tmp_path)
    run_setup(tmp_path, "--dry-run", "--login-style=classic", "--boot-style=2000", "--components=plymouth,splash")
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()
    assert (
        "would: sudo plymouth-set-default-theme -R Chicago95-2000" in log,
        "(loading screen: 2000, " in log,
    ) == (True, True)


def test_dry_run_of_a_classic_boot_screen_with_a_2000_login_keeps_chicago95s_own_plymouth_theme(tmp_path):
    plymouth_stub(tmp_path)
    (tmp_path / "src/Chicago95/Plymouth/Chicago95").mkdir(parents=True)
    run_setup(tmp_path, "--dry-run", "--login-style=2000", "--boot-style=classic", "--components=plymouth")
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()
    assert ("would: sudo plymouth-set-default-theme -R Chicago95\n" in log, "Chicago95-2000" in log) == (True, False)


def test_dry_run_of_the_classic_boot_screen_keeps_chicago95s_own_plymouth_theme(tmp_path):
    plymouth_stub(tmp_path)
    (tmp_path / "src/Chicago95/Plymouth/Chicago95").mkdir(parents=True)
    run_setup(tmp_path, "--dry-run", "--login-style=classic", "--components=plymouth")
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()
    assert ("would: sudo plymouth-set-default-theme -R Chicago95\n" in log, "Chicago95-2000" in log) == (True, False)


@pytest.mark.parametrize("text_loader", [False, True])
def test_splash_image_tool_draws_the_2000_loading_screen_at_the_size_asked(tmp_path, text_loader):
    from PIL import Image

    splash = tmp_path / "splash"
    shutil.copytree(REPO / "splash/chicago95.splashscreen/contents/splash", splash)
    (splash / "settings.js").write_text(
        '.pragma library\nvar style = "2000"\nvar brandText = "Chicago 2000"\nvar brandLogo = ""\n'
        'var edition = "Professional"\nvar tagline = "Built on Linux Technology"\nvar company = "KDE"\n'
        'var companyLogo = ""\nvar loadingText = "Starting up..."\nvar footer = "Chicago95"\nvar picture = ""\n'
    )
    subprocess.run(
        [
            sys.executable,
            str(REPO / "bin/chicago95-splash-image"),
            "--splash",
            str(splash),
            "--size",
            "640x480",
            *(["--text-loader"] if text_loader else []),
            "--out",
            str(tmp_path / "screen.png"),
        ],
        check=True,
        capture_output=True,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        timeout=60,
    )
    image = Image.open(tmp_path / "screen.png").convert("RGB")
    if text_loader:
        assert image.size == (640, 480)
        assert image.getpixel((10, 10)) == (0, 0, 0)
        # A 640 pixel wide screen shows the 720x400 text mode at 8/9, 62 pixels down. The caption and the bar's
        # empty cells are baked into the loader; Plymouth supplies the moving blocks.
        assert image.crop((0, 377, 640, 387)).getcolors(maxcolors=4) is not None
        assert image.crop((0, 377, 640, 387)).getextrema() == ((0, 168),) * 3
        assert image.crop((232, 361, 381, 374)).getbbox() is not None
        block = Image.open(tmp_path / "loader-block.png").convert("RGB")
        assert block.getpixel((0, 0)) == (168, 168, 168)
    else:
        assert (image.size, image.getpixel((10, 10)), image.getpixel((320, 420))) == (
            (640, 480),
            (247, 247, 247),
            (0, 37, 160),
        )


def test_the_2000_plymouth_script_places_the_originals_18_blocks_in_the_640_by_480_layout():
    script = (REPO / "plymouth/Chicago95-2000/Chicago95-2000.script").read_text()
    assert (
        "SetBootProgressFunction" in script,
        'Image("screen.png")' in script,
        "(1 + 9 * i) * unit" in script,
        "footer_y + Math.Int(436 * unit" in script,
        "Math.Min(desktop_scale, Math.Min(screen_width / 640, screen_height / 480))" in script,
        "i < 18" in script,
    ) == (True, True, True, True, True, True)


def test_saved_settings_record_the_installed_commit_for_the_update_check(tmp_path):
    head = subprocess.run(
        ["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, check=False
    ).stdout.strip()
    saved = run_bash_with_steps(
        tmp_path,
        f"SETUP_DRY_RUN=0; MANIFEST={tmp_path}/manifest; STATE_DIR={tmp_path}; save_settings; "
        f"grep ^COMMIT= {tmp_path}/.config/chicago95/setup.conf",
    )

    assert saved == [f"COMMIT={head}"]


def setup_log(home):
    return next(home.glob("chicago95-setup-*.log")).read_text()


def test_a_second_run_takes_the_previous_runs_choices_as_its_defaults(tmp_path):
    run_setup(tmp_path, "--components=sounds", "--sounds=Windows98", "--look=2000", "--start-text=Go", "--panel=32")

    run_setup(tmp_path, "--components=sounds")

    assert {key: read_saved_settings(tmp_path).get(key) for key in ("SOUND_THEME", "LOOK", "START_TEXT", "PANEL")} == {
        "SOUND_THEME": "Windows98",
        "LOOK": "2000",
        "START_TEXT": "Go",
        "PANEL": "32",
    }


def test_a_flag_still_wins_over_the_remembered_choice(tmp_path):
    run_setup(tmp_path, "--components=sounds", "--sounds=Windows98")

    run_setup(tmp_path, "--components=sounds", "--sounds=Windows2000")

    assert read_saved_settings(tmp_path)["SOUND_THEME"] == "Windows2000"


def test_explicit_icons_apply_with_a_partial_component_list(tmp_path):
    config = tmp_path / ".config/chicago95"
    config.mkdir(parents=True)
    (config / "setup.conf").write_text("LOOK=luna\nICONS=windowsxp\nCOMPONENTS=animations\n")
    log = dry_run_log(tmp_path, "--components=animations", "--icons=windows7")
    assert kwriteconfig("kdeglobals", "Icons", "Theme", "Windows-7-SVG") in log
    assert "kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme " not in log


def test_explicit_desktop_look_includes_icons_after_partial_setup(tmp_path):
    config = tmp_path / ".config/chicago95"
    config.mkdir(parents=True)
    (config / "setup.conf").write_text("LOOK=luna\nCOMPONENTS=animations\n")
    log = dry_run_log(tmp_path, "--look=aero")
    assert "Components: look animations" in log
    assert kwriteconfig("kdeglobals", "Icons", "Theme", "Windows-7-SVG") in log


@pytest.mark.parametrize("look", ["1995", "1998", "2000", "2001", "luna", "aero"])
def test_setup_selects_the_title_buttons_in_both_gtk_versions(tmp_path, look):
    log = dry_run_log(tmp_path, "--components=look", f"--look={look}")
    buttons = "icon:minimize,maximize,close"
    for version in ("3.0", "4.0"):
        config = tmp_path / f".config/gtk-{version}/settings.ini"
        assert kwriteconfig(config, "Settings", "gtk-decoration-layout", buttons) in log
    assert f"would: gsettings set org.gnome.desktop.wm.preferences button-layout {buttons}" in log


def test_the_components_of_earlier_runs_are_remembered_and_picked_again_by_default(tmp_path):
    run_setup(tmp_path, "--components=sounds,background")
    run_setup(tmp_path, "--components=lockscreen")
    for log in tmp_path.glob("chicago95-setup-*.log"):
        log.unlink()

    run_setup(tmp_path, "--dry-run")

    picked = next(line for line in setup_log(tmp_path).splitlines() if line.startswith("Components: ")).split()[1:]

    assert (read_saved_settings(tmp_path)["COMPONENTS"], picked) == (
        "sounds background lockscreen",
        ["sounds", "background", "lockscreen"],
    )


def test_the_look_greys_toolbar_icons_until_the_pointer_is_over_them_in_every_kde_program(tmp_path):
    """KIconLoader's effects, which the Plasma platform theme applies to every Qt program's themed icons."""
    log = dry_run_log(tmp_path, "--components=look")

    assert [
        f"would: kwriteconfig6 --file kdeglobals --group {group} --key {key} {value}" in log
        for group in ("MainToolbarIcons", "ToolbarIcons")
        for key, value in (("DefaultEffect", "togray"), ("DefaultValue", "1"), ("ActiveEffect", "none"))
    ] == [True] * 6


def test_the_base_theme_greys_gtk_toolbar_icons_until_the_pointer_is_over_them(tmp_path):
    log = dry_run_log(tmp_path, "--components=base")

    assert [
        f"{REPO}/config/gtk-toolbar-icons-gtk3.css" in log and f"{tmp_path}/.config/gtk-3.0/gtk.css" in log,
        f"{REPO}/config/gtk-toolbar-icons.css" in log and f"{tmp_path}/.config/gtk-4.0/gtk.css" in log,
    ] == [True, True]


def test_the_gtk_toolbar_icon_rule_is_appended_once_however_often_setup_runs(tmp_path):
    # This is an installer idempotence test, not a network/Chicago95 download test.
    source = tmp_path / "src/Chicago95"
    for part in (
        "Theme/Chicago95/gtk-3.0",
        "Theme/Chicago95/gtk-4.0",
        "Icons/Chicago95",
        "Cursors/Chicago95_Animated_Hourglass_Cursors_HiDPI",
        "sounds/Chicago95",
    ):
        (source / part).mkdir(parents=True)
    for version in ("3.0", "4.0"):
        (source / f"Theme/Chicago95/gtk-{version}/gtk.css").write_text("@define-color bg_color #c0c0c0;\n")
    (source / "Icons/Chicago95/index.theme").write_text("[Icon Theme]\nName=Chicago95\nInherits=hicolor\n")
    first = run_setup(tmp_path, "--components=base")
    second = run_setup(tmp_path, "--components=base")
    assert first.returncode == second.returncode == 0, first.stderr + second.stderr

    assert [
        (tmp_path / ".config/gtk-3.0/gtk.css").read_text().count("-gtk-icon-effect: dim"),
        (tmp_path / ".config/gtk-4.0/gtk.css").read_text().count("-gtk-icon-filter: grayscale(1)"),
    ] == [1, 1]


def test_the_tools_get_the_animations_library_and_its_table_beside_it(tmp_path):
    log = dry_run_log(tmp_path, "--components=controlpanel")

    assert (
        ".local/lib/chicago95/chicago95animations.py" in log,
        ".local/lib/chicago95/animations.conf" in log,
    ) == (True, True)


def test_reinstalling_notifications_keeps_their_motion_off_when_the_effects_tab_turned_it_off(tmp_path):
    saved = tmp_path / "setup.conf"
    saved.write_text("ANIM_NOTIFICATIONS=none\n")

    log = dry_run_log(tmp_path, f"--settings={saved}", "--components=notifications")

    assert plugin("chicago95notifications", "true") not in log


def test_the_control_panel_gets_the_screensaver_pictures_for_its_monitor(tmp_path):
    assert ".local/share/chicago95/screensaver-previews" in dry_run_log(tmp_path, "--components=controlpanel")


POINTER = "would: kwriteconfig6 --file kcminputrc --group Libinput --group 5426 --group 148 --group Razer Orochi V2"


def test_dry_run_of_the_mouse_component_sets_the_double_click_time_and_each_pointers_hand_and_speed(tmp_path):
    (tmp_path / ".config").mkdir()
    (tmp_path / ".config/kcminputrc").write_text(
        "[Libinput][5426][148][Razer Orochi V2]\nNaturalScroll=true\n\n[Mouse]\ncursorSize=48\n"
    )
    settings = tmp_path / "chosen.conf"
    settings.write_text("MOUSE_HAND=left\nDOUBLE_CLICK_MS=300\nPOINTER_SPEED=0.4\n")
    log = dry_run_log(tmp_path, "--components=mouse", f"--settings={settings}")

    assert [
        "would: kwriteconfig6 --file kdeglobals --group KDE --key DoubleClickInterval 300" in log,
        f"{POINTER} --key LeftHanded true" in log,
        f"{POINTER} --key PointerAcceleration 0.4" in log,
    ] == [True, True, True]


def test_the_session_environment_makes_firefox_take_the_window_managers_title_bar():
    environment = (REPO / "config/environment.d/chicago95.conf").read_text()

    assert "MOZ_GTK_TITLEBAR_DECORATION=system" in environment.splitlines()


def test_a_dry_run_of_any_tool_installs_the_session_environment(tmp_path):
    log = dry_run_log(tmp_path, "--components=controlpanel")

    assert "config/environment.d/chicago95.conf" in log and ".config/environment.d/chicago95.conf" in log


def test_gtk_title_gradient_of_a_solid_2000_title_keeps_no_end_colour_margins(tmp_path):
    assert run_bash_with_steps(tmp_path, 'SETUP_BEVEL=2000; gtk_gradient "#000080"') == [
        "linear-gradient(to right, #000080, #000080), linear-gradient(#000080, #000080)"
    ]


def test_gtk_title_gradient_of_2000_holds_18_and_54_pixel_end_colours_around_a_ramp_half_a_level_lower(tmp_path):
    assert run_bash_with_steps(tmp_path, 'SETUP_BEVEL=2000; gtk_gradient "#808080,#C0C0C0"') == [
        "linear-gradient(to right, rgb(127.4990, 127.4990, 127.4990) 0.5px, rgb(191.4190, 191.4190, 191.4190))"
        ", linear-gradient(#C0C0C0, #C0C0C0)"
        "; background-size: calc(100% - 72px) 100%, 100% 100%; background-position: 18px 0, 0 0"
        "; background-repeat: no-repeat; box-shadow: inset 19px 0 #808080"
    ]


def test_gtk_title_gradient_of_2000_keeps_the_channels_both_ends_share_at_their_own_level(tmp_path):
    assert run_bash_with_steps(tmp_path, 'SETUP_BEVEL=2000; gtk_gradient "#102080,#1020FF"')[0].startswith(
        "linear-gradient(to right, rgb(16.0000, 32.0000, 127.4990) 0.5px, rgb(16.0000, 32.0000, 254.3403))"
    )


def test_gtk_title_gradient_of_2000_starts_a_channel_rising_from_zero_at_zero(tmp_path):
    assert run_bash_with_steps(tmp_path, 'SETUP_BEVEL=2000; gtk_gradient "#000080,#1084D0"')[0].startswith(
        "linear-gradient(to right, rgb(0.0000, 0.0000, 127.4990) 0.5px, rgb(15.4790, 131.3340, 207.3990))"
    )


@pytest.mark.parametrize(("dpi", "image_height", "svg_height"), [(96, "14", 14), (120, "14.4", 18)])
def test_the_look_paints_gtk_drawn_title_bars_in_its_active_and_inactive_colours(
    tmp_path, dpi, image_height, svg_height
):
    (tmp_path / ".config/gtk-3.0").mkdir(parents=True)
    (tmp_path / ".config/gtk-3.0/gtk.css").write_text("@import 'colors.css';\n")
    for _ in range(2):
        run_bash_with_steps(
            tmp_path,
            f"apply_look 1995; SETUP_DRY_RUN=0; SETUP_DPI={dpi}; MANIFEST={tmp_path}/manifest; STATE_DIR={tmp_path}; "
            'write_gtk_titlebar_css "#0A246A,#A6CAF0" "#808080,#C0C0C0" "rgb(212,208,200)"',
        )
    gtk3 = (tmp_path / ".config/gtk-3.0/gtk.css").read_text()
    gtk4 = (tmp_path / ".config/gtk-4.0/gtk.css").read_text()
    caption = tmp_path / "gtk-classic-caption/close-disabled.svg"
    if dpi == 120:
        # GTK 4 paints the 21×19 device pixel face Windows draws at 125%.
        device_face = caption.with_name("close-disabled-device.svg")
        assert device_face.as_uri() in gtk4
        assert 'viewBox="0 0 21 19"' in device_face.read_text()
        assert "background-size: 16.8px 15.2px;" in gtk4
        # The 2× GTK 3 image is a cell on the four-pixel grid with the native face inside.
        backing = caption.with_name("close-disabled@2x.svg")
        assert f'url("{backing.as_uri()}")' in gtk3
        assert 'width="40" height="40" viewBox="0 0 25 25"' in backing.read_text()
        assert "background-size: 20px 20px;" in gtk3
    else:
        assert caption.as_uri() in gtk3
        assert f'viewBox="0 0 16 {svg_height}"' in caption.read_text()
        assert caption.as_uri() in gtk4
        assert all(f"background-size: 16px {image_height}px;" in sheet for sheet in (gtk3, gtk4))

    assert (
        gtk3.count("Chicago95 title bars BEGIN"),
        gtk3.startswith("@import 'colors.css';\n"),
        "linear-gradient(to right, #0A246A, #A6CAF0), linear-gradient(#A6CAF0, #A6CAF0); background-color: #0A246A; "
        "color: #FFFFFF; font-weight: bold" in gtk3,
        "linear-gradient(to right, #808080, #C0C0C0), linear-gradient(#C0C0C0, #C0C0C0); background-color: #808080; "
        "color: rgb(212,208,200)" in gtk3,
        "headerbar.titlebar:backdrop" in gtk4,
    ) == (1, True, True, True, True)


def test_a_dry_run_of_the_look_announces_the_gtk_title_bar_colours(tmp_path):
    log = dry_run_log(tmp_path, "--components=look", "--look=1995")

    assert "would: write the title bar colours into" in log


def test_reinstall_with_the_saved_start_logo_pointing_at_the_installed_logo_exits_0_and_keeps_the_logo(tmp_path):
    installed_logo = tmp_path / ".local/share/chicago95/start-logo.png"
    installed_logo.parent.mkdir(parents=True)
    installed_logo.write_bytes(b"saved logo")
    saved = tmp_path / "setup.conf"
    saved.write_text(f"START_LOGO={installed_logo}\n")

    result = run_setup(tmp_path, "--components=startmenu", f"--settings={saved}")

    assert (result.returncode, installed_logo.read_bytes()) == (0, b"saved logo")


def test_mouse_alone_reloads_kwin_without_clearing_plasma_caches(tmp_path):
    log = dry_run_log(tmp_path, "--components=mouse")

    assert ("org.kde.KWin.reconfigure" in log, "qmlcache" in log) == (True, False)


def test_taskbar_clears_plasma_caches_for_the_new_applets(tmp_path):
    assert "qmlcache" in dry_run_log(tmp_path, "--components=taskbar")


def install_shell_files(home):
    installed_menus_qss(home, "apply_look 1995; SETUP_SCALE=1")
    shutil.copytree(REPO / "data/qml", home / ".local/share/chicago95/qml")


def test_screensaver_with_the_shell_files_already_installed_leaves_plasma_caches(tmp_path):
    install_shell_files(tmp_path)

    assert "qmlcache" not in dry_run_log(tmp_path, "--components=screensaver")


def test_screensaver_with_a_new_menu_style_sheet_clears_plasma_caches(tmp_path):
    install_shell_files(tmp_path)
    (tmp_path / ".local/share/chicago95/plasmashell-menus.qss").write_text("QMenu {}\n")

    assert "qmlcache" in dry_run_log(tmp_path, "--components=screensaver")


def expected_flat_decoration(log, look="classic"):
    package = f"org.chicago95.{look}"
    if f"/kwin/decorations/{package}/contents/ui/Theme.js" in log:
        return package
    return "__aurorae__svg__Chicago95Luna" if look == "luna" else "__aurorae__svg__Chicago95"


def test_look_luna_installs_the_luna_themes_and_selects_them(tmp_path):
    log = dry_run_log(tmp_path, "--components=look,taskbar,fonts", "--look=luna")
    home = str(tmp_path)

    assert (
        f"cp -r {REPO}/luna/aurorae/theme {home}/.local/share/aurorae/themes/Chicago95Luna" in log,
        f"cp -r {REPO}/luna/plasma-style/theme {home}/.local/share/plasma/desktoptheme/Chicago95Luna" in log,
        kwriteconfig("kwinrc", "org.kde.kdecoration2", "theme", expected_flat_decoration(log, "luna")) in log,
        "plasma-apply-desktoptheme Chicago95Luna" in log,
        "plasma-apply-colorscheme Chicago95Luna" in log,
        " panel=30 " in log,
        f"cp {REPO}/luna/fontconfig/61-chicago95-luna-fonts.conf "
        f"{home}/.config/fontconfig/conf.d/61-chicago95-luna-fonts.conf" in log,
        "--key activeFont Trebuchet MS,10,-1,5,75,0,0,0,0,0" in log,
    ) == (True,) * 8


def expected_aero_decoration(log):
    if "install_caption.py" in log:
        return "org.chicago95.aero"
    return "__aurorae__svg__Chicago95Aero"


def test_aero_decoration_installs_the_glass_theme_selects_it_and_turns_on_kwins_blur(tmp_path):
    log = dry_run_log(tmp_path, "--components=look", "--decoration=aero")
    home = str(tmp_path)

    assert (
        f"cp -r {REPO}/aero/aurorae/theme {home}/.local/share/aurorae/themes/Chicago95Aero" in log,
        kwriteconfig("kwinrc", "org.kde.kdecoration2", "theme", expected_aero_decoration(log)) in log,
        "kwriteconfig6 --file kwinrc --group Plugins --key blurEnabled true" in log,
        "kwriteconfig6 --file chicago95rc --group Look --key decoration aero" in log,
    ) == (True,) * 4


@pytest.mark.parametrize("style", ["aero", "luna"])
def test_reloading_the_running_decoration_switches_kwin_to_breeze_and_back_without_restarting_it(
    tmp_path, monkeypatch, style
):
    plugin = tmp_path / "org.kde.kdecoration3/org.kde.breeze.so"
    plugin.parent.mkdir()
    plugin.touch()
    stub_commands(
        tmp_path,
        monkeypatch,
        qtpaths6='echo "$HOME"',
        kwriteconfig6='shift 5; echo "$*" >> "$HOME/calls"',
        gdbus='echo reconfigure >> "$HOME/calls"',
    )
    session = Setup({}, repo=REPO, home=tmp_path, environment={"DBUS_SESSION_BUS_ADDRESS": "test"})

    chicago95appliers.reload_caption_decoration(session, f"org.chicago95.{style}")

    assert (tmp_path / "calls").read_text().splitlines() == [
        "library org.kde.breeze",
        "theme Breeze",
        "reconfigure",
        "library org.kde.kwin.aurorae",
        f"theme org.chicago95.{style}",
        "reconfigure",
    ]


@pytest.mark.parametrize("style", ["aero", "luna"])
def test_reapplying_the_decoration_kwin_already_draws_asks_for_its_reload(tmp_path, style):
    for installed in (
        "aurorae.qml",
        "Qt5Compat/GraphicalEffects/qmldir",
        "org.kde.kdecoration3/org.kde.kwin.aurorae.v2.so",
    ):
        (tmp_path / installed).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / installed).touch()
    lines = run_bash_with_steps(
        tmp_path,
        f"""
        SETUP_DECORATION={style}
        qtpaths6() {{ if [ "$1" = --locate-file ]; then echo "$HOME/aurorae.qml"; else echo "$HOME"; fi; }}
        kreadconfig6() {{ echo org.chicago95.{style}; }}
        apply_aero_glass() {{ :; }}
        select_aero_blur() {{ :; }}
        configure_zoom_titlebar() {{ :; }}
        put_tree() {{ :; }}
        put_file() {{ :; }}
        run() {{ :; }}
        kconf() {{ :; }}
        apply_decoration
        echo "$CAPTION_RELOAD"
        """,
    )

    assert lines == [f"org.chicago95.{style}"]


def test_aero_taskbar_installs_the_superbar_style_and_parts_and_a_40_pixel_panel(tmp_path):
    log = dry_run_log(tmp_path, "--components=look,taskbar", "--taskbar-style=aero")
    home = str(tmp_path)
    plasmoids = f"{home}/.local/share/plasma/plasmoids"

    assert (
        f"cp -r {REPO}/aero/plasma-style/theme {home}/.local/share/plasma/desktoptheme/Chicago95Aero" in log,
        "plasma-apply-desktoptheme Chicago95Aero" in log,
        f"cp -r {REPO}/aero/plasmoids/org.chicago95.tasks/contents/ui/aero "
        f"{plasmoids}/org.chicago95.tasks/contents/ui/aero" in log,
        f"cp -r {REPO}/aero/plasmoids/org.chicago95.start/contents/ui/aero "
        f"{plasmoids}/org.chicago95.start/contents/ui/aero" in log,
        " panel=40 " in log,
    ) == (True,) * 5


def test_look_aero_installs_the_glass_decoration_and_the_superbar(tmp_path):
    log = dry_run_log(tmp_path, "--look=aero", "--components=look,taskbar")

    assert (
        kwriteconfig("kwinrc", "org.kde.kdecoration2", "theme", expected_aero_decoration(log)) in log,
        "plasma-apply-desktoptheme Chicago95Aero" in log,
        " panel=40 " in log,
    ) == (True,) * 3


def test_look_aero_builds_the_windows_7_boot_theme(tmp_path):
    plymouth_stub(tmp_path)
    run_setup(tmp_path, "--dry-run", "--look=aero", "--screen=1280x1024@1", "--components=plymouth")
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()

    assert "would: sudo plymouth-set-default-theme -R Chicago95-7" in log


def test_settings_file_with_look_aero_keeps_the_glass_decoration_and_the_windows_7_boot_style(tmp_path):
    settings = tmp_path / "choices.conf"
    settings.write_text("LOOK=aero\n")

    assert run_bash_with_steps(
        tmp_path, f'load_settings {settings}; echo "$SETUP_DECORATION $SETUP_TASKBAR_STYLE $SETUP_BOOT_STYLE"'
    ) == ["aero aero 7"]


def test_look_luna_writes_the_component_keys_to_chicago95rc(tmp_path):
    log = dry_run_log(tmp_path, "--components=look,taskbar,fonts", "--look=luna")

    assert [
        line.split("--file chicago95rc ", 1)[1]
        for line in log.splitlines()
        if "would: kwriteconfig6 --file chicago95rc" in line
    ] == [
        "--group Look --key decoration luna",
        "--group Look --key captionDpi 96",
        "--group Look --key controlPanelStyle auto",
        "--group Look --key widgetStyle luna",
        "--group Look --key bevel 2000",
        "--group Look --key taskbarStyle luna",
        "--group StartMenu --key style luna",
    ]


def test_look_1995_with_taskbar_style_luna_selects_the_luna_plasma_theme_and_the_flat_decoration(tmp_path):
    log = dry_run_log(tmp_path, "--components=look,taskbar,fonts", "--look=1995", "--taskbar-style=luna")

    assert (
        "plasma-apply-desktoptheme Chicago95Luna" in log,
        kwriteconfig("kwinrc", "org.kde.kdecoration2", "theme", expected_flat_decoration(log)) in log,
        "plasma-apply-colorscheme Chicago95\n" in log,
        " panel=30 " in log,
    ) == (True, True, True, True)


def test_luna_generator_setup_installs_writes_the_same_decoration_as_the_shipped_one(tmp_path):
    run_bash_with_steps(tmp_path, "SETUP_LOG=/dev/null; ui_progress() { :; }; install_luna_theme_files")
    installed = tmp_path / ".local/share/chicago95/luna-generators/luna/aurorae/make_luna_aurorae.py"
    written = tmp_path / "written"
    command = [sys.executable, str(installed), "--out", str(written)]
    finished = subprocess.run(command, check=False, capture_output=True, text=True)

    assert finished.returncode == 0, finished.stderr
    assert (written / "decoration.svg").read_text() == (REPO / "luna/aurorae/theme/decoration.svg").read_text()


def test_look_1995_installs_only_the_flat_themes(tmp_path):
    log = dry_run_log(tmp_path, "--components=look,taskbar,fonts", "--look=1995")

    assert (
        kwriteconfig("kwinrc", "org.kde.kdecoration2", "theme", expected_flat_decoration(log)) in log,
        "plasma-apply-desktoptheme Chicago95\n" in log,
        "Chicago95Luna" in log,
        "61-chicago95-luna-fonts.conf" in log,
        " panel=28 " in log,
    ) == (True, True, False, False, True)


def test_decoration_flag_overrides_the_preset_decoration(tmp_path):
    log = dry_run_log(tmp_path, "--components=look,taskbar,fonts", "--look=2000", "--decoration=luna")

    assert (
        kwriteconfig("kwinrc", "org.kde.kdecoration2", "theme", expected_flat_decoration(log, "luna")) in log,
        "plasma-apply-desktoptheme Chicago95\n" in log,
        "--file chicago95rc --group Look --key decoration luna" in log,
    ) == (True, True, True)


def component_dry_run_log(tmp_path, *flags):
    subprocess.run(
        [str(REPO / "install.sh"), "--plain", "--yes", "--dry-run", *flags],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=120,
        env={"PATH": "/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path), "TMPDIR": str(tmp_path)},
        check=False,
    )
    return next(tmp_path.glob("chicago95-setup-*.log")).read_text()


def test_dry_run_of_the_luna_look_copies_the_luna_trees_into_the_login_theme(tmp_path):
    log = component_dry_run_log(tmp_path, "--look=luna", "--components=sddm")

    assert [
        f"would: sudo cp -r {REPO}/luna/{tree} /usr/share/sddm/themes/Chicago95Plasma/luna/{tree}" in log
        for tree in ("qml", "sddm", "images")
    ] == [True, True, True]


def test_dry_run_of_the_luna_look_copies_the_luna_trees_into_the_loading_screen(tmp_path):
    log = component_dry_run_log(tmp_path, "--look=luna", "--components=splash")
    splash = f"{tmp_path}/.local/share/plasma/look-and-feel/chicago95.splashscreen/contents/splash/luna"

    assert [f"would: cp -r {REPO}/luna/{tree} {splash}/{tree}" in log for tree in ("qml", "splash", "images")] == [
        True,
        True,
        True,
    ]


def test_dry_run_of_the_luna_look_installs_the_xp_boot_theme_with_the_branded_logo(tmp_path):
    log = component_dry_run_log(tmp_path, "--look=luna", "--components=plymouth")
    build = next(line.split()[-1] for line in log.splitlines() if "/luna/plymouth/Chicago95-XP " in line)

    assert (
        f"luna/plymouth/branded_logo.py --out {build} --name Chicago95" in log,
        f"would: sudo cp -r {build} /usr/share/plymouth/themes/Chicago95-XP" in log,
    ) == (True, True)


def test_dry_run_of_the_luna_look_installs_the_dialog_flag_pictures_with_the_tools(tmp_path):
    log = component_dry_run_log(tmp_path, "--look=luna", "--components=controlpanel")

    assert f"would: cp -r {REPO}/luna/lib/images {tmp_path}/.local/lib/chicago95/images" in log


def test_dry_run_of_the_aero_look_installs_the_shutdown_button_svg(tmp_path):
    log = component_dry_run_log(tmp_path, "--look=aero", "--components=controlpanel")

    assert f"{REPO}/aero/shutdown-button.svg -> {tmp_path}/.local/share/chicago95/aero-shutdown-button.svg" in log


@pytest.mark.parametrize("look", ["2000", "2001"])
@pytest.mark.parametrize("group", ["Colors:Window", "Colors:Button", "Colors:Header", "Colors:Complementary"])
def test_dry_run_of_a_warm_grey_look_gives_the_alternate_background_its_face(tmp_path, look, group):
    log = component_dry_run_log(tmp_path, f"--look={look}", "--components=look")

    assert f"kwriteconfig6 --file kdeglobals --group {group} --key BackgroundAlternate 212,208,200" in log


@pytest.mark.parametrize("look", ["2000", "2001"])
def test_dry_run_of_a_warm_grey_look_gives_the_alternate_selection_its_colour(tmp_path, look):
    log = component_dry_run_log(tmp_path, f"--look={look}", "--components=look")

    assert "kwriteconfig6 --file kdeglobals --group Colors:Selection --key BackgroundAlternate 10,36,106" in log


def test_dry_run_of_the_2001_login_screen_draws_the_luna_frame_of_its_sign_in_dialog(tmp_path):
    log = component_dry_run_log(tmp_path, "--look=2001", "--components=sddm")

    assert (
        f"would: env QT_QPA_PLATFORM=offscreen python3 {REPO}/bin/chicago95-shutdown "
        f"--luna-dialog-frame {tmp_path}/.local/share/chicago95/luna-dialog-frame.png"
    ) in log


@pytest.mark.parametrize("variant", ["", "-inactive", "-message"])
def test_dry_run_of_the_2001_login_screen_copies_each_luna_frame_of_its_sign_in_into_the_theme(tmp_path, variant):
    log = component_dry_run_log(tmp_path, "--look=2001", "--components=sddm")

    assert (
        f"luna-dialog-frame{variant}.png -> /usr/share/sddm/themes/Chicago95Plasma/luna-dialog-frame{variant}.png"
        in log
    )


@pytest.mark.parametrize("state", ["normal", "pressed", "disabled", "default", "focused"])
def test_dry_run_of_the_2001_login_screen_copies_each_luna_button_face_into_the_theme(tmp_path, state):
    log = component_dry_run_log(tmp_path, "--look=2001", "--components=sddm")

    name = f"luna-dialog-button-{state}.png"
    assert f"{name} -> /usr/share/sddm/themes/Chicago95Plasma/{name}" in log


def test_dry_run_of_the_2001_look_uses_the_xp_flag_and_the_xp_professional_banner(tmp_path):
    log = component_dry_run_log(tmp_path, "--look=2001", "--components=startmenu")

    assert [
        f"-> {tmp_path}/.local/share/chicago95/start-logo.png" in log and "logo-xp-16.png" in log,
        "Start menu banner: Windows XP Professional" in log,
    ] == [True, True]


def widget_look_log(tmp_path, *arguments, qt_style_dirs=None, prepare=None):
    if prepare:
        prepare(tmp_path)
    environment = {
        "PATH": f"{tmp_path}/stubs:/usr/bin:/bin",
        "SETUP_OS_RELEASE": "/dev/null",
        "HOME": str(tmp_path),
        "TMPDIR": str(tmp_path),
    }
    if qt_style_dirs:
        environment["SETUP_QT_STYLE_DIRS"] = str(qt_style_dirs)
    subprocess.run(
        [str(REPO / "install.sh"), "--plain", "--yes", "--dry-run", "--components=look,fonts", *arguments],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=120,
        env=environment,
        check=False,
    )
    return next(tmp_path.glob("chicago95-setup-*.log")).read_text()


def kvantum_plugin_folder(tmp_path):
    folder = tmp_path / "qt6-styles"
    folder.mkdir()
    (folder / "libkvantum.so").write_text("")
    return folder


def test_look_luna_with_kvantum_installs_the_kvantum_theme_and_selects_it(tmp_path):
    log = widget_look_log(tmp_path, "--look=luna", qt_style_dirs=kvantum_plugin_folder(tmp_path))
    home = str(tmp_path)

    assert (
        f"would: cp -r {REPO}/luna/kvantum/Chicago95Luna {home}/.config/Kvantum/Chicago95Luna" in log,
        f"would: kwriteconfig6 --file {home}/.config/Kvantum/kvantum.kvconfig --group General --key theme Chicago95Luna"
        in log,
        "would: kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle kvantum\n" in log,
        "widgetStyle Fusion" in log,
    ) == (True, True, True, False)


def test_look_luna_without_kvantum_falls_back_to_fusion_and_logs_a_note(tmp_path):
    log = widget_look_log(tmp_path, "--look=luna", qt_style_dirs=tmp_path / "no-styles")

    assert (
        "would: kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle Fusion\n" in log,
        "note: Kvantum is not installed, so the Windows XP widgets use the Fusion style" in log,
        "Kvantum/Chicago95Luna" in log,
        "widgetStyle kvantum" in log,
    ) == (True, True, False, False)


def test_look_luna_installs_the_gtk_theme_and_selects_it_for_gtk_three_four_and_x11(tmp_path):
    log = widget_look_log(tmp_path, "--look=luna", qt_style_dirs=tmp_path / "no-styles")

    assert (
        f"would: cp -r {REPO}/luna/gtk/Chicago95Luna {tmp_path}/.themes/Chicago95Luna" in log,
        f"--file {tmp_path}/.config/gtk-3.0/settings.ini --group Settings --key gtk-theme-name Chicago95Luna" in log,
        f"--file {tmp_path}/.config/gtk-4.0/settings.ini --group Settings --key gtk-theme-name Chicago95Luna" in log,
        f'Net/ThemeName "Chicago95Luna"| {tmp_path}/.config/xsettingsd/xsettingsd.conf' in log,
    ) == (True,) * 4


def test_look_luna_selects_chicago95luna_in_gsettings_for_wayland_gtk_programs(tmp_path):
    log = widget_look_log(tmp_path, "--look=luna", qt_style_dirs=tmp_path / "no-styles")

    assert "would: gsettings set org.gnome.desktop.interface gtk-theme Chicago95Luna\n" in log


@pytest.mark.parametrize("version", ["3.0", "4.0"])
def test_the_look_turns_gtk_overlay_scrolling_off_so_scroll_bars_stay_on_screen(tmp_path, version):
    log = widget_look_log(tmp_path, "--look=luna", qt_style_dirs=tmp_path / "no-styles")

    settings = f"{tmp_path}/.config/gtk-{version}/settings.ini"

    assert kwriteconfig(settings, "Settings", "gtk-overlay-scrolling", "false") in log


LIBRE_FRANKLIN_FILES = ("LibreFranklin-Variable.ttf", "LibreFranklin-Italic-Variable.ttf", "OFL.txt")


def without_fonts(tmp_path):
    stubs = tmp_path / "stubs"
    stubs.mkdir(exist_ok=True)
    (stubs / "fc-list").write_text("#!/bin/sh\nexit 0\n")
    (stubs / "fc-list").chmod(0o755)


def test_look_luna_fetches_libre_franklin_for_the_start_button_when_no_copy_is_installed(tmp_path):
    log = widget_look_log(tmp_path, "--look=luna", qt_style_dirs=tmp_path / "no-styles", prepare=without_fonts)
    folder = f"{tmp_path}/.local/share/fonts/LibreFranklin"

    assert [
        f"would: curl -fsSL -o {folder}/{name} https://raw.githubusercontent.com/google/fonts/main/ofl/librefranklin/"
        in log
        for name in LIBRE_FRANKLIN_FILES
    ] == [True] * 3


def test_look_luna_leaves_an_installed_libre_franklin_alone(tmp_path):
    def with_the_font(home):
        stubs = home / "stubs"
        stubs.mkdir(exist_ok=True)
        (stubs / "fc-list").write_text("#!/bin/sh\necho 'Libre Franklin'\n")
        (stubs / "fc-list").chmod(0o755)

    log = widget_look_log(tmp_path, "--look=luna", qt_style_dirs=tmp_path / "no-styles", prepare=with_the_font)

    assert "librefranklin" not in log


def test_look_luna_leaves_libre_franklin_alone_when_it_comes_first_of_ten_thousand_installed_families(tmp_path):
    # Setup runs with pipefail: a font list longer than a pipe holds still counts once its match is found.
    def with_many_fonts(home):
        stubs = home / "stubs"
        stubs.mkdir(exist_ok=True)
        (stubs / "fc-list").write_text(
            "#!/bin/sh\necho 'Libre Franklin'\nsleep 0.2\n"
            "i=0; while [ $i -lt 10000 ]; do echo 'Another Family With A Long Name'; i=$((i+1)); done\n"
        )
        (stubs / "fc-list").chmod(0o755)

    log = widget_look_log(tmp_path, "--look=luna", qt_style_dirs=tmp_path / "no-styles", prepare=with_many_fonts)

    assert "librefranklin" not in log


def test_the_luna_fonts_warn_when_no_tahoma_is_installed(tmp_path):
    lines = run_bash_with_steps(
        tmp_path,
        'fc-match() { echo "DejaVuSansCondensed.ttf: \\"DejaVu Sans\\" \\"Condensed\\""; }; '
        'ui_status() { echo "$*"; }; warn_without_tahoma',
    )

    assert [line for line in lines if line.startswith("Tahoma is not installed")] != []


def test_the_luna_fonts_say_nothing_when_tahoma_resolves(tmp_path):
    lines = run_bash_with_steps(
        tmp_path,
        'fc-match() { echo "tahoma.ttf: \\"Tahoma\\" \\"Regular\\""; }; '
        'ui_status() { echo "$*"; }; warn_without_tahoma',
    )

    assert lines == []


def clippy_restart_log(home, pgrep_exit_code):
    """What a dry run of the Clippy restart would do, with pgrep answering as told."""
    pgrep = home / "stubs/pgrep"
    pgrep.parent.mkdir()
    pgrep.write_text(f"#!/bin/sh\nexit {pgrep_exit_code}\n")
    pgrep.chmod(0o755)
    return run_bash_with_steps(
        home, "PATH=$HOME/stubs:$PATH SETUP_DRY_RUN=1 SETUP_LOG=$HOME/log restart_clippy; cat $HOME/log 2>/dev/null"
    )


def test_a_running_clippy_is_restarted_so_it_takes_the_new_look(tmp_path):
    lines = clippy_restart_log(tmp_path, pgrep_exit_code=0)

    assert lines == [
        f"  would: pkill -f python3 {tmp_path}/.local/bin/chicago95-clippy",
        f"  would: setsid -f {tmp_path}/.local/bin/chicago95-clippy",
    ]


def test_clippy_is_left_alone_when_none_is_running(tmp_path):
    lines = clippy_restart_log(tmp_path, pgrep_exit_code=1)

    assert lines == []


def test_look_luna_imports_its_gtk_four_sheet_for_libadwaita_programs(tmp_path):
    log = widget_look_log(tmp_path, "--look=luna", qt_style_dirs=tmp_path / "no-styles")

    assert (
        f"would: import {tmp_path}/.themes/Chicago95Luna/gtk-4.0/gtk.css into {tmp_path}/.config/gtk-4.0/gtk.css" in log
    )


GTK4_IMPORT_MARKERS = (
    "/* >>> Chicago95 GTK4 BEGIN - managed by the Chicago95 installer, do not edit */",
    "/* <<< Chicago95 GTK4 END */",
)


def test_the_look_replaces_the_base_installers_gtk_four_import_with_its_own_theme(tmp_path):
    """libadwaita programs (GNOME Files among them) ignore gtk-theme-name: the user's gtk.css is all they read."""
    begin, end = GTK4_IMPORT_MARKERS
    css = tmp_path / ".config/gtk-4.0/gtk.css"
    css.parent.mkdir(parents=True)
    classic = "file:///x/.themes/Chicago95/gtk-4.0/gtk.css"
    css.write_text(f'@import "colors.css";\n{begin}\n@import url("{classic}");\n{end}\nmine {{}}\n')

    run_setup(tmp_path, "--components=look", "--look=luna")
    written = css.read_text()

    sheet = f"{tmp_path}/.themes/Chicago95Luna/gtk-4.0/gtk.css"

    assert (
        written.startswith(f'@import "colors.css";\n{begin}\n@import url("file://{sheet}");\n{end}\nmine {{}}\n'),
        written.count(begin),
        "Chicago95/gtk-4.0" in written,
    ) == (True, 1, False)


def test_the_look_writes_the_gtk_four_import_into_a_css_the_base_installer_never_touched(tmp_path):
    begin, end = GTK4_IMPORT_MARKERS
    run_setup(tmp_path, "--components=look", "--look=luna")
    sheet = f"{tmp_path}/.themes/Chicago95Luna/gtk-4.0/gtk.css"

    assert (
        (tmp_path / ".config/gtk-4.0/gtk.css")
        .read_text()
        .startswith(f'{begin}\n@import url("file://{sheet}");\n{end}\n')
    )


def test_look_luna_switches_gtk_font_to_tahoma_and_drops_the_pixel_font_rule(tmp_path):
    log = widget_look_log(tmp_path, "--look=luna", qt_style_dirs=tmp_path / "no-styles")

    assert (
        f'Gtk/FontName "Tahoma 8"| {tmp_path}/.config/xsettingsd/xsettingsd.conf' in log,
        f"would: rm -f {tmp_path}/.config/fontconfig/conf.d/60-chicago95-pixel-font.conf" in log,
        "--key font Tahoma,8,-1,5,50,0,0,0,0,0" in log,
    ) == (True,) * 3


def test_look_luna_switches_the_wayland_and_settings_ini_gtk_font_to_tahoma_8(tmp_path):
    log = widget_look_log(tmp_path, "--look=luna", qt_style_dirs=tmp_path / "no-styles")

    assert (
        "would: gsettings set org.gnome.desktop.interface font-name Tahoma 8\n" in log,
        f"--file {tmp_path}/.config/gtk-3.0/settings.ini --group Settings --key gtk-font-name Tahoma 8\n" in log,
        f"--file {tmp_path}/.config/gtk-4.0/settings.ini --group Settings --key gtk-font-name Tahoma 8\n" in log,
    ) == (True, True, True)


def test_look_luna_with_font_scope_desktop_leaves_the_gtk_font_and_pixel_rule_alone(tmp_path):
    log = widget_look_log(tmp_path, "--look=luna", "--font-scope=desktop", qt_style_dirs=tmp_path / "no-styles")

    assert ("Gtk/FontName" in log, "60-chicago95-pixel-font.conf" in log) == (False, False)


def test_look_1995_writes_no_luna_widget_lines(tmp_path):
    log = widget_look_log(tmp_path, "--look=1995", qt_style_dirs=tmp_path / "no-styles")

    assert (
        "would: kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle Windows\n" in log,
        "Kvantum" in log,
        "Fusion" in log,
        ".themes/Chicago95Luna" in log,
        "Tahoma" in log,
        "Net/ThemeName" in log,
        "Gtk/FontName" in log,
    ) == (True, False, False, False, False, False, False)


@pytest.mark.parametrize("previous_luna", (False, True), ids=("fresh-install", "after-luna"))
def test_look_1995_selects_the_classic_gtk_theme_font_and_pixel_rule(tmp_path, previous_luna):
    def prepare(home):
        if previous_luna:
            (home / ".themes/Chicago95Luna").mkdir(parents=True)
        else:
            (home / ".themes").mkdir()
        (home / ".themes/Chicago95").mkdir()
        (home / "stubs").mkdir()
        (home / "stubs/fc-list").write_text("#!/bin/sh\necho 'MS W98 UI'\n")
        (home / "stubs/fc-list").chmod(0o755)

    log = widget_look_log(tmp_path, "--look=1995", prepare=prepare)

    assert (
        (f"--file {tmp_path}/.config/gtk-3.0/settings.ini --group Settings --key gtk-theme-name Chicago95\n" in log)
        == previous_luna,
        ('Net/ThemeName "Chicago95"| ' in log) == previous_luna,
        'Gtk/FontName "MS W98 UI 9"| ' in log,
        f"would: cp {REPO}/config/fontconfig/60-chicago95-pixel-font.conf "
        f"{tmp_path}/.config/fontconfig/conf.d/60-chicago95-pixel-font.conf" in log,
        ("would: gsettings set org.gnome.desktop.interface gtk-theme Chicago95\n" in log) == previous_luna,
        "would: gsettings set org.gnome.desktop.interface font-name MS W98 UI 9\n" in log,
        f"--file {tmp_path}/.config/gtk-3.0/settings.ini --group Settings --key gtk-font-name MS W98 UI 9\n" in log,
        f"--file {tmp_path}/.config/gtk-4.0/settings.ini --group Settings --key gtk-font-name MS W98 UI 9\n" in log,
    ) == (True,) * 8


def test_classic_title_labels_take_the_caption_colour_without_restarting_the_gradient(tmp_path):
    lines = run_bash_with_steps(
        tmp_path,
        'SETUP_DECORATION=classic; write_gtk_titlebar_css "#000080,#1084D0" "#808080" "#C0C0C0"; '
        "cat ~/.config/gtk-3.0/gtk.css",
    )

    rules = [rule.split("{") for rule in "\n".join(lines).split("}") if "{" in rule]

    assert {
        ("background" in body, "color:" in body) for selectors, body in rules if selectors.strip().endswith(".title")
    } == {(False, True)}


@pytest.mark.parametrize(("dpi", "caption_folder"), ((96, ""), (120, "large")))
def test_luna_decoration_writes_the_vertical_title_gradient_into_the_gtk_css(tmp_path, dpi, caption_folder):
    lines = run_bash_with_steps(
        tmp_path,
        f'SETUP_DECORATION=luna; SETUP_DPI={dpi}; write_gtk_titlebar_css "#000080" "#808080" "#C0C0C0"; '
        "cat ~/.config/gtk-3.0/gtk.css",
    )
    css = "\n".join(lines)

    assert (
        f"linear-gradient(to bottom, #0058EE {'0.5px' if dpi == 96 else '0%'}" in css,
        f"border-radius: {8 if dpi == 96 else 6}px" in css,
        "Trebuchet MS" in css,
        "linear-gradient(to right, #000080" in css,
    ) == (True, True, True, False)
    assets = tmp_path / ".local/share/chicago95/gtk-luna-caption"
    restore = assets / caption_folder / "restore-active.svg"
    assert (
        restore.read_bytes() == (REPO / "luna/gtk/Chicago95Luna/caption" / caption_folder / restore.name).read_bytes()
    )
    for version in ("3.0", "4.0"):
        css = (tmp_path / f".config/gtk-{version}/gtk.css").read_text()
        shown = restore if dpi == 120 else restore.with_suffix(".png")
        assert f'url("{shown.as_uri()}")' in css
        size = {"4.0": "21.6px", "3.0": "23px"}[version] if dpi == 120 else "21px"
        assert f"background-size: {size} {size};" in css
        snapped_position = "background-position: calc(50% - 0.2px) calc(50% - 0.2px);"
        assert (snapped_position in css) == (dpi == 120 and version == "4.0")
        assert ("transform: translateY(0.2px);" in css) == (dpi == 120 and version == "4.0")
        doubled = restore.with_name("restore-active@2.svg")
        assert (doubled.as_uri() in css) == (dpi == 96 or version == "3.0")
    if dpi == 120:
        assert 'width="46" height="46" viewBox="0 0 28.75 28.75"' in doubled.read_text()
        close = (assets / caption_folder / "close-deactivated@2.svg").read_text()
        assert 'width="46" height="46" viewBox="0 0 28.75 28.75"' in close
    else:
        assert 'width="42" height="42" viewBox="0 0 21 21"' in doubled.read_text()


def test_classic_decoration_keeps_the_horizontal_title_gradient_in_the_gtk_css(tmp_path):
    lines = run_bash_with_steps(
        tmp_path,
        'SETUP_DECORATION=classic; write_gtk_titlebar_css "#000080,#1084D0" "#808080" "#C0C0C0"; '
        "cat ~/.config/gtk-3.0/gtk.css",
    )

    assert "linear-gradient(to right, #000080, #1084D0)" in "\n".join(lines) and "to bottom" not in "\n".join(lines)


def test_xsettingsd_luna_variant_differs_from_the_classic_file_only_in_theme_and_font():
    classic = (REPO / "config/xsettingsd/xsettingsd.conf").read_text().rstrip().splitlines()
    luna = (REPO / "config/xsettingsd/xsettingsd-luna.conf").read_text().rstrip().splitlines()
    changed = [(before, after) for before, after in zip(classic, luna, strict=True) if before != after]

    assert changed == [
        ('Net/ThemeName "Chicago95"', 'Net/ThemeName "Chicago95Luna"'),
        ('Gtk/FontName "MS W98 UI,  9"', 'Gtk/FontName "Tahoma 8"'),
    ]


def test_classic_tab_override_is_removed_when_switching_to_luna(tmp_path):
    source = tmp_path / ".themes/Chicago95/gtk-3.0/gtk-notebooks.css"
    source.parent.mkdir(parents=True)
    source.write_text('notebook tab { border-image: url("assets/notebook_top.png"); }')
    run_bash_with_steps(tmp_path, "import_gtk4_theme Chicago95; import_gtk4_theme Chicago95")
    css = tmp_path / ".config/gtk-4.0/gtk.css"
    assert css.read_text().count('@import url("chicago95-notebooks.css");') == 1
    assert css.read_text().count('@import url("chicago95-scrollbars.css");') == 1
    scrollbars = css.with_name("chicago95-scrollbars.css").read_text()
    assert (source.parent / "scrollbar/stepper-up.png").as_uri() in scrollbars
    override = css.with_name("chicago95-notebooks.css").read_text()
    assert (source.parent / "assets/notebook_top.png").as_uri() in override
    run_bash_with_steps(tmp_path, "import_gtk4_theme Chicago95Luna")
    assert "chicago95-notebooks.css" not in css.read_text()
    assert "chicago95-scrollbars.css" not in css.read_text()


def gtk3_theme_sheet(home, theme="Chicago95"):
    sheet = home / f".themes/{theme}/gtk-3.0/gtk.css"
    sheet.parent.mkdir(parents=True)
    sheet.write_text("/* stock theme */\n")
    return sheet


def test_progress_override_is_shared_and_leaves_gtk3_user_styles_at_user_priority(tmp_path):
    gtk3 = gtk3_theme_sheet(tmp_path)
    gtk3_user = tmp_path / ".config/gtk-3.0/gtk.css"
    gtk3_user.parent.mkdir(parents=True)
    personal = "/* personal GTK rules */\n"
    gtk3_user.write_text(
        personal + "/* Chicago95 progress BEGIN */\nentry { background: white; }\n/* Chicago95 progress END */\n"
    )
    run_bash_with_steps(tmp_path, "import_gtk_progress Chicago95; import_gtk_progress Chicago95")
    source = (REPO / "config/gtk-progress-classic.css").read_text()
    gtk4 = tmp_path / ".config/gtk-4.0/gtk.css"
    for css in (gtk3, gtk4):
        assert css.read_text().count("/* Chicago95 progress BEGIN */") == 1
        assert source in css.read_text()
        assert (REPO / "config/gtk-frames-classic.css").read_text() in css.read_text()
        assert "Shared native dropdown/spin-box geometry" in css.read_text()
        assert "Classic trackbars" in css.read_text()
    assert gtk3_user.read_text() == personal
    run_bash_with_steps(tmp_path, "import_gtk_progress Chicago95Luna")
    assert gtk3_user.read_text() == personal
    for classic_rules in (source, "Shared native dropdown/spin-box geometry", "Classic trackbars"):
        assert classic_rules not in gtk4.read_text()


def test_win98_thunar_menu_installs_its_grip_and_switches_with_the_look(tmp_path):
    sheet = gtk3_theme_sheet(tmp_path)
    apply = "import_gtk_progress Chicago95"
    run_bash_with_steps(tmp_path, f"SETUP_LOOK=1998; {apply}; {apply}")
    grip = sheet.with_name("win98-rebar.svg")
    assert grip.read_bytes() == (REPO / "config" / grip.name).read_bytes()
    assert sheet.read_text().count(f'url("{grip.name}")') == 1
    assert grip.name not in (tmp_path / ".config/gtk-4.0/gtk.css").read_text()
    run_bash_with_steps(tmp_path, f"SETUP_LOOK=1995; {apply}")
    assert grip.name not in sheet.read_text()
    assert (REPO / "config/gtk-thunar-win95.css").read_text() in sheet.read_text()


def test_a_custom_look_keeps_thunar_without_explorers_bands(tmp_path):
    sheet = gtk3_theme_sheet(tmp_path)
    run_bash_with_steps(tmp_path, "SETUP_LOOK=custom SETUP_DPI=96 import_gtk_progress Chicago95")
    assert "/* Chicago95 progress BEGIN */" in sheet.read_text()
    assert "Explorer bands at 96 DPI" not in sheet.read_text()


@pytest.mark.parametrize("dpi", (96, 120))
@pytest.mark.parametrize("look", ("1995", "1998", "2000", "2001"))
def test_thunar_bands_take_explorers_pixels_at_96_dpi_only(tmp_path, look, dpi):
    sheet = gtk3_theme_sheet(tmp_path)
    run_bash_with_steps(tmp_path, f"SETUP_LOOK={look} SETUP_DPI={dpi} import_gtk_progress Chicago95")
    bands = (REPO / f"config/gtk-thunar-{look}-96.css").read_text()
    assert sheet.read_text().count(bands) == (dpi == 96)


@pytest.mark.parametrize(("look", "style"), (("2000", "Chicago95"), ("2001", "Chicago95"), ("luna", "Chicago95Luna")))
def test_thunar_tahoma_menu_follows_the_style_and_dpi(tmp_path, look, style):
    sheet = gtk3_theme_sheet(tmp_path, style)
    apply = f"SETUP_LOOK={look} SETUP_DPI=120 import_gtk_progress {style}"
    run_bash_with_steps(tmp_path, f"{apply}; {apply}")
    config = tmp_path / ".config"
    rule = config / "fontconfig/conf.d/62-chicago95-thunar-tahoma.conf"
    assert rule.read_bytes() == (REPO / "config/fontconfig" / rule.name).read_bytes()
    marker = "Windows 2000 and XP use Tahoma for Explorer"
    assert sheet.read_text().count(marker) == 1
    assert marker not in (config / "gtk-4.0/gtk.css").read_text()
    bevel = "Explorer's 120 DPI menu has a one-device-pixel bevel"
    assert sheet.read_text().count(bevel) == int(look in ("2000", "2001"))
    assert ('url("win98-rebar.svg"), linear-gradient' in sheet.read_text()) == (look == "2000")
    run_bash_with_steps(tmp_path, f"SETUP_LOOK={look} SETUP_DPI=96 import_gtk_progress {style}")
    assert not rule.exists()
    assert marker not in sheet.read_text()
    assert bevel not in sheet.read_text()


def test_aero_progress_uses_native_144dpi_geometry_in_both_gtk_versions(tmp_path):
    gtk3 = gtk3_theme_sheet(tmp_path, "Chicago95Aero")
    run_bash_with_steps(tmp_path, "SETUP_DPI=144; import_gtk_progress Chicago95Aero; import_gtk_progress Chicago95Aero")
    sheets = [gtk3, tmp_path / ".config/gtk-4.0/gtk.css"]
    for sheet in sheets:
        css = sheet.read_text()
        assert css.count("/* Chicago95 progress BEGIN */") == 1
        assert "progressbar.horizontal trough, progressbar.horizontal progress { min-height: 16px; }" in css
        assert "#00d328 24%" in css
        assert "scrollbar-144dpi/arrow-left.svg" in css
        assert ("-GtkScrollbar-has-backward-stepper: true" in css) == (sheet == gtk3)
    assets = tmp_path / ".themes/Chicago95Aero/scrollbar-144dpi"
    assert len(list(assets.glob("*.svg"))) == 8
    run_bash_with_steps(tmp_path, "SETUP_DPI=96; import_gtk_progress Chicago95Aero")
    assert all("#00d328 24%" not in sheet.read_text() for sheet in sheets)
    assert all("scrollbar-144dpi" not in sheet.read_text() for sheet in sheets)


def test_luna_radio_uses_120dpi_assets_in_both_gtk_versions(tmp_path):
    gtk3 = gtk3_theme_sheet(tmp_path, "Chicago95Luna")
    run_bash_with_steps(tmp_path, "SETUP_DPI=120; import_gtk_progress Chicago95Luna; import_gtk_progress Chicago95Luna")
    art = (tmp_path / ".themes/Chicago95Luna/radio-120dpi/face-normal.svg").as_uri()
    assets = tmp_path / ".themes/Chicago95Luna/checkbox-120dpi"
    sheets = [gtk3, tmp_path / ".config/gtk-4.0/gtk.css"]
    for sheet, name in zip(sheets, ("on-normal@2.svg", "on-normal.svg"), strict=True):
        css = sheet.read_text()
        assert css.count("/* Chicago95 progress BEGIN */") == 1
        assert f'url("{art}")' in css
        assert f'url("{assets.as_uri()}/{name}")' in css
        progress = (tmp_path / ".themes/Chicago95Luna/progress-120dpi/chunk-horizontal.svg").as_uri()
        assert f'url("{progress}")' in css
        dense_progress = progress.replace(".svg", "@2.svg")
        assert (f'url("{dense_progress}")' in css) == (sheet == gtk3)
        scroll_assets = tmp_path / ".themes/Chicago95Luna/scrollbar-120dpi"
        scroll_name = "horizontal-back-normal@2.svg" if sheet == gtk3 else "horizontal-back-normal.svg"
        assert f'url("{scroll_assets.as_uri()}/{scroll_name}")' in css
        button_name = "pressed-tl@2.svg" if sheet == gtk3 else "pressed-tl-device.svg"
        button = (tmp_path / ".themes/Chicago95Luna/button-120dpi").as_uri() + "/" + button_name
        assert f'url("{button}")' in css
        assert ("repeating-linear-gradient(to right, transparent 0px, transparent 4.8px" in css) == (sheet != gtk3)
        assert ("entry.chicago95-read-only:not(:disabled), entry:disabled {" in css) == (sheet != gtk3)
        thumb = (tmp_path / ".themes/Chicago95Luna/slider-120dpi/horizontal-normal.svg").as_uri()
        assert (f'url("{thumb}")' in css) == (sheet != gtk3)
        stepper = (tmp_path / ".themes/Chicago95Luna/gtk-4.0/assets/spin-up.svg").as_uri()
        assert (f'box.chicago95-stacked-spin > box > button.up {{\n  background-image: url("{stepper}")' in css) == (
            sheet != gtk3
        )
        assert "background-size: 12.8px 12.8px" in css

    run_bash_with_steps(tmp_path, "SETUP_DPI=96; import_gtk_progress Chicago95Luna")
    assert all("radio-120dpi" not in sheet.read_text() for sheet in sheets)
    assert all("checkbox-120dpi" not in sheet.read_text() for sheet in sheets)
    assert all("progress-120dpi" not in sheet.read_text() for sheet in sheets)
    assert all("scrollbar-120dpi" not in sheet.read_text() for sheet in sheets)
    assert all("button-120dpi" not in sheet.read_text() for sheet in sheets)


@pytest.mark.parametrize(
    ("look", "theme", "dpi", "width"),
    (
        ("1998", "Chicago95", 120, "1"),
        ("luna", "Chicago95Luna", 120, "0.8"),
        ("aero", "Chicago95Aero", 144, "0.5"),
    ),
)
def test_gtk3_etched_separator_geometry_follows_installed_dpi(tmp_path, look, theme, dpi, width):
    sheet = gtk3_theme_sheet(tmp_path, theme)
    gtk4 = tmp_path / ".config/gtk-4.0/gtk.css"
    selector = ":not(menu):not(popover):not(paned) > separator.horizontal"
    apply = f"SETUP_LOOK={look} SETUP_DPI={dpi} import_gtk_progress {theme}"
    run_bash_with_steps(tmp_path, f"{apply}; {apply}")
    assert sheet.read_text().count(selector) == 1
    assert f"white {width}px" in sheet.read_text()
    assert gtk4.read_text().count(selector) == 1
    cap = 1 if theme == "Chicago95Aero" else 96 / dpi
    assert f"background-size: {cap:.6g}px 100%" in gtk4.read_text()
    if theme == "Chicago95Aero":
        assert "transform: scaleY(1.333333)" in gtk4.read_text()

    run_bash_with_steps(tmp_path, f"SETUP_LOOK={look} SETUP_DPI=96 import_gtk_progress {theme}")
    if theme != "Chicago95":
        # The 96 DPI sheets have a separator rule of their own.
        assert f"white {width}px" not in sheet.read_text()
        assert "transform: scaleY(1.333333)" not in gtk4.read_text()
        return
    assert selector not in sheet.read_text()
    assert selector not in gtk4.read_text()


def test_xp_classic_uses_xp_boot_and_icons_with_classic_logon(tmp_path):
    assert run_bash_with_steps(
        tmp_path, 'apply_look 2001; echo "$SETUP_BOOT_STYLE $SETUP_LOGIN_STYLE $SETUP_ICONS"'
    ) == ["luna 2000 windowsxp"]


def test_xp_classic_installs_the_black_sign_in_backdrop(tmp_path):
    theme_conf = run_bash_with_steps(tmp_path, "apply_look 2001; sddm_theme_conf")
    assert "desktopColor=#000000" in theme_conf


@pytest.mark.parametrize("look", ["1995", "1998", "2000"])
def test_only_xp_classic_dresses_its_sign_in_dialog_in_luna(tmp_path, look):
    assert "dialogDress=\n" in "\n".join(run_bash_with_steps(tmp_path, f"apply_look {look}; sddm_theme_conf")) + "\n"


def test_xp_classic_dresses_its_sign_in_dialog_in_luna(tmp_path):
    assert "dialogDress=luna" in run_bash_with_steps(tmp_path, "apply_look 2001; sddm_theme_conf")


GREETER_FONT_LINES = "sddm_theme_conf | grep -E '^loginFont(Bold)?='"


def import_tahoma(home, edition, faces=("tahoma.ttf", "tahomabd.ttf")):
    folder = home / ".local/share/fonts/Chicago95" / edition
    folder.mkdir(parents=True)
    for face in faces:
        (folder / face).write_bytes(b"")
    return folder


def test_2000_sign_in_without_an_imported_tahoma_names_no_greeter_font(tmp_path):
    assert run_bash_with_steps(tmp_path, f"apply_look 2000; {GREETER_FONT_LINES}") == ["loginFont=", "loginFontBold="]


def test_2000_sign_in_with_only_the_regular_tahoma_names_no_greeter_font(tmp_path):
    import_tahoma(tmp_path, "Windows2000", faces=("tahoma.ttf",))
    assert run_bash_with_steps(tmp_path, f"apply_look 2000; {GREETER_FONT_LINES}") == ["loginFont=", "loginFontBold="]


def test_2000_sign_in_with_a_font_picked_by_the_user_names_no_greeter_font(tmp_path):
    import_tahoma(tmp_path, "Windows2000")
    assert run_bash_with_steps(tmp_path, f"apply_look 2000; OPT_FONT=Arial; {GREETER_FONT_LINES}") == [
        "loginFont=",
        "loginFontBold=",
    ]


@pytest.mark.parametrize(("look", "edition"), [("2000", "Windows2000"), ("2001", "WindowsXP")])
def test_2000_sign_in_names_both_faces_of_the_imported_tahoma_as_greeter_fonts(tmp_path, look, edition):
    import_tahoma(tmp_path, edition)
    assert run_bash_with_steps(tmp_path, f"apply_look {look}; {GREETER_FONT_LINES}") == [
        "loginFont=tahoma.ttf",
        "loginFontBold=tahomabd.ttf",
    ]


def test_2000_sign_in_copies_both_faces_of_the_imported_tahoma_beside_the_greeter(tmp_path):
    folder = import_tahoma(tmp_path, "Windows2000")
    assert run_bash_with_steps(tmp_path, "apply_look 2000; native_sddm_fonts") == [
        f"{folder}/tahoma.ttf",
        f"{folder}/tahomabd.ttf",
    ]


@pytest.mark.parametrize(
    ("look", "edition", "extra"),
    [
        ("2000", "Windows2000", ["Tahoma-96-Regular.ttf"]),
        ("2001", "WindowsXP", ["Tahoma-96-Regular.ttf", "Caption-96-Bold.ttf", "Caption-Shadow-96-Bold.ttf"]),
    ],
)
def test_nt_sign_in_takes_the_fonts_setup_drew_for_its_field_and_caption_along(tmp_path, look, edition, extra):
    folder = import_tahoma(tmp_path, edition, faces=("tahoma.ttf", "tahomabd.ttf", *extra))
    shown = run_bash_with_steps(
        tmp_path, f"apply_look {look}; native_sddm_fonts; sddm_theme_conf | grep ^loginFontField="
    )
    assert shown == [
        *(f"{folder}/{face}" for face in ("tahoma.ttf", "tahomabd.ttf", *extra)),
        "loginFontField=Tahoma-96-Regular.ttf",
    ]


def test_2000_sign_in_without_a_drawn_field_font_names_none(tmp_path):
    import_tahoma(tmp_path, "Windows2000")
    assert run_bash_with_steps(tmp_path, "apply_look 2000; sddm_theme_conf | grep ^loginFontField=") == [
        "loginFontField="
    ]


def test_98_sign_in_names_the_imported_ms_sans_serif_and_no_bold_greeter_font(tmp_path):
    folder = tmp_path / ".local/share/fonts/Chicago95/Windows98"
    folder.mkdir(parents=True)
    (folder / "MS-Sans-Serif-96-Regular.ttf").write_bytes(b"")
    assert run_bash_with_steps(tmp_path, f"apply_look 1998; {GREETER_FONT_LINES}") == [
        "loginFont=MS-Sans-Serif-96-Regular.ttf",
        "loginFontBold=",
    ]


@pytest.mark.parametrize("folder", ["aero-indicators", "aero-originals"])
def test_tools_install_the_windows_7_bitmaps_beside_their_modules(tmp_path, folder):
    log = dry_run_log(tmp_path, "--components=controlpanel", "--look=aero")
    installed = tmp_path / ".local/lib/chicago95" / folder
    assert f"would: cp -r {REPO}/lib/{folder} {installed}.new" in log


def test_tools_install_the_windows_xp_bitmaps_beside_their_modules(tmp_path):
    log = dry_run_log(tmp_path, "--components=controlpanel", "--look=luna")
    installed = tmp_path / ".local/lib/chicago95/luna-originals"
    assert f"would: cp -r {REPO}/luna/lib/luna-originals {installed}.new" in log


def test_se98_taskbar_frames_keep_large_icon_sizes_on_reinstall(tmp_path):
    theme = tmp_path / ".local/share/icons/SE98"
    large = theme / "apps/48/internet-mail.png"
    large.parent.mkdir(parents=True)
    large.write_bytes(b"upstream artwork")
    index = theme / "index.theme"
    index.write_text("[Icon Theme]\nDirectories=apps/48\n\n[apps/48]\nSize=48\n")
    run_bash_with_steps(
        tmp_path, "SETUP_LOG=/dev/null; ui_progress() { :; }; install_se98_taskbar_icons && install_se98_taskbar_icons"
    )
    assert index.read_text().count("[taskbar/16]") == index.read_text().count("[taskbar/20]") == 1
    assert "Directories=taskbar/16,taskbar/20,apps/48" in index.read_text()
    assert (large.parent / "mail-client.png").read_bytes() == large.read_bytes()
    assert (theme / "taskbar/16/internet-mail.png").samefile(theme / "taskbar/16/mail-client.png")


def test_taskbar_frames_leave_linked_xp_icon_checkout_intact(tmp_path):
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    original_index = "[Icon Theme]\nDirectories=apps/48\n"
    (checkout / "index.theme").write_text(original_index)
    source = tmp_path / "src/Windows-XP"
    source.parent.mkdir()
    source.symlink_to(checkout)
    theme = tmp_path / ".local/share/icons/Windows-XP"
    theme.parent.mkdir(parents=True)
    theme.symlink_to(checkout)

    run_bash_with_steps(
        tmp_path,
        """
        SETUP_LOG=/dev/null
        KEEP_INSTALLED=1
        ui_progress() { :; }
        install_icon_pack windowsxp && install_taskbar_icon_frames Windows-XP winxp-classic
    """,
    )
    assert not theme.is_symlink()
    assert (theme / "taskbar/20/accessories-text-editor.png").is_file()
    assert (checkout / "index.theme").read_text() == original_index
    assert not (checkout / "taskbar").exists()


def test_nested_setup_keeps_mutable_icon_themes_inside_its_test_home(tmp_path, monkeypatch):
    from plasma_session import link_user_assets

    user = tmp_path / "user"
    test_home = tmp_path / "test-home"
    monkeypatch.setenv("HOME", str(user))
    icons = (
        "Chicago95-Toolbar",
        "Windows-7",
        "Windows-7-SVG",
        "Windows-XP",
        "Windows-XP-Originals",
    )
    for theme in icons:
        index = user / ".local/share/icons" / theme / "index.theme"
        index.parent.mkdir(parents=True)
        index.write_text("installed by the user")
    checkout = Path("src/ClassicOS-2000-Icons")
    (user / checkout).mkdir(parents=True)
    link_user_assets(test_home)
    for theme in icons:
        relative = Path(".local/share/icons") / theme / "index.theme"
        (test_home / relative).write_text("changed by Setup")
        assert (user / relative).read_text() == "installed by the user"
    (test_home / checkout / "build").mkdir()
    assert not (user / checkout / "build").exists()


def test_windows_98_boot_has_its_own_artwork_and_retains_password_prompts(tmp_path):
    import importlib.util

    from PIL import Image, ImageChops, ImageStat

    spec = importlib.util.spec_from_file_location("boot98", REPO / "setup/make_9x_boot.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    source = tmp_path / "source"
    source.mkdir()
    (source / "Chicago95.plymouth").write_text(
        "ImageDir=/usr/share/plymouth/themes/Chicago95\n"
        "ScriptFile=/usr/share/plymouth/themes/Chicago95/Chicago95.script\n"
    )
    (source / "Chicago95.script").write_text("Plymouth.SetDisplayPasswordFunction(password_prompt);\n")
    art = REPO / "splash/chicago95.splashscreen/contents/splash/images/windows98.png"
    module.build(source, art, tmp_path / "built")
    target = tmp_path / "built"
    assert "Chicago95-98/Chicago95-98.script" in (target / "Chicago95-98.plymouth").read_text()
    assert "SetDisplayPasswordFunction" in (target / "Chicago95-98.script").read_text()
    for frame in target.glob("win95_boot_*.png"):
        assert Image.open(frame).crop((0, 0, 640, 472)).tobytes() == Image.open(art).crop((0, 0, 640, 472)).tobytes()
    assert len(list(target.glob("win95_boot_*.png"))) == 20

    import numpy as np

    captures = REPO.parent / "tests/references"
    native_strip = Image.open(captures / "win98-se-boot-strips.png").convert("RGB")
    offsets = np.loadtxt(captures / "win98-se-boot-strips.txt", usecols=1, dtype=int)
    assert native_strip.size == (640, 7 * len(offsets))
    # The first observed native strip corresponds to phase 17 of the Plymouth image.
    for index, offset in enumerate(offsets):
        native = native_strip.crop((0, 7 * index, 640, 7 * (index + 1))).resize((640, 8), Image.Resampling.NEAREST)
        with Image.open(target / f"win95_boot_{(17 + offset) % 20}.png") as frame:
            rendered = frame.crop((0, 472, 640, 480))
        assert np.abs(np.asarray(rendered, dtype=int) - np.asarray(native, dtype=int)).mean() < 3

    # Compare the composition with the historical previews and the caption at display size.
    with Image.open(target / "win95_shutdown-01.png") as frame:
        rendered = frame.convert("RGB")
        preview = frame.resize((160, 120), Image.Resampling.BOX)
    with Image.open(REPO.parent / "tests/references/win98-se-shutdown-vm.png") as captured:
        assert max(ImageStat.Stat(ImageChops.difference(preview, captured)).mean) < 4
    with Image.open(REPO.parent / "tests/references/win98-se-shutdown-preview.png") as native:
        assert max(ImageStat.Stat(ImageChops.difference(preview, native)).mean) < 3

    with Image.open(captures / "themes/win98/shutdown/transition-wait.png") as native:
        expected = native.convert("RGB").resize(rendered.size, Image.Resampling.NEAREST)
    bounds = (180, 432, 500, 476)

    def caption_box(image):
        return image.crop(bounds).getchannel("R").point(lambda value: 255 if value < 120 else 0).getbbox()

    assert max(abs(a - b) for a, b in zip(caption_box(rendered), caption_box(expected), strict=True)) <= 1
    delta = np.abs(np.asarray(rendered, dtype=int) - np.asarray(expected, dtype=int))
    assert delta.mean() < 0.30


def test_windows_95_plymouth_exports_all_twenty_palette_phases(tmp_path):
    from PIL import Image

    source = tmp_path / "source"
    source.mkdir()
    script = source / "Chicago95.script"
    script.write_text("Plymouth.SetRefreshRate(10);\nPlymouth.SetDisplayPasswordFunction(password_prompt);\n")
    art = REPO / "splash/chicago95.splashscreen/contents/splash/images"
    target = tmp_path / "plymouth"
    subprocess.run(
        [
            sys.executable,
            str(REPO / "setup/make_9x_boot.py"),
            str(source),
            str(art / "windows95-boot.gif"),
            str(target),
            "--look",
            "95",
        ],
        check=True,
        timeout=30,
    )
    with Image.open(art / "background.png") as indexed:
        palette = indexed.getpalette()
        for phase in range(20):
            start = phase * 3
            cycling = palette[236 * 3 :]
            expected = indexed.copy()
            expected.putpalette(palette[: 236 * 3] + cycling[start:] + cycling[:start])
            with Image.open(target / f"win95_boot_{phase}.png") as frame:
                assert frame.convert("RGB").tobytes() == expected.convert("RGB").tobytes()
    assert "Plymouth.SetRefreshRate(18)" in (target / script.name).read_text()
    assert "SetDisplayPasswordFunction" in (target / script.name).read_text()


def user_picture_in(home, **environment):
    return chicago95appliers.user_picture(Setup({}, repo=REPO, home=home, environment=environment))


def test_the_users_picture_is_their_face_file_when_they_have_one(tmp_path):
    (tmp_path / ".face").touch()

    assert user_picture_in(tmp_path, USER="ada") == str(tmp_path / ".face")


def test_the_users_picture_falls_back_to_their_accounts_service_icon(tmp_path):
    (tmp_path / "icons").mkdir()
    (tmp_path / "icons/ada").touch()

    assert user_picture_in(tmp_path, USER="ada", ACCOUNTS_ICONS=f"{tmp_path}/icons") == str(tmp_path / "icons/ada")


def test_the_loading_screen_settings_carry_the_login_style_desktop_colour_and_user(tmp_path):
    script = (
        "ensure_waving_flag() { :; }; put_company_logo() { :; }; mkdir -p ~/splash; touch ~/.face; export USER=ada; "
        "apply_look luna; write_splash_settings ~/splash >/dev/null; "
        "grep -E '^var (logonStyle|desktopColor|userName|userPicture) ' ~/splash/settings.js"
    )
    assert run_bash_with_steps(tmp_path, script) == [
        'var logonStyle = "luna"',
        'var desktopColor = "#004E98"',
        'var userName = "ada"',
        f'var userPicture = "{tmp_path}/.face"',
    ]


@pytest.mark.parametrize(("look", "dress"), [("2000", ""), ("luna", ""), ("2001", "luna")])
def test_the_loading_screen_settings_name_the_dialog_dress_of_the_look(tmp_path, look, dress):
    script = (
        "ensure_waving_flag() { :; }; put_company_logo() { :; }; mkdir -p ~/splash; "
        f"apply_look {look}; write_splash_settings ~/splash >/dev/null; "
        "grep -E '^var dialogDress ' ~/splash/settings.js"
    )
    assert run_bash_with_steps(tmp_path, script) == [f'var dialogDress = "{dress}"']


def test_dry_run_of_the_2000_loading_screen_draws_no_luna_frame(tmp_path):
    log = component_dry_run_log(tmp_path, "--look=2000", "--components=splash")

    assert "--luna-dialog-frame" not in log


@pytest.mark.parametrize(
    "installed",
    [
        "sddm/Chicago95Plasma/LunaDressFrame.qml -> {splash}/luna/splash/LunaDressFrame.qml",
        "luna/splash/LunaStartupStatus.qml -> {splash}/luna/splash/LunaStartupStatus.qml",
        "chicago95-shutdown --luna-dialog-frame {splash}/luna/splash/luna-dialog-frame.png",
    ],
)
def test_dry_run_of_the_2001_loading_screen_installs_the_luna_dress_of_its_status_dialog(tmp_path, installed):
    log = component_dry_run_log(tmp_path, "--look=2001", "--components=splash")
    splash = f"{tmp_path}/.local/share/plasma/look-and-feel/chicago95.splashscreen/contents/splash"

    assert installed.format(splash=splash) in log


def test_aero_writes_the_windows_wordmark_to_the_greeter_and_lock_screen(tmp_path):
    lines = run_bash_with_steps(
        tmp_path,
        "apply_look aero; mkdir -p ~/lock; "
        "sddm_theme_conf | grep -E '^(brandText|brandLogo|edition)='; "
        "write_lockscreen_settings ~/lock >/dev/null; grep '^var brand' ~/lock/settings.js; "
        "login_logo; echo",
    )
    assert lines == [
        "brandText=Windows 7",
        "brandLogo=brand-logo.svg",
        "edition=Professional",
        'var brandText = "Windows 7";',
        'var brandEdition = "Professional";',
        'var brandLogo = "classic/brand-logo.svg";',
        str(REPO / "sddm/Chicago95Plasma/AeroBrandFlag.svg"),
    ]


def test_stock_xp_boot_settings_keep_the_empty_brand_and_use_sp3_defaults(tmp_path):
    script = (
        "ensure_waving_flag() { :; }; put_company_logo() { :; }; mkdir -p ~/splash; "
        "SETUP_BOOT_STYLE=luna; SETUP_BANNER_TEXT=''; unset SETUP_EDITION SETUP_LOADING_FOOTER; "
        "write_splash_settings ~/splash >/dev/null; "
        "sed -n -E '/^var (brandText|edition|footer) /p' ~/splash/settings.js"
    )
    assert run_bash_with_steps(tmp_path, script) == [
        'var brandText = ""',
        'var edition = ""',
        r'var footer = "Copyright \u00a9 Microsoft Corporation"',
    ]


def test_dry_run_of_an_xp_welcome_login_copies_the_welcome_screen_into_the_loading_screen(tmp_path):
    run_setup(tmp_path, "--dry-run", "--login-style=luna", "--boot-style=classic", "--components=splash")
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()
    assert "contents/splash/luna/sddm" in log


@pytest.mark.parametrize("look", ["1995", "1998", "2000", "2001", "luna"])
def test_shutdown_dialogs_are_above_windows_and_hidden_from_taskbar_on_wayland(tmp_path, look):
    run_setup(tmp_path, "--components=startmenu", f"--look={look}", "--screen=1920x1080@1")
    rules = (tmp_path / ".config/kwinrulesrc").read_text()
    rule = rules.split("[chicago95-shutdown]")[1].split("\n[")[0]
    assert "wmclass=chicago95-shutdown\n" in rule
    assert "above=true\n" in rule
    assert "aboverule=3\n" in rule
    assert "skiptaskbar=true\n" in rule
    assert "skiptaskbarrule=3\n" in rule


def test_startmenu_install_enables_and_loads_shutdown_effect(tmp_path):
    result = run_setup(tmp_path, "--components=startmenu", "--look=luna", "--screen=1920x1080@1")
    assert result.returncode == 0
    effect = tmp_path / ".local/share/kwin/effects/chicago95shutdown/contents/code/main.js"
    assert "Log Off Windows" in effect.read_text()
    dry_home = tmp_path / "dry-run"
    dry_home.mkdir()
    result = run_setup(dry_home, "--dry-run", "--components=startmenu", "--look=luna")
    assert result.returncode == 0
    log = next(dry_home.glob("chicago95-setup-*.log")).read_text()
    assert "--key chicago95shutdownEnabled true" in log
    assert "org.kde.kwin.Effects.loadEffect chicago95shutdown" in log


def fake_distribution(tmp_path):
    """An os-release naming Testix Linux 7 and a data dir with its logo icon; the env that points Setup at them."""
    from PIL import Image

    (tmp_path / "os-release").write_text(
        'NAME="Testix Linux"\nVERSION_ID=7\nVARIANT="Studio Edition"\nPRETTY_NAME="Testix Linux 7"\nLOGO=testix-logo\n'
    )
    icon = tmp_path / "share/icons/hicolor/48x48/apps/testix-logo.png"
    icon.parent.mkdir(parents=True)
    Image.new("RGBA", (48, 48), "#3c6eb4").save(icon)
    return {"SETUP_OS_RELEASE": str(tmp_path / "os-release"), "SETUP_DATA_DIRS": str(tmp_path / "share")}


def test_branding_as_the_distribution_names_the_start_menu_after_it(tmp_path):
    log = dry_run_log(tmp_path, "--components=startmenu", "--branding=distro", environment=fake_distribution(tmp_path))
    assert "Start menu banner: Testix Linux 7" in log


def test_branding_as_the_distribution_replaces_the_xp_looks_windows_name(tmp_path):
    log = dry_run_log(
        tmp_path, "--components=startmenu", "--look=2001", "--branding=distro", environment=fake_distribution(tmp_path)
    )
    assert "Start menu banner: Testix Linux 7" in log


def test_a_banner_text_flag_wins_over_the_distributions_name(tmp_path):
    log = dry_run_log(
        tmp_path,
        "--components=startmenu",
        "--branding=distro",
        "--banner-text=Mine",
        environment=fake_distribution(tmp_path),
    )
    assert "Start menu banner: Mine" in log


def test_branding_as_windows_keeps_the_looks_names(tmp_path):
    log = dry_run_log(
        tmp_path, "--components=startmenu", "--look=2001", "--branding=windows", environment=fake_distribution(tmp_path)
    )
    assert "Start menu banner: Windows XP Professional" in log


def test_without_the_flag_setup_brands_it_as_the_detected_distribution(tmp_path):
    log = dry_run_log(tmp_path, "--components=startmenu", environment=fake_distribution(tmp_path))
    assert "Start menu banner: Testix Linux 7" in log


def test_without_a_detected_distribution_setup_keeps_the_windows_names(tmp_path):
    log = dry_run_log(tmp_path, "--components=startmenu", "--look=2001")
    assert "Start menu banner: Windows XP Professional" in log


def test_the_branding_choice_is_saved(tmp_path):
    run_bash_with_steps(tmp_path, "SETUP_BRANDING=distro; save_settings")
    assert "BRANDING=distro" in (tmp_path / ".config/chicago95/setup.conf").read_text().splitlines()


def test_the_distributions_branding_fills_only_known_settings(tmp_path):
    script = (
        "distro_branding_lines() { printf 'EDITION\\tStudio\\nPATH\\t/evil\\n'; }; "
        'apply_distro_branding; echo "$SETUP_EDITION|$PATH"'
    )
    assert run_bash_with_steps(tmp_path, script) == ["Studio|/usr/bin:/bin"]


def test_the_distributions_logo_goes_on_the_start_button(tmp_path):
    environment = fake_distribution(tmp_path)
    script = (
        f"SETUP_OS_RELEASE={environment['SETUP_OS_RELEASE']}; SETUP_DATA_DIRS={environment['SETUP_DATA_DIRS']}; "
        'apply_distro_branding; echo "$SETUP_START_LOGO"'
    )
    assert run_bash_with_steps(tmp_path, script) == [str(tmp_path / "share/icons/hicolor/48x48/apps/testix-logo.png")]


def test_luna_install_includes_the_flow_test_without_needing_source_checkout(tmp_path):
    result = run_setup(tmp_path, "--components=startmenu", "--look=luna", "--screen=1920x1080@1")
    assert result.returncode == 0
    assert (tmp_path / ".local/lib/chicago95/login_flow.py").is_file()
    root = tmp_path / ".local/share/chicago95/luna"
    for relative in (
        "splash/LunaFlow.qml",
        "splash/LunaSplash.qml",
        "splash/LunaStatus.qml",
        "sddm/LunaLogin.qml",
        "sddm/ActiveSessions.qml",
    ):
        assert (root / relative).is_file()


def test_2000_splash_install_renders_a_banner_for_live_session_status(tmp_path):
    run_setup(tmp_path, "--dry-run", "--login-style=2000", "--components=splash")
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()
    assert "--status-banner" in log
    assert "contents/splash/brand-banner.png" in log


@pytest.mark.parametrize("previous", ["luna", "2000", "2001", "1998"])
@pytest.mark.parametrize("look", ["1995", "1998"])
def test_selecting_9x_resets_stale_boot_and_login_styles(tmp_path, previous, look):
    result = run_bash_with_steps(
        tmp_path,
        f'apply_look {previous}; apply_look {look}; echo "$SETUP_BOOT_STYLE $SETUP_LOGIN_STYLE"; '
        'echo "$SETUP_SPLASH_IMAGE"',
    )
    assert result[0] == "classic classic"
    assert result[1] == (
        "classic"
        if look == "1995"
        else str(REPO / "splash/chicago95.splashscreen/contents/splash/images/windows98.png")
    )


def lib_imports_of_the_tools():
    """(tool, module) for each top-level import of one of lib/'s modules in bin/: Setup must install them all."""
    modules = {path.stem for path in (REPO / "lib").glob("*.py")}
    pairs = set()
    for tool in sorted((REPO / "bin").glob("chicago95-*")):
        for match in re.finditer(r"^(?:import|from) (\w+)", tool.read_text(errors="replace"), re.MULTILINE):
            if match.group(1) in modules:
                pairs.add((tool.name, match.group(1)))
    return sorted(pairs)


@pytest.fixture(scope="module")
def control_panel_dry_run(tmp_path_factory):
    return dry_run_log(tmp_path_factory.mktemp("tools"), "--components=controlpanel")


@pytest.mark.parametrize("tool, module", lib_imports_of_the_tools())
def test_setup_installs_every_lib_module_a_tool_imports(control_panel_dry_run, tool, module):
    assert f"lib/{module}.py ->" in control_panel_dry_run


def test_a_9x_install_gives_the_control_panel_the_xp_modules_its_previews_load(tmp_path):
    """Its Log On, Booting Screen and Distro Setup previews draw XP's screens whatever the look."""
    run_setup(tmp_path, "--components=controlpanel", "--look=1995")
    assert (tmp_path / ".local/lib/chicago95/chicago95lunapreviews.py").is_file()


@pytest.mark.parametrize(("scale", "unsmoothed_bands"), [("1", 2), ("2", 2), ("1.5", 0), ("1.25", 0)])
def test_the_pixel_font_rule_keeps_its_unsmoothed_bands_only_on_whole_pixel_scales(tmp_path, scale, unsmoothed_bands):
    from xml.etree import ElementTree

    run_bash_with_steps(
        tmp_path,
        f"SETUP_DRY_RUN=0; MANIFEST={tmp_path}/manifest; STATE_DIR={tmp_path}; SETUP_SCALE={scale}; "
        "install_pixel_font_rule",
    )
    rule = ElementTree.parse(tmp_path / ".config/fontconfig/conf.d/60-chicago95-pixel-font.conf")
    ui_font_bands = [
        match
        for match in rule.iter("match")
        if match.findtext("test[@name='family']/string") == "MS W98 UI"
        and match.findtext("edit[@name='antialias']/bool") == "false"
    ]

    assert len(ui_font_bands) == unsmoothed_bands


WINE_INF_TIME = 1792368000


def make_wine_prefix(path, update_timestamp=WINE_INF_TIME):
    """A prefix as Wine leaves it, last updated by the Wine whose wine.inf dates from update_timestamp (which Wine
    writes with a Windows line end)."""
    (path / "drive_c").mkdir(parents=True)
    (path / "system.reg").write_text("WINE REGISTRY Version 2\n")
    (path / ".update-timestamp").write_bytes(f"{update_timestamp}\r\n".encode())
    return path


def install_stub_wine_inf(home):
    """The stub wine's own wine.inf, where Wine keeps it next to its binary (bin/../share/wine)."""
    inf = home / "share/wine/wine.inf"
    inf.parent.mkdir(parents=True)
    inf.write_text("")
    os.utime(inf, (WINE_INF_TIME, WINE_INF_TIME))


def scaled_x11_home(tmp_path):
    make_wine_prefix(tmp_path / ".wine")
    install_stub_wine_inf(tmp_path)
    (tmp_path / "stubs").mkdir()
    (tmp_path / "stubs/wine").write_text('#!/bin/sh\necho "${WINEPREFIX#$HOME/} $*" >> "$HOME/wine.log"\n')
    (tmp_path / "stubs/wine").chmod(0o755)
    run_bash_with_steps(
        tmp_path,
        f'PATH="$HOME/stubs:$PATH"; SETUP_DRY_RUN=0; MANIFEST={tmp_path}/manifest; STATE_DIR={tmp_path}; '
        "SETUP_SCALE=1.5; SETUP_DPI=144; scale_x11_programs",
    )
    return tmp_path


def test_wine_draws_at_the_screens_dpi_on_a_scaled_screen(tmp_path):
    log = (scaled_x11_home(tmp_path) / "wine.log").read_text()

    assert log == (
        ".wine reg add HKCC\\Software\\Fonts /v LogPixels /t REG_DWORD /d 144 /f\n"
        ".wine reg add HKCU\\Control Panel\\Desktop /v LogPixels /t REG_DWORD /d 144 /f\n"
    )


def test_wine_draws_at_the_screens_dpi_in_every_prefix_in_the_home(tmp_path):
    make_wine_prefix(tmp_path / "Games/worms")
    make_wine_prefix(tmp_path / ".wine-other")
    (tmp_path / "Games/not-a-prefix").mkdir(parents=True)
    log = (scaled_x11_home(tmp_path) / "wine.log").read_text()
    assert {line.split(" ")[0] for line in log.splitlines()} == {".wine", ".wine-other", "Games/worms"}


def test_wine_leaves_alone_a_prefix_another_wine_version_made(tmp_path):
    make_wine_prefix(tmp_path / "Games/lutris-game", update_timestamp=1707016173)
    log = (scaled_x11_home(tmp_path) / "wine.log").read_text()
    assert "Games/lutris-game" not in log


def test_wine_scales_a_prefix_whose_updates_are_turned_off(tmp_path):
    make_wine_prefix(tmp_path / "Games/pinned", update_timestamp="disable")
    log = (scaled_x11_home(tmp_path) / "wine.log").read_text()
    assert "Games/pinned reg add" in log


def stub_commands(home, monkeypatch, **scripts):
    """Shell scripts found first on the PATH, under the names Setup runs."""
    (home / "stubs").mkdir(exist_ok=True)
    for name, script in scripts.items():
        (home / "stubs" / name).write_text(f"#!/bin/sh\n{script}\n")
        (home / "stubs" / name).chmod(0o755)
    monkeypatch.setenv("PATH", f"{home}/stubs", prepend=os.pathsep)
    monkeypatch.setenv("HOME", str(home))


def wine_prefixes_in(home, monkeypatch):
    stub_commands(home, monkeypatch)
    return chicago95appliers.wine_prefixes(Setup({}, repo=REPO, home=home, environment={}))


def test_setup_carries_on_when_the_last_wine_prefix_found_is_another_wines(tmp_path, monkeypatch):
    make_wine_prefix(tmp_path / ".wine")
    make_wine_prefix(tmp_path / "zz-lutris-game", update_timestamp=1707016173)
    install_stub_wine_inf(tmp_path)
    (tmp_path / "stubs").mkdir()
    (tmp_path / "stubs/wine").write_text("#!/bin/sh\n")
    (tmp_path / "stubs/wine").chmod(0o755)
    found = wine_prefixes_in(tmp_path, monkeypatch)
    assert found == [tmp_path / ".wine"]


def test_setup_carries_on_when_a_folder_in_the_home_cannot_be_read(tmp_path, monkeypatch):
    make_wine_prefix(tmp_path / ".wine")
    install_stub_wine_inf(tmp_path)
    (tmp_path / "stubs").mkdir()
    (tmp_path / "stubs/wine").write_text("#!/bin/sh\n")
    (tmp_path / "stubs/wine").chmod(0o755)
    (tmp_path / "private").mkdir(mode=0o000)
    found = wine_prefixes_in(tmp_path, monkeypatch)
    (tmp_path / "private").chmod(0o755)
    assert found == [tmp_path / ".wine"]


def home_with_stub_wine(tmp_path, script, wine_inf=True):
    make_wine_prefix(tmp_path / ".wine")
    if wine_inf:
        install_stub_wine_inf(tmp_path)
    (tmp_path / "stubs").mkdir()
    for name, body in (("wine", script), ("systemctl", "#!/bin/sh\n")):
        (tmp_path / "stubs" / name).write_text(body)
        (tmp_path / "stubs" / name).chmod(0o755)


def run_strict(tmp_path, steps):
    """The steps under install.sh's own shell options and copy counters."""
    return run_bash_with_steps(
        tmp_path,
        f'set -euo pipefail; PATH="$HOME/stubs:$PATH"; SETUP_DRY_RUN=0; SETUP_LOG=/dev/null; '
        "COPIED=0; TO_COPY=0; ui_progress() { :; }; "
        f"MANIFEST={tmp_path}/manifest; STATE_DIR={tmp_path}; SETUP_SCALE=1.5; SETUP_DPI=144; {steps}; echo carried on",
    )


def test_setup_finds_no_prefix_to_change_when_wine_keeps_no_wine_inf_beside_it(tmp_path, monkeypatch):
    home_with_stub_wine(tmp_path, "#!/bin/sh\n", wine_inf=False)
    assert wine_prefixes_in(tmp_path, monkeypatch) == []


def test_setup_carries_on_when_wine_fails_in_a_prefix_while_theming_it(tmp_path):
    home_with_stub_wine(tmp_path, "#!/bin/sh\nexit 1\n")
    assert run_strict(tmp_path, "theme_wine")[-1] == "carried on"


def test_setup_carries_on_when_wine_fails_in_a_prefix_while_scaling_it(tmp_path):
    home_with_stub_wine(tmp_path, "#!/bin/sh\nexit 1\n")
    assert run_strict(tmp_path, "scale_x11_programs")[-1] == "carried on"


def test_steam_scales_its_interface_by_the_screens_scale(tmp_path):
    conf = (scaled_x11_home(tmp_path) / ".config/environment.d/chicago95-scale.conf").read_text()

    assert conf == "STEAM_FORCE_DESKTOPUI_SCALING=1.5\n"


def test_dry_run_of_the_2000_boot_screen_renders_a_shutting_down_picture_for_shutdown(tmp_path):
    plymouth_stub(tmp_path)
    run_setup(tmp_path, "--dry-run", "--login-style=2000", "--components=plymouth")
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()
    assert "--text Shutting down --out" in log


def test_boot_export_applies_the_chosen_density_once(tmp_path):
    from PIL import Image

    splash = tmp_path / "splash"
    shutil.copytree(REPO / "splash/chicago95.splashscreen/contents/splash", splash)
    settings = splash / "settings.js"
    settings.write_text(settings.read_text().replace('var style = "classic"', 'var style = "2000"'))
    image = tmp_path / "boot.png"
    subprocess.run(
        [
            sys.executable,
            REPO / "bin/chicago95-splash-image",
            "--splash",
            splash,
            "--text-loader",
            "--size",
            "720x400",
            "--scale",
            "1.5",
            "--out",
            image,
        ],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen", "QT_SCALE_FACTOR": "2", "QT_SCREEN_SCALE_FACTORS": "2"},
        check=True,
        capture_output=True,
        timeout=30,
    )
    with Image.open(image) as boot:
        assert boot.size == (1080, 600)
        # The first empty cell starts with its blank left half.
        assert boot.convert("RGB").crop((0, 528, 1080, 552)).getbbox() == (6, 0, 1080, 24)
        assert boot.convert("RGB").crop((0, 552, 1080, 600)).getbbox() is None


def test_the_2000_plymouth_script_fills_the_80_cells_of_the_720_by_400_text_loader():
    script = (REPO / "plymouth/Chicago95-2000/Chicago95-2000.script").read_text()
    loader = script[script.index("loader_tick = 0;") : script.index("else if (booting && animate_strip)")]
    assert (
        "Math.Min(desktop_scale, Math.Min(screen_width / 720, screen_height / 400))" in loader,
        "loader_x + i * 9 * loader_unit, loader_y + 352 * loader_unit" in loader,
        loader.count("i < 80"),
        [stale for stale in ("640", "480", "384", "72;", "71") if stale in loader],
    ) == (True, True, 3, [])


@pytest.mark.parametrize("stock", [False, True])
def test_4k_boot_bar_uses_desktop_scale_and_matches_the_plymouth_overlay(tmp_path, stock):
    from PIL import Image

    splash = tmp_path / "splash"
    shutil.copytree(REPO / "splash/chicago95.splashscreen/contents/splash", splash)
    settings = splash / "settings.js"
    text = settings.read_text().replace('var style = "classic"', 'var style = "2000"')
    if stock:
        text = text.replace('var brandText = "Chicago95"', 'var brandText = "Windows 2000"')
        text = text.replace('var company = ""', 'var company = "Microsoft"')
    settings.write_text(text)
    script = tmp_path / "Chicago95-2000.script"
    shutil.copy(REPO / "plymouth/Chicago95-2000" / script.name, script)
    image = tmp_path / "boot.png"
    subprocess.run(
        [
            sys.executable,
            REPO / "bin/chicago95-splash-image",
            "--splash",
            splash,
            "--size",
            "2560x1440",
            "--scale",
            "1.5",
            "--progress-strip",
            script,
            "--out",
            image,
        ],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        check=True,
        capture_output=True,
        timeout=30,
    )
    assert "desktop_scale = 1.5;" in script.read_text()
    with Image.open(image) as boot:
        row = boot.convert("RGB").crop((0, 2094, 3840, 2095))
        edge = [x for x in range(row.width) if row.getpixel((x, 0)) == (128, 128, 128)]
        assert edge == list(range(1850, 2098))


def test_the_2000_plymouth_script_shows_the_shutdown_picture_when_shutting_down_or_rebooting():
    script = (REPO / "plymouth/Chicago95-2000/Chicago95-2000.script").read_text()
    assert (
        'Plymouth.GetMode() == "shutdown" || Plymouth.GetMode() == "reboot"' in script,
        'Image("shutdown.png")' in script,
    ) == (True, True)


def test_the_splash_picture_with_shutting_down_as_its_text_differs_from_the_starting_up_one(tmp_path):
    from PIL import Image

    splash = tmp_path / "splash"
    shutil.copytree(REPO / "splash/chicago95.splashscreen/contents/splash", splash)
    (splash / "settings.js").write_text('.pragma library\nvar style = "2000"\nvar loadingText = "Starting up..."\n')

    def render(name, *text):
        out = tmp_path / name
        subprocess.run(
            [
                sys.executable,
                str(REPO / "bin/chicago95-splash-image"),
                "--splash",
                str(splash),
                "--size",
                "640x480",
                *text,
                "--out",
                str(out),
            ],
            check=True,
            capture_output=True,
            env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
            timeout=60,
        )
        return Image.open(out).convert("RGB").crop((200, 430, 274, 450)).tobytes()

    assert render("start.png") != render("stop.png", "--text", "Shutting down...")


def test_dry_run_of_the_boot_screen_keeps_its_last_frame_until_the_login_screen_draws(tmp_path):
    plymouth_stub(tmp_path)
    run_setup(tmp_path, "--dry-run", "--login-style=2000", "--components=plymouth")
    log = next(tmp_path.glob("chicago95-setup-*.log")).read_text()
    assert "/etc/systemd/system/plymouth-quit.service.d/zz-chicago95.conf" in log


def test_moving_a_window_shows_the_grabbing_hand_in_every_move_cursor_name(tmp_path):
    cursors = tmp_path / ".icons/Chicago95_Animated_Hourglass_Cursors_HiDPI/cursors"
    cursors.mkdir(parents=True)
    (cursors / "grabbing").write_bytes(b"hand")
    for name in ("move", "fleur", "size_all", "all-scroll"):
        (cursors / name).write_bytes(b"plus")
    run_bash_with_steps(tmp_path, "SETUP_LOG=/dev/null; grab_hand_for_moves")
    names = ("move", "fleur", "size_all", "all-scroll")
    assert [(cursors / name).read_bytes() for name in names] == [b"hand"] * 4


def xcursor_frames(pixels_per_frame, delay=238, size=2):
    import struct

    chunks = [
        struct.pack("<IIIIIIIII", 36, 0xFFFD0002, size, 1, size, size, 0, 0, delay)
        + struct.pack(f"<{size * size}I", *pixels)
        for pixels in pixels_per_frame
    ]
    header = struct.pack("<4sIII", b"Xcur", 16, 0x10000, len(chunks))
    offset = 16 + 12 * len(chunks)
    toc = b""
    for chunk in chunks:
        toc += struct.pack("<III", 0xFFFD0002, size, offset)
        offset += len(chunk)
    return header + toc + b"".join(chunks)


def xcursor_pixels(data):
    import struct

    count = struct.unpack("<I", data[12:16])[0]
    offsets = [struct.unpack("<I", data[16 + 12 * i + 8 : 16 + 12 * i + 12])[0] for i in range(count)]
    return [struct.unpack("<4I", data[at + 36 : at + 52]) for at in offsets]


def test_busy_cursor_keeps_only_its_coloured_frames_after_dropping_the_flat_black_white_first_frame(tmp_path):
    cursors = tmp_path / ".icons/Chicago95_Animated_Hourglass_Cursors_HiDPI/cursors"
    cursors.mkdir(parents=True)
    mono, teal, grey = [0xFF000000, 0xFFFFFFFF, 0, 0xFF000000], [0xFF008080] * 4, [0xFFC0C0C0] * 4
    for name in ("watch", "wait"):
        (cursors / name).write_bytes(xcursor_frames([mono, teal, grey]))
    run_bash_with_steps(tmp_path, "SETUP_LOG=/dev/null; drop_static_busy_frames")
    assert [xcursor_pixels((cursors / name).read_bytes()) for name in ("watch", "wait")] == [
        [tuple(teal), tuple(grey)]
    ] * 2


def test_thunar_opens_folders_through_kwriteconfig6_without_xdg_mime_which_needs_a_qtpaths_fedora_lacks(tmp_path):
    log = dry_run_log(tmp_path, "--components=explorer", "--explorer=thunar")

    assert (
        "would: kwriteconfig6 --file mimeapps.list --group Default Applications --key inode/directory thunar.desktop"
        in log,
        "xdg-mime" in log,
    ) == (True, False)


@pytest.mark.parametrize("style", ("classic", "luna"))
def test_thunar_restores_its_standard_navigation_after_leaving_aero(tmp_path, style):
    from xml.etree import ElementTree

    profile = tmp_path / ".config/xfce4/xfconf/xfce-perchannel-xml/thunar.xml"
    profile.parent.mkdir(parents=True)
    profile.write_text('<channel><property name="last-view" type="string" value="ThunarDetailsView"/></channel>')
    run_bash_with_steps(tmp_path, "SETUP_HAS_THUNAR=1 SETUP_WIDGET_STYLE=aero step_explorer")
    run_bash_with_steps(tmp_path, f"SETUP_HAS_THUNAR=1 SETUP_WIDGET_STYLE={style} step_explorer")
    values = {item.get("name"): item.get("value") for item in ElementTree.parse(profile).getroot()}
    assert values == {
        "last-view": "ThunarDetailsView",
        "last-location-bar": "ThunarLocationEntry",
        "last-menubar-visible": "true",
    }


@pytest.mark.parametrize(
    ("style", "look"),
    (
        ("luna", "luna"),
        ("classic", "1995"),
        ("classic", "2000"),
        ("classic", "2001"),
    ),
)
def test_thunar_leaves_custom_navigation_alone_outside_aero(tmp_path, style, look):
    profile = tmp_path / ".config/xfce4/xfconf/xfce-perchannel-xml/thunar.xml"
    profile.parent.mkdir(parents=True)
    saved = (
        '<channel><property name="last-menubar-visible" type="bool" value="false"/>'
        '<property name="last-toolbar-items" type="string" value="back:1,location-bar:1,menu:1"/></channel>'
    )
    profile.write_text(saved)
    run_bash_with_steps(tmp_path, f"SETUP_HAS_THUNAR=1 SETUP_WIDGET_STYLE={style} SETUP_LOOK={look} step_explorer")
    assert profile.read_text() == saved


def test_thunar_win95_places_the_address_before_the_actions_and_restores_the_default(tmp_path):
    from xml.etree import ElementTree

    profile = tmp_path / ".config/xfce4/xfconf/xfce-perchannel-xml/thunar.xml"
    profile.parent.mkdir(parents=True)
    profile.write_text('<channel><property name="last-view" type="string" value="ThunarDetailsView"/></channel>')
    run_bash_with_steps(tmp_path, "SETUP_HAS_THUNAR=1 SETUP_WIDGET_STYLE=classic SETUP_LOOK=1995 step_explorer")
    values = {item.get("name"): item.get("value") for item in ElementTree.parse(profile).getroot()}
    assert values["last-toolbar-items"].startswith("location-bar:1,open-parent:1,undo:1,")
    assert values["misc-small-toolbar-icons"] == "true"
    run_bash_with_steps(tmp_path, "SETUP_HAS_THUNAR=1 SETUP_WIDGET_STYLE=classic SETUP_LOOK=1998 step_explorer")
    assert {item.get("name"): item.get("value") for item in ElementTree.parse(profile).getroot()} == {
        "last-view": "ThunarDetailsView",
    }


def test_classic_thunar_switches_native_navigation_profiles(tmp_path):
    from xml.etree import ElementTree

    profile = tmp_path / ".config/xfce4/xfconf/xfce-perchannel-xml/thunar.xml"
    profile.parent.mkdir(parents=True)
    profile.write_text('<channel><property name="last-view" type="string" value="ThunarDetailsView"/></channel>')

    def settings(look):
        run_bash_with_steps(tmp_path, f"SETUP_HAS_THUNAR=1 SETUP_WIDGET_STYLE=classic SETUP_LOOK={look} step_explorer")
        return {item.get("name"): item.get("value") for item in ElementTree.parse(profile).getroot()}

    nt = settings("2000")
    assert nt["last-toolbar-items"].split(",") == [
        "back:1",
        "forward:1",
        "open-parent:1",
        "search:1",
        "undo:1",
        "view-switcher:1",
        "location-bar:1",
        "menu:1",
    ]
    assert nt["misc-small-toolbar-icons"] == "true"
    xp = settings("2001")
    assert xp["last-toolbar-items"] == nt["last-toolbar-items"].replace("undo:1,", "")
    assert "misc-small-toolbar-icons" not in xp
    assert settings("1998") == {"last-view": "ThunarDetailsView"}


def test_choosing_windows_7_frames_after_the_luna_look_selects_the_aero_decoration(tmp_path):
    lines = run_bash_with_steps(
        tmp_path, 'apply_look luna; ui_choose() { printf 3; }; choose_decoration; echo "$SETUP_DECORATION"'
    )

    assert lines[-1:] == ["aero"]


def test_window_frames_question_marks_the_looks_own_frame_and_keeps_it_on_enter(tmp_path):
    lines = run_bash_with_steps(
        tmp_path, 'apply_look luna; ui_choose() { printf "%s" "$3"; }; choose_decoration; echo "$SETUP_DECORATION"'
    )

    assert lines[-1:] == ["luna"]


def test_choosing_the_windows_7_taskbar_after_the_luna_look_selects_the_superbar(tmp_path):
    lines = run_bash_with_steps(
        tmp_path, 'apply_look luna; ui_choose() { printf 3; }; choose_taskbar_style; echo "$SETUP_TASKBAR_STYLE"'
    )

    assert lines[-1:] == ["aero"]


def test_taskbar_question_keeps_the_looks_own_taskbar_on_enter(tmp_path):
    lines = run_bash_with_steps(
        tmp_path,
        'apply_look 1998; ui_choose() { printf "%s" "$3"; }; choose_taskbar_style; echo "$SETUP_TASKBAR_STYLE"',
    )

    assert lines[-1:] == ["classic"]


def test_aero_glass_keeps_kwins_blur_from_saturating_the_desktop_behind_it(tmp_path):
    # KWin's blur saturates what it blurs above 100%; DWM's glass kept its colours, as a session over
    # a Windows 7 desktop shows (tests/aero/test_aero_session.py).
    log = dry_run_log(tmp_path, "--components=look", "--decoration=aero")

    assert "kwriteconfig6 --file kwinrc --group Effect-blur --key Saturation 100" in log


@pytest.mark.parametrize(("decoration", "enabled"), (("luna", False), ("aero", True)))
def test_the_script_that_paints_the_desktop_beneath_glass_comes_with_the_aero_frame_alone(
    tmp_path, decoration, enabled
):
    log = dry_run_log(tmp_path, "--components=look", f"--decoration={decoration}")
    assert (
        plugin("chicago95aeroglass", "true") in log,
        f"cp -r {REPO}/kwin-scripts/chicago95aeroglass {tmp_path}/.local/share/kwin/scripts/chicago95aeroglass" in log,
    ) == (enabled, enabled)


def test_installed_native_glass_uses_the_vector_decoration_and_aero_blur(tmp_path):
    plugins = tmp_path / "plugins"
    decoration = plugins / "org.kde.kdecoration3/org.smod.smod.so"
    decoration.parent.mkdir(parents=True)
    decoration.touch()
    install_effect(plugins, "aeroglassblur")
    theme = tmp_path / ".local/share/smod/decorations/Aero.smod.rcc"
    theme.parent.mkdir(parents=True)
    theme.touch()
    log = dry_run_log(tmp_path, "--look=aero", "--components=look", environment={"SETUP_QT_PLUGIN_DIR": str(plugins)})
    assert all(
        setting in log
        for setting in (
            "library org.kde.kwin.aurorae",
            f"theme {expected_aero_decoration(log)}",
            "aeroglassblurEnabled true",
            "blurEnabled false",
            "AeroIntensity 107",
            "AeroHue 210",
            "AeroSaturation 54",
            "AeroBrightness 99",
            "EnableCornerGlow false",
            "ReflectionIntensity 75",
            "ActiveReflectionIntensity 90",
            "aero/aurorae/theme/decoration-native.svg",
        )
    )


@pytest.mark.parametrize(("wobble", "native", "builtin"), [("yes", "false", "true"), ("no", "true", "false")])
def test_changing_wobble_on_aero_switches_backdrop_provider(tmp_path, wobble, native, builtin):
    install_effect(tmp_path / "qt-plugins", "aeroglassblur")
    config_reader = tmp_path / "kreadconfig6"
    config_reader.write_text(
        '#!/bin/sh\n[ "$*" = "--file kwinrc --group org.kde.kdecoration2 --key theme" ] '
        "&& echo __aurorae__svg__Chicago95Aero\n"
    )
    config_reader.chmod(0o755)
    saved = tmp_path / "setup.conf"
    saved.write_text(f"ANIM_WOBBLY={wobble}\n")
    log = dry_run_log(
        tmp_path, f"--settings={saved}", "--components=animations", environment={"PATH": f"{tmp_path}:/usr/bin:/bin"}
    )
    assert plugin("aeroglassblur", native) in log
    assert plugin("blur", builtin) in log
    frame = "decoration-native" if native == "true" else "decoration"
    assert f"aero/aurorae/theme/{frame}.svg ->" in log
    assert f"aero/aurorae/theme/{frame}-100.svg ->" in log


def test_aero_restores_the_tinted_frame_when_kwin_cannot_load_native_blur(tmp_path, monkeypatch):
    stub_commands(
        tmp_path,
        monkeypatch,
        kreadconfig6='case "$*" in *"--key theme") echo org.chicago95.aero ;; esac',
        gdbus='case "$*" in *"isEffectLoaded aeroglassblur" | *"loadEffect aeroglassblur") echo "(false,)" ;; esac',
    )
    theme = tmp_path / ".local/share/aurorae/themes/Chicago95Aero"
    theme.mkdir(parents=True)
    for scale in ("", "-100"):
        shutil.copy(REPO / f"aero/aurorae/theme/decoration-native{scale}.svg", theme / f"decoration{scale}.svg")

    chicago95appliers.refresh_glass_effect(Setup({"NATIVE_GLASS": "true"}, repo=REPO, home=tmp_path, environment={}))

    for frame in ("decoration.svg", "decoration-100.svg"):
        assert (theme / frame).read_bytes() == (REPO / f"aero/aurorae/theme/{frame}").read_bytes()


@pytest.mark.parametrize("available", [True, False])
def test_live_blur_choice_installs_missing_effect_and_enables_it(tmp_path, available):
    if available:
        install_effect(tmp_path / "qt-plugins", "better_wobblywindows")
    log = animations_log(tmp_path, "ANIM_WOBBLY=blurred\n")
    assert ("build-native.sh --install-wobbly" in log) == (not available)
    assert plugin("better_wobblywindows", "true") in log
    assert plugin("wobblywindows", "false") in log


def test_explicit_wobble_flag_applies_the_animations_component(tmp_path):
    log = dry_run_log(tmp_path, "--components=look", "--wobbly=blurred")
    assert "build-native.sh --install-wobbly" in log
    assert plugin("better_wobblywindows", "true") in log


def test_xp_setup_accepts_an_independent_control_panel_style(tmp_path):
    result = run_setup(tmp_path, "--look=luna", "--control-panel-style=aero", "--components=sounds")
    assert result.returncode == 0, result.stderr
    saved = (tmp_path / ".config/chicago95/setup.conf").read_text().splitlines()
    assert {"CONTROL_PANEL_STYLE=aero", "WIDGET_STYLE=luna", "LOOK=luna", "SOUND_THEME=WindowsXP"} <= set(saved)
    assert (tmp_path / ".local/share/sounds/WindowsXP/stereo/desktop-login.ogg").is_file()


def test_classic_120dpi_trackbar_assets_follow_renderer(tmp_path):
    gtk3 = gtk3_theme_sheet(tmp_path)
    gtk4 = tmp_path / ".config/gtk-4.0/gtk.css"
    run_bash_with_steps(tmp_path, "SETUP_LOOK=1998 SETUP_DPI=120 import_gtk_progress Chicago95")
    assert "slider-vertical%402.svg" in gtk3.read_text()
    assert "slider-vertical.svg" in gtk4.read_text()
    assert "padding: 0 7px 3px;\n  min-height: 22px" in gtk4.read_text()
    assert "padding: 7px 4px 6px 0" in gtk4.read_text()
    run_bash_with_steps(tmp_path, "SETUP_LOOK=1998 SETUP_DPI=96 import_gtk_progress Chicago95")
    assert "slider-vertical%402.svg" not in gtk3.read_text()
    assert "padding: 0 7px 3px;\n  min-height: 22px" not in gtk4.read_text()


def test_replacing_an_installed_tree_keeps_its_index_readable_while_the_new_copy_is_written(tmp_path):
    (tmp_path / "new").mkdir()
    (tmp_path / "new/index.theme").write_text("new\n")
    (tmp_path / "SE98").mkdir()
    (tmp_path / "SE98/index.theme").write_text("old\n")

    lines = run_bash_with_steps(
        tmp_path,
        f"""
        SETUP_LOG={tmp_path}/log
        cp() {{ [ "$1" = -r ] && cat {tmp_path}/SE98/index.theme; command cp "$@"; }}
        put_tree {tmp_path}/new {tmp_path}/SE98
        cat {tmp_path}/SE98/index.theme
        """,
    )

    assert lines == ["old", "new"]


def test_taskbar_applies_top_location_unlocked_small_icons_and_peek_off(tmp_path):
    script = taskbar_script_written(
        tmp_path, "SETUP_TASKBAR_LOCATION=top SETUP_TASKBAR_LOCKED=no SETUP_TASKBAR_SMALL_ICONS=yes SETUP_AERO_PEEK=no"
    )
    for setting in (
        'panel.location = "top"',
        "widget.writeConfig('locked', false)",
        "widget.writeConfig('smallIcons', true)",
        "widget.writeConfig('peekEnabled', false)",
    ):
        assert setting in script
