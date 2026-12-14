"""The resting Luna push button against XP's own: Cancel in the Run dialog, tests/references/themes/winxp/run.png.

Its rim spans x=177..251, y=143..165 of the capture (75x23); the tests below name pixels inside that box, so
column 0 is x=177 and row 0 is y=143. The same pixels are at 239..313, 422..444 of xpdisplayprop-1x.png.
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


def test_push_button_left_rim_is_e2ddcb_on_rows_5_to_18_one_green_level_under_xp_e2decb(cancel, xp_cancel):
    # Qt rounds 233 x 226 / 255 down to 206 where XP rounds it up, so the rim that is exact over the Turn Off band
    # and the tab page (the next test) is one level of green short here.
    assert {tuple(pixel) for pixel in xp_cancel[5:19, 0].tolist()} == {(0xE2, 0xDE, 0xCB)}
    assert {tuple(pixel) for pixel in cancel[5:19, 0].tolist()} == {(0xE2, 0xDD, 0xCB)}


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


@pytest.mark.parametrize(
    ("window", "top", "left", "right", "bottom"),
    [
        # Cancel in tests/references/themes/winxp/run.png: 214,143 then 177,154, 251,154 and 214,165.
        ("#ECE9D8", "#E0DCC9", "#E2DECB", "#F0EEE0", "#F8F7F0"),
        # Cancel on the Turn Off band, tests/references/xpshutdowndialog.png: 255,168 then 243,178, 302,178, 255,187.
        ("#003399", "#133D92", "#113C94", "#375FAF", "#9DB1D8"),
        # Apply on the tab page, tests/references/xpdisplayprop-1x.png: 240,381 then 202,392, 290,392 and 240,403.
        ("#F4F3EE", "#E7E5DC", "#E9E6DF", "#F6F6F2", "#FBFAF8"),
    ],
)
def test_push_button_rim_is_the_xp_colour_on_each_side_over_the_window_behind_it(
    qt_app, window, top, left, right, bottom
):
    import chicago95luna
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QStyle, QStyleOptionButton

    style = chicago95luna.LunaStyle()
    option = luna_states.with_palette(QStyleOptionButton(), chicago95luna.luna_palette(), "normal", QRect(0, 0, 60, 20))
    image = luna_states.painted(
        60, 20, lambda painter: style.drawControl(QStyle.CE_PushButtonBevel, option, painter), window
    )

    drawn = [image.pixelColor(x, y).getRgb()[:3] for x, y in ((12, 0), (0, 10), (59, 10), (12, 19))]
    native = [QColor(colour).getRgb()[:3] for colour in (top, left, right, bottom)]

    left_over_the_dialog_face = (0xE2, 0xDD, 0xCB)
    assert drawn == [native[0], left_over_the_dialog_face if window == "#ECE9D8" else native[1], *native[2:]]


@pytest.mark.parametrize(
    ("file", "left", "row"),
    [("themes/winxp/run.png", 177, 153), ("themes/winxp/run.png", 258, 153), ("xpdisplayprop-1x.png", 239, 432)],
    ids=["Run Cancel", "Run Browse", "Display Properties Cancel"],
)
def test_face_at_row_10_goes_from_f5f5f1_to_f4f4f0_then_f3f3ef_efeee8_e9e6e0(cancel, file, left, row):
    columns = [2, 3, 5, 70, 71, 72]
    with Image.open(REFERENCES / file) as capture:
        image = capture.convert("RGB")
        native = [image.getpixel((left + x, row)) for x in columns]

    assert (
        [tuple(pixel) for pixel in cancel[10, columns]]
        == native
        == [(245, 245, 241), (245, 245, 241), (244, 244, 240), (243, 243, 239), (239, 238, 232), (233, 230, 224)]
    )
