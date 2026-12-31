"""XP's own Start menu panels, task buttons, dialog face, Control Panel bands, task headers and watermark at 100% scale,
against the guest's captures; every other scale keeps the drawings."""

import chicago95explorer
import chicago95lunacontrolpanel as luna_explorer
import chicago95lunadialogs as luna_dialogs
import chicago95lunaexplorer as explorer
import chicago95lunamenu as luna_menu
import chicago95lunaoriginals as originals
import numpy as np
import pytest
from conftest import REPO, load_script
from PIL import Image
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QStyle, QToolButton, QWidget
from reference import qimage_to_pil, rgb565
from test_devmgr import INVENTORY

from .test_luna_original_pictures import levels, painted, reference
from .test_luna_originals import importer
from .test_luna_taskbar import installed, qml_root, render_task  # noqa: F401 - fixtures

ROWS_96 = luna_explorer.LUNA_EXPLORER_ROWS_96


def drawn_menu(painter):
    luna_menu.paint_panels(painter)
    luna_menu.paint_separators(painter)


@pytest.mark.parametrize(
    ("kind", "missing"),
    [("panels", "BLUE_STARTUSERPANEL_BMP.png"), ("task-buttons", "BLUE_TASKBANDBUTTON_BMP.png")]
    + [("task-headers", "shellstyle.dll"), ("watermark", "shellstyle.dll")]
    + [("shut-down-panel", "msgina.dll"), ("welcome", "logonui.exe")],
)
def test_refuses_a_folder_without_the_file_the_art_comes_from(kind, missing, tmp_path):
    with pytest.raises(SystemExit, match=f"holds no {missing}"):
        importer().IMPORTERS[kind](tmp_path, tmp_path)


@pytest.mark.parametrize("frame", [-1, 4])
def test_refuses_a_frame_the_arrow_disc_does_not_have(frame):
    with pytest.raises(IndexError, match="task-arrow-primary has 4 frames"):
        originals.frame("task-arrow-primary", frame)


@pytest.mark.parametrize(
    "box",
    [
        (240, 0, 375, 63),
        (0, 63, 380, 66),
        (0, 66, 10, 436),
        (369, 66, 380, 436),
        (0, 436, 170, 477),
        (12, 155, 184, 157),
        (219, 323, 353, 325),
    ],
    ids=["user pane", "orange line", "programs side", "places side", "log-off pane", "programs line", "places line"],
)
def test_start_menu_panel_is_the_guests_own_at_100_percent(qt_app, box):
    left, top, right, bottom = box
    image = levels(painted(drawn_menu, 380, 477))[top:bottom, left:right]

    assert (image != levels(reference("start-menu.png"))[top:bottom, left:right]).any(axis=2).sum() == 0


@pytest.mark.parametrize("ratio", [1.25, 2])
def test_start_menu_keeps_its_drawn_panels_at_any_other_scale(qt_app, monkeypatch, ratio):
    monkeypatch.setattr(originals, "paint", lambda *_arguments: pytest.fail("an original was painted"))

    painted(drawn_menu, 380, 477, ratio)


def test_active_task_button_is_the_guests_own_outside_its_icon_and_text(qt_app, qml_root, installed, tmp_path):  # noqa: F811
    image = levels(render_task(qt_app, qml_root, installed, tmp_path, text="", pressed=True))
    native = levels(reference("taskbar/populated.png"))[:, 106:266]
    ends = np.r_[0:11, 125:160]

    assert (image[:, ends] != native[:, ends]).any(axis=2).sum() == 0


def test_shut_down_panel_is_the_guests_own_within_a_display_level(qt_app):
    image = levels(rgb565(qimage_to_pil(luna_dialogs.drawn_turn_off_dialog())))
    native = levels(rgb565(reference("shutdown-96dpi.png")))
    rows = np.r_[42:78, 137:165, 190:200]

    assert np.abs(image[rows] - native[rows]).max() <= 25
    assert (np.abs(image[rows] - native[rows]).max(axis=2) > 0).mean() < 0.07


@pytest.mark.parametrize(("command", "frame"), [("switch_user", 0), ("log_off", 3)])
def test_log_off_button_shows_the_guests_picture(qt_app, command, frame):
    dialog = luna_dialogs.LogOffDialog(luna_dialogs.silent_commands("log_off", "switch_user"))
    button = dialog.buttons[command]
    image = levels(qimage_to_pil(luna_dialogs.grab_image(dialog)).crop(button.geometry().getCoords()))
    strip = levels(Image.open(REPO / "luna/lib/images/xp-log-off-buttons.bmp"))
    native = strip[32 * frame : 32 * frame + 32]

    assert (image[2:16, 2:16] == native[2:16, 2:16]).all()


@pytest.mark.parametrize("rows", [(1, 22), (24, 62), (64, 86)], ids=["menu band", "toolbar band", "address band"])
def test_control_panel_band_is_the_guests_own_where_nothing_stands_on_it(qt_app, rows):
    top, bottom = rows
    image = levels(painted(lambda painter: luna_explorer.paint_luna_explorer_bands(painter, 792, ROWS_96), 792, 86))
    native = levels(reference("control-panel.png"))
    columns = slice(0, 4) if top == 64 else slice(600, 745)

    assert (image[top:bottom, columns] != native[top:bottom, columns]).any(axis=2).sum() == 0


def task_pane(folded=False):
    control_panel = load_script("chicago95-control-panel")
    pane = explorer.LunaTaskPane(control_panel.control_panel_asset, lambda _address: None)
    pane.resize(pane.width(), 480)
    if folded:
        pane.groups[1].fold()
    return levels(qimage_to_pil(pane.grab().toImage()))


@pytest.mark.parametrize(
    "box", [(130, 105, 198, 130), (130, 182, 198, 207)], ids=["Control Panel header", "See Also header"]
)
def test_task_header_and_its_arrow_are_the_guests_own(qt_app, luna_look, box):
    left, top, right, bottom = box
    native = levels(reference("control-panel.png"))[top:bottom, left:right]

    assert (task_pane()[top - 86 : bottom - 86, left:right] != native).any(axis=2).sum() == 0


def test_folded_group_turns_its_arrow_down(qt_app, luna_look):
    disc = np.s_[184 - 86 : 207 - 86, 174:195]

    assert (task_pane(folded=True)[disc] != task_pane()[disc]).any()


def test_watermark_is_the_guests_own_beside_the_categories(qt_app, luna_look):
    page = explorer.LunaCategoryPage([], REPO / "data/control-panel/xp-category-watermark.svg")
    page.resize(581, 480)
    image = levels(qimage_to_pil(page.grab().toImage()))
    native = levels(reference("control-panel/category.png"))[86:566, 211:792]
    box = np.s_[370:479, 281:581]

    assert (image[box] != native[box]).any(axis=2).sum() == 0


def test_xp_classic_corner_flag_is_the_guests_own_at_100_percent(qt_app):
    native = levels(reference("../winxp-classic/control-panel.png"))[2:24, 751:790]
    image = levels(painted(lambda painter: luna_explorer.paint_logo_box(painter, QRect(0, 0, 39, 22), 20), 39, 22))

    assert (image != native).any(axis=2).sum() == 0


def test_welcome_picture_is_the_guests_own(qt_app):
    picture = QPixmap(str(REPO / "luna/images/windows-xp-welcome-turn-off.png"))
    native = levels(reference("lock-screen/1024x768.png"))[694:720, 25:51]
    image = levels(painted(lambda painter: painter.drawPixmap(0, 0, picture), 26, 26))

    assert (np.abs(image - native).max(axis=2) > 0).sum() <= 1


@pytest.mark.parametrize(("row", "lit"), [(40, False), (12, True)], ids=["over the links", "over the header"])
def test_arrow_lights_only_while_the_pointer_is_over_the_header(qt_app, luna_look, row, lit):
    pane = explorer.LunaTaskPane(load_script("chicago95-control-panel").control_panel_asset, print)
    pane.show()
    group = pane.groups[1]
    QTest.mouseMove(group, QPoint(60, row))
    qt_app.processEvents()

    assert group.hot is lit


@pytest.mark.parametrize("value", [240, 255])
def test_icon_level_never_passes_white(value):
    assert chicago95explorer.image_list_blend(value, 128, 255) <= 255


def test_start_menu_icons_are_the_guests_own_on_its_own_panels(qt_app, luna_look):
    startmenu = load_script("chicago95-startmenu")
    programs = REPO.parent / "tests/references/themes/winxp/start-menu-programs"
    apps = [
        {"name": path.stem, "icon": str(path), "categories": categories, "path": path.stem}
        for path, categories in (
            (programs / "internet-explorer.png", ["WebBrowser"]),
            (programs / "outlook-express.png", ["Email"]),
        )
    ]
    menu = luna_menu.LunaMenu(apps, [], None, startmenu.luna_icon, None, None, user_name="Alex")
    image = levels(qimage_to_pil(menu.grab().toImage()))
    native = levels(reference("start-menu.png"))
    boxes = [(10, 74, 32), (10, 114, 32)]
    boxes += [(198, row.rect.top() + 3, 24) for row in menu.rows if row.rect.left() == 192]
    boxes += [(row.rect.left(), 444, 24) for row in menu.rows if row.text == "Log Off"]
    differing = {
        box: int((image[top : top + side, left : left + side] != native[top : top + side, left : left + side]).sum())
        for box in boxes
        for left, top, side in [box]
    }

    assert differing == dict.fromkeys(boxes, 0) and len(boxes) == 14


def user_menu(picture=None):
    icon = load_script("chicago95-startmenu").luna_icon
    return luna_menu.LunaMenu([], [], None, icon, None, None, user_name="", user_picture=picture)


def grabbed_menu(menu):
    return levels(qimage_to_pil(menu.grab().toImage()))


def test_user_picture_stands_in_the_guests_own_frame(qt_app, luna_look):
    image, native = grabbed_menu(user_menu()), levels(reference("start-menu.png"))
    differs = (image != native).any(axis=2)[6:62, :63]
    differs[8 - 6 : 56 - 6, 9:57] = False

    assert differs.sum() == 0


def test_all_programs_arrow_is_the_guests_own(qt_app, luna_look):
    arrow = np.s_[407:431, 129:145]

    assert (grabbed_menu(user_menu())[arrow] == levels(reference("start-menu.png"))[arrow]).all()


def test_lit_all_programs_row_shows_the_lit_arrow(qt_app, luna_look):
    row = next(row for row in user_menu().rows if row.text == "All Programs")
    image = levels(painted(lambda painter: luna_menu.paint_row(painter, row, hovered=True), 380, 477))
    hot = np.array(originals.frame("start-more-arrow", 1))
    solid = hot[..., 3] == 255

    assert solid.sum() > 100
    assert (image[407:431, 129:145][solid] == hot[..., :3][solid]).all()


@pytest.mark.parametrize("ratio", [1.25, 2])
def test_user_frame_and_arrow_keep_their_drawings_at_any_other_scale(qt_app, luna_look, monkeypatch, ratio):
    row = next(row for row in user_menu().rows if row.text == "All Programs")
    monkeypatch.setattr(originals, "frame", lambda *_arguments: pytest.fail("an original was painted"))
    picture = QPixmap(48, 48)

    def draw(painter):
        luna_menu.paint_avatar(painter, picture)
        luna_menu.paint_row(painter, row, hovered=False)

    painted(draw, 380, 477, ratio)


def test_device_manager_band_and_its_disabled_arrows_are_the_guests_own(qt_app, luna_look):
    devmgr = load_script("chicago95-devmgr")
    window = devmgr.DeviceManagerWindow(load=lambda: devmgr.snapshot_from(INVENTORY))
    window.resize(632, 417)
    image = levels(qimage_to_pil(window.grab().toImage()))[:46]
    window.close()
    native = levels(reference("device-manager.png"))[:46]

    differs = (image != native).any(axis=2)
    assert {"clear band": differs[:, 200:632].sum(), "disabled arrows": differs[25:46, :49].sum()} == {
        "clear band": 0,
        "disabled arrows": 0,
    }


def explorer_header():
    toolbar = luna_explorer.XpToolbar(luna_explorer.LunaToolbarLook96)
    header = luna_explorer.XpExplorerHeader(
        ROWS_96, luna_explorer.paint_luna_explorer_bands, QWidget(), toolbar, QWidget()
    )
    header.resize(792, 86)
    return header, toolbar


@pytest.mark.parametrize(
    ("name", "enabled", "left", "right"),
    [
        ("Back", False, 8, 32),
        ("Forward", False, 87, 111),
        ("Up", True, 134, 158),
        ("Search", True, 171, 195),
        ("Folders", True, 243, 267),
        ("Views", True, 324, 348),
    ],
)
def test_toolbar_icon_is_the_guests_own_on_its_own_band(qt_app, luna_look, name, enabled, left, right):
    header, toolbar = explorer_header()
    button = toolbar.add_button()
    button.setText(name)
    pictures = chicago95explorer.xp_toolbar_pictures(load_script("chicago95-control-panel").control_panel_asset, name)
    button.show_pictures(pictures)
    button.setEnabled(enabled)
    toolbar.resizeEvent(None)
    native = levels(reference("control-panel.png"))[31:55, left:right]

    assert (levels(qimage_to_pil(header.grab().toImage()))[31:55, left:right] != native).any(axis=2).sum() == 0


TOOLBAR_STATES = {
    # The state's row in the sheet, the button, what is held down, and the pointer's place.
    "up lit": (0, "Up", None, (158, 34)),
    "search lit": (1, "Search", None, (232, 34)),
    "folders lit": (2, "Folders", None, (309, 34)),
    "views lit": (3, "Views", None, (346, 29)),
    "back lit": (4, "Back", None, (62, 34)),
    "forward lit": (5, "Forward", None, (92, 29)),
    "up held": (6, "Up", "button", (158, 34)),
    "search held": (7, "Search", "button", (232, 34)),
    "views held": (8, "Views", "button", (346, 29)),
    "back held": (9, "Back", "button", (62, 34)),
    "forward held": (10, "Forward", "button", (92, 29)),
    "back's arrow held": (11, "Back", "arrow", (78, 34)),
    "forward's arrow held": (12, "Forward", "arrow", (122, 34)),
}
TOOLBAR_LABELS = {"Back": (36, 62), "Search": (197, 235), "Folders": (269, 309)}


class StillButton(luna_explorer.XpToolbarButton):
    """A tool button lit or held by hand."""

    held = None

    def initStyleOption(self, option):
        super().initStyleOption(option)
        option.state |= QStyle.State_MouseOver
        if self.held:
            option.state |= QStyle.State_Sunken
            option.activeSubControls = QStyle.SC_ToolButtonMenu if self.held == "arrow" else QStyle.SC_ToolButton

    def underMouse(self):
        """An open menu takes the pointer away."""
        return self.held is None


def held_toolbar(monkeypatch, name, held):
    monkeypatch.setattr(luna_explorer, "XpToolbarButton", StillButton)
    header, toolbar = explorer_header()
    button = toolbar.add_button()
    button.held = held
    button.setText(name)
    pictures = chicago95explorer.xp_toolbar_pictures(load_script("chicago95-control-panel").control_panel_asset, name)
    button.setIcon(chicago95explorer.xp_toolbar_icon(pictures))
    button.show_pictures(pictures)
    if name in TOOLBAR_LABELS:
        button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
    if name in ("Back", "Forward"):
        button.setPopupMode(QToolButton.MenuButtonPopup)
    if name == "Views":
        button.setPopupMode(QToolButton.InstantPopup)
    toolbar.resizeEvent(None)
    return header, button


def toolbar_state(name):
    row, *_ = TOOLBAR_STATES[name]
    return levels(reference("control-panel/toolbar-states.png"))[38 * row : 38 * (row + 1)]


@pytest.mark.parametrize("state", TOOLBAR_STATES)
def test_lit_or_held_tool_button_is_the_guests_own_outside_its_label_and_the_pointer(
    qt_app, luna_look, monkeypatch, state
):
    _row, name, held, (pointer_left, pointer_top) = TOOLBAR_STATES[state]
    header, _button = held_toolbar(monkeypatch, name, held)
    left, *_seam, right = luna_explorer.LunaToolbarLook96.FACES[name]
    differs = (levels(qimage_to_pil(header.grab().toImage()))[24:62, :380] != toolbar_state(state)).any(axis=2)
    # The first pixels of its shadow stand a row above it.
    differs[pointer_top - 1 :, pointer_left:] = False
    label = slice(*TOOLBAR_LABELS.get(name, (0, 0)))
    differs[8:28, label] = False

    assert differs[:, left:right].sum() == 0


def test_held_search_button_moves_its_label_a_pixel_and_turns_it_white(qt_app, luna_look, monkeypatch):
    shown = {}
    for held in (None, "button"):
        header, _button = held_toolbar(monkeypatch, "Search", held)
        label = levels(qimage_to_pil(header.grab().toImage()))[24:62, 197:236].sum(axis=2)
        shown[held] = np.argwhere(label < 300 if held is None else label > 740).min(axis=0).tolist()

    assert [after - before for before, after in zip(shown[None], shown["button"], strict=True)] == [1, 1]


def test_tool_buttons_keep_their_drawn_faces_at_any_other_scale(qt_app, luna_look, monkeypatch):
    header, _button = held_toolbar(monkeypatch, "Up", None)
    monkeypatch.setattr(originals, "applies", lambda _painter: False)
    monkeypatch.setattr(originals, "paint", lambda *_arguments: pytest.fail("an original was painted"))
    header.grab()


@pytest.mark.parametrize(("state", "tile"), [("hover", 1), ("pressed", 2), ("checked", 5)])
def test_console_button_face_is_the_guests_own_outside_its_icon_and_the_pointer(qt_app, luna_look, state, tile):
    native = levels(reference("device-manager/console-tree-states.png"))[:, 27 * tile + 4 : 27 * tile + 27]
    frame = originals.TOOL_FRAMES[state]
    face = np.array(originals.sized("tool-button", frame, 23, 22))
    differs = (face[..., :3] != native[:22]).any(axis=2) & (face[..., 3] == 255)
    differs[3:19, 3:20] = False
    if state != "checked":
        differs[10:, 7:] = False

    assert differs.sum() == 0


def test_device_manager_paints_the_original_face_under_a_held_button(qt_app, luna_look, monkeypatch):
    devmgr = load_script("chicago95-devmgr")
    window = devmgr.DeviceManagerWindow(load=lambda: devmgr.snapshot_from(INVENTORY))
    window.resize(632, 417)
    bands = window.findChild(devmgr.XPConsoleBands)
    window.grab()
    button = next(b for b in bands.findChildren(QToolButton) if b.isEnabled() and b.width() == 22)
    painted_parts = []
    monkeypatch.setattr(originals, "paint", lambda _painter, rect, *part: painted_parts.append((rect.height(), *part)))
    button.setDown(True)
    window.grab()
    window.close()

    assert (22, "tool-button", originals.TOOL_FRAMES["pressed"]) in painted_parts


def test_go_icon_is_the_guests_own_on_its_own_band(qt_app, luna_look):
    header, _toolbar = explorer_header()
    go = QImage(str(REPO / "data/control-panel/native/winxp-classic/toolbar/go.png"))
    picture = luna_explorer.BandPicture(go)
    picture.setParent(header)
    picture.move(740, 65)
    native = levels(reference("control-panel.png"))[65:85, 740:760]

    assert (levels(qimage_to_pil(header.grab().toImage()))[65:85, 740:760] != native).any(axis=2).sum() == 0


def test_task_pane_picture_is_the_guests_own_over_its_header(qt_app, luna_look):
    native = levels(reference("control-panel.png"))[98:129, 13:45]

    assert (task_pane()[98 - 86 : 129 - 86, 13:45] != native).any(axis=2).sum() == 0
