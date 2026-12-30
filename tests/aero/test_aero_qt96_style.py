"""Windows 7 controls in Qt at 96 DPI against the colours measured on the VM's widget gallery."""

import aero_gtk4
import aero_gtk96
import aero_qt96
import numpy as np
import pytest
from aero_qt96 import AeroStandardStyle, evaluate_length
from chicago95aerobutton import DefaultPulse
from chicago95ui import AeroDeviceStyle
from conftest import REPO
from PIL import Image
from PySide6.QtCore import QEvent, QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollBar,
    QSlider,
    QSpinBox,
    QStyle,
    QStyleFactory,
    QStyleOptionButton,
    QStyleOptionFrame,
    QStyleOptionSlider,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)
from reference import qimage_to_pil


@pytest.fixture
def style(qt_app):
    return AeroStandardStyle(QStyleFactory.create("Fusion"))


def rendered(widget, style, size, scale=1):
    for part in (widget, *widget.findChildren(QWidget)):
        part.setStyle(style)
    widget.resize(*size)
    widget.setAttribute(Qt.WA_DontShowOnScreen)
    widget.show()
    QApplication.processEvents()
    image = QImage(round(size[0] * scale), round(size[1] * scale), QImage.Format_RGB32)
    image.setDevicePixelRatio(scale)
    image.fill(Qt.white)
    widget.render(image)
    return image


def column(image, x, rows):
    return tuple(image.pixelColor(x, y).name() for y in rows)


def row(image, y, columns):
    return tuple(image.pixelColor(x, y).name() for x in columns)


@pytest.mark.parametrize(
    ("length", "error"), [("", ValueError), ("__import__('os')", ValueError), ("10em", ValueError)]
)
def test_length_outside_the_sheets_own_grammar_is_rejected(length, error):
    with pytest.raises(error):
        evaluate_length(length, 100)


@pytest.mark.parametrize(
    ("length", "expected"),
    [
        ("0", 0),
        ("7px", 7),
        ("100%", 80),
        ("calc(100% - 3px)", 77),
        ("calc(50% + 0.5px)", 40.5),
        ("calc((16px - 100%) * 100)", -6400),
    ],
)
def test_length_of_an_80_pixel_box(length, expected):
    assert evaluate_length(length, 80) == expected


def test_144_dpi_controls_keep_the_device_style_drawing(style):
    boxes = [
        rendered(QComboBox(), each, (120, 24), 1.5) for each in (style, AeroDeviceStyle(QStyleFactory.create("Fusion")))
    ]
    assert boxes[0] == boxes[1]


def test_resting_button_is_707070_over_an_fcfcfc_rim(style):
    image = rendered(QPushButton(), style, (83, 24))
    assert column(image, 40, (1, 2, 3)) == ("#707070", "#fcfcfc", "#f2f2f2")


def test_default_button_glows_30d4ff_and_98e7fd_after_878_ms(style):
    button = QPushButton()
    button.setDefault(True)
    rendered(button, style, (83, 24))
    button.findChild(DefaultPulse).hold(878)
    assert column(rendered(button, style, (83, 24)), 40, (1, 2, 3)) == ("#3c7fb1", "#30d4ff", "#98e7fd")


def test_disabled_check_box_has_no_blue_in_its_mark(style):
    box = QCheckBox()
    box.setChecked(True)
    box.setEnabled(False)
    image = rendered(box, style, (30, 22))
    colours = [image.pixelColor(x, y) for x in range(13) for y in range(4, 17)]
    assert max(colour.blue() - colour.red() for colour in colours) <= 2


def test_spin_box_text_starts_one_column_into_its_editor(style):
    spin = QSpinBox()
    rendered(spin, style, (75, 24))
    editor = spin.findChild(QLineEdit)
    option = QStyleOptionFrame()
    editor.initStyleOption(option)
    contents = style.subElementRect(QStyle.SE_LineEditContents, option, editor)
    assert (contents.left() - option.rect.left(), contents.right()) == (1, option.rect.right())


@pytest.mark.parametrize(
    ("enabled", "corner"),
    ((True, ("#d6d7d9", "#bbbdc2", "#e2e3ea", "#e9ecf0")), (False, ("#d2d2d2", "#afafaf", "#afafaf", "#e3e3e3"))),
    ids=("enabled", "disabled"),
)
def test_spin_box_corner_has_the_pixels_of_the_text_field_bitmap(style, enabled, corner):
    spin = QSpinBox()
    spin.setPalette(QPalette(QColor("#f0f0f0")))
    spin.setEnabled(enabled)
    image = rendered(spin, style, (75, 24))
    assert tuple(image.pixelColor(x, y).name() for y in (0, 1) for x in (0, 1)) == corner


def test_spin_arrows_run_from_434b6a_at_the_tip_to_blue(style):
    image = rendered(QSpinBox(), style, (75, 24))
    ink = [image.pixelColor(x, y) for y in range(5, 9) for x in range(60, 70)]
    marks = [colour for colour in ink if colour.lightness() < 170]
    assert max(colour.blue() - colour.red() for colour in marks) > 50
    assert marks[0].lightness() < marks[-1].lightness()


def test_horizontal_scroll_thumb_covers_columns_46_to_65_at_a_value_of_25(style):
    bar = QScrollBar(Qt.Horizontal)
    bar.setRange(0, 80)
    bar.setPageStep(20)
    bar.setValue(25)
    image = rendered(bar, style, (146, 18))
    assert [image.pixelColor(x, 9).name() for x in (46, 65)] == ["#979797", "#9b9b9b"]
    assert not {image.pixelColor(x, 9).name() for x in (45, 66)} & {"#979797", "#9b9b9b"}


@pytest.mark.parametrize(("orientation", "size"), [(Qt.Horizontal, (146, 18)), (Qt.Vertical, (18, 104))])
def test_disabled_scroll_bar_draws_no_thumb(style, orientation, size):
    bars = []
    for value in (0, 80):
        bar = QScrollBar(orientation)
        bar.setRange(0, 80)
        bar.setValue(value)
        bar.setEnabled(False)
        bars.append(rendered(bar, style, size))
    assert bars[0] == bars[1]


def test_vertical_slider_starts_at_its_top_when_its_appearance_is_inverted(style):
    slider = QSlider(Qt.Vertical)
    slider.setInvertedAppearance(True)
    slider.setRange(0, 100)
    slider.resize(30, 104)
    option = QStyleOptionSlider()
    slider.initStyleOption(option)
    handle = style.subControlRect(QStyle.CC_Slider, option, QStyle.SC_SliderHandle, slider)
    assert handle == QRect(2, 8, 19, 11)


def test_tab_labels_are_never_elided(style):
    tabs = QTabWidget()
    for title in ("General", "Details"):
        tabs.addTab(QWidget(), title)
    bar = tabs.tabBar()
    rendered(tabs, style, (173, 62))
    assert [bar.tabRect(i).width() - bar.fontMetrics().horizontalAdvance(bar.tabText(i)) for i in (0, 1)] == [14, 14]


def test_tab_pane_starts_twenty_pixels_down_in_898c95(style):
    tabs = QTabWidget()
    tabs.addTab(QWidget(), "General")
    image = rendered(tabs, style, (173, 62))
    assert column(image, 150, (20, 21)) == ("#898c95", "#ffffff")


def test_half_full_bar_ends_68_pixels_in(style):
    bar = QProgressBar()
    bar.setTextVisible(False)
    bar.setValue(50)
    image = rendered(bar, style, (138, 18))
    assert [image.pixelColor(x, 12).green() > image.pixelColor(x, 12).red() + 60 for x in (67, 68)] == [True, False]


def test_password_is_masked_with_the_segoe_bullet(style):
    entry = QLineEdit("Sample")
    entry.setStyle(style)
    assert style.styleHint(QStyle.SH_LineEdit_PasswordCharacter, None, entry) == 0x25CF


def test_tree_indents_nineteen_pixels(style):
    tree = QTreeWidget()
    tree.setStyle(style)
    assert style.pixelMetric(QStyle.PM_TreeViewIndentation, None, tree) == 19


def test_applied_aero_palette_writes_disabled_text_in_6d6d6d_instead_of_the_base_styles_ink(tmp_path):
    import os
    import subprocess
    import sys

    settings = tmp_path / ".config/chicago95rc"
    settings.parent.mkdir()
    settings.write_text("[Look]\nwidgetStyle=aero\n")
    script = f"""
import sys
sys.path.insert(0, {str(REPO / "lib")!r})
import chicago95ui
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication, QLineEdit
app = QApplication([])
chicago95ui.apply_style(app)
field = QLineEdit("Sample")
field.setEnabled(False)
roles = (QPalette.Text, QPalette.WindowText, QPalette.ButtonText)
print(*(field.palette().color(QPalette.Disabled, role).name() for role in roles))
"""
    environment = os.environ | {
        "HOME": str(tmp_path),
        "XDG_CONFIG_HOME": str(settings.parent),
        "QT_QPA_PLATFORM": "offscreen",
    }
    result = subprocess.run(
        [sys.executable, "-c", script], env=environment, capture_output=True, text=True, timeout=60, check=False
    )
    assert result.stdout.split() == ["#6d6d6d"] * 3, result.stderr


def test_middle_resting_tab_reaches_its_right_edge_above_an_unbroken_898c95_pane_line(style):
    tabs = QTabWidget()
    for title in ("Taskbar", "Start Menu", "Toolbars"):
        tabs.addTab(QWidget(), title)
    image = rendered(tabs, style, (300, 90))
    middle, last = (tabs.tabBar().tabRect(index) for index in (1, 2))
    assert row(image, 10, (middle.right(), last.left())) == ("#898c95", "#898c95")
    assert set(row(image, 20, range(middle.left() + 1, 298))) == {"#898c95"}


def test_tab_page_starts_5_pixels_inside_the_pane(style):
    tabs = QTabWidget()
    tabs.addTab(QWidget(), "General")
    rendered(tabs, style, (300, 90))
    page = tabs.currentWidget()
    assert page.mapTo(tabs, page.rect().topLeft()).toTuple() == (5, 25)


def test_polishing_a_combo_box_takes_away_the_base_styles_event_filter(qt_app):
    from PySide6.QtWidgets import QProxyStyle

    painted = []

    class Painting(QProxyStyle):
        def polish(self, target):
            if isinstance(target, QWidget):
                target.installEventFilter(self)
            return super().polish(target)

        def eventFilter(self, watched, event):
            painted.append(type(watched))
            return False

    base = Painting("Fusion")
    style = AeroStandardStyle(base)
    combo, edit = QComboBox(), QLineEdit()
    for widget in (combo, edit):
        style.polish(widget)
        painted.clear()
        QApplication.sendEvent(widget, QEvent(QEvent.User))
        assert painted == ([] if widget is combo else [QLineEdit])


def test_vertical_slider_at_25_of_100_in_104_pixels_puts_its_thumb_at_27(style):
    slider = QSlider(Qt.Vertical)
    slider.setInvertedAppearance(True)
    slider.setRange(0, 100)
    slider.setValue(25)
    slider.resize(30, 104)
    option = QStyleOptionSlider()
    slider.initStyleOption(option)
    handle = style.subControlRect(QStyle.CC_Slider, option, QStyle.SC_SliderHandle, slider)
    assert (handle.top(), handle.bottom()) == (27, 37)


def test_unfocused_tree_caption_is_f0f0f0_from_3_pixels_past_a_guide_dot(style):
    tree = QTreeWidget()
    tree.setHeaderHidden(True)
    tree.setAllColumnsShowFocus(False)
    parent = QTreeWidgetItem(tree, ["Folder"])
    child = QTreeWidgetItem(parent, ["Document"])
    tree.expandAll()
    child.setSelected(True)
    image = rendered(tree, style, (160, 90))
    cell = tree.visualItemRect(child).translated(tree.viewport().pos())
    columns = range(cell.left(), cell.left() + 4)
    assert (row(image, cell.top() + 8, columns)[:3], row(image, cell.top(), columns)) == (
        ("#ffffff", "#6d6d6d", "#ffffff"),
        ("#ffffff", "#ffffff", "#ffffff", "#f0f0f0"),
    )


@pytest.mark.parametrize("width", (86, 87))
def test_button_caption_starts_on_a_whole_pixel_when_its_box_is_86_or_87_wide(style, width):
    def ink(size):
        button = QPushButton("Button")
        font = button.font()
        font.setStyleStrategy(QFont.PreferAntialias | QFont.NoSubpixelAntialias)
        button.setFont(font)
        image = rendered(button, style, (size, 24))
        strips = [column(image, x, range(5, 11)) for x in range(6, size - 6)]
        return [strip for strip in strips if any(QColor(colour).lightness() < 200 for colour in strip)]

    assert ink(width) == ink(85)


@pytest.mark.parametrize(("box", "left"), ((41, 10), (42, 11)))
def test_line_26_wide_starts_on_a_whole_pixel_of_its_box(box, left):
    assert aero_qt96.centred_line(QRect(3, 0, box, 20), 26).left() == left


def test_centred_line_wider_than_its_box_overhangs_both_sides():
    assert aero_qt96.centred_line(QRect(10, 0, 20, 20), 25).left() == 7


@pytest.mark.parametrize(("height", "top"), ((21, 3), (23, 4)))
def test_combo_line_15_tall_leaves_its_odd_pixel_below(height, top):
    assert aero_qt96.line_top(QRect(0, 0, 80, height), 15) == top


def test_resolution_arrow_sits_one_pixel_lower_when_its_picker_asks_for_it():
    with aero_gtk4.on_grid(aero_gtk4.STANDARD):
        resting, lowered = (aero_gtk96.combo_box(aero_gtk96.RESTING, drop)["background-position"] for drop in (0, 1))
    assert "calc(50% + 0.5px)" in resting and "calc(50% + 1.5px)" in lowered


@pytest.mark.parametrize(("index", "limit"), ((0, 6), (1, 6), (2, 6), (4, 8), (5, 8), (6, 8)))
def test_96_dpi_radio_face_stays_near_the_original_art(qt_app, index, limit):
    from aero_sprites import part_table, sprite_dir, sprites_available, straight

    if not sprites_available():
        pytest.skip("requires the extracted Windows 7 control artwork")
    part = part_table()["BUTTON"]["RADIOBUTTON"]["0"]
    strip = straight(Image.open(sprite_dir() / part["IMAGEFILE1"]).convert("RGBA"))
    side = strip.width
    native = Image.new("RGBA", (side, side), "#f0f0f0")
    native.alpha_composite(strip.crop((0, side * index, side, side * (index + 1))))

    state, mark = ("", ":hover", ":active")[index % 4], ":checked" if index >= 4 else ""
    drawn = QImage(side, side, QImage.Format_RGB32)
    drawn.fill(QColor("#f0f0f0"))
    with QPainter(drawn) as painter:
        aero_qt96.paint_box(painter, drawn.rect(), aero_qt96.drawing("radio_face", state, mark))
    error = np.asarray(qimage_to_pil(drawn), int) - np.asarray(native.convert("RGB"), int)
    assert np.sqrt((error**2).mean()) < limit


def drawn_indicator(element, state, ratio):
    option = QStyleOptionButton()
    option.rect = QRect(0, 0, 13, 13)
    option.state = state
    image = QImage(13 * ratio, 13 * ratio, QImage.Format_RGB32)
    image.setDevicePixelRatio(ratio)
    image.fill(QColor("#f0f0f0"))
    with QPainter(image) as painter:
        AeroStandardStyle.draw_indicator(element, option, painter)
    return image


@pytest.mark.parametrize(
    ("name", "element", "state"),
    (
        ("check-off-normal", QStyle.PE_IndicatorCheckBox, QStyle.State_Enabled),
        ("check-on-disabled", QStyle.PE_IndicatorCheckBox, QStyle.State_On),
        ("check-mixed-normal", QStyle.PE_IndicatorCheckBox, QStyle.State_Enabled | QStyle.State_NoChange),
        ("radio-on-normal", QStyle.PE_IndicatorRadioButton, QStyle.State_Enabled | QStyle.State_On),
        ("radio-off-hover", QStyle.PE_IndicatorRadioButton, QStyle.State_Enabled | QStyle.State_MouseOver),
    ),
)
def test_indicator_is_the_theme_bitmap_at_100_percent_and_a_drawing_at_200(qt_app, name, element, state):
    bitmap = QImage(str(REPO / f"lib/aero-indicators/{name}.png"))
    assert bitmap.size() == QSize(13, 13)
    for ratio, same in ((1, True), (2, False)):
        expected = QImage(13 * ratio, 13 * ratio, QImage.Format_RGB32)
        expected.setDevicePixelRatio(ratio)
        expected.fill(QColor("#f0f0f0"))
        with QPainter(expected) as painter:
            painter.drawImage(0, 0, bitmap)
        assert (drawn_indicator(element, state, ratio) == expected) == same
