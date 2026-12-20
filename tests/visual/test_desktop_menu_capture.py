import numpy as np
import parity
from conftest import REPO
from PIL import Image


def test_menu_crop_stops_where_a_167x229_capture_stops_inside_a_171x232_menu_with_shadow():
    assert parity.within_capture((341, 256, 512, 488), (167, 229)) == (341, 256, 508, 485)


def test_menu_crop_keeps_a_167x228_menu_smaller_than_its_167x229_capture():
    assert parity.within_capture((341, 256, 508, 484), (167, 229)) == (341, 256, 508, 484)


def test_windows_7_populated_bar_keeps_the_desktop_focused_because_its_button_is_the_unfocused_screenres_one():
    with (
        Image.open(REPO.parent / "tests/references/themes/win7/taskbar/populated.png") as populated,
        Image.open(REPO.parent / "tests/references/win7screenres.png") as unfocused,
    ):
        button = np.array(populated.convert("RGB").crop((244, 0, 306, 40)))
        # win7screenres.png: Screen Resolution runs while the desktop's menu has the focus.
        running = np.array(unfocused.convert("RGB").crop((244, 728, 306, 768)))
    icon = (slice(4, 36), slice(14, 46))
    button[icon] = running[icon] = 0

    assert (np.abs(button.astype(int) - running).max(), parity.populated_foreground("aero")) == (0, "")


def test_populated_bars_before_windows_7_keep_their_window_in_the_foreground():
    assert [parity.populated_foreground(look) for look in ("1995", "2001", "luna")] == [None, None, None]


def test_windows_7_media_player_has_white_play_ink_from_206_to_214_at_row_20(aero_desktop_icon_theme):
    from PySide6.QtGui import QIcon

    folder, metadata = parity.THEMES["win7"]
    name = metadata["desktop_samples"]["launchers"][2]
    icon = QIcon.fromTheme(name).pixmap(32, 32).toImage()
    white = (255, 255, 255, 255)
    with Image.open(folder / "taskbar/populated.png") as reference:
        row = reference.convert("RGBA").crop((197, 20, 229, 21))
    native = [x + 197 for x in range(32) if row.getpixel((x, 0)) == white]
    assert [x + 197 for x in range(32) if icon.pixelColor(x, 16).getRgb() == white] == native == list(range(206, 215))


def test_windows_7_screen_resolution_uses_the_control_panel_application_icon(tmp_path, monkeypatch):
    windows = []

    def capture(session, **options):
        windows.extend(options["windows"])
        return Image.new("RGB", (1024, 768))

    monkeypatch.setattr(parity, "show", capture)
    parity.desktop_scenes.__wrapped__(lambda *args, **kwargs: None, tmp_path)("win7", "populated")
    assert windows == [
        ("Screen Resolution", "qt", (100, 60, 699, 540), "org.chicago95.test.document", "preferences-system")
    ]


def test_windows_7_second_pin_keeps_the_file_manager_desktop_id(tmp_path):
    import plasma_session

    icons = parity.THEMES["win7"][1]["desktop_samples"]["launchers"]
    assert plasma_session.launcher_urls(tmp_path, icons) == [
        (tmp_path / "c95-launcher-0.desktop").as_uri(),
        (tmp_path / "org.kde.dolphin.desktop").as_uri(),
        (tmp_path / "c95-launcher-2.desktop").as_uri(),
    ]
