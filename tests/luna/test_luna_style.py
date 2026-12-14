import importlib.util
import json
from pathlib import Path

import pytest
from conftest import REPO
from PIL import Image
from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPalette, QPixmap
from PySide6.QtWidgets import (
    QLineEdit,
    QListWidget,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSlider,
    QStyle,
    QStyleOption,
    QStyleOptionButton,
    QStyleOptionComboBox,
    QStyleOptionFrame,
    QStyleOptionGroupBox,
    QStyleOptionHeader,
    QStyleOptionMenuItem,
    QStyleOptionSlider,
    QStyleOptionSpinBox,
    QStyleOptionTab,
    QStyleOptionTabWidgetFrame,
    QStyleOptionToolButton,
    QStyleOptionViewItem,
    QTabBar,
    QTabWidget,
    QToolBar,
    QToolButton,
    QTreeWidget,
)
from reference import qimage_to_pil, rgb565

from .luna_gallery import BUTTON_LEFT, BUTTON_ROW_TOP, BUTTON_SIZE, GALLERY_SIZE, luna_gallery, style_tree

spec = importlib.util.spec_from_file_location("chicago95luna", REPO / "luna/lib/chicago95luna.py")
luna_style = importlib.util.module_from_spec(spec)
spec.loader.exec_module(luna_style)

REFERENCES = REPO / "tests/references"
PREVIEW_DIR = Path(
    "/tmp/claude-1000/-home-gedaiu-workspace-chicago95-plasma/6679116e-4ef6-4478-b441-c6cd1dc95f4a/scratchpad/luna-preview"
)
OK_BUTTON_IN_DISPLAY_PROPERTIES = (158, 422, 233, 445)
OK_LABEL_MASK = (18, 5, 58, 18)
COLOUR_TOLERANCE = 12
PIXEL_BUDGET = 0.05
WINDOW_FACE = "#ECE9D8"


@pytest.fixture(scope="module")
def style(qt_app):
    return luna_style.LunaStyle()


@pytest.fixture(scope="module")
def gallery(qt_app, style):
    widget = luna_gallery()
    style_tree(widget, style)
    widget.setPalette(luna_style.luna_palette())
    widget.setFont(luna_style.luna_font())
    return widget


def painted(width, height, paint):
    image = QImage(width, height, QImage.Format_RGB32)
    image.fill(QColor(WINDOW_FACE))
    painter = QPainter(image)
    paint(painter)
    painter.end()
    return image


def hex_at(image, x, y):
    return image.pixelColor(x, y).name().upper()


def count_of(image, colour):
    return sum(hex_at(image, x, y) == colour for x in range(image.width()) for y in range(image.height()))


def button_option(style, rect, state):
    option = QStyleOptionButton()
    option.rect = rect
    option.state = state | QStyle.State_Enabled
    option.palette = luna_style.luna_palette()
    return option


def paint_button_option(style, state, features=QStyleOptionButton.ButtonFeature.None_):
    option = button_option(style, QRect(0, 0, 75, 23), state)
    option.features = features
    return painted(75, 23, lambda painter: style.drawControl(QStyle.CE_PushButtonBevel, option, painter))


def paint_indicator(style, element, state):
    option = button_option(style, QRect(0, 0, 13, 13), state)
    return painted(13, 13, lambda painter: style.drawPrimitive(element, option, painter))


def paint_menu_item(style, state, item_type=QStyleOptionMenuItem.MenuItemType.Normal):
    option = QStyleOptionMenuItem()
    option.rect = QRect(0, 0, 160, 23)
    option.state = state
    option.palette = luna_style.luna_palette()
    option.menuItemType = item_type
    option.text = "Open"
    return painted(160, 23, lambda painter: style.drawControl(QStyle.CE_MenuItem, option, painter))


def comparison_pixels(reference, ours, mask):
    differing = 0
    for y in range(reference.height):
        for x in range(reference.width):
            inside_mask = mask[0] <= x < mask[2] and mask[1] <= y < mask[3]
            channels = zip(reference.getpixel((x, y)), ours.getpixel((x, y)), strict=False)
            differing += not inside_mask and any(abs(a - b) > COLOUR_TOLERANCE for a, b in channels)
    return differing


@pytest.mark.parametrize(
    "metric, expected",
    [
        (QStyle.PM_ButtonMargin, 6),
        (QStyle.PM_DefaultFrameWidth, 1),
        (QStyle.PM_IndicatorWidth, 13),
        (QStyle.PM_IndicatorHeight, 13),
        (QStyle.PM_ExclusiveIndicatorWidth, 13),
        (QStyle.PM_ExclusiveIndicatorHeight, 13),
        (QStyle.PM_TabBarTabVSpace, 8),
        (QStyle.PM_TabBarBaseOverlap, 1),
        (QStyle.PM_MenuHMargin, 1),
        (QStyle.PM_MenuVMargin, 1),
    ],
)
def test_pixel_metric_returns_luna_value(style, metric, expected):
    assert style.pixelMetric(metric) == expected


def test_disabled_palette_greys_field_text_in_aca899_and_captions_in_a1a192(qt_app):
    palette = luna_style.luna_palette()
    roles = (QPalette.Text, QPalette.WindowText, QPalette.ButtonText)

    assert [palette.color(QPalette.Disabled, role).name().upper() for role in roles] == [
        "#ACA899",
        "#A1A192",
        "#A1A192",
    ]


def test_palette_uses_luna_colours(qt_app):
    palette = luna_style.luna_palette()
    roles = [palette.window(), palette.button(), palette.base(), palette.highlight(), palette.highlightedText()]
    assert [role.color().name().upper() for role in roles] == ["#ECE9D8", "#ECE9D8", "#FFFFFF", "#316AC5", "#FFFFFF"]
    assert [palette.mid().color().name().upper(), palette.dark().color().name().upper()] == ["#7F9DB9", "#ACA899"]
    assert [palette.toolTipBase().color().name().upper(), palette.link().color().name().upper()] == [
        "#FFFFE1",
        "#0000FF",
    ]


def test_ui_font_family_is_tahoma():
    assert luna_style.ui_font_family() == "Tahoma"


def test_push_button_has_blue_border_white_top_and_soft_corner(qt_app, style):
    button = QPushButton("OK")
    button.setStyle(style)
    button.setPalette(luna_style.luna_palette())
    button.resize(75, 23)
    image = button.grab().toImage()

    assert [hex_at(image, 1, 10), hex_at(image, 37, 2)] == ["#003C74", "#FFFFFF"]
    assert "#003C74" not in (hex_at(image, 0, 0), hex_at(image, 1, 1))


def lightness(image, x, y):
    return image.pixelColor(x, y).lightness()


def test_push_button_halo_fades_into_the_window_at_its_top_left_corner(style):
    # Cancel's rim in xpdisplayprop-1x.png starts at 239,422: #E0DCC9 above the button (244,422), #E2DECB beside
    # it (239,427..439; ours is one green level short, see test_luna_push_button_bevel.py), and towards the corner
    # #E4DFCE at 240,422 then #E9E7D5 at 239,422, short of the window's #ECE9D8.
    image = paint_button_option(style, QStyle.State_None)

    assert [hex_at(image, 5, 0), hex_at(image, 0, 11)] == ["#E0DCC9", "#E2DDCB"]
    assert (
        lightness(image, 5, 0) < lightness(image, 1, 0) < lightness(image, 0, 0) < QColor(WINDOW_FACE).lightness()
    )


def test_push_button_halo_at_one_and_a_half_scale_keeps_its_one_pixel_line_and_fading_corner(style):
    image = default_button_at_scale(style, 1.5)

    assert [hex_at(image, 8, 0), hex_at(image, 8, 1)] == ["#E0DCC9", "#003C74"]
    assert (
        lightness(image, 8, 0) < lightness(image, 1, 0) < lightness(image, 0, 0) < QColor(WINDOW_FACE).lightness()
    )


def test_push_button_hover_shows_orange_ring_inside_border(style):
    image = paint_button_option(style, QStyle.State_MouseOver)

    assert [hex_at(image, 2, 10), hex_at(image, 3, 10)] == ["#FFF0CF", "#FDD889"]


def test_push_button_hover_ring_is_darker_orange_on_the_bottom_edge(style):
    image = paint_button_option(style, QStyle.State_MouseOver)

    assert [hex_at(image, 37, image.height() - 4), hex_at(image, 37, image.height() - 3)] == ["#F8B330", "#E59700"]


def test_push_button_pressed_fills_with_pressed_face(style):
    image = paint_button_option(style, QStyle.State_Sunken)

    assert [hex_at(image, 37, 2), hex_at(image, 37, image.height() - 4)] == ["#D0CBBF", "#F0F0EC"]


def test_default_push_button_has_blue_ring_inside_border(style):
    image = paint_button_option(style, QStyle.State_None, QStyleOptionButton.DefaultButton)

    assert [hex_at(image, 37, 2), hex_at(image, 37, 3)] == ["#CEE7FF", "#BCD4F6"]


@pytest.mark.parametrize(
    ("state", "face"),
    [
        (QStyle.State_Enabled, "#FFFFFF"),
        (QStyle.State_Enabled | QStyle.State_ReadOnly, WINDOW_FACE),
        (QStyle.State_None, WINDOW_FACE),
    ],
)
def test_line_edit_panel_is_white_only_while_it_can_be_edited(style, state, face):
    option = QStyleOptionFrame()
    option.rect = QRect(0, 0, 40, 20)
    option.state = state
    option.lineWidth = 1
    option.palette = luna_style.luna_palette()
    image = painted(40, 20, lambda painter: style.drawPrimitive(QStyle.PE_PanelLineEdit, option, painter))
    assert hex_at(image, 20, 10) == face


@pytest.mark.parametrize(("scale", "border"), [(1, "#C9C7BA"), (1.25, "#7F9DB9")])
def test_disabled_line_edit_border_is_grey_at_96_dpi_and_stays_blue_at_120_dpi(style, scale, border):
    option = QStyleOptionFrame()
    option.rect = QRect(0, 0, 40, 20)
    option.state = QStyle.State_None
    option.lineWidth = 1
    option.palette = luna_style.luna_palette()
    image = painted_at_scale(scale, 40, 20, lambda p: style.drawPrimitive(QStyle.PE_PanelLineEdit, option, p))

    assert hex_at(image, 0, 10) == border


def test_line_edit_border_at_a_fractional_120_dpi_origin_is_one_device_pixel_on_every_side(style):
    option = QStyleOptionFrame()
    option.rect = QRect(0, 0, 40, 24)
    option.state = QStyle.State_Enabled
    option.lineWidth = 1
    option.palette = luna_style.luna_palette()

    def paint(painter):
        painter.translate(1, 1)
        style.drawPrimitive(QStyle.PE_PanelLineEdit, option, painter)

    image = painted_at_scale(1.25, 42, 26, paint)

    assert {
        "left to right": [hex_at(image, x, 15) for x in (0, 1, 2, 49, 50, 51)],
        "top to bottom": [hex_at(image, 25, y) for y in (0, 1, 2, 29, 30, 31)],
    } == {
        "left to right": [WINDOW_FACE, "#7F9DB9", "#FFFFFF", "#FFFFFF", "#7F9DB9", WINDOW_FACE],
        "top to bottom": [WINDOW_FACE, "#7F9DB9", "#FFFFFF", "#FFFFFF", "#7F9DB9", WINDOW_FACE],
    }


@pytest.mark.parametrize(("scale", "device_rows"), [(1.25, 0.5), (1, 0)])
def test_line_edit_panel_leaves_half_a_device_row_on_its_painter_only_at_120_dpi(style, scale, device_rows):
    option = QStyleOptionFrame()
    option.rect = QRect(0, 0, 40, 24)
    option.state = QStyle.State_Enabled
    option.lineWidth = 1
    option.palette = luna_style.luna_palette()
    shifts = []

    def paint(painter):
        style.drawPrimitive(QStyle.PE_PanelLineEdit, option, painter, QLineEdit())
        shifts.append((painter.deviceTransform().dx(), painter.deviceTransform().dy()))

    painted_at_scale(scale, 40, 24, paint)

    assert shifts == [(0, device_rows)]


@pytest.mark.parametrize(
    ("scale", "families"),
    [(1, ["Tahoma"]), (1.25, ["Tahoma", "Chicago95 Windows XP Tahoma 120 DPI"])],
)
def test_field_font_links_the_120_dpi_tahoma_behind_its_own_family_only_at_120_dpi(scale, families):
    assert luna_style.field_font_families(["Tahoma"], scale) == families


@pytest.mark.parametrize(("scale", "top"), [(1, 4), (1.25, 1), (1.5, 4)])
def test_field_text_rect_rises_three_pixels_in_the_taller_field_of_120_dpi(scale, top):
    assert luna_style.field_text_rect(QRect(3, 4, 90, 15), scale) == QRect(3, top, 90, 15)


def test_field_text_rect_keeps_a_combo_editor_centred_at_120_dpi():
    assert luna_style.field_text_rect(QRect(3, 4, 90, 15), 1.25, combo_editor=True) == QRect(3, 4, 90, 15)


def painted_at_scale(scale, width, height, paint):
    image = QImage(round(width * scale), round(height * scale), QImage.Format_RGB32)
    image.setDevicePixelRatio(scale)
    image.fill(QColor(WINDOW_FACE))
    painter = QPainter(image)
    paint(painter)
    painter.end()
    return image


def default_button_at_scale(style, scale):
    option = button_option(style, QRect(0, 0, 76, 24), QStyle.State_None)
    option.features = QStyleOptionButton.DefaultButton
    return painted_at_scale(
        scale, 76, 24, lambda painter: style.drawControl(QStyle.CE_PushButtonBevel, option, painter)
    )


def test_default_push_button_at_one_and_a_half_scale_has_a_one_pixel_border_over_a_three_pixel_ring(style):
    image = default_button_at_scale(style, 1.5)

    assert [hex_at(image, 57, y) for y in range(0, 5)] == ["#E0DCC9", "#003C74", "#CEE7FF", "#CEE7FF", "#BCD4F6"]


def test_default_push_button_at_one_and_a_half_scale_ends_in_a_one_pixel_border_under_the_ring(style):
    image = default_button_at_scale(style, 1.5)

    assert [hex_at(image, 57, y) for y in range(31, 36)] == ["#89ADE4", "#6982EE", "#6982EE", "#003C74", "#F8F7F0"]


def test_default_push_button_at_double_scale_has_a_two_pixel_border_and_a_four_row_ring(style):
    image = default_button_at_scale(style, 2)

    assert [hex_at(image, 76, y) for y in range(0, 8)] == [
        "#E0DCC9",
        "#E0DCC9",
        "#003C74",
        "#003C74",
        "#CEE7FF",
        "#CEE7FF",
        "#BCD4F6",
        "#BCD4F6",
    ]


def test_disabled_push_button_has_grey_border_and_flat_face(style):
    option = button_option(style, QRect(0, 0, 75, 23), QStyle.State_None)
    option.state = QStyle.State_None
    image = painted(75, 23, lambda painter: style.drawControl(QStyle.CE_PushButtonBevel, option, painter))

    assert [hex_at(image, 1, 10), hex_at(image, 37, 11)] == ["#C9C7BA", "#F5F4EA"]


def uniform_cells(rows, scale):
    """The device pixels a pixel-art pattern covers when every cell is the same whole number of device pixels:
    at 1.5x a cell is 2x2, as at 2x; at 1x it is the pixel itself. Alternating 1 and 2 pixel cells made the
    arrows' edges look broken."""
    return sum(row.count("#") for row in rows) * max(1, round(scale)) ** 2


@pytest.mark.parametrize(
    ("scale", "expected"),
    [(1, (12, 8, 21)), (1.25, (9, 6, 20)), (1.5, (12, 8, 21))],
)
def test_tab_spacing_and_height_shrink_to_xp_24_device_rows_only_at_120_dpi(scale, expected):
    assert (
        luna_style.metric_at(QStyle.PM_TabBarTabHSpace, scale),
        luna_style.metric_at(QStyle.PM_TabBarTabVSpace, scale),
        luna_style.tab_height(scale),
    ) == expected


def tab_at_120_dpi(style, state, element=QStyle.CE_TabBarTabShape):
    option = QStyleOptionTab()
    option.rect = QRect(4, 0, 52, 20)
    option.state = state
    option.shape = QTabBar.RoundedNorth
    option.position = QStyleOptionTab.TabPosition.OnlyOneTab
    return painted_at_scale(1.25, 64, 24, lambda p: style.drawControl(element, option, p))


def test_selected_lone_tab_at_120_dpi_is_bordered_on_columns_5_and_69_and_ends_on_row_23(style):
    image = tab_at_120_dpi(style, QStyle.State_Enabled | QStyle.State_Selected)

    assert {
        "cap": [hex_at(image, 30, y) for y in range(4)],
        "left": [hex_at(image, x, 10) for x in (4, 5, 6)],
        "right": [hex_at(image, x, 10) for x in (68, 69, 70)],
        "end": [hex_at(image, 30, y) for y in (23, 24)],
    } == {
        "cap": ["#E68B2C", "#FFC83C", "#FFC73C", "#FCFCFE"],
        "left": [WINDOW_FACE, "#919B9C", "#FCFCFE"],
        "right": ["#FCFCFE", "#919B9C", WINDOW_FACE],
        "end": ["#FCFCFE", WINDOW_FACE],
    }


def test_resting_tab_at_120_dpi_starts_two_device_rows_lower_and_stops_above_the_page_line(style):
    image = tab_at_120_dpi(style, QStyle.State_Enabled)

    assert [hex_at(image, 30, y) for y in (1, 2, 22, 23)] == [WINDOW_FACE, "#91A7B4", "#ECEBE6", WINDOW_FACE]


def test_resting_lone_tab_at_120_dpi_is_bordered_blue_grey_two_device_pixels_inside_the_selected_one(style):
    image = tab_at_120_dpi(style, QStyle.State_Enabled)

    assert [hex_at(image, x, 10) for x in (6, 7, 67, 68)] == [WINDOW_FACE, "#91A7B4", "#91A7B4", WINDOW_FACE]


@pytest.mark.parametrize(
    ("index", "count", "scale", "expected"),
    [(0, 2, 1.25, 2), (1, 2, 1.25, 2), (1, 3, 1.25, 0), (0, 1, 1.25, 4), (0, 2, 1, 0), (1, 2, 1.5, 0)],
)
def test_first_and_last_tab_each_gain_two_pixels_of_end_room_only_at_120_dpi(index, count, scale, expected):
    assert luna_style.tab_end_room(index, count, scale) == expected


@pytest.mark.parametrize(
    ("position", "scale", "expected"),
    [
        (QStyleOptionTab.TabPosition.Beginning, 1.25, QRect(12, 0, 48, 20)),
        (QStyleOptionTab.TabPosition.Middle, 1.25, QRect(10, 0, 50, 20)),
        (QStyleOptionTab.TabPosition.End, 1.25, QRect(10, 0, 48, 20)),
        (QStyleOptionTab.TabPosition.OnlyOneTab, 1.25, QRect(12, 0, 46, 20)),
        (QStyleOptionTab.TabPosition.Beginning, 1, QRect(10, 0, 50, 20)),
    ],
)
def test_tab_body_leaves_the_end_room_of_a_first_or_last_tab_only_at_120_dpi(position, scale, expected):
    assert luna_style.tab_body(QRect(10, 0, 50, 20), position, scale) == expected


def test_tab_page_at_120_dpi_is_outlined_by_one_device_pixel_from_row_23_under_a_20_pixel_tab_bar(style):
    option = QStyleOptionTabWidgetFrame()
    option.rect = QRect(0, 19, 60, 21)
    option.tabBarSize = QSize(60, 20)
    image = painted_at_scale(1.25, 60, 40, lambda p: style.drawPrimitive(QStyle.PE_FrameTabWidget, option, p))

    assert [hex_at(image, 30, y) for y in (22, 23, 24)] == [WINDOW_FACE, "#919B9C", "#FCFCFE"]


def test_tab_page_at_120_dpi_has_a_white_edge_inside_its_border_and_a_two_pixel_shadow_right_and_below(style):
    option = QStyleOptionTabWidgetFrame()
    option.rect = QRect(0, 0, 60, 40)
    image = painted_at_scale(1.25, 60, 40, lambda p: style.drawPrimitive(QStyle.PE_FrameTabWidget, option, p))

    assert {
        "left": [hex_at(image, x, 30) for x in (0, 1)],
        "right": [hex_at(image, x, 30) for x in (71, 72, 73, 74)],
        "bottom": [hex_at(image, 30, y) for y in (46, 47, 48, 49)],
        "fill": [hex_at(image, 30, y) for y in (2, 30, 45)],
    } == {
        "left": ["#919B9C", "#FFFFFF"],
        "right": ["#FFFFFF", "#919B9C", "#D6CFBD", "#E7E3D6"],
        "bottom": ["#FFFFFF", "#919B9C", "#D6CFBD", "#E7E3D6"],
        "fill": ["#FCFCFE", "#F4F3EE", "#F4F3EE"],
    }


@pytest.mark.parametrize(("scale", "expected"), [(1, 20), (1.25, 15), (1.5, 20)])
def test_tree_indentation_shrinks_to_xp_19_device_pixels_only_at_120_dpi(scale, expected):
    assert luna_style.metric_at(QStyle.PM_TreeViewIndentation, scale) == expected


@pytest.mark.parametrize(
    ("scale", "expected"),
    [(1, QSize(80, 13)), (1.25, QSize(80, 15)), (1.5, QSize(80, 13))],
)
def test_tree_row_grows_to_15_pixels_only_at_120_dpi(scale, expected):
    assert luna_style.tree_row_size(QSize(80, 13), scale) == expected


def test_tree_selection_stops_before_the_branch_while_a_list_selection_covers_its_row(style):
    assert (
        style.styleHint(QStyle.SH_ItemView_ShowDecorationSelected, None, QTreeWidget()),
        style.styleHint(QStyle.SH_ItemView_ShowDecorationSelected, None, QListWidget()),
    ) == (0, 1)


def selected_tree_item(style, tree, scale=1):
    option = QStyleOptionViewItem()
    option.rect = QRect(20, 0, 180, 16)
    option.text = "Document"
    option.features = QStyleOptionViewItem.HasDisplay
    option.state = QStyle.State_Enabled | QStyle.State_Selected
    option.palette = tree.palette()
    option.fontMetrics = tree.fontMetrics()
    image = QImage(round(200 * scale), round(16 * scale), QImage.Format_RGB32)
    image.setDevicePixelRatio(scale)
    image.fill(QColor("#FFFFFF"))
    painter = QPainter(image)
    style.drawControl(QStyle.CE_ItemViewItem, option, painter, tree)
    painter.end()
    return image


def test_selected_item_of_an_unfocused_tree_is_boxed_in_the_window_face_around_its_text_only(style):
    tree = QTreeWidget()
    tree.setStyle(style)
    tree.setPalette(style.standardPalette())

    image = selected_tree_item(style, tree)

    assert [hex_at(image, x, 1) for x in (19, 21, 150)] == ["#FFFFFF", WINDOW_FACE, "#FFFFFF"]


def test_tree_item_at_120_dpi_starts_three_device_pixels_after_its_cell(style):
    tree = QTreeWidget()
    tree.setStyle(style)
    tree.setPalette(style.standardPalette())
    image = selected_tree_item(style, tree, 1.25)

    assert [hex_at(image, x, 1) for x in (27, 28)] == ["#FFFFFF", WINDOW_FACE]


def branch_at_120_dpi(style, state):
    option = QStyleOption()
    option.rect = QRect(15, 15, 15, 15)
    option.state = QStyle.State_Enabled | state
    return painted_at_scale(1.25, 40, 40, lambda p: style.drawPrimitive(QStyle.PE_IndicatorBranch, option, p))


def test_open_branch_at_120_dpi_is_a_nine_device_pixel_box_under_a_dotted_line_with_none_to_its_right(style):
    image = branch_at_120_dpi(style, QStyle.State_Item | QStyle.State_Children | QStyle.State_Open)

    assert {
        "box": [hex_at(image, x, 29) for x in (27, 28, 32, 36, 37, 38)],
        "corner": hex_at(image, 28, 25) not in ("#7898B5", WINDOW_FACE),
        "up": [hex_at(image, 32, y) for y in (19, 20, 21)],
    } == {
        "box": [WINDOW_FACE, "#7898B5", "#000000", "#7898B5", WINDOW_FACE, WINDOW_FACE],
        "corner": True,
        "up": ["#ACA899", WINDOW_FACE, "#ACA899"],
    }


def test_leaf_branch_at_120_dpi_is_a_dotted_line_from_its_row_top_to_eight_device_pixels_right(style):
    image = branch_at_120_dpi(style, QStyle.State_Item)

    assert {
        "up": [hex_at(image, 32, y) for y in (19, 20, 29, 30)],
        "across": [hex_at(image, x, 29) for x in (33, 34, 40, 41)],
    } == {
        "up": ["#ACA899", WINDOW_FACE, "#ACA899", WINDOW_FACE],
        "across": [WINDOW_FACE, "#ACA899", "#ACA899", WINDOW_FACE],
    }


@pytest.mark.parametrize(
    ("scale", "expected"),
    [(1, QSize(60, 17)), (1.25, QSize(60, 20)), (1.5, QSize(60, 17))],
)
def test_header_grows_to_xp_25_device_rows_only_at_120_dpi(scale, expected):
    assert luna_style.header_size(QSize(60, 17), scale) == expected


@pytest.mark.parametrize(("scale", "expected"), [(1, (0, 0)), (1.25, (6.4, 0.8)), (1.5, (0, 0))])
def test_header_label_moves_8_device_pixels_right_and_1_down_only_at_120_dpi(scale, expected):
    assert luna_style.header_label_shift(scale) == expected


def header_at_120_dpi(style, position, element=QStyle.CE_HeaderSection):
    option = QStyleOptionHeader()
    option.rect = QRect(0, 0, 40, 20)
    option.state = QStyle.State_Enabled
    option.position = position
    return painted_at_scale(1.25, 40, 20, lambda p: style.drawControl(element, option, p))


def test_header_section_at_120_dpi_has_a_white_top_row_three_shaded_bottom_rows_and_an_inset_separator(style):
    image = header_at_120_dpi(style, QStyleOptionHeader.SectionPosition.Middle)

    assert {
        "rows": [hex_at(image, 20, y) for y in (0, 1, 21, 22, 23, 24)],
        "dark": [hex_at(image, 49, y) for y in (3, 4, 20, 21)],
        "light": [hex_at(image, 0, y) for y in (3, 4, 20, 21)],
    } == {
        "rows": ["#FFFFFF", "#ECE9D8", "#ECE9D8", "#E2DECD", "#D6D2C2", "#CBC7B8"],
        "dark": ["#ECE9D8", "#C7C5B2", "#C7C5B2", "#ECE9D8"],
        "light": ["#ECE9D8", "#FFFFFF", "#FFFFFF", "#ECE9D8"],
    }


def test_first_header_section_at_120_dpi_has_no_light_line_on_its_left(style):
    image = header_at_120_dpi(style, QStyleOptionHeader.SectionPosition.Beginning)

    assert hex_at(image, 0, 10) == "#ECE9D8"


def test_empty_header_area_at_120_dpi_continues_the_shaded_rows_after_the_light_line_of_the_last_separator(style):
    image = header_at_120_dpi(style, QStyleOptionHeader.SectionPosition.End, QStyle.CE_HeaderEmptyArea)

    assert {
        "rows": [hex_at(image, 20, y) for y in (0, 1, 22, 23, 24)],
        "light": [hex_at(image, 0, y) for y in (3, 4)],
        "end": hex_at(image, 49, 10),
    } == {
        "rows": ["#FFFFFF", "#ECE9D8", "#E2DECD", "#D6D2C2", "#CBC7B8"],
        "light": ["#ECE9D8", "#FFFFFF"],
        "end": "#ECE9D8",
    }


def slider_at_120_dpi(style, orientation, rect, ticks=QSlider.NoTicks):
    option = QStyleOptionSlider()
    option.tickPosition, option.tickInterval = ticks, 25
    option.rect = rect
    option.orientation = orientation
    option.state = QStyle.State_Enabled | (
        QStyle.State_Horizontal if orientation == Qt.Horizontal else QStyle.State_None
    )
    option.minimum, option.maximum, option.sliderPosition, option.sliderValue = 0, 100, 25, 25
    option.subControls = QStyle.SC_SliderGroove | QStyle.SC_SliderHandle | QStyle.SC_SliderTickmarks
    return painted_at_scale(
        1.25, rect.width(), rect.height(), lambda p: style.drawComplexControl(QStyle.CC_Slider, option, p)
    )


def inked(image, points):
    return [hex_at(image, x, y) != WINDOW_FACE for x, y in points]


def test_horizontal_slider_at_120_dpi_points_a_13_by_26_thumb_down_over_a_four_row_groove_inset_by_ten(style):
    image = slider_at_120_dpi(style, Qt.Horizontal, QRect(0, 0, 146, 28))

    assert {
        "groove": [hex_at(image, 100, y) for y in (12, 13, 16, 17)],
        "groove ends": inked(image, [(9, 14), (10, 14), (172, 14), (173, 14)]),
        "thumb sides": inked(image, [(47, 8), (48, 8), (60, 8), (61, 8)]),
        "thumb ends": inked(image, [(54, 2), (54, 3), (54, 28), (54, 30)]),
        "point": inked(image, [(49, 27), (59, 27)]),
    } == {
        "groove": [WINDOW_FACE, "#9C9E9C", "#FFFFFF", WINDOW_FACE],
        "groove ends": [False, True, True, False],
        "thumb sides": [False, True, True, False],
        "thumb ends": [False, True, True, False],
        "point": [False, False],
    }


def test_horizontal_slider_at_120_dpi_with_ticks_below_keeps_its_pointed_thumb_above_aca899_tick_marks(style):
    image = slider_at_120_dpi(style, Qt.Horizontal, QRect(0, 0, 146, 34), QSlider.TicksBelow)
    under_the_thumb = {hex_at(image, x, y) for x in range(image.width()) for y in range(30, image.height())}

    assert (inked(image, [(54, 3), (54, 28)]), "#ACA899" in under_the_thumb) == ([True, True], True)


def test_vertical_slider_at_120_dpi_points_its_thumb_right_across_rows_35_through_47_at_one_quarter(style):
    image = slider_at_120_dpi(style, Qt.Vertical, QRect(0, 0, 30, 104))

    assert {
        "groove": inked(image, [(12, 80), (13, 80), (16, 80), (17, 80)]),
        "thumb sides": inked(image, [(8, 34), (8, 35), (8, 47), (8, 48)]),
        "thumb ends": inked(image, [(2, 40), (3, 40), (28, 40), (30, 40)]),
    } == {
        "groove": [False, True, True, False],
        "thumb sides": [False, True, True, False],
        "thumb ends": [False, True, True, False],
    }


def field_at_120_dpi(style, control, option, rect, enabled):
    option.rect = rect
    option.state = QStyle.State_Enabled if enabled else QStyle.State_None
    option.subControls = QStyle.SC_All
    image = painted_at_scale(1.25, rect.width(), rect.height(), lambda p: style.drawComplexControl(control, option, p))
    return image, image.width() - 1, image.height() - 1


def test_combo_box_at_120_dpi_has_a_one_device_pixel_border_and_a_19_pixel_plate_inside_a_white_ring(style):
    image, right, bottom = field_at_120_dpi(
        style, QStyle.CC_ComboBox, QStyleOptionComboBox(), QRect(0, 0, 136, 19), True
    )

    assert {
        "size": (right, bottom),
        "border": [
            hex_at(image, x, y) for x, y in ((0, 12), (1, 12), (right - 1, 12), (right, 12), (30, 22), (30, 23))
        ],
        "plate": [hex_at(image, x, 12) != "#FFFFFF" for x in (right - 21, right - 20, right - 2, right - 1)],
    } == {
        "size": (169, 23),
        "border": ["#7F9DB9", "#FFFFFF", "#FFFFFF", "#7F9DB9", "#FFFFFF", "#7F9DB9"],
        "plate": [False, True, True, False],
    }


def test_disabled_combo_box_at_120_dpi_rings_its_window_face_field_in_f5f4ea_inside_a_c9c7ba_border(style):
    image, right, _ = field_at_120_dpi(style, QStyle.CC_ComboBox, QStyleOptionComboBox(), QRect(0, 0, 136, 19), False)

    assert [hex_at(image, x, 12) for x in (0, 1, 2, right - 22, right - 21, right - 1, right)] == [
        "#C9C7BA",
        "#F5F4EA",
        WINDOW_FACE,
        "#F5F4EA",
        "#FFFFFF",
        "#FFFFFF",
        "#C9C7BA",
    ]


def test_disabled_spin_box_at_120_dpi_keeps_its_blue_border_around_a_window_face_field_without_a_ring(style):
    image, right, _ = field_at_120_dpi(style, QStyle.CC_SpinBox, QStyleOptionSpinBox(), QRect(0, 0, 75, 24), False)

    assert [hex_at(image, x, 15) for x in (0, 1, right - 22, right - 21, right - 1, right)] == [
        "#7F9DB9",
        WINDOW_FACE,
        WINDOW_FACE,
        "#FFFFFF",
        "#FFFFFF",
        "#7F9DB9",
    ]


def test_spin_box_at_120_dpi_stacks_two_plates_of_13_device_rows_inside_a_white_ring(style):
    image, right, bottom = field_at_120_dpi(style, QStyle.CC_SpinBox, QStyleOptionSpinBox(), QRect(0, 0, 75, 24), True)

    assert {
        "size": (right, bottom),
        "column": [hex_at(image, right - 10, y) != "#FFFFFF" for y in (1, 2, 14, 15, 27, 28)],
        "sides": [hex_at(image, x, 8) != "#FFFFFF" for x in (right - 21, right - 20, right - 2, right - 1)],
    } == {
        "size": (93, 29),
        "column": [False, True, True, True, True, False],
        "sides": [False, True, True, False],
    }


def group_box_option(rect):
    option = QStyleOptionGroupBox()
    option.rect = rect
    option.text = "Options"
    option.state = QStyle.State_Enabled
    option.subControls = QStyle.SC_GroupBoxFrame | QStyle.SC_GroupBoxLabel
    return option


def test_group_box_frame_starts_half_way_down_its_title_which_stands_seven_pixels_in(style):
    option = group_box_option(QRect(0, 0, 130, 58))
    label = style.subControlRect(QStyle.CC_GroupBox, option, QStyle.SC_GroupBoxLabel)
    frame = style.subControlRect(QStyle.CC_GroupBox, option, QStyle.SC_GroupBoxFrame)

    assert (label.topLeft(), frame) == (QPoint(7, 0), QRect(0, label.height() // 2, 130, 58 - label.height() // 2))


def test_group_box_frame_at_120_dpi_is_one_device_pixel_thick(style):
    option = group_box_option(QRect(0, 0, 128, 56))
    image = painted_at_scale(1.25, 128, 56, lambda p: style.drawComplexControl(QStyle.CC_GroupBox, option, p))
    column = [hex_at(image, 120, y) for y in range(image.height())]

    assert [colour for colour in column if colour != WINDOW_FACE] == ["#D0D0BF", "#D0D0BF"]


def test_frame_at_120_dpi_is_one_device_pixel_thick(style):
    option = QStyleOptionFrame()
    option.rect = QRect(0, 0, 40, 23)
    image = painted_at_scale(1.25, 40, 23, lambda p: style.drawPrimitive(QStyle.PE_Frame, option, p))

    assert {
        "top": [hex_at(image, 25, y) for y in (0, 1)],
        "bottom": [hex_at(image, 25, y) for y in (27, 28)],
    } == {"top": ["#7F9DB9", WINDOW_FACE], "bottom": [WINDOW_FACE, "#7F9DB9"]}


def status_bar_column(style, scale, x):
    option = QStyleOption()
    option.rect = QRect(0, 0, 160, 20)
    image = painted_at_scale(scale, 160, 20, lambda p: style.drawPrimitive(QStyle.PE_PanelStatusBar, option, p))
    return [hex_at(image, x, y) for y in range(image.height())]


def test_status_bar_at_120_dpi_shades_four_device_rows_from_its_top_and_nine_from_its_bottom(style):
    assert status_bar_column(style, 1.25, 120) == [
        *("#969286", "#B8BCB0", "#D6D6C5", "#E8E4D2"),
        *[WINDOW_FACE] * 12,
        *("#EEEAD6", "#ECEAD6", "#EBE8D6", "#E8E6D4", "#E6E5D0", "#E2E0CB", "#DED9C6", "#DCD6C6", "#D8DCC8"),
    ]


def test_status_bar_at_120_dpi_starts_under_a_highlight_that_fades_out_by_its_41st_device_pixel(style):
    option = QStyleOption()
    option.rect = QRect(0, 0, 160, 20)
    image = painted_at_scale(1.25, 160, 20, lambda p: style.drawPrimitive(QStyle.PE_PanelStatusBar, option, p))

    assert [hex_at(image, x, 10) for x in (0, 41, 120)] == ["#EEF0EA", WINDOW_FACE, WINDOW_FACE]


def status_pane_frame(style, scale):
    option = QStyleOption()
    option.rect = QRect(0, 0, 80, 20)
    return painted_at_scale(scale, 80, 20, lambda p: style.drawPrimitive(QStyle.PE_FrameStatusBarItem, option, p))


def test_status_pane_at_120_dpi_ends_in_a_dark_then_a_white_device_column_between_the_shaded_rows(style):
    image = status_pane_frame(style, 1.25)

    assert [[hex_at(image, x, y) for x in (97, 98, 99)] for y in (3, 4, 22, 23)] == [
        [WINDOW_FACE] * 3,
        [WINDOW_FACE, "#CAC6B2", "#FFFFFF"],
        [WINDOW_FACE, "#CAC6B2", "#FFFFFF"],
        [WINDOW_FACE] * 3,
    ]


def test_status_pane_at_96_dpi_has_no_frame(style):
    image = status_pane_frame(style, 1)

    assert count_of(image, WINDOW_FACE) == 80 * 20


def test_status_bar_at_96_dpi_stays_a_flat_face_under_one_line(style):
    assert status_bar_column(style, 1, 120) == ["#ACA899", *[WINDOW_FACE] * 19]


@pytest.mark.parametrize(("scale", "side"), [(1, 13), (1.5, 16), (2, 25)])
def test_check_mark_matches_xp_dpi_resource(style, scale, side):
    import numpy as np

    from .luna_sprites import sprite, sprites_available

    if not sprites_available():
        pytest.skip("requires the Blue Luna resources from the XP media")
    option = button_option(style, QRect(0, 0, 13, 13), QStyle.State_On)
    image = painted_at_scale(scale, 13, 13, lambda p: style.drawPrimitive(QStyle.PE_IndicatorCheckBox, option, p))
    native = sprite("button.checkbox", 4, f"CheckBox{side}.bmp").convert("RGB")

    def mask(im):
        rgb = np.asarray(im, dtype=int)
        return rgb[:, :, 1] - rgb[:, :, 0] > 64

    actual = mask(qimage_to_pil(image).resize(native.size, Image.Resampling.LANCZOS))
    expected = mask(native)
    if scale == 1:
        assert np.array_equal(actual, expected)
    else:
        assert (actual & expected).sum() / (actual | expected).sum() > 0.90


@pytest.mark.parametrize(
    ("state", "selection", "control"),
    (
        ("normal", "off", "off"),
        ("normal", "on", "on"),
        ("normal", "mixed", "mixed"),
        ("disabled", "on", "disabled"),
    ),
)
def test_120dpi_checkbox_native_face_matches_xp(qt_app, state, selection, control):
    folder = REFERENCES / "themes/winxp/widget-gallery"
    geometry = json.loads((folder / "geometry.json").read_text())
    left, top, _, _ = geometry["client"]
    x, y, _, height = geometry["controls"][f"checkbox/{control}"]
    # The reference face is 16 pixels, centered in the Win32 control.
    y += (height - 16) // 2
    with Image.open(folder / "active.png") as native:
        expected = native.convert("RGB").crop((left + x, top + y, left + x + 16, top + y + 16))
    actual = rgb565(qimage_to_pil(luna_style.checkbox_120_image(state, selection)))
    assert actual.tobytes() == expected.tobytes()


def test_spin_box_arrows_at_one_and_a_half_scale_are_whole_device_pixels_without_blended_edges(style):
    option = QStyleOptionSpinBox()
    option.rect = QRect(0, 0, 60, 21)
    option.state = QStyle.State_Enabled
    option.palette = luna_style.luna_palette()
    image = painted_at_scale(1.5, 60, 21, lambda painter: style.drawComplexControl(QStyle.CC_SpinBox, option, painter))

    assert count_of(image, "#4D6185") == uniform_cells(luna_style.ARROWS["up"], 1.5) + uniform_cells(
        luna_style.ARROWS["down"], 1.5
    )


def test_checked_check_box_is_13_square_with_border_and_green_tick(style):
    image = paint_indicator(style, QStyle.PE_IndicatorCheckBox, QStyle.State_On)

    assert [hex_at(image, 0, 0), hex_at(image, 12, 12), hex_at(image, 1, 1)] == ["#1C5180", "#1C5180", "#DCDCD7"]
    assert count_of(image, "#21A121") >= 12


def test_unchecked_check_box_has_no_green(style):
    image = paint_indicator(style, QStyle.PE_IndicatorCheckBox, QStyle.State_None)

    assert count_of(image, "#21A121") == 0


def test_selected_radio_button_has_round_border_and_green_dot(style):
    image = paint_indicator(style, QStyle.PE_IndicatorRadioButton, QStyle.State_On)

    assert hex_at(image, 0, 0) == WINDOW_FACE
    # The SP3 13px radio has a highlight above and to the left of the centre.
    centre = image.pixelColor(6, 6).getRgb()[:3]
    assert centre == pytest.approx((56, 185, 53), abs=4)
    assert image.pixelColor(5, 5).green() > centre[1] > image.pixelColor(7, 7).green()
    assert hex_at(image, 0, 6) != WINDOW_FACE


def test_radio_button_at_120_dpi_is_a_16_pixel_face_one_device_row_under_the_centre_of_its_box(style):
    option = QStyleOptionButton()
    option.rect = QRect(0, 4, 13, 13)
    option.state = QStyle.State_Enabled | QStyle.State_On
    image = painted_at_scale(1.25, 20, 22, lambda p: style.drawPrimitive(QStyle.PE_IndicatorRadioButton, option, p))
    rows = [y for y in range(image.height()) if any(inked(image, [(x, y) for x in range(image.width())]))]
    columns = [x for x in range(image.width()) if any(inked(image, [(x, y) for y in range(image.height())]))]

    assert (columns[0], columns[-1], rows[0], rows[-1]) == (0, 15, 6, 21)


@pytest.mark.parametrize(("scale", "margins"), [(1, [None, None]), (1.25, [0, 0])])
def test_toolbar_keeps_its_buttons_against_its_edges_only_at_120_dpi(scale, margins):
    metrics = (QStyle.PM_ToolBarFrameWidth, QStyle.PM_ToolBarItemMargin)

    assert [luna_style.metric_at(metric, scale) for metric in metrics] == margins


@pytest.mark.parametrize(("captioned_at_120_dpi", "width"), [(False, 37), (True, 33)])
def test_tool_button_is_four_pixels_narrower_than_fusion_when_captioned_at_120_dpi(captioned_at_120_dpi, width):
    assert luna_style.tool_button_size(QSize(37, 37), captioned_at_120_dpi) == QSize(width, 37)


def test_disabled_toolbar_caption_at_120_dpi_is_etched_under_the_16_pixel_image_row(qt_app, style):
    bar = QToolBar()
    bar.setStyle(style)
    bar.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
    blank = QPixmap(13, 13)
    blank.fill(Qt.transparent)
    bar.addAction(QIcon(blank), "Next").setEnabled(False)
    bar.setGeometry(0, 0, 200, 30)
    bar.show()
    button = bar.findChildren(QToolButton)[-1]
    button.setGeometry(0, 0, 38, 30)
    option = QStyleOptionToolButton()
    button.initStyleOption(option)
    option.palette = luna_style.luna_palette()
    option.palette.setCurrentColorGroup(QPalette.Disabled)
    image = painted_at_scale(1.25, 38, 30, lambda p: style.drawControl(QStyle.CE_ToolButtonLabel, option, p, button))
    ink = {
        hex_at(image, x, y): y
        for y in range(image.height())
        for x in range(image.width())
        if hex_at(image, x, y) != WINDOW_FACE
    }

    assert {"colours": sorted(ink), "below the image row": min(ink.values()) >= 17} == {
        "colours": ["#ACA899", "#FFFFFF"],
        "below the image row": True,
    }


def test_text_area_keeps_two_pixels_of_document_margin_inside_its_one_pixel_frame(qt_app, style):
    area = QPlainTextEdit()
    style.polish(area)

    assert area.document().documentMargin() == 2


def test_scroll_area_frame_at_a_fractional_120_dpi_origin_fills_up_to_its_border_with_the_viewport_colour(
    qt_app, style
):
    area = QPlainTextEdit()
    area.setPalette(luna_style.luna_palette())
    option = QStyleOptionFrame()
    option.rect = QRect(0, 0, 60, 40)

    def paint(painter):
        painter.translate(1, 1)
        style.drawPrimitive(QStyle.PE_Frame, option, painter, area)

    image = painted_at_scale(1.25, 62, 42, paint)

    assert {
        "left to right": [hex_at(image, x, 25) for x in (0, 1, 2, 3, 73, 74, 75, 76)],
        "top to bottom": [hex_at(image, 30, y) for y in (0, 1, 2, 3, 48, 49, 50, 51)],
    } == {
        "left to right": [
            WINDOW_FACE,
            "#7F9DB9",
            "#FFFFFF",
            WINDOW_FACE,
            WINDOW_FACE,
            "#FFFFFF",
            "#7F9DB9",
            WINDOW_FACE,
        ],
        "top to bottom": [
            WINDOW_FACE,
            "#7F9DB9",
            "#FFFFFF",
            WINDOW_FACE,
            WINDOW_FACE,
            "#FFFFFF",
            "#7F9DB9",
            WINDOW_FACE,
        ],
    }


def test_combo_box_has_blue_drop_button_in_its_right_17_pixels(style):
    option = QStyleOptionComboBox()
    option.rect = QRect(0, 0, 120, 21)
    option.state = QStyle.State_Enabled
    option.palette = luna_style.luna_palette()
    image = painted(120, 21, lambda painter: style.drawComplexControl(QStyle.CC_ComboBox, option, painter))
    button_pixel = image.pixelColor(110, 5)

    assert [hex_at(image, 119, 10), hex_at(image, 50, 10), hex_at(image, 102, 10)] == ["#7F9DB9", "#FFFFFF", "#FFFFFF"]
    assert button_pixel.blue() > button_pixel.red() + 20
    assert count_of(image, "#4D6185") >= 9
    assert style.subControlRect(QStyle.CC_ComboBox, option, QStyle.SC_ComboBoxArrow).width() == 17


def test_selected_tab_has_orange_top_rows(gallery):
    tab_bar = gallery.findChild(QTabWidget).tabBar()
    selected_rect = tab_bar.tabRect(tab_bar.currentIndex())
    image = tab_bar.grab().toImage()
    centre_x = selected_rect.center().x()

    assert [hex_at(image, centre_x, selected_rect.top() + row) for row in range(3)] == ["#E68B2C", "#FFC83C", "#FFC73C"]
    assert hex_at(image, tab_bar.tabRect(0).center().x(), selected_rect.top() + 2) != "#FFC73C"


def test_selected_menu_item_is_highlight_blue(style):
    image = paint_menu_item(style, QStyle.State_Enabled | QStyle.State_Selected)

    assert hex_at(image, 150, 3) == "#316AC5"


def test_unselected_menu_item_is_white_and_separator_is_grey(style):
    plain = paint_menu_item(style, QStyle.State_Enabled)
    separator = paint_menu_item(style, QStyle.State_Enabled, QStyleOptionMenuItem.MenuItemType.Separator)

    assert [hex_at(plain, 150, 3), hex_at(separator, 100, 2), hex_at(separator, 100, 3)] == [
        "#FFFFFF",
        "#ACA899",
        "#FFFFFF",
    ]


def test_menu_row_is_21_high_and_separator_6_high(style):
    option = QStyleOptionMenuItem()
    option.text = "Open"
    separator = QStyleOptionMenuItem()
    separator.menuItemType = QStyleOptionMenuItem.MenuItemType.Separator
    heights = [style.sizeFromContents(QStyle.CT_MenuItem, item, QSize(80, 20)).height() for item in (option, separator)]

    assert heights == [21, 6]


def test_progress_bar_at_60_percent_draws_green_chunks_with_two_pixel_gaps(gallery):
    bar = gallery.findChild(QProgressBar)
    image = bar.grab().toImage()
    row = [hex_at(image, x, bar.height() // 2) for x in range(image.width())]
    runs = "".join("g" if colour == "#39E63A" else "." for colour in row)

    assert runs.count("gggggggg") == 9
    assert "gggggggg..gggggggg" in runs


def test_gallery_grab_is_one_to_one_with_requested_size(gallery):
    image = gallery.grab().toImage()

    assert (image.width(), image.height(), image.devicePixelRatio()) == (*GALLERY_SIZE, 1.0)


def test_ok_button_bevel_matches_display_properties_reference(gallery):
    reference = Image.open(REFERENCES / "xpdisplayprop-1x.png").convert("RGB").crop(OK_BUTTON_IN_DISPLAY_PROPERTIES)
    ours = qimage_to_pil(gallery.grab().toImage()).crop(
        (BUTTON_LEFT, BUTTON_ROW_TOP, BUTTON_LEFT + BUTTON_SIZE[0], BUTTON_ROW_TOP + BUTTON_SIZE[1])
    )

    assert comparison_pixels(reference, ours, OK_LABEL_MASK) <= PIXEL_BUDGET * reference.width * reference.height


def test_previews_are_written(gallery):
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    ours = qimage_to_pil(gallery.grab().toImage())
    ours.resize((ours.width * 2, ours.height * 2), Image.NEAREST).save(PREVIEW_DIR / "gallery.png")
    display = Image.open(REFERENCES / "xpdisplayprop-1x.png").convert("RGB")
    time_date = Image.open(REFERENCES / "xptimedate.png").convert("RGB")
    crops = [display.crop((0, 30, 404, 130)), display.crop((0, 300, 404, 455)), time_date.crop((0, 60, 404, 130))]
    sheet = Image.new("RGB", (404, ours.height + sum(crop.height for crop in crops)), WINDOW_FACE)
    sheet.paste(ours, (0, 0))
    offset = ours.height
    for crop in crops:
        sheet.paste(crop, (0, offset))
        offset += crop.height
    sheet.save(PREVIEW_DIR / "controls-compare.png")

    assert (PREVIEW_DIR / "gallery.png").exists() and (PREVIEW_DIR / "controls-compare.png").exists()


@pytest.mark.parametrize("enabled", (True, False))
def test_spin_button_column_has_no_divider_between_arrows(style, enabled):
    spin, combo = QStyleOptionSpinBox(), QStyleOptionComboBox()
    for option in (spin, combo):
        option.rect = QRect(0, 0, 60, 21)
        option.state = QStyle.State_Enabled if enabled else QStyle.State_None
        option.palette = luna_style.luna_palette()
    spin_image = painted(60, 21, lambda p: style.drawComplexControl(QStyle.CC_SpinBox, spin, p))
    combo_image = painted(60, 21, lambda p: style.drawComplexControl(QStyle.CC_ComboBox, combo, p))
    column = luna_style.drop_column(spin.rect).adjusted(1, 1, -1, -1)
    # The clear strip beside the glyphs must have the same uninterrupted surface as a combo arrow button.
    x = column.left() + 1
    assert [hex_at(spin_image, x, y) for y in range(column.top(), column.bottom() + 1)] == [
        hex_at(combo_image, x, y) for y in range(column.top(), column.bottom() + 1)
    ]


def test_menu_item_icon_at_one_and_a_half_scale_sits_in_the_middle_of_its_row(style):
    small, large = QPixmap(16, 16), QPixmap(24, 24)
    small.fill(QColor("#0000FF"))
    large.fill(QColor("#FF0000"))
    icon = QIcon(small)
    icon.addPixmap(large)
    option = QStyleOptionMenuItem()
    option.rect = QRect(0, 0, 160, 21)
    option.state = QStyle.State_Enabled
    option.palette = luna_style.luna_palette()
    option.menuItemType = QStyleOptionMenuItem.MenuItemType.Normal
    option.text = "ICON.zip"
    option.icon = icon
    image = painted_at_scale(1.5, 160, 21, lambda painter: style.drawControl(QStyle.CE_MenuItem, option, painter))
    red_rows = [y for y in range(image.height()) if hex_at(image, 12, y) == "#FF0000"]

    assert (red_rows[0], red_rows[-1]) == (4, 27)  # the 24 pixel picture, 2.5 logical pixels from the top


@pytest.mark.parametrize(
    "state,expected",
    [
        (QStyle.State_Enabled, "#FFFFFF"),
        (QStyle.State_Enabled | QStyle.State_MouseOver, "#fff3ce"),
        (QStyle.State_Enabled | QStyle.State_Sunken, "#d6cfc6"),
        (QStyle.State_Enabled | QStyle.State_On, "#d6cfc6"),
        (QStyle.State_None, "#f7f7ef"),
    ],
)
def test_native_120dpi_button_faces_keep_fixed_device_edges(style, state, expected):
    images = []
    for width in (82, 150):
        image = QImage(round(width * 1.25), 30, QImage.Format_RGB32)
        image.setDevicePixelRatio(1.25)
        image.fill(QColor(WINDOW_FACE))
        option = QStyleOptionButton()
        option.rect = QRect(0, 0, width, 24)
        option.state = state
        painter = QPainter(image)
        style.drawControl(QStyle.CE_PushButtonBevel, option, painter)
        painter.end()
        # Width changes must not stretch the corner geometry.
        images.append(image)
        actual = image.pixelColor(image.width() // 2, 2)
        target = QColor(expected)
        assert max(abs(a - b) for a, b in zip(actual.getRgb()[:3], target.getRgb()[:3], strict=True)) <= 8
    assert images[0].copy(0, 0, 5, 5) == images[1].copy(0, 0, 5, 5)


def test_native_120dpi_default_ring_reuses_button_face(style):
    image = QImage(103, 30, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    image.fill(QColor(WINDOW_FACE))
    option = button_option(style, QRect(0, 0, 82, 24), QStyle.State_None)
    option.features = QStyleOptionButton.DefaultButton
    painter = QPainter(image)
    style.drawControl(QStyle.CE_PushButtonBevel, option, painter)
    painter.end()
    top = image.pixelColor(51, 2)
    bottom = image.pixelColor(51, 27)
    assert top.blue() > top.red() and bottom.blue() > bottom.red()
    assert top.lightness() > bottom.lightness()


@pytest.mark.parametrize("origin,width,expected_left", [(0, 82, 34), (2, 86, 36)])
def test_native_120dpi_button_centres_stock_label_on_device_grid(style, origin, width, expected_left):
    from chicago95ui import win9x_ui_font

    font = win9x_ui_font("1998", 1.25)
    if font is None:
        pytest.skip("native 120-DPI stock font is not installed")
    image = QImage(int((origin + width) * 1.25 + 0.5), 30, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    image.fill(QColor("white"))
    option = button_option(style, QRect(origin, 0, width, 24), QStyle.State_None)
    option.text = "Button"
    painter = QPainter(image)
    painter.setFont(font)
    style.drawControl(QStyle.CE_PushButtonLabel, option, painter)
    painter.end()
    ink = [(x, y) for y in range(30) for x in range(image.width()) if image.pixelColor(x, y).red() < 100]
    expected_left += int(origin * 1.25 + 0.5)
    assert min(x for x, y in ink) == expected_left
    assert max(x for x, y in ink) == expected_left + 34
    assert (min(y for x, y in ink), max(y for x, y in ink)) == (10, 19)


def test_selected_luna_list_at_120_dpi_has_a_white_device_pixel_between_the_blue_frame_and_row(style):
    from PySide6.QtWidgets import QWidget

    window = QWidget()
    window.resize(144, 40)
    view = QListWidget(window)
    view.setGeometry(10, 4, 130, 30)
    view.addItem("Selected")
    view.setCurrentRow(0)
    style_tree(window, style)
    window.setPalette(luna_style.luna_palette())
    image = QImage(180, 50, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    window.render(image)
    points = [(90, 6), (14, 10), (173, 10), (90, 7)]
    assert [image.pixelColor(column, row) for column, row in points] == [
        QColor("white"),
        QColor("white"),
        QColor("white"),
        view.palette().color(QPalette.Highlight),
    ]


def test_luna_group_with_the_120_dpi_stock_font_crosses_the_title_on_device_row_eight(style):
    from chicago95ui import win9x_ui_font
    from PySide6.QtWidgets import QGroupBox, QWidget

    window = QWidget()
    window.resize(144, 64)
    group = QGroupBox("Options", window)
    group.setGeometry(10, 2, 130, 58)
    group.setFont(win9x_ui_font("1998", 1.25))
    style_tree(window, style)
    window.setPalette(luna_style.luna_palette())
    image = QImage(180, 80, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    window.render(image)
    assert [hex_at(image, 90, row) for row in (10, 11)] == [WINDOW_FACE, "#D0D0BF"]


def test_selected_general_tab_at_120_dpi_ends_on_device_column_63(style):
    from chicago95ui import win9x_ui_font

    bar = QTabBar()
    bar.setStyle(style)
    bar.setFont(win9x_ui_font("1998", 1.25))
    bar.setExpanding(False)
    bar.addTab("General")
    bar.addTab("Details")
    option = QStyleOptionTab()
    bar.initStyleOption(option, 0)
    option.rect = QRect(0, 0, 50, 20)
    image = painted_at_scale(1.25, 100, 24, lambda p: style.drawControl(QStyle.CE_TabBarTabShape, option, p, bar))
    assert [hex_at(image, x, 10) for x in (62, 63, 64)] == ["#FCFCFE", "#919B9C", WINDOW_FACE]


@pytest.mark.parametrize("enabled", [True, False])
def test_luna_combo_at_120_dpi_starts_first_on_column_five_in_the_field_text_colour(style, enabled):
    from chicago95ui import win9x_ui_font
    from PySide6.QtWidgets import QComboBox

    combo = QComboBox()
    combo.setStyle(style)
    combo.setPalette(luna_style.luna_palette())
    combo.setFont(win9x_ui_font("1998", 1.25))
    combo.addItem("First")
    combo.resize(136, 19)
    combo.setEnabled(enabled)
    image = QImage(180, 30, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    painter = QPainter(image)
    painter.translate(2, 0)
    combo.render(painter, QPoint())
    painter.end()
    group = QPalette.Active if enabled else QPalette.Disabled
    assert image.pixelColor(8, 7) == combo.palette().color(group, QPalette.Text)
    assert image.pixelColor(7, 7) == combo.palette().color(group, QPalette.Base)


def test_selected_general_tab_at_120_dpi_has_ink_from_row_six_to_fifteen(style):
    from chicago95ui import win9x_ui_font

    option = QStyleOptionTab()
    option.rect = QRect(0, 0, 50, 20)
    option.shape = QTabBar.RoundedNorth
    option.position = QStyleOptionTab.TabPosition.Beginning
    option.state = QStyle.State_Enabled | QStyle.State_Selected
    option.text = "General"
    option.palette = luna_style.luna_palette()
    image = QImage(80, 32, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    image.fill(Qt.white)
    painter = QPainter(image)
    painter.translate(1, 2)
    painter.setFont(win9x_ui_font("1998", 1.25))
    style.drawControl(QStyle.CE_TabBarTabLabel, option, painter)
    painter.end()
    rows = [row - 3 for row in range(image.height()) if any(hex_at(image, x, row) == "#000000" for x in range(65))]
    assert (min(rows), max(rows)) == (6, 15)


def test_selected_luna_tab_at_120_dpi_has_three_corner_columns_before_the_solid_orange_cap(style):
    image = tab_at_120_dpi(style, QStyle.State_Enabled | QStyle.State_Selected)
    solid = [column for column in range(image.width()) if hex_at(image, column, 0) == "#E68B2C"]
    assert (min(solid), max(solid)) == (8, 66)


def test_expanding_luna_tab_at_120_dpi_fills_its_allocated_half_of_a_240_pixel_bar(style):
    bar = QTabBar()
    bar.setStyle(style)
    bar.addTab("One")
    bar.addTab("Two")
    bar.resize(192, 20)
    bar.setExpanding(True)
    option = QStyleOptionTab()
    bar.initStyleOption(option, 0)
    image = painted_at_scale(1.25, 192, 24, lambda p: style.drawControl(QStyle.CE_TabBarTabShape, option, p, bar))
    assert hex_at(image, 119, 10) == "#FCFCFE"


@pytest.mark.parametrize(
    ("orientation", "rect", "positions", "colours"),
    [
        (Qt.Horizontal, QRect(0, 0, 146, 28), [(100, 14), (100, 15)], ["f7f3ef", "f7efe7"]),
        (Qt.Vertical, QRect(0, 0, 30, 104), [(14, 80), (15, 80)], ["efebe7", "f7f3ef"]),
    ],
)
def test_slider_at_120_dpi_samples_both_device_pixels_inside_the_groove(style, orientation, rect, positions, colours):
    image = rgb565(qimage_to_pil(slider_at_120_dpi(style, orientation, rect)))

    assert [bytes(image.getpixel(point)).hex() for point in positions] == colours


@pytest.mark.parametrize("title", ["Options", ""])
def test_group_box_at_120_dpi_has_a_solid_bottom_rail_four_pixels_from_the_corner(style, title):
    option = group_box_option(QRect(0, 0, 128, 56))
    option.text = title
    image = painted_at_scale(1.25, 128, 56, lambda p: style.drawComplexControl(QStyle.CC_GroupBox, option, p))

    assert rgb565(qimage_to_pil(image)).getpixel((4, 69)) == (214, 211, 189)


def test_disabled_radio_at_120_dpi_keeps_its_dot_inside_the_middle_eight_rows(style):
    option = QStyleOptionButton()
    option.rect = QRect(0, 4, 13, 13)
    option.state = QStyle.State_On
    image = painted_at_scale(1.25, 20, 22, lambda p: style.drawPrimitive(QStyle.PE_IndicatorRadioButton, option, p))
    pixels = rgb565(qimage_to_pil(image))
    rows = [row for row in range(9, 19) if pixels.getpixel((7, row)) != (239, 235, 222)]

    assert rows == list(range(10, 18))


def test_resting_details_tab_at_120_dpi_ends_on_column_113_with_two_light_columns_beside_it(style):
    from chicago95ui import win9x_ui_font

    bar = QTabBar()
    bar.setStyle(style)
    bar.setFont(win9x_ui_font("1998", 1.25))
    bar.setExpanding(False)
    bar.addTab("General")
    bar.addTab("Details")
    option = QStyleOptionTab()
    bar.initStyleOption(option, 1)
    option.rect = QRect(50, 0, 45, 20)
    image = painted_at_scale(1.25, 100, 24, lambda p: style.drawControl(QStyle.CE_TabBarTabShape, option, p, bar))
    pixels = rgb565(qimage_to_pil(image))

    assert [pixels.getpixel((column, 10)) for column in range(113, 117)] == [
        (148, 166, 181),
        (247, 239, 222),
        (247, 239, 222),
        (239, 235, 222),
    ]


@pytest.mark.parametrize(
    ("orientation", "rect", "corners"),
    [
        (Qt.Horizontal, QRect(0, 0, 146, 18), [(0, 1), (19, 1), (56, 1)]),
        (Qt.Vertical, QRect(0, 0, 18, 104), [(1, 0), (21, 0), (1, 43)]),
    ],
)
def test_scrollbar_at_120_dpi_has_white_top_corners_on_its_raised_tiles(style, orientation, rect, corners):
    option = QStyleOptionSlider()
    option.rect = rect
    option.orientation = orientation
    option.state = QStyle.State_Enabled | (
        QStyle.State_Horizontal if orientation == Qt.Horizontal else QStyle.State_None
    )
    option.minimum, option.maximum, option.pageStep, option.sliderPosition = 0, 80, 20, 25
    image = painted_at_scale(
        1.25, rect.width(), rect.height(), lambda p: style.drawComplexControl(QStyle.CC_ScrollBar, option, p)
    )

    assert [hex_at(image, *corner) for corner in corners] == ["#FFFFFF"] * len(corners)


def test_button_at_120_dpi_has_a_light_right_bevel_and_a_darker_left_bevel(style):
    option = button_option(style, QRect(0, 0, 84, 24), QStyle.State_Enabled)
    image = painted_at_scale(1.25, 84, 24, lambda p: style.drawControl(QStyle.CE_PushButtonBevel, option, p))
    pixels = rgb565(qimage_to_pil(image))

    assert [pixels.getpixel((column, 15)) for column in (0, 104)] == [(231, 223, 214), (247, 239, 231)]


def test_pressed_button_at_120_dpi_starts_its_inner_shadow_on_device_row_two(style):
    option = button_option(style, QRect(0, 0, 84, 24), QStyle.State_Sunken)
    image = painted_at_scale(1.25, 84, 24, lambda p: style.drawControl(QStyle.CE_PushButtonBevel, option, p))

    assert rgb565(qimage_to_pil(image)).getpixel((10, 2)) == (214, 207, 198)


def test_spin_plate_at_120_dpi_has_a_darker_left_rim_than_right_at_row_fourteen(style):
    image, _, _ = field_at_120_dpi(style, QStyle.CC_SpinBox, QStyleOptionSpinBox(), QRect(0, 0, 75, 24), True)
    pixels = rgb565(qimage_to_pil(image))

    assert [pixels.getpixel((column, 14)) for column in (73, 91)] == [(181, 203, 247), (189, 203, 247)]


@pytest.mark.parametrize("height", [24, 40])
def test_pressed_button_at_120_dpi_has_a_three_pixel_inner_bevel_above_its_face(style, height):
    option = button_option(style, QRect(0, 0, 84, height), QStyle.State_Sunken)
    image = painted_at_scale(1.25, 84, height, lambda p: style.drawControl(QStyle.CE_PushButtonBevel, option, p))
    pixels = rgb565(qimage_to_pil(image))

    assert [pixels.getpixel((10, row)) for row in (5, 7)] == [(231, 231, 231), (231, 227, 222)]


def test_pressed_button_at_120_dpi_has_a_two_pixel_highlight_above_the_bottom_rim(style):
    option = button_option(style, QRect(0, 0, 84, 24), QStyle.State_Sunken)
    image = painted_at_scale(1.25, 84, 24, lambda p: style.drawControl(QStyle.CE_PushButtonBevel, option, p))
    pixels = rgb565(qimage_to_pil(image))

    assert [pixels.getpixel((10, row)) for row in (25, 26, 27)] == [(231, 227, 222), (239, 235, 231), (247, 243, 239)]


def test_177_pixel_slider_at_one_quarter_starts_its_thumb_on_local_column_47(style):
    image = slider_at_120_dpi(style, Qt.Horizontal, QRect(2, 0, 142, 25))

    assert inked(image, [(49, 8), (50, 8), (62, 8), (63, 8)]) == [False, True, True, False]
