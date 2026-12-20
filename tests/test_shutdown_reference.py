"""Our Shut Down dialogs against the guests' own, at the originals' sizes.

1995, 1998, 2000 and XP Classic are compared with their VM captures.
"""

import pytest
from conftest import needs_ui_font
from reference import (
    LOOK_2000_KDEGLOBALS,
    REFERENCES,
    bounding_box,
    close,
    installed_look,
    qimage_to_pil,
    screenshot,
)

DIALOG_2000 = (111, 70, 528, 339)  # the whole dialog: its 3px frame, the 18px title, the client area
FRAME, TITLE = 3, 18
# The dialogs with their frames, measured on the half-size thumbnails' frame edges (x 73.5-246 and
# y 64-175 for 1995, x 78.5-240 and y 49.5-146 for 1998), doubled.
FRAMED_SIZES = {"1995": (346, 224), "1998": (324, 196)}


def dialog_for(shutdown, qt_app, style, banner="Chicago95", company=""):
    dialog = shutdown.ShutDownDialog(
        {
            "style": style,
            "bannerText": banner,
            "osName": banner,
            "osCompany": company,
            "edition": "Professional",
            "osLogo": "",
            "companyLogo": "",
        },
        include_optional_radio=True,
    )
    dialog.show()
    qt_app.processEvents()
    return dialog


def whole_dialog(shutdown, qt_app, tmp_path_factory, style, banner):
    """Our dialog with the frame and title it draws, its close button from the look's own decoration."""
    import chicago95ui
    from aurorae_model import build_theme

    chicago95ui.DECORATION = build_theme(tmp_path_factory.mktemp(f"aurorae-{style}"), style)
    with installed_look(qt_app, f"[StartMenu]\nstyle={style}\n[Look]\nbevel=2000\n", LOOK_2000_KDEGLOBALS):
        dialog = dialog_for(shutdown, qt_app, style, banner=banner, company="Microsoft")
        image = qimage_to_pil(dialog.grab().toImage())
        dialog.close()
    return image


@pytest.fixture(scope="module")
def whole_2000(shutdown, qt_app, tmp_path_factory):
    return whole_dialog(shutdown, qt_app, tmp_path_factory, "2000", "Windows 2000")


@pytest.fixture(scope="module")
def whole_2001(shutdown, qt_app, tmp_path_factory):
    return whole_dialog(shutdown, qt_app, tmp_path_factory, "2001", "Windows XP")


@pytest.fixture(scope="module")
def native_2001():
    from PIL import Image

    with Image.open(REFERENCES / "themes/winxp-classic/shutdown-96dpi.png") as capture:
        return capture.convert("RGB")


def test_2000_dialog_is_417_by_269_with_its_frame_and_title_like_the_original(whole_2000):
    assert whole_2000.size == (DIALOG_2000[2] - DIALOG_2000[0], DIALOG_2000[3] - DIALOG_2000[1]) == (417, 269)


def button_frames(image, rows=range(200, 240)):
    """Each push button's black bottom edge, as (left, right, y), in the button row."""
    frames = []

    def dark(c):
        return sum(c) < 220  # black on 1995/1998, #404040 on 2000

    y = max(y for y in rows if sum(1 for x in range(image.width) if dark(image.getpixel((x, y)))) > 60)
    run = None
    for x in range(image.width + 1):
        edge = x < image.width and dark(image.getpixel((x, y)))
        if edge and run is None:
            run = x
        if not edge and run is not None:
            if x - run > 50:
                frames.append((run, x - 1, y))
            run = None
    return frames


def test_xp_classic_dialog_matches_its_own_vm_geometry(whole_2001, native_2001):
    assert whole_2001.size == native_2001.size


def test_xp_classic_button_and_dropdown_frames_align_with_the_guest(whole_2001, native_2001):
    from reference import rgb565

    rendered = rgb565(whole_2001)
    button_rows = range(207, 233)
    assert button_frames(rendered, button_rows) == button_frames(native_2001, button_rows)

    def combo_frame(image):
        return bounding_box(image, lambda colour: colour == (132, 130, 132), (66, 332), (130, 154))

    assert combo_frame(rendered) == combo_frame(native_2001)


def test_xp_classic_banner_uses_the_guest_blue_and_orange_palette(whole_2001, native_2001):
    from reference import rgb565

    rendered = rgb565(whole_2001)
    for point in ((10, 29), (280, 30), (220, 97)):
        assert close(rendered.getpixel(point), native_2001.getpixel(point), 10), point


@pytest.mark.parametrize("style", ["1995", "1998"])
def test_radio_dialog_with_its_frame_has_the_originals_size(shutdown, qt_app, style):
    dialog = dialog_for(shutdown, qt_app, style)
    size = (dialog.width(), dialog.height())
    dialog.close()
    assert all(abs(a - e) <= 2 for a, e in zip(size, FRAMED_SIZES[style], strict=False)), (size, FRAMED_SIZES[style])


@needs_ui_font
@pytest.mark.parametrize("style", ["1995", "1998", "2000", "2001"])
def test_dialog_title_has_no_icon_and_its_caption_starts_where_the_icon_would(shutdown, qt_app, style):
    """The originals' dialogs show no icon: the caption starts 5px from the dialog's edge (2px into the
    title). Its first stroke is there in Tahoma; MS Sans Serif's "S" keeps a pixel clear on its left."""
    dialog = dialog_for(shutdown, qt_app, style)
    ours = qimage_to_pil(dialog.grab().toImage())
    dialog.close()

    def caption_left(image):
        return min(
            x for x in range(FRAME, 60) for y in range(FRAME, FRAME + TITLE) if min(image.getpixel((x, y))) > 230
        )

    first_stroke = 6 if style in ("1995", "1998") else 5

    assert caption_left(ours) == first_stroke


def test_2000_description_names_the_os_from_the_look(shutdown, qt_app):
    dialog = dialog_for(shutdown, qt_app, "2000", banner="Fedora 44")
    text = dialog.description.text()
    dialog.close()
    assert text == "Ends your session and shuts down Fedora so that you can safely turn off power."


@pytest.mark.parametrize("style", ["1995", "1998"])
def test_radio_dialog_opens_with_the_checked_option_focused(shutdown, qt_app, style):
    """The originals draw the focus rectangle around the chosen option, Shut down."""
    dialog = dialog_for(shutdown, qt_app, style)
    qt_app.processEvents()
    focused = dialog.focusWidget()
    dialog.close()
    assert focused is not None and focused.isChecked() and "Shut down" in focused.text().replace("&", "")


@pytest.mark.parametrize(
    "style,theme,scale,reference_name,optional_action,height_slack",
    [
        ("1995", "win95", 1, "shutdown-96dpi.png", "LOG_OFF", 0),
        ("1995", "win95", 1.25, "shutdown.png", "LOG_OFF", 0),
        ("1998", "win98", 1, "shutdown.png", "STAND_BY", 0),
        ("1998", "win98", 1.25, "shutdown-120dpi.png", "STAND_BY", 1),
    ],
)
def test_radio_dialog_matches_the_vm_when_the_optional_action_is_unavailable(
    shutdown, qt_app, monkeypatch, style, theme, scale, reference_name, optional_action, height_slack
):
    from PIL import Image

    monkeypatch.setattr(shutdown.ShutDownDialog, "devicePixelRatioF", lambda _dialog: scale)
    dialog = shutdown.ShutDownDialog({"style": style}, include_optional_radio=False)
    with Image.open(REFERENCES / f"themes/{theme}/{reference_name}") as reference:
        width, height = (int(n * scale + 0.5) for n in dialog.size().toTuple())
        assert width == reference.width and abs(height - reference.height) <= height_slack
    assert [choice for choice, _ in dialog.choices] == [shutdown.SHUT_DOWN, shutdown.RESTART, shutdown.DOS_MODE]
    assert dialog.radios[0].isChecked()
    expanded = shutdown.ShutDownDialog({"style": style}, include_optional_radio=True)
    assert getattr(shutdown, optional_action) in [choice for choice, _ in expanded.choices]


XP_CHOICES = ["Log off {user}", "Shut down", "Restart", "Stand by", "Hibernate"]
XP_DESCRIPTIONS = {
    "Log off {user}": "Ends your session, leaving the computer running on full power.",
    "Shut down": "Ends your session and shuts down Windows so that you can safely turn off power.",
    "Restart": "Ends your session, shuts down Windows, and starts Windows again.",
    "Stand by": "Maintains your session, keeping the computer running on low power with data still in memory.",
    "Hibernate": "Saves your session to disk so that you can safely turn off power.  "
    "Your session is restored the next time you start Windows.",
}


def test_2001_choice_list_is_the_xp_one(shutdown):
    assert [label for _, label in shutdown.CHOICES["2001"]] == XP_CHOICES


def test_2001_descriptions_are_the_xp_wording_for_each_choice(shutdown, qt_app):
    dialog = dialog_for(shutdown, qt_app, "2001", banner="Windows")
    shown = {}
    for index, (_, label) in enumerate(dialog.choices):
        dialog.combo.setCurrentIndex(index)
        shown[label] = dialog.description.text()
    dialog.close()
    assert shown == XP_DESCRIPTIONS


def test_wrapped_lines_keep_two_spaces_after_a_sentence_and_break_before_the_word_that_overflows(shutdown):
    lines = shutdown.wrapped_lines("turn off power.  Your session is restored", lambda line: len(line) <= 22)
    assert lines == ["turn off power.  Your", "session is restored"]


def test_2001_asks_the_2000_question_in_a_combo_layout(shutdown):
    assert (shutdown.QUESTIONS["2001"], shutdown.LAYOUT["2001"]) == (
        "What do you want the computer to do?",
        "combo",
    )


def test_xp_classic_keyboard_updates_the_selected_action_and_its_help(shutdown, qt_app, monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    dialog = dialog_for(shutdown, qt_app, "2001", banner="Windows")
    help_text = []
    monkeypatch.setattr(shutdown.QMessageBox, "information", lambda _parent, _title, text: help_text.append(text))
    QTest.keyClick(dialog.combo, Qt.Key_Down)
    assert dialog.combo.currentData() == shutdown.RESTART
    dialog.buttons["help"].click()
    assert help_text == [XP_DESCRIPTIONS["Restart"]]
    assert dialog.isVisible() and dialog.choice is None
    dialog.combo.setFocus()
    QTest.keyClick(dialog.combo, Qt.Key_Return)
    assert dialog.result() == dialog.DialogCode.Accepted
    assert dialog.choice == shutdown.RESTART


def test_installed_windows_2000_shutdown_frame(whole_2000):
    from reference import rgb565

    original = screenshot("win2000-pro-shutdown-dialog")
    rendered = rgb565(whole_2000)
    assert rendered.size == original.size
    for band in [(0, 0, 417, 3), (0, 266, 417, 269), (0, 21, 3, 266)]:
        assert rendered.crop(band).tobytes() == original.crop(band).tobytes()


def test_windows_2000_uses_the_vm_dimensions_at_120_dpi(shutdown, qt_app, monkeypatch):
    from PIL import Image

    scale = 1.25
    monkeypatch.setattr(shutdown.ShutDownDialog, "devicePixelRatioF", lambda _dialog: scale)
    dialog = shutdown.ShutDownDialog({"style": "2000", "osName": "Windows 2000"})
    with Image.open(REFERENCES / "themes/win2k/shutdown-120dpi.png") as capture:
        assert tuple(int(length * scale + 0.5) for length in dialog.size().toTuple()) == capture.size


def test_windows_2000_help_explains_the_current_selection_without_running_it(shutdown, qt_app, monkeypatch):
    descriptions = []
    monkeypatch.setattr(shutdown.QMessageBox, "information", lambda _parent, _title, text: descriptions.append(text))
    dialog = dialog_for(shutdown, qt_app, "2000", banner="Windows 2000")
    dialog.combo.setCurrentIndex(dialog.combo.findData(shutdown.RESTART))
    dialog.buttons["help"].click()
    assert descriptions == ["Ends your session, shuts down Windows, and starts Windows again."]
    assert dialog.choice is None and dialog.isVisible()


def test_1998_buttons_at_96_dpi_share_23_frame_rows_and_the_default_ends_on_two_black_rows(shutdown, qt_app):
    dialog = shutdown.ShutDownDialog({"style": "1998"}, include_optional_radio=False)
    dialog.show()
    qt_app.processEvents()
    image = dialog.grab().toImage()
    face = dialog.palette().button().color()
    black = dialog.palette().windowText().color()
    frames = []
    for button in dialog.buttons.values():
        origin = button.mapTo(dialog, button.rect().topLeft())
        x = origin.x() + 8
        painted = [y for y in range(button.height()) if image.pixelColor(x, origin.y() + y) != face]
        frames.append((painted[0], painted[-1]))
    confirm = dialog.buttons["confirm"]
    bottom = confirm.mapTo(dialog, confirm.rect().topLeft()) + shutdown.QPoint(8, 21)
    default_shadow = [image.pixelColor(bottom.x(), bottom.y() + row) == black for row in (0, 1)]
    dialog.close()
    assert (frames, default_shadow) == ([(0, 22)] * 3, [True, True])
