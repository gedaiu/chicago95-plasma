"""Windows 2000's log on dialog at 120 DPI (125%): Windows lays the dialog out again for its larger font, it does
not enlarge the 96 DPI picture. The numbers are screen pixels measured on tests/references/themes/win2k/sign-in.png,
a 1280x1024 capture whose dialog starts at (397, 243)."""

from login_theme import login_view, scene_rect
from PySide6.QtCore import QObject

SCREEN = (1280, 1024)
DIALOG = (397, 243)


def pixels(item):
    rect = scene_rect(item)
    return tuple(round(edge, 3) for edge in (rect.x() - DIALOG[0], rect.y() - DIALOG[1], rect.width(), rect.height()))


def shown_buttons(root):
    buttons = (
        item
        for item in root.findChildren(QObject)
        if item.metaObject().className().startswith("RetroButton") and item.property("label") and item.isVisible()
    )
    return {button.property("label"): pixels(button) for button in buttons}


def test_windows_2000_dialog_at_125_percent_covers_486_by_261_pixels_from_397_243(qt_app, tmp_path):
    with login_view(qt_app, tmp_path, size=SCREEN, loginStyle="2000", scale="1.25") as view:
        dialog = view.rootObject().findChild(QObject, "logonDialog")
        assert pixels(dialog) == (0, 0, 486, 261)


def test_windows_2000_dialog_at_125_percent_shows_ok_cancel_and_options_88_pixels_wide(qt_app, tmp_path):
    with login_view(qt_app, tmp_path, size=SCREEN, loginStyle="2000", scale="1.25") as view:
        assert shown_buttons(view.rootObject().findChild(QObject, "logonDialog")) == {
            "OK": (194, 216, 88, 28),
            "Cancel": (289, 216, 88, 28),
            "Options >>": (383, 216, 88, 28),
        }


def test_windows_2000_options_at_125_percent_add_shutdown_and_grow_the_dialog_by_34_pixel_rows(qt_app, tmp_path):
    with login_view(qt_app, tmp_path, size=SCREEN, loginStyle="2000", scale="1.25", show_options=True) as view:
        dialog = view.rootObject().findChild(QObject, "logonDialog")
        assert (pixels(dialog), shown_buttons(dialog)) == (
            (0, 0, 486, 329),
            {
                "OK": (100, 284, 88, 28),
                "Cancel": (194, 284, 88, 28),
                "Shutdown...": (289, 284, 88, 28),
                "Options <<": (383, 284, 88, 28),
            },
        )


def test_windows_2000_fields_at_125_percent_are_284_by_24_pixels_34_pixel_rows_apart(qt_app, tmp_path):
    with login_view(qt_app, tmp_path, size=SCREEN, loginStyle="2000", scale="1.25") as view:
        root = view.rootObject()
        password = root.findChild(QObject, "passwordField")
        user = next(item for item in password.parentItem().childItems() if item.property("text") == "user")
        assert (pixels(user), pixels(password)) == ((101, 138, 284, 24), (101, 172, 284, 24))
