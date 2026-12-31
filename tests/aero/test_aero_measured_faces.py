"""Drawn control faces at 100%, row by row against the colours measured on the Windows 7 widget gallery."""

import io
import re
from base64 import b64decode

import aero_gtk96
import aero_originals as originals
import aero_qt96
import gtk_tree
import numpy as np
import pytest
from PIL import Image
from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QImage, QPainter

MENU_ROWS = (
    "fefeff fcfdfe f6f8fc f2f5fa eff2f9 e8ecf6 e5eaf5 d4dbed d4dbee d6ddef d7def0 d9dff0 dae0f1 dce2f3 dee3f3 dfe4f4"
    " e0e5f5 e1e6f6 b6bccc"
).split()
MENU_EDGE_ROWS = (
    "fefeff fdfefe fafbfd f8fafc f7f8fc f3f5fa f2f4fa e9ecf6 e9ecf6 eaedf7 eaeef7 ebeef7 eceff8 edf0f9 eef1f9 eef1f9"
    " eff2fa f0f2fa b6bccc"
).split()
WHITE = ["ffffff"] * 9
HEADER_END = ["d5d5d5", "fbfbfb"]
HEADER_FACE_ROWS = [
    *WHITE,
    *"f7f8fa f7f8fa f6f7f9 f6f7f9 f6f7f9 f5f6f8 f5f6f8 f4f5f7 f3f4f6 f3f4f6 f2f3f5 f1f2f4 f1f2f4".split(),
    *HEADER_END,
]
HEADER_LEADING_ROWS = [
    *WHITE,
    *"fbfbfc fbfbfc fafbfc fafbfc fafbfc fafafb fafafb f9fafb f8f9fa f8f9fa f8f8fa f7f8f9 f7f8f9".split(),
    *HEADER_END,
]
HEADER_TRAILING_ROWS = [
    *WHITE,
    *"fcfcfd fcfcfd fcfcfd fcfcfd fdfdfd fcfdfd fcfdfd fcfcfd fcfcfd fcfcfd fcfcfc fbfcfc fbfcfc".split(),
    *HEADER_END,
]
HEADER_DIVIDER_ROWS = (
    "f2f2f2 f2f2f2 f2f2f2 f1f1f1 f1f1f1 f1f1f1 f0f0f0 f0f0f0 efefef e7e8ea e7e8e9 e5e6e7 e5e6e7 e4e5e6 e3e4e6 e3e4e6"
    " e1e2e4 e0e1e3 e0e1e3 dfe0e2 dedfe1 dedfe1 d5d5d5 fafafa"
).split()
FILLER_DIVIDER_ROWS = (
    "f2f2f2 f2f2f2 f2f2f2 f1f1f1 f0f0f0 f0f0f0 efefef efefef efefef e5e6e7 e5e6e7 e4e5e6 e5e6e7 e4e5e6 e3e4e6 e3e4e6"
    " e1e2e4 e0e1e3 e0e1e3 dfe0e2 dedfe1 dedfe1 d5d5d5 fafafa"
).split()
FILLER_LIGHT_ROWS = [
    *WHITE[:7],
    *"fcfcfd fcfcfd fcfcfd fcfcfd fdfdfd fcfcfd fdfdfd fcfdfd fcfdfd fcfcfd fcfcfd fcfcfd fcfcfc fbfcfc fbfcfc".split(),
    *HEADER_END,
]
FILLER_FACE_ROWS = [*WHITE, *["f6f7f9"] * 5, *HEADER_FACE_ROWS[14:]]
SPIN_RIMS = {
    True: "fcfcfc fcfcfc fbfbfb fbfbfb fafafa f9f9f9 f3f3f3 f3f3f3".split(),
    False: "fcfcfc fcfcfc fbfbfb fbfbfb fbfbfb fafafa f9f9f9 f3f3f3".split(),
}
SPIN_FACES = {
    True: "fcfcfc f2f2f2 efefef eeeeee ececec e8e8e8 d1d1d1 f3f3f3".split(),
    False: "fcfcfc f2f2f2 f1f1f1 efefef eeeeee ececec e8e8e8 f3f3f3".split(),
}


def painted(layers, width, height):
    image = QImage(width, height, QImage.Format_RGB32)
    image.fill(QColor("#f0f0f0"))
    with QPainter(image) as painter:
        aero_qt96.paint_box(painter, QRect(0, 0, width, height), layers)
    return image


def colours(image, x, rows):
    return [image.pixelColor(x, y).name()[1:] for y in rows]


@pytest.mark.parametrize(
    ("x", "expected"),
    ((0, MENU_EDGE_ROWS), (1, MENU_ROWS), (98, MENU_ROWS), (99, MENU_EDGE_ROWS)),
    ids=("first-column", "second-column", "last-but-one-column", "last-column"),
)
def test_menu_bar_runs_from_fefeff_to_b6bccc_with_both_edge_columns_lit(qt_app, x, expected):
    assert colours(painted(aero_qt96.menu_glaze(), 100, 19), x, range(19)) == expected


@pytest.mark.parametrize(
    ("x", "expected"),
    ((0, HEADER_LEADING_ROWS), (1, HEADER_FACE_ROWS), (98, HEADER_TRAILING_ROWS), (99, HEADER_DIVIDER_ROWS)),
    ids=("leading-light", "face", "trailing-light", "divider"),
)
def test_report_column_head_has_the_measured_rows(qt_app, x, expected):
    assert colours(painted(aero_qt96.header_button(), 100, 24), x, range(24)) == expected


@pytest.mark.parametrize(
    ("x", "expected"),
    ((0, FILLER_DIVIDER_ROWS), (1, FILLER_LIGHT_ROWS), (2, FILLER_FACE_ROWS), (29, FILLER_FACE_ROWS)),
    ids=("divider", "light", "face", "end"),
)
def test_header_after_the_last_column_has_the_measured_rows(qt_app, x, expected):
    assert colours(painted(aero_qt96.header_filler(), 30, 24), x, range(24)) == expected


@pytest.mark.parametrize("up", (True, False), ids=("up", "down"))
def test_spin_button_has_an_equal_rim_at_both_sides_of_its_face(qt_app, up):
    image = painted(aero_qt96.spin_button("", up), 18, 12)
    rows = range(3, 11) if up else range(1, 9)
    assert {x: colours(image, x, rows) for x in (2, 3, 13, 14)} == {
        2: SPIN_RIMS[up],
        3: SPIN_FACES[up],
        13: SPIN_FACES[up],
        14: SPIN_RIMS[up],
    }


@pytest.mark.parametrize(
    ("state", "inks"),
    (("", ["7085d1", "5f6ea5", "4d5678"]), (":disabled", ["c3c3c5", "9fa0a5", "7c7e84"])),
    ids=("rest", "disabled"),
)
@pytest.mark.parametrize("up", (True, False), ids=("up", "down"))
def test_spin_arrow_darkens_from_its_base_to_its_tip(qt_app, state, inks, up):
    rows = range(7, 4, -1) if up else range(3, 6)
    assert colours(painted(aero_qt96.spin_button(state, up), 18, 12), 8, rows) == inks


@pytest.mark.parametrize("gtk3", (True, False), ids=("gtk3", "gtk4"))
def test_status_bar_opens_with_a_white_line_and_ends_in_a_d7d7d7_one(qt_app, tmp_path, gtk3):
    sheet = aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=gtk3)
    body = re.search(r"[\n}]\.statusbar[^{]*\{([^}]+background-image[^}]+)\}", sheet).group(1)
    image = painted(dict(re.findall(r"([\w-]+): (.+);", body)), 40, 20)
    face = ["919191", "ffffff", *["f1eded"] * 17, "ffffff"]
    assert {x: colours(image, x, range(20)) for x in (0, 1, 38, 39)} == {
        0: ["919191", *["ffffff"] * 19],
        1: face,
        38: face,
        39: ["919191", "ffffff", *["d7d7d7"] * 17, "ffffff"],
    }


def strip_rows(image):
    contents = b64decode(re.search(r"base64,([^\"]+)", image).group(1))
    column = np.asarray(Image.open(io.BytesIO(contents)).convert("RGB"))[:, 0]
    return [bytes(colour).hex() for colour in column]


def test_gtk4_button_24_pixels_high_takes_the_middle_rows_windows_picks(tmp_path):
    """GTK 4 mixes the colours at a break between two pixels, where Windows picks one of them."""
    middle = originals.split(originals.box("button", 0, 24)["background-image"], ",")[-1]
    shades = "f1 f0 ef ed ec eb dd dd db da d8 d6 d4 d2".split()
    assert strip_rows(middle) == [shade * 3 for shade in shades]
    assert middle in aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=False)
    assert middle not in aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=True)


@pytest.mark.parametrize("expanded", (True, False), ids=("minus", "plus"))
def test_gtk3_tree_box_is_the_theme_bitmap_at_100_percent(expanded):
    cairo = pytest.importorskip("cairo")
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, 13, 13)
    context = cairo.Context(surface)
    context.set_source_rgb(1, 1, 1)
    context.paint()
    gtk_tree.paint_original_expander(context, originals, 2, 2, expanded)
    surface.flush()
    drawn = np.ndarray((13, 13, 4), np.uint8, surface.get_data())[2:11, 2:11, 2::-1]
    frame = np.array(originals.frame("tree-expander", int(expanded)), float)
    over_white = frame[..., :3] * frame[..., 3:] / 255 + 255 - frame[..., 3:]
    assert np.abs(drawn - over_white).max() <= 1


@pytest.mark.parametrize(
    ("gradient", "expected"),
    ((aero_gtk96.MENU_GLAZE, MENU_ROWS[:18]), (aero_gtk96.HEADER_FACE, HEADER_FACE_ROWS[:22])),
    ids=("menu", "header"),
)
def test_gtk4_takes_the_measured_rows_at_100_percent_and_the_gradient_above(tmp_path, gradient, expected):
    sheet = aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=False)
    strip = sheet[: sheet.index(f", {gradient})")].rpartition("-gtk-scaled(")[2]
    assert strip_rows(strip) == expected
    assert sheet.count(gradient) == sheet.count(f"-gtk-scaled({strip}, {gradient})")


def test_smooth_rows_break_only_between_their_parts():
    assert aero_gtk96.through_rows((("#ffffff", 3),), (("#eeeeee", 1), ("#cccccc", 2))) == (
        "linear-gradient(to bottom, #ffffff 0px, #ffffff 3px, #eeeeee 3px, #eeeeee 3.5px, #cccccc 4.5px, #cccccc 6px)"
    )


def test_gtk4_status_pane_ends_between_the_bars_white_rows(tmp_path):
    sheet = aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=False)
    body = re.search(r"\n\.statusbar > \.status-pane:not\(:last-child\) \{([^}]+)\}", sheet).group(1)
    assert "box-shadow: none" in body
    assert "background-position: 100% 2px" in body
    assert "background-size: 1px 17px" in body


def test_gtk3_hovered_button_text_has_no_light_under_it(tmp_path):
    sheet = aero_gtk96.aero_gtk96_controls_css(tmp_path, gtk3=True)
    body = sheet[sheet.index(f"{aero_gtk96.PUSH_BUTTON}:hover, ") :].partition("}")[0]
    assert "text-shadow: none" in body


@pytest.mark.parametrize(
    ("x", "shades"),
    (
        (1, "fc fc fc fb fb fb fa fa fa f6 f6 f6 f5 f4 f4 f3 f3"),
        (2, "fc f2 f2 f1 f0 ef ed ec eb dd db da d8 d4 d2 d1 cf"),
        (36, "fc f2 f2 f1 f0 ef ed ec eb dd db da d8 d4 d2 d1 cf"),
        (37, "fc fc fc fb fb fb fa fa fa f6 f6 f6 f5 f4 f4 f3 f3"),
    ),
    ids=("left-rim", "face", "face-end", "right-rim"),
)
def test_resting_tab_has_the_measured_rows(qt_app, x, shades):
    assert colours(painted(aero_qt96.resting_tab(0, 0), 39, 20), x, range(3, 20)) == [
        shade * 3 for shade in shades.split()
    ]


def test_stretched_rows_place_their_stops_in_shares_of_the_height():
    assert aero_gtk96.through_rows((("#eeeeee", 2),), (("#cccccc", 1), ("#aaaaaa", 1)), stretch=True) == (
        "linear-gradient(to bottom, #eeeeee 0%, #eeeeee 50%, #cccccc 50%, #cccccc 62.5%, #aaaaaa 87.5%, #aaaaaa 100%)"
    )
