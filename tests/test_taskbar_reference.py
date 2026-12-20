"""Our taskbar's pieces at the originals' sizes: the Plasma style's colours, the Start button's width, the clock's
lettering, and the panel's band against each guest's.

The positions (BUTTONS, TRAYS) are where the desktops of tests/plasma_session.py put their task buttons and trays.
"""

import configparser
import shutil
import subprocess
import sys

import pytest
from aurorae_model import LOOKS
from conftest import REPO, needs_ui_font
from framesvg import render_frame
from reference import bounding_box, qimage_to_pil, screenshot

HEIGHT = 28
BEVELS = {"1995": "1995", "1998": "1995", "2000": "2000", "2001": "2000"}
HELD_START_BUTTON = {"2001"}
# look: (Start button's left, right), [(task button left, right, pressed)], inclusive.
BUTTONS = {
    "1995": ((2, 55), [(60, 154, False), (158, 252, False), (256, 350, True), (354, 448, False)]),
    "1998": ((2, 55), [(176, 335, False), (339, 498, True)]),
    "2000": ((2, 56), [(155, 314, True), (318, 477, False)]),
    "2001": ((2, 52), [(58, 217, False), (221, 380, False), (384, 543, False)]),
}
BUTTON_TOP, BUTTON_HEIGHT = 4, 22  # in the taskbar
LOGO_AND_WIDTH_LOOKS = ["1995", "1998", "2000"]


@pytest.fixture(scope="module")
def styles(tmp_path_factory):
    """Our Plasma style per look, written by the generator with the look's bevel colours."""
    built = {}
    for look, colours in LOOKS.items():
        out = tmp_path_factory.mktemp(f"plasma-style-{look}")
        shutil.copy(REPO / "plasma-style/theme/colors", out / "colors")  # as installed: the generator rewrites it
        arguments = [f"--{key}={colours[key]}" for key in ("face", "light", "shadow", "dark")]
        subprocess.run(
            [sys.executable, str(REPO / "plasma-style/make_chicago95_plasmastyle.py"), "--out", str(out), *arguments],
            check=True,
            capture_output=True,
        )
        built[look] = out
    return built


PLASMOIDS = REPO / "plasmoids"
STRIP = (
    """import QtQuick
import "%s"
Rectangle {
    width: 800; height: %d
    %s { objectName: "item"; x: %d; y: 2; width: implicitWidth; height: parent.height - 4 }"""
    """   // Plasma's applet rows: 2 to 25
}
"""
)


def render_on_strip(qt_app, folder, plasmoid, component, x, face, properties, width=None):
    """A plasmoid's QML component on a taskbar-high strip of the face colour, bottom-aligned at x; also
    returns the component's own width once laid out."""
    from PySide6.QtCore import QTimer, QUrl
    from PySide6.QtQuick import QQuickItem, QQuickView

    (folder / "strip.qml").write_text(STRIP % ((PLASMOIDS / plasmoid / "contents/ui").as_uri(), HEIGHT, component, x))
    view = QQuickView()
    view.setSource(QUrl.fromLocalFile(str(folder / "strip.qml")))
    assert [error.toString() for error in view.errors()] == []
    view.rootObject().setProperty("color", face)
    item = view.rootObject().findChild(QQuickItem, "item")
    for key, value in properties.items():
        item.setProperty(key, value)
    if width:
        item.setProperty("width", width)
    view.show()
    QTimer.singleShot(200, qt_app.quit)
    qt_app.exec()
    image = qimage_to_pil(view.grabWindow())
    natural = int(item.property("implicitWidth"))  # read once the layout has run
    view.close()
    return image, natural


def start_button(qt_app, look, folder, width=None):
    """StartButton.qml with "Start" and the flag, in the look's colours, at the originals' x."""
    from PySide6.QtCore import QUrl

    colours = LOOKS[look]
    properties = {key: colours[key] for key in ("face", "light", "shadow", "dark")}
    properties.update(
        look=look,
        bevel=BEVELS[look],
        held=look in HELD_START_BUTTON,
        text="Start",
        logoSource=QUrl.fromLocalFile(str(PLASMOIDS / "org.chicago95.start/contents/images/logo-flag-16.png")),
    )
    return render_on_strip(qt_app, folder, "org.chicago95.start", "StartButton", 2, colours["face"], properties, width)


@pytest.mark.parametrize("look", BEVELS)
def test_plasma_style_colours_take_the_looks_face(styles, look):
    """Plasma's widgets (the Start button, the clock) take their face from the style's colours."""
    colours = configparser.ConfigParser(interpolation=None)
    colours.optionxform = str
    colours.read(styles[look] / "colors")
    face = ",".join(str(int(LOOKS[look]["face"][i : i + 2], 16)) for i in (1, 3, 5))
    groups = ("Colors:Window", "Colors:Button", "Colors:Complementary", "Colors:Header")
    assert {
        (group, key): colours[group][key] for group in groups for key in ("BackgroundNormal", "BackgroundAlternate")
    } == {(group, key): face for group in groups for key in ("BackgroundNormal", "BackgroundAlternate")}


def test_panel_layout_makes_the_taskbar_28_pixels_tall():
    assert "panel.height = 28;" in (REPO / "plasmoids/panel-layout.js").read_text()


@needs_ui_font
@pytest.mark.parametrize("look", LOGO_AND_WIDTH_LOOKS)
def test_start_button_is_as_wide_as_the_original(qt_app, look, tmp_path):
    """2000's lettering is wider: its button has a pixel more face after the text."""
    (left, right), _ = BUTTONS[look]
    _, width = start_button(qt_app, look, tmp_path)
    assert width == right - left + 1


TRAYS = {"1995": (557, 637), "1998": (540, 637), "2000": (544, 637), "2001": (736, 797)}


# Time and ink dimensions measured from each desktop screenshot at 96 DPI.
CLOCKS = {
    "1995": ("6:23 PM", 38, 9),
    "1998": ("12:46 PM", 44, 9),
    "2000": ("10:18 PM", 43, 8),
    "2001": ("8:42 PM", 38, 9),
}


def render_clock(qt_app, look, tmp_path):
    # Use the same digits as the VM so their side bearings are included.
    text = CLOCKS[look][0].replace(" ", "\u202f")
    image, _ = render_on_strip(
        qt_app,
        tmp_path,
        "org.chicago95.clock",
        "ClassicClockText",
        0,
        "#ffffff",
        {"look": look, "formattedTime": text, "color": "#000000", "antialiasing": False},
    )
    return image.convert("RGB")


@needs_ui_font
@pytest.mark.parametrize("look", CLOCKS)
def test_clock_lettering_is_the_originals_size(qt_app, look, tmp_path):
    _, width, height = CLOCKS[look]
    image = render_clock(qt_app, look, tmp_path)
    left, top, right, bottom = bounding_box(image, lambda rgb: max(rgb) < 50)
    assert abs(right - left + 1 - width) <= 1
    assert abs(bottom - top + 1 - height) <= 1


@pytest.mark.parametrize(
    ("look", "guest"),
    [("1995", "win95-osr2"), ("1998", "win98-se"), ("2000", "win2000-pro"), ("2001", "xp-sp3-classic")],
)
def test_classic_panel_band_against_guest(styles, look, guest):
    from reference import rgb565

    native = screenshot(guest + "-taskbar-band")
    actual = render_frame(styles[look] / "widgets/panel-background.svg", "", 640, HEIGHT, borders={"top"})
    if look == "2000":
        actual = rgb565(actual)
    for y in range(HEIGHT):
        pixel = actual.getpixel((539, y))[:3]
        # The VGA guest substitutes face grey for the theme's intermediate light grey.
        expected = (192, 192, 192) if look in ("1995", "1998") and pixel == (223, 223, 223) else pixel
        assert expected == native.getpixel((4, y)), (look, y)
