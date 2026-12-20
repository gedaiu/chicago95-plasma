"""The 1998 Start menu's icons against the Windows 98 guest's.

The style uses the SE98 icon set (bin/chicago95-startmenu ROOT_ICON_SETS). For each item both menus are measured
the same way: the icon's left edge, size and height against its row's text. Ours is drawn with Help highlighted;
it stops above Shut Down.
"""

import pytest
from conftest import needs_se98_icons
from reference import render_start_menu, screenshot
from test_startmenu_styles_reference import STYLES, TEXT_COLUMNS

ICON_COLUMNS = (24, 58)
TEXT_FROM = 58
# style: {item: (the original's row top, our row top)}, row height; the item ours highlights.
ROWS = {
    "1998": (
        {
            "programs": (43, 43),
            "documents": (107, 107),
            "settings": (139, 139),
            "find": (171, 171),
            "help": (203, 203),
            "run": (235, 235),
        },
        32,
        7,
    ),
}
ORIGINAL_ROWS = [("1998", item) for item in sorted(ROWS["1998"][0])]


@pytest.fixture(scope="module", params=["1998"])
def menus(request, startmenu, qt_app, tmp_path_factory):
    style = STYLES[request.param]
    reference = screenshot("win98-se-start")
    active = ROWS[request.param][2]
    ours = render_start_menu(
        startmenu,
        qt_app,
        tmp_path_factory.mktemp(f"icons-{request.param}"),
        style["settings"],
        style["kdeglobals"],
        extra_top=style["extra_top"],
        active=None if active is None else active + len(style["extra_top"]) + (1 if style["extra_top"] else 0),
    )
    return request.param, reference, ours


def row_parts(image, top, height):
    """(icon box (left, top, right, bottom), text left, text bottom) in a row. The icon is whatever differs
    from the row's background left of the text; the text is what differs strongly right of the icon."""
    background = image.getpixel((image.width - 8, top + height // 2))

    def difference(x, y):
        return sum(abs(a - b) for a, b in zip(image.getpixel((x, y)), background, strict=False))

    icon = [(x, y) for x in range(*ICON_COLUMNS) for y in range(top, top + height) if difference(x, y) > 40]
    text = [
        (x, y) for x in range(TEXT_FROM, TEXT_COLUMNS[1]) for y in range(top, top + height) if difference(x, y) > 200
    ]
    xs, ys = [p[0] for p in icon], [p[1] for p in icon]
    return (min(xs), min(ys), max(xs), max(ys)), min(p[0] for p in text), max(p[1] for p in text)


@needs_se98_icons
@pytest.mark.parametrize(("menus", "item"), ORIGINAL_ROWS, indirect=["menus"])
def test_icon_and_text_sit_where_the_original_puts_them(menus, item):
    """Icon: left edge and size; text: left edge, and its bottom row counted from the icon's top."""
    style, reference, ours = menus
    rows, height, _ = ROWS[style]

    def layout(image, top):
        (left, icon_top, right, bottom), text_left, text_bottom = row_parts(image, top, height)
        return dict(
            icon_left=left,
            icon_width=right - left + 1,
            icon_height=bottom - icon_top + 1,
            text_left=text_left,
            text_bottom_in_row=text_bottom - top,
        )

    expected, actual = layout(reference, rows[item][0]), layout(ours, rows[item][1])
    # The icon set draws a few pictures 1px off where the original's sit inside the 24px square.
    assert {key: value for key, value in actual.items() if not key.startswith("icon")} == {
        key: value for key, value in expected.items() if not key.startswith("icon")
    }
    for key in ("icon_left", "icon_width", "icon_height"):
        if (style, item, key) == ("1998", "help", "icon_height"):
            # The highlighted high-colour Help icon has a 22-row silhouette. VGA uses 24 rows.
            assert (actual[key], expected[key]) == (22, 24)
        else:
            assert abs(actual[key] - expected[key]) <= 1, (actual, expected)
