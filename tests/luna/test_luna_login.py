from reference import bounding_box, close

from .luna_qml import render_luna_login


def is_white(colour):
    return min(colour) > 245


FIELD_AREA = ((490, 665), (301, 340))


def test_password_row_hides_while_no_user_is_selected(qt_app):
    image = render_luna_login(qt_app, properties={"selectedName": "nobody"})
    assert bounding_box(image, is_white, *FIELD_AREA) is None


def test_shutdown_screen_has_no_divider_and_no_tile(qt_app):
    image = render_luna_login(qt_app, properties={"shuttingDown": True})
    assert (image.getpixel((398, 300)), bounding_box(image, is_white, (600, 665), FIELD_AREA[1])) == (
        image.getpixel((200, 300)),
        None,
    )


def test_screen_keeps_native_band_sizes_on_taller_displays(qt_app):
    image = render_luna_login(qt_app, size=(1600, 1200))
    probes = {(10, 60): (0, 48, 156), (700, 100): (90, 126, 220), (10, 1120): (57, 52, 173), (1590, 1120): (0, 48, 156)}
    assert [point for point, colour in probes.items() if not close(image.getpixel(point), colour)] == []
