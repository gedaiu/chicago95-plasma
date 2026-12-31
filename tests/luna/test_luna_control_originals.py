"""Luna's own control bitmaps at 100% scale: their parts, how they stretch, and that no other scale picks them."""

from functools import partial

import chicago95luna as luna
import chicago95lunagtk96 as gtk96
import chicago95lunaoriginals as originals
import gtk_tree
import numpy as np
import pytest
from aero_originals import split as originals_split
from conftest import REPO
from PIL import Image
from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter
from PySide6.QtWidgets import (
    QDialog,
    QGroupBox,
    QPushButton,
    QScrollBar,
    QSlider,
    QStyle,
    QStyleOptionButton,
    QStyleOptionSlider,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from reference import qimage_to_pil


def drawn(paint, width, height, ratio=1):
    image = QImage(width * ratio, height * ratio, QImage.Format_RGB32)
    image.setDevicePixelRatio(ratio)
    image.fill(Qt.white)
    with QPainter(image) as painter:
        paint(painter)
    return np.asarray(qimage_to_pil(image).convert("RGB")).astype(int)


def on_white(rows):
    pixels = np.array(rows).astype(float)
    alpha = pixels[..., 3:] / 255
    return np.rint(pixels[..., :3] * alpha).astype(int) + np.rint(255 * (1 - alpha)).astype(int)


def test_refuses_the_sixth_frame_of_the_five_a_button_has():
    with pytest.raises(IndexError, match="button has 5 frames"):
        originals.frame("button", 5)


@pytest.mark.parametrize("name", sorted(originals.PARTS))
def test_every_part_has_its_frames_and_a_middle(name):
    part = originals.PARTS[name]
    with Image.open(originals.FOLDER / f"{name}.png") as strip:
        width, height = strip.size
    left, right, top, bottom = part.margins

    assert height % part.frames == 0
    assert (width > left + right or not left, height // part.frames > top + bottom or not top) == (True, True)


def test_every_committed_control_picture_belongs_to_a_part():
    assert {path.stem for path in originals.FOLDER.iterdir()} == set(originals.PARTS)


@pytest.mark.parametrize(
    ("wanted", "tiled", "expected"),
    [
        (6, False, [0, 2, 3, 4, 5, 9]),
        (8, False, [0, 2, 2, 3, 4, 4, 5, 9]),
        (8, True, [0, 2, 3, 4, 5, 2, 3, 9]),
        (2, False, [0, 9]),
    ],
)
def test_middle_lines_2_to_5_repeat_between_the_ends(wanted, tiled, expected):
    native = [0, 2, 3, 4, 5, 9]

    assert [native[line] for line in originals.lines_shown(len(native), 1, 1, wanted, tiled)] == expected


def test_column_between_two_takes_the_later_and_row_the_earlier():
    assert originals.lines_shown(4, 1, 1, 5, False, tie=1) == [0, 1, 2, 2, 3]
    assert originals.lines_shown(4, 1, 1, 5, False) == [0, 1, 1, 2, 3]


def test_see_through_edge_over_the_window_colour_is_the_level_windows_shows(qt_app):
    def paint(painter):
        painter.fillRect(0, 0, 83, 24, QColor("#ECE9D8"))
        originals.paint(painter, QRect(0, 0, 83, 24), "button", 0)

    assert drawn(paint, 83, 24)[3, 0].tolist() == [226, 222, 203]


def test_track_bar_thumb_is_transparent_beside_its_point():
    assert [originals.frame("slider-thumb", 0)[20][column][3] for column in (0, 5, 10)] == [0, 255, 0]


def test_box_of_3_pixels_squeezes_a_button_of_20():
    assert originals.lines_shown(20, 8, 8, 3, False) == [3, 9, 16]


@pytest.mark.parametrize("size", [(83, 24), (75, 23), (160, 40)])
@pytest.mark.parametrize("state", range(5))
def test_painted_button_is_the_stretched_bitmap(qt_app, size, state):
    actual = drawn(lambda painter: originals.paint(painter, QRect(0, 0, *size), "button", state), *size)

    assert np.abs(actual - on_white(originals.sized("button", state, *size))).max() <= 1


def push_button(width=83, height=24):
    option = QStyleOptionButton()
    option.rect = QRect(0, 0, width, height)
    option.state = QStyle.State_Enabled
    return option


def test_qt_button_is_the_bitmap_at_100_percent_only(qt_app):
    option = push_button()
    small = drawn(lambda painter: luna.paint_push_button(painter, option), 83, 24)
    large = drawn(lambda painter: luna.paint_push_button(painter, option), 83, 24, 2)
    bitmap = on_white(originals.sized("button", 0, 83, 24))

    assert np.abs(small - bitmap).max() <= 1
    assert np.abs(large - bitmap.repeat(2, axis=0).repeat(2, axis=1)).max() > 1


@pytest.mark.parametrize("gtk3", [True, False])
def test_gtk_button_picks_the_bitmap_at_100_percent_and_the_drawing_above(gtk3, tmp_path):
    sheet = gtk96.luna_gtk96_controls_css(tmp_path, gtk3=gtk3)
    button = sheet.partition(f"{gtk96.PUSH_BUTTON} {{")[2].partition("}\n")[0]
    images = originals_split(button.partition("background-image: ")[2].partition(";\n")[0], ",")
    choices = [originals_split(image[len("-gtk-scaled(") : -1], ",") for image in images if "-gtk-scaled(" in image]

    assert {len(choice) for choice in choices} == {2}
    assert [".svg" in above or "svg+xml" in above for _, above in choices[:9]] == [True] * 9
    assert any("png" in at_100 for at_100, _ in choices[9:])


@pytest.mark.parametrize("expanded", [True, False])
def test_gtk3_tree_box_is_the_bitmap_at_100_percent(expanded):
    cairo = pytest.importorskip("cairo")
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, 9, 9)
    context = cairo.Context(surface)
    context.set_source_rgb(1, 1, 1)
    context.paint()
    gtk_tree.paint_original_expander(context, originals, 0, 0, expanded)
    surface.flush()
    painted = np.ndarray((9, 9, 4), np.uint8, surface.get_data())[..., 2::-1].astype(int)

    assert np.abs(painted - on_white(originals.frame("tree-expander", int(expanded)))).max() <= 1


def scroll_bar_pixels(*, enabled):
    bar = QScrollBar(Qt.Vertical)
    bar.setStyle(luna.LunaStyle())
    bar.setRange(0, 0)
    bar.setEnabled(enabled)
    bar.resize(17, 100)
    return np.asarray(qimage_to_pil(bar.grab().toImage()).convert("RGB")).astype(int)


@pytest.mark.parametrize(("enabled", "state"), [(True, 0), (False, 3)])
def test_track_with_nothing_to_scroll_is_grey_only_in_a_disabled_bar(qt_app, enabled, state):
    track = on_white(originals.sized("scroll-track-upright", state, 17, 1))[0]

    assert np.array_equal(scroll_bar_pixels(enabled=enabled)[50], track)


def test_drop_tile_of_15_by_17_shows_the_bitmap_inside_its_white_ring(qt_app):
    tile = drawn(lambda painter: luna.paint_drop_tile(painter, QRect(0, 0, 15, 17), "normal"), 15, 17)
    bitmap = on_white(originals.sized("combo-button", 0, 17, 19))[1:-1, 1:-1]
    beside_the_arrow = np.s_[:, [0, 1, 13, 14]]

    assert np.abs(tile[beside_the_arrow] - bitmap[beside_the_arrow]).max() <= 1


@pytest.mark.parametrize(("prefix", "state"), [("decoration-", 0), ("decoration-inactive-", 1)])
def test_sample_window_of_display_properties_wears_xps_title_and_borders(qt_app, prefix, state):
    from chicago95lunacontrolpanel import APPEARANCE_SAMPLE_96, LunaSheetSample

    sample = LunaSheetSample(APPEARANCE_SAMPLE_96)
    frame = drawn(lambda painter: sample.window(painter, QRect(0, 0, 217, 127), "", prefix, 3), 217, 127)
    expected = {
        # Left of the title's buttons.
        "frame-title": (np.s_[:30, :140], (217, 30)),
        "frame-left": (np.s_[30:123, :4], (4, 93)),
        "frame-right": (np.s_[30:123, 213:], (4, 93)),
        "frame-bottom": (np.s_[123:, :], (217, 4)),
    }

    for name, (place, size) in expected.items():
        original = on_white(originals.sized(name, state, *size))[:, : frame[place].shape[1]]
        assert np.abs(frame[place] - original).max() <= 1, name


def test_page_of_a_dialog_keeps_the_panes_own_two_columns_before_its_texture(qt_app):
    size = 200, 300

    def tab_page(dialog_texture):
        paint = partial(luna.paint_original_tab_page, rect=QRect(0, 0, *size), dialog_texture=dialog_texture)
        return drawn(paint, *size)

    page, pane = tab_page(True), tab_page(False)

    assert (page[:, :4] == pane[:, :4]).all()
    assert (page[100:200, 4:190] != pane[100:200, 4:190]).any()


def test_sample_windows_title_is_smoothed_in_grey_without_coloured_fringes(qt_app):
    from chicago95lunacontrolpanel import LunaSheetSample

    image = QImage(110, 22, QImage.Format_RGB32)
    with QPainter(image) as painter:
        LunaSheetSample.caption(painter, QPoint(4, 16), "Active Window", True)
        strategy = painter.font().styleStrategy()

    assert strategy == QFont.PreferAntialias | QFont.NoSubpixelAntialias


def test_sample_message_box_has_the_three_pixel_borders_the_guest_shows(qt_app):
    from chicago95lunacontrolpanel import APPEARANCE_SAMPLE_96, LunaSheetSample

    sample = drawn(LunaSheetSample(APPEARANCE_SAMPLE_96).paint_sample, 357, 195)
    left, top, width, height = APPEARANCE_SAMPLE_96.message.getRect()
    row, column = top + 50, left + 70
    borders = [
        sample[row, left : left + 3],
        sample[row, left + width - 3 : left + width],
        sample[top + height - 3 : top + height, column],
    ]
    measured = [
        [(0x08, 0x31, 0xD9), (0x16, 0x6A, 0xEE), (0x08, 0x55, 0xDD)],
        [(0x00, 0x3E, 0xDC), (0x00, 0x1E, 0xA1), (0x00, 0x13, 0x8C)],
        [(0x00, 0x48, 0xF1), (0x00, 0x1E, 0xA0), (0x00, 0x13, 0x8C)],
    ]

    assert np.abs(np.array(borders) - np.array(measured)).max() <= 2


@pytest.mark.parametrize(("popup", "height"), [("programs", 364), ("recent", 23)])
def test_start_menu_popup_edge_is_within_two_levels_of_the_guests(qt_app, popup, height):
    with Image.open(REPO.parent / f"tests/references/themes/winxp/start-menu/{popup}-popup.png") as capture:
        native = np.asarray(capture.convert("RGB")).astype(int)
    edge = drawn(lambda painter: luna.paint_start_menu_popup(painter, QRect(0, 0, 120, height)), 120, height)

    assert np.abs(edge[: len(native), :5] - native).max() <= 2
    assert (edge[10, 5:7] == [(51, 130, 232), (255, 255, 255)]).all()


def test_button_on_a_dialogs_page_lets_the_pages_own_colour_through_its_rim(qt_app, luna_look):
    dialog = QDialog()
    tabs = QTabWidget(dialog)
    QVBoxLayout(dialog).addWidget(tabs)
    page = QWidget()
    button = QPushButton("", page)
    button.setAutoDefault(False)
    button.setGeometry(10, 60, 83, 24)
    tabs.addTab(page, "Settings")
    dialog.resize(200, 300)
    dialog.grab()
    place = QRect(button.mapTo(dialog, QPoint()), button.size())

    def middle_row():
        row = np.asarray(qimage_to_pil(dialog.grab().toImage()).convert("RGB")).astype(int)[place.center().y()]
        return row[place.left() : place.left() + 3]

    shown = middle_row()
    button.hide()
    page_levels = middle_row()
    rim = np.array(originals.sized("button", 0, 83, 24))[place.height() // 2 - 1, :3]
    expected = np.rint(rim[:, :3] * rim[:, 3:] / 255) + np.rint(page_levels * (255 - rim[:, 3:]) / 255)

    assert (shown == expected).all()


def test_track_bars_focus_dots_invert_what_is_under_them(qt_app, luna_look):
    slider = QSlider(Qt.Horizontal)
    slider.resize(100, 30)
    slider.setProperty("showTrackbarFocus", True)
    option = QStyleOptionSlider()
    option.initFrom(slider)
    option.orientation = Qt.Horizontal
    option.subControls = QStyle.SC_SliderGroove
    option.state |= QStyle.State_HasFocus

    def paint(painter):
        painter.fillRect(0, 0, 50, 30, QColor(10, 20, 30))
        slider.style().drawComplexControl(QStyle.CC_Slider, option, painter, slider)

    top = drawn(paint, 100, 30)[0]

    assert (top[1:48:2] == (245, 235, 225)).all()
    assert (top[51:99:2] == (0, 0, 0)).all()


@pytest.mark.parametrize("window", [QDialog, QWidget])
def test_only_a_dialogs_group_title_stands_on_the_page_texture_moved_three_pixels(qt_app, luna_look, window):
    top = window()
    tabs = QTabWidget(top)
    QVBoxLayout(top).addWidget(tabs)
    page = QWidget()
    group = QGroupBox("Colours", page)
    group.setGeometry(10, 60, 150, 100)
    tabs.addTab(page, "Settings")
    top.resize(200, 300)

    def shown_levels():
        return np.asarray(qimage_to_pil(top.grab().toImage()).convert("RGB")).astype(int)

    shown = shown_levels()
    group.hide()
    page_alone = shown_levels()
    label = QRect(group.mapTo(top, QPoint(9, 0)), QSize(20, 2))
    rows, columns = (
        np.r_[label.top() : label.top() + 2, label.top() + 13 : label.top() + 15],
        np.arange(label.left(), label.left() + 20),
    )
    moved = 3 if window is QDialog else 0

    assert (shown[rows][:, columns] == page_alone[rows][:, columns - moved]).all()
