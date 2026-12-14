"""Our Shut Down dialogs against the originals.

2000 (w2kshutdown.png) is full size, so its client area is compared pixel by pixel outside the banner
artwork, icon and lettering, plus the measured layout. 1995 and 1998 are half-size thumbnails
(win95shutdownsm.png, win98shutsm.png), so for those the client size and option spacing are measured
at half scale and compared within a pixel of the thumbnail.
XP Classic uses its own 96-DPI VM capture in this file and 96- and 120-DPI comparisons in the strict suite.
"""

import pytest
from conftest import needs_ui_font
from reference import (
    LOOK_2000_KDEGLOBALS,
    REFERENCES,
    bounding_box,
    close,
    differing_pixels,
    installed_look,
    qimage_to_pil,
    screenshot,
)

CLIENT_2000 = (115, 91, 524, 337)
DIALOG_2000 = (111, 70, 528, 339)  # the whole dialog: its 3px frame, the 18px title, the client area
BODY_2000 = (CLIENT_2000[0] - DIALOG_2000[0], CLIENT_2000[1] - DIALOG_2000[1])  # the client area in the dialog
FRAME, TITLE = 3, 18
# The dialogs with their frames, measured on the half-size thumbnails' frame edges (x 73.5-246 and
# y 64-175 for 1995, x 78.5-240 and y 49.5-146 for 1998), doubled.
FRAMED_SIZES = {"1995": (346, 224), "1998": (324, 196)}
# Thumbnail crop of the dialog, and the rows (in the crop) where the option buttons are.
# The 2000 banner, in client coordinates: the generated mark (its logo box left out, since the logo is the
# user's; the name's lettering too, which sits over the mark's blue glow), and where each line of
# lettering is searched for.
BANNER_MARK = (36, 4, 160, 68)
BANNER_LOGO = (48, 12, 96, 52)
BANNER_LETTERING = (100, 0, 409, 46)
MARK_BLOCK, MARK_TOLERANCE = 4, 45
BANNER_LINES = {
    "company": (98, 4, 175, 15),
    "name": (98, 18, 345, 46),
    "edition": (150, 46, 345, 70),
    "corner": (332, 2, 409, 22),
}
LETTERING_SLACK = 2
THUMBNAILS = {
    "1995": ("win95shutdownsm", (74, 60, 246, 180), (36, 78)),
    "1998": ("win98shutsm", (80, 46, 240, 152), (36, 74)),
}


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


def client_area(whole):
    return whole.crop((*BODY_2000, BODY_2000[0] + 409, BODY_2000[1] + 246))


@pytest.fixture(scope="module")
def ours_2000(whole_2000):
    return client_area(whole_2000)


@pytest.fixture(scope="module")
def native_2001():
    from PIL import Image

    with Image.open(REFERENCES / "themes/winxp-classic/shutdown-96dpi.png") as capture:
        return capture.convert("RGB")


@pytest.fixture(scope="module")
def reference_2000():
    return screenshot("w2kshutdown").crop(CLIENT_2000)


def test_2000_dialog_is_417_by_269_with_its_frame_and_title_like_the_original(whole_2000):
    assert whole_2000.size == (DIALOG_2000[2] - DIALOG_2000[0], DIALOG_2000[3] - DIALOG_2000[1]) == (417, 269)


def test_2000_frame_and_close_button_match_the_original_pixel_for_pixel(whole_2000):
    original = screenshot("w2kshutdown").crop(DIALOG_2000)
    w, h = original.size
    ring = [(x, y) for x in range(w) for y in range(h) if min(x, y, w - 1 - x, h - 1 - y) < FRAME]
    close_button = [(x, y) for x in range(w - FRAME - 2 - 16, w - FRAME - 2) for y in range(FRAME + 2, FRAME + 2 + 14)]
    assert [
        point for point in ring + close_button if not close(whole_2000.getpixel(point), original.getpixel(point))
    ] == []


def test_2000_title_shades_like_the_original_and_holds_its_end_colour_behind_the_button(whole_2000):
    """Column averages below the caption's lettering (rows 17 to 20), every 12px across the title."""
    original = screenshot("w2kshutdown").crop(DIALOG_2000)

    def column(image, x):
        pixels = [image.getpixel((x, y)) for y in range(FRAME + 14, FRAME + TITLE)]
        return tuple(sum(pixel[channel] for pixel in pixels) / len(pixels) for channel in range(3))

    xs = range(FRAME, original.width - FRAME, 12)
    assert all(close(column(whole_2000, x), column(original, x), 12) for x in xs), [
        (x, column(whole_2000, x), column(original, x)) for x in xs
    ]


def test_2000_strip_glows_like_the_original(reference_2000, ours_2000):
    xs = range(5, 400, 40)
    expected = [reference_2000.getpixel((x, 75)) for x in xs]
    actual = [ours_2000.getpixel((x, 75)) for x in xs]
    assert all(close(a, e, 40) for a, e in zip(actual, expected, strict=False)), list(
        zip(xs, actual, expected, strict=False)
    )


def block_average(image, x, y):
    pixels = [image.getpixel((x + dx, y + dy)) for dx in range(MARK_BLOCK) for dy in range(MARK_BLOCK)]
    return tuple(sum(pixel[channel] for pixel in pixels) / len(pixels) for channel in range(3))


def overlaps(box, x, y):
    return box[0] - MARK_BLOCK < x < box[2] and box[1] - MARK_BLOCK < y < box[3]


def test_2000_banner_mark_matches_the_original_within_45_levels_per_4px_block(reference_2000, ours_2000):
    blocks = [
        (x, y)
        for y in range(BANNER_MARK[1], BANNER_MARK[3], MARK_BLOCK)
        for x in range(BANNER_MARK[0], BANNER_MARK[2], MARK_BLOCK)
        if not overlaps(BANNER_LOGO, x, y) and not overlaps(BANNER_LETTERING, x, y)
    ]
    differing = [
        (x, y)
        for x, y in blocks
        if max(
            abs(a - b)
            for a, b in zip(block_average(reference_2000, x, y), block_average(ours_2000, x, y), strict=False)
        )
        > MARK_TOLERANCE
    ]
    assert differing == []


@pytest.mark.parametrize("line", BANNER_LINES.values(), ids=BANNER_LINES.keys())
def test_2000_banner_lettering_covers_the_original_lines_within_2_pixels(reference_2000, ours_2000, line):
    def ink(image):
        return bounding_box(image, lambda c: sum(c) < 250, (line[0], line[2]), (line[1], line[3]))

    expected, actual = ink(reference_2000), ink(ours_2000)
    assert all(abs(a - e) <= LETTERING_SLACK for a, e in zip(actual, expected, strict=False)), (actual, expected)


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


def test_2000_buttons_sit_where_the_original_puts_them(reference_2000, ours_2000):
    assert button_frames(ours_2000) == button_frames(reference_2000)


def test_2000_dropdown_frame_matches(reference_2000, ours_2000):
    assert dropdown_frame(ours_2000) == dropdown_frame(reference_2000)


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


def dropdown_frame(image):
    return bounding_box(
        image, lambda c: close(c, (132, 132, 132), 16) or close(c, (128, 128, 128), 16), (60, 340), (105, 135)
    )


def test_xp_classic_banner_uses_the_guest_blue_and_orange_palette(whole_2001, native_2001):
    from reference import rgb565

    rendered = rgb565(whole_2001)
    for point in ((10, 29), (280, 30), (220, 97)):
        assert close(rendered.getpixel(point), native_2001.getpixel(point), 10), point


UNCOMPARED_2000 = [
    (0, 1, 409, 72),  # banner artwork and name
    (0, 72, 409, 78),  # strip: dithered in the 256-colour original; its colours have their own test
    (15, 82, 60, 125),  # icon
    (60, 86, 400, 106),  # question
    (314, 124, 334, 152),  # the original screenshot's mouse pointer
    (67, 112, 330, 131),  # dropdown contents and focus highlight
    (60, 133, 409, 175),  # description (same words with OS name "Windows"; letter shapes differ)
    (163, 211, 409, 234),
]  # button captions sit inside the compared button frames


@needs_ui_font
def test_2000_everything_but_artwork_and_lettering_matches(reference_2000, ours_2000, tmp_path):
    count = differing_pixels(reference_2000, ours_2000, UNCOMPARED_2000, tmp_path / "shutdown-2000-diff.png", 0.15)
    assert count == 0, f"{count} pixels differ; see {tmp_path}"


def thumbnail_dialog(style):
    """The dialog cut from its half-size thumbnail at its frame: the face found in the thumbnail, and
    around it the frame (3px, a pixel and a half there) and the title (18px, 9)."""
    name, box, _options = THUMBNAILS[style]
    inside = screenshot(name).crop(box)

    def face(c):
        return all(abs(v - 192) < 14 for v in c)

    rows = [
        y
        for y in range(inside.height)
        if sum(face(inside.getpixel((x, y))) for x in range(inside.width)) > inside.width * 0.6
    ]
    cols = [
        x
        for x in range(inside.width)
        if sum(face(inside.getpixel((x, y))) for y in range(inside.height)) > inside.height * 0.5
    ]
    return screenshot(name).crop(
        (box[0] + cols[0] - 2, box[1] + rows[0] - 13, box[0] + cols[-1] + 3, box[1] + rows[-1] + 3)
    )


def text_rows(image):
    """The first row of each line of lettering and of the buttons in a half-size dialog, below the title
    and right of the icon: the question, the four options, then the buttons."""
    dark = [
        sum(1 for x in range(36, image.width - 8) if sum(image.getpixel((x, y))) < 330) for y in range(image.height)
    ]
    return [y for y in range(14, image.height - 3) if dark[y] >= 2 and dark[y - 1] < 2]


def thumbnail_layout(name, box, option_rows):
    image = screenshot(name).crop(box)
    w, h = image.size

    def face(c):
        return all(abs(v - 192) < 14 for v in c)

    rows = [y for y in range(h) if sum(1 for x in range(w) if face(image.getpixel((x, y)))) > w * 0.6]
    cols = [x for x in range(w) if sum(1 for y in range(h) if face(image.getpixel((x, y)))) > h * 0.5]
    radio_rows = [y for y in range(*option_rows) if any(sum(image.getpixel((x, y))) > 700 for x in range(20, 32))]
    groups = [y for i, y in enumerate(radio_rows) if i == 0 or y - radio_rows[i - 1] > 2]
    return dict(width=(cols[-1] - cols[0] + 1) * 2, height=(rows[-1] - rows[0] + 1) * 2, options=groups)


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
    title), as on 2000's full-size original. Its first stroke is there in Tahoma; MS Sans Serif's "S"
    keeps a pixel clear on its left."""
    original = screenshot("w2kshutdown").crop(DIALOG_2000)
    dialog = dialog_for(shutdown, qt_app, style)
    ours = qimage_to_pil(dialog.grab().toImage())
    dialog.close()

    def caption_left(image):
        return min(
            x for x in range(FRAME, 60) for y in range(FRAME, FRAME + TITLE) if min(image.getpixel((x, y))) > 230
        )

    first_stroke = 6 if style in ("1995", "1998") else 5

    assert (caption_left(original), caption_left(ours)) == (5, first_stroke)


@pytest.mark.parametrize("style", ["1995", "1998"])
def test_radio_dialog_lists_four_options_spaced_like_the_original(shutdown, qt_app, style):
    expected = thumbnail_layout(*THUMBNAILS[style])["options"]
    expected_pitch = (expected[-1] - expected[0]) * 2 / (len(expected) - 1)
    dialog = dialog_for(shutdown, qt_app, style)
    tops = [radio.mapTo(dialog, radio.rect().topLeft()).y() for radio in dialog.radios]
    pitch = (tops[-1] - tops[0]) / (len(tops) - 1)
    dialog.close()
    assert (len(tops), len(expected)) == (4, 4) and abs(pitch - expected_pitch) <= 2, (pitch, expected_pitch)


@needs_ui_font
@pytest.mark.parametrize("style", ["1995", "1998"])
def test_radio_dialog_rows_sit_where_the_originals_do(shutdown, qt_app, style):
    """The question, the four options and the buttons, each on the original's row within one row of the
    half-size thumbnail: ours halved the way a thumbnail is made, each pixel the average of four."""
    from PIL import Image

    dialog = dialog_for(shutdown, qt_app, style)
    ours = qimage_to_pil(dialog.grab().toImage())
    dialog.close()
    halved = ours.resize((ours.width // 2, ours.height // 2), Image.BOX)
    expected, actual = text_rows(thumbnail_dialog(style))[:6], text_rows(halved)[:6]
    assert len(actual) == 6 and all(abs(a - e) <= 1 for a, e in zip(actual, expected, strict=False)), (actual, expected)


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
