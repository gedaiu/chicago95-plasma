"""The nested-session harness's own parts (plasma_session.py)."""

import os
from pathlib import Path

import pytest
from plasma_session import commands_with_home, enforce_screenshot, link_user_assets, run_reaping, setup_key, work_folder


def test_run_reaping_stops_the_background_sleep_its_command_leaves_behind(tmp_path):
    with open(tmp_path / "log", "w") as log:
        run_reaping(["sh", "-c", "sleep 600 &"], env={"PATH": os.environ["PATH"], "HOME": str(tmp_path)}, log=log)

    assert commands_with_home(tmp_path) == []


def test_work_folder_is_made_in_the_memory_filesystem_under_a_short_c95_name(tmp_path):
    folder = work_folder("aero", memory=tmp_path)

    assert (folder.parent, folder.name.startswith("c95-aero-"), folder.is_dir()) == (tmp_path, True, True)


def test_work_folder_falls_back_to_tmp_without_a_memory_filesystem(tmp_path):
    folder = work_folder("aero", memory=tmp_path / "missing")
    folder.rmdir()

    assert folder.parent == Path("/tmp")


def test_session_without_its_screenshot_raises_naming_the_session_and_its_logs(tmp_path):
    with pytest.raises(RuntimeError, match=f"Setup's session took no screenshot.*{tmp_path}"):
        enforce_screenshot(tmp_path / "setup-screen.png", "Setup's")


def test_users_cloned_icon_set_is_linked_into_the_session_home_so_setup_clones_nothing(tmp_path, monkeypatch):
    user, session = tmp_path / "user", tmp_path / "session"
    (user / "src/Windows-XP").mkdir(parents=True)
    (user / "src/Windows-XP/index.theme").write_text("[Icon Theme]\n")
    (user / "src/private-work").mkdir()
    session.mkdir()
    monkeypatch.setenv("HOME", str(user))

    link_user_assets(session)

    assert sorted(path.name for path in (session / "src").iterdir()) == ["Windows-XP"]
    assert (session / "src/Windows-XP").resolve() == user / "src/Windows-XP"


@pytest.mark.parametrize("include_vectors", (True, False))
def test_nested_setup_copies_aero_vector_pack_only_when_used(tmp_path, monkeypatch, include_vectors):
    user, session = tmp_path / "user", tmp_path / "session"
    icons = Path(".local/share/icons")
    for pack in ("Windows-7-SVG", "Windows-XP"):
        source = user / icons / pack
        source.mkdir(parents=True)
        (source / "index.theme").write_text("[Icon Theme]")
    monkeypatch.setenv("HOME", str(user))

    link_user_assets(session, include_aero_vectors=include_vectors)
    assert (session / icons / "Windows-7-SVG/index.theme").exists() == include_vectors
    assert (session / icons / "Windows-XP/index.theme").read_text() == "[Icon Theme]"


AERO = {"taskbar_style": "aero", "settings": [("DECORATION", "aero")], "screen": (1024, 768)}


def test_desktops_differing_in_windows_pointer_and_tray_icons_share_one_setup():
    plain = setup_key("luna", {**AERO, "windows": [("Notes", "qt", "minimized")]})
    clicked = setup_key("luna", {**AERO, "pointer_steps": ["move:850,749", "click:left"], "tray_icons": 3})

    assert plain == clicked


@pytest.mark.parametrize(
    "option",
    [
        {"tasks_config": [("locked", "false")]},
        {"hidden_applets": ["org.kde.plasma.notifications"]},
        {"launchers": 0},
        {"components": ["background"]},
    ],
)
def test_desktop_with_another_setup_option_gets_its_own_setup(option):
    assert setup_key("luna", {**AERO, **option}) != setup_key("luna", AERO)


def test_setup_is_not_shared_between_looks():
    assert setup_key("luna", AERO) != setup_key("1998", AERO)


@pytest.mark.parametrize("scale", (1, 1.25, 1.5, 2))
def test_capture_dpi_matches_actual_compositor_output(scale):
    from check_capture_scale import verify_output_scale

    output = {"enabled": True, "connected": True, "scale": scale}
    assert verify_output_scale({"outputs": [output]}, scale) == scale


def test_capture_refuses_wrong_dpi():
    from check_capture_scale import verify_output_scale

    output = {"enabled": True, "connected": True, "scale": 1}
    with pytest.raises(ValueError, match="expected 120 DPI, got 96 DPI"):
        verify_output_scale({"outputs": [output]}, 1.25)


def test_large_capture_batch_can_use_disk_instead_of_shared_memory(tmp_path, monkeypatch):
    monkeypatch.setenv("CHICAGO95_TEST_WORK_DIR", str(tmp_path))
    folder = work_folder("aero")
    assert folder.parent == tmp_path


def test_nested_setup_keeps_the_generated_aero_cursor_frames_private(tmp_path, monkeypatch):
    user, session = tmp_path / "user", tmp_path / "session"
    cursor = Path(".local/share/icons/Windows-7-Aero-Cursors_Default/cursors_scalable/cell")
    (user / cursor).mkdir(parents=True)
    session.mkdir()
    monkeypatch.setenv("HOME", str(user))

    link_user_assets(session)
    assert (session / cursor).resolve() == session / cursor
