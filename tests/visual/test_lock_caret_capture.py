from pathlib import Path

import parity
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
