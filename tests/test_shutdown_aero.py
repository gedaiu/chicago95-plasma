import numpy as np
import pytest
from conftest import REPO
from PIL import Image
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QFont, QImage, QPainter
from PySide6.QtTest import QTest


@pytest.fixture
def chooser(shutdown, qt_app, monkeypatch, tmp_path):
    settings = tmp_path / "chicago95rc"
    settings.write_text("[Look]\nwidgetStyle=aero\n[Branding]\nosName=Windows 7\nosEdition=Professional\n")
    monkeypatch.setattr(shutdown.chicago95ui, "CHICAGO95RC", str(settings))
    monkeypatch.setattr(shutdown, "sleep_action_available", lambda action: False)
    return shutdown.AeroSessionDialog()


def test_windows_7_professional_banner_has_30_pixel_lettering_and_reaches_column_409(chooser):
    image = chooser.grab().toImage().copy(90, 0, 360, 75).convertToFormat(QImage.Format_RGB32)
    pixels = np.frombuffer(image.bits(), np.uint8).reshape(image.height(), image.width(), 4)
    rows, columns = np.where(pixels[:, :, :3].min(axis=2) < 100)
    # Ink bounds in the 96 DPI shutdown.png, excluding the flag.
    assert (np.ptp(rows) + 1, 90 + columns.max()) == (30, 409)


def test_shutdown_description_uses_the_native_13_pixel_line_spacing(chooser):
    assert chooser.description.fontMetrics().lineSpacing() == 13


@pytest.mark.parametrize(
    ("face", "row", "native"),
    [("normal", 4, "#f1f1f1"), ("hover", 2, "#eaf6fd"), ("pressed", 2, "#e5f4fc")],
)
def test_shutdown_button_face_matches_native_upper_reflection_at_column_10(shutdown, qt_app, face, row, native):
    image = QImage(73, 21, QImage.Format_RGB32)
    image.fill(Qt.white)
    with QPainter(image) as painter:
        shutdown.aero_button_artwork().render(painter, face, QRectF(image.rect()))
    assert image.pixelColor(10, row).name() == native


def test_shutdown_computer_blue_screen_spans_columns_30_to_47_and_rows_90_to_105(chooser):
    image = chooser.grab().toImage().copy(20, 85, 32, 32).convertToFormat(QImage.Format_RGBA8888)
    pixels = np.frombuffer(image.bits(), np.uint8).reshape(32, 32, 4).astype(int)
    rows, columns = np.where(pixels[:, :, 2] - pixels[:, :, 0] > 70)
    assert (20 + columns.min(), 20 + columns.max(), 85 + rows.min(), 85 + rows.max()) == (30, 47, 90, 105)


def test_idle_selector_and_button_upper_shading_reaches_235_above_the_gloss_boundary(shutdown, qt_app):
    image = QImage(73, 21, QImage.Format_RGB32)
    with QPainter(image) as painter:
        shutdown.aero_button_artwork().render(painter, "normal", QRectF(image.rect()))
    assert image.pixelColor(10, 9).getRgb() == (235, 235, 235, 255)


@pytest.mark.parametrize(("elapsed", "native"), [(0, "#f2f2f2"), (750, "#ecf5fa"), (1000, "#eaf6fd")])
def test_default_ok_reflection_blends_between_the_two_native_aero_faces(chooser, qt_app, elapsed, native):
    chooser.show()
    qt_app.processEvents()
    button = chooser.buttons["confirm"]
    button.pulse.pause()
    button.pulse.setCurrentTime(elapsed)
    assert button.grab().toImage().pixelColor(11, 4).name() == native


def test_windows_wordmark_has_a_registered_mark_and_a_two_pixel_crossbar_on_the_7(chooser):
    image = chooser.grab().toImage()
    mark = image.copy(244, 30, 4, 5).convertToFormat(QImage.Format_Grayscale8)
    crossbar = [y for y in range(21, 29) if image.pixelColor(255, y).value() < 100]
    assert (min(bytes(mark.bits())) < 100, crossbar) == (True, [23, 24])


def test_switch_user_dropdown_ink_occupies_rows_4_through_11_in_the_first_13_pixel_row(chooser, qt_app):
    chooser.show()
    chooser.combo.showPopup()
    qt_app.processEvents()
    view = chooser.combo.view()
    row = view.visualRect(chooser.combo.model().index(0, 0))
    image = view.viewport().grab(row).toImage().convertToFormat(QImage.Format_RGB32)
    pixels = np.frombuffer(image.bits(), np.uint8).reshape(image.height(), image.width(), 4)
    rows = np.where(pixels[:, :, :3].min(axis=2) < 100)[0]
    assert (1 + rows.min(), 1 + rows.max()) == (4, 11)


def test_the_chooser_keeps_its_access_keys_hidden_until_a_key_asks_for_them(chooser, qt_app):
    chooser.show()
    QTest.keyClick(chooser.combo, Qt.Key_Down)
    assert chooser.property("keyboardCues") is None


@pytest.mark.parametrize("key", [Qt.Key_Alt, Qt.Key_Tab])
def test_alt_or_tab_shows_the_choosers_access_keys(chooser, qt_app, key):
    chooser.show()
    QTest.keyClick(chooser.combo, key)
    assert chooser.property("keyboardCues") is True


def test_hibernate_on_the_closed_drop_down_ends_by_column_53_as_in_the_guests_11_pixel_lettering(
    shutdown, qt_app, monkeypatch, chooser, request
):
    monkeypatch.setattr(shutdown, "sleep_action_available", lambda action: True)
    original_font = qt_app.font()
    request.addfinalizer(lambda: qt_app.setFont(original_font))
    qt_app.setFont(QFont("Segoe UI", 20))
    dialog = shutdown.AeroSessionDialog()
    dialog.combo.setCurrentIndex(dialog.combo.findText("Hibernate"))
    image = dialog.combo_face.grab().toImage()
    ink = [x for x in range(5, 200) if any(image.pixelColor(x, y).value() < 120 for y in range(5, 15))]
    assert max(ink) <= 53


@pytest.mark.parametrize(
    ("point", "native"), [((37, 93), (0, 24, 230)), ((41, 93), (199, 211, 255)), ((41, 101), (68, 87, 206))]
)
def test_the_computers_screen_is_split_into_a_vivid_left_and_a_pale_right_half(chooser, point, native):
    drawn = chooser.grab().toImage().pixelColor(*point).getRgb()[:3]
    assert max(abs(ours - theirs) for ours, theirs in zip(drawn, native, strict=True)) <= 40, drawn


def test_chooser_asks_for_the_windows_7_tahoma_first(chooser):
    assert chooser.font().families()[:2] == ["Chicago95 Windows 7 Tahoma", "Tahoma"]


def native_chooser():
    with Image.open(REPO.parent / "tests/references/themes/win7/shutdown.png") as capture:
        return np.asarray(capture.convert("RGB")).astype(int)


@pytest.mark.parametrize(
    ("box", "letters"),
    (((209, 186, 75, 23), (20, 55)), ((290, 186, 75, 23), (18, 57)), ((371, 186, 75, 23), (20, 55))),
    ids=("ok", "cancel", "help"),
)
def test_chooser_buttons_are_the_theme_bitmaps_75_by_23_at_100_percent(chooser, qt_app, box, letters):
    x, y, width, height = box
    chooser.show()
    qt_app.processEvents()
    chooser.buttons["confirm"].pulse.hold(753)
    image = chooser.grab().toImage().convertToFormat(QImage.Format_RGB32)
    drawn = np.frombuffer(image.bits(), np.uint8).reshape(image.height(), image.width(), 4)[..., 2::-1].astype(int)
    difference = np.abs(drawn - native_chooser())[y : y + height, x : x + width].max(2)
    difference[:, slice(*letters)] = 0
    assert difference.max() == 0


def test_chooser_selector_is_the_theme_bitmap_at_100_percent(chooser, qt_app):
    from PySide6.QtGui import QCursor

    chooser.move(0, 0)
    QCursor.setPos(chooser.width() + 50, 0)
    chooser.show()
    qt_app.processEvents()
    image = chooser.grab().toImage().convertToFormat(QImage.Format_RGB32)
    drawn = np.frombuffer(image.bits(), np.uint8).reshape(image.height(), image.width(), 4)[..., 2::-1].astype(int)
    difference = np.abs(drawn - native_chooser())[105:126, 66:383].max(2)
    difference[3:-3, 3:60] = 0
    assert difference.max() == 0


def test_focus_line_of_a_pressed_button_is_its_face_exclusive_or_f0f0f0(chooser, qt_app):
    chooser.show()
    button = chooser.buttons["cancel"]
    button.setDown(True)
    qt_app.processEvents()
    image = button.grab().toImage()
    # The guest's pressed Cancel button: the face is e5f4fc at the top of the line and 6db6dd at its foot.
    colours = {image.pixelColor(x, y).name() for x in range(20, 24) for y in (3, 19)}
    assert colours == {"#e5f4fc", "#15040c", "#6db6dd", "#9d462d"}
