from contextlib import contextmanager

import pytest
from conftest import REPO, run_bash_with_steps
from login_theme import overlapping_pairs
from PySide6.QtCore import QObject, Qt, QTimer, QUrl, Signal, Slot, qInstallMessageHandler
from PySide6.QtQuick import QQuickItem, QQuickView
from PySide6.QtTest import QTest
from reference import qimage_to_pil
from test_install import dry_run_log

THEME = REPO / "sddm/Chicago95Plasma"
LOCK_SCREEN_UI = REPO / "lockscreen/lockscreen/LockScreenUi.qml"
HARNESS = """import QtQuick 2.15
import "%s"

ClassicLockScreen {
    width: 800
    height: 600
    userName: "Nathan"
    modern: %s
    desktopColor: "#112233"
    %s
    authenticator: lockAuthenticator
    onPasswordEntered: password => lockAuthenticator.respond(password)
}
"""


class Authenticator(QObject):
    failed = Signal(int)

    def __init__(self):
        super().__init__()
        self.responses = []

    @Slot(str)
    def respond(self, password):
        self.responses.append(password)


def wait(app, milliseconds):
    QTimer.singleShot(milliseconds, app.quit)
    app.exec()


@contextmanager
def lock_screen(app, tmp_path, modern=False, screen_scale=None, size=(800, 600)):
    harness = tmp_path / "harness.qml"
    scale_line = f"screenScale: {screen_scale}" if screen_scale else ""
    if modern:
        scale_line += f'\n    bannerSource: "{(REPO / "data/2000-lock-banner.png").as_uri()}"'
    harness.write_text(HARNESS % (THEME.as_uri(), str(modern).lower(), scale_line))
    authenticator = Authenticator()
    view = QQuickView()
    view.rootContext().setContextProperty("lockAuthenticator", authenticator)
    view.setResizeMode(QQuickView.SizeRootObjectToView)
    view.resize(*size)
    view.setSource(QUrl.fromLocalFile(str(harness)))
    assert [error.toString() for error in view.errors()] == []
    view.show()
    wait(app, 300)
    try:
        yield view, authenticator
    finally:
        view.close()


def named(view, name):
    return view.rootObject().findChild(QQuickItem, name)


def type_password(app, view, keys):
    for key in keys:
        QTest.keyClick(view, Qt.Key_Return if key == "\r" else key)
    wait(app, 100)


def has_the_keyboard(view):
    return view.activeFocusItem().parentItem().objectName() == "lockPassword"


def sits_inside(child, window):
    bounds = child.mapRectToItem(window, child.boundingRect())
    # Use scene coordinates for controls drawn in device pixels at fractional scales.
    return window.boundingRect().adjusted(-0.001, -0.001, 0.001, 0.001).contains(bounds)


def shown_texts(item):
    texts = [item.property("text")] if item.metaObject().className().startswith("ClassicText") else []
    return texts + [text for child in item.childItems() if child.isVisible() for text in shown_texts(child)]


@pytest.mark.parametrize(("modern", "title"), [(False, "Windows Screen Saver"), (True, "Unlock Computer")])
def test_lock_dialog_is_titled_like_the_windows_of_its_look(qt_app, tmp_path, modern, title):
    with lock_screen(qt_app, tmp_path, modern) as (view, _):
        assert shown_texts(named(view, "lockDialog"))[0] == title


@pytest.mark.parametrize("modern", [False, True], ids=["9x", "2000"])
def test_password_box_has_the_keyboard_before_anything_is_typed(qt_app, tmp_path, modern):
    with lock_screen(qt_app, tmp_path, modern) as (view, _):
        assert has_the_keyboard(view)


def test_2000_dialog_names_the_user_who_can_unlock_it(qt_app, tmp_path):
    with lock_screen(qt_app, tmp_path, modern=True) as (view, _):
        assert "Only Nathan or an administrator can unlock this computer." in shown_texts(named(view, "lockDialog"))


def test_screen_around_the_dialog_is_the_desktop_colour(qt_app, tmp_path):
    with lock_screen(qt_app, tmp_path) as (view, _):
        image = qimage_to_pil(view.grabWindow()).convert("RGB")
        assert {image.getpixel(point) for point in [(10, 10), (790, 10), (10, 590), (790, 590)]} == {(0x11, 0x22, 0x33)}


@pytest.mark.parametrize(("screen_scale", "screen_pixels"), [(1, 1), (1.25, 1), (1.5, 2), (2, 2), (3, 3)])
def test_dialog_draws_a_classic_pixel_as_the_screen_scale_rounded_to_whole_screen_pixels(
    qt_app, tmp_path, screen_scale, screen_pixels
):
    with lock_screen(qt_app, tmp_path, screen_scale=screen_scale) as (view, _):
        assert named(view, "lockDialog").scale() * screen_scale == pytest.approx(screen_pixels)


def test_dialog_on_a_large_unscaled_screen_keeps_its_classic_size(qt_app, tmp_path):
    with lock_screen(qt_app, tmp_path, screen_scale=1, size=(2560, 1440)) as (view, _):
        assert named(view, "lockDialog").scale() == 1


def test_typing_a_password_and_enter_hands_it_to_the_authenticator(qt_app, tmp_path):
    with lock_screen(qt_app, tmp_path) as (view, authenticator):
        type_password(qt_app, view, "secret\r")
        assert authenticator.responses == ["secret"]


def test_wrong_password_brings_up_the_message_box(qt_app, tmp_path):
    with lock_screen(qt_app, tmp_path) as (view, authenticator):
        type_password(qt_app, view, "wrong\r")
        authenticator.failed.emit(0)
        wait(qt_app, 50)
        assert named(view, "lockMessage").isVisible()


def test_2000_rejected_password_dialog_fits_a_small_screen(qt_app, tmp_path):
    with lock_screen(qt_app, tmp_path, modern=True, size=(512, 384)) as (view, authenticator):
        authenticator.failed.emit(0)
        wait(qt_app, 50)
        message = named(view, "lockMessage")
        assert message.isVisible() and sits_inside(message, view.rootObject())
        assert sits_inside(named(view, "lockMessageOk"), message)


def test_a_fingerprint_failure_brings_up_no_message_box(qt_app, tmp_path):
    with lock_screen(qt_app, tmp_path) as (view, authenticator):
        authenticator.failed.emit(1)
        wait(qt_app, 50)
        assert not named(view, "lockMessage").isVisible()


def test_ok_on_the_message_box_closes_it_and_gives_the_empty_password_box_the_keyboard(qt_app, tmp_path):
    with lock_screen(qt_app, tmp_path) as (view, authenticator):
        type_password(qt_app, view, "wrong\r")
        authenticator.failed.emit(0)
        wait(qt_app, 50)
        type_password(qt_app, view, " ")
        field = named(view, "lockPassword")
        assert (
            named(view, "lockMessage").isVisible(),
            field.property("text"),
            has_the_keyboard(view),
        ) == (
            False,
            "",
            True,
        )


def test_cancel_empties_the_password_box(qt_app, tmp_path):
    with lock_screen(qt_app, tmp_path) as (view, _):
        type_password(qt_app, view, "half")
        named(view, "lockCancel").clicked.emit()
        wait(qt_app, 50)
        assert named(view, "lockPassword").property("text") == ""


@pytest.mark.parametrize("modern", [False, True], ids=["9x", "2000"])
@pytest.mark.parametrize("failed", [False, True], ids=["prompt", "message"])
def test_no_text_or_control_of_the_lock_screen_overlaps_another(qt_app, tmp_path, modern, failed):
    with lock_screen(qt_app, tmp_path, modern) as (view, authenticator):
        if failed:
            authenticator.failed.emit(0)
            wait(qt_app, 50)
        assert overlapping_pairs(view.rootObject()) == []


@pytest.mark.parametrize("modern", [False, True], ids=["9x", "2000"])
def test_every_text_and_control_sits_inside_its_window(qt_app, tmp_path, modern):
    with lock_screen(qt_app, tmp_path, modern) as (view, authenticator):
        authenticator.failed.emit(0)
        wait(qt_app, 50)
        windows = [named(view, "lockDialog"), named(view, "lockMessage")]
        assert [
            (window.objectName(), child.property("text") or child.property("label") or child.objectName())
            for window in windows
            for child in window.childItems()
            if child.isVisible() and not sits_inside(child, window)
        ] == []


@pytest.mark.parametrize(
    "screen",
    [THEME / "ClassicLockScreen.qml", REPO / "luna/lockscreen/LunaLockScreen.qml", THEME / "AeroLockScreen.qml"],
    ids=lambda screen: screen.stem,
)
def test_screen_loaded_before_it_is_given_an_authenticator_logs_no_warning_about_onfailed(qt_app, screen):
    messages = []
    previous = qInstallMessageHandler(lambda kind, context, text: messages.append(text))
    view = QQuickView()
    try:
        view.setSource(QUrl.fromLocalFile(str(screen)))
        wait(qt_app, 100)
    finally:
        qInstallMessageHandler(previous)
        view.close()
    assert (view.errors(), [text for text in messages if "onFailed" in text]) == ([], [])


def test_lock_screen_ui_hides_breezes_own_prompt_and_footer():
    text = LOCK_SCREEN_UI.read_text()
    assert (
        "the loaded screen draws the lock screen.\n            visible: false\n" in text,
        "id: footer\n            visible: false\n" in text,
    ) == (True, True)


def test_setup_installs_the_classic_screen_inside_the_lockscreen_package(tmp_path):
    log = dry_run_log(tmp_path, "--components=lockscreen", "--look=1998").replace(str(tmp_path), "~")
    assert "lockscreen/classic/ClassicLockScreen.qml" in log


def test_setup_draws_and_installs_the_windows_2000_lock_banner(tmp_path):
    log = dry_run_log(tmp_path, "--components=lockscreen", "--look=2000")
    assert "--lock-banner" in log
    assert "lockscreen/classic/brand-banner.png" in log


@pytest.mark.parametrize(("style", "xp_classic"), (("2000", "false"), ("2001", "true")))
def test_setup_writes_the_look_and_desktop_colour_into_the_lock_screen_settings(tmp_path, style, xp_classic):
    run_bash_with_steps(
        tmp_path,
        f"SETUP_DRY_RUN=0 SETUP_LOGIN_STYLE=2000 SETUP_START_MENU_STYLE={style} "
        "SETUP_BACKGROUND_COLOR=#3A6EA5 SETUP_FACE=212,208,200; "
        f"write_lockscreen_settings {tmp_path}",
    )
    settings = (tmp_path / "settings.js").read_text()
    assert settings.startswith('.pragma library\nvar look = "2000";\nvar desktopColor = "#3A6EA5";\n')
    assert 'var faceColor = "#D4D0C8";' in settings
    assert f"var xpClassic = {xp_classic};" in settings
    assert 'var hostName = "";' not in settings


def test_aero_unlock_forwards_return_and_clears_a_rejected_password(qt_app, tmp_path):
    harness = tmp_path / "aero.qml"
    harness.write_text(
        f'import QtQuick\nimport "{THEME.as_uri()}"\n'
        'AeroLockScreen { width: 800; height: 600; userName: "Demo"; authenticator: backend; '
        "onPasswordEntered: password => backend.respond(password) }"
    )
    backend = Authenticator()
    view = QQuickView()
    view.rootContext().setContextProperty("backend", backend)
    view.setSource(QUrl.fromLocalFile(str(harness)))
    assert not view.errors()
    view.show()
    try:
        wait(qt_app, 100)
        type_password(qt_app, view, "test\r")
        assert backend.responses == ["test"]
        backend.failed.emit(0)
        assert named(view, "aeroPassword").property("text") == ""
        confirmation = named(view, "aeroFailureConfirm")
        assert confirmation.isVisible() and confirmation.hasActiveFocus()
        QTest.keyClick(view, Qt.Key_Return)
        assert not confirmation.isVisible()
        assert named(view, "aeroPassword").hasActiveFocus()
    finally:
        view.close()
