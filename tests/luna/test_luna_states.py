import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QStyle

from . import luna_states
from .luna_tools_support import hex_rgb

STATES = ["normal", "hover", "pressed", "disabled"]


@pytest.fixture(scope="module")
def style(qt_app):
    import chicago95luna

    return chicago95luna.LunaStyle()


@pytest.fixture(scope="module")
def palette(qt_app):
    import chicago95luna

    return chicago95luna.luna_palette()


def colour_at(image, x, y):
    return image.pixelColor(x, y).name().upper()


def near(image, x, y, expected, tolerance=3):
    actual, wanted = image.pixelColor(x, y), hex_rgb(expected)
    return (
        max(abs(a - b) for a, b in zip((actual.red(), actual.green(), actual.blue()), wanted, strict=True)) <= tolerance
    )


def lightness_at(image, x, y):
    return image.pixelColor(x, y).lightness()


def test_states_gallery_is_written_for_the_preview(style, palette):
    luna_states.save_states_gallery(style, palette)
    assert (luna_states.PREVIEW_DIR / "states-gallery.png").stat().st_size > 0


@pytest.mark.parametrize(
    ("state", "x", "y", "colour"),
    [
        ("hover", 2, 10, "#FCCE71"),
        ("hover", 37, 2, "#FFF0CF"),
        ("hover", 37, 3, "#FDD889"),
        ("pressed", 37, 2, "#D1CCC1"),
        ("disabled", 37, 1, "#C9C7BA"),
        ("disabled", 37, 11, "#F5F4EA"),
        ("normal", 37, 1, "#003C74"),
    ],
)
def test_push_button_state_pixel(style, palette, state, x, y, colour):
    assert colour_at(luna_states.push_button(style, palette, state), x, y) == colour


def test_default_push_button_has_the_blue_ring_and_hover_default_has_the_orange_one(style, palette):
    default = luna_states.push_button(style, palette, "normal", default=True)
    hovered = luna_states.push_button(style, palette, "hover", default=True)
    assert (colour_at(default, 37, 2), colour_at(hovered, 2, 10)) == ("#CEE7FF", "#FCCE71")


def test_focus_rectangle_is_a_dotted_black_line(style, palette):
    image = luna_states.focus_rectangle(style, palette)
    top_row = [colour_at(image, x, 0) for x in range(40)]
    assert 5 < top_row.count("#000000") < 30 and top_row.count("#FFFFFF") > 5


@pytest.mark.parametrize("checked", [True, False])
@pytest.mark.parametrize(
    ("state", "x", "y", "colour"),
    [
        ("normal", 0, 6, "#1C5180"),
        ("hover", 11, 11, "#F8B330"),
        ("pressed", 1, 1, "#B0B0A7"),
        ("disabled", 0, 6, "#CAC8BB"),
        ("disabled", 6, 2, "#FFFFFF"),
    ],
)
def test_check_box_state_pixel(style, palette, checked, state, x, y, colour):
    image = luna_states.indicator(style, palette, QStyle.PE_IndicatorCheckBox, state, checked)
    assert colour_at(image, x, y) == colour


def test_disabled_checked_check_box_mark_is_cac8bb_and_enabled_mark_is_green(style, palette):
    marks = [
        colour_at(luna_states.indicator(style, palette, QStyle.PE_IndicatorCheckBox, state, True), 9, 3)
        for state in ("normal", "disabled")
    ]
    assert marks == ["#21A121", "#CAC8BB"]


@pytest.mark.parametrize("checked", [True, False])
@pytest.mark.parametrize(
    ("state", "x", "y", "colour"),
    [
        ("hover", 2, 6, "#FDD684"),
        ("hover", 10, 6, "#F9BD48"),
        ("pressed", 3, 3, "#B7B7AD"),
        ("disabled", 6, 2, luna_states.WINDOW_FACE),
    ],
)
def test_radio_button_state_pixel(style, palette, checked, state, x, y, colour):
    image = luna_states.indicator(style, palette, QStyle.PE_IndicatorRadioButton, state, checked)
    assert near(image, x, y, colour, 6)


@pytest.mark.parametrize(
    ("state", "y", "colour"),
    [("hover", 3, "#E3F4FF"), ("pressed", 3, "#83A0F0"), ("disabled", 3, "#F1F1EC")],
)
def test_combo_drop_button_state_pixel(style, palette, state, y, colour):
    assert near(luna_states.combo(style, palette, state), 110, y, colour, 5)


def test_combo_arrow_is_grey_when_disabled_and_slate_when_enabled(style, palette):
    arrows = [colour_at(luna_states.combo(style, palette, state), 107, 9) for state in ("normal", "disabled")]
    assert arrows == ["#4D6185", "#C9C9C2"]


@pytest.mark.parametrize(
    ("state", "y", "colour"),
    [("hover", 3, "#E3F4FF"), ("pressed", 3, "#83A0F0"), ("disabled", 3, "#F1F1EC")],
)
def test_spin_up_button_state_pixel(style, palette, state, y, colour):
    assert near(luna_states.spin(style, palette, state), 70, y, colour, 4)


def test_spin_down_button_stays_normal_while_the_up_button_is_hovered(style, palette):
    normal, hovered = (luna_states.spin(style, palette, state) for state in ("normal", "hover"))
    assert colour_at(hovered, 70, 17) == colour_at(normal, 70, 17)


@pytest.mark.parametrize(
    ("state", "x", "y", "colour"),
    [
        ("normal", 10, 2, "#91A7B4"),
        ("hover", 10, 2, "#E68B2C"),
        ("hover", 10, 3, "#FFC83C"),
        ("hover", 10, 4, "#FFC73C"),
        ("selected", 10, 0, "#E68B2C"),
    ],
)
def test_tab_state_pixel(style, palette, state, x, y, colour):
    assert colour_at(luna_states.tab(style, palette, state), x, y) == colour


def test_scroll_bar_trough_is_the_beige_gradient_across_the_bar(style, palette):
    image = luna_states.scroll_bar(style, palette, "disabled", QStyle.SC_None)
    assert [colour_at(image, x, 60) for x in (0, 15, 16)] == ["#EEEDE5", "#FEFEFB", "#EEEDE5"]


@pytest.mark.parametrize(
    ("state", "arrow"), [("normal", "#4D6185"), ("hover", "#4D6185"), ("pressed", "#4D6185"), ("disabled", "#C9C9C2")]
)
def test_scroll_bar_stepper_arrow_colour(style, palette, state, arrow):
    image = luna_states.scroll_bar(style, palette, state, QStyle.SC_ScrollBarSubLine)
    assert arrow in {colour_at(image, x, y) for x in range(5, 12) for y in range(5, 12)}


def test_scroll_bar_stepper_is_lighter_on_hover_and_darker_pressed(style, palette):
    lightness = [
        lightness_at(luna_states.scroll_bar(style, palette, state, QStyle.SC_ScrollBarSubLine), 3, 4)
        for state in ("hover", "normal", "pressed")
    ]
    assert lightness == sorted(lightness, reverse=True) and len(set(lightness)) == 3


def test_scroll_bar_slider_is_lighter_on_hover_and_darker_pressed(style, palette):
    lightness = [
        lightness_at(luna_states.scroll_bar(style, palette, state, QStyle.SC_ScrollBarSlider), 6, 32)
        for state in ("hover", "normal", "pressed")
    ]
    assert lightness == sorted(lightness, reverse=True) and len(set(lightness)) == 3


def test_scroll_bar_slider_has_the_four_line_grip_and_disabled_has_no_slider(style, palette):
    enabled = luna_states.scroll_bar(style, palette, "normal", QStyle.SC_None)
    disabled = luna_states.scroll_bar(style, palette, "disabled", QStyle.SC_None)
    grip = [colour_at(enabled, 8, y) for y in range(17, 100)].count("#8CB0F8")
    assert (grip, "#8CB0F8" in {colour_at(disabled, 8, y) for y in range(120)}) == (4, False)


def test_track_bar_groove_is_a_dark_a_light_and_a_white_row_as_in_the_theme_bitmap(style, palette):
    image = luna_states.track_bar(style, palette, "normal")
    column = [colour_at(image, 30, y) for y in range(image.height())]
    groove = column.index("#9D9C99")
    assert column[groove : groove + 4] == ["#9D9C99", "#F2F1E9", "#F0EDE0", "#FFFFFF"]


def test_track_bar_thumb_hover_has_the_orange_accent_and_normal_has_none(style, palette):
    def colours(state):
        image = luna_states.track_bar(style, palette, state)
        return {colour_at(image, x, y) for x in range(120) for y in range(30)}

    assert ("#FAC158" in colours("hover"), "#FAC158" in colours("normal")) == (True, False)


def test_track_bar_thumb_pressed_is_a_different_face_than_normal(style, palette):
    normal, pressed = (luna_states.track_bar(style, palette, state) for state in ("normal", "pressed"))
    assert normal != pressed


@pytest.mark.parametrize(
    ("state", "x", "y", "colour"),
    [
        ("normal", 20, 20, "#ECE9D8"),
        ("hover", 20, 20, "#FFFFFF"),
        ("hover", 0, 20, "#7A98AF"),
        ("pressed", 0, 20, "#9D9D92"),
    ],
)
def test_tool_button_state_pixel(style, palette, state, x, y, colour):
    assert colour_at(luna_states.tool_button(style, palette, state), x, y) == colour


def test_tool_button_is_flat_until_hovered(style, palette):
    image = luna_states.tool_button(style, palette, "normal")
    assert {colour_at(image, x, y) for x in range(40) for y in range(40)} == {"#ECE9D8"}


@pytest.mark.parametrize(
    ("state", "x", "y", "colour"),
    [
        ("normal", 10, 10, "#EBEADB"),
        ("hover", 10, 10, "#FAF8F3"),
        ("hover", 10, 17, "#FAAB00"),
        ("hover", 10, 18, "#FCC247"),
        ("hover", 10, 19, "#FAB218"),
        ("pressed", 0, 10, "#A5A597"),
        ("pressed", 1, 10, "#C1C2B8"),
        ("pressed", 2, 10, "#D0D1C9"),
        ("pressed", 10, 10, "#DEDFD8"),
        ("pressed", 10, 19, "#A5A597"),
    ],
)
def test_header_section_state_pixel(style, palette, state, x, y, colour):
    assert colour_at(luna_states.header_section(style, palette, state), x, y) == colour


def test_menu_item_selected_is_blue_and_normal_is_white(style, palette):
    states = ["normal", "selected"]
    assert [colour_at(luna_states.menu_item(style, palette, state), 100, 10) for state in states] == [
        "#FFFFFF",
        "#316AC5",
    ]


def test_menu_item_disabled_text_is_grey(style, palette):
    def darkest(state):
        image = luna_states.menu_item(style, palette, state)
        return min(image.pixelColor(x, y).lightness() for x in range(30, 80) for y in range(21))

    assert (darkest("disabled") > 120, darkest("normal") < 60) == (True, True)


@pytest.mark.parametrize(
    ("state", "fill", "border"),
    [("normal", "#FFFFFF", "#7F9DB9"), ("disabled", "#ECE9D8", "#7F9DB9")],
)
def test_line_edit_state_pixels(style, palette, state, fill, border):
    image = luna_states.line_edit(style, palette, state)
    assert [colour_at(image, 60, 10), colour_at(image, 0, 10)] == [fill, border]


def test_group_box_label_stays_blue_when_its_box_is_disabled_as_in_the_gallery_capture(style, palette):
    def bluest(state):
        image = luna_states.group_box(style, palette, state)
        return max(image.pixelColor(x, y).blue() - image.pixelColor(x, y).red() for x in range(120) for y in range(20))

    assert (bluest("normal") > 120, bluest("disabled") > 120) == (True, True)


def test_tree_box_keeps_its_shade_wherever_the_dotted_lines_set_the_brush_origin(qt_app):
    import chicago95lunawidgets as widgets

    def box_drawn_with(origin):
        image = QImage(9, 9, QImage.Format_RGB32)
        image.fill(Qt.white)
        painter = QPainter(image)
        painter.setBrushOrigin(origin)
        widgets.paint_branch_box(painter, QRect(0, 0, 9, 9), True)
        painter.end()
        return [[image.pixelColor(x, y).name() for x in range(9)] for y in range(9)]

    assert box_drawn_with(QPoint(13, 8)) == box_drawn_with(QPoint(0, 0))


@pytest.mark.parametrize(
    ("frame", "state", "limit"),
    [
        (0, QStyle.State_Enabled, 3),
        (1, QStyle.State_Enabled | QStyle.State_MouseOver, 3),
        (2, QStyle.State_Enabled | QStyle.State_Sunken, 3),
        (4, QStyle.State_Enabled | QStyle.State_On, 3),
        (5, QStyle.State_Enabled | QStyle.State_On | QStyle.State_MouseOver, 40),
        (6, QStyle.State_Enabled | QStyle.State_On | QStyle.State_Sunken, 5),
        (8, QStyle.State_Enabled | QStyle.State_NoChange, 3),
        (9, QStyle.State_Enabled | QStyle.State_NoChange | QStyle.State_MouseOver, 3),
        (10, QStyle.State_Enabled | QStyle.State_NoChange | QStyle.State_Sunken, 5),
    ],
)
def test_check_box_equals_its_frame_of_the_theme_bitmap(style, palette, frame, state, limit):
    from PIL import ImageChops
    from PySide6.QtWidgets import QStyleOptionButton
    from reference import qimage_to_pil

    from .luna_sprites import sprite, sprites_available

    if not sprites_available():
        pytest.skip("requires the Blue Luna resources from the XP media")
    option = QStyleOptionButton()
    option.rect = QRect(0, 0, 13, 13)
    option.palette = palette
    option.state = state
    image = QImage(13, 13, QImage.Format_RGB32)
    painter = QPainter(image)
    style.drawPrimitive(QStyle.PE_IndicatorCheckBox, option, painter)
    painter.end()
    native = sprite("button.checkbox", frame, "CheckBox13.bmp").convert("RGB")
    difference = ImageChops.difference(qimage_to_pil(image).convert("RGB"), native)
    assert max(high for _, high in difference.getextrema()) <= limit
