"""The Luna Start menu's 96-DPI layout against the installed XP SP3 guest's capture, themes/winxp/start-menu.png.

The capture is the root menu at (0, 93) of the 800x600 desktop, 380x477. Its right column has eleven rows at pitch 30.
"""

import importlib.util
import sys

import numpy as np
import pytest
from conftest import REPO
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from reference import qimage_to_pil, screenshot

sys.path.insert(0, str(REPO / "luna/lib"))
spec = importlib.util.spec_from_file_location("chicago95lunamenu", REPO / "luna/lib/chicago95lunamenu.py")
lunamenu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lunamenu)

RTM_PROGRAMS = [
    ("Internet Explorer", ["WebBrowser"]),
    ("Outlook Express", ["Email"]),
    ("MSN Explorer", []),
    ("Windows Media Player", []),
    ("Windows Movie Maker", []),
    ("Tour Windows XP", []),
    ("Files and Settings Transfer Wizard", []),
]
WHITE = (255, 255, 255)
HEADER_BLUE_AT_ROW_32 = (29, 111, 214)


def blank_icon(_item):
    pixmap = QPixmap(32, 32)
    pixmap.fill(QColor(0, 0, 0, 0))
    return QIcon(pixmap)


@pytest.fixture(autouse=True)
def menus_deleted(qt_app):
    """A menu left for the collector crashed Qt when a later test changed the application style."""
    yield
    for widget in QApplication.topLevelWidgets():
        widget.close()
        widget.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)


@pytest.fixture(scope="module")
def sp3():
    return np.asarray(screenshot("xp-sp3-start-menu"))


@pytest.fixture
def ours_menu(qt_app):
    apps = [
        {"name": name, "icon": name, "categories": categories, "path": f"/apps/{index}.desktop"}
        for index, (name, categories) in enumerate(RTM_PROGRAMS)
    ]
    return lunamenu.LunaMenu(apps, [], lambda _item: None, blank_icon, None, None, user_name="Nathan")


@pytest.fixture
def ours(ours_menu):
    return np.asarray(qimage_to_pil(ours_menu.grab().toImage()).convert("RGB"))


def differing(ours, native, box):
    left, top, right, bottom = box
    return int((ours[top:bottom, left:right] != native[top:bottom, left:right]).any(axis=2).sum())


def further_off_than(levels, ours, native, boxes):
    """How many pixels of the boxes are more than `levels` off the capture in any channel."""
    off = np.abs(ours.astype(int) - native).max(axis=2) > levels
    return sum(int(off[top:bottom, left:right].sum()) for left, top, right, bottom in boxes)


def ink_columns(image, box, is_ink):
    left, top, right, bottom = box
    columns = np.flatnonzero(is_ink(image[top:bottom, left:right].astype(int)).any(axis=0))
    return (left + int(columns[0]), left + int(columns[-1]))


def warm(pixels):
    return (pixels[..., 0] > 150) & (pixels[..., 2] < 150)


def not_white(pixels):
    return (pixels != 255).any(axis=2)


def test_pinned_titles_and_subtitles_equal_the_rtm_capture_pixel_for_pixel(ours, sp3):
    assert differing(ours, sp3, (46, 66, 190, 154)) == 0


def test_all_programs_arrow_spans_columns_129_to_144_as_in_both_captures(ours, sp3):
    box = (120, 404, 189, 434)
    assert [ink_columns(image, box, not_white) for image in (ours, sp3)] == [(129, 144)] * 2


SP3_RIGHT_ROWS = {
    "My Documents": 70,
    "My Recent Documents": 100,
    "My Pictures": 130,
    "My Music": 160,
    "My Computer": 190,
    "Control Panel": 228,
    "Set Program Access and Defaults": 258,
    "Printers and Faxes": 288,
    "Help and Support": 326,
    "Search": 356,
    "Run...": 386,
}
SP3_MNEMONIC_UNDERLINE = 20  # rows below a row's top: the capture underlines its mnemonics there, we draw none
RIGHT_COLUMN_FILL = (211, 229, 250)


def test_right_column_lists_the_sp3_captures_eleven_rows_from_row_70_at_pitch_30_in_its_three_groups(qt_app):
    menu = lunamenu.LunaMenu([], [], lambda _item: None, blank_icon, None, None, user_name="Nathan")
    rows = {row.text: row.rect.top() for row in menu.rows if row.look is lunamenu.RIGHT_LOOK}
    assert list(rows.items()) == list(SP3_RIGHT_ROWS.items())


@pytest.mark.parametrize("top", SP3_RIGHT_ROWS.values(), ids=SP3_RIGHT_ROWS.keys())
def test_right_column_title_and_submenu_arrow_equal_the_sp3_capture_pixel_for_pixel_off_the_underline_row(
    ours, sp3, top
):
    underline = top + SP3_MNEMONIC_UNDERLINE
    above, below = (226, top, 372, underline), (226, underline + 1, 372, top + 30)
    assert differing(ours, sp3, above) + differing(ours, sp3, below) == 0


def test_set_program_access_and_defaults_wraps_onto_ink_rows_262_to_272_and_275_to_283_like_the_sp3_capture(ours, sp3):
    def ink_rows(image):
        return np.flatnonzero((image[258:288, 226:372] != RIGHT_COLUMN_FILL).any(axis=(1, 2))).tolist()

    assert ink_rows(ours) == ink_rows(sp3) == [*range(4, 15), *range(17, 26)]


def test_right_column_icons_are_24_pixels_at_column_198_three_rows_below_each_row_top_like_the_sp3_capture(qt_app, sp3):
    menu = lunamenu.LunaMenu([], [], lambda _item: None, blank_icon, None, None, user_name="Nathan")
    look = lunamenu.RIGHT_LOOK
    icons = [
        (row.rect.left() + look.icon_offset.x(), row.rect.top() + look.icon_offset.y(), look.icon_size.height())
        for row in menu.rows
        if row.look is look
    ]
    art_filling_its_box = [
        top for title, top in SP3_RIGHT_ROWS.items() if title not in ("Set Program Access and Defaults", "Run...")
    ]
    native_art_rows = [
        np.flatnonzero((sp3[top : top + 30, 192:225] != RIGHT_COLUMN_FILL).any(axis=(1, 2)))[[0, -1]].tolist()
        for top in art_filling_its_box
    ]
    assert (icons, native_art_rows) == ([(198, top + 3, 24) for top in SP3_RIGHT_ROWS.values()], [[3, 26]] * 9)


def test_right_separator_rows_225_226_323_324_follow_the_sp3_bitmap_within_2_levels(ours, sp3):
    rows = [225, 226, 323, 324]
    assert int(np.abs(ours[rows, 191:372].astype(int) - sp3[rows, 191:372].astype(int)).max()) <= 2


def test_right_column_is_plain_d3e5fa_from_row_416_to_435_below_run_like_the_sp3_capture(ours, sp3):
    assert differing(ours, sp3, (192, 416, 372, 436)) == 0


def test_footer_titles_cast_no_shadow_darker_than_the_footer_gradient(ours, sp3):
    darkest = [int(image[447:464, 200:372].astype(int).sum(axis=2).min()) for image in (ours, sp3)]
    assert darkest[0] >= darkest[1]


def test_footer_icons_start_at_columns_176_and_251_as_in_both_captures(qt_app, sp3):
    def red_icon(_item):
        pixmap = QPixmap(24, 24)
        pixmap.fill(QColor("#FF0000"))
        return QIcon(pixmap)

    menu = lunamenu.LunaMenu([], [], lambda _item: None, red_icon, None, None, user_name="Nathan")
    footer = [row.rect.left() for row in menu.rows if row.look is lunamenu.FOOTER_LOOK]
    native = [ink_columns(sp3, box, warm)[0] - 1 for box in ((170, 444, 210, 468), (245, 444, 280, 468))]
    assert [footer, native] == [[176, 251]] * 2


def test_left_separator_rows_155_and_400_follow_the_sp3_bitmap_within_2_levels(ours, sp3):
    rows = [155, 156, 400, 401]
    assert int(np.abs(ours[rows, 2:190].astype(int) - sp3[rows, 2:190].astype(int)).max()) <= 2


def test_avatar_frame_casts_the_captures_shadow_to_its_right_and_below(ours, sp3):
    points = [(59, 32), (60, 32), (61, 32), (62, 32), (30, 58), (30, 59), (30, 60), (30, 61)]
    worst = max(int(np.abs(ours[y, x].astype(int) - sp3[y, x].astype(int)).max()) for x, y in points)
    assert worst <= 6


def test_header_gradient_stays_within_1_level_of_the_capture_below_its_bevel_at_column_200(ours, sp3):
    assert int(np.abs(ours[3:63, 200].astype(int) - sp3[3:63, 200].astype(int)).max()) <= 1


def test_footer_gradient_stays_within_3_levels_of_the_capture_whose_row_441_bumps_3_above_its_neighbours(ours, sp3):
    assert int(np.abs(ours[437:477, 100].astype(int) - sp3[437:477, 100].astype(int)).max()) <= 3


def test_orange_rule_rows_keep_the_frame_lines_1854c2_90a3d9_396fc2_and_2657b8_at_columns_0_1_378_379(ours, sp3):
    columns = [0, 1, 378, 379]
    assert int(np.abs(ours[64:66][:, columns].astype(int) - sp3[64:66][:, columns].astype(int)).max()) <= 1


def test_right_column_fade_is_c5daf4_b8d0ee_a6c2e6_on_columns_375_to_377_like_the_capture(ours, sp3):
    assert (
        ours[200, 375:378].tolist() == sp3[200, 375:378].tolist() == [[197, 218, 244], [184, 208, 238], [166, 194, 230]]
    )


def test_header_right_shade_reaches_column_378_within_9_levels_of_the_capture(ours, sp3):
    assert int(np.abs(ours[5:63, 378].astype(int) - sp3[5:63, 378].astype(int)).max()) <= 9


@pytest.mark.parametrize("column", [1, 378, 379])
def test_footer_side_lines_darken_downwards_within_8_levels_of_the_capture(ours, sp3, column):
    assert int(np.abs(ours[437:477, column].astype(int) - sp3[437:477, column].astype(int)).max()) <= 8


def test_user_name_is_smoothed_in_grey_levels_without_a_red_fringe_on_the_blue_header(ours, sp3):
    def redder_than_blue(image):
        name = image[14:50, 62:160].astype(int)
        return int((name[..., 0] > name[..., 2]).sum())

    assert [redder_than_blue(ours), redder_than_blue(sp3)] == [0, 0]


def test_orange_rule_row_64_leaves_at_most_10_pixels_more_than_2_levels_off_the_capture(ours, sp3):
    off = np.abs(ours[64, 2:378].astype(int) - sp3[64, 2:378].astype(int)).max(axis=1)
    assert int((off > 2).sum()) <= 10


def test_right_column_fade_is_cfe2f8_on_column_374_like_the_capture(ours, sp3):
    assert ours[200, 374].tolist() == sp3[200, 374].tolist() == [207, 226, 248]


def test_footer_top_line_is_1865cd_under_the_programs_2773d3_under_the_divider_and_1b69ce_under_the_places(ours, sp3):
    columns = [100, 190, 191, 300, 356]
    expected = [[24, 101, 205], [39, 115, 211], [27, 105, 206], [27, 105, 206], [27, 105, 206]]
    assert ours[436, columns].tolist() == sp3[436, columns].tolist() == expected


def test_left_frame_line_turns_738bd0_beside_all_programs_on_rows_407_to_435_like_the_capture(ours, sp3):
    assert ours[400:437, 1].tolist() == sp3[400:437, 1].tolist()


def test_left_separators_second_row_is_fefefe_over_columns_18_to_177_like_the_sp3_capture(ours, sp3):
    assert [ours[row, 2:190].tolist() for row in (156, 401)] == [sp3[row, 2:190].tolist() for row in (156, 401)]


HEADER_LEFT_OF_THE_AVATAR = [(5, 0, 67, 6), (2, 6, 7, 63), (7, 62, 67, 63)]


def test_header_right_shade_starts_at_column_334_and_leaves_at_most_60_pixels_more_than_3_levels_off_the_capture(
    ours, sp3
):
    assert further_off_than(3, ours, sp3, [(320, 4, 379, 63), (320, 0, 375, 4)]) <= 60


def test_header_left_glow_around_the_avatar_leaves_at_most_110_pixels_more_than_3_levels_off_the_capture(ours, sp3):
    assert further_off_than(3, ours, sp3, HEADER_LEFT_OF_THE_AVATAR) <= 110


def test_header_left_line_runs_658ad4_to_7997db_down_column_1_within_2_levels_of_the_capture(ours, sp3):
    assert further_off_than(2, ours, sp3, [(1, 4, 2, 64)]) == 0


def test_header_bottom_row_63_is_1969d0_at_the_left_1b6bd1_in_the_middle_and_1765ca_at_column_378(ours, sp3):
    columns = [2, 36, 45, 200, 347, 360, 378]
    assert ours[63, columns].tolist() == sp3[63, columns].tolist()


def test_header_bottom_row_63_is_within_1_level_of_the_capture_from_column_1_to_378(ours, sp3):
    assert further_off_than(1, ours, sp3, [(1, 63, 379, 64)]) == 0


def test_footer_left_shade_leaves_at_most_700_pixels_more_than_3_levels_off_the_dithered_capture(ours, sp3):
    assert further_off_than(3, ours, sp3, [(2, 437, 52, 477)]) <= 700


def test_footer_left_shade_stays_within_13_levels_of_the_dithered_capture(ours, sp3):
    assert further_off_than(13, ours, sp3, [(2, 437, 52, 477)]) == 0


def test_a_dropped_menu_is_freed_at_once_so_its_icons_never_wait_for_the_collector(qt_app):
    """Rows that held the menu in a cycle left their icons to the collector, which freed a Python icon engine
    before its QIcon and crashed Qt at the next style change."""
    import gc
    import weakref

    gc.disable()
    menu = lunamenu.LunaMenu([], [], lambda _item: None, blank_icon, None, None, user_name="Nathan")
    alive = weakref.ref(menu)
    del menu
    gc.enable()

    assert alive() is None


def test_header_blue_rises_from_1b6dd4_to_2173da_across_rows_30_to_36(ours, sp3):
    expected = [[27 + offset, 109 + offset, 212 + offset] for offset in range(7)]
    assert ours[30:37, 200].tolist() == sp3[30:37, 200].tolist() == expected


def test_header_top_bevel_peaks_at_74abe8_and_falls_to_1a69d2(ours, sp3):
    expected = [[102, 162, 231], [116, 171, 232], [57, 128, 217], [26, 105, 210]]
    assert ours[:4, 200].tolist() == sp3[:4, 200].tolist() == expected


def test_footer_blue_fades_to_176cda_then_1164d1_before_the_bottom_bevel(ours, sp3):
    expected = [[23, 108, 218], [17, 100, 209]]
    assert ours[[465, 472], 100].tolist() == sp3[[465, 472], 100].tolist() == expected


def test_all_programs_arrow_has_a_207420_left_edge_and_00b400_fill_at_its_base(ours, sp3):
    assert ours[411:427, 129].tolist() == sp3[411:427, 129].tolist() == [[32, 116, 32]] * 16
    assert ours[427, 131].tolist() == sp3[427, 131].tolist() == [0, 180, 0]


@pytest.fixture
def menu_with_native_icons(qt_app, startmenu):
    menu = lunamenu.LunaMenu([], [], lambda _item: None, startmenu.luna_icon, None, None, user_name="ref")
    return np.asarray(qimage_to_pil(menu.grab().toImage()).convert("RGB"))


def test_log_off_and_turn_off_top_left_corners_blend_to_4b7ab2_on_footer_blue(menu_with_native_icons, sp3):
    columns = [177, 252]
    assert menu_with_native_icons[444, columns].tolist() == sp3[444, columns].tolist() == [[75, 122, 178]] * 2


def test_help_and_support_question_mark_has_3467cc_and_3467cd_ink(menu_with_native_icons, sp3):
    points = ([338, 344], [208, 210])
    expected = [[52, 103, 204], [52, 103, 205]]
    assert menu_with_native_icons[points].tolist() == sp3[points].tolist() == expected


def test_shadow_below_the_r_in_ref_extends_three_rows_past_the_baseline(menu_with_native_icons, sp3):
    def shadow_rows(image):
        return (37 + np.flatnonzero(image[37:43, 69, 2] < image[37:43, 200, 2])).tolist()

    assert shadow_rows(menu_with_native_icons) == shadow_rows(sp3) == [37, 38, 39]


def test_avatar_frame_top_edge_is_solid_ccd6eb_from_column_13_through_53(ours, sp3):
    def solid_columns(image):
        return np.flatnonzero((image[6, :, :] == [204, 214, 235]).all(axis=1)).tolist()

    assert solid_columns(ours) == solid_columns(sp3) == list(range(13, 54))


def test_most_used_icons_start_162_202_242_282_and_322_rows_down_like_the_sp3_capture(ours_menu):
    look = lunamenu.LEFT_LOOK
    tops = [row.rect.top() + look.icon_offset.y() for row in ours_menu.rows if row.look is look]
    assert tops == [162, 202, 242, 282, 322]


def test_a_menu_opened_with_the_pointer_underlines_no_access_key(ours_menu):
    pointer = np.asarray(qimage_to_pil(ours_menu.grab().toImage()).convert("RGB"))
    assert (pointer[406, 226:236] == RIGHT_COLUMN_FILL).all()


def test_a_pressed_arrow_key_underlines_the_r_of_run_like_the_sp3_capture(ours_menu, sp3):
    QTest.keyClick(ours_menu, Qt.Key_Down)
    keyboard = np.asarray(qimage_to_pil(ours_menu.grab().toImage()).convert("RGB"))

    def underlined(image):
        dark = (image[392:412, 226:240].astype(int).sum(axis=2) < 300).sum(axis=1)
        return int(np.argmax(dark)), int(dark.max())

    assert underlined(keyboard) == underlined(sp3)


@pytest.mark.parametrize(
    ("title", "key"),
    [("My Documents", None), ("My Recent Documents", 10), ("All Programs", 4), ("Turn Off Computer", 1), ("MSN", None)],
)
def test_access_key_index_of_a_title(title, key):
    assert lunamenu.access_key_index(title) == key


@pytest.mark.parametrize(
    ("title", "top", "height"), [("All Programs", 407, 24), ("My Recent Documents", 102, 26), ("My Computer", 192, 26)]
)
def test_the_selection_bar_covers_the_rows_the_guest_highlights(ours_menu, title, top, height):
    (row,) = [row for row in ours_menu.rows if row.text == title]
    bar = lunamenu.highlight_rect(row)
    assert (bar.top(), bar.height()) == (top, height)
