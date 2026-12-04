"""The tray frame (plasmoids/org.chicago95.trayframe) over Plasma's system tray: what it takes away from Plasma's own
drawing. The pressed chevron opens Plasma's hidden-icons popup, and Plasma then lights the whole tray up with the
Plasma style's active tab behind the icons; the originals show nothing of the kind, and on Luna the tab's pale page
cut the blue tray box short."""

from conftest import REPO

TRAY_FRAME = REPO / "plasmoids/org.chicago95.trayframe/contents/ui/main.qml"


def test_the_tray_frame_hides_plasmas_tab_highlight_behind_the_tray_when_the_chevron_is_pressed():
    text = TRAY_FRAME.read_text()
    assert ('find(trayItem, 0, "CurrentItemHighLight")' in text, "highlight.visible = false" in text) == (True, True)


def test_aero_tray_shading_tracks_the_visible_chevron_on_its_own_panel(qt_app):
    from PySide6.QtCore import QCoreApplication, QEvent, QUrl
    from PySide6.QtQml import QQmlComponent
    from PySide6.QtQuick import QQuickItem, QQuickView

    applets = REPO / "aero/plasmoids"
    orb = applets / "org.chicago95.start/contents/ui/aero/StartButton.qml"
    arrow = applets / "org.chicago95.trayframe/contents/ui/aero/TrayChevron.qml"
    first = QQuickView()
    second = QQuickView(first.engine(), None)
    for panel in (first, second):
        panel.setSource(QUrl.fromLocalFile(str(orb)))
        assert panel.status() == QQuickView.Ready, [error.toString() for error in panel.errors()]

    def shade_widths():
        return tuple(panel.rootObject().property("hiddenIconsButtonWidth") for panel in (first, second))

    assert shade_widths() == (0, 0)
    tray = QQuickItem(first.contentItem())
    component = QQmlComponent(first.engine(), QUrl.fromLocalFile(str(arrow)))
    chevron = component.create()
    chevron.setParentItem(tray)
    assert shade_widths() == (21, 0)
    tray.setVisible(False)
    assert shade_widths() == (0, 0)
    chevron.setWidth(24)
    tray.setParentItem(second.contentItem())
    tray.setVisible(True)
    assert shade_widths() == (0, 24)
    chevron.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    assert shade_widths() == (0, 0)
