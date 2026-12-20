"""Window frames as KWin draws them around each toolkit's windows (Qt, GTK 3, GTK 4, X11 through
Xwayland), on the desktops of tests/plasma_session.py, at the places the originals' windows had.
"""

import pytest
from aurorae_model import LOOKS
from conftest import needs_ui_font
from plasma_session import CONTENT, ICON_COLOUR, missing_programs

pytestmark = [
    needs_ui_font,
    pytest.mark.skipif(bool(missing_programs()), reason=f"needs {', '.join(missing_programs())}"),
]

TOP = 22  # the title bar's bottom row, from the window's top
PLACED = [
    (look, title, toolkit, box)
    for look, content in CONTENT.items()
    for title, toolkit, box in content["windows"]
    if look in LOOKS and box != "minimized"  # the flat looks' shown windows: Luna's title bar is its own
]
IDS = [f"{look} {toolkit} {title}" for look, title, toolkit, _box in PLACED]


TITLE_ICON = (6, 5, 21, 20)  # the originals' window icon: 16px, 2px in from the frame, a pixel below the title's top


@pytest.mark.parametrize("look, title, toolkit, box", PLACED, ids=IDS)
def test_window_icon_sits_where_the_originals_does(desktops, look, title, toolkit, box):
    """The program's icon (the test's solid square) in the title bar, whatever the toolkit."""
    left, top, right, bottom = box
    ours = desktops(look).crop((left, top, right + 1, bottom + 1))
    points = [(x, y) for x in range(0, 40) for y in range(0, TOP) if ours.getpixel((x, y)) == ICON_COLOUR]
    assert (
        points
        and (min(x for x, _ in points), min(y for _, y in points), max(x for x, _ in points), max(y for _, y in points))
        == TITLE_ICON
    )
