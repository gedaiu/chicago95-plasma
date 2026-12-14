"""The resting Luna push button against XP's own: Cancel in the Run dialog, tests/references/themes/winxp/run.png.

Its rim spans x=177..251, y=143..165 of the capture (75x23); the tests below name pixels inside that box, so
column 0 is x=177 and row 0 is y=143. The same pixels are at 240..314, 422..444 of xpdisplayprop-1x.png.
"""

import numpy as np
import pytest
from PIL import Image
from reference import REFERENCES, qimage_to_pil

from . import luna_states

CANCEL_IN_RUN = (177, 143, 252, 166)


@pytest.fixture(scope="module")
def xp_cancel():
    with Image.open(REFERENCES / "themes/winxp/run.png") as capture:
        return np.asarray(capture.convert("RGB").crop(CANCEL_IN_RUN)).astype(int)


@pytest.fixture(scope="module")
def cancel(qt_app):
    import chicago95luna

    image = luna_states.push_button(chicago95luna.LunaStyle(), chicago95luna.luna_palette(), "normal")
    return np.asarray(qimage_to_pil(image).convert("RGB")).astype(int)


def furthest(ours, native, columns, rows):
    return int(np.abs(ours[rows, columns] - native[rows, columns]).max())


def test_xp_cancel_darkens_its_last_three_face_columns_by_1_then_6_then_14_levels(xp_cancel):
    face, shaded = xp_cancel[10, 69], xp_cancel[10, 70:73]

    assert (face - shaded).tolist() == [[1, 1, 1], [5, 6, 8], [11, 14, 16]]


def test_push_button_last_three_face_columns_are_within_one_level_of_xp_on_rows_5_to_16(cancel, xp_cancel):
    assert furthest(cancel, xp_cancel, slice(70, 73), slice(5, 17)) <= 1


def test_push_button_first_two_face_columns_are_the_one_level_lighter_xp_colours_on_rows_10_to_16(cancel, xp_cancel):
    assert cancel[10:17, 2:4].tolist() == xp_cancel[10:17, 2:4].tolist()
    assert (xp_cancel[10:17, 2] - xp_cancel[10:17, 5]).tolist() == [[1, 1, 1]] * 7


def test_push_button_left_rim_is_e2decb_on_rows_5_to_18_like_xp(cancel, xp_cancel):
    assert (
        {tuple(pixel) for pixel in cancel[5:19, 0].tolist()}
        == {tuple(pixel) for pixel in xp_cancel[5:19, 0].tolist()}
        == {(0xE2, 0xDE, 0xCB)}
    )


@pytest.mark.parametrize(
    ("corner", "columns", "rows"),
    [
        ("top left", slice(0, 3), slice(0, 1)),
        ("top right, where the dark top rim turns into the light right one", slice(74, 75), slice(1, 6)),
        ("bottom left, where the dark left rim turns into the light bottom one", slice(0, 7), slice(22, 23)),
        ("bottom right", slice(74, 75), slice(17, 22)),
    ],
)
def test_push_button_rim_is_within_four_levels_of_xp_round_each_corner(cancel, xp_cancel, corner, columns, rows):
    assert furthest(cancel, xp_cancel, columns, rows) <= 4, corner
