"""The real taskbar, laid out by Plasma (tests/plasma_session.py), at the originals' positions.

Each original's windows, Quick Launch entries and tray icons are recreated with solid 16px squares as
icons, so every icon's place is measured exactly. Positions are in the taskbar, which is the bottom 28 rows
of the screen (640x480; 2001's is 800x600). Luna's is 30 rows: see the end.
"""

import shutil

import pytest
from conftest import needs_ui_font
from PIL import Image
from plasma_session import CONTENT, ICON_COLOUR, ICON_SIZE, install, missing_programs, show, work_folder
from reference import close
from test_taskbar_reference import (
    BUTTON_HEIGHT,
    BUTTON_TOP,
    BUTTONS,
    HEIGHT,
    TRAYS,
)

pytestmark = [
    needs_ui_font,
    pytest.mark.skipif(bool(missing_programs()), reason=f"needs {', '.join(missing_programs())}"),
]

SESSION_LOOKS = [look for look in BUTTONS if look in CONTENT]  # 1995, 1998, 2000, 2001
ICON_TOP = 7  # every icon's top row in the originals
# From a task button's left edge; a row lower while pressed.
TASK_ICON_LEFT = {"1995": 4, "1998": 4, "2000": 4, "2001": 5}
QUICK_LAUNCH = {"1998": [72, 95, 118, 141], "2000": [74, 97, 120]}  # the icons' left columns: 23px cells
ETCHED_LINES = {"1998": [58, 165], "2000": [60, 144]}  # the separators' etched lines
TRAY_ICONS = {"1995": [560], "1998": [543, 560], "2000": [548], "2001": []}  # XP Classic's tray holds the clock alone


@pytest.fixture(scope="module")
def ours(desktops):
    """Our taskbar for a look: the bottom rows of its desktop."""
    return lambda look: bottom_rows(desktops(look), HEIGHT)


def bottom_rows(screen, height):
    return screen.crop((0, screen.height - height, screen.width, screen.height))


def test_luna_preset_replaces_saved_superbar_geometry_and_thumbnail(tmp_path):
    work = work_folder("luna-preset")
    try:
        profile = work / "home/.config/chicago95/setup.conf"
        profile.parent.mkdir(parents=True)
        profile.write_text("LOOK=aero\nPANEL=40\nTASK_BUTTON_WIDTH=210\nPREVIEW_SIZE=240\n")
        session = install(
            "luna",
            work,
            launchers=0,
            screen=(1100, 650),
            setup_scale=1.5,
            settings=[("BACKGROUND_MODE", "color"), ("BACKGROUND_COLOR", "#334455")],
            components=["background"],
        )
        frame = show(session, scale=1.5, pointer_steps=("move:142,638", "wait:1.5", "snapshot:tooltip"))
        with Image.open(work / "tooltip.png") as capture:
            tooltip = bottom_rows(capture.convert("RGB"), 420)
        tooltip.save(tmp_path / "luna-preset-taskbar.png")
        background = (51, 68, 85)
        assert frame.getpixel((1200, frame.height - 46)) == background
        assert frame.getpixel((1200, frame.height - 45)) != background

        icons = [
            x
            for x in range(145, 850)
            if any(tooltip.getpixel((x, y)) == ICON_COLOUR for y in range(tooltip.height - 32, tooltip.height - 10))
        ]
        starts = [x for index, x in enumerate(icons) if index == 0 or x > icons[index - 1] + 1]
        assert [second - first for first, second in zip(starts[:-1], starts[1:], strict=True)] == [240, 240]

        yellow_rows = [
            y
            for y in range(tooltip.height - 45)
            if any(tooltip.getpixel((x, y)) == (255, 255, 225) for x in range(100, 535))
        ]
        assert 0 < len(yellow_rows) < 45
    finally:
        shutil.rmtree(work, ignore_errors=True)


def clock_left(look):
    """Where the clock's lettering may start: right of the last tray icon, or just inside the box."""
    return TRAY_ICONS[look][-1] + ICON_SIZE + 1 if TRAY_ICONS[look] else TRAYS[look][0] + 2


def squares(image, left, right):
    """(left, top, right, bottom) of each block of the test icons' colour between the columns, left to right."""
    columns = [x for x in range(left, right) if any(image.getpixel((x, y)) == ICON_COLOUR for y in range(HEIGHT))]
    blocks = []
    for x in columns:
        if blocks and x == blocks[-1][-1] + 1:
            blocks[-1].append(x)
        else:
            blocks.append([x])
    found = []
    for block in blocks:
        rows = [y for y in range(HEIGHT) if any(image.getpixel((x, y)) == ICON_COLOUR for x in block)]
        found.append((block[0], rows[0], block[-1], rows[-1]))
    return found


def icon_box(left, top=ICON_TOP):
    return (left, top, left + ICON_SIZE - 1, top + ICON_SIZE - 1)


def ink(image, left, right, top=BUTTON_TOP + 2, bottom=BUTTON_TOP + BUTTON_HEIGHT - 2):
    """(left, top, right, bottom) of the label's dark pixels (text, not the checkerboard or bevel)."""
    xs, ys = [], []
    for x in range(left, right):
        for y in range(top, bottom):
            if sum(image.getpixel((x, y))) < 150 and image.getpixel((x, y)) != ICON_COLOUR:
                xs.append(x)
                ys.append(y)
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


@pytest.mark.parametrize("look", QUICK_LAUNCH)
def test_quick_launch_icons_sit_in_the_originals_cells(ours, look):
    first, last = QUICK_LAUNCH[look][0] - 8, QUICK_LAUNCH[look][-1] + ICON_SIZE + 8
    assert squares(ours(look), first, last) == [icon_box(left) for left in QUICK_LAUNCH[look]]


@pytest.mark.parametrize("look", QUICK_LAUNCH)
def test_quick_launch_icons_are_in_their_cells_right_after_setup_restarts_plasma(desktops, look):
    bar = bottom_rows(desktops(look).info["setup_screen"], HEIGHT)
    first, last = QUICK_LAUNCH[look][0] - 8, QUICK_LAUNCH[look][-1] + ICON_SIZE + 8

    assert squares(bar, first, last) == [icon_box(left) for left in QUICK_LAUNCH[look]]


def test_quick_launch_icons_are_in_their_cells_when_the_windows_were_open_before_plasma_started(desktops):
    """As after a login that restores the last session: the task model has its windows before its launchers."""
    look = "2000"
    bar = bottom_rows(desktops(look, windows_first=True), HEIGHT)
    first, last = QUICK_LAUNCH[look][0] - 8, QUICK_LAUNCH[look][-1] + ICON_SIZE + 8

    assert squares(bar, first, last) == [icon_box(left) for left in QUICK_LAUNCH[look]]


def test_1995_has_no_quick_launch(ours):
    (_, start_right), tasks = BUTTONS["1995"]
    assert squares(ours("1995"), start_right + 1, tasks[0][0]) == []


@pytest.mark.parametrize("look", SESSION_LOOKS)
def test_task_button_icons_sit_where_the_originals_do(ours, look):
    expected = [icon_box(left + TASK_ICON_LEFT[look], ICON_TOP + pressed) for left, _right, pressed in BUTTONS[look][1]]
    first, last = BUTTONS[look][1][0][0], BUTTONS[look][1][-1][1]
    assert squares(ours(look), first, last + 1) == expected


def test_windows_2000_task_labels_have_smoothed_edges_at_150_percent(desktops):
    screen = desktops("2000", setup_scale=1.5, scale=1.5, launchers=0, tray_icons=0, font_smoothing="yes")
    bar = bottom_rows(screen, 44)
    icons = squares(bar, 0, bar.width)
    assert len(icons) == 2
    for _, _, icon_right, _ in icons:
        # Sample only the label, away from the bevel and the active button's light checkerboard.
        label = bar.crop((icon_right + 1, 15, icon_right + 145, 35))
        edge_shades = [color for _, color in label.getcolors(label.width * label.height) if 8 < max(color) < 192]
        assert len(edge_shades) > 10


@pytest.mark.parametrize("look", SESSION_LOOKS)
def test_tray_icons_sit_where_the_originals_do(ours, look):
    left, right = TRAYS[look]
    assert squares(ours(look), left, right) == [icon_box(x) for x in TRAY_ICONS[look]]


BUSY_TRAY_APPLETS = ["org.kde.plasma.notifications", "org.kde.plasma.clipboard"]


def test_busy_tray_keeps_every_icon_16px_17px_apart_and_off_the_clock(desktops):
    """A tray with Plasma's applets (drawn by Plasma, not the test's icons) beside three programs' icons:
    every item is drawn 16px wide on the icon row, 17px apart, ending before the clock's lettering."""
    bar = bottom_rows(desktops("1998", tray_applets=BUSY_TRAY_APPLETS, tray_icons=3), HEIGHT)
    face = bar.getpixel((TRAYS["1998"][0] + 2, 6))
    clock = ink(bar, TRAY_ICONS["1998"][-1] + ICON_SIZE + 1, TRAYS["1998"][1])
    shadow_row = [x for x in range(300, bar.width) if close(bar.getpixel((x, BUTTON_TOP)), (128, 128, 128))]
    box_left = next(x for x in shadow_row if all(x + dx in shadow_row for dx in range(40)))  # the box's top line
    drawn = [
        x
        for x in range(box_left + 2, clock[0])
        if any(
            max(abs(a - b) for a, b in zip(bar.getpixel((x, y)), face, strict=False)) > 30
            for y in range(ICON_TOP, ICON_TOP + ICON_SIZE)
        )
    ]
    icons = []
    for x in drawn:
        if icons and x <= icons[-1][1] + 1:
            icons[-1][1] = x
        else:
            icons.append([x, x])
    assert len(icons) == 3 + len(BUSY_TRAY_APPLETS), icons
    assert all(right - left + 1 <= ICON_SIZE for left, right in icons), icons
    assert icons[-1][1] < clock[0] - 1, (icons, clock)


def test_hidden_icons_chevron_leads_the_tray_box_and_the_icons_keep_their_places(ours, desktops):
    """With an applet hidden, the originals draw a black chevron first in the tray box, the icons after
    it in their usual places by the clock; nothing of it reaches the clock's cell, which would take its clicks."""
    plain = ours("1998")
    clock_left = ink(plain, TRAY_ICONS["1998"][-1] + ICON_SIZE, TRAYS["1998"][1])[0]
    bar = bottom_rows(desktops("1998", hidden_applets=["org.kde.plasma.notifications"]), HEIGHT)
    shadow_row = [x for x in range(300, bar.width) if close(bar.getpixel((x, BUTTON_TOP)), (128, 128, 128))]
    box_left = next(x for x in shadow_row if all(x + dx in shadow_row for dx in range(40)))
    rows = range(ICON_TOP, ICON_TOP + ICON_SIZE)
    green = [x for x in range(box_left, clock_left) if any(bar.getpixel((x, y)) == ICON_COLOUR for y in rows)]
    black = [x for x in range(box_left + 2, green[0]) if any(sum(bar.getpixel((x, y))) < 150 for y in rows)]
    assert (green[0], green[-1]) == (TRAY_ICONS["1998"][0], TRAY_ICONS["1998"][-1] + ICON_SIZE - 1), green
    assert black, (box_left, green[0])
    chevron_rows = [y for y in range(HEIGHT) if any(sum(bar.getpixel((x, y))) < 150 for x in black)]
    above, below = chevron_rows[0] - ICON_TOP, ICON_TOP + ICON_SIZE - 1 - chevron_rows[-1]
    assert (len(chevron_rows), abs(above - below) <= 1) == (7, True), (
        chevron_rows
    )  # its own 7 rows, centred on the icons'


LUNA_PANEL_HEIGHT = 30
LUNA_TASKS = (350, 520)  # inside the second task button (normal) and the third (pressed), in the 800px panel
TEAL = (0, 128, 128)


def is_green(colour):
    return colour[1] > colour[0] + 40 and colour[1] > colour[2] + 40


@pytest.fixture(scope="module")
def luna_bar(desktops):
    return bottom_rows(desktops("luna"), LUNA_PANEL_HEIGHT)


def test_luna_pressed_task_button_is_darker_than_the_normal_one_above_the_icons(luna_bar):
    normal, pressed = (sum(luna_bar.getpixel((x, 5))) for x in LUNA_TASKS)
    assert pressed < normal


def test_1995_look_with_the_luna_taskbar_has_a_30_row_panel_a_green_pill_and_the_teal_desktop(desktops):
    screen = desktops("1995", taskbar_style="luna", components=["background"], windows=[])
    height = screen.height
    assert (
        screen.getpixel((400, height - LUNA_PANEL_HEIGHT - 1)),
        is_green(screen.getpixel((90, height - 15))),
        screen.getpixel((300, 200)),
    ) == (TEAL, True, TEAL)


LUNA_NOTCH = (10, 46, 82)  # the tray box's dark left column, at x=707
LUNA_NOTCH_X = 707
LUNA_TRAY_ICON = (718, 7, 733, 22)  # 16px icon, 11px after the notch, rows 7..22
LUNA_CLOCK_INK_ROWS = (11, 18)  # the clock's digits and capitals
LUNA_TASK_RING = (48, 104, 222)  # a normal task button's left outline
LUNA_PRESSED_TASK_RING = (8, 42, 112)  # the active one's
LUNA_QUICK_LAUNCH_ICONS = [119, 142, 165]  # 23px cells, 7px after the grip
LUNA_FIRST_TASK = 201  # the second grip's first column and 10px: its 6px and the 4px after it
LUNA_TASK_WIDTH = 160
LUNA_CHEVRON_RIM = (
    (61, 88, 154),
    (134, 173, 212),
    (49, 74, 140),
    (136, 158, 208),
)  # left, right, top, bottom of the sphere's ring
LUNA_PANEL_BLUE = (36, 92, 215)
LUNA_CHEVRON_WHITE = 240
LUNA_HIDDEN_APPLET = "org.kde.plasma.notifications"
LUNA_WINDOWS = [("Control Panel", "gtk4", "minimized"), ("My Computer", "x11", "minimized")]


def box_of(image, keep, columns):
    points = [(x, y) for x in columns for y in range(image.height) if keep(image.getpixel((x, y)))]
    xs, ys = [x for x, _ in points], [y for _, y in points]
    return (min(xs), min(ys), max(xs), max(ys))


@pytest.fixture(scope="module")
def luna_quick_launch_bar(desktops):
    screen = desktops("luna", launchers=3, windows=LUNA_WINDOWS, hidden_applets=[LUNA_HIDDEN_APPLET])
    return bottom_rows(screen, LUNA_PANEL_HEIGHT)


def test_luna_quick_launch_icons_sit_23px_apart_from_x_119_on_rows_7_to_22(luna_quick_launch_bar):
    found = squares(luna_quick_launch_bar, 100, 190)
    assert [(left, top, right - left + 1, bottom - top + 1) for left, top, right, bottom in found] == [
        (left, ICON_TOP, ICON_SIZE, ICON_SIZE) for left in LUNA_QUICK_LAUNCH_ICONS
    ]


def test_luna_task_buttons_follow_the_second_grip_and_touch_at_a_pitch_of_160(luna_quick_launch_bar):
    outlines = [
        x
        for x in range(190, 700)
        if close(luna_quick_launch_bar.getpixel((x, 15)), LUNA_TASK_RING, 4)
        or close(luna_quick_launch_bar.getpixel((x, 15)), LUNA_PRESSED_TASK_RING, 4)
    ]
    assert outlines[:2] == [LUNA_FIRST_TASK, LUNA_FIRST_TASK + LUNA_TASK_WIDTH]


def notch_column(bar):
    return next(x for x in range(600, 790) if close(bar.getpixel((x, 3)), LUNA_NOTCH, 14))


def test_luna_hidden_icons_button_is_a_circle_on_the_notch_spanning_rows_7_to_22(luna_quick_launch_bar):
    notch = notch_column(luna_quick_launch_bar)
    bar = luna_quick_launch_bar
    rim = [
        bar.getpixel((notch - 8, 15)),
        bar.getpixel((notch + 7, 15)),
        bar.getpixel((notch - 1, ICON_TOP)),
        bar.getpixel((notch - 1, ICON_TOP + ICON_SIZE - 1)),
    ]
    beyond = [
        bar.getpixel((notch - 9, 15)),
        bar.getpixel((notch - 1, ICON_TOP - 1)),
        bar.getpixel((notch - 1, ICON_TOP + ICON_SIZE)),
    ]
    assert (
        [close(colour, expected, 30) for colour, expected in zip(rim, LUNA_CHEVRON_RIM, strict=True)],
        [close(colour, LUNA_PANEL_BLUE, 16) for colour in beyond],
    ) == ([True] * 4, [True] * 3)


def test_luna_hidden_icons_button_has_a_white_arrow_and_the_icons_keep_their_places(luna_quick_launch_bar):
    notch = notch_column(luna_quick_launch_bar)
    arrow = box_of(luna_quick_launch_bar, lambda colour: min(colour) > LUNA_CHEVRON_WHITE, range(notch - 7, notch + 7))
    icon = squares(luna_quick_launch_bar, notch, 790)[0]
    assert (arrow[0] > notch - 7, arrow[2] < notch + 7, icon) == (True, True, (notch + 11, ICON_TOP, notch + 26, 22))


def test_luna_tray_icon_sits_11px_after_the_notch_on_rows_7_to_22(luna_bar):
    assert squares(luna_bar, LUNA_NOTCH_X, 790) == [LUNA_TRAY_ICON]


def test_luna_clock_digits_use_the_xp_rows_and_start_right_of_the_icon(luna_bar):
    ink = box_of(luna_bar, lambda colour: min(colour) > 215, range(LUNA_TRAY_ICON[2] + 2, 790))
    assert (ink[1], ink[3], ink[0] > LUNA_TRAY_ICON[2] + 5) == (*LUNA_CLOCK_INK_ROWS, True)


LUNA_NARROW_BAND = 60  # holds two launchers beside the chevron: the width a separator drag saves
CLASSIC_BEVEL_COLOURS = ((192, 192, 192), (128, 128, 128), (223, 223, 223))
LUNA_CHEVRON_GLYPH = (123, 182, 232)


@pytest.fixture(scope="module")
def luna_resized_band_bar(desktops):
    screen = desktops(
        "luna",
        launchers=3,
        windows=LUNA_WINDOWS,
        tasks_config=[("quickLaunchWidth", LUNA_NARROW_BAND)],
    )
    return bottom_rows(screen, LUNA_PANEL_HEIGHT)


def test_luna_band_resized_by_a_separator_drag_keeps_the_luna_grips_cells_chevron_and_buttons(luna_resized_band_bar):
    bar = luna_resized_band_bar
    classic = [(x, y) for x in range(100, 700) for y in range(3, 27) if bar.getpixel((x, y)) in CLASSIC_BEVEL_COLOURS]
    glyph = [x for x in range(100, 260) for y in range(3, 27) if bar.getpixel((x, y)) == LUNA_CHEVRON_GLYPH]
    icons = squares(bar, 100, 190)
    assert (classic, len(glyph) > 0, [left for left, *_ in icons]) == ([], True, LUNA_QUICK_LAUNCH_ICONS[:2])


# Opening Plasma's hidden-items popup must not repaint the notification area as a
# pressed task. The original's tray retains its cyan gradient.
LUNA_OPEN_TRAY_STEPS = ("move:700,580", "wait:0.3", "move:706,585", "wait:0.5", "click:left", "wait:2")


@pytest.fixture(scope="module")
def luna_open_tray_bar(desktops):
    screen = desktops("luna", hidden_applets=[LUNA_HIDDEN_APPLET], pointer_steps=LUNA_OPEN_TRAY_STEPS)
    return bottom_rows(screen, LUNA_PANEL_HEIGHT)


def test_luna_tray_under_its_open_popup_keeps_the_original_cyan_gradient(
    luna_open_tray_bar,
):
    bar, notch = luna_open_tray_bar, LUNA_NOTCH_X
    columns, rows = range(notch + 9, notch + 17), [*range(1, 6), *range(24, 29)]
    pixels = [bar.getpixel((x, y)) for x in columns for y in rows]
    assert (
        [colour for colour in pixels if min(colour) > 200],
        all(colour[2] > colour[1] + 20 and colour[2] > colour[0] + 60 for colour in pixels),
    ) == ([], True), bar.getpixel((notch + 12, 4))
