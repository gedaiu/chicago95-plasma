"""KWin 6.8.4 stopped flipping the window textures it hands to effect shaders; Setup tells the zoom effect
which row order the installed KWin uses."""

import chicago95appliers
import pytest
from chicago95setup import Setup
from conftest import REPO
from test_install import stub_commands


@pytest.mark.parametrize(
    ("version", "top_down"),
    [("kwin 6.8.3\n", True), ("kwin 6.8.4\n", False), ("kwin 6.10.0\n", False), ("kwin 5.27.11\n", True), ("", False)],
)
def test_kwin_before_6_8_4_hands_effects_its_window_texture_top_down(version, top_down):
    assert chicago95appliers.kwin_window_texture_top_down(version) == top_down


@pytest.mark.parametrize(("version", "written"), [("6.8.3", "true"), ("6.8.4", "--delete")])
def test_setup_tells_the_zoom_effect_the_installed_kwins_texture_row_order(tmp_path, monkeypatch, version, written):
    stub_commands(tmp_path, monkeypatch, kwin_wayland=f"echo kwin {version}")
    log = tmp_path / "log"
    environment = {"SETUP_DRY_RUN": "1", "SETUP_LOG": str(log)}
    choices = {"DECORATION": "luna", "LOOK": "luna"}
    chicago95appliers.zoom_titlebar(Setup(choices, repo=REPO, home=tmp_path, environment=environment))
    expected = f"kwriteconfig6 --file kwinrc --group Effect-chicago95zoom --key WindowTextureTopDown {written}"
    assert expected in log.read_text()
