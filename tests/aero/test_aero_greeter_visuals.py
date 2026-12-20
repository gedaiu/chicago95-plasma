"""Composite the upstream lock/login art at Windows 7's measured positions, then check the live QML pixels."""

import os
import shutil
from pathlib import Path

import numpy as np
import pytest
from conftest import REPO
from login_theme import render_aero_lock
from PIL import Image, ImageChops, ImageOps, ImageStat
from PySide6.QtCore import QObject, QPointF, Qt, QUrl
from PySide6.QtQuick import QQuickView
from PySide6.QtTest import QTest
from reference import qimage_to_pil
from test_aero_imported_art import CACHE, vector_art
from visual.render_session_screen import render_aero_entry, render_aero_power_menu, render_aero_submit


@pytest.fixture(scope="module")
def greeter(tmp_path_factory):
    src = CACHE / "sddm-f51ca15"
    if not (src / "background").is_file():
        pytest.skip("requires the upstream images from aero/fetch-login-art.sh")
    folder = tmp_path_factory.mktemp("greeter")
    art = folder / "aero-art"
    art.mkdir()
    shutil.copytree(REPO / "sddm/Chicago95Plasma/fonts", folder / "fonts")
    shutil.copy(src / "background", art)
    for name in ("AeroLogin", "AeroLockScreen", "BlinkingCaret"):
        shutil.copy(REPO / f"sddm/Chicago95Plasma/{name}.qml", folder)
    for artwork in (REPO / "sddm/Chicago95Plasma").glob("Aero*.svg"):
        shutil.copy(artwork, folder)
    for wallpaper in ("AeroBackground4x3.jpg", "AeroBackground1024x768.jpg"):
        shutil.copy(REPO / "sddm/Chicago95Plasma" / wallpaper, folder)
    for icon in src.glob("*.png"):
        if icon.name == "user.png":
            shutil.copy(icon, art)
            continue
        with Image.open(icon) as original:
            (art / icon.with_suffix(".svg").name).write_bytes(vector_art.bitmap_svg(original))
    return folder, src


def submit_images(qt_app, folder, state):
    native = Image.open(REPO.parent / f"tests/references/themes/win7/sign-in/submit/{state}.png").convert("RGB")
    frame = render_aero_submit(qt_app, folder, (800, 600), "Reference", "Windows 7", state)
    return frame.crop((516, 407, 547, 438)), native


@pytest.mark.parametrize("state", ("idle", "hover", "held", "held-outside", "released-outside"))
def test_submit_arrow_matches_the_windows_7_sign_in_states(qt_app, tmp_path, state):
    actual, expected = submit_images(qt_app, tmp_path, state)
    delta = np.abs(np.asarray(actual, dtype=np.int16) - np.asarray(expected, dtype=np.int16))
    if state in ("hover", "held"):
        # The VM paints its pointer over the lower-left edge of the circle.
        mask = np.ones(delta.shape[:2], dtype=bool)
        mask[22:, 7:27] = False
        delta = delta[mask]
    assert delta.mean() < 7


@pytest.mark.parametrize("locked", [False, True], ids=["login", "unlock"])
def test_portrait_credentials_power_and_failure_render_in_place(qt_app, greeter, locked, tmp_path):
    folder, src = greeter
    # QML stand-ins cannot authenticate, change sessions or power off the host.
    if locked:
        component = 'AeroLockScreen { userName: "AeroTest"; authenticator: QtObject { signal failed(int kind) }'
    else:
        component = (
            'AeroLogin { lastUser: "AeroTest"; users: ["AeroTest"]; sessions: []; lastSession: 0; '
            "greeter: QtObject { signal loginFailed(); property bool canPowerOff: true; "
            "property bool canReboot: true; property bool canSuspend: true; property bool canHibernate: true }"
        )
    scene = folder / "scene.qml"
    scene.write_text("import QtQuick\n" + component + '\nwidth: 800; height: 600; brandText: "Windows 7" }')
    view = QQuickView()
    view.setSource(QUrl.fromLocalFile(str(scene)))
    assert not view.errors()
    view.show()
    try:
        QTest.qWait(80)
        actual = qimage_to_pil(view.grabWindow())
        background = ImageOps.fit(Image.open(folder / "AeroBackground4x3.jpg").convert("RGB"), actual.size)
        expected = background.convert("RGBA")

        def paste(name, xy, size):
            img = Image.open(src / f"{name}.png").convert("RGBA").resize(size, Image.Resampling.LANCZOS)
            expected.alpha_composite(img, xy)

        portrait_top = 149 if locked else 182
        paste("user", (337, portrait_top + 32), (126, 126))
        paste("12223", (305, portrait_top), (190, 190))
        paste("access-button", (34, 538), (38, 28))
        paste("12213", (41, 540), (24, 24))
        if not locked:
            paste("power", (708, 538), (38, 28))
            paste("power-glyph", (715, 540), (24, 24))
        field = view.rootObject().findChild(QObject, "aeroPassword")
        origin = field.mapToScene(QPointF(0, 0)).toPoint()
        x, y = origin.x(), origin.y()
        arrow_y = y - 3
        paste("go", (x + 229, arrow_y), (30, 30))
        # Include the button area even on unlock, where it must show the wallpaper.
        for name, box in (
            ("portrait", (305, portrait_top, 495, portrait_top + 190)),
            ("access", (34, 538, 72, 566)),
            ("power", (708, 538, 746, 566)),
            ("submit", (x + 229, arrow_y, x + 259, arrow_y + 30)),
        ):
            diff = ImageChops.difference(actual.crop(box), expected.convert("RGB").crop(box))
            if max(ImageStat.Stat(diff).mean) > 19:
                actual.save(tmp_path / "actual.png")
                expected.save(tmp_path / "reference.png")
                pytest.fail(f"{name} image mismatch; evidence in {tmp_path}")
        if not locked:
            arrow = view.rootObject().findChild(QObject, "aeroPowerOptions")
            QTest.mouseClick(view, Qt.LeftButton, pos=arrow.mapToScene(QPointF(10, 14)).toPoint())
            QTest.qWait(150)
            menu_diff = ImageChops.difference(actual, qimage_to_pil(view.grabWindow()))
            assert menu_diff.crop((600, 400, 766, 538)).getbbox(), "The opened power menu must paint above the button"
            QTest.keyClick(view, Qt.Key_Escape)
        view.rootObject().property("greeter").loginFailed.emit()
        QTest.qWait(40)
        failed = qimage_to_pil(view.grabWindow())
        confirm = view.rootObject().findChild(QObject, "aeroFailureConfirm")
        assert not field.isVisible() and confirm.hasActiveFocus()
        area = (353, 476, 446, 504)
        changed = ImageChops.difference(actual.crop(area), failed.crop(area)).convert("L")
        assert sum(changed.histogram()[35:]) > 50, "A rejected credential must paint the confirmation button"
        QTest.mouseClick(view, Qt.LeftButton, pos=confirm.mapToScene(QPointF(45, 14)).toPoint())
        assert field.isVisible() and field.hasActiveFocus()
    finally:
        view.close()


def test_welcome_screen_draws_the_status_and_cycles_the_spinner(qt_app, tmp_path, monkeypatch):
    session = tmp_path / "chicago95/session"
    session.mkdir(parents=True)
    original = CACHE / "sddm-f51ca15"
    if not (original / "spinner.png").is_file():
        original = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "chicago95/session"
    if not all((original / name).is_file() for name in ("background", "spinner.png")):
        pytest.skip("requires the Windows 7 session background and spinner from Setup")
    shutil.copy(original / "background", session)
    with Image.open(original / "spinner.png") as image:
        strip = image.convert("RGBA")
    (session / "spinner.svg").write_bytes(vector_art.bitmap_svg(strip))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    view = QQuickView()
    view.setResizeMode(QQuickView.SizeRootObjectToView)
    view.resize(800, 600)
    view.setInitialProperties({"animated": False})
    view.setSource(QUrl.fromLocalFile(str(REPO / "splash/chicago95.splashscreen/contents/splash/SevenSession.qml")))
    assert not view.errors()
    view.show()
    try:
        root = view.rootObject()
        assert root.property("strip").toLocalFile() == str(session / "spinner.svg")
        assert root.property("statusText") == "Welcome"
        QTest.qWait(50)
        spinner = root.findChild(QObject, "sessionSpinner")
        origin = spinner.mapToScene(QPointF(0, 0))
        x, y = round(origin.x()), round(origin.y())
        background = ImageOps.fit(Image.open(session / "background").convert("RGB"), (800, 600))
        # Keep its slot in the Row while capturing the backdrop beneath the spinner.
        spinner.setOpacity(0)
        QTest.qWait(25)
        clean = qimage_to_pil(view.grabWindow())
        spinner.setOpacity(1)
        for frame in (0, 6, 12, 17):
            root.setProperty("frame", frame)
            QTest.qWait(25)
            actual = qimage_to_pil(view.grabWindow())
            box = (x, y, x + 20, y + 20)
            expected = clean.crop(box).convert("RGBA")
            expected.alpha_composite(strip.crop((frame * 20, 0, frame * 20 + 20, 20)))
            diff = ImageChops.difference(actual.crop(box), expected.convert("RGB"))
            assert max(ImageStat.Stat(diff).mean) < 20
            unpainted = ImageChops.difference(actual.crop(box), clean.crop(box))
            assert sum(ImageStat.Stat(diff).mean) < sum(ImageStat.Stat(unpainted).mean)
        # A visible Welcome label must paint immediately to the right of the spinner.
        label = (x + 28, y - 5, 800 - x, y + 25)
        ink = ImageChops.difference(actual.crop(label), background.crop(label)).convert("L")
        assert sum(ink.histogram()[60:]) > 130
        root.setProperty("animated", True)
        QTest.qWait(180)
        assert root.property("frame") != 17
    finally:
        view.close()


@pytest.mark.parametrize("scale", (1, 1.5))
def test_glass_rim_and_shadow_follow_the_account_frame_artwork(greeter, scale):
    from test_aero_imported_art import render

    folder, src = greeter
    size = (round(190 * scale),) * 2
    frame = render((folder / "AeroPortraitFrame.svg").read_bytes(), size)
    reference = Image.open(src / "12223.png").convert("RGBA").resize(size, Image.Resampling.LANCZOS)
    desktop = Image.new("RGBA", size, "#247eb8")
    actual = Image.alpha_composite(desktop, frame).convert("RGB")
    expected = Image.alpha_composite(desktop, reference).convert("RGB")
    diff = ImageChops.difference(actual, expected)
    # Check the thin rim separately from the unpainted center and the outer shadow.
    for box in ((19, 38, 32, 154), (51, 15, 139, 32)):
        strip = diff.crop(tuple(round(v * scale) for v in box))
        assert max(ImageStat.Stat(strip).mean) < 16


def test_account_frame_strays_over_48_levels_from_the_native_glass_on_fewer_than_20_pixels(greeter):
    from test_aero_imported_art import render

    folder, src = greeter
    desktop = Image.new("RGBA", (190, 190), "#247eb8")
    frame = render((folder / "AeroPortraitFrame.svg").read_bytes(), desktop.size)
    native = Image.open(src / "12223.png").convert("RGBA")
    actual, expected = (
        np.asarray(Image.alpha_composite(desktop, glass).convert("RGB"), dtype=np.int16) for glass in (frame, native)
    )
    assert np.count_nonzero(np.abs(actual - expected).max(axis=2) > 48) < 20


@pytest.mark.parametrize("pose", ("", "-hover", "-active"))
def test_switch_user_face_strays_over_48_levels_from_the_native_sprite_on_fewer_than_20_pixels(greeter, pose):
    from test_aero_imported_art import render

    folder, src = greeter
    native = Image.open(src / f"switch-user-button{pose}.png").convert("RGBA")
    face = render((folder / f"AeroSwitchUser{pose}.svg").read_bytes(), native.size)
    desktop = Image.new("RGBA", native.size, "#1e96e6")
    actual, expected = (
        np.asarray(Image.alpha_composite(desktop, glass).convert("RGB"), dtype=np.int16) for glass in (face, native)
    )
    assert np.count_nonzero(np.abs(actual - expected).max(axis=2) > 48) < 20


def test_unlock_switch_user_button_clears_input_and_fits_above_branding(qt_app, greeter):
    from PySide6.QtTest import QSignalSpy

    folder, _ = greeter
    scene = folder / "switch.qml"
    scene.write_text(
        'import QtQuick\nAeroLockScreen { width: 640; height: 480; userName: "Demo"; brandText: "Fedora" }'
    )
    view = QQuickView()
    view.setSource(QUrl.fromLocalFile(str(scene)))
    assert not view.errors()
    view.show()
    try:
        root = view.rootObject()
        switch = root.findChild(QObject, "aeroSwitchUser")
        assert not switch.isVisible()
        assert switch.property("background").property("source").fileName() == "AeroSwitchUser.svg"
        root.setProperty("canSwitchUser", True)
        QTest.qWait(50)
        assert switch.isVisible()
        position = switch.mapToScene(QPointF(0, 0))
        assert position.y() + switch.height() < view.height() - 57
        screenshot = qimage_to_pil(view.grabWindow())
        box = (round(position.x()), round(position.y()), round(position.x()) + 108, round(position.y()) + 28)
        field = root.findChild(QObject, "aeroPassword")
        field.setProperty("text", "sample")
        signal = QSignalSpy(root.switchUserRequested)
        QTest.mouseClick(view, Qt.LeftButton, pos=switch.mapToScene(QPointF(54, 14)).toPoint())
        assert signal.count() == 1 and field.property("text") == ""
        root.setProperty("canSwitchUser", False)
        QTest.qWait(30)
        diff = ImageChops.difference(screenshot.crop(box), qimage_to_pil(view.grabWindow()).crop(box)).convert("L")
        assert sum(diff.histogram()[25:]) > 500
    finally:
        view.close()


@pytest.mark.parametrize(
    "width,height,reference", [(1024, 768, "win7-sp1-aero-lock"), (800, 600, "win7-sp1-aero-lock-800")]
)
def test_lock_password_bounds_match_sp1(qt_app, tmp_path, width, height, reference, exact_original):
    import numpy as np
    from reference import screenshot

    actual = render_aero_lock(qt_app, tmp_path, (width, height), "Reference", "")
    actual.save(tmp_path / "lock.png")

    def bounds(im):
        # The password prompt occupies the left side. Sample its unprinted right half.
        a = np.asarray(im.convert("RGB"))
        left, top = width // 2 - 132, height // 2 + 70
        ys = np.flatnonzero(a[top : top + 82, left + 140 : left + 212].min(axis=(1, 2)) >= 240) + top
        assert len(ys)
        xs = np.flatnonzero(a[ys[2], left : left + 250].min(axis=1) >= 240) + left
        return xs.min(), ys.min(), xs.max(), ys.max()

    native = screenshot(reference)
    if (width, height) == (1024, 768):
        # Compare the uninterrupted wallpaper above the credential group.
        sky = (0, 0, width, 240)
        delta = np.abs(
            np.asarray(native.convert("RGB").crop(sky), dtype=np.int16)
            - np.asarray(actual.convert("RGB").crop(sky), dtype=np.int16)
        )
        assert delta.mean() < 0.03
    left, top, right, _ = bounds(native)
    assert bounds(actual) == pytest.approx(bounds(native), abs=2)
    # Fixed top edge excludes prompt text and the blinking caret.
    edge = (left + 8, top - 3, right - 8, top + 1)
    exact_original(native.crop(edge), actual.crop(edge))


def ink_box(image, box, darkest):
    pixels = np.asarray(image.convert("RGB").crop(box), dtype=np.int16)
    rows, columns = np.nonzero(darkest(pixels))
    return int(columns.min()), int(rows.min()), int(columns.max()), int(rows.max())


def test_sign_in_wordmark_covers_the_windows_7_professional_pixels_of_the_native_screen(qt_app, tmp_path):
    from login_theme import render_login

    native = Image.open(REPO.parent / "tests/references/themes/win7/sign-in.png")
    actual = render_login(
        qt_app,
        tmp_path,
        size=(800, 600),
        user="Reference",
        users=("Reference",),
        loginStyle="aero",
        brandText="Windows 7",
        edition="Professional",
        brandLogo="AeroBrandFlag.svg",
    )
    footer = (200, 510, 600, 600)

    def white(pixels):
        return pixels.min(axis=2) > 235

    assert ink_box(actual, footer, white) == ink_box(native, footer, white) == (97, 32, 330, 53)


def password_images(qt_app, folder, state):
    native = Image.open(REPO.parent / f"tests/references/themes/win7/sign-in/password-{state}.png").convert("RGB")
    frame = render_aero_entry(qt_app, folder, (800, 600), "Reference", "Windows 7", state)
    return frame.crop((280, 402, 551, 445)), native


def test_typed_password_draws_the_native_five_pixel_dots_and_one_pixel_caret(qt_app, tmp_path):
    actual, native = password_images(qt_app, tmp_path, "typed")

    def dark(pixels):
        return pixels.max(axis=2) < 180

    dots, caret = (12, 10, 41, 32), (41, 10, 60, 32)
    assert (ink_box(actual, dots, dark), ink_box(actual, caret, dark)) == (
        ink_box(native, dots, dark),
        ink_box(native, caret, dark),
    )


@pytest.mark.parametrize("state", ("idle", "hover", "held"))
def test_submit_glass_reflection_turns_down_at_row_15_on_the_left(state, qt_app, tmp_path):
    actual, native = submit_images(qt_app, tmp_path, state)

    def reflection_edge(image):
        brightness = np.asarray(image.convert("RGB"), dtype=int)[8:17, 4].sum(axis=1)
        return 9 + np.argmin(np.diff(brightness))

    assert reflection_edge(actual) == reflection_edge(native) == 15


def test_restart_highlight_has_the_native_pale_blue_at_row_11(qt_app, tmp_path):
    actual = render_aero_power_menu(qt_app, tmp_path, (800, 600), 1, "Reference", "Windows 7")
    native = Image.open(REPO.parent / "tests/references/themes/win7/sign-in/power-menu-restart.png")
    assert actual.getpixel((130, 11)) == native.convert("RGB").getpixel((130, 11)) == (237, 241, 246)


def test_shut_down_highlight_rounds_its_corner_through_cedff4_at_column_3_row_56(qt_app, tmp_path):
    actual = render_aero_power_menu(qt_app, tmp_path, (800, 600), 3, "Reference", "Windows 7")
    native = Image.open(REPO.parent / "tests/references/themes/win7/sign-in/power-menu-shutdown.png").convert("RGB")
    corner = (2, 55, 6, 58)
    spread = np.abs(np.asarray(actual.crop(corner), dtype=np.int16) - np.asarray(native.crop(corner), dtype=np.int16))
    assert (native.getpixel((3, 56)), int(spread.max()) <= 8) == ((206, 224, 245), True)


def test_four_selected_password_dots_fill_a_29_by_15_highlight(qt_app, tmp_path):
    actual, native = password_images(qt_app, tmp_path, "selected")

    def selection_bounds(image):
        return ink_box(image, (0, 0, 100, 40), lambda pixels: (pixels == (51, 153, 255)).all(axis=2))

    assert selection_bounds(actual) == selection_bounds(native) == (14, 13, 42, 27)


def test_hibernate_label_ends_at_column_85_in_the_open_menu(qt_app, tmp_path):
    actual = render_aero_power_menu(qt_app, tmp_path, (800, 600), 0, "Reference", "Windows 7")
    native = Image.open(REPO.parent / "tests/references/themes/win7/sign-in/power-menu-open.png")

    def last_ink_column(image):
        return ink_box(image, (0, 33, image.width, 55), lambda pixels: pixels.max(axis=2) < 100)[2]

    assert last_ink_column(actual) == last_ink_column(native) == 85


def test_cleared_password_prompt_ends_at_column_62(qt_app, tmp_path):
    actual, native = password_images(qt_app, tmp_path, "cleared")

    def last_ink_column(image):
        return ink_box(image, (0, 16, 85, 25), lambda pixels: pixels.max(axis=2) < 180)[2]

    assert last_ink_column(actual) == last_ink_column(native) == 62


@pytest.mark.parametrize("state", ("idle", "hover", "held"))
def test_submit_arrow_lower_tip_has_the_native_silver_finish(qt_app, tmp_path, state):
    actual, native = submit_images(qt_app, tmp_path, state)
    assert actual.getpixel((15, 21)) == native.getpixel((15, 21))


def test_password_top_border_starts_its_solid_gray_run_at_column_11(qt_app, tmp_path):
    actual, native = password_images(qt_app, tmp_path, "typed")

    def solid_border_start(image):
        row = np.asarray(image.convert("RGB"))[9]
        return np.flatnonzero((row == (102, 102, 102)).all(axis=1))[0]

    assert solid_border_start(actual) == solid_border_start(native) == 11


def test_password_outer_edge_blends_white_to_138_203_248_at_mid_height(qt_app, tmp_path):
    actual, native = password_images(qt_app, tmp_path, "typed")
    assert actual.getpixel((7, 20)) == native.getpixel((7, 20)) == (138, 203, 248)


@pytest.mark.parametrize("size,field_top", [((800, 600), 392), ((1024, 768), 480)])
def test_unlock_submit_glass_darkens_12_rows_below_the_password_field_top(qt_app, tmp_path, size, field_top):
    width, height = size
    actual = render_aero_lock(qt_app, tmp_path, size, "Reference", "")
    native = Image.open(REPO.parent / f"tests/references/themes/win7/lock-screen/{width}x{height}.png")

    def reflection_edge(image):
        left_glass = width // 2 + 120
        column = np.asarray(image.convert("RGB"), dtype=int)[field_top + 4 : field_top + 17, left_glass]
        return field_top + 5 + np.argmin(np.diff(column.sum(axis=1)))

    assert reflection_edge(actual) == reflection_edge(native) == field_top + 12
