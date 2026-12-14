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
        Image.open(REPO / "tests/references/themes/win7/taskbar/populated.png") as populated,
        Image.open(REPO / "tests/references/win7screenres.png") as unfocused,
    ):
        button = np.array(populated.convert("RGB").crop((244, 0, 306, 40)))
        # win7screenres.png: Screen Resolution runs while the desktop's menu has the focus.
        running = np.array(unfocused.convert("RGB").crop((244, 728, 306, 768)))
    icon = (slice(4, 36), slice(14, 46))
    button[icon] = running[icon] = 0

    assert (np.abs(button.astype(int) - running).max(), parity.populated_foreground("aero")) == (0, "")


def test_populated_bars_before_windows_7_keep_their_window_in_the_foreground():
    assert [parity.populated_foreground(look) for look in ("1995", "2001", "luna")] == [None, None, None]
