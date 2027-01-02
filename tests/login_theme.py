"""Renders the login theme (sddm/Chicago95Plasma) without SDDM, with lib/login_preview's stand-ins for the
objects SDDM gives a theme, so tests can compare the dialog with the original screenshots."""

import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

from conftest import REPO
from login_preview import login_context, prepare_login_theme
from PySide6.QtCore import QObject, Qt, QTimer, QUrl
from PySide6.QtGui import QFont
from PySide6.QtQuick import QQuickView
from PySide6.QtTest import QTest

THEME = REPO / "sddm/Chicago95Plasma"


@contextmanager
def smoothed_application_font(app):
    """The greeter and the loading screen turn no smoothing off for the whole process: their dialogs have to."""
    previous = app.font()
    font = QFont(previous)
    font.setStyleStrategy(QFont.PreferAntialias | QFont.NoSubpixelAntialias)
    app.setFont(font)
    try:
        yield
    finally:
        app.setFont(previous)


@contextmanager
def login_view(
    app,
    folder,
    size=(640, 480),
    user="user",
    host_name="WINDOWS",
    banner=None,
    show_options=False,
    layouts=(("us", "English (US)"),),
    users=("user",),
    caps_lock=False,
    can_sleep=True,
    can_hibernate=None,
    failed=False,
    caret_visible=None,
    password="",
    keyboard_cues=False,
    **settings,
):
    """The login screen shown in a QQuickView, 300ms after it loaded (and after a failed log on, when failed, or
    with password typed into its field);
    folder receives a copy of the theme (with the UI font, when installed, and the banner picture, when given,
    as Setup puts them there) and the stand-in module."""
    folder = Path(folder)
    main_qml = prepare_login_theme(THEME, folder, banner=banner)
    context_objects = login_context(
        THEME,
        host_name=host_name,
        user=user,
        users=users,
        layouts=layouts,
        caps_lock=caps_lock,
        can_sleep=can_sleep,
        can_hibernate=can_hibernate,
        **settings,
    )
    view = QQuickView()
    view.engine().addImportPath(str(folder / "imports"))
    for name, value in context_objects.items():
        view.rootContext().setContextProperty(name, value)
    view.setResizeMode(QQuickView.SizeRootObjectToView)
    view.resize(*size)
    view.setSource(QUrl.fromLocalFile(str(main_qml)))
    errors = [error.toString() for error in view.errors()]
    if errors:
        raise AssertionError(errors)
    view.rootObject().setProperty("showOptions", show_options)
    view.show()
    if keyboard_cues:
        view.rootObject().setProperty("keyboardCues", True)
    if password:
        view.rootObject().findChild(QObject, "passwordInput").setProperty("text", password)
    if failed:
        context_objects["sddm"].loginFailed.emit()
    QTimer.singleShot(300, app.quit)
    app.exec()
    if caret_visible is not None:
        view.activeFocusItem().setProperty("cursorVisible", caret_visible)
    wait_for_still_frame(app, view)
    try:
        yield view
    finally:
        view.close()


def wait_for_still_frame(app, view, attempts=20):
    """Late in a long test process the 120ms fades start after the fixed wait, so wait for two equal frames."""
    previous = view.grabWindow()
    for _ in range(attempts):
        QTimer.singleShot(100, app.quit)
        app.exec()
        current = view.grabWindow()
        if current == previous:
            return
        previous = current


def render_login(app, folder, **options):
    """The login screen as a PIL image (login_view's options)."""
    from reference import qimage_to_pil

    with smoothed_application_font(app), login_view(app, folder, **options) as view:
        return qimage_to_pil(view.grabWindow())


def render_aero_lock(app, folder, size, user, brand_text, *, edition="", logo=""):
    """Render the lock page with the same stand-in user and authenticator used by the greeter tests."""
    from reference import qimage_to_pil

    theme = prepare_login_theme(THEME, folder).parent
    scene = theme / "test-lock.qml"
    scene.write_text("""import QtQuick
AeroLockScreen {
    canSwitchUser: true
    authenticator: QtObject { signal failed(int kind) }
}""")
    view = QQuickView()
    view.setResizeMode(QQuickView.SizeRootObjectToView)
    view.setInitialProperties(
        {
            "userName": user,
            "brandText": brand_text,
            "brandEdition": edition,
            "brandLogo": QUrl.fromLocalFile(str(theme / logo)) if logo else QUrl(),
        }
    )
    view.resize(*size)
    view.setSource(QUrl.fromLocalFile(str(scene)))
    errors = [error.toString() for error in view.errors()]
    assert not errors, errors
    view.show()
    try:
        QTimer.singleShot(300, app.quit)
        app.exec()
        return qimage_to_pil(view.grabWindow())
    finally:
        view.close()


def build_nt_dialog_fonts(theme, look):
    """Setup's 120 DPI dialog strikes of the look's Tahoma in theme; False where that Tahoma is not imported."""
    theme.mkdir(parents=True, exist_ok=True)
    edition = "XP" if look == "2001" else "2000"
    subprocess.run([sys.executable, REPO / "setup/make_nt_dialog_fonts.py", edition, theme], check=True)
    return all((theme / f"Dialog120-{style}.ttf").is_file() for style in ("Regular", "Bold", "Message"))


def render_classic_lock(folder, size, banner=None, *, look="2000", typed=False, rejected=False, caret_visible=None):
    from reference import qimage_to_pil

    theme = prepare_login_theme(THEME, folder, banner=banner).parent
    dialog_fonts = look in ("2000", "2001") and build_nt_dialog_fonts(theme, look)
    scene = theme / "test-lock.qml"
    scene.write_text("""import QtQuick
ClassicLockScreen {
    userName: "ref"
    authenticator: QtObject { signal failed(int kind) }
    onPasswordEntered: authenticator.failed(0)
}""")
    view = QQuickView()
    view.setResizeMode(QQuickView.SizeRootObjectToView)
    view.setInitialProperties(
        {
            "modern": look in ("2000", "2001"),
            "xpClassic": look == "2001",
            "dialogFonts": dialog_fonts,
            "gradientSource": QUrl.fromLocalFile(str(REPO / "luna/qml/HighColorGradient.qml")),
            "hostName": "XP-REFERENCE" if look == "2001" else "REF-0F850E84937",
            "fullName": "" if look == "2001" else "ref",
            "bannerSource": QUrl.fromLocalFile(str(theme / "brand-banner.png")) if banner else QUrl(),
        }
    )
    view.resize(*size)
    view.setSource(QUrl.fromLocalFile(str(scene)))
    assert not view.errors()
    view.show()
    try:
        QTest.qWait(150)
        if typed or rejected:
            for key in (Qt.Key_Z, Qt.Key_X, Qt.Key_Y):
                QTest.keyClick(view, key)
            if rejected:
                QTest.keyClick(view, Qt.Key_Return)
        if caret_visible is not None:
            view.activeFocusItem().setProperty("cursorVisible", caret_visible)
        QTest.qWait(120)
        return qimage_to_pil(view.grabWindow())
    finally:
        view.close()


CONTROLS = (
    "RetroButton",
    "RetroField",
    "ClassicButton",
    "ClassicField",
    "RetroCombo",
    "RetroCheck",
    "ArrowButton",
    "PopupList",
)
LEAVES = ("RetroLabel", "ClassicText", "QQuickText", "QQuickImage", "QQuickCanvasItem")


def shown_items(item):
    """Every visible control, text and picture under item, as a reader sees them: a control counts as one
    (its own caption and frame are inside it), a text only when it has some. An item stacked below its
    siblings (z under 0) is a backdrop for the others to lie on."""
    found = []
    for child in item.childItems():
        if not child.isVisible() or child.width() <= 0 or child.height() <= 0 or child.z() < 0:
            continue
        kind = child.metaObject().className()
        if kind.startswith(CONTROLS):
            found.append(child)
        elif kind.startswith(LEAVES):
            if not kind.startswith(("RetroLabel", "ClassicText", "QQuickText")) or child.property("text"):
                found.append(child)
        else:
            found += shown_items(child)
    return found


def scene_rect(item):
    from PySide6.QtCore import QRectF

    return item.mapRectToScene(QRectF(0, 0, item.width(), item.height()))


def raised_popup(item):
    """The popup (a balloon, a list, a message box: an item raised above its siblings) item is in, or None."""
    while item is not None:
        if item.z() > 0:
            return item
        item = item.parentItem()
    return None


def overlapping_pairs(root):
    """The pairs of shown items whose rectangles cross, each as two descriptions. A popup covers what lies
    under it, so only the items of one popup, or of none, are compared with each other."""
    items = shown_items(root)
    pairs = []
    for index, first in enumerate(items):
        for second in items[index + 1 :]:
            if raised_popup(first) is raised_popup(second) and scene_rect(first).intersects(scene_rect(second)):
                pairs.append((describe(first), describe(second)))
    return pairs


def describe(item):
    rect = scene_rect(item)
    label = item.property("text") or item.property("label") or item.objectName() or item.metaObject().className()
    return f"{label!s:.30} at {rect.x():.0f},{rect.y():.0f} {rect.width():.0f}x{rect.height():.0f}"


def shown_texts(item):
    """The texts a reader sees under item, walking the items as they are drawn (delegates included)."""
    texts = []
    for child in item.childItems():
        if not child.isVisible():
            continue
        if child.metaObject().className().startswith("QQuickText") and child.property("text"):
            texts.append(child.property("text"))
        texts += shown_texts(child)
    return texts
