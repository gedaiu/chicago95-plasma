"""Exact 96-DPI comparisons. Run explicitly with run_visuals.py --exact-originals."""

import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from conftest import REPO
from original_pixels import compare
from PIL import Image
from reference import screenshot
from test_aero_greeter_visuals import greeter  # noqa: F401
from test_aero_gtk import aero_gtk_home, gtk4_pixels, gtk_captures, scroll_thumb_image  # noqa: F401
from test_aero_session import desktop, hidden_tray_icons  # noqa: F401
from test_aero_thunar import aero_icons, thunar_window  # noqa: F401
from test_switcher import imports  # noqa: F401


@pytest.fixture(scope="module")
def menu_renders(tmp_path_factory):
    folder = tmp_path_factory.mktemp("original-menu")
    config = folder / "config"
    config.mkdir()
    subprocess.run(
        [sys.executable, str(Path(__file__).with_name("render_aero_dialogs.py")), str(folder), "1"],
        env={**os.environ, "XDG_CONFIG_HOME": str(config)},
        check=True,
        timeout=45,
    )
    return folder


@pytest.mark.parametrize(
    ("control", "theme_class", "part_name", "state"),
    [
        ("palette button", "BUTTON", "PUSHBUTTON", 0),
        ("palette disabled-button", "BUTTON", "PUSHBUTTON", 3),
        ("palette entry", "EDIT", "EDITBORDER_NOSCROLL", 0),
        ("palette disabled-entry", "EDIT", "EDITBORDER_NOSCROLL", 3),
        ("progress empty-horizontal", "PROGRESS", "BAR", 0),
        ("scrollbar normal-horizontal", "SCROLLBAR", "THUMBBTNHORZ", 0),
        ("scrollbar normal-vertical", "SCROLLBAR", "THUMBBTNVERT", 0),
    ],
    ids=lambda value: value if isinstance(value, str) else str(value),
)
def test_gtk_fixed_corner(gtk4_pixels, control, theme_class, part_name, state, tmp_path):  # noqa: F811
    from aero_sprites import fixed_corner, sprites_available

    if not sprites_available():
        pytest.skip("requires the extracted Windows 7 control artwork")
    original = fixed_corner(theme_class, part_name, state)
    width, top = original.size
    captured = gtk4_pixels[control]
    if theme_class == "SCROLLBAR":
        captured = scroll_thumb_image(captured, control.split("-")[-1])
    actual = Image.fromarray(captured[:top, :width].astype("uint8"))
    compare(original, actual, tmp_path / "windows7-comparison.png")


def button_outlines(image):
    """Long horizontal border runs in a tight crop of the action row."""
    rows = np.asarray(image.convert("L")) < 212
    candidates = []
    for row in rows:
        edges = np.diff(np.pad(row.astype(int), (1, 1)))
        spans = [
            (a, b)
            for a, b in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1), strict=True)
            if image.width * 0.1 < b - a < image.width * 0.3
        ]
        candidates.append(spans)
    return max(candidates, key=len)


def test_run_button_placement(menu_renders):
    native = screenshot("themes/win7/run")
    expected = button_outlines(native.crop((0, 214, native.width, 265)))
    with Image.open(menu_renders / "run.png") as actual:
        observed = button_outlines(actual.crop((0, actual.height - 50, actual.width, actual.height - 5)))
    assert len(observed) == len(expected) == 3
    # Compare the 96-DPI render against the native 144-DPI positions.
    assert [a / actual.width for a, _ in observed] == pytest.approx(
        [a / native.width for a, _ in expected], abs=2 / native.width
    )


@pytest.fixture(scope="module")
def native_login_view(qt_app, greeter):  # noqa: F811
    from PySide6.QtCore import QUrl
    from PySide6.QtQuick import QQuickView
    from PySide6.QtTest import QTest
    from reference import qimage_to_pil

    folder, _ = greeter
    scene = folder / "native-login.qml"
    scene.write_text("""import QtQuick
AeroLogin {
    width: 800; height: 600; users: ["Reference"]; lastUser: "Reference"; sessions: []; lastSession: 0
    brandText: "Windows 7 Professional"
    greeter: QtObject {
        signal loginFailed()
        property bool canPowerOff: true
        property bool canReboot: true
    }
}""")
    view = QQuickView()
    view.setSource(QUrl.fromLocalFile(str(scene)))
    assert not view.errors()
    view.show()
    try:
        QTest.qWait(100)
        actual = qimage_to_pil(view.grabWindow())
    finally:
        view.close()
    return screenshot("themes/win7/sign-in"), actual


def test_login_compares_to_the_800_by_600_vm(native_login_view, tmp_path):
    expected, actual = native_login_view
    mask = np.ones((expected.height, expected.width), dtype=bool)
    # The login account's picture is personal. The rest of the frame, controls and captions stays in the test.
    mask[212:338, 336:462] = False
    compare(expected, actual, tmp_path / "login-comparison.png", mask)


def test_login_password_fill_matches_the_vm(native_login_view, tmp_path):
    expected, actual = native_login_view
    empty_field = (390, 414, 503, 430)
    compare(expected.crop(empty_field), actual.crop(empty_field), tmp_path / "password-comparison.png")


def test_windows_7_cover_wallpaper_right_of_the_recycle_bin_matches_the_top_220_rows(qt_app, tmp_path):
    from PySide6.QtCore import QUrl
    from PySide6.QtQuick import QQuickView
    from PySide6.QtTest import QSignalSpy
    from reference import qimage_to_pil

    wallpaper = REPO / "data/wallpapers/Windows7.jpg"
    scene = tmp_path / "wallpaper.qml"
    scene.write_text(f"""import QtQuick
import org.kde.plasma.wallpapers.image as Wallpaper
Wallpaper.TransientImage {{
    width: 1024
    height: 768
    fillMode: Image.PreserveAspectCrop
    source: "{wallpaper.as_uri()}"
    readonly property bool ready: status === Image.Ready
}}
""")
    view = QQuickView()
    view.setSource(QUrl.fromLocalFile(str(scene)))
    assert not view.errors(), view.errors()
    view.show()
    try:
        item = view.rootObject()
        ready = QSignalSpy(item.readyChanged)
        assert item.property("ready") or ready.wait(5000)
        area = (80, 0, 1024, 220)
        native = screenshot("themes/win7/desktop").crop(area)
        actual = qimage_to_pil(view.grabWindow()).crop(area)
        compare(native, actual, tmp_path / "wallpaper-cover.png")
    finally:
        view.close()
