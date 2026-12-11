import pytest
from chicago95ui import AeroDeviceStyle
from PySide6.QtCore import QRect, QSettings, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPalette, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QLabel,
    QLineEdit,
    QListWidget,
    QMenuBar,
    QProgressBar,
    QPushButton,
    QScrollBar,
    QSlider,
    QSpinBox,
    QStatusBar,
    QStyle,
    QStyleFactory,
    QStyleOption,
    QStyleOptionComboBox,
    QStyleOptionFrame,
    QStyleOptionGroupBox,
    QStyleOptionSlider,
    QStyleOptionToolButton,
    QTabBar,
    QTabWidget,
    QToolBar,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

from aero.vector_art import kvantum_config


def render_at_150_percent(widget):
    pixels = widget.size() * 1.5
    image = QImage(pixels, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.5)
    widget.render(image)
    return image


def test_aero_window_face_changes_from_f4f4f6_to_f0f0f0(qt_app, tmp_path):
    source = b"[GeneralColors]\nwindow.color=#f4f4f6\n[ComboBox]\ntext.margin.left=4\n"
    config = tmp_path / "Windows7Aero.kvconfig"
    config.write_bytes(kvantum_config(source))
    settings = QSettings(str(config), QSettings.IniFormat)

    assert QColor(settings.value("GeneralColors/window.color")).getRgb() == (240, 240, 240, 255)


@pytest.mark.parametrize(
    ("enabled", "read_only", "expected"),
    [
        (True, False, ("#abadb3", "#ffffff", "#ffffff")),
        (True, True, ("#abadb3", "#ffffff", "#f0f0f0")),
        (False, False, ("#afafaf", "#ffffff", "#f0f0f0")),
    ],
)
def test_aero_entry_at_150_percent_has_a_one_pixel_edge_and_white_inner_rim(qt_app, enabled, read_only, expected):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    entry = QLineEdit()
    entry.setStyle(style)
    palette = entry.palette()
    palette.setColor(QPalette.Window, QColor("#f0f0f0"))
    entry.setPalette(palette)
    entry.setEnabled(enabled)
    entry.setReadOnly(read_only)
    entry.resize(104, 24)
    image = render_at_150_percent(entry)

    assert tuple(image.pixelColor(78, row).name() for row in (0, 1, 2)) == expected


@pytest.mark.parametrize("base", ["Fusion", "kvantum"])
@pytest.mark.parametrize(
    ("enabled", "down", "default", "edge"),
    [
        (True, False, False, "#707070"),
        (False, False, False, "#adb2b5"),
        (True, True, False, "#2c628b"),
        (True, False, True, "#3c7fb1"),
    ],
)
def test_aero_button_border_begins_at_device_row_one_at_150_percent(qt_app, base, enabled, down, default, edge):
    style = AeroDeviceStyle(QStyleFactory.create(base))
    window = QWidget()
    button = QPushButton(window)
    button.setStyle(style)
    button.setEnabled(enabled)
    button.setDown(down)
    button.setDefault(default)
    button.resize(84, 24)
    image = QImage(126, 36, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.5)
    window.resize(button.size())
    window.render(image)

    assert tuple(image.pixelColor(63, row).name() for row in (0, 1, 34, 35)) == (
        window.palette().window().color().name(),
        edge,
        edge,
        window.palette().window().color().name(),
    )


def test_aero_status_bar_has_a_gray_top_white_bevel_and_f1eded_face_at_150_percent(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    bar = QStatusBar()
    bar.setStyle(style)
    bar.setSizeGripEnabled(False)
    bar.resize(120, 20)
    image = render_at_150_percent(bar)

    assert tuple(image.pixelColor(90, row).name() for row in (0, 1, 2, 28, 29)) == (
        "#919191",
        "#ffffff",
        "#f1eded",
        "#f1eded",
        "#ffffff",
    )


@pytest.mark.parametrize("base", ["Fusion", "kvantum"])
def test_disabled_aero_spin_box_has_an_afafaf_edge_white_rim_and_window_face(qt_app, base):
    style = AeroDeviceStyle(QStyleFactory.create(base))
    spin = QSpinBox()
    spin.setStyle(style)
    spin.findChild(QLineEdit).setStyle(style)
    spin.setDisabled(True)
    spin.resize(75, 24)
    image = render_at_150_percent(spin)

    assert tuple(image.pixelColor(55, row).name() for row in (0, 1, 2)) == (
        "#afafaf",
        "#ffffff",
        spin.palette().window().color().name(),
    )


@pytest.mark.parametrize("view_type", [QListWidget, QTreeWidget])
def test_aero_item_view_has_a_single_828790_border_pixel_at_150_percent(qt_app, view_type):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    view = view_type()
    view.setStyle(style)
    view.resize(90, 40)
    image = render_at_150_percent(view)

    assert tuple(image.pixelColor(column, 40).name() for column in (0, 1, 133, 134)) == (
        "#828790",
        "#ffffff",
        "#ffffff",
        "#828790",
    )


def test_selected_aero_list_row_starts_two_device_pixels_from_the_edge_in_3399ff(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    view = QListWidget()
    view.setStyle(style)
    palette = view.palette()
    palette.setColor(QPalette.Highlight, QColor("#3399ff"))
    view.setPalette(palette)
    view.addItem("Selected")
    view.setCurrentRow(0)
    view.resize(130, 30)
    image = render_at_150_percent(view)

    assert tuple(image.pixelColor(100, row).name() for row in (0, 1, 2, 10)) == (
        "#828790",
        "#ffffff",
        "#3399ff",
        "#3399ff",
    )


def test_disabled_aero_combo_has_an_adb2b5_border_and_solid_f4f4f4_face(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    combo = QComboBox()
    combo.setStyle(style)
    combo.addItem("First")
    combo.setDisabled(True)
    combo.resize(136, 19)
    image = render_at_150_percent(combo)

    assert tuple(image.pixelColor(102, row).name() for row in (0, 1, 2, 20)) == (
        "#adb2b5",
        "#fcfcfc",
        "#f4f4f4",
        "#f4f4f4",
    )


def test_aero_slider_at_25_of_100_places_the_handle_at_38_and_track_at_7(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    slider = QSlider(Qt.Horizontal)
    slider.setRange(0, 100)
    slider.setValue(25)
    slider.resize(146, 28)
    slider.setStyle(style)
    option = QStyleOptionSlider()
    slider.initStyleOption(option)
    groove, handle = (
        style.subControlRect(QStyle.CC_Slider, option, part, slider)
        for part in (QStyle.SC_SliderGroove, QStyle.SC_SliderHandle)
    )

    assert (groove, handle, style.hitTestComplexControl(QStyle.CC_Slider, option, handle.center(), slider)) == (
        QRect(7, 8, 132, 4),
        QRect(38, 1, 10, 19),
        QStyle.SC_SliderHandle,
    )


def test_aero_slider_groove_paints_the_six_device_rows_from_12_through_17(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    slider = QSlider(Qt.Horizontal)
    slider.resize(146, 28)
    slider.setStyle(style)
    image = render_at_150_percent(slider)

    assert tuple(image.pixelColor(100, row).name() for row in range(12, 18)) == (
        "#b0b0b0",
        "#e7eaea",
        "#e7eaea",
        "#e7eaea",
        "#e7eaea",
        "#fcfcfc",
    )


def test_aero_text_header_reserves_two_logical_pixels_beyond_its_font_height(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    view = QTreeWidget()
    view.setHeaderLabels(["Name"])
    header = view.header()
    header.setStyle(style)

    assert header.sizeHint().height() == header.fontMetrics().height() + 2


def test_aero_header_paints_a_white_cap_and_d5d5d5_rule_past_the_last_column(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    view = QTreeWidget()
    view.setHeaderLabels(["Name"])
    header = view.header()
    header.setStretchLastSection(False)
    header.setStyle(style)
    view.setColumnWidth(0, 40)
    view.resize(140, 80)
    view.show()
    image = header.grab().toImage()

    assert tuple(image.pixelColor(100, row).name() for row in (1, image.height() - 1)) == ("#ffffff", "#d5d5d5")


def test_aero_general_tab_adds_eight_pixels_to_its_text_width_and_two_to_its_height(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    bar = QTabBar()
    bar.setStyle(style)
    bar.addTab("General")
    metrics = bar.fontMetrics()

    assert bar.tabSizeHint(0).toTuple() == (metrics.horizontalAdvance("General") + 8, metrics.height() + 2)


def test_disabled_aero_scrollbar_at_150_percent_spans_f8f8f8_to_e9e9e9(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    bar = QScrollBar(Qt.Horizontal)
    bar.setStyle(style)
    bar.setDisabled(True)
    bar.resize(132, 18)
    image = render_at_150_percent(bar)

    assert tuple(image.pixelColor(99, row).name() for row in (0, 13, 26)) == ("#f8f8f8", "#ededed", "#e9e9e9")


def test_aero_single_line_text_starts_two_logical_pixels_from_the_top_in_a_tall_field(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    entry = QLineEdit("Sample")
    entry.setStyle(style)
    entry.resize(104, 40)
    option = QStyleOptionFrame()
    entry.initStyleOption(option)

    assert style.subElementRect(QStyle.SE_LineEditContents, option, entry) == QRect(
        0, 2, 104, entry.fontMetrics().height() + 1
    )


def test_disabled_aero_group_has_d5dfe5_and_white_edges_at_150_percent(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    group = QGroupBox("Options")
    group.setStyle(style)
    group.setDisabled(True)
    group.resize(130, 58)
    image = render_at_150_percent(group)

    assert tuple(image.pixelColor(column, 45).name() for column in (0, 1, 193, 194)) == (
        "#d5dfe5",
        "#ffffff",
        "#ffffff",
        "#d5dfe5",
    )


def test_aero_group_title_has_six_logical_pixels_of_leading_space(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    group = QGroupBox("Options")
    group.setStyle(style)
    group.resize(130, 58)
    option = QStyleOptionGroupBox()
    group.initStyleOption(option)
    caption = style.subControlRect(QStyle.CC_GroupBox, option, QStyle.SC_GroupBoxLabel, group)

    assert caption.left() == 6


def test_aero_tab_pane_ends_in_an_898c95_outline_and_one_white_highlight(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    tabs = QTabWidget()
    tabs.setStyle(style)
    tabs.addTab(QWidget(), "General")
    tabs.resize(170, 60)
    tabs.show()
    image = render_at_150_percent(tabs)

    assert tuple(image.pixelColor(155, row).name() for row in (87, 88, 89)) == ("#ffffff", "#898c95", "#ffffff")


def test_unfocused_aero_tree_highlights_the_document_caption_and_leaves_column_145_white(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    tree = QTreeWidget()
    tree.setStyle(style)
    tree.setHeaderHidden(True)
    parent = QTreeWidgetItem(tree, ["Folder"])
    child = QTreeWidgetItem(parent, ["Document"])
    tree.expandAll()
    tree.setCurrentItem(child)
    tree.resize(160, 90)
    tree.show()
    row = tree.visualItemRect(child)
    image = tree.viewport().grab().toImage()

    assert tuple(image.pixelColor(column, row.top() + 2).name() for column in (row.left() + 2, 145)) == (
        tree.palette().window().color().name(),
        "#ffffff",
    )


def test_aero_tree_children_indent_fourteen_logical_pixels_per_level(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    tree = QTreeWidget()
    tree.setStyle(style)

    assert tree.indentation() == 14


def test_aero_single_line_list_item_uses_its_font_height(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    view = QListWidget()
    view.setStyle(style)
    view.addItem("Selected")

    assert view.sizeHintForRow(0) == view.fontMetrics().height()


def test_aero_toolbar_keeps_a_31_by_31_text_under_icon_button_at_31_by_31(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    bar = QToolBar()
    button = QToolButton(bar)
    button.setText("Back")
    pixmap = QPixmap(11, 11)
    pixmap.fill(Qt.transparent)
    button.setIcon(QIcon(pixmap))
    button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
    option = QStyleOptionToolButton()
    button.initStyleOption(option)

    assert style.sizeFromContents(QStyle.CT_ToolButton, option, QSize(31, 31), button) == QSize(31, 31)


def test_aero_header_section_finishes_with_an_f2f2f2_divider(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    view = QTreeWidget()
    view.setHeaderLabels(["Name", "Type"])
    header = view.header()
    header.setStyle(style)
    view.setColumnWidth(0, 60)
    view.resize(140, 80)
    view.show()
    image = header.grab().toImage()

    assert tuple(image.pixelColor(column, 2).name() for column in (58, 59)) == ("#ffffff", "#f2f2f2")


def test_disabled_aero_slider_has_a_visible_f4f4f4_handle_between_white_rims(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    slider = QSlider(Qt.Horizontal)
    slider.setRange(0, 100)
    slider.setValue(25)
    slider.setDisabled(True)
    slider.resize(146, 28)
    slider.setStyle(style)
    image = render_at_150_percent(slider)

    assert tuple(image.pixelColor(column, 8).name() for column in (57, 58, 64)) == (
        "#adb2b5",
        "#fcfcfc",
        "#f4f4f4",
    )


def test_aero_default_button_rim_fades_from_40d7fc_to_35cef4(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    window = QWidget()
    button = QPushButton(window)
    button.setStyle(style)
    button.setDefault(True)
    button.resize(84, 24)
    window.resize(button.size())
    image = render_at_150_percent(window)

    assert tuple(image.pixelColor(63, row).name() for row in (2, 33)) == ("#40d7fc", "#35cef4")


def test_aero_fusion_slider_at_100_paints_its_handle_at_204_and_leaves_192_clear(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    slider = QSlider(Qt.Horizontal)
    slider.resize(146, 28)
    slider.setRange(0, 100)
    slider.setValue(100)
    slider.setStyle(style)
    image = render_at_150_percent(slider)
    background = image.pixelColor(130, 8)

    assert tuple(image.pixelColor(column, 8) != background for column in (192, 204)) == (False, True)


def test_disabled_aero_spin_arrows_have_an_eeeeee_face_inside_bfbfbf_edges(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    spin = QSpinBox()
    spin.setStyle(style)
    spin.findChild(QLineEdit).setStyle(style)
    spin.setDisabled(True)
    spin.resize(75, 24)
    image = render_at_150_percent(spin)

    assert tuple(image.pixelColor(104, row).name() for row in (2, 4, 17, 18, 30, 33)) == (
        "#bfbfbf",
        "#eeeeee",
        "#bfbfbf",
        "#bfbfbf",
        "#eeeeee",
        "#bfbfbf",
    )


def test_aero_menu_bar_has_a_blue_reflection_and_a_separate_bottom_rule(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    bar = QMenuBar()
    bar.setNativeMenuBar(False)
    bar.addMenu("File")
    bar.setStyle(style)
    bar.resize(200, 19)
    image = render_at_150_percent(bar)

    assert tuple(image.pixelColor(240, y).name() for y in (0, 12, 27, 28)) == (
        "#fefeff",
        "#d3daed",
        "#e1e6f6",
        "#b6bccc",
    )


def test_aero_header_glass_keeps_a_white_cap_above_a_pale_blue_reflection(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    view = QTreeWidget()
    view.setHeaderLabels(["Name"])
    header = view.header()
    header.setStyle(style)
    header.setFixedHeight(18)
    view.show()
    image = render_at_150_percent(header)

    assert tuple(image.pixelColor(90, y).name() for y in (8, 13, 25, 26)) == (
        "#ffffff",
        "#f7f8fa",
        "#d5d5d5",
        "#fbfbfb",
    )


def render_aero_progress(style, value, orientation=Qt.Horizontal):
    bar = QProgressBar()
    bar.setOrientation(orientation)
    bar.setStyle(style)
    bar.setTextVisible(False)
    bar.setValue(value)
    size = QSize(76, 18)
    bar.resize(size if orientation == Qt.Horizontal else size.transposed())
    return render_at_150_percent(bar)


@pytest.mark.parametrize("orientation", [Qt.Horizontal, Qt.Vertical])
def test_aero_progress_frame_runs_from_b2b2b2_to_8c8c8c_across_the_track(qt_app, orientation):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    image = render_aero_progress(style, 0, orientation)
    points = ((57, 0), (57, 26)) if orientation == Qt.Horizontal else ((0, 57), (26, 57))

    assert tuple(image.pixelColor(x, y).name() for x, y in points) == ("#b2b2b2", "#8c8c8c")


def test_aero_default_button_has_a_pale_inner_halo_between_the_cyan_rim_and_face(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    button = QPushButton()
    button.setStyle(style)
    button.setDefault(True)
    button.resize(84, 24)
    image = render_at_150_percent(button)

    assert tuple(image.pixelColor(63, y).name() for y in (3, 32)) == ("#d2eef6", "#b0d1dc")


def test_aero_resting_combo_ends_with_a_silver_rim_inside_a_707070_border(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    combo = QComboBox()
    combo.setStyle(style)
    combo.addItem("First")
    combo.resize(136, 19)
    image = render_at_150_percent(combo)

    assert tuple(image.pixelColor(100, y).name() for y in (0, 1, 27, 28)) == (
        "#707070",
        "#fcfcfc",
        "#f3f3f3",
        "#707070",
    )


def test_enabled_aero_spin_arrows_share_an_abadb3_divider_inside_the_white_rim(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    spin = QSpinBox()
    spin.setStyle(style)
    spin.findChild(QLineEdit).setStyle(style)
    spin.setValue(42)
    spin.resize(75, 24)
    image = render_at_150_percent(spin)

    assert tuple(image.pixelColor(104, y).name() for y in (2, 3, 17, 18, 19, 33)) == (
        "#abadb3",
        "#fcfcfc",
        "#abadb3",
        "#abadb3",
        "#fcfcfc",
        "#abadb3",
    )


def test_pressed_aero_button_face_starts_at_e5f4fc_and_ends_at_6db6dd(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    button = QPushButton()
    button.setStyle(style)
    button.setDown(True)
    button.resize(84, 24)
    image = render_at_150_percent(button)

    assert tuple(image.pixelColor(63, y).name() for y in (3, 32)) == ("#e5f4fc", "#6db6dd")


def test_aero_selected_tab_has_a_white_face_one_pixel_inside_the_898c95_outline(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    bar = QTabBar()
    bar.setExpanding(False)
    bar.addTab("General")
    bar.addTab("Details")
    bar.setStyle(style)
    bar.resize(bar.sizeHint())
    image = render_at_150_percent(bar)

    assert tuple(image.pixelColor(20, y).name() for y in (0, 1, 2)) == ("#898c95", "#ffffff", "#ffffff")


def test_aero_group_outline_starts_one_device_pixel_inside_its_frame(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    group = QGroupBox("Options")
    group.setStyle(style)
    group.resize(130, 58)
    option = QStyleOptionGroupBox()
    group.initStyleOption(option)
    frame = style.subControlRect(QStyle.CC_GroupBox, option, QStyle.SC_GroupBoxFrame, group)
    top = int(1.5 * frame.top() + 0.5)
    image = render_at_150_percent(group)

    assert tuple(image.pixelColor(125, top + y).name() for y in (0, 1, 2)) == (
        image.pixelColor(125, 0).name(),
        "#d5dfe5",
        "#ffffff",
    )


def test_aero_horizontal_scrollbar_has_a_darker_leading_arrow_well_than_the_page(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    bar = QScrollBar(Qt.Horizontal)
    bar.setStyle(style)
    bar.resize(146, 18)
    image = render_at_150_percent(bar)

    assert tuple(image.pixelColor(x, 13).name() for x in (4, 109)) == ("#e9e9e9", "#ededed")


def test_aero_selected_text_uses_white_ink_for_active_and_inactive_selections(qt_app, tmp_path):
    source = b"[GeneralColors]\nhighlight.text.color=black\ninactive.highlight.text.color=black\n[ComboBox]\n"
    config = tmp_path / "Windows7Aero.kvconfig"
    config.write_bytes(kvantum_config(source))
    settings = QSettings(str(config), QSettings.IniFormat)

    assert tuple(
        QColor(settings.value("GeneralColors/" + key)).name()
        for key in (
            "highlight.text.color",
            "inactive.highlight.text.color",
        )
    ) == ("#ffffff", "#ffffff")


@pytest.mark.parametrize(
    "value, expected",
    [
        (0, ("#f3f3f3", "#fcfcfc", "#c9c9c9", "#eaeaea")),
        (100, ("#cdffcd", "#cdffcd", "#00d328", "#1ce233")),
    ],
)
def test_aero_progress_glaze_starts_and_ends_inside_the_frame(qt_app, value, expected):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    image = render_aero_progress(style, value)

    assert tuple(image.pixelColor(57, y).name() for y in (1, 2, 13, 25)) == expected


def test_aero_toolbar_places_adjacent_actions_zero_logical_pixels_apart(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    bar = QToolBar()
    bar.setStyle(style)

    assert style.pixelMetric(QStyle.PM_ToolBarItemSpacing, widget=bar) == 0


def test_aero_open_tree_branch_has_a_blue_minus_and_no_stem_above_the_root(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    tree = QTreeWidget()
    tree.setStyle(style)
    image = QImage(21, 24, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.5)
    image.fill(Qt.white)
    option = QStyleOption()
    option.rect = QRect(0, 0, 14, 16)
    option.state = QStyle.State_Enabled | QStyle.State_Item | QStyle.State_Children | QStyle.State_Open
    with QPainter(image) as painter:
        style.drawPrimitive(QStyle.PE_IndicatorBranch, option, painter, tree)

    assert tuple(image.pixelColor(x, y).name() for x, y in ((10, 0), (10, 12))) == ("#ffffff", "#4b63a7")


def test_aero_selected_tab_opens_into_the_white_pane_at_the_center_of_the_tab(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("kvantum"))
    tabs = QTabWidget()
    tabs.setStyle(style)
    tabs.tabBar().setStyle(style)
    tabs.addTab(QWidget(), "General")
    tabs.addTab(QWidget(), "Details")
    tabs.resize(170, 60)
    tabs.show()
    image = render_at_150_percent(tabs)
    x = round((tabs.tabBar().x() + tabs.tabBar().tabRect(0).center().x()) * 1.5)
    y = next(y for y in range(image.height()) if image.pixelColor(220, y).name() == "#898c95")

    assert tuple(image.pixelColor(x, row).name() for row in (y, y + 1)) == ("#ffffff", "#ffffff")


def test_vertical_aero_scrollbar_has_e3e3e3_inner_shadow_and_eaeaea_trailing_edge(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    bar = QScrollBar(Qt.Vertical)
    bar.setDisabled(True)
    bar.setStyle(style)
    bar.resize(18, 120)
    image = render_at_150_percent(bar)

    assert tuple(image.pixelColor(x, 90).name() for x in (0, 1, 26)) == ("#f8f8f8", "#e3e3e3", "#eaeaea")


def test_aero_inactive_tab_has_a_silver_rim_below_its_898c95_top_edge(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    bar = QTabBar()
    bar.setExpanding(False)
    bar.addTab("General")
    bar.addTab("Details")
    bar.setStyle(style)
    bar.resize(bar.sizeHint())
    x = round(bar.tabRect(1).center().x() * 1.5)
    image = render_at_150_percent(bar)

    assert tuple(image.pixelColor(x, y).name() for y in (2, 3)) == ("#898c95", "#fcfcfc")


def test_aero_menu_titles_keep_the_three_and_four_pixel_frame_without_extra_text_margins(qt_app, tmp_path):
    source = b"[MenuBarItem]\nframe.left=3\nframe.right=4\ntext.margin.left=4\ntext.margin.right=4\n[ComboBox]\n"
    config = tmp_path / "Windows7Aero.kvconfig"
    config.write_bytes(kvantum_config(source))
    settings = QSettings(str(config), QSettings.IniFormat)
    keys = ("frame.left", "frame.right", "text.margin.left", "text.margin.right")

    assert tuple(settings.value("MenuBarItem/" + key, type=int) for key in keys) == (3, 4, 0, 0)


def test_aero_menu_bar_has_two_matching_light_edges_around_the_d3daed_face(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    bar = QMenuBar()
    bar.setStyle(style)
    bar.resize(200, 19)
    image = render_at_150_percent(bar)
    left, face, right = (image.pixelColor(x, 12) for x in (0, 150, 299))

    assert (left == right, left.lightness() > face.lightness(), face.name()) == (True, True, "#d3daed")


def test_aero_resting_button_reflection_turns_from_light_to_dark_at_row_seventeen(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    button = QPushButton()
    button.setStyle(style)
    button.resize(84, 24)
    image = render_at_150_percent(button)
    reds = [image.pixelColor(63, y).red() for y in range(image.height())]

    assert max(range(4, 33), key=lambda y: reds[y - 1] - reds[y]) == 17


@pytest.mark.parametrize("direction", [Qt.LeftToRight, Qt.RightToLeft])
def test_closed_aero_combo_reserves_one_scrollbar_extent_for_the_arrow(qt_app, direction):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    combo = QComboBox()
    combo.setStyle(style)
    combo.setLayoutDirection(direction)
    combo.resize(136, 19)
    option = QStyleOptionComboBox()
    combo.initStyleOption(option)
    extent = style.pixelMetric(QStyle.PM_ScrollBarExtent, option, combo)
    left = combo.width() - extent if direction == Qt.LeftToRight else 0

    assert style.subControlRect(QStyle.CC_ComboBox, option, QStyle.SC_ComboBoxArrow, combo) == QRect(
        left, 0, extent, 19
    )


def test_aero_status_bar_ends_a_fixed_pane_with_d7d7d7_between_white_bevels(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    bar = QStatusBar()
    bar.setStyle(style)
    bar.setSizeGripEnabled(False)
    first = QLabel("Ready")
    first.setFixedWidth(76)
    bar.addWidget(first)
    bar.addPermanentWidget(QLabel("1 item"), 1)
    bar.resize(200, 24)
    bar.show()
    image = render_at_150_percent(bar)
    end = round((first.geometry().right() + 3) * 1.5) - 1

    assert tuple(image.pixelColor(end, y).name() for y in (1, 2, 33, 35)) == (
        "#ffffff",
        "#d7d7d7",
        "#d7d7d7",
        "#ffffff",
    )


def test_full_aero_progress_reflects_255_green_across_the_cap_and_center(qt_app):
    style = AeroDeviceStyle(QStyleFactory.create("Fusion"))
    image = render_aero_progress(style, 100)

    assert tuple(image.pixelColor(x, 2).green() for x in (5, 57, 108)) == (255, 255, 255)
