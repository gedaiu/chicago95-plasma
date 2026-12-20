"""The desktop as Plasma's Folder View draws it (tests/plasma_session.py): each look's solid colour."""

import pytest
from conftest import needs_ui_font
from plasma_session import missing_programs

pytestmark = [
    needs_ui_font,
    pytest.mark.skipif(bool(missing_programs()), reason=f"needs {', '.join(missing_programs())}"),
]


@pytest.fixture(scope="module")
def ours(desktops):
    return lambda look: desktops(
        look, components=["background", "desktop"], windows=[], settings=[("BACKGROUND_MODE", "color")]
    )


BACKGROUNDS = {"2001": (0x3A, 0x6E, 0xA5), "luna": (0x00, 0x4E, 0x98)}  # XP Classic's blue, Luna's
OPEN_DESKTOP = ((400, 100), (700, 300), (300, 500))  # right of the icon column, above the taskbar


@pytest.mark.parametrize(
    "look, colour",
    [
        pytest.param("2001", BACKGROUNDS["2001"]),
        pytest.param("luna", BACKGROUNDS["luna"]),
    ],
)
def test_desktop_is_the_looks_solid_colour_wherever_no_icon_is(ours, look, colour):
    assert [ours(look).getpixel(point) for point in OPEN_DESKTOP] == [colour] * len(OPEN_DESKTOP)
