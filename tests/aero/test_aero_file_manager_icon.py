from xml.etree import ElementTree as ET

import pytest
from conftest import REPO, run_bash_with_steps
from PIL import Image


@pytest.fixture
def windows_7_icons(tmp_path):
    icons = tmp_path / ".local/share/icons/Windows-7"
    for name in ("apps/file-manager.png", "apps/32/system-file-manager.png", "filesystems/user-desktop.png"):
        path = icons / name
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGBA", (32, 32), "gold").save(path)
    (icons / "index.theme").write_text("[Icon Theme]\nInherits=Gnome,hicolor\n")
    return icons


def test_both_file_managers_use_the_explorer_art_from_the_selected_icon_pack(tmp_path, windows_7_icons):
    icons = windows_7_icons
    run_bash_with_steps(tmp_path, "kconf() { :; }; SETUP_ICONS=windows7 apply_icon_set")
    for app in ("org.xfce.thunar", "org.kde.dolphin"):
        for size in ("apps", "apps/32"):
            vector = icons.with_name("Windows-7-SVG") / size / f"{app}.svg"
            art = vector.read_text()
            nodes = ET.fromstring(art)
            ns = {"svg": "http://www.w3.org/2000/svg"}
            flat = nodes.findall(".//svg:rect", ns)
            assert len(flat) == 1
            assert (flat[0].get("width"), flat[0].get("height"), flat[0].get("fill")) == ("32", "32", "#ffd700")
            assert nodes.find(".//svg:image", ns) is None


def test_reapplying_a_cached_windows_7_theme_installs_the_media_player_and_gadgets_vectors(tmp_path, windows_7_icons):
    vectors = windows_7_icons.with_name("Windows-7-SVG")
    vectors.mkdir()
    (vectors / "index.theme").write_text("[Icon Theme]\nDirectories=scalable/aero\n")
    run_bash_with_steps(tmp_path, "kconf() { :; }; KEEP_INSTALLED=1 SETUP_ICONS=windows7 apply_icon_set")
    names = ("windows-media-player.svg", "desktop-gadgets.svg")
    assert [(vectors / "scalable/aero" / name).read_bytes() for name in names] == [
        (REPO / "aero/icons" / name).read_bytes() for name in names
    ]


def test_setup_puts_the_guests_32_pixel_taskbar_icons_before_the_vectors(tmp_path, windows_7_icons):
    (windows_7_icons / "index.theme").write_text("[Icon Theme]\nDirectories=apps\n\n[apps]\nSize=48\n")
    setup = "SETUP_LOG=/dev/null; SETUP_ICONS=windows7; ui_progress() { :; }; kconf() { :; }"
    run_bash_with_steps(tmp_path, f"{setup}; apply_icon_set && apply_icon_set")
    theme = windows_7_icons.with_name("Windows-7-SVG")
    index = (theme / "index.theme").read_text()
    assert index.count("[taskbar/32]") == 1
    assert "\nDirectories=taskbar/32,scalable/aero@1,apps," in index
    assert {icon.name for icon in (theme / "taskbar/32").iterdir()} == {
        "org.kde.dolphin.png",
        "org.xfce.thunar.png",
        "preferences-system.png",
        "system-file-manager.png",
        "web-browser.png",
        "windows-media-player.png",
    }
