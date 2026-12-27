from pathlib import Path

import parity
import pytest
from PIL import Image

FIELD = (255, 255, 255)
CARET = (0, 0, 0)


def lock_frame(caret):
    frame = Image.new("RGB", (8, 16), FIELD)
    frame.paste(caret, (3, 2, 4, 15))
    return frame


def test_frame_without_caret_is_the_white_field_among_captures_of_a_blinking_black_caret():
    lit, hidden = lock_frame(CARET), lock_frame(FIELD)
    assert parity.frame_without_caret([lit, hidden, lit]) is hidden


def test_lock_capture_with_caret_visible_false_spans_a_2000_ms_blink_in_6_frames():
    frame = Path("/output/installed.png")
    assert parity.lock_capture_frames(frame, {"caret_visible": False}) == [
        Path(f"/output/installed-{index}.png") for index in range(6)
    ]


def test_lock_capture_without_a_caret_state_is_the_single_installed_frame():
    frame = Path("/output/installed.png")
    assert parity.lock_capture_frames(frame, {}) == [frame]


def test_selection_caret_mask_of_a_field_drops_only_the_column_after_the_selection():
    import numpy as np

    field = Image.new("RGB", (8, 5), "white")
    field.paste((0, 0, 128), (1, 1, 5, 4))
    expected = np.ones((5, 8), dtype=bool)
    expected[1:4, 5] = False
    np.testing.assert_array_equal(parity.outside_selection_caret(field), expected)


def test_selection_caret_mask_of_a_window_drops_only_the_caret_column_of_its_selected_field():
    import numpy as np
    from gallery.comparison import GalleryFrame

    window = Image.new("RGB", (20, 12), "white")
    window.paste((0, 0, 128), (6, 4, 10, 7))
    frame = GalleryFrame(window, (2, 1), {"entry/text": (3, 2, 8, 5)})
    expected = np.ones((12, 20), dtype=bool)
    expected[4:7, 10] = False
    np.testing.assert_array_equal(parity.window_outside_selection_caret(frame, "entry/text"), expected)


@pytest.mark.parametrize(
    ("capture", "rate"),
    [({"caret_visible": False}, parity.CARET_BLINK), ({"caret_visible": True}, 0), ({}, 0)],
    ids=["hidden-in-windows", "shown-in-windows", "not-recorded"],
)
def test_lock_screen_caret_blinks_only_when_the_windows_capture_hides_it(capture, rate):
    assert parity.lock_caret_blink(capture) == rate
