"""9x and 2000 shutdown use a screen-wide black checker, never desaturating the desktop.

The guests blacken the pixels whose column and row add up to an odd number."""

import pytest
from conftest import load_script
from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QDialog


@pytest.fixture
def shutdown(qt_app):
    return load_script("chicago95-shutdown")


def test_stipple_is_alternating_opaque_black_and_transparent_pixels(shutdown, qt_app):
    overlay = shutdown.ShutdownStipple(qt_app.primaryScreen())
    overlay.resize(20, 20)
    image = overlay.grab().toImage()
    for y in range(20):
        for x in range(20):
            pixel = image.pixelColor(x, y)
            assert pixel.alpha() == (255 if (x + y) % 2 == 1 else 0)
            if pixel.alpha():
                assert pixel == QColor("black")
    overlay.close()


def test_xp_classic_shutdown_dialog_gets_no_checker_backdrop(shutdown, qt_app):
    dialog = shutdown.ShutDownDialog({"style": "2001"})

    assert shutdown.shutdown_backdrops(dialog) == []
    dialog.close()


@pytest.mark.parametrize("style", ["1995", "1998", "2000"])
def test_9x_and_2000_shutdown_dialogs_get_a_checker_backdrop_on_every_screen(shutdown, qt_app, style):
    dialog = shutdown.ShutDownDialog({"style": style})
    overlays = shutdown.shutdown_backdrops(dialog)

    assert len(overlays) == len(qt_app.screens())
    assert dialog.windowHandle().transientParent() in [overlay.windowHandle() for overlay in overlays]
    for overlay in overlays:
        overlay.close()
    dialog.close()


@pytest.mark.parametrize("accepted", [False, True])
def test_backdrops_close_when_the_shutdown_dialog_finishes(shutdown, qt_app, monkeypatch, accepted):
    dialog = shutdown.ShutDownDialog({"style": "1998"})
    overlays = shutdown.shutdown_backdrops(dialog)
    monkeypatch.setattr(shutdown, "shutdown_backdrops", lambda _: overlays)
    QTimer.singleShot(0, lambda: dialog.done(QDialog.Accepted if accepted else QDialog.Rejected))
    assert shutdown.ask(dialog) == accepted
    assert all(not overlay.isVisible() for overlay in overlays)
    assert dialog.windowHandle().transientParent() is None


@pytest.mark.parametrize("scale", ["1.5", "2"])
def test_dots_remain_one_physical_pixel_at_desktop_scaling(scale):
    import os
    import subprocess
    import sys

    from conftest import REPO

    program = """
import sys, os
sys.path.insert(0, str(__import__('pathlib').Path.cwd().parent / 'tests'))
import conftest
os.environ['QT_SCALE_FACTOR'] = sys.argv[1]
from PySide6.QtWidgets import QApplication
app = QApplication([])
shutdown = conftest.load_script('chicago95-shutdown')
overlay = shutdown.ShutdownStipple(app.primaryScreen())
overlay.resize(20, 20)
image = overlay.grab().toImage()
assert image.devicePixelRatio() == float(sys.argv[1])
for y in range(image.height()):
    for x in range(image.width()):
        assert image.pixelColor(x, y).alpha() == (255 if (x + y) % 2 == 1 else 0), (x, y)
"""
    result = subprocess.run(
        [sys.executable, "-c", program, scale],
        cwd=REPO,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
