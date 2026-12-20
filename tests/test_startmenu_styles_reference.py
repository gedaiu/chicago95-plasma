"""Our 1995 and 1998 Start menus against the guests' own: row spacing, where text starts, the frame's colours."""

from collections import Counter

import pytest
from reference import render_start_menu, screenshot

STYLES = {
    "1998": dict(
        extra_top=(),
        settings="[StartMenu]\nstyle=1998\nbannerText=Windows98\nbannerTextColor=#FFFFFF\nbannerNumberColor=#FFFFFF\n"
        "bannerBackground=#00007B,#00007B@95,#0000B0@70,#0000F8@45,#0000EE@20,#0000A9@0\n",
        kdeglobals="",
    ),
}
TEXT_COLUMNS = (70, 140)


def text_row_tops(image):
    """Top y of each run of rows holding dark text pixels in the text columns."""
    rows = [y for y in range(image.height) if any(sum(image.getpixel((x, y))) < 150 for x in range(*TEXT_COLUMNS))]
    # Runs closer than 5px are one row of text (underlined mnemonics leave a gap above the underline).
    return [y for index, y in enumerate(rows) if index == 0 or y - rows[index - 1] > 5]


def row_pitch(image):
    tops = text_row_tops(image)
    return Counter(b - a for a, b in zip(tops, tops[1:], strict=False)).most_common(1)[0][0]


def text_left(image):
    """Where item text starts: the most common leftmost dark pixel per text row."""
    starts = []
    for top in text_row_tops(image):
        xs = [
            x
            for x in range(66, TEXT_COLUMNS[1])
            for y in range(top, top + 8)
            if y < image.height and sum(image.getpixel((x, y))) < 150
        ]
        if xs:
            starts.append(min(xs))
    return Counter(starts).most_common(1)[0][0]


@pytest.mark.parametrize(("look", "guest"), [("1995", "win95-osr2"), ("1998", "win98-se")])
def test_start_menu_rows_and_frame_against_vga_guests(startmenu, qt_app, tmp_path, look, guest):
    native = screenshot(guest + "-start")
    settings = STYLES["1998"]["settings"] if look == "1998" else "[StartMenu]\nstyle=1995\nbannerText=Windows95\n"
    ours = render_start_menu(startmenu, qt_app, tmp_path, settings)
    from PySide6.QtGui import QFontDatabase

    if QFontDatabase.hasFamily(f"Chicago95 Windows {look[-2:]}"):
        # The Windows 98 menu has Windows Update above Programs.
        row = 3 if look == "1995" else 43
        caption = (66, row + 4, 122, row + 27)
        assert ours.crop(caption).tobytes() == native.crop(caption).tobytes()
    assert row_pitch(ours) == row_pitch(native) == 32
    assert abs(text_left(ours) - text_left(native)) <= 1
    for x, y in [(0, 20), (1, 20), (-2, 20), (-1, 20), (60, -2), (60, -1)]:
        actual = ours.getpixel((x % ours.width, y % ours.height))
        expected = native.getpixel((x % native.width, y % native.height))
        assert (actual if actual != (223, 223, 223) else (192, 192, 192)) == expected, (x, y)
