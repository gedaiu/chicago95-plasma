"""Regression tests for the graphical installer."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QProcess, Qt
from PySide6.QtWidgets import QWizard

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "installer"))
import model  # noqa: E402


@pytest.fixture(scope="session")
def app(qt_app):
    return qt_app


@pytest.fixture(autouse=True)
def fresh_home(tmp_path_factory, monkeypatch):
    # The wizard inherits ~/.config/chicago95/setup.conf; the desktop's own install must not move these answers.
    monkeypatch.setenv("HOME", str(tmp_path_factory.mktemp("home")))


def advance_to(w, target):
    while w.currentId() != target:
        assert w.button(QWizard.NextButton).isEnabled()
        before = w.currentId()
        w.next()
        assert w.currentId() != before


def visit_setting(w, key):
    advance_to(w, w.mode_id)
    if key not in model.LIGHT_FIELDS:
        w.full.setChecked(True)
    advance_to(w, w.field_pages[key])


def back_to(w, target):
    while w.currentId() != target:
        assert w.button(QWizard.BackButton).isEnabled()
        w.back()


def test_component_list_cannot_drift_from_shell():
    source = (model.ROOT / "install.sh").read_text().split("COMPONENTS=$(ui_pick_components", 1)[1].split("\nfi", 1)[0]
    keys = re.findall(r'^\s*"([a-z]+):', source, re.M)
    assert set(keys) | {"icons"} == set(model.COMPONENTS)
    assert all(model.COMPONENTS.values())


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("screen", "800x600@0"),
        ("screen", "0x480@1"),
        ("panel", "-1"),
        ("idle", "0"),
        ("task-button-width", "oops"),
        ("look", "../2000"),
        ("start-text", "a\nLOOK=aero"),
        ("start-logo", "/missing/image.png"),
        ("TITLE_ACTIVE", "#12345"),
        ("oops", "x"),
    ],
)
def test_bad_choice_cannot_reach_backend(key, value):
    with pytest.raises(ValueError):
        model.plan(["look"], {key: value})


@pytest.mark.parametrize("components", [[], ["not-a-component"]])
def test_invalid_selection_never_falls_through_to_all_components(components):
    with pytest.raises(ValueError):
        model.plan(components, {})


def test_no_implicit_components_or_default_overrides():
    args, settings = model.plan(["base"], {})
    assert args == ["--plain", "--yes", "--components=base"] and not settings
    for key, value in [("icons", "windows7"), ("wobbly", "yes")]:
        with pytest.raises(ValueError):
            model.plan(["base"], {key: value})


def test_text_is_data_and_extra_branding_reaches_settings():
    args, settings = model.plan(["startmenu"], {"start-text": "$(touch bad)", "LOGIN_TITLE": "Welcome = %h"})
    assert "--start-text=$(touch bad)" in args
    assert settings == {"LOGIN_TITLE": "Welcome = %h"}


def test_component_deselection_and_cancel_never_start_backend(app):
    from wizard import SetupWizard

    w = SetupWizard()
    w.show()
    w.next()
    for i in range(w.components.count()):
        w.components.item(i).setCheckState(Qt.Unchecked)
    assert not w.button(QWizard.NextButton).isEnabled()
    w.reject()
    assert w.process.state() == QProcess.NotRunning


def test_failed_launch_is_recoverable_and_does_not_report_success(app, tmp_path):
    from wizard import SetupWizard

    w = SetupWizard(program=str(tmp_path / "missing"))
    w.show()
    advance_to(w, w.review_id)
    w.run_backend(True)
    w.process.waitForStarted(2000)
    app.processEvents()
    assert "failed" in w.status.text().lower()
    assert w.test_button.isEnabled()
    w.reject()


PREVIEW_COMMAND = [sys.executable, str(model.ROOT / "installer/render_preview.py")]
PREVIEW_SETTINGS = {
    "QT_QPA_PLATFORM": "offscreen",
    "QT_QUICK_BACKEND": "software",
    "QT_SCALE_FACTOR": "1",
}


def render(key, value, state):
    from PySide6.QtGui import QPixmap

    result = subprocess.run(
        PREVIEW_COMMAND,
        input=json.dumps([key, value, state]).encode(),
        check=False,
        capture_output=True,
        env=os.environ | PREVIEW_SETTINGS,
        timeout=20,
    )
    if result.returncode:
        raise ValueError(
            f"exit {result.returncode}: " + (result.stderr or result.stdout).decode(errors="replace")[-2000:]
        )
    pixmap = QPixmap()
    assert pixmap.loadFromData(result.stdout, "PNG")
    return pixmap


def test_windows_2000_desktop_renders_the_selected_background(app):

    desktop = render("look", "2000", {"BACKGROUND_COLOR": "#123456"})
    assert desktop.toImage().pixelColor(desktop.width() - 2, 2).name() == "#123456"


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("component", "switcher"),
        ("widget-style", "luna"),
        ("control-panel-style", "classic"),
        ("login-style", "2000"),
        ("boot-style", "7"),
        ("start-menu-style", "1998"),
        ("font", "Sans Serif"),
    ],
)
def test_production_preview_renders_selected_surface(app, key, value):
    assert not render(key, value, {}).isNull()


def test_preview_cannot_silently_substitute_an_unrelated_image(app, tmp_path):

    with pytest.raises(ValueError):
        render("start-logo", str(tmp_path / "missing.svg"), {})
    with pytest.raises(ValueError):
        render("unknown", "yes", {})


def test_preview_reacts_to_edited_values(app):

    for key, before, after in [
        ("TITLE_ACTIVE", "#ff0000", "#00ff00"),
        ("panel", "24", "48"),
        ("start-text", "Launch", "Go"),
        ("quick-launch", "yes", "no"),
        ("task-grouping", "always", "never"),
        ("look", "1995", "aero"),
    ]:
        assert render(key, before, {}).toImage() != render(key, after, {}).toImage(), key


def test_nonzero_backend_and_duplicate_click(app, tmp_path):
    from wizard import SetupWizard

    script = tmp_path / "stub"
    script.write_text('#!/bin/sh\necho call >> "$0.calls"\necho "backend error"\nexit 17\n')
    script.chmod(0o700)
    w = SetupWizard(program=str(script))
    w.show()
    advance_to(w, w.review_id)
    w.run_backend(True)
    w.run_backend(True)
    w.process.waitForFinished(3000)
    app.processEvents()
    assert script.with_suffix(".calls").read_text() == "call\n"
    assert "17" in w.status.text() and "failed" in w.status.text().lower()
    assert w.test_button.isEnabled()
    w.reject()


def test_switching_preset_ignores_previous_preset_values_without_erasing_explicit_edits(tmp_path):
    saved = tmp_path / "saved"
    saved.write_text("LOOK=1998\nSTART_TEXT=Go\nTASKBAR_STYLE=classic\n")
    effective = model.defaults(saved, {"look": "luna", "start-text": "Launch"})
    assert effective["taskbar-style"] == "luna"
    assert effective["start-text"] == "Launch"
    assert model.defaults(saved, {})["start-text"] == "Go"


def test_invalid_edit_blocks_next_and_cannot_start(app):
    from wizard import SetupWizard

    w = SetupWizard()
    w.show()
    w.next()
    w.next()
    visit_setting(w, "screen")
    w.editor.setEditText("640x0@1")
    assert not w.button(QWizard.NextButton).isEnabled()
    w.run_backend(False)
    assert w.process.state() == QProcess.NotRunning
    w.reset_field()
    assert w.button(QWizard.NextButton).isEnabled()
    w.reject()


def test_dry_run_preserves_argument_boundaries_and_removes_transient_settings(app, tmp_path):
    import json

    from wizard import SetupWizard

    script = tmp_path / "record"
    report = tmp_path / "args"
    script.write_text(
        "#!/usr/bin/env python3\nimport json,sys\nfrom pathlib import Path\n"
        'args=sys.argv[1:]\np=Path(next(s.split("=",1)[1] for s in args if s.startswith("--settings=")))\n'
        f"Path({str(report)!r}).write_text(json.dumps([args,p.read_text()]))\n"
    )
    script.chmod(0o700)
    w = SetupWizard(program=str(script))
    w.show()
    w.next()
    w.next()
    visit_setting(w, "LOGIN_TITLE")
    w.editor.setEditText("My = desktop")
    advance_to(w, w.review_id)
    w.run_backend(True)
    assert w.process.waitForFinished(5000)
    app.processEvents()
    args, data = json.loads(report.read_text())
    assert "--dry-run" in args and data == "LOGIN_TITLE=My = desktop\n"
    assert not Path(next(s.split("=", 1)[1] for s in args if s.startswith("--settings="))).exists()
    assert "dry run" in w.status.text().lower()
    w.reject()


def test_launcher_help_requires_no_graphics_and_never_runs_install(tmp_path):
    result = subprocess.run(
        [str(model.ROOT / "install.sh"), "--gui", "--help"],
        cwd=tmp_path,
        env={"PATH": os.environ["PATH"], "HOME": str(tmp_path)},
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert result.returncode == 0 and "graphical" in result.stdout and "--dry-run" in result.stdout
    assert not list(tmp_path.iterdir())


def test_read_only_launch_cannot_apply_even_by_calling_install_handler(app):
    from wizard import SetupWizard

    w = SetupWizard(dry_only=True)
    w.show()
    advance_to(w, w.review_id)
    assert not w.install_button.isEnabled()
    w.run_backend(False)
    assert w.process.state() == QProcess.NotRunning
    w.reject()


def test_real_detached_dry_run_leaves_no_installation(app, tmp_path, monkeypatch):
    from wizard import SetupWizard

    for key in ("DISPLAY", "WAYLAND_DISPLAY", "DBUS_SESSION_BUS_ADDRESS", "XDG_CURRENT_DESKTOP"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("SETUP_LOG", str(tmp_path / "setup.log"))
    w = SetupWizard()
    w.show()
    w.next()
    for i, key in enumerate(model.COMPONENTS):
        w.components.item(i).setCheckState(Qt.Checked if key == "mouse" else Qt.Unchecked)
    w.next()
    visit_setting(w, "cursor")
    w.editor.setCurrentText("48")
    advance_to(w, w.review_id)
    w.run_backend(True)
    assert w.process.waitForFinished(60000)
    assert w.status.text() == "Dry run complete.", w.log.toPlainText()[-4000:]
    log = (tmp_path / "setup.log").read_text()
    assert "Components: mouse" in log and "cursor=48" in log
    assert not (tmp_path / ".config/chicago95/setup.conf").exists()
    assert not (tmp_path / ".local/share/chicago95/manifest").exists()
    w.reject()


def test_unrecognized_saver_cannot_be_selected():
    with pytest.raises(ValueError):
        model.plan(["screensaver"], {"saver": "does-not-exist"})


def test_theme_dependent_default_panel_height(tmp_path):
    saved = tmp_path / "absent"
    assert model.defaults(saved, {"look": "aero"})["panel"] == "40"
    assert model.defaults(saved, {"look": "luna"})["panel"] == "30"
    assert model.defaults(saved, {"look": "aero", "panel": "36"})["panel"] == "36"


def test_headless_launcher_explains_desktop_requirement_without_starting_qt(tmp_path):
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path)}
    proc = subprocess.run(
        [str(model.ROOT / "install.sh"), "--gui"],
        env=env,
        capture_output=True,
        text=True,
        cwd=tmp_path,
        timeout=10,
        check=False,
    )
    assert proc.returncode == 2 and "desktop session" in proc.stderr
    assert not list(tmp_path.iterdir())


def test_missing_external_audio_still_has_an_explicit_playable_preview(monkeypatch):
    import previews

    monkeypatch.setattr(previews, "sound_sample", lambda _: None)
    for value in ("Windows7", "Chicago95"):
        url = previews.sound_url(value)
        assert url.scheme() == "https" and url.path().endswith(".wav")


def test_missing_waving_flag_reports_unavailable(app, tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    with pytest.raises(ValueError, match="waving flag artwork is unavailable"):
        render("LOGIN_LOGO", "waving-flag", {})


def test_rendering_bad_saved_values_cannot_break_other_previews(app):

    with pytest.raises(ValueError):
        render("screen", "0x0@1", {})
    with pytest.raises(ValueError):
        render("look", "../../README", {})


def test_toggling_an_untouched_preset_setting_back_explicitly_preserves_the_choice(app):
    from wizard import SetupWizard

    w = SetupWizard()
    w.show()
    advance_to(w, w.mode_id - 1)
    w.os_picker.setCurrentIndex(w.os_picker.findData("aero"))
    visit_setting(w, "taskbar-style")
    w.editor.setCurrentText("classic")
    back_to(w, w.mode_id - 1)
    w.os_picker.setCurrentIndex(w.os_picker.findData("luna"))
    visit_setting(w, "taskbar-style")
    assert w.editor.currentText() == "classic"
    w.reset_field()
    assert w.editor.currentText() == "luna"
    w.reject()


def test_gui_switch_after_dry_run_cannot_fall_into_shell_installer(tmp_path):
    proc = subprocess.run(
        [str(model.ROOT / "install.sh"), "--dry-run", "--gui", "--help"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert "usage: wizard.py" in proc.stdout


def test_auto_quick_launch_preview_matches_selected_era(app):

    for look, effective in [("1995", "no"), ("1998", "yes")]:
        assert (
            render("quick-launch", "auto", {"look": look}).toImage()
            == render("quick-launch", effective, {"look": look}).toImage()
        )


def test_banner_colour_is_painted_on_banner_and_not_the_caption(app):

    a = render("BANNER_BG", "#ff0000", {}).toImage()
    b = render("BANNER_BG", "#00ff00", {}).toImage()
    assert a.pixelColor(a.width() - 3, 10) == b.pixelColor(b.width() - 3, 10)
    assert a != b


def test_unreadable_custom_picture_is_rejected_even_if_extension_matches(tmp_path):
    image = tmp_path / "computer.png"
    image.write_text("this is plain text")
    with pytest.raises(ValueError):
        model.plan(["sddm"], {"LOGIN_ICON": str(image)})


def test_cross_page_error_prevents_install_until_repaired(app):
    from wizard import SetupWizard

    w = SetupWizard()
    w.show()
    w.next()
    look = w.components.item(list(model.COMPONENTS).index("look"))
    look.setCheckState(Qt.Checked)
    w.components.item(list(model.COMPONENTS).index("icons")).setCheckState(Qt.Unchecked)
    w.next()
    visit_setting(w, "icons")
    w.editor.setCurrentText("windowsxp")
    back_to(w, 1)
    look.setCheckState(Qt.Unchecked)
    visit_setting(w, "icons")
    assert not w.button(QWizard.NextButton).isEnabled()
    assert "look" in w.note.text().lower()
    w.reset_field()
    assert w.button(QWizard.NextButton).isEnabled()
    w.reject()


def test_default_task_grouping_preview_does_not_group_classic_desktop(app):

    for style, effective in [("classic", "never"), ("aero", "always")]:
        state = {"taskbar-style": style}
        assert render("task-grouping", "auto", state).toImage() == render("task-grouping", effective, state).toImage()


def test_dolphin_preview_does_not_show_colour_settings(app):

    assert render("explorer", "dolphin", {}).toImage() != render("explorer", "thunar", {}).toImage()


def test_missing_audio_plugin_has_visible_feedback(app, monkeypatch):
    from wizard import SetupWizard

    monkeypatch.setitem(sys.modules, "PySide6.QtMultimedia", None)
    w = SetupWizard()
    w.show()
    visit_setting(w, "sounds")
    w.play_sample()
    assert "multimedia" in w.note.text().lower()
    w.reject()


def test_active_install_cannot_be_closed_or_duplicated(app, tmp_path):
    from wizard import SetupWizard

    script = tmp_path / "backend"
    script.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\nsleep 0.15\n')
    script.chmod(0o700)
    w = SetupWizard(program=str(script))
    w.show()
    advance_to(w, w.review_id)
    w.run_backend(False)
    assert not w.close()
    w.reject()
    assert w.isVisible() and not w.install_button.isEnabled()
    assert w.process.waitForFinished(3000)
    assert "--dry-run" not in w.log.toPlainText() and "--components=" in w.log.toPlainText()
    assert "finished" in w.status.text().lower()
    w.close()


def test_icon_only_install_never_adds_the_rest_of_the_desktop():
    args, _ = model.plan(["icons"], {"icons": "windows7"})
    assert "--components=icons" in args and "--look=aero" not in args


def test_half_full_progress_has_dark_top_and_left_and_white_bottom_and_right_edges(app):
    from wizard import SetupWizard

    wizard = SetupWizard()
    bar = wizard.progress
    bar.resize(200, bar.height())
    bar.setValue(50)
    image = bar.grab().toImage()
    x, y = image.width() // 4, image.height() // 2

    edges = [(x, 0), (0, y), (x, image.height() - 1), (image.width() - 1, y)]
    assert [image.pixelColor(px, py).name() for px, py in edges] == ["#808080", "#808080", "#ffffff", "#ffffff"]


def test_progress_only_counts_completed_backend_records(app):
    from wizard import SetupWizard

    w = SetupWizard()
    w.set_busy(True)
    w.append_output("== Copying files\nChecking 99/100 files\n   (2/1")
    assert w.progress.value() / w.progress.maximum() == 0.5
    w.append_output("0) example.png\n   (99/8) malformed\n")
    assert w.progress.value() / w.progress.maximum() == 0.55
    w.append_output("== Finishing Setup\n")
    assert w.progress.value() / w.progress.maximum() == 0.75
    w.dry = True
    w.backend_finished(0, QProcess.NormalExit)
    assert w.progress.value() == w.progress.maximum()
    w.set_busy(True)
    assert w.progress.value() == 0
    w.set_busy(False)
    w.reject()


def test_copy_status_tracks_live_files_then_clears_for_final_tasks(app, tmp_path):
    import subprocess

    from wizard import SetupWizard

    w = SetupWizard()
    w.busy = True
    source = tmp_path / "source.txt"
    source.write_text("test")
    dest = tmp_path / "user's settings → café.txt"
    record = subprocess.check_output(["cp", "-v", source, dest], text=True)
    w.append_output(record[:-1])
    assert not w.status.toolTip()
    w.append_output(record[-1:])
    assert w.status.text() == f"Copying {dest.name}"
    assert w.status.toolTip() == str(dest)
    w.append_output("== Finishing Setup\n")
    assert w.status.text() == "Finishing Setup…" and not w.status.toolTip()
    w.dry = True
    w.append_output("   (1/1) source.txt → ~/settings/dry run.txt\n")
    assert w.status.text() == "Would copy dry run.txt"
    w.busy = False
    w.reject()


@pytest.mark.parametrize("theme", model.FIELDS["icons"].choices)
def test_icon_preview_has_six_distinct_illustrated_cells(app, theme):

    image = render("icons", theme, {}).toImage()
    tiles = []
    for row in range(2):
        for column in range(3):
            cell = image.copy(column * 114 + 30, row * 106 + 12, 54, 54)
            assert len({cell.pixel(x, y) for x in range(cell.width()) for y in range(cell.height())}) > 3, (
                theme,
                row,
                column,
            )
            assert cell not in tiles
            tiles.append(cell)


def test_icons_component_refreshes_on_back_after_theme_change(app):
    from PySide6.QtWidgets import QLabel
    from wizard import SetupWizard

    w = SetupWizard()
    w.show()
    w.next()
    w.components.setCurrentRow(list(model.COMPONENTS).index("icons"))
    w.components.currentItem().setCheckState(Qt.Checked)
    w.next()
    visit_setting(w, "icons")
    w.editor.setCurrentText("windows7")
    back_to(w, 1)
    images = [label.pixmap() for label in w.currentPage().findChildren(QLabel)]
    from previews import icon_gallery

    assert any(p and p.toImage() == icon_gallery("windows7").toImage() for p in images)
    w.close()


@pytest.mark.parametrize("look", model.OS_NAMES)
def test_desktop_component_renders_selected_theme(app, look):
    from PySide6.QtGui import QColor

    state = {"look": look}
    image = render("component", "desktop", state)
    assert image.width() > 344
    preset = model.backend.read_key_values(model.ROOT / f"looks/{look}.conf")
    if preset["BACKGROUND_MODE"] == "color":
        assert image.toImage().pixelColor(2, 2) == QColor(preset["BACKGROUND_COLOR"])


def test_luna_desktop_preview_exits_cleanly_in_24_of_24_runs():
    request = json.dumps(["component", "desktop", {"look": "luna"}]).encode()
    previews = [
        subprocess.Popen(
            PREVIEW_COMMAND,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            env=os.environ | PREVIEW_SETTINGS,
        )
        for _ in range(24)
    ]
    errors = [preview.communicate(request, timeout=120)[1].decode() for preview in previews]
    assert [(preview.returncode, error) for preview, error in zip(previews, errors, strict=True)] == [(0, "")] * 24


@pytest.mark.parametrize("full", [False, True])
def test_customization_route_has_one_page_per_setting_and_uses_selected_os(app, full):
    from wizard import SetupWizard

    w = SetupWizard()
    w.show()
    w.next()
    w.next()
    assert w.currentPage().title() == "Choose a starting point"
    w.os_picker.setCurrentIndex(w.os_picker.findData("aero"))
    w.next()
    assert w.light.isChecked()
    if full:
        w.full.setChecked(True)
    w.next()
    seen = []
    while w.currentId() != w.review_id:
        assert w.key not in seen
        seen.append(w.key)
        assert w.currentPage().title() == model.FIELDS[w.key].label
        if w.key == "icons":
            assert w.editor.currentText() == "windows7"
        assert w.button(QWizard.NextButton).isEnabled()
        w.next()
    assert seen == (list(model.FIELDS)[1:] if full else list(model.LIGHT_FIELDS))
    assert "--look=aero" in model.plan(w.selected(), w.active_overrides())[0]
    w.close()


def test_switch_to_light_does_not_install_or_validate_hidden_full_edits(app):
    from wizard import SetupWizard

    w = SetupWizard()
    w.show()
    for _ in range(3):
        w.next()
    w.full.setChecked(True)
    w.next()
    assert w.key == "decoration"
    w.editor.setCurrentText("aero")
    w.back()
    w.light.setChecked(True)
    w.next()
    assert "decoration" not in w.active_overrides()
    w.back()
    w.full.setChecked(True)
    w.next()
    assert w.editor.currentText() == "aero"
    w.close()


def test_saved_panel_and_distro_branding_do_not_override_selected_os(tmp_path):
    saved = tmp_path / "saved"
    saved.write_text("PANEL=88\nBRANDING=distro\n")
    state = model.defaults(saved, {"look": "aero"})
    assert (state["panel"], state["branding"]) == ("40", "windows")


def test_reselecting_os_supplied_logo_never_blocks_next(app):
    from wizard import SetupWizard

    w = SetupWizard()
    w.show()
    advance_to(w, w.mode_id - 1)
    w.os_picker.setCurrentIndex(w.os_picker.findData("aero"))
    visit_setting(w, "LOGIN_LOGO")
    assert w.editor.currentText() == "aero-flag"
    w.editor.setCurrentText("penguin")
    w.editor.setCurrentText("aero-flag")
    assert w.button(QWizard.NextButton).isEnabled()
    assert "LOGIN_LOGO" not in w.active_overrides()
    w.close()


def test_luna_auto_task_width_does_not_inherit_saved_custom_width(tmp_path):
    saved = tmp_path / "saved"
    saved.write_text("TASK_BUTTON_WIDTH=220\n")
    assert model.defaults(saved, {"look": "luna"})["task-button-width"] == "0"


def test_welcome_illustration_gives_way_to_settings_header(app):
    from PySide6.QtWidgets import QLabel
    from wizard import SetupWizard

    w = SetupWizard()
    w.show()
    illustration = w.currentPage().findChild(QLabel, "welcomeArt")
    assert illustration and illustration.isVisible() and illustration.pixmap()
    w.next()
    assert not illustration.isVisible()
    assert w.sideWidget() is None
    assert w.currentPage().subTitle()
    assert not w.pixmap(QWizard.LogoPixmap).isNull()
    w.back()
    assert illustration.isVisible()
    w.close()


def test_setup_dialog_is_inset_in_patterned_backdrop(app):
    from wizard import SetupWindow, SetupWizard

    w = SetupWizard()
    frame = SetupWindow(w)
    frame.show()
    app.processEvents()
    assert frame.caption.mapTo(frame, frame.caption.rect().topLeft()).x() >= 18
    image = frame.grab().toImage()
    assert len({image.pixel(x, 8) for x in range(24)}) >= 2
    frame.close()


def test_theme_picker_displays_latest_render_after_switching(app):
    from previews import PreviewLabel
    from PySide6.QtTest import QTest
    from wizard import SetupWizard

    wizard = SetupWizard()
    wizard.show()
    advance_to(wizard, wizard.os_id)
    preview = wizard.currentPage().findChild(PreviewLabel)
    wizard.os_picker.setCurrentIndex(wizard.os_picker.findData("aero"))
    QTest.qWait(120)
    wizard.os_picker.setCurrentIndex(wizard.os_picker.findData("2000"))
    for _ in range(100):
        QTest.qWait(50)
        if preview.pixmap():
            break
    assert preview.pixmap() and preview.pixmap().width() > 344, preview.text()
    assert preview.pixmap().toImage().pixelColor(2, 2).name() == "#3a6ea5"
    wizard.close()


def test_setup_keeps_windows_2000_controls_when_aero_is_selected(app):
    from PySide6.QtGui import QColor, QPalette
    from wizard import SetupWizard

    w = SetupWizard()
    w.show()
    advance_to(w, w.os_id)
    w.os_picker.setCurrentIndex(w.os_picker.findData("aero"))
    w.next()
    for role in (QPalette.Window, QPalette.Button):
        assert w.light.palette().color(role) == QColor("#d4d0c8")
    assert w.light.palette().color(QPalette.Highlight) == QColor("#0a246a")
    w.close()


def test_setup_text_uses_smoothed_type_at_ten_points_or_larger(app):
    from PySide6.QtGui import QFont
    from wizard import SetupWindow, SetupWizard

    wizard = SetupWizard()
    frame = SetupWindow(wizard)
    for control in (frame.caption, wizard.components, wizard.button(QWizard.NextButton)):
        font = control.font()
        assert font.pointSizeF() >= 10
        assert font.styleStrategy() & QFont.PreferAntialias
    frame.hide()


def test_setup_caption_fades_from_navy_to_light_blue(app):
    from wizard import SetupWindow, SetupWizard

    frame = SetupWindow(SetupWizard())
    frame.show()
    app.processEvents()
    caption = frame.caption.grab().toImage()
    assert caption.pixelColor(1, 0).name() == "#0a246a"
    assert caption.pixelColor(caption.width() - 1, 0).name() == "#a6caf0"
    frame.hide()


def test_setup_caption_matches_18px_title_and_16x14_close_face(app):
    from PySide6.QtWidgets import QToolButton
    from wizard import SetupWindow, SetupWizard

    frame = SetupWindow(SetupWizard())
    frame.show()
    app.processEvents()
    close = frame.caption.findChild(QToolButton, "captionClose")
    assert (frame.caption.height(), close.width(), close.height()) == (18, 16, 14)
    assert close.focusPolicy() == Qt.NoFocus
    dialog = frame.wizard
    next_button = dialog.button(QWizard.NextButton)
    from PySide6.QtTest import QTest

    next_button.setFocus()
    QTest.keyClick(next_button, Qt.Key_Tab)
    assert app.focusWidget() is next_button
    frame.hide()


@pytest.mark.parametrize("scale", [1, 1.25, 1.5])
def test_focused_next_has_black_default_border_and_inset_focus_dots(app, scale):
    from PySide6.QtGui import QPixmap
    from wizard import SetupWindow, SetupWizard

    frame = SetupWindow(SetupWizard())
    frame.show()
    button = frame.wizard.button(QWizard.NextButton)
    button.setFocus(Qt.TabFocusReason)
    app.processEvents()
    pixmap = QPixmap(button.size() * scale)
    pixmap.setDevicePixelRatio(scale)
    button.render(pixmap)
    face = pixmap.toImage()
    assert [face.pixelColor(10, y).name() for y in range(3)] == ["#000000", "#ffffff", "#d4d0c8"]
    dots = [face.pixelColor(x, round(4 * scale)).name() for x in range(8, 24)]
    assert sorted(dots[:2]) == ["#000000", "#d4d0c8"]
    assert dots == dots[:2] * 8
    frame.hide()


def test_setup_caption_close_respects_running_install(app):
    from PySide6.QtWidgets import QToolButton
    from wizard import SetupWindow, SetupWizard

    w = SetupWizard()
    frame = SetupWindow(w)
    frame.show()
    close = frame.findChild(QToolButton, "captionClose")
    assert close and close.isVisible()
    w.busy = True
    close.click()
    assert frame.isVisible()
    from PySide6.QtWidgets import QMessageBox

    assert frame.findChild(QMessageBox) is None
    w.busy = False
    close.click()
    alert = frame.findChild(QMessageBox)
    assert frame.isVisible() and alert.isVisible()
    alert.button(QMessageBox.Yes).click()
    assert not frame.isVisible()


def test_copying_screen_shows_progress_and_restores_log_after_failure(app):
    from wizard import SetupWizard

    w = SetupWizard()
    w.show()
    advance_to(w, w.review_id)
    w.set_busy(True)
    assert w.log.isHidden() and w.install_button.isHidden()
    assert w.progress.isVisible() and w.status.isVisible()
    w.end_run("Setup failed")
    assert w.log.isVisible() and w.install_button.isVisible()
    assert not w.progress.isVisible()
    w.close()


def test_escape_on_preview_keeps_setup_and_selection_open(app):
    from PySide6.QtTest import QTest
    from wizard import SetupWindow, SetupWizard

    w = SetupWizard()
    frame = SetupWindow(w)
    frame.show()
    visit_setting(w, "icons")
    w.editor.setCurrentIndex(1)
    selected = w.editor.currentText()
    w.editor.showPopup()
    QTest.keyClick(w.editor.view(), Qt.Key_Escape)
    assert not w.editor.view().isVisible()
    QTest.keyClick(w.editor, Qt.Key_Escape)
    assert frame.isVisible() and w.currentId() == w.field_pages["icons"]
    assert w.editor.currentText() == selected
    frame.close()


def test_final_tasks_follow_complete_backend_headings_only(app):
    from wizard import SetupWizard

    w = SetupWizard()
    w.show()
    advance_to(w, w.review_id)
    w.set_busy(True)
    w.append_output("== Copying fi")
    assert "▶" not in w.tasks.text()
    w.append_output("les\n== unknown phase\n")
    assert "▶ Copying files" in w.tasks.text()
    w.append_output("== Finishing Setup\n")
    assert "✓ Copying files" in w.tasks.text()
    assert "▶ Finishing Setup" in w.tasks.text()
    assert w.currentPage().title() == "Performing Final Tasks"
    w.end_run("Setup failed")
    assert not w.tasks.isVisible()
    assert w.currentId() == w.review_id
    w.close()


@pytest.mark.parametrize("dry,code", [(False, 1), (True, 0), (False, 0)])
def test_only_successful_install_reaches_completion(app, dry, code):
    from wizard import SetupWizard

    w = SetupWizard()
    w.show()
    advance_to(w, w.review_id)
    w.next()
    assert w.currentId() == w.review_id
    w.dry = dry
    w.set_busy(True)
    w.backend_finished(code, QProcess.NormalExit)
    if dry or code:
        assert w.currentId() == w.review_id and w.test_button.isEnabled()
        assert w.log.isVisible()
    else:
        assert w.currentPage().objectName() == "completionPage"
        assert w.buttonText(QWizard.FinishButton) == "Finish"
        w.button(QWizard.FinishButton).click()
        assert not w.isVisible()
    w.close()


@pytest.mark.parametrize("exit_via", ["window", "review", "dry run", "failed install"])
def test_cancel_exit_keeps_current_page_and_choices(app, exit_via):
    from PySide6.QtWidgets import QMessageBox
    from wizard import SetupWindow, SetupWizard

    w = SetupWizard()
    frame = SetupWindow(w)
    frame.show()
    visit_setting(w, "icons")
    w.editor.setCurrentIndex(1)
    choices = w.active_overrides()
    if exit_via != "window":
        advance_to(w, w.review_id)
    if exit_via in ("dry run", "failed install"):
        w.dry = exit_via == "dry run"
        w.set_busy(True)
        w.backend_finished(0 if w.dry else 1, QProcess.NormalExit)
    page = w.currentId()
    if exit_via == "review":
        w.button(QWizard.FinishButton).click()
    else:
        frame.close()
    alert = frame.findChild(QMessageBox)
    assert alert and alert.isVisible()
    assert alert.defaultButton() == alert.button(QMessageBox.No)
    alert.reject()
    assert frame.isVisible() and w.isVisible() and w.currentId() == page
    assert w.active_overrides() == choices
    frame.close()
    frame.findChild(QMessageBox).button(QMessageBox.Yes).click()
    assert not frame.isVisible()


def test_customization_scope_lists_only_the_pages_on_selected_route(app):
    from PySide6.QtWidgets import QListWidget
    from wizard import SetupWizard

    w = SetupWizard()
    w.show()
    advance_to(w, w.mode_id)
    scope = w.currentPage().findChild(QListWidget)
    assert scope
    for mode in (w.full, w.light):
        mode.click()
        assert [scope.item(i).text() for i in range(scope.count())] == [model.FIELDS[k].label for k in w.route_fields()]
    w.close()


def test_custom_setting_keeps_inherited_default_visible(app):
    from wizard import SetupWizard

    w = SetupWizard()
    w.show()
    visit_setting(w, "icons")
    default = w.editor.currentText()
    w.editor.setCurrentIndex((w.editor.currentIndex() + 1) % w.editor.count())
    assert default in w.default_value.text() and w.default_value.isVisible()
    assert w.default_value.text() != w.editor.currentText()
    w.close()


def test_linux_profile_skips_unusable_desktop_preferences(tmp_path):
    (tmp_path / "kcminputrc").write_text("[Mouse]\ncursorSize=999\n")
    (tmp_path / "mimeapps.list").write_text("[Default Applications]\ninode/directory=unknown.desktop;\n")
    (tmp_path / "kdeglobals").write_bytes(b"\xff")
    choices = model.linux_preferences(tmp_path)
    assert choices == {"branding": "distro"}


def test_linux_starting_point_drives_reset_preview_and_backend(app, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QLabel
    from wizard import SetupWizard

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    (tmp_path / "kdeglobals").write_text("[General]\nfont=Example Sans,10,-1,5,50\n")
    (tmp_path / "kcminputrc").write_text("[Mouse]\ncursorSize=24\n")
    (tmp_path / "mimeapps.list").write_text("[Default Applications]\ninode/directory=org.kde.dolphin.desktop;\n")
    saved = tmp_path / "setup.conf"
    saved.write_text("LOOK=luna\nFONT=Old Font\nCURSOR=48\n")
    w = SetupWizard(program="/bin/echo")
    w.saved = saved
    w.show()
    advance_to(w, w.os_id)
    w.os_picker.setCurrentIndex(w.os_picker.findData("linux"))
    preview = w.currentPage().findChild(QLabel, "preview")
    assert "Example Sans" in preview.text()
    visit_setting(w, "cursor")
    assert w.editor.currentText() == "24"
    w.editor.setCurrentText("48")
    w.reset_field()
    assert w.editor.currentText() == "24"
    advance_to(w, w.review_id)
    w.run_backend(True)
    assert w.process.waitForFinished(3000)
    args = w.log.toPlainText()
    for option in ("--font=Example Sans", "--cursor=24", "--explorer=dolphin", "--branding=distro", "--dry-run"):
        assert option in args
    assert "--look=" not in args
    back_to(w, w.os_id)
    w.os_picker.setCurrentIndex(w.os_picker.findData("aero"))
    assert "font" not in w.active_overrides()
    assert w.active_overrides()["look"] == "aero"
    w.close()
