"""Our "2000" loading screen: its progress bar against the Windows 2000 guest's, and the renderer other suites share."""

import shutil
from contextlib import contextmanager

import pytest
from conftest import REPO, load_script
from login_theme import smoothed_application_font
from PIL import Image, ImageChops
from reference import bounding_box, qimage_to_pil, screenshot

SPLASH = REPO / "splash/chicago95.splashscreen/contents/splash"
LOADING_TEXT_BOX = (201, 437, 266, 446)
MARK = (264, 44, 476, 240)  # the framed squares behind the logo
# Where each line of lettering is searched for: (left, top, right, bottom).
NAME_LINE = (130, 258, 560, 303)
EDITION_LINE = (250, 304, 560, 341)
TAGLINE_LINE = (300, 343, 560, 362)
COMPANY_LINE = (110, 236, 250, 257)
CORNER = (450, 5, 639, 40)


@contextmanager
def splash_view(qt_app, folder, booting=True, *, size=(640, 480), stage=3, strip_step=-1, **settings):
    """Our loading screen with the given settings.js values, shown 300ms: the boot
    page while booting, else the screen KSplash shows after log on."""
    from PySide6.QtCore import QTimer, QUrl
    from PySide6.QtQuick import QQuickView

    shutil.copytree(SPLASH, folder, dirs_exist_ok=True)
    values = {
        "style": "2000",
        "brandText": "Chicago95",
        "brandLogo": "",
        "edition": "Professional",
        "loadingText": "Starting up...",
        "footer": "Copyright © 1985-1999 Microsoft Corporation",
        "picture": "",
        **settings,
    }
    (folder / "settings.js").write_text(
        ".pragma library\n" + "".join(f'var {key} = "{value}"\n' for key, value in values.items())
    )
    view = QQuickView()
    view.setResizeMode(QQuickView.SizeRootObjectToView)
    view.resize(*size)
    view.setSource(QUrl.fromLocalFile(str(folder / "Splash.qml")))
    assert [error.toString() for error in view.errors()] == []
    view.rootObject().setProperty("stage", stage)
    view.rootObject().setProperty("bootStripStep", strip_step)
    view.rootObject().setProperty("booting", booting)
    view.show()
    QTimer.singleShot(300, qt_app.quit)
    qt_app.exec()
    try:
        yield view
    finally:
        view.close()


def dress_status_dialog_in_luna(folder, shutdown):
    """What Setup adds to an XP Classic loading screen in the folder: Luna's status dialog, its frame and the
    edition's banner. Gives the settings.js values that go with them."""
    parts = folder / "luna/splash"
    shutil.copytree(REPO / "luna/splash", parts, dirs_exist_ok=True)
    shutil.copy(REPO / "sddm/Chicago95Plasma/LunaDressFrame.qml", parts)
    assert shutdown.save_luna_dialog_frames(str(parts / "luna-dialog-frame.png"))
    look = {"style": "2001", "osName": "Windows XP", "osCompany": "Microsoft"}
    assert shutdown.render_login_banner(look, folder / "brand-banner.png", status=True)
    return {"logonStyle": "2000", "dialogDress": "luna"}


def render_splash(qt_app, folder, **options):
    """splash_view's screen as a PIL image."""
    with smoothed_application_font(qt_app), splash_view(qt_app, folder, **options) as view:
        return qimage_to_pil(view.grabWindow())


@pytest.fixture(scope="module")
def ours(qt_app, tmp_path_factory):
    return render_splash(qt_app, tmp_path_factory.mktemp("splash"))


def test_half_full_progress_bar_matches_native_windows_2000(ours):
    original = screenshot("win2000-boot-bar")
    assert ours.crop((273, 436, 438, 446)).tobytes() == original.tobytes()


def ink(image, area):
    return bounding_box(image, lambda c: sum(c) < 300, (area[0], area[2]), (area[1], area[3]))


def test_corner_shows_nothing_without_a_company(ours):
    assert ink(ours, CORNER) is None


def test_the_luna_dressed_status_dialog_hangs_417x151_a_third_of_the_way_down_a_black_screen(qt_app, tmp_path):
    settings = dress_status_dialog_in_luna(tmp_path, load_script("chicago95-shutdown"))
    image = render_splash(qt_app, tmp_path, booting=False, size=(1024, 768), stage=0, **settings)
    black = Image.new("RGB", image.size)
    assert ImageChops.difference(image, black).getbbox() == (303, 205, 720, 356)
