import pytest
from conftest import load_script

from .luna_tools_support import (
    columns_with,
    differing_fraction,
    grab_picture,
    has_classic_bevel,
    hex_rgb,
    reference,
    save_preview,
)

CLIENT_ORIGIN = (3, 29)
CLIENT_SIZE = (341, 154)
BUTTON_ROW = 150
FIELD_ROW = 99
WINDOW_FACE = "#ECE9D8"
TEXT_AND_ICON_MASKS = [(0, 0, 340, 56), (8, 60, 52, 80), (58, 61, 326, 79), (96, 118, 330, 132)]


@pytest.fixture
def luna_run(luna_look):
    dialog = load_script("chicago95-run").RunDialog({"osName": "Windows XP"}, [], [], history=[])
    dialog.show()
    yield dialog
    dialog.close()


@pytest.fixture
def run_picture(luna_run):
    return grab_picture(luna_run)


@pytest.fixture(scope="module")
def xp_run():
    return reference("xprun.png").crop(
        (*CLIENT_ORIGIN, CLIENT_ORIGIN[0] + CLIENT_SIZE[0], CLIENT_ORIGIN[1] + CLIENT_SIZE[1])
    )


def test_luna_run_dialog_is_the_xp_run_client_size(luna_run):
    assert (luna_run.width(), luna_run.height()) == CLIENT_SIZE


def test_luna_run_dialog_draws_no_classic_bevel_or_navy_title(run_picture):
    assert not has_classic_bevel(run_picture)


def test_luna_run_dialog_is_on_the_xp_window_face(run_picture):
    assert run_picture.getpixel((5, 5)) == hex_rgb(WINDOW_FACE)


def test_luna_run_buttons_have_the_xp_border_columns(run_picture, xp_run):
    row = BUTTON_ROW - CLIENT_ORIGIN[1]
    assert columns_with(run_picture, "#003C74", row + 12) == columns_with(xp_run, "#003C74", row + 12)


def test_luna_run_cancel_border_is_solid_on_columns_178_to_244_and_rows_118_to_132_between_its_corners_like_xp(
    run_picture, xp_run
):
    def solid_border(picture):
        rows = [y for y in range(113, 138) if picture.getpixel((175, y)) == hex_rgb("#003C74")]
        return columns_with(picture, "#003C74", 115, 173, 250), rows

    assert solid_border(run_picture) == solid_border(xp_run) == (list(range(178, 245)), list(range(118, 133)))


def test_luna_run_cancel_halo_is_e0dcc9_above_its_left_half_like_xp(run_picture, xp_run):
    above = [(x, 114) for x in range(178, 211)]
    assert (
        {run_picture.getpixel(point) for point in above}
        == {xp_run.getpixel(point) for point in above}
        == {hex_rgb("#E0DCC9")}
    )


def test_luna_run_combo_has_the_xp_field_border_columns(run_picture, xp_run):
    row = FIELD_ROW - CLIENT_ORIGIN[1]
    assert columns_with(run_picture, "#7F9DB9", row - 5) == columns_with(xp_run, "#7F9DB9", row - 5)


def test_luna_run_combo_chevron_has_two_tips_on_row_68_and_its_point_on_row_73_like_xp(run_picture, xp_run):
    ink = hex_rgb("#4D6185")
    button = [(x, y) for y in range(62, 79) for x in range(312, 327)]
    inked = [point for point in button if run_picture.getpixel(point) == ink]

    assert inked == [point for point in button if xp_run.getpixel(point) == ink]
    assert (inked[:2], inked[-1]) == ([(316, 68), (322, 68)], (319, 73))


def test_luna_run_drop_button_fills_xp_15_by_17_cell_from_e1eafe_at_its_top_left_to_aec8f7_at_its_bottom_right(
    run_picture, xp_run
):
    cell = [(x, y) for y in range(62, 79) for x in range(312, 327)]
    # The face's four corners, then the middles of the edge's four sides.
    samples = [(313, 63), (325, 63), (313, 77), (325, 77), (319, 62), (312, 70), (326, 70), (319, 78)]
    furthest = max(
        abs(ours - native)
        for point in samples
        for ours, native in zip(run_picture.getpixel(point), xp_run.getpixel(point), strict=True)
    )

    assert [xp_run.getpixel(point) for point in samples[:4]] == [
        hex_rgb(colour) for colour in ("#E1EAFE", "#BCCEFA", "#B7CBF9", "#AEC8F7")
    ]
    assert ([point for point in cell if run_picture.getpixel(point) == (255, 255, 255)], furthest <= 6) == ([], True)


def test_luna_run_dialog_matches_xprun_outside_text_and_icon(run_picture, xp_run):
    save_preview("run", run_picture, xp_run)
    assert differing_fraction(run_picture, xp_run, TEXT_AND_ICON_MASKS) < 0.05


def test_luna_run_dialog_keeps_the_classic_outline_hidden(luna_run):
    assert not luna_run.outline.isVisible()


def test_open_and_browse_gain_an_underline_on_alt_and_lose_it_when_run_reopens(qt_app, luna_run):
    from PIL import ImageChops
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QCursor
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QLabel

    QCursor.setPos(luna_run.mapToGlobal(luna_run.rect().bottomRight()))
    qt_app.processEvents()
    label = next(label for label in luna_run.findChildren(QLabel) if label.buddy() is luna_run.field)
    browse = luna_run.buttons["&Browse..."]

    def captions():
        return [grab_picture(control) for control in (label, browse)]

    hidden = captions()
    QTest.keyPress(luna_run, Qt.Key_Alt)
    visible = captions()
    QTest.keyRelease(luna_run, Qt.Key_Alt)
    native = reference("themes/winxp/run.png")
    for before, after, box in zip(hidden, visible, [(14, 104, 22, 105), (272, 160, 278, 161)], strict=True):
        changed = ImageChops.difference(before, after).getbbox()
        assert changed is not None
        assert changed[3] - changed[1] == 1
        assert before.crop(changed).getextrema() == native.crop(box).getextrema()
    assert captions() == visible
    luna_run.close()
    luna_run.show()
    luna_run.activateWindow()
    qt_app.processEvents()
    assert captions() == hidden
    browse.setFocus()
    QTest.keyPress(luna_run, Qt.Key_O, Qt.AltModifier)
    QTest.keyRelease(luna_run, Qt.Key_O, Qt.AltModifier)
    assert luna_run.field.hasFocus()


def test_group_title_matches_plain_options_until_alt(luna_look):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QDialog, QGroupBox

    dialog = QDialog()
    group = QGroupBox("Options", dialog)
    dialog.show()
    plain = grab_picture(group)
    group.setTitle("&Options")
    assert grab_picture(group) == plain
    QTest.keyPress(dialog, Qt.Key_Alt)
    QTest.keyRelease(dialog, Qt.Key_Alt)
    assert grab_picture(group) != plain
