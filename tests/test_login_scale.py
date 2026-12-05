"""The login dialog's size: a classic pixel is `scale` screen pixels (Setup preserves the session's fractional scale),
whatever device pixel ratio the greeter itself runs at, so it matches the lock screen and the desktop."""

import pytest
from login_theme import login_view
from PySide6.QtCore import QObject


def screen_pixels_per_classic_pixel(view, greeter_ratio):
    view.rootObject().setProperty("screenScale", greeter_ratio)
    return view.rootObject().findChild(QObject, "logonDialog").property("scale") * greeter_ratio


@pytest.mark.parametrize(
    ("scale", "greeter_ratio", "pixels"),
    [
        ("2", 1, 2),
        ("2", 2, 2),
        ("3", 2, 3),
        ("1", 1.5, 1),
        ("1.25", 1, 1.25),
        ("1.5", 1.5, 1.5),
    ],
)
def test_dialog_draws_a_classic_pixel_as_the_set_scale_in_screen_pixels(qt_app, tmp_path, scale, greeter_ratio, pixels):
    with login_view(qt_app, tmp_path, scale=scale) as view:
        assert screen_pixels_per_classic_pixel(view, greeter_ratio) == pytest.approx(pixels)


def test_dialog_without_a_set_scale_on_a_4k_screen_at_ratio_2_draws_3_screen_pixels(qt_app, tmp_path):
    with login_view(qt_app, tmp_path, size=(1920, 1080), scale="0") as view:
        assert screen_pixels_per_classic_pixel(view, 2) == pytest.approx(3)


def test_another_monitor_uses_its_own_density(qt_app, tmp_path):
    with login_view(qt_app, tmp_path, size=(1920, 1080), scale="1", scaleResolution="1920x1080") as view:
        assert screen_pixels_per_classic_pixel(view, 2) >= 2


def test_auto_scale_respects_fractional_greeter_density(qt_app, tmp_path):
    with login_view(qt_app, tmp_path, size=(1024, 768), scale="0") as view:
        assert screen_pixels_per_classic_pixel(view, 1.25) == pytest.approx(1.25)


@pytest.mark.parametrize(("look", "control"), (("luna", "screenStatus"), ("aero", "aeroPassword")))
def test_fullscreen_login_controls_follow_the_configured_scale(qt_app, tmp_path, look, control):
    from chicago95lunapreviews import copy_screen_trees
    from conftest import REPO
    from PySide6.QtCore import QPointF

    if look == "luna":
        copy_screen_trees(REPO / "luna", tmp_path / "theme/luna", "sddm")
    with login_view(qt_app, tmp_path, size=(1280, 960), loginStyle=look, scale="1.5") as view:
        item = view.rootObject().findChild(QObject, control)
        extent = item.mapToScene(QPointF(10, 0)) - item.mapToScene(QPointF())
        assert extent.x() == pytest.approx(15)


def test_detected_primary_scale_does_not_shrink_an_equally_sized_hidpi_output(qt_app, tmp_path):
    with login_view(qt_app, tmp_path, size=(1280, 720), scale="1", scaleResolution="2560x1440") as view:
        assert screen_pixels_per_classic_pixel(view, 2) == 2


def test_windows_2000_login_uses_desktop_density_on_a_4k_output(qt_app, tmp_path):
    with login_view(qt_app, tmp_path, size=(2560, 1440), loginStyle="2000", scale="0") as view:
        assert screen_pixels_per_classic_pixel(view, 1.5) == pytest.approx(1.5)
