"""The Control Panel page of Windows 98, 2000 and XP Classic: the web view pane, the icons and the status bar."""

import chicago95explorer
import pytest
from conftest import load_script
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtTest import QTest

REPOSITORY = "https://github.com/gedaiu/chicago95-plasma"


@pytest.fixture
def panel(request, qt_app, tmp_path, monkeypatch):
    control_panel = load_script("chicago95-control-panel")
    monkeypatch.setattr(control_panel.chicago95ui, "widget_style", lambda: "classic")
    settings = tmp_path / "setup.conf"
    control_panel.write_settings(settings, {"LOOK": request.param})
    window = control_panel.ControlPanel(settings_path=settings)
    window.started = []
    monkeypatch.setattr(
        window.actions, "start_process", lambda program, arguments: window.started.append((program, arguments))
    )
    window.resize(800, 600)
    window.show()
    qt_app.processEvents()
    yield window
    window.close()


def one_pixel(red, green, blue, alpha):
    image = QImage(1, 1, QImage.Format_ARGB32)
    image.setPixelColor(0, 0, QColor(red, green, blue, alpha))
    return image


@pytest.mark.parametrize(
    ("blend", "value", "alpha", "backdrop", "shown"),
    [
        ("image_list_blend", 0, 0, 255, 255),
        ("image_list_blend", 0, 95, 255, 161),
        ("image_list_blend", 75, 51, 255, 220),
        ("image_list_blend", 47, 255, 255, 48),
        ("page_blend", 0, 0, 255, 255),
        ("page_blend", 75, 51, 255, 219),
        ("page_blend", 47, 255, 255, 47),
    ],
)
def test_an_icon_pixel_blends_as_the_guest_rounds_it(blend, value, alpha, backdrop, shown):
    assert getattr(chicago95explorer, blend)(value, alpha, backdrop) == shown


def test_a_blended_icon_leaves_its_clear_pixels_clear(qt_app):
    clear = chicago95explorer.blended(one_pixel(0, 0, 0, 0), QColor("#FFFFFF"), chicago95explorer.page_blend)

    assert clear.pixelColor(0, 0).alpha() == 0


@pytest.mark.parametrize(
    ("panel", "captions"),
    [
        ("1998", {"Microsoft Home": REPOSITORY, "Technical Support": f"{REPOSITORY}/issues"}),
        ("2000", {"Windows Update": f"{REPOSITORY}/releases", "Windows 2000 Support": f"{REPOSITORY}/issues"}),
        ("2001", {"Windows Update": f"{REPOSITORY}/releases", "Help and Support": f"{REPOSITORY}/issues"}),
    ],
    indirect=["panel"],
)
def test_a_pane_link_opens_the_address_its_tooltip_shows(panel, captions):
    links = {link.text(): link for link in panel.sidebar.links}
    for link in links.values():
        link.click()

    assert {caption: link.toolTip() for caption, link in links.items()} == captions
    assert panel.started == [("xdg-open", [address]) for address in captions.values()]


@pytest.mark.parametrize("panel", ["1998", "2000"], indirect=True)
def test_the_pane_links_move_up_when_a_selected_applet_has_a_short_description(panel, qt_app):
    before = panel.sidebar.links[0].y()
    panel.icon_view.item(6).setSelected(True)
    qt_app.processEvents()

    assert panel.sidebar.links[0].y() < before


@pytest.mark.parametrize("panel", ["2001"], indirect=True)
def test_a_task_group_folds_its_links_away_and_back_when_its_header_is_clicked(panel):
    group = panel.sidebar.groups[1]
    opened = group.height()
    QTest.mouseClick(group, Qt.LeftButton, pos=QPoint(60, 10))
    folded = (group.height(), panel.sidebar.links[0].isVisible())
    QTest.mouseClick(group, Qt.LeftButton, pos=QPoint(60, 10))

    assert folded == (23, False)
    assert (group.height(), panel.sidebar.links[0].isVisible()) == (opened, True)


@pytest.mark.parametrize("panel", ["1998"], indirect=True)
def test_the_98_status_bar_counts_the_selection_beside_the_description(panel):
    assert (panel.status_count.text(), panel.status_message.text()) == ("", "")
    panel.icon_view.item(4).setSelected(True)

    assert (panel.status_count.text(), panel.status_message.text()) == (
        "1 object(s) selected",
        "Changes display settings.",
    )


@pytest.mark.parametrize(
    ("panel", "frames"),
    [
        ("1998", [(0, 240), (242, 338), (582, 218)]),
        ("2000", [(0, 567), (569, 76), (647, 153)]),
    ],
    indirect=["panel"],
)
def test_only_the_guests_stretching_status_pane_grows_with_the_window(panel, frames, qt_app):
    assert [(pane.x(), pane.width()) for pane in panel.status_panes] == frames
    panel.resize(900, 600)
    qt_app.processEvents()

    assert sum(pane.width() for pane in panel.status_panes) == sum(width for _, width in frames) + 100
    assert panel.status_panes[2].width() == frames[2][1]


@pytest.mark.parametrize("panel", ["2000", "2001"], indirect=True)
def test_a_selected_icon_shows_the_whole_name_that_its_caption_shortens(panel):
    name = "Phone and Modem Options"
    (item,) = (
        panel.icon_view.item(row)
        for row in range(panel.icon_view.count())
        if panel.icon_view.item(row).data(Qt.UserRole).name == name
    )
    delegate = panel.icon_view.itemDelegate()
    index = panel.icon_view.indexFromItem(item)

    assert delegate.caption_lines(index, selected=False) == ["Phone and", "Modem ..."]
    assert delegate.caption_lines(index, selected=True) == ["Phone and", "Modem", "Options"]


@pytest.mark.parametrize("panel", ["1998", "2000", "2001"], indirect=True)
def test_a_click_on_an_icon_selects_it(panel):
    view = panel.icon_view
    item = view.item(8)
    QTest.mouseClick(view.viewport(), Qt.LeftButton, pos=view.visualItemRect(item).center())

    assert [selected.text() for selected in view.selectedItems()] == [item.text()]


@pytest.mark.parametrize("panel", ["2001"], indirect=True)
def test_the_views_button_is_disabled_only_while_the_categories_show(panel):
    states = [panel.toolbar_buttons["Views"].isEnabled()]
    for _ in range(2):
        panel.sidebar.view_link.click()
        states.append(panel.toolbar_buttons["Views"].isEnabled())

    assert states == [True, False, True]


@pytest.mark.parametrize("panel", ["2001"], indirect=True)
@pytest.mark.parametrize("part", [QPoint(24, 24), QPoint(60, 24)], ids=["picture", "title"])
def test_a_click_on_a_category_shows_only_its_applets(panel, part, qt_app):
    panel.sidebar.view_link.click()
    qt_app.processEvents()
    QTest.mouseClick(panel.xp_category_view.categories[3], Qt.LeftButton, pos=part)
    view = panel.icon_view

    assert [view.item(row).text() for row in range(view.count()) if not view.item(row).isHidden()] == [
        "Sounds and Audio Devices",
        "Speech",
    ]


@pytest.mark.parametrize("panel", ["2000"], indirect=True)
def test_the_2000_heading_leaves_one_pixel_of_its_a_open_as_gdi_rasterises_it(panel):
    """tests/references/themes/win2k/control-panel.png, row 144: columns 95 to 101 are ###.###."""
    if not chicago95explorer.web_pane_font("2000", 17, bold=True).family().endswith("Tahoma"):
        pytest.skip("requires the imported Windows 2000 Tahoma")
    pane = panel.findChild(chicago95explorer.ExplorerWebPane)
    image = pane.grab().toImage()
    foot = [image.pixelColor(column, pane.spec.heading[1] - 1).lightness() < 128 for column in range(93, 100)]
    assert foot == [True, True, True, False, True, True, True]
