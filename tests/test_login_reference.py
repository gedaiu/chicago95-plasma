"""Our 2000 login screen: how Options grows the dialog, the Caps Lock balloon, and XP Classic's backdrop against
its guest's.
"""

import pytest
from login_theme import render_login
from reference import LOOK_2000_KDEGLOBALS, bounding_box, installed_look, screenshot

DIALOG = (111, 74, 528, 330)
LOOK = {
    "style": "2000",
    "bannerText": "Windows 2000",
    "osName": "Windows 2000",
    "osCompany": "Microsoft",
    "edition": "Professional",
    "osLogo": "",
    "companyLogo": "",
    "tagline": "Built on NT Technology",
}
BANNER_LINES = {
    "company": (212, 98, 300, 112),
    "name": (212, 110, 480, 142),
    "edition": (280, 143, 460, 165),
    "tagline": (280, 166, 460, 182),
    "corner": (440, 98, 522, 118),
}


@pytest.mark.parametrize(
    "show_options, layouts, expected",
    [
        (False, (("us", "English (US)"),), (74, 230)),
        (True, (("us", "English (US)"),), (74, 284)),
        (True, (("us", "English (US)"), ("ro", "Romanian")), (74, 311)),
    ],
    ids=["collapsed", "session and check box rows", "session, keyboard and check box rows"],
)
def test_options_grows_the_dialog_down_by_27_pixels_per_row_from_the_same_top(
    qt_app, shutdown, tmp_path, show_options, layouts, expected
):
    shutdown.render_login_banner(LOOK, tmp_path / "banner.png")
    with installed_look(qt_app, "[StartMenu]\nstyle=2000\n", LOOK_2000_KDEGLOBALS):
        image = render_login(
            qt_app,
            tmp_path,
            banner=tmp_path / "banner.png",
            show_options=show_options,
            layouts=layouts,
            loginStyle="2000",
        )
    background = image.getpixel((5, 5))
    rows = [y for y in range(image.height) if image.getpixel((300, y)) != background]
    assert (rows[0], rows[-1] - rows[0] + 1) == expected


@pytest.mark.parametrize("caps_lock, expected", [(True, True), (False, False)], ids=["caps lock on", "caps lock off"])
def test_caps_lock_balloon_shows_under_the_password_only_while_caps_lock_is_on(qt_app, tmp_path, caps_lock, expected):
    image = render_login(qt_app, tmp_path, caps_lock=caps_lock, loginStyle="2000")
    balloon = bounding_box(image, lambda c: c == (255, 255, 225), (DIALOG[0], DIALOG[2]), (DIALOG[1], DIALOG[3] + 60))
    assert (balloon is not None) == expected


def dialog_rows_and_body(image):
    background = image.getpixel((5, 5))
    rows = [y for y in range(image.height) if image.getpixel((300, y)) != background]
    return rows[0], rows[-1] - rows[0] + 1, image.getpixel((300, rows[0] + 200))


def test_an_unknown_dialog_dress_keeps_the_230_row_classic_dialog(qt_app, tmp_path):
    image = render_login(qt_app, tmp_path, loginStyle="2000", desktopColor="#000000", dialogDress="aero")

    assert dialog_rows_and_body(image)[:2] == (74, 230)


def test_the_luna_dialog_dress_gives_the_dialog_241_rows_of_luna_frame_around_a_beige_body(qt_app, shutdown, tmp_path):
    (tmp_path / "theme").mkdir()
    shutdown.luna_dialog_frame(shutdown.LUNA_DIALOG_FRAME_PICTURE).save(str(tmp_path / "theme/luna-dialog-frame.png"))

    image = render_login(qt_app, tmp_path, loginStyle="2000", desktopColor="#000000", dialogDress="luna")

    assert dialog_rows_and_body(image) == (55, 241, (236, 233, 216))


def test_xp_classic_logon_backdrop_matches_the_vm(qt_app, tmp_path):
    expected = screenshot("themes/winxp-classic/sign-in")
    actual = render_login(qt_app, tmp_path, size=expected.size, loginStyle="2000", desktopColor="#000000")
    backdrop = (0, 0, expected.width, 200)
    assert actual.crop(backdrop).tobytes() == expected.crop(backdrop).tobytes()
