import os
import signal
import subprocess
import sys
import textwrap
import time

import pytest
from conftest import REPO

IDLE_APP = textwrap.dedent("""
    import sys
    sys.path.insert(0, {lib!r})
    import chicago95ui
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication
    app = QApplication([])
    {setup}
    QTimer.singleShot(0, lambda: print("ready", flush=True))
    sys.exit(app.exec())
""")


def run_idle_app_and_send_sigterm(setup):
    script = IDLE_APP.format(lib=str(REPO / "lib"), setup=setup)
    child = subprocess.Popen([sys.executable, "-c", script], stdout=subprocess.PIPE, text=True)
    child.stdout.readline()
    time.sleep(0.5)
    child.send_signal(signal.SIGTERM)
    try:
        return child.wait(timeout=3)
    except subprocess.TimeoutExpired:
        child.kill()
        child.wait()
        return "still running 3 s after SIGTERM"


def test_idle_app_exits_with_code_0_on_sigterm_when_quit_on_signals_is_installed():
    assert run_idle_app_and_send_sigterm("wakeup = chicago95ui.quit_on_signals(app)") == 0


def test_idle_app_ignores_sigterm_with_a_handler_but_no_wakeup_slot():
    setup = "import signal; signal.signal(signal.SIGTERM, lambda *_: app.quit()); idle = QTimer(); idle.start(250)"

    assert run_idle_app_and_send_sigterm(setup) == "still running 3 s after SIGTERM"


@pytest.mark.parametrize(
    ("look", "family", "scale"),
    [
        ("1995", "Chicago95 Windows 95", 1),
        ("1998", "Chicago95 Windows 98", 1),
        ("1995", "Chicago95 Windows 95 120 DPI", 1.25),
        ("1998", "Chicago95 Windows 98 120 DPI", 1.25),
        ("2000", "Chicago95 Windows 2000 Tahoma", 1),
        ("2001", "Tahoma", 1),
    ],
)
def test_classic_dialog_popups_and_start_menu_use_the_look_font(qt_app, tmp_path, look, family, scale):
    from PySide6.QtGui import QFontDatabase

    if not QFontDatabase.hasFamily(family):
        pytest.skip(f"Import {family} from the VM")
    (tmp_path / "chicago95rc").write_text(f"[StartMenu]\nstyle={look}\n[Look]\nwidgetStyle=classic\n")
    # Both entry points set an application-wide style. Use a fresh Qt process at the requested scale.
    script = """
import os, runpy, sys
from pathlib import Path
import chicago95ui
from PySide6.QtGui import QFontDatabase, QFontInfo
from PySide6.QtWidgets import QLabel, QMenu
app = chicago95ui.make_app("Control Panel")
for widget in (QLabel("System Properties"), QMenu("File")):
    assert QFontInfo(widget.font()).family() == sys.argv[1]
if sys.argv[2] in ("1995", "1998"):
    panel = runpy.run_path("bin/chicago95-control-panel")
    settings = Path(os.environ["XDG_CONFIG_HOME"]) / "look.conf"
    panel["write_settings"](settings, dict(panel["LOOK_PRESETS"][sys.argv[2]], LOOK=sys.argv[2]))
    window = panel["ControlPanel"](settings_path=settings)
    menus = window.findChildren(QMenu)
    assert menus and all(QFontInfo(menu.font()).family() == sys.argv[1] for menu in menus)
start_menu = runpy.run_path("bin/chicago95-startmenu")
start_menu["apply_classic_menu_look"](app)
assert QFontInfo(QMenu("Programs").font()).family() == sys.argv[1]
if sys.argv[2] == "2001":
    families = ("Chicago95 Windows XP MS Sans Serif", "Chicago95 Windows 98", "Chicago95 Windows 95")
    root_family = next((family for family in families if QFontDatabase.hasFamily(family)), "Tahoma")
    root = start_menu["RetroMenu"](banner=True)
    assert QFontInfo(root.font()).family() == root_family
    submenu = start_menu["RetroMenu"]("Programs", root)
    assert QFontInfo(submenu.font()).family() == "Tahoma"
"""
    env = {
        **os.environ,
        "XDG_CONFIG_HOME": str(tmp_path),
        "QT_SCALE_FACTOR": str(scale),
        "PYTHONPATH": str(REPO / "lib"),
    }
    subprocess.run([sys.executable, "-c", script, family, look], cwd=REPO, check=True, env=env)


@pytest.mark.parametrize("scale, sharp", [(1.0, True), (2.0, True), (1.5, False), (1.25, False)])
def test_ui_font_is_drawn_unsmoothed_only_at_whole_scales(qt_app, monkeypatch, scale, sharp):
    """The pixel font's 11px grid lands on whole screen pixels at 1x and 2x only; at 1.5x it is left to
    fontconfig's smoothing (config/fontconfig/60-chicago95-pixel-font.conf)."""
    import chicago95ui
    from PySide6.QtGui import QFont

    monkeypatch.setattr(chicago95ui, "win9x_ui_font", lambda *_: None)
    monkeypatch.setattr(chicago95ui, "detect_scale", lambda: str(scale))
    chicago95ui.screen_scale.cache_clear()
    font = chicago95ui.ui_font()
    assert (font.pixelSize(), bool(font.styleStrategy() & QFont.NoAntialias)) == (11, sharp)


def test_screen_scale_is_the_compositors_not_qts_rounded_one(qt_app, monkeypatch):
    """Qt rounds a 1.5x Wayland screen up to 2: the font would be drawn unsmoothed off its grid."""
    import chicago95ui

    monkeypatch.setattr(chicago95ui, "detect_scale", lambda: "1.5")
    chicago95ui.screen_scale.cache_clear()
    assert chicago95ui.screen_scale() == 1.5


def test_ui_font_asks_for_smoothing_explicitly_off_whole_scales(qt_app, monkeypatch):
    """A font that leaves the choice open inherits the application font's, made at another scale."""
    import chicago95ui
    from PySide6.QtGui import QFont

    monkeypatch.setattr(chicago95ui, "win9x_ui_font", lambda *_: None)
    monkeypatch.setattr(chicago95ui, "detect_scale", lambda: "1.5")
    chicago95ui.screen_scale.cache_clear()
    assert bool(chicago95ui.ui_font().styleStrategy() & QFont.PreferAntialias)


def test_classic_dialog_paints_an_inactive_title_while_another_window_is_active(qt_app):
    """Only the active window's title is in the active colours (COLOR_ACTIVECAPTION); every other window's
    is in the inactive ones, and repaints when activation changes."""
    import chicago95ui
    from PySide6.QtWidgets import QWidget
    from reference import qimage_to_pil

    dialog = chicago95ui.ClassicDialog("Title", "1995", (200, 80))
    other = QWidget()
    scheme = chicago95ui.read_scheme()

    def title_colour():
        return qimage_to_pil(dialog.grab().toImage()).getpixel((150, 10))

    dialog.show()
    dialog.activateWindow()
    qt_app.processEvents()
    active = title_colour()
    other.show()
    other.activateWindow()
    qt_app.processEvents()
    inactive = title_colour()
    dialog.close()
    other.close()

    def as_rgb(colour):
        return (colour.red(), colour.green(), colour.blue())

    assert (active, inactive) == (as_rgb(scheme["title_active"]), as_rgb(scheme["title_inactive"]))


def test_stock_label_keeps_native_advances_across_a_long_line(qt_app, tmp_path):
    import json

    from PIL import Image, ImageChops
    from PySide6.QtGui import QFontDatabase

    if not QFontDatabase.hasFamily("Chicago95 Windows 98 120 DPI"):
        pytest.skip("Import the 120-DPI stock font from the Windows 98 VM")
    script = """
import sys
import chicago95ui
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QLabel
app = QApplication([])
app.setStyle(chicago95ui.ClassicStyle("windows"))
label = QLabel(" ".join(["Sample"] * 10))
label.resize(400, 22)
label.setFont(chicago95ui.win9x_ui_font("1998", 1.25))
palette = label.palette()
palette.setColor(QPalette.Window, QColor("#c0c0c0"))
palette.setColor(QPalette.WindowText, Qt.black)
label.setPalette(palette)
label.setAutoFillBackground(True)
assert label.grab().save(sys.argv[1])
"""
    output = tmp_path / "label.png"
    env = {
        **os.environ,
        "PYTHONPATH": str(REPO / "lib"),
        "XDG_CONFIG_HOME": str(tmp_path),
        "QT_QPA_PLATFORM": "offscreen",
        "QT_SCALE_FACTOR": "1.25",
    }
    subprocess.run([sys.executable, "-c", script, str(output)], env=env, check=True)
    native = REPO.parent / "tests/references/themes/win98/widget-gallery"
    geometry = json.loads((native / "geometry.json").read_text())
    x, y, _, h = geometry["controls"]["label/rest"]
    x += geometry["client"][0]
    y += geometry["client"][1]
    # The 120-DPI stock strike advances 47 pixels for Sample and three for a space.
    with Image.open(native / "active.png") as original:
        word = original.convert("RGB").crop((x, y, x + 50, y + h))
    expected = Image.new("RGB", (500, h))
    for x in range(0, 500, word.width):
        expected.paste(word, (x, 0))
    with Image.open(output) as actual:
        assert actual.size == expected.size
        assert ImageChops.difference(actual.convert("RGB"), expected).getbbox() is None


RESTYLE_WHILE_COLLECTING = textwrap.dedent("""
    import gc
    import sys
    sys.path.insert(0, {lib!r})
    import chicago95ui
    from PySide6.QtWidgets import QApplication, QWidget
    app = QApplication([])
    chicago95ui.apply_style(app)
    windows = [QWidget() for _ in range(20)]
    for window in windows:
        window.show()
    app.processEvents()
    app.setStyle("Fusion")
    polish = chicago95ui.ClassicStyle.polish
    def collecting_polish(self, target):
        gc.collect()
        return polish(self, target)
    chicago95ui.ClassicStyle.polish = collecting_polish
    gc.disable()
    for _ in range(400):
        unreachable = QWidget()
        unreachable.itself = unreachable
    del unreachable
    chicago95ui.apply_style(app)
    print("restyled")
""")


def test_applying_the_style_survives_a_collection_of_400_unreachable_widgets_while_qt_polishes():
    script = RESTYLE_WHILE_COLLECTING.format(lib=str(REPO / "lib"))
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        env=os.environ | {"QT_QPA_PLATFORM": "offscreen"},
        timeout=60,
        check=False,
    )
    assert (result.returncode, result.stdout) == (0, "restyled\n")


def test_an_xp_field_at_120_dpi_links_the_tahoma_strike_after_its_own_family(qt_app):
    import chicago95ui
    from PySide6.QtGui import QFont
    from PySide6.QtWidgets import QLineEdit

    style = chicago95ui.ClassicStyle("windows")
    style.look, style.caption_dpi = "2001", "120"
    field = QLineEdit()
    field.setFont(QFont("Chicago95 Windows 98 120 DPI"))
    style.polish(field)
    assert field.font().families() == ["Chicago95 Windows 98 120 DPI", "Chicago95 Windows XP Tahoma 120 DPI"]


@pytest.mark.parametrize("look", ["1995", "1998", "2000", "2001"])
def test_a_classic_text_area_keeps_one_pixel_of_document_margin_instead_of_qt_four(qt_app, look):
    import chicago95ui
    from PySide6.QtWidgets import QPlainTextEdit

    style = chicago95ui.ClassicStyle("windows")
    style.look = look
    area = QPlainTextEdit()
    style.polish(area)
    assert area.document().documentMargin() == 1


@pytest.mark.parametrize(("look", "dpi"), [("2001", "96"), ("2000", "120"), ("1998", "120")])
def test_a_field_outside_xp_at_120_dpi_keeps_its_own_family(qt_app, look, dpi):
    import chicago95ui
    from PySide6.QtGui import QFont
    from PySide6.QtWidgets import QLineEdit

    style = chicago95ui.ClassicStyle("windows")
    style.look, style.caption_dpi = look, dpi
    field = QLineEdit()
    field.setFont(QFont("Chicago95 Windows 98 120 DPI"))
    style.polish(field)
    assert field.font().families() == ["Chicago95 Windows 98 120 DPI"]


@pytest.mark.parametrize(("scale", "device_rows"), [(1.25, 0.5), (1, 0)])
def test_a_classic_line_edit_panel_leaves_half_a_device_row_on_its_painter_only_at_120_dpi(qt_app, scale, device_rows):
    import chicago95ui
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtWidgets import QLineEdit, QStyle, QStyleOptionFrame

    style = chicago95ui.ClassicStyle("windows")
    style.look, style.caption_dpi = "1998", "120"
    option = QStyleOptionFrame()
    option.rect, option.lineWidth, option.state = QRect(0, 0, 40, 24), 1, QStyle.State_Enabled
    image = QImage(50, 30, QImage.Format_RGB32)
    image.setDevicePixelRatio(scale)
    painter = QPainter(image)
    style.drawPrimitive(QStyle.PE_PanelLineEdit, option, painter, QLineEdit())
    shift = painter.deviceTransform()
    painter.end()
    assert (shift.dx(), shift.dy()) == (0, device_rows)


def test_the_frameless_line_edit_of_a_spin_box_keeps_its_painter_where_it_was(qt_app):
    import chicago95ui
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtWidgets import QLineEdit, QSpinBox

    image = QImage(50, 30, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    painter = QPainter(image)
    spin_box = QSpinBox()
    chicago95ui.lower_line_edit_text(painter, spin_box.findChild(QLineEdit))
    shift = painter.deviceTransform()
    painter.end()
    assert (shift.dx(), shift.dy()) == (0, 0)


def test_a_classic_list_at_120_dpi_starts_its_text_one_pixel_before_the_96_dpi_text(qt_app):
    import chicago95ui
    from PySide6.QtCore import QRect
    from PySide6.QtWidgets import QListWidget, QStyle, QStyleOptionViewItem

    style = chicago95ui.ClassicStyle("windows")
    style.look = "1998"
    option = QStyleOptionViewItem()
    option.rect, option.text, option.features = QRect(0, 0, 120, 13), "Selected", QStyleOptionViewItem.HasDisplay
    lefts = {}
    for dpi in ("96", "120"):
        style.caption_dpi = dpi
        lefts[dpi] = style.subElementRect(QStyle.SE_ItemViewItemText, option, QListWidget()).left()
    assert lefts["120"] - lefts["96"] == -1


def test_a_classic_list_row_at_120_dpi_is_filled_from_the_device_row_half_a_row_above_its_logical_top(qt_app):
    import chicago95ui
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QColor, QImage, QPainter, QPalette
    from PySide6.QtWidgets import QListWidget, QStyle, QStyleOptionViewItem

    style = chicago95ui.ClassicStyle("windows")
    style.look, style.caption_dpi = "1998", "120"
    option = QStyleOptionViewItem()
    option.rect = QRect(0, 2, 16, 13)
    option.state = QStyle.State_Enabled | QStyle.State_Selected | QStyle.State_Active
    option.showDecorationSelected = True
    option.palette.setColor(QPalette.Highlight, QColor("#000080"))
    image = QImage(20, 25, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    image.fill(QColor("#ffffff"))
    painter = QPainter(image)
    style.drawPrimitive(QStyle.PE_PanelItemViewItem, option, painter, QListWidget())
    painter.end()
    assert [image.pixelColor(5, row).name() for row in (1, 2, 17, 18)] == ["#ffffff", "#000080", "#000080", "#ffffff"]


@pytest.mark.parametrize(("margin", "selected_colour"), [(0, "Highlight"), (4, "Base")])
def test_classic_list_selection_reaches_device_row_two_only_with_zero_viewport_margin(qt_app, margin, selected_colour):
    import chicago95ui
    from PySide6.QtGui import QImage, QPalette
    from PySide6.QtWidgets import QListWidget

    style = chicago95ui.ClassicStyle("windows")
    style.look, style.caption_dpi = "1998", "120"
    view = QListWidget()
    view.setStyle(style)
    view.setPalette(chicago95ui.retro_palette())
    view.setViewportMargins(0, margin, 0, 0)
    view.resize(128, 30)
    view.addItem("Selected")
    view.setCurrentRow(0)
    image = QImage(160, 38, QImage.Format_RGB32)
    image.setDevicePixelRatio(1.25)
    view.render(image)
    assert image.pixelColor(90, 2) == view.palette().color(QPalette.ColorRole[selected_colour])
    view.clearSelection()
    view.render(image)
    assert image.pixelColor(90, 2) == view.palette().color(QPalette.Base)


def test_disabled_spin_at_a_quarter_pixel_origin_places_42_on_the_same_columns_as_an_integral_origin(
    qt_app, monkeypatch
):
    import chicago95ui
    from PySide6.QtGui import QImage
    from PySide6.QtWidgets import QLineEdit, QSpinBox, QWidget

    monkeypatch.setattr(chicago95ui, "window_scale", lambda widget=None: 1.25)
    style = chicago95ui.ClassicStyle("windows")
    style.look, style.caption_dpi = "1998", "120"
    window = QWidget()
    window.resize(80, 24)
    window.setPalette(chicago95ui.retro_palette())
    spin = QSpinBox(window)
    spin.setStyle(style)
    spin.findChild(QLineEdit).setStyle(style)
    spin.setFont(chicago95ui.win9x_ui_font("1998", 1.25))
    spin.resize(75, 24)
    spin.setValue(42)
    spin.setEnabled(False)
    digits = []
    for left in (0, 1):
        spin.move(left, 0)
        image = QImage(100, 30, QImage.Format_RGB32)
        image.setDevicePixelRatio(1.25)
        window.render(image)
        digits.append(image.copy(left + 3, 3, 18, 19))
    assert digits[0] == digits[1]
