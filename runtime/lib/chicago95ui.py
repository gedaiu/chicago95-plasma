"""Shared Chicago95 look for the Chicago95 PySide6 tools.

Import this before any other PySide6 import: it pins the platform to XWayland,
forces the Windows style and reads the Plasma scale so dialogs render sharp.
Every tool then calls make_app() instead of QApplication() directly.
"""

import configparser
import gc
import glob
import os
import re
import signal
import socket
import subprocess
import sys
from math import floor
from pathlib import Path

from PySide6.QtCore import QCoreApplication

CHICAGO95RC = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")), "chicago95rc")


def widget_style():
    settings = configparser.ConfigParser(interpolation=None, strict=False)
    settings.read(CHICAGO95RC)
    if QCoreApplication.instance() and QCoreApplication.applicationName() == "Control Panel":
        override = settings.get("Look", "controlPanelStyle", fallback="auto")
        if override in ("classic", "luna", "aero"):
            return override
    return settings.get("Look", "widgetStyle", fallback="classic")


def selected_look():
    settings = configparser.ConfigParser(interpolation=None, strict=False)
    settings.read(CHICAGO95RC)
    return settings.get("StartMenu", "style", fallback=None)


def luna_widgets():
    return widget_style() == "luna"


def display_socket_paths(environ):
    """The unix sockets the Wayland and X displays named in environ listen on."""
    paths = []
    wayland = environ.get("WAYLAND_DISPLAY")
    if wayland:
        paths.append(wayland if os.path.isabs(wayland) else os.path.join(environ.get("XDG_RUNTIME_DIR", ""), wayland))
    local_x = re.fullmatch(r"(?:unix)?:(\d+)(?:\.\d+)?", environ.get("DISPLAY", ""))
    if local_x:
        paths.append(f"/tmp/.X11-unix/X{local_x.group(1)}")
    return paths


def socket_listening(path):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as probe:
        try:
            probe.connect(path)
        except OSError:
            return False
    return True


def compositor_reachable():
    """Whether a display server is there to ask: kscreen-doctor aborts without one, and each abort is a crash report.
    The variables being set is not enough: a sandbox keeps them but blocks the sockets they name."""
    remote_x = re.fullmatch(r"(?!unix:)[^:/]+:\d+(?:\.\d+)?", os.environ.get("DISPLAY", ""))
    return bool(remote_x) or any(socket_listening(path) for path in display_socket_paths(os.environ))


def detect_scale():
    if not compositor_reachable():
        return "1"
    try:
        child_env = {key: value for key, value in os.environ.items() if key != "QT_QPA_PLATFORM"}
        output = subprocess.run(
            ["kscreen-doctor", "-o"], capture_output=True, text=True, timeout=3, env=child_env, check=False
        ).stdout
    except (OSError, subprocess.TimeoutExpired):
        return "1"
    plain = re.sub(r"\x1b\[[0-9;]*m", "", output)
    match = re.search(r"Scale:\s*([0-9.]+)", plain)
    return match.group(1) if match else "1"


# Native Wayland by default: Qt rasterises text once at the compositor scale and it stays crisp,
# while the X11 path softened the W98 UI font at every setting. A tool that must still run on
# X11 sets CHICAGO95_PLATFORM=xcb before importing this module.
os.environ.setdefault("QT_QPA_PLATFORM", os.environ.get("CHICAGO95_PLATFORM", "wayland"))
os.environ.setdefault("QT_WAYLAND_DISABLE_WINDOWDECORATION", "1")
if widget_style() == "classic":
    os.environ.setdefault("QT_STYLE_OVERRIDE", "Windows")
# On XWayland the X server advertises the real DPI (Xft.dpi 144 via ~/.Xresources) and KWin's
# "apps scale themselves" mode leaves it at that, so Qt already lands at the right scale.
# Forcing QT_SCALE_FACTOR here stacked on top of that and rendered every tool at 2.25x.
# Only the headless offscreen platform has no DPI to read, so it still needs the explicit factor.
if os.environ.get("QT_QPA_PLATFORM") == "offscreen":
    os.environ.setdefault("QT_SCALE_FACTOR", detect_scale())
os.environ.pop("QT_QPA_PLATFORMTHEME", None)

from PySide6.QtCore import QByteArray, QEvent, QObject, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontDatabase,
    QFontInfo,
    QFontMetrics,
    QIcon,
    QIconEngine,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
    QRawFont,
    QRegion,
    QTransform,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QAbstractScrollArea,
    QAbstractSpinBox,
    QApplication,
    QCheckBox,
    QCommonStyle,
    QDialog,
    QFrame,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListView,
    QMenuBar,
    QPlainTextEdit,
    QProgressBar,
    QProxyStyle,
    QPushButton,
    QSlider,
    QStatusBar,
    QStyle,
    QStyledItemDelegate,
    QStyleFactory,
    QStyleOptionButton,
    QStyleOptionFocusRect,
    QStyleOptionFrame,
    QStyleOptionHeader,
    QStyleOptionSlider,
    QStyleOptionSpinBox,
    QStyleOptionViewItem,
    QTabBar,
    QTextEdit,
    QToolBar,
    QToolButton,
    QTreeView,
    QWidget,
)

if __package__:
    from .classic_input_geometry import classic_password_character, triangle_rows
    from .classic_scrollbar import (
        CHECKER_HIGHLIGHT_PIXELS,
        SCROLLBAR_CROSS_120,
        SCROLLBAR_STEPPER_120,
        arrow_points_120,
    )
    from .classic_theme import CLASSIC_LOOKS, PROGRESS_SEGMENTS
    from .classic_trackbar import (
        THUMB_HEIGHT_120,
        THUMB_WIDTH_120,
        TRACK_INSET_120,
        TRACK_TOP_120,
        disabled_thumb_seam_120,
        thumb_layers_120,
        win95_thumb_layers,
    )
    from .gtk_inputs import classic_checkbox_svg, classic_radio_svg
else:
    from classic_input_geometry import classic_password_character, triangle_rows
    from classic_scrollbar import CHECKER_HIGHLIGHT_PIXELS, SCROLLBAR_CROSS_120, SCROLLBAR_STEPPER_120, arrow_points_120
    from classic_theme import CLASSIC_LOOKS, PROGRESS_SEGMENTS
    from classic_trackbar import (
        THUMB_HEIGHT_120,
        THUMB_WIDTH_120,
        TRACK_INSET_120,
        TRACK_TOP_120,
        disabled_thumb_seam_120,
        thumb_layers_120,
        win95_thumb_layers,
    )
    from gtk_inputs import classic_checkbox_svg, classic_radio_svg

KDEGLOBALS = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")), "kdeglobals")

# The colour scheme (System Settings > Colors) is the single source of these colours; the values
# here are the 1995 defaults for when a key is missing.
SCHEME_DEFAULTS = {
    "face": ("Colors:Window", "BackgroundNormal", "192,192,192"),
    "selection": ("Colors:Selection", "BackgroundNormal", "0,0,128"),
    "selection_text": ("Colors:Selection", "ForegroundNormal", "255,255,255"),
    "title_active": ("WM", "activeBackground", "0,0,128"),
    "title_active_blend": ("WM", "activeBlend", "0,0,128"),
    "title_active_text": ("WM", "activeForeground", "255,255,255"),
    "title_inactive": ("WM", "inactiveBackground", "128,128,128"),
    "title_inactive_blend": ("WM", "inactiveBlend", "128,128,128"),
    "title_inactive_text": ("WM", "inactiveForeground", "192,192,192"),
}


def read_scheme(path=None, *, defaults=SCHEME_DEFAULTS):
    """Read the selected palette roles as QColors, using their supplied defaults."""
    settings = configparser.ConfigParser(interpolation=None, strict=False)
    settings.optionxform = str
    settings.read(path or KDEGLOBALS)
    return {
        name: QColor(*(int(part) for part in settings.get(group, key, fallback=default).split(",")[:3]))
        for name, (group, key, default) in defaults.items()
    }


WARM_GREY_STYLES = ("2000", "2001", "luna")


def bevel_for_style(style):
    """The bevel palette a Start menu style implies when [Look] bevel is not set: 2000 or 1995."""
    return "2000" if style in WARM_GREY_STYLES else "1995"


def look_settings(path=None):
    """The look chosen in Setup, from ~/.config/chicago95rc.

    [StartMenu] style is 1995, 1998, 2000, 2001 or luna. [Look] decoration, widgetStyle, taskbarStyle and
    bevel name the window frames, the controls, the taskbar and the bevel palette (1995 or 2000); a config
    without them is classic, with the bevel the Start menu style implies. [Branding] describes the "operating
    system" the screens show: osCompany (the small word above the name), osName ("Windows 2000", "Fedora 44"; its number
    is drawn thin), osEdition, tagline (the login banner's line under the edition), osLogo and
    companyLogo (image paths). Each falls back to the Start menu's
    banner text and logo, so a look without branding still has a name and a logo."""
    settings = configparser.ConfigParser(interpolation=None, strict=False)
    settings.read(path or CHICAGO95RC)

    def start_menu(key, default):
        return settings.get("StartMenu", key, fallback=default)

    def branding(key, default):
        return settings.get("Branding", key, fallback=default)

    logos = sorted(glob.glob(os.path.expanduser("~/.local/share/chicago95/start-logo.*")))
    banner_text = start_menu("bannerText", "Chicago95")
    style = start_menu("style", "1995")
    return {
        "style": style,
        "decoration": settings.get("Look", "decoration", fallback="classic"),
        "captionDpi": settings.get("Look", "captionDpi", fallback="96"),
        "widgetStyle": settings.get("Look", "widgetStyle", fallback="classic"),
        "taskbarStyle": settings.get("Look", "taskbarStyle", fallback="classic"),
        "bevel": settings.get("Look", "bevel", fallback=bevel_for_style(style)),
        "bannerText": banner_text,
        "osCompany": branding("osCompany", ""),
        "osName": branding("osName", banner_text),
        "edition": branding("osEdition", start_menu("edition", "Professional")),
        "osLogo": branding("osLogo", logos[0] if logos else ""),
        "companyLogo": branding("companyLogo", ""),
        "tagline": branding("tagline", "Built on Linux Technology"),
    }


# The hint on the "Logging off..." notice (bin/chicago95-shutdown) whose Cancel the notification daemon turns into
# KWin's Cancel Logout (bin/chicago95-notifyd).
SESSION_END_HINT = "x-chicago95-session-end"


def short_os_name(name):
    """The name before its first digit or edition tag ("Windows2026", "Windows XP" -> "Windows"); the whole name when
    there is none."""
    return re.split(r"\d| XP\b", name, maxsplit=1)[0].strip() or name


def fill_placeholders(text, look):
    """Replaces {os}, {osname}, {company}, {edition}, {user} and {computer} in a text from Setup."""
    import getpass
    import socket

    values = {
        "os": short_os_name(look["osName"]),
        "osname": look["osName"],
        "company": look["osCompany"],
        "edition": look["edition"],
        "user": getpass.getuser(),
        "computer": socket.gethostname(),
    }
    return re.sub(r"\{(os|osname|company|edition|user|computer)\}", lambda match: values[match.group(1)], text)


def icon_theme(path=None):
    """The icon set KDE uses ([Icons] Theme in kdeglobals): Chicago95, SE98 or ClassicOS-2000 per look."""
    settings = configparser.ConfigParser(interpolation=None, strict=False)
    settings.optionxform = str
    settings.read(path or KDEGLOBALS)
    return settings.get("Icons", "Theme", fallback="Chicago95")


TOOLBAR_ICON_THEME = "Chicago95-Toolbar"
ACCOUNTS_ICONS = Path("/var/lib/AccountsService/icons")


def menu_icon_theme(theme, roots):
    """The icon set menus draw from: the one under Chicago95-Toolbar, whose 22px Explorer buttons would stand in for
    menu icons of the same names (Search, Run...)."""
    if theme != TOOLBAR_ICON_THEME:
        return theme
    for root in roots:
        index = configparser.ConfigParser(interpolation=None, strict=False)
        if index.read(Path(root) / theme / "index.theme"):
            return index.get("Icon Theme", "Inherits", fallback="hicolor").split(",")[0].strip() or "hicolor"
    return theme


def user_picture_path(home, user, accounts=ACCOUNTS_ICONS):
    """The user's picture: ~/.face, ~/.face.icon, else the one KDE's Users settings keep for the account."""
    candidates = [Path(home) / ".face", Path(home) / ".face.icon", Path(accounts) / user]
    return next((path for path in candidates if path.is_file()), None)


class CrispIconEngine(QIconEngine):
    """An icon drawn from a whole-pixel picture: Qt's theme icons asked for at a fractional scale (1.5x) come back
    as an opaque white square, and an icon with only a smaller picture is left small. Each picture is fetched at the
    device size with no scale, stretched to it when the theme has nothing that large, then given the scale."""

    def __init__(self, icon):
        super().__init__()
        self.icon = icon

    def device_pixmap(self, size, mode, state, scale):
        device = QSize(round(size.width() * scale), round(size.height() * scale))
        picture = self.icon.pixmap(device, 1.0, mode, state)
        if not picture.isNull() and picture.size() != device:
            picture = picture.scaled(device, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        picture.setDevicePixelRatio(scale)
        return picture

    def scaledPixmap(self, size, mode, state, scale):  # noqa: N802
        return self.device_pixmap(size, mode, state, scale)

    def pixmap(self, size, mode, state):
        return self.device_pixmap(size, mode, state, 1.0)

    def paint(self, painter, rect, mode, state):
        picture = self.device_pixmap(rect.size(), mode, state, painter.device().devicePixelRatioF())
        logical = picture.deviceIndependentSize()
        left = rect.x() + (rect.width() - logical.width()) / 2
        top = rect.y() + (rect.height() - logical.height()) / 2
        painter.drawPixmap(QPointF(left, top), picture)

    def actualSize(self, size, mode, state):  # noqa: N802
        return size

    def availableSizes(self, mode=QIcon.Normal, state=QIcon.Off):  # noqa: N802
        return self.icon.availableSizes(mode, state)

    def isNull(self):  # noqa: N802
        return self.icon.isNull()

    def iconName(self):  # noqa: N802
        return self.icon.name()

    def clone(self):
        return CrispIconEngine(self.icon)


def crisp_icon(icon):
    return QIcon(CrispIconEngine(icon))


RGB555_LEVELS = bytes((value & 248) | (value >> 5) for value in range(256))


def squeezed_picture(picture, width, height):
    """The picture at another size as GDI squeezes it: each line is the source's under its centre, the later of two
    equally near."""
    source = picture.toImage().convertToFormat(QImage.Format_RGB32)
    narrow = QImage(width, source.height(), QImage.Format_RGB32)
    with QPainter(narrow) as painter:
        for x in range(width):
            painter.drawImage(x, 0, source, (2 * x + 1) * source.width() // (2 * width), 0, 1, -1)
    squeezed = QImage(width, height, QImage.Format_RGB32)
    with QPainter(squeezed) as painter:
        for y in range(height):
            painter.drawImage(0, y, narrow, 0, (2 * y + 1) * source.height() // (2 * height), -1, 1)
    return QPixmap.fromImage(squeezed)


def paint_stretched_picture(painter, target, picture):
    """A picture over the whole target, with Windows' own choice of lines at 100% scale."""
    if painter.deviceTransform().m11() == 1:
        picture = squeezed_picture(picture, target.width(), target.height())
    painter.drawPixmap(target, picture)


def bitmap_paths(path):
    """A PNG and its sized variants."""
    return (path, *sorted(path.parent.glob(f"{path.stem}-*px.png")))


def bitmap_icon(path, *, rgb555=False):
    """Load a PNG and its sized variants, with the original ImageList colour depth when requested."""
    icon = QIcon()
    for variant in bitmap_paths(path):
        if not rgb555:
            icon.addFile(str(variant))
            continue
        image = QImage(str(variant)).convertToFormat(QImage.Format_RGBA8888)
        if image.isNull():
            continue
        # Windows 2000's Control Panel ImageList expands its 15-bit colours
        # on display, retaining the transparent mask from the icon resource.
        pixels = bytearray(image.bits())
        for channel in range(3):
            pixels[channel::4] = pixels[channel::4].translate(RGB555_LEVELS)
        image.bits()[:] = pixels
        icon.addPixmap(QPixmap.fromImage(image))
    return icon


def sound_file(theme, event, roots):
    """The sound a sound theme plays for an event: its own, else Chicago95's. Disabled sounds are skipped."""
    for theme_name in dict.fromkeys([theme, "Chicago95"]):
        for root in roots:
            sounds = glob.glob(os.path.join(glob.escape(os.path.join(root, theme_name, "stereo")), f"{event}.*"))
            enabled = sorted(path for path in sounds if not path.endswith(".disabled"))
            if enabled:
                return enabled[0]
    return None


def bevel_shades(face):
    """(light, shadow) for a face colour: halfway to white and two thirds of the face,
    as #DFDFDF and #808080 are for #C0C0C0."""
    light = QColor((face.red() + 255) // 2, (face.green() + 255) // 2, (face.blue() + 255) // 2)
    shadow = QColor(face.red() * 2 // 3, face.green() * 2 // 3, face.blue() * 2 // 3)
    return light, shadow


def bevel_colors(face, bevel):
    """The 3D lines around a face, as {light, shadow, dark}: the light line inside the white one, the
    shadow line inside the dark one. 1995 and 1998 derive light and shadow from the face (#DFDFDF and
    #808080 for #C0C0C0) with a black dark line; 2000 uses the face itself as light, #808080 and #404040."""
    if bevel == "2000":
        return {"light": QColor(face), "shadow": QColor("#808080"), "dark": QColor("#404040")}
    light, shadow = bevel_shades(face)
    return {"light": light, "shadow": shadow, "dark": QColor("#000000")}


SCHEME = read_scheme()
FACE, NAVY = SCHEME["face"], SCHEME["selection"]
LIGHT, SHADOW = bevel_shades(FACE)
TEAL = QColor("#008080")
UI_FONT_FAMILY = "MS W98 UI"
XP_FIELD_LINKED_FAMILY_120 = "Chicago95 Windows XP Tahoma 120 DPI"
XP_FIELD_LINKED_FAMILIES = {"96": "Chicago95 Windows XP Tahoma 96 DPI", "120": XP_FIELD_LINKED_FAMILY_120}
NT_CLASSIC_FONT_FAMILIES = {"2000": "Chicago95 Windows 2000 Tahoma", "2001": "Tahoma"}
ICON_SEARCH_PATHS = [
    os.path.expanduser("~/.local/share/icons"),
    os.path.expanduser("~/.icons"),
    "/usr/share/icons",
    "/usr/share/pixmaps",
]


def instance_socket(name):
    return str(Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / f"{name}.sock")


def send_to_running(name, message, timeout_ms=500):
    """Hands the message to the tool's running instance; False when none listens."""
    from PySide6.QtNetwork import QLocalSocket

    socket = QLocalSocket()
    socket.connectToServer(instance_socket(name))
    if not socket.waitForConnected(timeout_ms):
        return False
    socket.write(message.encode())
    socket.waitForBytesWritten(timeout_ms)
    socket.disconnectFromServer()
    return True


class SingleInstance(QObject):
    """The running instance's end: on_message(text) for every message a later launch sends it."""

    def __init__(self, name, on_message, parent=None):
        from PySide6.QtNetwork import QLocalServer

        super().__init__(parent)
        self.on_message = on_message
        self.server = QLocalServer(self)
        QLocalServer.removeServer(instance_socket(name))
        self.server.listen(instance_socket(name))
        self.server.newConnection.connect(self.read_connection)

    def read_connection(self):
        connection = self.server.nextPendingConnection()
        if connection.bytesAvailable() or connection.waitForReadyRead(500):
            self.on_message(bytes(connection.readAll()).decode())
        connection.disconnectFromServer()


def quit_on_signals(app, *signal_numbers):
    """Quits the app on the given signals; keep the returned timer alive for as long as the app runs.

    Python only runs signal handlers between bytecodes, and an idle Qt event loop never returns to
    Python, so without the timer's no-op slot a SIGTERM waits forever (it hung logout once).
    """
    for number in signal_numbers or (signal.SIGTERM, signal.SIGINT):
        signal.signal(number, lambda *_: app.quit())
    wakeup = QTimer()
    wakeup.timeout.connect(lambda: None)
    wakeup.start(250)
    return wakeup


def retro_palette(scheme=None):
    """A Qt palette from the colour scheme; pass read_scheme() again to pick up a change made in System Settings."""
    scheme = scheme or SCHEME
    face, selection = scheme["face"], scheme["selection"]
    bevel = bevel_colors(face, look_settings()["bevel"])
    light, shadow, dark = bevel["light"], bevel["shadow"], bevel["dark"]
    palette = QPalette()
    for group in (QPalette.Active, QPalette.Inactive, QPalette.Disabled):
        palette.setColor(group, QPalette.Window, face)
        palette.setColor(group, QPalette.Button, face)
        palette.setColor(group, QPalette.Base, Qt.white)
        palette.setColor(group, QPalette.Text, Qt.black)
        palette.setColor(group, QPalette.WindowText, Qt.black)
        palette.setColor(group, QPalette.ButtonText, Qt.black)
        palette.setColor(group, QPalette.Highlight, selection)
        palette.setColor(group, QPalette.HighlightedText, scheme["selection_text"])
        palette.setColor(group, QPalette.Light, Qt.white)
        palette.setColor(group, QPalette.Midlight, light)
        palette.setColor(group, QPalette.Dark, shadow)
        palette.setColor(group, QPalette.Mid, shadow)
        palette.setColor(group, QPalette.Shadow, dark)
    # Disabled controls as the originals drew them: fields take the window colour instead of white, and
    # their text is engraved (shadow grey; the style lays a white copy a pixel down and right).
    palette.setColor(QPalette.Disabled, QPalette.Text, shadow)
    palette.setColor(QPalette.Disabled, QPalette.WindowText, shadow)
    palette.setColor(QPalette.Disabled, QPalette.ButtonText, shadow)
    palette.setColor(QPalette.Disabled, QPalette.Base, face)
    return palette


# The 2000 dialogs' small mark (Shut Down, Log On banners), in the original's pixels, measured from
# tests/references/w2kshutdown.png (tests/test_shutdown_reference.py): an orange frame (55x55, 4px
# edges) whose top-left fades into the paper, a darker frame behind it (2px lower, 2px further right),
# a pale blue glow to its right
# and a green bar under it that fade into the paper. The OS logo goes in front (BANNER_MARK_LOGO).
BANNER_MARK_SIZE = (116, 60)
BANNER_MARK_LOGO = QRectF(10, 8, 44, 36)
BANNER_ORANGE, BANNER_BACK_ORANGE = "#de5a00", "#d64200"


def edge_gradient(start, end, stops, paper):
    """A gradient from start to end through (position, colour) stops; "paper" stands for the paper colour."""
    gradient = QLinearGradient(*start, *end)
    for position, colour in stops:
        gradient.setColorAt(position, QColor(paper if colour == "paper" else colour))
    return gradient


def paint_banner_mark(painter, x, y, logo=None, paper="#ffffff"):
    """The generated frame and glows at (x, y), with the logo pixmap (if any) in front."""
    painter.save()
    painter.translate(x, y)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    clear = QColor(paper)
    clear.setAlpha(0)
    glow = QRadialGradient(0, 0, 46)
    for position, colour in ((0, QColor("#7ec2e2")), (0.3, QColor("#85c3e3")), (0.65, QColor("#c4e1f0")), (1, clear)):
        glow.setColorAt(position, colour)
    painter.save()
    painter.translate(66, 30)
    painter.scale(1, 24 / 46)
    painter.fillRect(QRectF(-46, -46, 92, 92), glow)
    painter.restore()
    painter.fillRect(
        QRectF(57, 49, 53, 8), edge_gradient((57, 0), (110, 0), ((0, "#add69c"), (0.3, "#d2e4c3"), (1, "paper")), paper)
    )
    painter.fillRect(
        QRectF(18, 57, 92, 4),
        edge_gradient(
            (18, 0),
            (110, 0),
            (
                (0, "paper"),
                (0.04, "#8cb96f"),
                (0.41, "#8cb96f"),
                (0.48, "#add69c"),
                (0.61, "#d2e4c1"),
                (0.74, "#e2efda"),
                (1, "paper"),
            ),
            paper,
        ),
    )
    painter.fillRect(QRectF(4, 2, 53, 55), QColor(BANNER_BACK_ORANGE))
    painter.fillRect(QRectF(0, 0, 55, 55), QColor(paper))
    painter.fillRect(
        QRectF(0, 0, 55, 4), edge_gradient((0, 0), (55, 0), ((0.6, "paper"), (0.72, BANNER_ORANGE)), paper)
    )
    painter.fillRect(
        QRectF(0, 0, 4, 55), edge_gradient((0, 0), (0, 55), ((0.67, "paper"), (0.82, BANNER_ORANGE)), paper)
    )
    painter.fillRect(
        QRectF(51, 0, 4, 55),
        edge_gradient(
            (0, 0), (0, 55), ((0.07, BANNER_ORANGE), (0.24, "paper"), (0.36, "paper"), (0.58, BANNER_ORANGE)), paper
        ),
    )
    painter.fillRect(QRectF(0, 51, 55, 4), QColor(BANNER_ORANGE))
    if logo is not None and not logo.isNull():
        size = logo.size().scaled(BANNER_MARK_LOGO.size().toSize(), Qt.KeepAspectRatio)
        target = QRectF(0, 0, size.width(), size.height())
        target.moveCenter(BANNER_MARK_LOGO.center())
        painter.drawPixmap(target, logo, QRectF(logo.rect()))
    painter.restore()


def draw_heavy_text(painter, x, baseline, font, text, colour, embolden, smooth=True):
    """Lettering heavier than any common bold (the 2000 name and wordmarks): the letters filled and
    outlined too, so strokes grow by embolden pixels; smooth gives them soft (feathered) edges."""
    path = QPainterPath()
    path.addText(x, baseline, font, text)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, smooth or smooth_theme_text())
    painter.fillPath(path, colour)
    painter.setPen(QPen(colour, embolden))
    painter.drawPath(path)
    painter.restore()


def screen_scale():
    """The screen's scale as the compositor sets it: 1.5 on a 1.5x screen. Qt's own device pixel ratio
    rounds that up to 2 on Wayland, which would pass for a whole scale."""
    return float(detect_scale())


import functools

screen_scale = functools.lru_cache(maxsize=None)(screen_scale)  # kscreen-doctor is asked once per process


def window_scale(widget=None):
    """Use the output scale until Wayland has configured the window."""
    handle = widget.windowHandle() if widget is not None else None
    if QApplication.platformName().startswith("wayland") and (handle is None or not handle.isExposed()):
        scale = screen_scale()
        if scale != 1:
            return scale
    return widget.devicePixelRatioF() if widget is not None else QApplication.primaryScreen().devicePixelRatio()


def smooth_theme_text():
    rule = os.path.join(os.path.dirname(CHICAGO95RC), "fontconfig", "conf.d", "63-chicago95-font-smoothing.conf")
    return os.path.isfile(rule)


def banner_family(arial_styles):
    """The banners' Arial, where its bold face is installed; Liberation Sans, of the same widths, where Qt would
    fake the bold from the regular face and set the words too short."""
    return "Arial" if "Bold" in arial_styles else "Liberation Sans"


def banner_font():
    return QFont(banner_family(QFontDatabase.styles("Arial")))


def font_rendering(font, original):
    strategy = QFont.PreferAntialias | QFont.NoSubpixelAntialias if smooth_theme_text() else original
    font.setStyleStrategy(strategy)


def win9x_ui_font(look, scale):
    """Return the imported MS Sans Serif strike for the guest's original DPI."""
    if look not in ("1995", "1998") or scale not in (1, 1.25):
        return None
    family = f"Chicago95 Windows {look[-2:]}"
    if scale == 1.25:
        family += " 120 DPI"
    if not QFontDatabase.hasFamily(family):
        return None
    font = QFont(family)
    font.setPixelSize(11)
    font_rendering(font, QFont.NoAntialias)
    font.setHintingPreference(QFont.PreferNoHinting)
    return font


def dialog_strike(look, scale):
    """The face of "MS Shell Dlg", the dialog templates' font: 2000 and XP kept Windows 98's strike beside Tahoma."""
    return win9x_ui_font("1998" if look in ("2000", "2001") else look, scale)


@functools.lru_cache(maxsize=64)
def win9x_bitmap_text(text, font, scale, *, mnemonics=True):
    """Build the imported strike's glyphs and mnemonic on the device-pixel grid."""
    label, _, mnemonic = text.partition("&") if mnemonics else (text, "", "")
    raw = QRawFont.fromFont(font)
    raw.setPixelSize(font.pixelSize() * scale)
    glyphs = raw.glyphIndexesForString(label + mnemonic)
    advances = raw.advancesForGlyphIndexes(glyphs)
    path = QPainterPath()
    x = 0
    for index, (glyph, advance) in enumerate(zip(glyphs, advances, strict=True)):
        width = round(advance.x())
        path.addPath(raw.pathForGlyph(glyph).translated(x, 0))
        if index == len(label):
            path.addRect(QRectF(x, 1, width, 1))
        x += width
    return path, x, round(raw.ascent()), round(raw.descent())


def paint_win9x_bitmap_text(painter, text, font, x, baseline, *, mnemonics=True):
    """Draw the strike from a baseline snapped to a physical pixel."""
    transform = painter.deviceTransform()
    scale = transform.m11()
    path, _, _, _ = win9x_bitmap_text(text, font, scale, mnemonics=mnemonics)
    origin = transform.map(QPointF(x, baseline))
    painter.save()
    painter.translate(
        x + (floor(origin.x() + 0.5) - origin.x()) / scale, baseline + (floor(origin.y() + 0.5) - origin.y()) / scale
    )
    painter.scale(1 / scale, 1 / scale)
    if smooth_theme_text():
        painter.setRenderHint(QPainter.Antialiasing)
    painter.fillPath(path, painter.pen().brush())
    painter.restore()


def draw_stock_bitmap_label(painter, rect, flags, palette, enabled, text, role):
    """Keep integral GDI glyph advances in single-line 120-DPI stock labels."""
    label = painter.device()
    if not isinstance(label, QLabel) or not flags & Qt.AlignVCenter:
        return False
    font = painter.font()
    transform = painter.deviceTransform()
    if (
        transform.type() != QTransform.TxScale
        or transform.m11() != 1.25
        or transform.m22() != 1.25
        or font.family() != "Chicago95 Windows 98 120 DPI"
        or font.styleStrategy() != QFont.NoAntialias
    ):
        return False
    strike = win9x_ui_font("1998", 1.25)
    if strike is None:
        return False
    # The bitmap strike has no kerning pairs. Either inherited Qt setting
    # therefore has the same ink and advances.
    strike.setKerning(font.kerning())
    if font != strike:
        return False
    if (
        label.buddy() is not None
        or label.wordWrap()
        or label.layoutDirection() != Qt.LeftToRight
        or not text.isascii()
        or not text.isprintable()
        or not flags & Qt.AlignLeft
    ):
        return False
    path, _, ascent, descent = win9x_bitmap_text(text, font, 1.25, mnemonics=False)
    area = begin_device_pixel_paint(painter, rect)
    painter.setClipRect(area, Qt.IntersectClip)
    painter.translate(-int(isinstance(label.parentWidget(), QStatusBar)), (area.height() + ascent - descent) // 2)
    painter.setRenderHint(QPainter.Antialiasing, False)
    if not enabled:
        painter.fillPath(path.translated(1, 1), palette.light())
        painter.fillPath(path, palette.dark())
        painter.restore()
        return True
    painter.fillPath(path, painter.pen().brush() if role == QPalette.NoRole else palette.brush(role))
    painter.restore()
    return True


def whole_pixel_font(font):
    """The font advancing in whole pixels and unkerned, as GDI spaces every letter at 96 DPI."""
    font.setHintingPreference(QFont.PreferFullHinting)
    font.setKerning(False)
    return font


WINDOWS_7_BODY_FAMILIES = ["Chicago95 Windows 7 Segoe UI", "Segoe UI"]


def windows_7_body_font():
    """Windows 7's page text. Its 12-pixel C, T, m and x are spaced differently from Segoe UI's own outlines, which
    the font Setup generates carries; the address bar and every other size keep the outlines' spacing."""
    font = ui_font(12)
    if window_scale() == 1:
        font.setFamilies(WINDOWS_7_BODY_FAMILIES)
    return font


def ui_font(pixel_size=11, bold=False, *, look=None):
    """The UI font at the originals' size: MS Sans Serif 8 points, 11px. The pixel font is drawn on an
    11px grid; at any other size its letters land on fractional pixels and space unevenly. On a whole
    scale (1x, 2x) the grid lands on screen pixels and it is drawn unsmoothed, with hard edges; on 1.5x
    it is left to fontconfig, which smooths it (config/fontconfig/60-chicago95-pixel-font.conf)."""
    if widget_style() in ("luna", "aero"):
        font = QFont("Segoe UI" if widget_style() == "aero" else "Tahoma")
        font.setPixelSize(pixel_size)
        font.setBold(bold)
        font_rendering(font, QFont.PreferAntialias)
        if widget_style() == "aero" and window_scale() == 1:
            whole_pixel_font(font)
        return font
    if look is None:
        look = selected_look()
    return classic_ui_font(look, pixel_size, bold)


def classic_ui_font(look, pixel_size=11, bold=False):
    if look in ("1995", "1998"):
        font = win9x_ui_font(look, window_scale())
        if font is not None:
            font.setPixelSize(pixel_size)
            font.setBold(bold)
            return font
    native = NT_CLASSIC_FONT_FAMILIES.get(look)
    if native and QFontDatabase.hasFamily(native):
        font = QFont(native)
        font.setPixelSize(pixel_size)
        font.setBold(bold)
        font_rendering(font, QFont.NoAntialias)
        font.setHintingPreference(QFont.PreferFullHinting)
        font.setKerning(False)
        return font
    family = UI_FONT_FAMILY if UI_FONT_FAMILY in QFontDatabase.families() else "Noto Sans"
    font = QFont(family)
    font.setPixelSize(pixel_size)
    font.setBold(bold)
    if family == UI_FONT_FAMILY:  # said either way: a font that leaves it open inherits the application font's choice
        font_rendering(font, QFont.NoAntialias if float(screen_scale()).is_integer() else QFont.PreferAntialias)
    return font


def device_grid_font(font, scale):
    """Use the nearest whole-pixel strike when painting text in device coordinates."""
    snapped = QFont(font)
    snapped.setPixelSize(round(QFontInfo(font).pixelSize() * scale))
    return snapped


def set_application_style(app, style):
    """Qt walks a snapshot of every widget while the style's Python hooks run: a collection then would free
    unreachable widgets under it."""
    collecting = gc.isenabled()
    gc.collect()
    gc.disable()
    app.setStyle(style)
    if collecting:
        gc.enable()


AERO_DISABLED_INK = QColor("#6d6d6d")


def apply_style(app):
    """The controls, palette and font of the look's widget style: Luna's, else the classic ones."""
    if widget_style() == "aero":
        from aero_qt96 import AeroStandardStyle

        base = QStyleFactory.create("kvantum")
        using_fallback = base is None
        set_application_style(app, AeroStandardStyle(base if base is not None else QStyleFactory.create("Fusion")))
        # Kvantum can supply its own palette before the KDE platform theme
        # loads. Use the installed Aero surface colors in either Qt backend.
        surface = read_scheme(
            defaults={
                "window": ("Colors:Window", "BackgroundNormal", "240,240,240"),
                "button": ("Colors:Button", "BackgroundNormal", "240,240,240"),
            }
        )
        palette = app.palette()
        palette.setColor(QPalette.Window, surface["window"])
        palette.setColor(QPalette.Button, surface["button"])
        for role in (QPalette.Text, QPalette.WindowText, QPalette.ButtonText):
            palette.setColor(QPalette.Disabled, role, AERO_DISABLED_INK)
        app.setPalette(palette)
        if using_fallback:
            app.setStyleSheet("""
                QPushButton { border: 1px solid #707070; border-radius: 3px; padding: 2px 7px;
                    color: #151515; background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                    stop:0 #f7f7f7,stop:0.49 #e8e8e8,stop:0.5 #dcdcdc,stop:1 #cfcfcf); }
                QPushButton:hover, QPushButton:default { border-color: #3c7fb1; }
                QPushButton:pressed { background: #c4e5f6; }
                QPushButton:disabled { color: #888; }
                QLineEdit { background: white; color: black; border: 1px solid #8497a8; }
            """)
        app.setFont(ui_font(12))
        return
    if not luna_widgets():
        set_application_style(app, classic_style())
        app.setPalette(retro_palette(read_scheme()))
        app.setFont(ui_font())
        return
    import chicago95luna

    set_application_style(app, chicago95luna.LunaStyle())
    app.setPalette(chicago95luna.luna_palette())
    font = chicago95luna.luna_font()
    font_rendering(font, font.styleStrategy())
    app.setFont(font)


def make_app(app_name):
    # Pass the fractional compositor scale through instead of rounding 1.5 up to 2.
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setDesktopFileName(app_name)
    app.setApplicationName(app_name)
    apply_style(app)
    QIcon.setThemeSearchPaths(ICON_SEARCH_PATHS + QIcon.themeSearchPaths())
    QIcon.setThemeName(icon_theme())
    return app


DIALOG_BUTTON_SIZE = (75, 23)


TASK_BUTTON_HEIGHT, TASK_ICON_LEFT, TASK_ICON_TOP, TASK_LABEL_TOP = 22, 4, 3, 6
TASK_LABEL_LEFT = {"2000": 22}  # else 23: Tahoma has no blank column before its capitals


def paint_task_button(painter, rect, caption, icon, pressed, look, face=None):
    """One taskbar button as the originals draw it and as the taskbar plasmoid does (TaskButton.qml,
    tests/test_plasma_taskbar_reference.py): a 2px bevel, raised, or sunken over a white row and a white
    and face checkerboard when pressed; the icon 16px at 4,3 and the title from 23px, a pixel lower while
    pressed, bold for the active window."""
    face = face or SCHEME["face"]
    bevel_key = bevel_for_style(look)
    bevel = bevel_colors(face, bevel_key)
    white = QColor("#ffffff")
    rings = (
        [(bevel["dark"], white), (bevel["shadow"], bevel["light"])]
        if pressed
        else [(white, bevel["dark"]), (bevel["light"], bevel["shadow"])]
    )
    painter.fillRect(rect, face)
    for depth, (top_left, bottom_right) in enumerate(rings):
        edge = rect.adjusted(depth, depth, -depth, -depth)
        painter.fillRect(edge.left(), edge.top(), edge.width(), 1, top_left)
        painter.fillRect(edge.left(), edge.top(), 1, edge.height(), top_left)
        painter.fillRect(edge.left(), edge.bottom(), edge.width(), 1, bottom_right)
        painter.fillRect(edge.right(), edge.top(), 1, edge.height(), bottom_right)
    if pressed:
        inside = rect.adjusted(2, 2, -2, -2)
        painter.fillRect(inside.left(), inside.top(), inside.width(), 1, white)
        for y in range(inside.top() + 1, inside.bottom() + 1):
            for x in range(inside.left() + (y - inside.top() - 1) % 2, inside.right() + 1, 2):
                painter.fillRect(x, y, 1, 1, white)
    shift = 1 if pressed else 0
    if icon is not None:
        icon.paint(painter, rect.left() + TASK_ICON_LEFT, rect.top() + TASK_ICON_TOP + shift, 16, 16)
    painter.setFont(ui_font(11, bold=pressed))
    painter.setPen(QColor("#000000"))
    label_left = rect.left() + TASK_LABEL_LEFT.get(bevel_key, 23)
    label = QRect(label_left, rect.top() + TASK_LABEL_TOP + shift, max(0, rect.right() - 3 - label_left), 14)
    painter.drawText(
        label,
        Qt.AlignLeft | Qt.AlignTop,
        QFontMetrics(painter.font()).elidedText(caption, Qt.ElideRight, label.width()),
    )


_GREY_PIXMAPS = {}


def grey_pixmap(pixmap):
    """The pixmap in greys, its transparency kept: Internet Explorer 4's toolbar icons until the pointer is
    over them."""
    key = (pixmap.cacheKey(), pixmap.devicePixelRatio())
    if key not in _GREY_PIXMAPS:
        image = pixmap.toImage().convertToFormat(QImage.Format_ARGB32)
        for y in range(image.height()):
            for x in range(image.width()):
                colour = image.pixelColor(x, y)
                grey = (colour.red() * 299 + colour.green() * 587 + colour.blue() * 114) // 1000
                image.setPixelColor(x, y, QColor(grey, grey, grey, colour.alpha()))
        _GREY_PIXMAPS[key] = QPixmap.fromImage(image)
        _GREY_PIXMAPS[key].setDevicePixelRatio(pixmap.devicePixelRatio())
    return _GREY_PIXMAPS[key]


def dialog_button(caption, enabled=True):
    button = QPushButton(caption)
    button.setFixedSize(*DIALOG_BUTTON_SIZE)
    button.setEnabled(enabled)
    return button


# The check box and radio button indicators, pixel for pixel from the 1998 original
# (tests/test_qt_controls_reference.py): s shadow, K black, l light, W white, . the window colour.
CHECK_BOX = ["ssssssssssssW", "sKKKKKKKKKKlW"] + ["sKiiiiiiiiilW"] * 9 + ["slllllllllllW", "WWWWWWWWWWWWW"]
CHECK_MARK = [
    "WWWWWWWWW",
    "WWWWWWWKW",
    "WWWWWWKKW",
    "WKWWWKKKW",
    "WKKWKKKWW",
    "WKKKKKWWW",
    "WWKKKWWWW",
    "WWWKWWWWW",
    "WWWWWWWWW",
]
RADIO_BUTTON = [
    "....ssss....",
    "..ssKKKKss..",
    ".sKKiiiiKKW.",
    ".sKiiiiiilW.",
    "sKiiiiiiiilW",
    "sKiiiiiiiilW",
    "sKiiiiiiiilW",
    "sKiiiiiiiilW",
    ".sKiiiiiilW.",
    ".slliiiillW.",
    "..WWllllWW..",
    "....WWWW....",
]
DROP_DOWN_ARROW = ["KKKKKKK", ".KKKKK.", "..KKK..", "...K..."]
RADIO_DOT = [(5, 4), (6, 4), (4, 5), (5, 5), (6, 5), (7, 5), (4, 6), (5, 6), (6, 6), (7, 6), (5, 7), (6, 7)]


def paint_bitmap(painter, left, top, rows, colours):
    for y, row in enumerate(rows):
        for x, key in enumerate(row):
            if colours.get(key) is not None:
                painter.fillRect(left + x, top + y, 1, 1, colours[key])


def slider_handle_inside(width, height, horizontal, pointed_start, pointed_end):
    """The pixels inside a slider handle's 2px bevel, in handle coordinates: Qt's Windows-style handle is a
    rectangle, drawn to a point on the side its tick marks are on (the point is half the handle's width high)."""
    across, along = (width, height) if horizontal else (height, width)
    point = across // 2 if pointed_start != pointed_end else 0
    body_from = point if pointed_start else 2
    body_to = along - 1 - (point if pointed_end else 2)
    cells = [(a, b) for b in range(body_from, body_to + 1) for a in range(2, across - 2)]
    for step in range(point):
        inset = 3 + step
        for a in range(inset, across - inset):
            if pointed_end:
                cells.append((a, body_to + 1 + step))
            if pointed_start:
                cells.append((a, body_from - 1 - step))
    return [(a, b) if horizontal else (b, a) for a, b in cells]


def is_drop_down_list(widget):
    return widget is not None and widget.window().inherits("QComboBoxPrivateContainer")


def scrolls_a_view(bar):
    container = bar.parentWidget() if bar is not None else None
    return container is not None and isinstance(container.parentWidget(), QAbstractScrollArea)


# A horizontal track bar as the originals drew it, 1:1 from tests/references/win98mouse.png: an 11x21 thumb pointing at
# its tick marks, over a 4-row groove; ticks are 2 rows tall, a row below the point. ' ' is outside the thumb.
SLIDER_THUMB = (
    "WWWWWWWWWWK",
    *["W........SK"] * 15,
    " W......SK ",
    "  W....SK  ",
    "   W..SK   ",
    "    WSK    ",
    "     K     ",
)
SLIDER_GROOVE_TOP, SLIDER_TICK_GAP, SLIDER_TICK_ROWS = 7, 1, 2
# A group box's title, from three originals: its ink starts 10 pixels in, a row lower than Qt puts it;
# the top line stops
# 3 pixels before the ink and starts again 2 after the text (tests/test_control_panel_components_reference.py).
GROUP_TITLE_INK, GROUP_TITLE_DROP, GROUP_LINE_BEFORE, GROUP_LINE_AFTER = 10, 1, 3, 2
# Where a group box's title cell starts at 96 DPI, from the frame's corner and Qt's row: 95 and 98 share one origin,
# 2000 sets it two pixels further in, XP a row lower.
GROUP_TITLE_ORIGIN_96 = {"1995": (9, 0), "1998": (9, 0), "2000": (11, 0), "2001": (9, 1)}
# The title's device-pixel origin in a group box at 120 DPI: XP sets it two pixels left and a row lower.
GROUP_TITLE_ORIGIN_120 = {"2001": (9, 1)}
GROUP_GAP_BEFORE_120 = 2
RADIO_CAPTION_SHIFT, RADIO_CAPTION_DROP, RADIO_FOCUS_INSETS, RADIO_CAPTION_GAP = 1, 1, (0, -2, 1, 1), 16
# A spin box as Windows 98 built it, 1:1 from tests/references/win98datetime01.png: a 21-row sunken edit field with a
# separate up-down control beside it, outside its border: two 16x10 buttons, each with a 1-3 pixel arrow.
SPIN_HEIGHT, SPIN_BUTTON = 21, (16, 10)
SPIN_BUTTON_FACE = (  # L is the 3D light: face in the 16-colour capture, DFDFDF in true colour
    "LLLLLLLLLLLLLLLK",
    "LWWWWWWWWWWWWWSK",
    *["LW............SK"] * 6,
    "LSSSSSSSSSSSSSSK",
    "KKKKKKKKKKKKKKKK",
)
SPIN_BUTTON_PUSHED = (
    "SSSSSSSSSSSSSSSS",
    *["S..............S"] * 8,
    "SSSSSSSSSSSSSSSS",
)
SPIN_ARROW_UP, SPIN_ARROW_DOWN, SPIN_ARROW_AT = (".K.", "KKK"), ("KKK", ".K."), (6, 4)
# The originals' size grip (tests/test_status_bar_reference.py): a face square in the last pane's corner.
SIZE_GRIP = (
    "...........W.",
    "..........WS.",
    ".........WSS.",
    "........WSS..",
    ".......WSS.W.",
    "......WSS.WS.",
    ".....WSS.WSS.",
    "....WSS.WSS..",
    "...WSS.WSS.W.",
    "..WSS.WSS.WS.",
    ".WSS.WSS.WSS.",
    "WSS.WSS.WSS..",
    ".............",
)


@functools.lru_cache(maxsize=512)
def caption_ink_width(text, font):
    """How wide a caption's ink is, drawn once: the UI font keeps its glyphs' spacing on their right, so its advance
    widths overstate the ink and centring on them pulls captions left of where the originals put them."""
    metrics = QFontMetrics(font)
    image = QImage(metrics.horizontalAdvance(text) + 4, metrics.height() + 4, QImage.Format_RGB32)
    image.fill(QColor("#FFFFFF"))
    painter = QPainter(image)
    painter.setFont(font)
    painter.setPen(QColor("#000000"))
    painter.drawText(image.rect(), Qt.AlignLeft | Qt.AlignTop, text)
    painter.end()
    inked = [x for x in range(image.width()) if any(image.pixelColor(x, y).red() < 128 for y in range(image.height()))]
    return inked[-1] - inked[0] + 1 if inked else 0


def slider_tick_values(minimum, maximum, interval, single_step, page_step, span):
    """The values a slider marks with ticks, as Qt's common style picks them."""
    step = interval if interval > 0 else single_step
    if maximum > minimum and step * span / (maximum - minimum) < 3:
        step = page_step
    step = max(step, 1)
    return list(range(minimum, maximum + 1, step))


# The classic tab control (tests/test_tab_control.py, measured in tests/references/win98mouse.png): a tab is its caption
# plus 6 pixels each side and at least 42 wide, 18 rows tall; the selected one rises 2 rows, spreads 2 pixels each side
# and covers 2 rows of the page frame; the first tab starts 2 pixels inside the page frame.
TAB_ROW_HEIGHT, TAB_RISE, TAB_SEAM, TAB_CAPTION_TOP = 18, 2, 2, 5
TAB_PADDING, TAB_MIN_WIDTH, TAB_INSET, TAB_SPREAD = 6, 42, 2, 2
TAB_HEIGHT = TAB_ROW_HEIGHT + TAB_RISE + TAB_SEAM


def tab_width(metrics, caption):
    return max(metrics.horizontalAdvance(caption) + TAB_PADDING * 2, TAB_MIN_WIDTH)


def paint_tab(painter, rect, palette, selected, *, classic=False, first=False):
    """A tab as the originals draw it: a white left edge and top with a two-step corner, a grey-and-black right
    edge; the selected tab also hides the page frame under it and runs its edges down to meet the frame."""
    face, light, shadow, dark = (
        palette.window().color(),
        palette.light().color(),
        palette.dark().color(),
        palette.shadow().color(),
    )
    left, top, right, bottom = rect.left(), rect.top(), rect.right(), rect.bottom()
    seam = TAB_SEAM if selected else 0
    painter.fillRect(rect.adjusted(0, 0, 0, seam), face)
    leading_seam = seam if not classic or first else seam // 2
    painter.fillRect(left + 2, top, rect.width() - 4, 1, light)
    painter.fillRect(left + 1, top + 1, 1, 1, light)
    painter.fillRect(left, top + 2, 1, bottom - top - 1 + leading_seam, light)
    if classic:
        inner_light = palette.midlight()
        painter.fillRect(left + 2, top + 1, rect.width() - 4, 1, inner_light)
        painter.fillRect(left + 1, top + 2, 1, bottom - top - 1 + leading_seam, inner_light)
    painter.fillRect(right - 1, top + 1, 1, 1, dark)
    painter.fillRect(right - 1, top + 2, 1, bottom - top - 1 + seam // 2, shadow)
    painter.fillRect(right, top + 2, 1, bottom - top - 1 + seam // 2, dark)


def paint_tab_caption(painter, rect, palette, caption, enabled=True):
    """The caption centred in the tab's padding, one column right of it (the originals' bitmap font's side bearing)."""
    metrics = painter.fontMetrics()
    left = rect.left() + TAB_PADDING + 1 + (rect.width() - TAB_PADDING * 2 - metrics.horizontalAdvance(caption)) // 2
    painter.setPen((palette.windowText() if enabled else palette.mid()).color())
    painter.drawText(left, rect.top() + TAB_CAPTION_TOP + metrics.ascent(), caption)


def tab_rects(option, rect=None):
    """(shape rect, caption rect) for Qt's tab: the first and last tab carry the inset to the page frame, an
    unselected tab starts 2 rows down and ends above the page frame, the selected one spreads over its neighbours."""
    first = option.position in (option.TabPosition.Beginning, option.TabPosition.OnlyOneTab)
    last = option.position in (option.TabPosition.End, option.TabPosition.OnlyOneTab)
    rect = option.rect if rect is None else rect
    base = rect.adjusted(TAB_INSET if first else 0, 0, -TAB_INSET if last else 0, -TAB_SEAM)
    if option.state & QStyle.State_Selected:
        return base.adjusted(-TAB_SPREAD, 0, TAB_SPREAD, 0), base
    return base.adjusted(0, TAB_RISE, 0, 0), base.adjusted(0, TAB_RISE, 0, 0)


TAB_PADDING_120 = 11
TOOLBAR_CAPTION_TOP_120 = 17
# Measured on the 120 DPI toolbar: a captioned button is its caption plus 10 pixels, at least 38 wide.
TOOLBAR_BUTTON_PADDING_120, TOOLBAR_BUTTON_MINIMUM_120 = 10, 38


def native_toolbar_caption_left_120(button, metrics, to_device):
    """The device column where Windows starts this toolbar button's caption, laying the row out in device pixels."""
    captioned = [sibling for sibling in button.parentWidget().findChildren(QToolButton) if sibling.isVisible()]
    row = sorted(captioned, key=lambda sibling: sibling.x())
    advances = [metrics.horizontalAdvance(sibling.text().replace("&", "")) for sibling in row[: row.index(button) + 1]]
    widths = [max(advance + TOOLBAR_BUTTON_PADDING_120, TOOLBAR_BUTTON_MINIMUM_120) for advance in advances]
    row_left = floor(to_device.map(QPointF(row[0].x() - button.x(), 0)).x() + 0.5)
    return row_left + sum(widths[:-1]) + (widths[-1] - advances[-1]) // 2


def trim_document_margin(target, margin=1):
    """A Win32 multi-line edit control starts its text three pixels inside its outer edge: one past the classic
    two-pixel frame, where Qt's document keeps four."""
    text_area = isinstance(target, (QPlainTextEdit, QTextEdit))
    if text_area and target.document().documentMargin() == 4:
        target.document().setDocumentMargin(margin)


def captioned_toolbar_button(option, widget):
    """A toolbar button that shows its caption under its image, as a Win32 toolbar with text labels does."""
    return (
        widget is not None
        and isinstance(widget.parentWidget(), QToolBar)
        and option.toolButtonStyle == Qt.ToolButtonTextUnderIcon
        and option.arrowType == Qt.NoArrow
        and not option.icon.isNull()
        and bool(option.text)
    )


def paint_toolbar_image(style, painter, option, rect):
    enabled = bool(option.state & QStyle.State_Enabled)
    hovered = QIcon.Mode.Active if option.state & QStyle.State_MouseOver else QIcon.Mode.Normal
    state = QIcon.State.On if option.state & QStyle.State_On else QIcon.State.Off
    pixmap = option.icon.pixmap(
        option.iconSize, painter.device().devicePixelRatioF(), hovered if enabled else QIcon.Mode.Disabled, state
    )
    image_row = QRect(rect.left(), rect.top() + 1, rect.width(), option.iconSize.height())
    style.drawItemPixmap(painter, image_row, Qt.AlignCenter, pixmap)


def paint_toolbar_caption_120(painter, option, rect, button, top=TOOLBAR_CAPTION_TOP_120):
    """A toolbar button's caption where Windows puts it at 120 DPI: Qt's logical row lands it five pixels low."""
    to_device = painter.deviceTransform()
    area_left = floor(to_device.map(QPointF(rect.left(), 0)).x() + 0.5)
    begin_device_pixel_paint(painter, rect)
    painter.setFont(device_grid_font(painter.font(), 1.25))
    metrics = painter.fontMetrics()
    caption = option.text.replace("&", "")
    left = native_toolbar_caption_left_120(button, metrics, to_device) - area_left
    baseline = top + metrics.ascent()
    enabled = option.state & QStyle.State_Enabled
    if not enabled:
        painter.setPen(option.palette.light().color())
        painter.drawText(left + 1, baseline + 1, caption)
    painter.setPen((option.palette.buttonText() if enabled else option.palette.dark()).color())
    painter.drawText(left, baseline, caption)
    painter.restore()


# Device pixels Windows leaves on each side of a menu bar title at 120 DPI.
MENU_TITLE_PADDING_120 = 8


# Windows 2000 and XP hint Tahoma's 8 points up to 14 pixels at 120 DPI.
NT_MENU_TITLE_PIXELS_120 = 14


def without_mnemonic(text):
    return text.replace("&&", "\0").replace("&", "").replace("\0", "&")


def nt_menu_title_font_120(font):
    """Tahoma as Windows 2000 and XP draw a menu bar title at 120 DPI: fully hinted, in whole device pixels."""
    hinted = QFont(font)
    hinted.setPixelSize(NT_MENU_TITLE_PIXELS_120)
    font_rendering(hinted, QFont.NoAntialias)
    hinted.setHintingPreference(QFont.PreferFullHinting)
    return hinted


def menu_title_advance_120(look, text, font):
    if look == "1998":
        return win9x_bitmap_text(text, font, 1.25)[1]
    return QFontMetrics(nt_menu_title_font_120(font)).horizontalAdvance(without_mnemonic(text))


def native_menu_title_left_120(look, bar, item, font):
    """Where Windows starts a menu bar title at 120 DPI, in device pixels from the bar's left edge."""
    actions = bar.actions()
    before = actions[: actions.index(bar.actionAt(item.center()))]
    widths = [menu_title_advance_120(look, action.text(), font) + 2 * MENU_TITLE_PADDING_120 for action in before]
    return MENU_TITLE_PADDING_120 + sum(widths)


def native_tab_span_120(bar, tab, painted, to_device):
    """Lay the tab out in device pixels as Windows does at 120 DPI: Qt's logical widths round a pixel wide."""
    metrics = QFontMetrics(device_grid_font(bar.font(), 1.25))
    index = bar.tabAt(tab.center())
    widths = [metrics.horizontalAdvance(bar.tabText(position)) + TAB_PADDING_120 for position in range(index + 1)]
    first, last = index == 0, index == bar.count() - 1
    left = TAB_INSET * (not first) + sum(widths[:-1])
    width = widths[-1] + TAB_INSET * (first + last)
    bar_left, tab_left = (floor(to_device.map(QPointF(edge, 0)).x() + 0.5) for edge in (0, tab.left()))
    return QRect(left - (tab_left - bar_left), painted.top(), width, painted.height())


# A tree at 120 DPI in device pixels: 19 per level, 18 per row, a label 4 wider than its text.
TREE_INDENT_120, TREE_ROW_120, TREE_LABEL_PADDING_120 = 19, 18, 4
# XP's tree starts 3 pixels further in.
TREE_LEFT_MARGIN_120 = {"2001": 3}
# XP starts a tree three pixels further in at 96 DPI as well, and a report row's first cell two.
TREE_LEFT_MARGIN_96 = {"2001": 3}
REPORT_FIRST_CELL_INDENT_96 = {"2001": 3}
# XP ends a root's connector under its expander box: a single pixel shows before it.
TREE_ROOT_CONNECTOR_SHIFT = {"2001": -7}
# Qt lays rows and levels out in whole logical pixels: the nearest to 18 and 19 device pixels at 125%.
TREE_ROW_LOGICAL_120, TREE_INDENT_LOGICAL_120 = 14, 15


def tree_row_top_120(row):
    return floor(row.top() * 1.25 + 0.5)


def begin_tree_device_paint_120(painter, tree, look):
    """Paint a tree's viewport in device pixels from where Windows starts it: Qt puts it half a pixel further in."""
    to_device = painter.deviceTransform()
    inset = tree.viewport().pos()
    frame = to_device.map(QPointF(-inset.x(), -inset.y()))
    left = floor(inset.x() * 1.25) + TREE_LEFT_MARGIN_120.get(look, 0)
    corner = QPointF(floor(frame.x() + 0.5) + left, floor(frame.y() + 0.5) + floor(inset.y() * 1.25))
    painter.save()
    painter.translate(to_device.inverted()[0].map(corner))
    painter.scale(1 / to_device.m11(), 1 / to_device.m22())


def lower_line_edit_text(painter, widget):
    """QLineEdit draws its text with the painter its panel was drawn with. At 120 DPI the native text row of a
    framed field lies between two logical rows, so the half device row that reaches it is left on the painter."""
    scale = painter.deviceTransform().m11()
    if isinstance(widget, QLineEdit) and widget.hasFrame() and scale == 1.25:
        painter.translate(0, 0.5 / scale)


def align_spin_editor(painter, widget):
    transform = painter.deviceTransform()
    if (
        transform.m11() != 1.25
        or not isinstance(widget, QLineEdit)
        or not isinstance(widget.parentWidget(), QAbstractSpinBox)
    ):
        return
    origin = transform.map(QPointF(-widget.x(), 0)).x()
    painter.translate((floor(origin + 0.5) - origin) / transform.m11(), 0)


def paint_focus_dots(painter, frame, colour, corner_dot=False):
    """Windows' focus rectangle: every other device pixel round the frame, starting on or beside its corner."""
    scale = painter.deviceTransform().m11()
    left, top = round(frame.left() * scale), round(frame.top() * scale)
    right, bottom = round(frame.right() * scale) - 1, round(frame.bottom() * scale) - 1
    edge = [(x, y) for y in (top, bottom) for x in range(left, right + 1)]
    edge += [(x, y) for x in (left, right) for y in range(top + 1, bottom)]
    for x, y in edge:
        if (x - left + y - top) % 2 != corner_dot:
            painter.fillRect(QRectF(x / scale, y / scale, 1 / scale, 1 / scale), colour)


def inverted_colour(colour):
    return QColor(255 - colour.red(), 255 - colour.green(), 255 - colour.blue())


def begin_device_pixel_paint(painter, rect):
    """Paint on the real device grid, anchored to a snapped rectangle."""
    transform = painter.deviceTransform()
    bounds = transform.mapRect(QRectF(rect))
    left, top, right, bottom = (floor(edge + 0.5) for edge in bounds.getCoords())
    painter.save()
    painter.translate(transform.inverted()[0].map(QPointF(left, top)))
    painter.scale(1 / transform.m11(), 1 / transform.m22())
    return QRect(0, 0, right - left, bottom - top)


def paint_etched_separator(painter, rect, shade, highlight):
    """Paint the two independent etched strokes without fractional blending."""
    device = begin_device_pixel_paint(painter, rect)
    top = max(0, (device.height() - 2) // 2)
    width = device.width()
    if width > 0 and device.height() > 0:
        painter.fillRect(0, top, width - 1, 1, shade)
        painter.fillRect(width - 1, top, 1, 1, highlight)
        if top + 1 < device.height():
            painter.fillRect(0, top + 1, width, 1, highlight)
    painter.restore()


def aero_edit_edge_colors(state):
    if not state & QStyle.State_Enabled:
        return ("#afafaf",) * 4
    if state & QStyle.State_HasFocus:
        return ("#3d7bad", "#a4c9e3", "#b7d9ed", "#b5cfe7")
    if state & QStyle.State_MouseOver:
        return ("#5794bf", "#b7d5ea", "#c7e2f1", "#c5daed")
    return ("#abadb3", "#dbdfe6", "#e3e9ef", "#e2e3ea")


def paint_aero_edit_frame(painter, option, fill=None):
    cells = begin_device_pixel_paint(painter, option.rect)
    painter.setRenderHint(QPainter.Antialiasing)
    outline = QRectF(cells).adjusted(0.5, 0.5, -0.5, -0.5)
    radius = max(0, min(1.5, outline.width() / 2, outline.height() / 2))
    painter.setPen(Qt.NoPen)
    painter.setBrush(Qt.white)
    painter.drawRoundedRect(outline, radius, radius)
    painter.setRenderHint(QPainter.Antialiasing, False)
    painter.fillRect(cells.adjusted(2, 2, -2, -2), option.palette.base() if fill is None else fill)
    painter.setBrush(Qt.NoBrush)
    painter.translate(outline.topLeft())
    for length, color in zip((outline.width(), outline.height()) * 2, aero_edit_edge_colors(option.state), strict=True):
        painter.setPen(QPen(QColor(color), 1, Qt.SolidLine, Qt.FlatCap))
        painter.setRenderHint(QPainter.Antialiasing, False)
        painter.drawLine(QPointF(radius, 0), QPointF(length - radius, 0))
        corner = QPainterPath(QPointF(length - radius, 0))
        corner.quadTo(length, 0, length, radius)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.drawPath(corner)
        painter.translate(length, 0)
        painter.rotate(90)
    painter.restore()


AERO_SILVER_RIM = ("#fcfcfc", "#f3f3f3")
AERO_SILVER_FACE = ("#f2f2f2", "#ebebeb", "#dddddd", "#cfcfcf")
AERO_DISABLED_BORDER, AERO_DISABLED_RIM, AERO_DISABLED_FACE = "#adb2b5", "#fcfcfc", "#f4f4f4"


def aero_surface_gradient(bounds, stops):
    gradient = QLinearGradient(0, bounds.top() + 0.5, 0, bounds.top() + bounds.height() - 0.5)
    gradient.setStops([(position, QColor(color)) for position, color in stops])
    return gradient


def aero_progress_face_stops(stops):
    from itertools import groupby

    interior = stops[1:-1]
    first, last = interior[0][0], interior[-1][0]
    # Repeated theme stops describe the boundary between the two reflected surfaces.
    offsets_by_count = {1: (0,), 2: (-0.02, 0.02)}
    for at, group in groupby(interior, key=lambda stop: stop[0]):
        colors = tuple(color for _, color in group)
        center = (at - first) / (last - first)
        yield from zip((center + offset for offset in offsets_by_count[len(colors)]), colors, strict=True)


def paint_aero_progress_layer(painter, bounds, stops, shade, edge):
    if bounds.isEmpty():
        return
    path = QPainterPath()
    path.addRoundedRect(bounds, 2, 2)
    rim = ((0, stops[0][1]), (1, stops[-1][1]))
    painter.fillPath(path, aero_surface_gradient(bounds, rim))
    painter.save()
    painter.setClipPath(path, Qt.IntersectClip)
    face = bounds.adjusted(0, 1, 0, -1)
    painter.fillRect(face, aero_surface_gradient(face, aero_progress_face_stops(stops)))
    cap = min(shade[0], bounds.width() / 2)
    opacity = [(position, QColor.fromRgbF(0, 0, 0, alpha)) for position, alpha in shade[1]]
    ends = ((bounds.left(), 1), (bounds.right(), -1))
    painter.save()
    painter.setCompositionMode(QPainter.CompositionMode_Overlay)
    for start, direction in ends:
        shadow = QLinearGradient(start, 0, start + direction * cap, 0)
        shadow.setStops(opacity)
        end = QRectF(min(start, start + direction * cap), bounds.top(), cap, bounds.height())
        painter.fillRect(end, shadow)
    painter.restore()
    edge_gradient = aero_surface_gradient(bounds, edge)
    for start in (bounds.left(), bounds.right() - 1):
        painter.fillRect(QRectF(start, bounds.top(), 1, bounds.height()), edge_gradient)
    painter.restore()


def paint_aero_progress(painter, width, height, fraction, inverted, horizontal):
    from aero_progress import (
        FILL,
        FILL_EDGE,
        FILL_SHADE,
        FRAME,
        TROUGH,
        TROUGH_EDGE,
        TROUGH_SHADE,
        VERTICAL_FILL,
        VERTICAL_TROUGH,
    )

    frame = QRectF(0, 0, width, height)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(aero_surface_gradient(frame, FRAME))
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(frame, 3, 3)
    trough = frame.adjusted(1, 1, -1, -1)
    paint_aero_progress_layer(painter, trough, TROUGH if horizontal else VERTICAL_TROUGH, TROUGH_SHADE, TROUGH_EDGE)
    span = round(trough.width() * max(0, min(1, fraction)))
    fill = QRectF(trough)
    fill.setWidth(span)
    if inverted:
        fill.moveRight(trough.right())
    paint_aero_progress_layer(painter, fill, FILL if horizontal else VERTICAL_FILL, FILL_SHADE, FILL_EDGE)


def paint_aero_menu_bar(painter, bar, area):
    painter.save()
    painter.setClipRect(area, Qt.IntersectClip)
    bounds = begin_device_pixel_paint(painter, bar.rect())
    face = bounds.adjusted(0, 0, 0, -1)
    stops = (
        (0, "#fefeff"),
        (0.30, "#e5eaf5"),
        (1 / 3, "#d3daed"),
        (0.48, "#d3daed"),
        (1, "#e1e6f6"),
    )
    painter.fillRect(face, aero_surface_gradient(face, stops))
    painter.setPen(QColor(255, 255, 255, 128))
    painter.drawLine(face.topLeft(), face.bottomLeft())
    painter.drawLine(face.topRight(), face.bottomRight())
    painter.setPen(QColor("#b6bccc"))
    painter.drawLine(bounds.bottomLeft(), bounds.bottomRight())
    painter.restore()
    painter.restore()


def aero_button_colors(option):
    if not option.state & QStyle.State_Enabled:
        return AERO_DISABLED_BORDER, (AERO_DISABLED_RIM,) * 2, (AERO_DISABLED_FACE,) * 4
    if option.state & (QStyle.State_Sunken | QStyle.State_On):
        return "#2c628b", ("#9eb0ba", "#68b3db"), ("#e5f4fc", "#c4e5f6", "#98d1ef", "#6db6dd")
    if option.state & QStyle.State_MouseOver:
        return "#3c7fb1", ("#fafdfe", "#e8f5fc"), ("#eaf6fd", "#d9f0fc", "#bee6fd", "#a7d9f5")
    if option.features & QStyleOptionButton.DefaultButton:
        return "#3c7fb1", ("#40d7fc", "#35cef4"), ("#f0f3f5", "#e9eef1", "#d7e1e7", "#c8d5dd")
    return "#707070", AERO_SILVER_RIM, AERO_SILVER_FACE


def paint_aero_button_bevel(painter, option, *, inset=True):
    scale = painter.deviceTransform().m11()
    stroke = max(1, round(scale / 1.5))
    margin = stroke if inset else 0
    outer = QRectF(begin_device_pixel_paint(painter, option.rect)).adjusted(margin, margin, -margin, -margin)
    rim = outer.adjusted(stroke, stroke, -stroke, -stroke)
    face = rim.adjusted(stroke, stroke, -stroke, -stroke)
    border_color, rim_colors, face_colors = aero_button_colors(option)
    rim_gradient = aero_surface_gradient(rim, ((0, rim_colors[0]), (1, rim_colors[1])))
    layers = [(outer, 2 * scale, QColor(border_color)), (rim, scale, rim_gradient)]
    if (
        option.features & QStyleOptionButton.DefaultButton
        and option.state & QStyle.State_Enabled
        and not option.state & (QStyle.State_MouseOver | QStyle.State_Sunken | QStyle.State_On)
    ):
        halo = aero_surface_gradient(face, ((0, "#d2eef6"), (1, "#b0d1dc")))
        layers.append((face, scale, halo))
        face = face.adjusted(stroke, stroke, -stroke, -stroke)
    pressed = option.state & (QStyle.State_Sunken | QStyle.State_On)
    shift = min(0.25, stroke / max(1, face.height() - 1))
    if scale == 1 and outer.height() == 21:
        # SP1 splits the two reflections between the middle row and its neighbour.
        shift /= 2
    center = 0.5 + shift if pressed else 0.5 - shift
    positions = (0, center - 0.03, center + 0.03, 1)
    layers.append((face, scale / 2, aero_surface_gradient(face, zip(positions, face_colors, strict=True))))
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    for bounds, radius, brush in layers:
        painter.setBrush(brush)
        painter.drawRoundedRect(bounds, radius, radius)
    painter.restore()


def aero_slider_rect(option, part):
    horizontal = option.orientation == Qt.Horizontal
    size = option.rect.size() if horizontal else option.rect.size().transposed()
    inset = min(7, size.width() // 2)
    span = size.width() - 2 * inset
    width = min(10, span)
    height = min(19, size.height())
    top = min(1, size.height() - height)
    travel = QStyle.sliderPositionFromValue(
        option.minimum, option.maximum, option.sliderPosition, span - width, option.upsideDown
    )
    rect = QRect(inset + travel, top, width, height)
    if part == QStyle.SC_SliderGroove:
        depth = min(4, height)
        rect = QRect(inset, top + (height - depth) // 2, span, depth)
    if not horizontal:
        rect = QRect(rect.top(), rect.left(), rect.height(), rect.width())
    return rect.translated(option.rect.topLeft())


def paint_disabled_aero_slider_handle(painter, rect, orientation):
    bounds = begin_device_pixel_paint(painter, rect)
    size = bounds.size()
    if orientation == Qt.Vertical:
        painter.setTransform(QTransform(0, 1, 1, 0, 0, 0), True)
        size.transpose()
    outline = QRectF(0, 0, size.width(), size.height()).adjusted(1.5, 1.5, -1.5, -1.5)
    tip_depth = min(outline.width() / 2, outline.height() / 2)
    shoulder = outline.bottom() - tip_depth
    shape = QPolygonF(
        [
            outline.topLeft(),
            outline.topRight(),
            QPointF(outline.right(), shoulder),
            QPointF(outline.center().x(), outline.bottom()),
            QPointF(outline.left(), shoulder),
        ]
    )
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(QColor(AERO_DISABLED_FACE))
    for thickness, color in ((3, AERO_DISABLED_BORDER), (1, AERO_DISABLED_RIM)):
        painter.setPen(QPen(QColor(color), thickness, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPolygon(shape)
    painter.restore()


def aero_down_arrow(half_width):
    return QPolygonF(
        [QPointF(-half_width, -half_width / 2), QPointF(half_width, -half_width / 2), QPointF(0, half_width / 2)]
    )


def paint_aero_spin_arrow(painter, rect, down, enabled):
    painter.fillRect(rect, QColor("#abadb3" if enabled else "#bfbfbf"))
    rim = rect.adjusted(1, 1, -1, -1)
    painter.fillRect(rim, QColor("#eeeeee"))
    if enabled:
        paint_aero_silver_face(painter, rim, (0, 0.45, 0.55, 1))
    half_width = min(rect.width() / 4, rect.height() / 3)
    painter.save()
    painter.translate(QRectF(rect).center())
    painter.scale(1, 1 if down else -1)
    ink = QLinearGradient(0, -half_width / 2, 0, half_width / 2)
    ink.setColorAt(0, QColor("#323232" if enabled else "#c3c3c5"))
    ink.setColorAt(1, QColor("#010101" if enabled else "#80838a"))
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(ink)
    painter.setPen(Qt.NoPen)
    painter.drawPolygon(aero_down_arrow(half_width))
    painter.restore()


def paint_aero_branch(painter, option):
    scale = painter.deviceTransform().m11()
    bounds = begin_device_pixel_paint(painter, option.rect)
    center = QPoint(bounds.width() // 2, bounds.height() // 2)
    item = bool(option.state & QStyle.State_Item)
    children = bool(option.state & QStyle.State_Children)
    painter.setPen(QPen(QColor("#6d6d6d"), 1, Qt.DotLine, Qt.FlatCap))
    if item and (not children or option.rect.top() > 0):
        painter.drawLine(center.x(), 0, center.x(), center.y())
    if option.state & QStyle.State_Sibling:
        top = center.y() if item else 0
        painter.drawLine(center.x(), top, center.x(), bounds.bottom())
    if item:
        end = bounds.left() if option.direction == Qt.RightToLeft else bounds.right()
        painter.drawLine(center, QPoint(end, center.y()))
    if not children:
        painter.restore()
        return
    radius = min(round(4 * scale), bounds.width() // 2, bounds.height() // 2)
    box = QRect(center.x() - radius, center.y() - radius, 2 * radius + 1, 2 * radius + 1)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QColor("#919191"))
    painter.setBrush(aero_surface_gradient(box, ((0, "#fcfcfc"), (0.45, "#fbfcfc"), (1, "#e3e3e3"))))
    painter.drawRoundedRect(QRectF(box).adjusted(0.5, 0.5, -0.5, -0.5), 1, 1)
    painter.setRenderHint(QPainter.Antialiasing, False)
    painter.setPen(QColor("#4b63a7"))
    arm = max(0, radius - round(scale))
    painter.drawLine(center - QPoint(arm, 0), center + QPoint(arm, 0))
    if not option.state & QStyle.State_Open:
        painter.drawLine(center - QPoint(0, arm), center + QPoint(0, arm))
    painter.restore()


def paint_aero_silver_face(painter, rim, positions, bottom_inset=1):
    painter.fillRect(rim, aero_surface_gradient(rim, zip((0, 1), AERO_SILVER_RIM, strict=True)))
    face = rim.adjusted(1, 1, -1, -bottom_inset)
    painter.fillRect(face, aero_surface_gradient(face, zip(positions, AERO_SILVER_FACE, strict=True)))


def paint_aero_scroll_arrow(painter, area, direction, enabled, active, state):
    from aero_scrollbar import arrow_svg
    from PySide6.QtSvg import QSvgRenderer

    size = min(12, area.width(), area.height())
    if size <= 0:
        return
    if direction == "left" and enabled:
        painter.fillRect(area, QColor(0, 0, 0, 4))
    if direction in ("right", "down"):
        extent = QRectF(area)
        end = extent.topRight() if direction == "right" else extent.bottomLeft()
        shine = QLinearGradient(extent.topLeft(), end)
        shine.setColorAt(0, Qt.transparent)
        shine.setColorAt(0.66, QColor(255, 255, 255, 12))
        shine.setColorAt(1, QColor(255, 255, 255, 96))
        painter.fillRect(extent, shine)
    if active:
        painter.fillRect(area, QColor("#b8d5eb" if state & QStyle.State_Sunken else "#dcebf6"))
    glyph = QRectF(0, 0, size, size)
    glyph.moveCenter(QRectF(area).center())
    QSvgRenderer(arrow_svg(direction, not enabled).encode()).render(painter, glyph)


def paint_aero_tab_shape(painter, option):
    inset = max(1, round(painter.deviceTransform().m11()))
    bounds = begin_device_pixel_paint(painter, option.rect)
    if option.state & QStyle.State_Selected:
        painter.fillRect(bounds, QColor("#898c95"))
        painter.fillRect(bounds.adjusted(1, 1, -1, 0), option.palette.base())
        painter.restore()
        return
    first = option.position in (option.TabPosition.Beginning, option.TabPosition.OnlyOneTab)
    shape = bounds.adjusted(inset if first else 0, inset, 0, 0)
    shape = QStyle.visualRect(option.direction, bounds, shape)
    painter.fillRect(shape, QColor("#898c95"))
    paint_aero_silver_face(painter, shape.adjusted(1, 1, -1, 0), (0, 1 / 3, 0.40, 1), bottom_inset=0)
    painter.restore()


def paint_aero_header(element, option, painter):
    bevel = max(1, round(painter.deviceTransform().m22()))
    bounds = begin_device_pixel_paint(painter, option.rect)
    face = bounds.adjusted(0, 0, 0, -bevel)
    gloss = ((0, "#ffffff"), (0.36, "#ffffff"), (0.40, "#f7f8fa"), (0.52, "#f7f8fa"), (1, "#f1f2f4"))
    painter.fillRect(bounds, QColor("#fbfbfb"))
    painter.fillRect(face, aero_surface_gradient(face, gloss))
    if element == QStyle.CE_HeaderSection:
        side = bounds.left() if option.direction == Qt.RightToLeft else bounds.right()
        painter.setPen(QColor("#f2f2f2"))
        painter.drawLine(side, face.top(), side, face.bottom())
    painter.setPen(QColor("#d5d5d5"))
    painter.drawLine(bounds.left(), face.bottom() + 1, bounds.right(), face.bottom() + 1)
    painter.restore()


def selected_aero_list_row(widget, option):
    return (
        isinstance(widget, QListView)
        and widget.viewMode() == QListView.ListMode
        and bool(option.state & QStyle.State_Selected)
    )


def single_line_aero_item(option):
    extra_content = (
        QStyleOptionViewItem.HasCheckIndicator | QStyleOptionViewItem.HasDecoration | QStyleOptionViewItem.WrapText
    )
    return bool(
        option.features & QStyleOptionViewItem.HasDisplay
        and not option.features & extra_content
        and option.text.splitlines() == [option.text]
    )


class AeroDeviceStyle(QProxyStyle):
    """Aero control geometry and device-aligned painting over the active Qt style."""

    def polish(self, target):
        result = super().polish(target)
        if isinstance(target, (QPlainTextEdit, QTextEdit)):
            trim_document_margin(target, 0)
            palette = target.palette()
            palette.setColor(QPalette.Disabled, QPalette.Base, QColor("#f0f0f0"))
            palette.setColor(QPalette.Disabled, QPalette.Text, QColor("#6d6d6d"))
            target.setPalette(palette)
        return result

    def subElementRect(self, element, option, widget=None):
        if element == QStyle.SE_LineEditContents and isinstance(widget, QLineEdit) and widget.hasFrame():
            field = option.rect.adjusted(0, 2, 0, -2)
            margins = widget.textMargins()
            line_height = option.fontMetrics.height() + 1 + margins.top() + margins.bottom()
            field.setHeight(max(0, min(field.height(), line_height)))
            return field
        return super().subElementRect(element, option, widget)

    def sizeFromContents(self, contents, option, size, widget=None):
        if (
            contents == QStyle.CT_ToolButton
            and option.toolButtonStyle == Qt.ToolButtonTextUnderIcon
            and isinstance(widget, QToolButton)
            and isinstance(widget.parentWidget(), QToolBar)
            and not widget.menu()
        ):
            return size
        if contents == QStyle.CT_TabBarTab and option.shape == QTabBar.RoundedNorth:
            return size
        hint = super().sizeFromContents(contents, option, size, widget)
        if (
            contents == QStyle.CT_ItemViewItem
            and isinstance(widget, (QTreeView, QListView))
            and single_line_aero_item(option)
        ):
            hint.setHeight(max(size.height(), option.fontMetrics.height()))
        if (
            contents == QStyle.CT_HeaderSection
            and option.orientation == Qt.Horizontal
            and option.icon.isNull()
            and option.sortIndicator == QStyleOptionHeader.None_
        ):
            hint.setHeight(max(size.height(), option.fontMetrics.height() + 2))
        return hint

    def pixelMetric(self, metric, option=None, widget=None):
        if metric == QStyle.PM_TreeViewIndentation and isinstance(widget, QTreeView):
            return 14
        if (
            metric == QStyle.PM_TabBarTabHSpace
            and isinstance(widget, QTabBar)
            and widget.shape() == QTabBar.RoundedNorth
        ):
            return 8
        if (
            metric == QStyle.PM_TabBarTabVSpace
            and isinstance(widget, QTabBar)
            and widget.shape() == QTabBar.RoundedNorth
        ):
            return 2
        if (
            metric == QStyle.PM_DefaultFrameWidth
            and isinstance(widget, QAbstractItemView)
            and widget.frameShape() == QFrame.StyledPanel
        ):
            return 1
        if metric == QStyle.PM_DefaultFrameWidth and isinstance(widget, (QPlainTextEdit, QTextEdit)):
            return 2
        if isinstance(widget, QToolBar) and metric in (
            QStyle.PM_ToolBarFrameWidth,
            QStyle.PM_ToolBarItemMargin,
            QStyle.PM_ToolBarItemSpacing,
        ):
            return 0
        if widget is not None and abs(widget.devicePixelRatioF() - 1.5) < 0.001:
            if metric == QStyle.PM_ScrollBarExtent:
                return 18
            if metric == QStyle.PM_ScrollBarSliderMin:
                return 16
        return super().pixelMetric(metric, option, widget)

    @staticmethod
    def native_scrollbar_geometry(widget):
        return widget is not None and abs(widget.devicePixelRatioF() - 1.5) < 0.001

    def subControlRect(self, control, option, part, widget=None):
        if control == QStyle.CC_ComboBox and part == QStyle.SC_ComboBoxArrow and not option.editable:
            extent = min(option.rect.width(), self.pixelMetric(QStyle.PM_ScrollBarExtent, option, widget))
            arrow = QRect(option.rect)
            arrow.setLeft(arrow.right() + 1 - extent)
            return QStyle.visualRect(option.direction, option.rect, arrow)
        if (
            control == QStyle.CC_GroupBox
            and part == QStyle.SC_GroupBoxLabel
            and not option.subControls & QStyle.SC_GroupBoxCheckBox
            and option.textAlignment & Qt.AlignLeft
        ):
            label = super().subControlRect(control, option, part, widget)
            label.moveLeft(option.rect.left() + 6)
            return QStyle.visualRect(option.direction, option.rect, label)
        if (
            control == QStyle.CC_Slider
            and option.tickPosition == QSlider.NoTicks
            and part in (QStyle.SC_SliderHandle, QStyle.SC_SliderGroove)
        ):
            return aero_slider_rect(option, part)
        if control != QStyle.CC_ScrollBar or not self.native_scrollbar_geometry(widget):
            return super().subControlRect(control, option, part, widget)
        from aero_scrollbar import scrollbar_parts

        horizontal = option.orientation == Qt.Horizontal
        length, cross = (
            (option.rect.width(), option.rect.height()) if horizontal else (option.rect.height(), option.rect.width())
        )
        inverted = option.upsideDown != (horizontal and option.direction == Qt.RightToLeft)
        parts = scrollbar_parts(
            length, cross, option.minimum, option.maximum, option.pageStep, option.sliderPosition, inverted
        )
        names = {
            QStyle.SC_ScrollBarSubLine: "sub_line",
            QStyle.SC_ScrollBarAddLine: "add_line",
            QStyle.SC_ScrollBarSubPage: "sub_page",
            QStyle.SC_ScrollBarAddPage: "add_page",
            QStyle.SC_ScrollBarSlider: "slider",
            QStyle.SC_ScrollBarGroove: "groove",
        }
        if part not in names:
            return super().subControlRect(control, option, part, widget)
        start, span = parts[names[part]]
        rect = QRect(start, 0, span, cross) if horizontal else QRect(0, start, cross, span)
        return rect.translated(option.rect.topLeft())

    def hitTestComplexControl(self, control, option, position, widget=None):
        if control == QStyle.CC_Slider and option.tickPosition == QSlider.NoTicks and option.rect.contains(position):
            handle = aero_slider_rect(option, QStyle.SC_SliderHandle)
            return QStyle.SC_SliderHandle if handle.contains(position) else QStyle.SC_SliderGroove
        if control == QStyle.CC_ScrollBar and self.native_scrollbar_geometry(widget):
            for part in (
                QStyle.SC_ScrollBarSubLine,
                QStyle.SC_ScrollBarAddLine,
                QStyle.SC_ScrollBarSlider,
                QStyle.SC_ScrollBarSubPage,
                QStyle.SC_ScrollBarAddPage,
            ):
                if self.subControlRect(control, option, part, widget).contains(position):
                    return part
            return QStyle.SC_None
        return super().hitTestComplexControl(control, option, position, widget)

    def draw_plain_slider(self, option, painter, widget):
        if option.subControls & QStyle.SC_SliderGroove:
            bounds = begin_device_pixel_paint(painter, aero_slider_rect(option, QStyle.SC_SliderGroove))
            painter.fillRect(bounds, QColor("#fcfcfc"))
            painter.fillRect(bounds.adjusted(0, 0, -1, -1), QColor("#b0b0b0"))
            painter.fillRect(bounds.adjusted(1, 1, -1, -1), QColor("#e7eaea"))
            painter.restore()
        if not option.subControls & QStyle.SC_SliderHandle:
            return
        target = aero_slider_rect(option, QStyle.SC_SliderHandle)
        if not option.state & QStyle.State_Enabled:
            return paint_disabled_aero_slider_handle(painter, target, option.orientation)
        handle = QStyleOptionSlider(option)
        handle.subControls = QStyle.SC_SliderHandle
        if self.baseStyle().objectName().lower() == "fusion":
            return super().drawComplexControl(QStyle.CC_Slider, handle, painter, widget)
        original = self.baseStyle().subControlRect(QStyle.CC_Slider, option, QStyle.SC_SliderHandle, widget)
        if original.isEmpty() or target.isEmpty():
            return
        painter.save()
        painter.translate(target.topLeft())
        painter.scale(target.width() / original.width(), target.height() / original.height())
        painter.translate(-original.topLeft())
        super().drawComplexControl(QStyle.CC_Slider, handle, painter, widget)
        painter.restore()

    def draw_framed_spin_box(self, option, painter, widget):
        control = QStyle.CC_SpinBox
        fill = option.palette.base() if option.state & QStyle.State_Enabled else option.palette.window()
        paint_aero_edit_frame(painter, option, fill)
        if option.buttonSymbols == QAbstractSpinBox.UpDownArrows and not option.state & (
            QStyle.State_MouseOver | QStyle.State_Sunken
        ):
            return self.draw_aero_spin_buttons(option, painter, widget)
        buttons = QStyleOptionSpinBox(option)
        buttons.subControls &= QStyle.SC_SpinBoxUp | QStyle.SC_SpinBoxDown
        buttons.frame = False
        button_region = QRegion(self.subControlRect(control, option, QStyle.SC_SpinBoxUp, widget))
        button_region |= self.subControlRect(control, option, QStyle.SC_SpinBoxDown, widget)
        painter.save()
        painter.setClipRegion(button_region, Qt.IntersectClip)
        super().drawComplexControl(control, buttons, painter, widget)
        painter.restore()

    def draw_aero_spin_buttons(self, option, painter, widget):
        up = self.subControlRect(QStyle.CC_SpinBox, option, QStyle.SC_SpinBoxUp, widget)
        button_width = round(up.width() * painter.deviceTransform().m11())
        bounds = begin_device_pixel_paint(painter, option.rect)
        column = QRect(bounds.width() - button_width - 3, 0, button_width + 3, bounds.height())
        column = column.intersected(bounds)
        buttons = QStyle.visualRect(option.direction, bounds, column.adjusted(1, 2, -2, -2))
        painter.fillRect(QStyle.visualRect(option.direction, bounds, column), QColor("#abadb3"))
        painter.fillRect(QStyle.visualRect(option.direction, bounds, column.adjusted(1, 1, -1, -1)), Qt.white)
        midpoint = buttons.top() + buttons.height() // 2
        upper = QRect(buttons.topLeft(), QPoint(buttons.right(), midpoint - 1))
        lower = QRect(QPoint(buttons.left(), midpoint), buttons.bottomRight())
        if option.subControls & QStyle.SC_SpinBoxUp and not upper.isEmpty():
            paint_aero_spin_arrow(
                painter,
                upper,
                down=False,
                enabled=bool(
                    option.stepEnabled & QAbstractSpinBox.StepUpEnabled and option.state & QStyle.State_Enabled
                ),
            )
        if option.subControls & QStyle.SC_SpinBoxDown and not lower.isEmpty():
            paint_aero_spin_arrow(
                painter,
                lower,
                down=True,
                enabled=bool(
                    option.stepEnabled & QAbstractSpinBox.StepDownEnabled and option.state & QStyle.State_Enabled
                ),
            )
        painter.restore()

    def draw_aero_combo(self, option, painter, widget):
        if option.frame and option.subControls & QStyle.SC_ComboBoxFrame:
            button = QStyleOptionButton()
            button.rect = option.rect
            button.state = option.state
            paint_aero_button_bevel(painter, button, inset=False)
        if not option.subControls & QStyle.SC_ComboBoxArrow:
            return
        arrow = QRectF(self.subControlRect(QStyle.CC_ComboBox, option, QStyle.SC_ComboBoxArrow, widget))
        half_width = min(4, arrow.width() / 2, arrow.height() / 2)
        painter.save()
        painter.translate(arrow.center())
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#010101" if option.state & QStyle.State_Enabled else "#707276"))
        painter.drawPolygon(aero_down_arrow(half_width))
        painter.restore()

    def drawComplexControl(self, control, option, painter, widget=None):
        if control == QStyle.CC_GroupBox and not option.features & QStyleOptionFrame.Flat:
            return QCommonStyle.drawComplexControl(self, control, option, painter, widget)
        if control == QStyle.CC_Slider and option.tickPosition == QSlider.NoTicks:
            return self.draw_plain_slider(option, painter, widget)
        if (
            control == QStyle.CC_ComboBox
            and not option.editable
            and not option.state
            & (QStyle.State_HasFocus | QStyle.State_MouseOver | QStyle.State_On | QStyle.State_Sunken)
        ):
            return self.draw_aero_combo(option, painter, widget)
        if control == QStyle.CC_SpinBox and option.frame and option.subControls & QStyle.SC_SpinBoxFrame:
            return self.draw_framed_spin_box(option, painter, widget)
        if control != QStyle.CC_ScrollBar or abs(painter.deviceTransform().m11() - 1.5) > 0.001:
            return super().drawComplexControl(control, option, painter, widget)
        from aero_scrollbar import thumb_svg, track_stops
        from PySide6.QtSvg import QSvgRenderer

        horizontal = option.orientation == Qt.Horizontal
        enabled = bool(option.state & QStyle.State_Enabled) and option.maximum > option.minimum
        # Paint the same regions used by subControlRect and hit testing.
        rect = option.rect
        if rect.isEmpty():
            return
        track = begin_device_pixel_paint(painter, rect)
        size = track.size()
        if not horizontal:
            painter.setTransform(QTransform(0, 1, 1, 0, 0, 0), True)
            size.transpose()
        surface = QRect(QPoint(), size)
        light, shadow, middle, _, reflection, rim = (color for _, color in track_stops(horizontal))
        outer = ((0, light), (1, rim if horizontal else "#eaeaea"))
        painter.fillRect(surface, aero_surface_gradient(surface, outer))
        interior = surface.adjusted(0, 1, 0, -1)
        stops = ((0, shadow), (0.13, middle), (0.9, middle), (1, reflection if horizontal else "#f2f2f2"))
        painter.fillRect(interior, aero_surface_gradient(interior, stops))
        painter.restore()
        if enabled and option.state & QStyle.State_Sunken:
            pages = (QStyle.SC_ScrollBarSubPage, QStyle.SC_ScrollBarAddPage)
            for page in (part for part in pages if option.activeSubControls & part):
                painter.fillRect(self.subControlRect(control, option, page, widget), QColor("#d8d8d8"))
        reverse = option.upsideDown != (horizontal and option.direction == Qt.RightToLeft)
        directions = ("left", "right") if horizontal else ("up", "down")
        if reverse:
            directions = directions[::-1]
        arrows = zip((QStyle.SC_ScrollBarSubLine, QStyle.SC_ScrollBarAddLine), directions, strict=True)
        visible = ((part, direction) for part, direction in arrows if option.subControls & part)
        for part, direction in visible:
            area = self.subControlRect(control, option, part, widget)
            active = enabled and option.activeSubControls & part and option.state & QStyle.State_MouseOver
            paint_aero_scroll_arrow(painter, area, direction, enabled, active, option.state)
        if not enabled or not option.subControls & QStyle.SC_ScrollBarSlider:
            return
        face = QRectF(self.subControlRect(control, option, QStyle.SC_ScrollBarSlider, widget))
        dx, dy = (0, 0.67) if horizontal else (0.67, 0)
        face.adjust(dx, dy, -dx, -dy)
        if face.width() < 4 or face.height() < 4:
            return
        state = "normal"
        if option.activeSubControls & QStyle.SC_ScrollBarSlider and option.state & QStyle.State_MouseOver:
            state = "pressed" if option.state & QStyle.State_Sunken else "hover"
        QSvgRenderer(thumb_svg(face.width(), face.height(), horizontal, state).encode()).render(painter, face)

    def drawPrimitive(self, element, option, painter, widget=None):
        if element == QStyle.PE_IndicatorBranch and isinstance(widget, QTreeView):
            return paint_aero_branch(painter, option)
        if element == QStyle.PE_FrameTabWidget and option.shape == QTabBar.RoundedNorth:
            transform = painter.deviceTransform()
            selected = transform.mapRect(QRectF(option.selectedTabRect)).toRect()
            pane = transform.mapRect(QRectF(option.rect)).toRect()
            bounds = begin_device_pixel_paint(painter, option.rect)
            painter.fillRect(bounds, Qt.white)
            painter.fillRect(bounds.adjusted(0, 0, -1, -1), QColor("#898c95"))
            painter.fillRect(bounds.adjusted(1, 1, -2, -2), option.palette.base())
            opening = selected.adjusted(1, 0, -1, 1).translated(-pane.topLeft())
            seam = QRect(0, 0, bounds.width(), 1)
            painter.fillRect(opening.intersected(seam), option.palette.base())
            painter.restore()
            return
        if element == QStyle.PE_FrameGroupBox and not option.features & QStyleOptionFrame.Flat:
            scale = painter.deviceTransform().m11()
            bounds = QRectF(begin_device_pixel_paint(painter, option.rect)).adjusted(0.5, 1.5, -0.5, -1.5)
            painter.setBrush(Qt.NoBrush)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(QColor("#d5dfe5"))
            painter.drawRoundedRect(bounds, 3 * scale, 3 * scale)
            painter.setPen(Qt.white)
            painter.drawRoundedRect(bounds.adjusted(1, 1, -1, 1), 3 * scale, 3 * scale)
            painter.restore()
            return
        if element == QStyle.PE_PanelItemViewItem and selected_aero_list_row(widget, option):
            painter.fillRect(option.rect, option.palette.highlight())
            return
        if (
            element == QStyle.PE_FrameStatusBarItem
            and widget is not None
            and isinstance(widget.parentWidget(), QStatusBar)
        ):
            bar = widget.parentWidget()
            frame = option.rect.intersected(bar.rect())
            frame.setTop(bar.rect().top())
            frame.setBottom(bar.rect().bottom())
            bounds = begin_device_pixel_paint(painter, frame)
            edge = bounds.left() if bar.layoutDirection() == Qt.RightToLeft else bounds.right()
            painter.setPen(QColor("#d7d7d7"))
            painter.drawLine(edge, bounds.top() + 2, edge, bounds.bottom() - 1)
            painter.restore()
            return
        if element == QStyle.PE_PanelStatusBar:
            bounds = begin_device_pixel_paint(painter, option.rect)
            painter.fillRect(bounds, Qt.white)
            painter.fillRect(bounds.adjusted(1, 2, -1, -1), QColor("#f1eded"))
            painter.setPen(QColor("#d7d7d7"))
            painter.drawLine(bounds.right(), bounds.top() + 2, bounds.right(), bounds.bottom() - 1)
            painter.setPen(QColor("#919191"))
            painter.drawLine(bounds.topLeft(), bounds.topRight())
            painter.restore()
            return
        if (
            element == QStyle.PE_PanelLineEdit
            and isinstance(widget, QLineEdit)
            and isinstance(widget.parentWidget(), QAbstractSpinBox)
            and widget.parentWidget().hasFrame()
            and not widget.hasFrame()
        ):
            return
        if element == QStyle.PE_PanelLineEdit and isinstance(widget, QLineEdit) and option.lineWidth > 0:
            fill = option.palette.window() if widget.isReadOnly() or not widget.isEnabled() else option.palette.base()
            return paint_aero_edit_frame(painter, option, fill)
        if (
            element == QStyle.PE_Frame
            and isinstance(widget, QAbstractItemView)
            and widget.frameShape() == QFrame.StyledPanel
        ):
            bounds = begin_device_pixel_paint(painter, option.rect)
            painter.fillRect(bounds, QColor("#828790"))
            painter.fillRect(bounds.adjusted(1, 1, -1, -1), option.palette.base())
            painter.restore()
            return
        if element == QStyle.PE_Frame and isinstance(widget, (QPlainTextEdit, QTextEdit)):
            return paint_aero_edit_frame(painter, option)
        return super().drawPrimitive(element, option, painter, widget)

    def drawControl(self, element, option, painter, widget=None):
        if element == QStyle.CE_MenuBarEmptyArea and isinstance(widget, QMenuBar):
            return paint_aero_menu_bar(painter, widget, option.rect)
        if (
            element == QStyle.CE_MenuBarItem
            and isinstance(widget, QMenuBar)
            and option.icon.isNull()
            and not option.state & (QStyle.State_Selected | QStyle.State_Sunken)
        ):
            paint_aero_menu_bar(painter, widget, option.rect)
            show_mnemonic = self.styleHint(QStyle.SH_UnderlineShortcut, option, widget)
            mnemonic = Qt.TextShowMnemonic if show_mnemonic else Qt.TextShowMnemonic | Qt.TextHideMnemonic
            flags = Qt.AlignCenter | mnemonic
            return self.drawItemText(
                painter,
                option.rect,
                flags,
                option.palette,
                bool(option.state & QStyle.State_Enabled),
                option.text,
                QPalette.ButtonText,
            )
        if (
            element == QStyle.CE_TabBarTabShape
            and option.shape == QTabBar.RoundedNorth
            and not option.documentMode
            and not option.state & QStyle.State_MouseOver
        ):
            return paint_aero_tab_shape(painter, option)
        if element == QStyle.CE_Header and option.orientation == Qt.Horizontal:
            return QCommonStyle.drawControl(self, element, option, painter, widget)
        if (
            element in (QStyle.CE_HeaderSection, QStyle.CE_HeaderEmptyArea)
            and isinstance(widget, QHeaderView)
            and widget.orientation() == Qt.Horizontal
            and not option.state & (QStyle.State_Sunken | QStyle.State_MouseOver)
        ):
            return paint_aero_header(element, option, painter)
        if (
            element == QStyle.CE_ItemViewItem
            and isinstance(widget, QTreeView)
            and widget.rootIsDecorated()
            and widget.header().count() == 1
            and not widget.allColumnsShowFocus()
            and not widget.hasFocus()
            and single_line_aero_item(option)
            and option.state & QStyle.State_Selected
        ):
            item = QStyleOptionViewItem(option)
            item.state &= ~QStyle.State_Selected
            width = min(option.rect.width(), option.fontMetrics.horizontalAdvance(option.text) + 4)
            caption = QStyle.alignedRect(
                option.direction, option.displayAlignment, QSize(width, option.rect.height()), option.rect
            )
            painter.fillRect(caption, option.palette.window())
            return QCommonStyle.drawControl(self, element, item, painter, widget)
        if element == QStyle.CE_ItemViewItem and selected_aero_list_row(widget, option):
            return QCommonStyle.drawControl(self, element, option, painter, widget)
        if element == QStyle.CE_PushButton and not option.features & (
            QStyleOptionButton.Flat | QStyleOptionButton.HasMenu
        ):
            return QCommonStyle.drawControl(self, element, option, painter, widget)
        if element == QStyle.CE_PushButtonBevel and not option.features & (
            QStyleOptionButton.Flat | QStyleOptionButton.HasMenu
        ):
            return paint_aero_button_bevel(painter, option)
        if element == QStyle.CE_ToolBar:
            painter.fillRect(option.rect, option.palette.button())
            return
        if (
            element == QStyle.CE_ProgressBar
            and option.maximum > option.minimum
            and abs(painter.deviceTransform().m11() - 1.5) < 0.001
        ):
            rect = begin_device_pixel_paint(painter, option.rect)
            horizontal = (
                widget.orientation() == Qt.Horizontal
                if isinstance(widget, QProgressBar)
                else rect.width() >= rect.height()
            )
            width, height = rect.width(), rect.height()
            if not horizontal:
                painter.translate(0, height)
                painter.rotate(-90)
                width, height = height, width
            fraction = (option.progress - option.minimum) / (option.maximum - option.minimum)
            inverted = option.invertedAppearance
            if horizontal and option.direction == Qt.RightToLeft:
                inverted = not inverted
            if width > 2 and height > 2:
                paint_aero_progress(painter, width, height, fraction, inverted, horizontal)
            painter.restore()
            if option.textVisible:
                super().drawControl(QStyle.CE_ProgressBarLabel, option, painter, widget)
            return
        if (
            element == QStyle.CE_ShapedFrame
            and option.frameShape == QFrame.HLine
            and option.state & QStyle.State_Sunken
        ):
            return paint_etched_separator(painter, option.rect, QColor("#a0a0a0"), QColor("white"))
        return super().drawControl(element, option, painter, widget)


class ClassicStyle(QProxyStyle):
    """Qt's Windows style with the originals' details: a pressed button has a black frame on every side
    and a shadow frame inside it (tests/test_control_panel_components_reference.py); check boxes and radio
    buttons are the 1998 original's bitmaps; a tab's caption keeps its top row; a closed drop-down's field
    is white to its frame (tests/test_qt_controls_reference.py)."""

    PRESSED_PANELS = (QStyle.PE_PanelButtonCommand, QStyle.PE_PanelButtonBevel)
    look = ""
    caption_dpi = "96"

    @property
    def follows_96_dpi_originals(self):
        """The measurements taken from Windows 95 at 96 DPI hold on 98, 2000 and XP Classic at 96 DPI too."""
        return self.look == "1995" or (self.look in CLASSIC_LOOKS and self.caption_dpi != "120")

    def polish(self, target):
        result = super().polish(target)
        if (
            self.look == "2001"
            and isinstance(target, QLineEdit)
            and not isinstance(target.parentWidget(), QAbstractSpinBox)
        ):
            # XP links Tahoma into a field for glyphs its font lacks: the password bullet is one.
            font = target.font()
            font.setFamilies([*font.families(), XP_FIELD_LINKED_FAMILIES[self.caption_dpi]])
            target.setFont(font)
        if self.look in CLASSIC_LOOKS:
            trim_document_margin(target)
        if self.list_at_120_dpi(target):
            target.viewport().installEventFilter(self)
        return result

    def unpolish(self, target):
        if isinstance(target, QListView):
            target.viewport().removeEventFilter(self)
        return super().unpolish(target)

    def eventFilter(self, watched, event):
        if event.type() != QEvent.Paint or event.rect().top() != 0:
            return super().eventFilter(watched, event)
        view = watched.parentWidget()
        if self.list_at_120_dpi(view) and watched is view.viewport():
            view.update(0, 0, view.width(), watched.y())
        return super().eventFilter(watched, event)

    def paint_list_viewport_edge(self, painter, view):
        if not self.list_at_120_dpi(view) or view.viewportMargins().top() != 0:
            return
        viewport = view.viewport()
        index = view.indexAt(QPoint(0, 0))
        if not index.isValid() or view.isWrapping() or view.viewMode() != QListView.ListMode:
            return
        transform = painter.deviceTransform()
        frame = transform.mapRect(QRectF(view.rect())).toRect().adjusted(2, 2, -2, -2)
        viewport_top = floor(transform.map(QPointF(viewport.pos())).y() + 0.5)
        frame.setBottom(viewport_top - 1)
        if frame.isEmpty():
            return
        delegate = view.itemDelegateForIndex(index)
        if delegate is None:
            return
        item = QStyleOptionViewItem()
        view.initViewItemOption(item)
        item.rect = view.visualRect(index)
        if view.selectionModel().isSelected(index):
            item.state |= QStyle.State_Selected
        painter.save()
        edge = transform.inverted()[0].mapRect(QRectF(frame))
        painter.setClipRect(edge, Qt.IntersectClip)
        painter.translate(viewport.x(), edge.top())
        delegate.paint(painter, item, index)
        painter.restore()

    @staticmethod
    @functools.lru_cache(maxsize=64)
    def scaled_indicator(look, radio, state, disabled, face, light, shadow, dark):
        from PySide6.QtSvg import QSvgRenderer

        if radio:
            size, svg = classic_radio_svg(
                look,
                disabled=disabled,
                checked=state == "on",
                colours=(face, shadow, dark, "#ffffff", "#000000"),
                light=light,
                dpi=120,
            )
        else:
            size, svg = classic_checkbox_svg(
                look,
                state,
                disabled,
                dpi=120,
                colours={"face": face, "light": light, "shadow": shadow, "dark": dark},
            )
        # Sample the SVG at the device size before drawing the finished face.
        # Qt SVG otherwise resamples even a 2×2 pattern along device-pixel edges.
        image = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        QSvgRenderer(QByteArray(svg.encode())).render(painter)
        painter.end()
        return image

    def draw_scaled_indicator(self, option, painter, radio):
        state = "mixed" if option.state & QStyle.State_NoChange else "on" if option.state & QStyle.State_On else "off"
        palette = option.palette
        face = self.scaled_indicator(
            self.look,
            radio,
            state,
            not option.state & QStyle.State_Enabled,
            palette.window().color().name(),
            palette.midlight().color().name(),
            palette.dark().color().name(),
            palette.shadow().color().name(),
        )
        size = face.width()
        transform = painter.deviceTransform()
        device_rect = transform.mapRect(QRectF(option.rect))
        inset = int(radio)
        if option.direction == Qt.RightToLeft:
            left = floor(device_rect.right() + 0.5) - size - inset
        else:
            left = floor(device_rect.left() + 0.5) + inset
        # The 12-pixel Classic radio is centered on the device grid. XP
        # Classic's larger 14-pixel face and the square wells keep their
        # separate lower inset.
        labelled_square = not radio and size == 13 and bool(getattr(option, "text", ""))
        lower_inset = 0 if (radio and size == 12) or labelled_square else 1
        top = floor(device_rect.center().y() - size / 2 + lower_inset)
        destination = QRectF(left, top, size, size)
        painter.drawImage(transform.inverted()[0].mapRect(destination), face)

    def indicator_colours(self, option):
        palette = option.palette
        enabled = bool(option.state & QStyle.State_Enabled)
        return {
            "s": palette.dark().color(),
            "K": palette.shadow().color(),
            "l": palette.midlight().color(),
            "W": palette.light().color(),
            "i": palette.base().color() if enabled else palette.window().color(),
            ".": None,
            "mark": palette.text().color() if enabled else palette.dark().color(),
        }

    @staticmethod
    def paint_check_box_focus(painter, option, widget):
        """Black dots tight round the caption: two pixels wider than its advance, two rows taller than its line."""
        metrics = QFontMetrics(widget.font())
        width = metrics.size(Qt.TextShowMnemonic, widget.text()).width()
        frame = QRect(option.rect.left() + 2, 0, width + 2, metrics.height() + 2)
        frame.moveTop((widget.height() - frame.height()) // 2)
        paint_focus_dots(painter, QRectF(frame), Qt.black, corner_dot=True)

    def drawPrimitive(self, element, option, painter, widget=None):
        if element == QStyle.PE_FrameFocusRect and is_drop_down_list(widget):
            return
        if element == QStyle.PE_FrameFocusRect and isinstance(widget, QCheckBox) and widget.property("nativeCaption"):
            self.paint_check_box_focus(painter, option, widget)
            return
        if element == QStyle.PE_FrameFocusRect and self.look in CLASSIC_LOOKS and isinstance(widget, QPushButton):
            # Windows inverts a button's focus dots against its own face, which leaves them black.
            option = QStyleOptionFocusRect(option)
            option.backgroundColor = QColor(Qt.white)
        if element == QStyle.PE_IndicatorBranch:
            option = self.inside_tree_margin(option, widget)
        if element == QStyle.PE_FrameDefaultButton and self.look in CLASSIC_LOOKS:
            # Windows rules the default button in the window frame colour, black where 2000's dark shadow is grey.
            ring = QStyleOptionButton(option)
            ring.palette.setColor(QPalette.Shadow, Qt.black)
            super().drawPrimitive(element, ring, painter, widget)
            return
        if self.tree_at_120_dpi(widget) and self.at_classic_120_dpi(painter):
            if element == QStyle.PE_IndicatorBranch:
                self.paint_tree_branch_120(painter, option, widget)
            if element in (QStyle.PE_IndicatorBranch, QStyle.PE_PanelItemViewRow):
                return
        if element == QStyle.PE_IndicatorBranch and self.win95_tree(widget):
            root = option.rect.left() < widget.indentation()
            self.paint_win95_tree_branch(painter, option, TREE_ROOT_CONNECTOR_SHIFT.get(self.look, 0) if root else 0)
            return
        if element == QStyle.PE_PanelItemViewItem and self.win95_tree(widget) and option.state & QStyle.State_Selected:
            item = QStyleOptionViewItem(option)
            item.state &= ~QStyle.State_Selected
            super().drawPrimitive(element, item, painter, widget)
            painter.fillRect(self.win95_tree_caption_rect(option, widget), option.palette.highlight())
            return
        if element == QStyle.PE_PanelItemViewItem and self.list_at_120_dpi(widget) and self.at_classic_120_dpi(painter):
            # Windows starts a list row on the device row after its two-pixel frame, Qt half a row later.
            painter.save()
            painter.translate(0, -0.5 / 1.25)
            super().drawPrimitive(element, option, painter, widget)
            painter.restore()
            return
        if self.look in CLASSIC_LOOKS and element == QStyle.PE_FrameStatusBarItem:
            rect = option.rect.adjusted(0, 0, 0, 1)
            bar = widget.parentWidget() if widget is not None else None
            if isinstance(bar, QStatusBar):
                rect.setRight(min(rect.right(), bar.rect().right()))
            scaled = self.at_classic_120_dpi(painter)
            if scaled:
                rect = begin_device_pixel_paint(painter, rect)
            dark, light = option.palette.dark(), option.palette.light()
            painter.fillRect(rect.left(), rect.top(), rect.width() - 1, 1, dark)
            painter.fillRect(rect.left(), rect.top(), 1, rect.height() - 1, dark)
            painter.fillRect(rect.left(), rect.bottom(), rect.width(), 1, light)
            painter.fillRect(rect.right(), rect.top(), 1, rect.height(), light)
            if scaled:
                painter.restore()
            return
        if self.look in CLASSIC_LOOKS and element == QStyle.PE_FrameTabWidget and option.shape == QTabBar.RoundedNorth:
            scaled = self.at_classic_120_dpi(painter)
            rect = option.rect
            if scaled:
                transform = painter.deviceTransform()
                top = floor(transform.map(QPointF(rect.topLeft())).y() + 0.5)
                rect = begin_device_pixel_paint(painter, rect)
                if not option.tabBarRect.isEmpty():
                    # QTabWidget reserves two logical rows. Only two device rows
                    # are covered by the selected tab at this density.
                    bar_bottom = QPointF(0, option.tabBarRect.bottom() + 1)
                    pane_top = floor(transform.map(bar_bottom).y() + 0.5) - TAB_SEAM
                    rect.adjust(0, pane_top - top, 0, 0)
            self.paint_win95_raised_panel(painter, rect, option.palette, light_first=True, fill=False)
            if scaled:
                painter.restore()
            return
        if element == QStyle.PE_PanelLineEdit and self.at_classic_120_dpi(painter) and option.lineWidth > 0:
            rect = begin_device_pixel_paint(painter, option.rect)
            editable = bool(option.state & QStyle.State_Enabled) and not option.state & QStyle.State_ReadOnly
            self.paint_device_input_well(painter, rect, option.palette, editable)
            painter.restore()
            lower_line_edit_text(painter, widget)
            return
        if element == QStyle.PE_PanelLineEdit and option.state & QStyle.State_ReadOnly:
            option = QStyleOptionFrame(option)
            option.palette.setBrush(QPalette.Base, option.palette.window())
        if element == QStyle.PE_PanelLineEdit and self.at_classic_120_dpi(painter) and option.lineWidth == 0:
            super().drawPrimitive(element, option, painter, widget)
            align_spin_editor(painter, widget)
            return
        if (
            element in (QStyle.PE_IndicatorCheckBox, QStyle.PE_IndicatorRadioButton)
            and self.look in CLASSIC_LOOKS[1:]
            and painter.deviceTransform().m11() == 1.25
        ):
            self.draw_scaled_indicator(option, painter, element == QStyle.PE_IndicatorRadioButton)
            return
        if element == QStyle.PE_IndicatorCheckBox:
            colours = self.indicator_colours(option)
            left, top = (
                option.rect.left() + (option.rect.width() - 13) // 2,
                option.rect.top() + (option.rect.height() - 13) // 2,
            )
            paint_bitmap(painter, left, top, CHECK_BOX, colours)
            if option.state & QStyle.State_NoChange:
                if self.follows_96_dpi_originals:
                    painter.save()
                    # XP starts the checker on the other pixel.
                    painter.setBrushOrigin(left + 2 + int(self.look == "2001"), top + 2)
                    dither = QBrush(option.palette.window().color(), Qt.Dense4Pattern)
                    painter.fillRect(left + 2, top + 2, 9, 9, dither)
                    painter.restore()
                    paint_bitmap(painter, left + 2, top + 2, CHECK_MARK, {"K": colours["s"]})
                else:
                    painter.fillRect(left + 3, top + 3, 7, 7, colours["mark"])
            elif option.state & QStyle.State_On:
                paint_bitmap(painter, left + 2, top + 2, CHECK_MARK, {"K": colours["mark"]})
            return
        if element == QStyle.PE_IndicatorRadioButton:
            colours = self.indicator_colours(option)
            left, top = (
                option.rect.left() + (option.rect.width() - 12) // 2,
                option.rect.top() + (option.rect.height() - 12) // 2,
            )
            if self.follows_96_dpi_originals:
                left += -1 if option.direction == Qt.RightToLeft else 1
                top -= 1
            paint_bitmap(painter, left, top, RADIO_BUTTON, colours)
            if option.state & QStyle.State_On:
                for x, y in RADIO_DOT:
                    painter.fillRect(left + x, top + y, 1, 1, colours["mark"])
            return
        if (
            element == QStyle.PE_Frame
            and self.at_classic_120_dpi(painter)
            and isinstance(widget, (QPlainTextEdit, QTextEdit, QAbstractItemView))
            and widget.frameShadow() == QFrame.Sunken
            and not is_drop_down_list(widget)
        ):
            # Qt's logical rings end a device row early; the well also fills the pixel left before the viewport.
            rect = begin_device_pixel_paint(painter, option.rect)
            self.paint_device_input_well(painter, rect, option.palette, bool(option.state & QStyle.State_Enabled))
            painter.restore()
            self.paint_list_viewport_edge(painter, widget)
            return
        if element == QStyle.PE_FrameLineEdit or (
            element == QStyle.PE_Frame
            and self.follows_96_dpi_originals
            and isinstance(widget, (QPlainTextEdit, QTextEdit, QAbstractItemView))
            and widget.frameShadow() == QFrame.Sunken
            and not is_drop_down_list(widget)
        ):
            # A field's sunken frame: shadow and black outside and inside at the top left, light grey and
            # white at the bottom right (Qt puts the button colour where the light grey goes).
            palette, rect = option.palette, option.rect
            scaled = self.at_classic_120_dpi(painter)
            if scaled:
                rect = begin_device_pixel_paint(painter, rect)
            for depth, (top_left, bottom_right) in enumerate(
                (
                    (palette.dark().color(), palette.light().color()),
                    (palette.shadow().color(), palette.midlight().color()),
                )
            ):
                inner = rect.adjusted(depth, depth, -depth, -depth)
                painter.fillRect(inner.left(), inner.top(), inner.width() - 1, 1, top_left)
                painter.fillRect(inner.left(), inner.top(), 1, inner.height() - 1, top_left)
                painter.fillRect(inner.left(), inner.bottom(), inner.width(), 1, bottom_right)
                painter.fillRect(inner.right(), inner.top(), 1, inner.height(), bottom_right)
            if scaled:
                painter.restore()
            return
        if element in self.PRESSED_PANELS and option.state & QStyle.State_Sunken:
            rect = option.rect
            painter.fillRect(rect, option.palette.button())
            painter.setPen(option.palette.shadow().color())
            painter.drawRect(rect.adjusted(0, 0, -1, -1))
            painter.setPen(option.palette.dark().color())
            painter.drawRect(rect.adjusted(1, 1, -2, -2))
            return
        super().drawPrimitive(element, option, painter, widget)

    def drawControl(self, element, option, painter, widget=None):
        if element == QStyle.CE_ItemViewItem:
            option = self.inside_tree_margin(option, widget)
        if (
            element == QStyle.CE_ItemViewItem
            and self.at_classic_120_dpi(painter)
            and option.features == QStyleOptionViewItem.HasDisplay
            and option.backgroundBrush.style() == Qt.NoBrush
            and self.is_report_view_120(widget)
            and not option.state & (QStyle.State_Selected | QStyle.State_HasFocus | QStyle.State_Editing)
        ):
            # XP uses the subitem inset even in the leading column.
            inset = 1 if option.index.column() == 0 and self.look != "2001" else 3
            painter.save()
            painter.setClipRect(option.rect, Qt.IntersectClip)
            painter.translate((inset if option.direction == Qt.LeftToRight else -inset) / 1.25, 1 / 1.25)
            super().drawControl(element, option, painter, widget)
            painter.restore()
            return
        if element == QStyle.CE_ItemViewItem and self.plain_tree_label_at_120_dpi(option, painter, widget):
            self.draw_tree_label_120(option, painter, widget)
            return
        if element == QStyle.CE_ItemViewItem and self.win95_tree(widget) and option.state & QStyle.State_Selected:
            item = QStyleOptionViewItem(option)
            focused = bool(item.state & QStyle.State_HasFocus)
            item.state &= ~QStyle.State_HasFocus
            if not focused:
                item.palette.setBrush(QPalette.Highlight, item.palette.window())
                item.palette.setBrush(QPalette.HighlightedText, item.palette.text())
            item.showDecorationSelected = False
            super().drawControl(element, item, painter, widget)
            if focused:
                focus = QStyleOptionFocusRect()
                focus.rect = self.win95_tree_caption_rect(item, widget)
                focus.state, focus.palette = option.state, option.palette
                focus.backgroundColor = option.palette.highlight().color()
                self.drawPrimitive(QStyle.PE_FrameFocusRect, focus, painter, widget)
            return
        if (
            element in (QStyle.CE_HeaderSection, QStyle.CE_HeaderEmptyArea, QStyle.CE_HeaderLabel)
            and self.at_classic_120_dpi(painter)
            and isinstance(widget, QHeaderView)
            and widget.orientation() == Qt.Horizontal
            and self.is_report_view_120(widget.parentWidget())
            and not option.state & QStyle.State_Sunken
        ):
            self.draw_horizontal_header_120(element, option, painter, widget)
            return
        if element in (QStyle.CE_HeaderSection, QStyle.CE_HeaderEmptyArea) and self.win95_horizontal_header(widget):
            if not option.state & QStyle.State_Sunken:
                empty = element == QStyle.CE_HeaderEmptyArea
                self.paint_win95_raised_panel(
                    painter,
                    option.rect,
                    option.palette,
                    light_first=True,
                    open_end=empty,
                )
                return
        if element == QStyle.CE_HeaderLabel and self.win95_horizontal_header(widget):
            label = QStyleOptionHeader(option)
            direction = -1 if option.direction == Qt.RightToLeft else 1
            label.rect.adjust(direction * 2, -2, direction * 2, 2)
            super().drawControl(element, label, painter, widget)
            return
        if element == QStyle.CE_ToolButtonLabel and self.win95_toolbar_label(option, widget):
            rect = QRect(option.rect)
            if option.state & (QStyle.State_Sunken | QStyle.State_On):
                rect.translate(
                    self.pixelMetric(QStyle.PM_ButtonShiftHorizontal, option, widget),
                    self.pixelMetric(QStyle.PM_ButtonShiftVertical, option, widget),
                )
            paint_toolbar_image(self, painter, option, rect)
            enabled = bool(option.state & QStyle.State_Enabled)
            if self.at_classic_120_dpi(painter):
                paint_toolbar_caption_120(painter, option, rect, widget)
                return
            label = rect.adjusted(3, option.iconSize.height() + 2, -3, 0)
            label.setHeight(option.fontMetrics.height())
            if label.width() >= option.fontMetrics.size(Qt.TextShowMnemonic, option.text).width():
                alignment = Qt.AlignHCenter
            else:
                alignment = Qt.AlignRight if option.direction == Qt.RightToLeft else Qt.AlignLeft
            flags = alignment | Qt.AlignTop | Qt.TextShowMnemonic | Qt.TextDontClip
            if not self.styleHint(QStyle.SH_UnderlineShortcut, option, widget):
                flags |= Qt.TextHideMnemonic
            self.drawItemText(
                painter,
                label,
                flags,
                option.palette,
                enabled,
                option.text,
                QPalette.ButtonText,
            )
            return
        if element == QStyle.CE_CheckBoxLabel and self.at_classic_120_dpi(painter):
            # The indicator occupies its native 13/16px well, not the
            # toolkit's larger scaled label slot. Keep that slot clickable
            # while aligning the label's painted baseline and leading inset.
            x, y = {"1998": (-4, -1), "2000": (-4, -2), "2001": (-1, -2)}.get(self.look, (0, -1))
            if painter.font().family().startswith("Chicago95 Windows 9"):
                y = -1
            if option.direction == Qt.RightToLeft:
                x = -x
            transform = painter.deviceTransform()
            painter.save()
            painter.translate(x / transform.m11(), y / transform.m22())
            super().drawControl(element, option, painter, widget)
            painter.restore()
            return
        if self.follows_96_dpi_originals and element == QStyle.CE_CheckBoxLabel:
            label = QStyleOptionButton(option)
            label.rect.translate(0, -1)
            super().drawControl(element, label, painter, widget)
            return
        if element == QStyle.CE_PushButtonBevel and not option.features & (
            QStyleOptionButton.Flat | QStyleOptionButton.HasMenu
        ):
            if self.at_classic_120_dpi(painter):
                rect = begin_device_pixel_paint(painter, option.rect)
                self.draw_win95_button_bevel(option, painter, rect=rect, device_pixels=True)
                painter.restore()
                return
            if self.follows_96_dpi_originals:
                self.draw_win95_button_bevel(option, painter)
                return
        if element == QStyle.CE_ProgressBar and option.maximum > option.minimum:
            if self.draw_classic_progress(option, painter, widget):
                return
        if (
            element == QStyle.CE_ShapedFrame
            and option.frameShape == QFrame.HLine
            and option.state & QStyle.State_Sunken
        ):
            paint_etched_separator(painter, option.rect, option.palette.dark(), option.palette.light())
            return
        if element == QStyle.CE_ComboBoxLabel:
            enabled = bool(option.state & QStyle.State_Enabled)
            offset = widget.property("classicLabelDeviceOffset") if enabled and widget is not None else None
            if offset is None and self.at_classic_120_dpi(painter):
                offset = QPointF(1 if option.direction == Qt.RightToLeft else -1, 0)
            stock_95 = widget is not None and widget.font().family() == "Chicago95 Windows 95"
            if offset is None and (stock_95 or self.follows_96_dpi_originals):
                offset = QPointF(-1, 0)
            if not enabled:
                # Classic disabled fields use gray text without Qt's engraved shadow.
                from PySide6.QtWidgets import QStyleOptionComboBox

                option = QStyleOptionComboBox(option)
                option.state |= QStyle.State_Enabled
                option.palette.setColor(QPalette.Text, option.palette.color(QPalette.Disabled, QPalette.Text))
            if offset is not None:
                transform = painter.deviceTransform()
                painter.save()
                painter.translate(offset.x() / transform.m11(), offset.y() / transform.m22())
            super().drawControl(element, option, painter, widget)
            if offset is not None:
                painter.restore()
            return
        if element == QStyle.CE_RadioButton:
            self.draw_classic_radio_button(option, painter, widget)
            return
        if element == QStyle.CE_SizeGrip:
            palette = option.palette
            paint_bitmap(
                painter,
                option.rect.right() + 1 - len(SIZE_GRIP[0]),
                option.rect.bottom() + 1 - len(SIZE_GRIP),
                SIZE_GRIP,
                {"W": palette.light().color(), ".": palette.button().color(), "S": palette.dark().color()},
            )
            return
        if element == QStyle.CE_PushButtonLabel and option.text and option.icon.isNull():
            device_offset = widget.property("classicLabelDeviceOffset") if widget is not None else None
            if self.at_classic_120_dpi(painter) and device_offset is None:
                if self.look != "1998" and not painter.font().family().startswith("Chicago95 Windows 9"):
                    self.draw_scaled_button_label(option, painter)
                    return
                # Preserve the imported raster font strike regardless of the
                # surrounding Classic look and move it on the device grid.
                device_offset = QPoint(-3, -3) if option.state & QStyle.State_On else QPoint(-1, -1)
            # Centred on the caption's ink, as the originals' captions are
            # (tests/test_control_panel_components_reference.py).
            font = widget.font() if widget else painter.font()
            ink = caption_ink_width(
                option.text.replace("&&", "\0").replace("&", "").replace("\0", "&"),
                font,
            )
            left = option.rect.left() + (option.rect.width() - ink + 1) // 2
            if widget is not None and widget.property("nativeCaption"):
                extent = QFontMetrics(font).horizontalAdvance(option.text.replace("&", ""))
                left = option.rect.left() + (option.rect.width() - extent) // 2 + 1
            label = QRect(left, option.rect.top(), option.rect.right() - left + 1, option.rect.height())
            if self.follows_96_dpi_originals and not self.at_classic_120_dpi(painter):
                label.translate(-1, -1)
            pushed = QStyle.State_Sunken if self.follows_96_dpi_originals else QStyle.State_Sunken | QStyle.State_On
            if option.state & pushed:
                label.translate(
                    self.pixelMetric(QStyle.PM_ButtonShiftHorizontal, option, widget),
                    self.pixelMetric(QStyle.PM_ButtonShiftVertical, option, widget),
                )
            if device_offset is not None:
                painter.save()
                transform = painter.deviceTransform()
                painter.translate(device_offset.x() / transform.m11(), device_offset.y() / transform.m22())
            self.drawItemText(
                painter,
                label,
                Qt.AlignLeft | Qt.AlignVCenter | Qt.TextShowMnemonic,
                option.palette,
                bool(option.state & QStyle.State_Enabled),
                option.text,
                QPalette.ButtonText,
            )
            if device_offset is not None:
                painter.restore()
            return
        if element in (QStyle.CE_TabBarTabShape, QStyle.CE_TabBarTabLabel) and option.shape == QTabBar.RoundedNorth:
            scaled = self.at_classic_120_dpi(painter)
            to_device = painter.deviceTransform()
            rect = begin_device_pixel_paint(painter, option.rect) if scaled else None
            if scaled and isinstance(widget, QTabBar):
                rect = native_tab_span_120(widget, option.rect, rect, to_device)
            shape, caption = tab_rects(option, rect)
            selected = bool(option.state & QStyle.State_Selected)
            first = option.position in (option.TabPosition.Beginning, option.TabPosition.OnlyOneTab)
            classic = self.look in CLASSIC_LOOKS
            if element == QStyle.CE_TabBarTabShape:
                paint_tab(painter, shape, option.palette, selected, classic=classic, first=first)
            elif scaled:
                painter.setFont(device_grid_font(painter.font(), 1.25))
                metrics = painter.fontMetrics()
                left = caption.left() + (caption.width() - metrics.horizontalAdvance(option.text) + 1) // 2
                top = caption.top() + max(0, (caption.height() - metrics.height()) // 2)
                if not selected:
                    top += 1
                ink = option.palette.windowText() if option.state & QStyle.State_Enabled else option.palette.mid()
                painter.setPen(ink.color())
                painter.drawText(left, top + metrics.ascent(), option.text)
            else:
                if classic:
                    caption.translate(-1, -2)
                paint_tab_caption(
                    painter, caption, option.palette, option.text, bool(option.state & QStyle.State_Enabled)
                )
            if scaled:
                painter.restore()
            return
        resting = not option.state & (QStyle.State_Selected | QStyle.State_Sunken)
        titled_bar = element == QStyle.CE_MenuBarItem and isinstance(widget, QMenuBar)
        if titled_bar and resting and self.look != "1995" and self.at_classic_120_dpi(painter):
            self.draw_menu_bar_title_120(option, painter, widget)
            return
        if titled_bar and resting and self.look in ("2000", "2001") and "&" in option.text:
            # Windows 2000 and XP hide a resting title's mnemonic until Alt selects the bar.
            plain = type(option)(option)
            plain.text = without_mnemonic(option.text)
            self.drawControl(element, plain, painter, widget)
            return
        # A checked item of an exclusive group carries a round bullet, as the originals' menus do, not a tick.
        if element == QStyle.CE_MenuItem and option.checkType == option.CheckType.Exclusive and option.checked:
            plain = type(option)(option)
            plain.checked = False
            super().drawControl(element, plain, painter, widget)
            selected = option.state & QStyle.State_Selected
            colour = (option.palette.highlightedText() if selected else option.palette.text()).color()
            left = option.rect.left() + 6
            top = option.rect.top() + (option.rect.height() - 4) // 2
            for row, (inset, width) in enumerate(((1, 2), (0, 4), (0, 4), (1, 2))):
                painter.fillRect(left + inset, top + row, width, 1, colour)
            return
        super().drawControl(element, option, painter, widget)

    def win95_toolbar_label(self, option, widget):
        return self.look in CLASSIC_LOOKS and captioned_toolbar_button(option, widget)

    def draw_horizontal_header_120(self, element, option, painter, widget):
        rect = begin_device_pixel_paint(painter, option.rect)
        if element == QStyle.CE_HeaderLabel:
            label = QStyleOptionHeader(option)
            label.rect = rect.adjusted(1, -3, -1, 3)
            painter.setFont(device_grid_font(painter.font(), 1.25))
            super().drawControl(element, label, painter, widget)
            painter.restore()
            return
        self.paint_win95_raised_panel(
            painter, rect, option.palette, light_first=True, open_end=element == QStyle.CE_HeaderEmptyArea
        )
        painter.restore()

    def win95_horizontal_header(self, widget):
        return (
            self.follows_96_dpi_originals and isinstance(widget, QHeaderView) and widget.orientation() == Qt.Horizontal
        )

    def tree_at_120_dpi(self, widget):
        nt_or_98 = self.look in CLASSIC_LOOKS and self.look != "1995" and self.caption_dpi == "120"
        return nt_or_98 and isinstance(widget, QTreeView) and widget.rootIsDecorated()

    def list_at_120_dpi(self, widget):
        nt_or_98 = self.look in CLASSIC_LOOKS and self.look != "1995" and self.caption_dpi == "120"
        return nt_or_98 and isinstance(widget, QListView) and not is_drop_down_list(widget)

    def plain_tree_label_at_120_dpi(self, option, painter, widget):
        """A first-column tree item that is only text: the part Windows' device layout is measured for."""
        adorned = option.features & (option.ViewItemFeature.HasDecoration | option.ViewItemFeature.HasCheckIndicator)
        first_column = option.index.column() == 0
        return self.tree_at_120_dpi(widget) and self.at_classic_120_dpi(painter) and first_column and not adorned

    def paint_tree_branch_120(self, painter, option, tree):
        cell = type(option)(option)
        level = option.rect.left() // tree.indentation()
        top = tree_row_top_120(option.rect)
        begin_tree_device_paint_120(painter, tree, self.look)
        # Two rows past the 18-pixel row put the branch on its eleventh row, where Windows draws it.
        cell.rect = QRect(TREE_INDENT_120 * level, top, TREE_INDENT_120, TREE_ROW_120 + 2)
        root_shift = TREE_ROOT_CONNECTOR_SHIFT.get(self.look, 0) if level == 0 else 0
        self.paint_win95_tree_branch(painter, cell, root_shift)
        painter.restore()

    def draw_tree_label_120(self, option, painter, tree):
        """A tree item's label as Windows lays it out at 120 DPI: an unfocused tree shows its selection in grey."""
        level = option.rect.left() // tree.indentation() - 1
        top = tree_row_top_120(option.rect)
        begin_tree_device_paint_120(painter, tree, self.look)
        # A copy: the glyph cache outlives the option's own font.
        sized, scale = (
            (QFont(option.font), 1.25) if option.font.pixelSize() > 0 else (device_grid_font(option.font, 1.25), 1)
        )
        glyphs, advance, ascent, _ = win9x_bitmap_text(option.text, sized, scale, mnemonics=False)
        left = TREE_INDENT_120 * (level + 1)
        label = QRect(left, top, advance + TREE_LABEL_PADDING_120, TREE_ROW_120)
        palette = option.palette
        selected = bool(option.state & QStyle.State_Selected)
        focused = selected and tree.hasFocus()
        if selected:
            painter.fillRect(label, palette.highlight() if focused else palette.window())
        enabled = option.state & QStyle.State_Enabled
        ink = palette.highlightedText() if focused else palette.text() if enabled else palette.dark()
        painter.setRenderHint(QPainter.Antialiasing, False)
        painter.fillPath(glyphs.translated(left + 2, top + 1 + ascent), ink)
        painter.restore()

    def inside_tree_margin(self, option, widget):
        """The option moved past the margin Windows leaves before a tree: Qt's rows start at the frame."""
        margin = TREE_LEFT_MARGIN_96.get(self.look, 0) if self.win95_tree(widget) else 0
        if not margin:
            return option
        moved = type(option)(option)
        moved.rect.translate(-margin if option.direction == Qt.RightToLeft else margin, 0)
        return moved

    def win95_tree(self, widget):
        return self.follows_96_dpi_originals and isinstance(widget, QTreeView) and widget.rootIsDecorated()

    def win95_tree_caption_rect(self, option, widget):
        text = super().subElementRect(QStyle.SE_ItemViewItemText, option, widget)
        width = min(option.fontMetrics.horizontalAdvance(option.text) + 4, text.width())
        alignment = option.displayAlignment & Qt.AlignHorizontal_Mask
        return QStyle.alignedRect(option.direction, alignment, QSize(width, option.rect.height()), text)

    @staticmethod
    def paint_win95_tree_branch(painter, option, connector_shift=0):
        rect, state = option.rect, option.state
        x, y = rect.left() + rect.width() // 2, rect.top() + rect.height() // 2
        shadow = option.palette.dark()
        node = state & QStyle.State_Item
        branch = state & QStyle.State_Children
        rtl = option.direction == Qt.RightToLeft
        if node and (not branch or rect.top() > 0):
            for row in range(y, rect.top() - 1, -2):
                painter.fillRect(x, row, 1, 1, shadow)
        if state & QStyle.State_Sibling:
            first_row = y + 2 if node else rect.top()
            for row in range(first_row, rect.bottom() + 1, 2):
                painter.fillRect(x, row, 1, 1, shadow)
        if node:
            edge = rect.left() - 1 if rtl else rect.right() + 1
            step = -2 if rtl else 2
            for column in range(x + step + connector_shift, edge + connector_shift, step):
                painter.fillRect(column, y, 1, 1, shadow)
        if branch:
            painter.fillRect(x - 4, y - 4, 9, 9, shadow)
            painter.fillRect(x - 3, y - 3, 7, 7, option.palette.base())
            painter.fillRect(x - 2, y, 5, 1, option.palette.text())
            if not state & QStyle.State_Open:
                painter.fillRect(x, y - 2, 1, 5, option.palette.text())

    def drawItemText(self, painter, rect, flags, palette, enabled, text, role=QPalette.NoRole):
        if draw_stock_bitmap_label(painter, rect, flags, palette, enabled, text, role):
            return
        if self.follows_96_dpi_originals and isinstance(painter.device(), QLabel) and flags & Qt.AlignVCenter:
            # Windows 95 alone starts a status bar's text a pixel further in.
            if not isinstance(painter.device().parentWidget(), QStatusBar):
                rect = rect.translated(0, -1)
            elif self.look == "1995":
                rect = rect.translated(1, 0)
        super().drawItemText(painter, rect, flags, palette, enabled, text, role)

    def draw_menu_bar_title_120(self, option, painter, bar):
        """Qt spaces a menu title's glyphs on fractional pixels at 125%: draw them on the device grid."""
        blank = type(option)(option)
        blank.text = ""
        super().drawControl(QStyle.CE_MenuBarItem, blank, painter, bar)
        font = painter.font()
        left = native_menu_title_left_120(self.look, bar, option.rect, font)
        enabled = option.state & QStyle.State_Enabled
        ink = option.palette.buttonText() if enabled else option.palette.dark()
        if self.look == "1998":
            path, _, ascent, descent = win9x_bitmap_text(option.text, font, 1.25)
            row = begin_device_pixel_paint(painter, QRect(0, option.rect.top(), bar.width(), option.rect.height()))
            painter.setRenderHint(QPainter.Antialiasing, False)
            painter.fillPath(path.translated(left, (row.height() + ascent - descent) // 2 + 1), ink)
            painter.restore()
            return
        hinted = nt_menu_title_font_120(font)
        metrics = QFontMetrics(hinted)
        rows = begin_device_pixel_paint(painter, bar.rect())
        painter.setFont(hinted)
        painter.setPen(ink.color())
        # Windows centres the text cell in the bar above its bottom row. 2000 and XP hide a resting title's
        # mnemonic until Alt selects the bar.
        baseline = (rows.height() - 1 - metrics.height()) // 2 + metrics.ascent()
        painter.drawText(left, baseline, without_mnemonic(option.text))
        painter.restore()

    def draw_scaled_button_label(self, option, painter):
        rect = begin_device_pixel_paint(painter, option.rect)
        font = device_grid_font(painter.font(), 1.25)
        painter.setFont(font)
        ink = caption_ink_width(without_mnemonic(option.text), font)
        left = (rect.width() - ink + 1) // 2 - 1
        label = QRect(left, -1, rect.width() - left, rect.height())
        if option.state & QStyle.State_Sunken and not option.state & QStyle.State_On:
            label.translate(1, 1)
        self.drawItemText(
            painter,
            label,
            Qt.AlignLeft | Qt.AlignVCenter | Qt.TextShowMnemonic,
            option.palette,
            bool(option.state & QStyle.State_Enabled),
            option.text,
            QPalette.ButtonText,
        )
        painter.restore()

    @staticmethod
    def draw_win95_button_bevel(option, painter, *, rect=None, device_pixels=False):
        palette = option.palette
        rect = QRect(option.rect if rect is None else rect)
        painter.fillRect(rect, palette.button())
        if option.features & QStyleOptionButton.DefaultButton:
            painter.save()
            painter.setPen(Qt.black)
            painter.drawRect(rect.adjusted(0, 0, -1, -1))
            painter.restore()
            rect.adjust(1, 1, -1, -1)
            if option.state & QStyle.State_Sunken:
                painter.save()
                painter.setPen(palette.dark().color())
                painter.drawRect(rect.adjusted(0, 0, -1, -1))
                painter.restore()
                return
        if option.state & QStyle.State_On:
            painter.save()
            painter.setBrushOrigin(rect.topLeft())
            painter.fillRect(rect, QBrush(palette.light().color(), Qt.Dense4Pattern))
            painter.restore()
        if option.state & (QStyle.State_On | QStyle.State_Sunken):
            edges = ((palette.shadow(), palette.light()), (palette.dark(), palette.midlight()))
        else:
            edges = ((palette.light(), palette.shadow()), (palette.midlight(), palette.dark()))
        for leading, trailing in edges:
            if rect.isEmpty():
                break
            painter.fillRect(rect.left(), rect.top(), rect.width(), 1, leading)
            painter.fillRect(rect.left(), rect.top(), 1, rect.height(), leading)
            painter.fillRect(rect.right(), rect.top(), 1, rect.height(), trailing)
            painter.fillRect(rect.left(), rect.bottom(), rect.width(), 1, trailing)
            rect.adjust(1, 1, -1, -1)

    def draw_classic_progress(self, option, painter, widget):
        transform = painter.deviceTransform()
        high_dpi = self.look in CLASSIC_LOOKS and transform.m11() == transform.m22() == 1.25
        if not high_dpi and self.look is not None and not self.follows_96_dpi_originals:
            return False

        rect = option.rect
        inverse = None
        if high_dpi:
            bounds = transform.mapRect(QRectF(rect))
            left, top, right, bottom = (floor(edge + 0.5) for edge in bounds.getCoords())
            rect = QRect(left, top, right - left, bottom - top)
            inverse = transform.inverted()[0]

        def fill(area, brush):
            painter.fillRect(inverse.mapRect(QRectF(area)) if inverse is not None else area, brush)

        if high_dpi:
            # One-device-pixel bevel around the face. The light edge owns both corners.
            palette = option.palette
            fill(rect, palette.window())
            fill(QRect(rect.left(), rect.top(), rect.width() - 1, 1), palette.dark())
            fill(QRect(rect.left(), rect.top(), 1, rect.height() - 1), palette.dark())
            fill(QRect(rect.right(), rect.top(), 1, rect.height()), palette.light())
            fill(QRect(rect.left(), rect.bottom(), rect.width(), 1), palette.light())
        else:
            super().drawControl(QStyle.CE_ProgressBarGroove, option, painter, widget)

        horizontal = bool(option.state & QStyle.State_Horizontal)
        reverse = option.invertedAppearance ^ (option.direction == Qt.RightToLeft if horizontal else True)
        track = rect.adjusted(2, 2, -2, -2)
        xp = horizontal and self.look == "2001"
        if horizontal and not xp:
            track.adjust(int(reverse), 0, -int(not reverse), 0)
        if not track.isEmpty() and option.progress > option.minimum:
            length = track.width() if horizontal else track.height()
            chunk_width, chunk_gap = PROGRESS_SEGMENTS[120 if high_dpi else 96]
            stride = chunk_width + chunk_gap
            # XP includes the trailing inset when rounding a partial horizontal
            # fill up to the next whole segment, then clips it to the inner track.
            travel = length + (2 if xp else 0)
            scaled_value = (option.progress - option.minimum) * travel
            steps, remainder = divmod(scaled_value, (option.maximum - option.minimum) * stride)
            filled = min(length, (steps + bool(remainder)) * stride)
            for offset in range(0, filled, stride):
                width = min(chunk_width, filled - offset)
                position = length - offset - width if reverse else offset
                chunk = (
                    QRect(track.left() + position, track.top(), width, track.height())
                    if horizontal
                    else QRect(track.left(), track.top() + position, track.width(), width)
                )
                fill(chunk, option.palette.highlight())
        if option.textVisible:
            super().drawControl(QStyle.CE_ProgressBarLabel, option, painter, widget)
        return True

    def classic_slider(self, option):
        from PySide6.QtWidgets import QSlider

        return option.orientation == Qt.Horizontal and option.tickPosition in (QSlider.NoTicks, QSlider.TicksBelow)

    def win95_plain_slider(self, option):
        from PySide6.QtWidgets import QSlider

        ticked = option.tickPosition != QSlider.NoTicks
        return self.look in CLASSIC_LOOKS and (not ticked or bool(option.styleObject.property("nativeTrackbar")))

    @staticmethod
    def win95_slider_rects(option, *, device_length=None):
        length = option.rect.width() if option.orientation == Qt.Horizontal else option.rect.height()
        thumb_width, thumb_height, inset, track_top = 11, 21, 8, 9
        if device_length is not None:
            length = device_length
            thumb_width, thumb_height = THUMB_WIDTH_120, THUMB_HEIGHT_120
            inset, track_top = TRACK_INSET_120, TRACK_TOP_120
        inset = min(inset, max(0, (length - thumb_width) // 2))
        groove = QRect(inset, track_top, length - 2 * inset, 4)
        position = QStyle.sliderPositionFromValue(
            option.minimum,
            option.maximum,
            option.sliderPosition,
            max(0, groove.width() - thumb_width),
            option.upsideDown,
        )
        return groove, QRect(groove.left() + position, 2, thumb_width, thumb_height)

    @staticmethod
    @functools.cache
    def win95_slider_art(horizontal, high_dpi=False, extended_tip=False):
        if high_dpi:
            layers = thumb_layers_120(horizontal, extended_tip=extended_tip)
        else:
            layers = win95_thumb_layers(horizontal)
        return tuple(QPolygonF([QPointF(x, y) for x, y in layer]) for layer in layers)

    def draw_win95_plain_slider(self, option, painter):
        horizontal = option.orientation == Qt.Horizontal
        palette = option.palette
        transform = painter.deviceTransform()
        high_dpi = transform.m11() == transform.m22() == 1.25
        painter.save()
        if high_dpi:
            bounds = transform.mapRect(QRectF(option.rect))
            left, top, right, bottom = (floor(edge + 0.5) for edge in bounds.getCoords())
            groove, thumb = self.win95_slider_rects(option, device_length=right - left if horizontal else bottom - top)
            painter.translate(transform.inverted()[0].map(QPointF(left, top)))
            painter.scale(0.8, 0.8)
        else:
            groove, thumb = self.win95_slider_rects(option)
            painter.translate(option.rect.topLeft())
        if not horizontal:
            painter.setTransform(QTransform(0, 1, 1, 0, 0, 0), True)
        if option.subControls & QStyle.SC_SliderGroove and not groove.isEmpty():
            x, y, width, _ = groove.getRect()
            for row, color in enumerate((palette.dark(), palette.shadow(), palette.midlight(), palette.light())):
                painter.fillRect(x, y + row, width, 1, color)
            painter.fillRect(x, y, 1, 3, palette.dark())
            painter.fillRect(groove.right(), y, 1, 3, palette.light())
            painter.fillRect(groove.right() - 1, y + 1, 1, 1, palette.midlight())
        if option.tickPosition == QSlider.TicksBelow and not high_dpi:
            last = option.maximum - option.minimum
            for value in range(last + 1):
                x = groove.left() + thumb.width() // 2 + value * (groove.width() - thumb.width()) // max(last, 1)
                painter.fillRect(x, thumb.bottom() + 2, 1, 4 if value in (0, last) else 3, Qt.black)
        if option.subControls & QStyle.SC_SliderHandle:
            painter.translate(thumb.topLeft())
            painter.setRenderHint(QPainter.Antialiasing, False)
            painter.setPen(Qt.NoPen)
            extended_tip = not horizontal and palette.midlight() != palette.button()
            outline, shade, highlight, *light, face = self.win95_slider_art(horizontal, high_dpi, extended_tip)
            brushes = (palette.shadow(), palette.dark(), palette.light()) + (palette.midlight(),) * len(light)
            for polygon, brush in zip((outline, shade, highlight, *light), brushes, strict=True):
                painter.setBrush(brush)
                painter.drawPolygon(polygon)
            painter.setBrush(palette.button())
            painter.drawPolygon(face)
            if not option.state & QStyle.State_Enabled:
                painter.setBrushOrigin(0 if high_dpi else 1, 0)
                painter.setBrush(QBrush(palette.light().color(), Qt.Dense4Pattern))
                painter.drawPolygon(face)
                if high_dpi:
                    painter.fillRect(QRect(*disabled_thumb_seam_120(horizontal)), palette.button())
        painter.restore()

    @staticmethod
    def orient_slider_rect(rect, option):
        if option.orientation == Qt.Vertical:
            rect = QRect(rect.top(), rect.left(), rect.height(), rect.width())
        return rect.translated(option.rect.topLeft())

    def slider_handle_left(self, option):
        return QStyle.sliderPositionFromValue(
            option.minimum,
            option.maximum,
            option.sliderPosition,
            option.rect.width() - len(SLIDER_THUMB[0]),
            option.upsideDown,
        )

    def draw_classic_slider(self, option, painter):
        from PySide6.QtWidgets import QSlider

        left, top, width = option.rect.left(), option.rect.top(), option.rect.width()
        white, shadow, black, face = (
            QColor("#FFFFFF"),
            option.palette.dark().color(),
            QColor("#000000"),
            option.palette.window().color(),
        )
        groove = top + SLIDER_GROOVE_TOP
        right = left + width - 1
        painter.fillRect(left, groove, right - left, 1, shadow)
        painter.fillRect(right, groove, 1, 3, white)
        painter.fillRect(left, groove + 1, 1, 2, shadow)
        painter.fillRect(left + 1, groove + 1, right - left - 2, 1, black)
        painter.fillRect(left, groove + 3, right - left + 1, 1, white)
        span = width - len(SLIDER_THUMB[0])
        if option.tickPosition == QSlider.TicksBelow:
            tick_top = top + len(SLIDER_THUMB) + SLIDER_TICK_GAP
            for value in slider_tick_values(
                option.minimum, option.maximum, option.tickInterval, option.singleStep, option.pageStep, span
            ):
                x = (
                    left
                    + QStyle.sliderPositionFromValue(option.minimum, option.maximum, value, span, option.upsideDown)
                    + len(SLIDER_THUMB[0]) // 2
                )
                painter.fillRect(x, tick_top, 1, SLIDER_TICK_ROWS, black)
        paint_bitmap(
            painter,
            left + self.slider_handle_left(option),
            top,
            SLIDER_THUMB,
            {"W": white, ".": face, "S": shadow, "K": black},
        )

    def draw_group_box_120(self, option, painter, widget):
        """The group box as Windows lays it out at 120 DPI: an etched frame level with the title's middle."""
        area = begin_device_pixel_paint(painter, option.rect)
        painter.setFont(device_grid_font(widget.font() if widget else painter.font(), 1.25))
        metrics = painter.fontMetrics()
        rail = metrics.height() // 2
        width, height = area.width(), area.height()
        title_width = metrics.horizontalAdvance(option.text.replace("&", ""))
        title_left, title_top = GROUP_TITLE_ORIGIN_120.get(self.look, (11, 0))
        gap = QRect(title_left - GROUP_GAP_BEFORE_120, rail, title_width + GROUP_GAP_BEFORE_120 + 1, 2)
        painter.setClipRegion(QRegion(area).subtracted(QRegion(gap)))
        shadow, light = option.palette.dark(), option.palette.light()
        drop = height - rail
        etched_lines = (
            (0, rail, width - 1, 1, shadow),
            (0, rail, 1, drop - 1, shadow),
            (0, height - 2, width - 1, 1, shadow),
            (width - 2, rail, 1, drop - 1, shadow),
            (1, rail + 1, width - 3, 1, light),
            (1, rail + 1, 1, drop - 3, light),
            (0, height - 1, width, 1, light),
            (width - 1, rail, 1, drop, light),
        )
        for left, top, across, down, brush in etched_lines:
            painter.fillRect(left, top, across, down, brush)
        painter.setClipRect(area)
        self.drawItemText(
            painter,
            QRect(title_left, title_top, width - title_left, metrics.height()),
            Qt.TextShowMnemonic | Qt.AlignLeft | Qt.AlignTop,
            option.palette,
            bool(option.state & QStyle.State_Enabled),
            option.text,
            QPalette.WindowText,
        )
        painter.restore()

    def draw_classic_group_box(self, option, painter, widget):
        frame_rect = self.subControlRect(QStyle.CC_GroupBox, option, QStyle.SC_GroupBoxFrame, widget)
        label = self.subControlRect(QStyle.CC_GroupBox, option, QStyle.SC_GroupBoxLabel, widget)
        text_width = QFontMetrics(widget.font() if widget else painter.font()).horizontalAdvance(
            # XP's group boxes measure the gap for their title with its ampersand.
            option.text if self.look == "2001" and self.caption_dpi != "120" else option.text.replace("&", "")
        )
        ink_left = label.left() + int(self.follows_96_dpi_originals)
        # A row above and below the frame's two rows as well: at a fractional screen scale the rows round
        # onto other device pixels than a two-row gap would, and a line would show under the title.
        gap = QRect(
            ink_left - GROUP_LINE_BEFORE,
            frame_rect.top() - 1,
            label.left() + text_width + GROUP_LINE_AFTER - (ink_left - GROUP_LINE_BEFORE),
            4,
        )
        frame = QStyleOptionFrame()
        frame.rect = frame_rect
        frame.palette = option.palette
        frame.state = option.state | QStyle.State_Sunken
        frame.lineWidth, frame.midLineWidth = option.lineWidth, option.midLineWidth
        frame.features = option.features
        painter.save()
        painter.setClipRegion(QRegion(option.rect).subtracted(QRegion(gap)))
        self.drawPrimitive(QStyle.PE_FrameGroupBox, frame, painter, widget)
        painter.restore()
        enabled = bool(option.state & QStyle.State_Enabled)
        self.drawItemText(
            painter,
            label,
            Qt.TextShowMnemonic | Qt.AlignLeft | Qt.AlignTop,
            option.palette,
            enabled,
            option.text,
            QPalette.WindowText,
        )

    @staticmethod
    def paint_device_input_well(painter, rect, palette, enabled):
        """Draw the two sunken rings as one-pixel device strokes."""
        painter.fillRect(rect, palette.light())
        outer = rect.adjusted(0, 0, -1, -1)
        painter.fillRect(outer, palette.dark())
        inner = rect.adjusted(1, 1, -1, -1)
        painter.fillRect(inner, palette.midlight())
        painter.fillRect(inner.adjusted(0, 0, -1, -1), palette.shadow())
        painter.fillRect(rect.adjusted(2, 2, -2, -2), palette.base() if enabled else palette.window())

    def draw_scaled_combo(self, option, painter):
        """Keep a closed combo's well, bevel and arrow on the device grid."""
        if not self.at_classic_120_dpi(painter) or option.rect.width() < 24:
            return False
        from PySide6.QtWidgets import QStyleOptionComboBox

        rect = begin_device_pixel_paint(painter, option.rect)
        if rect.height() < 12:
            painter.restore()
            return False
        enabled = bool(option.state & QStyle.State_Enabled)
        pushed = enabled and bool(option.state & QStyle.State_Sunken)
        palette = option.palette
        self.paint_device_input_well(painter, rect, palette, enabled)
        button = QStyle.visualRect(option.direction, rect, QRect(rect.width() - 22, 2, 20, rect.height() - 4))
        if pushed:
            painter.fillRect(button, palette.dark())
            painter.fillRect(button.adjusted(1, 1, -1, -1), palette.button())
        else:
            self.paint_win95_raised_panel(painter, button, palette)
        if enabled and option.state & QStyle.State_HasFocus and not option.editable:
            focus = QRect(3, 3, rect.width() - 26, rect.height() - 6)
            focus = QStyle.visualRect(option.direction, rect, focus)
            device_option = QStyleOptionComboBox(option)
            device_option.rect = rect
            self.paint_drop_down_focus(device_option, painter, focus)
        x = button.left() + (button.width() - 9) // 2 + int(pushed)
        y = button.top() + (button.height() - 5 + 1) // 2 + int(pushed)
        for row, inset, span in triangle_rows(9):
            if not enabled:
                painter.fillRect(x + inset + 1, y + row + 1, span, 1, palette.light())
        for row, inset, span in triangle_rows(9):
            painter.fillRect(x + inset, y + row, span, 1, palette.buttonText() if enabled else palette.dark())
        painter.restore()
        return True

    def draw_scaled_spin_box(self, option, painter):
        """Paint independently enabled step buttons using physical strokes."""
        if not self.at_classic_120_dpi(painter) or option.rect.width() < 24:
            return False
        rect = begin_device_pixel_paint(painter, option.rect)
        if rect.height() < 18:
            painter.restore()
            return False
        palette = option.palette
        enabled = bool(option.state & QStyle.State_Enabled)
        self.paint_device_input_well(painter, rect, palette, enabled)
        if option.buttonSymbols != QAbstractSpinBox.NoButtons:
            buttons = QStyle.visualRect(option.direction, rect, rect.adjusted(rect.width() - 21, 2, -2, -2))
            half = (buttons.height() + 1) // 2
            for part, step, top, height, up in (
                (QStyle.SC_SpinBoxUp, QAbstractSpinBox.StepUpEnabled, buttons.top(), half, True),
                (
                    QStyle.SC_SpinBoxDown,
                    QAbstractSpinBox.StepDownEnabled,
                    buttons.top() + half,
                    buttons.height() - half,
                    False,
                ),
            ):
                if not option.subControls & part:
                    continue
                button = QRect(buttons.left(), top, buttons.width(), height)
                live = enabled and bool(option.stepEnabled & step)
                pushed = live and bool(option.activeSubControls & part and option.state & QStyle.State_Sunken)
                if pushed:
                    painter.fillRect(button, palette.dark())
                    painter.fillRect(button.adjusted(1, 1, -1, -1), palette.button())
                else:
                    self.paint_win95_raised_panel(painter, button, palette)
                x = button.left() + (button.width() - 5) // 2 + int(pushed)
                y = button.top() + (button.height() - 3) // 2 + int(pushed)
                if option.buttonSymbols == QAbstractSpinBox.PlusMinus:
                    runs = ((0, 2, 1), (1, 0, 5), (2, 2, 1)) if up else ((1, 0, 5),)
                else:
                    runs = triangle_rows(5, upward=up)
                for row, offset, width in runs:
                    if not live:
                        painter.fillRect(x + offset + 1, y + row + 1, width, 1, palette.light())
                for row, offset, width in runs:
                    painter.fillRect(x + offset, y + row, width, 1, palette.buttonText() if live else palette.dark())
        painter.restore()
        return True

    def draw_classic_spin_box(self, option, painter, widget):
        if self.draw_scaled_spin_box(option, painter):
            return
        white, shadow, black = QColor("#FFFFFF"), option.palette.dark().color(), QColor("#000000")
        inner_ring = option.palette.shadow().color()
        face, light = option.palette.window().color(), option.palette.midlight().color()
        enabled = bool(option.state & QStyle.State_Enabled)
        classic = self.look in CLASSIC_LOOKS
        field = self.subControlRect(QStyle.CC_SpinBox, option, QStyle.SC_SpinBoxFrame, widget)
        painter.fillRect(option.rect, face)
        painter.fillRect(field.adjusted(2, 2, -2, -2), option.palette.base() if enabled else option.palette.window())
        painter.fillRect(field.left(), field.top(), field.width() - 1, 1, shadow)
        painter.fillRect(field.left(), field.top(), 1, field.height() - 1, shadow)
        painter.fillRect(field.left() + 1, field.top() + 1, field.width() - 3, 1, inner_ring)
        painter.fillRect(field.left() + 1, field.top() + 1, 1, field.height() - 3, inner_ring)
        painter.fillRect(field.right() - 1, field.top() + 1, 1, field.height() - 2, light)
        painter.fillRect(field.left() + 1, field.bottom() - 1, field.width() - 2, 1, light)
        painter.fillRect(field.right(), field.top(), 1, field.height(), white)
        painter.fillRect(field.left(), field.bottom(), field.width(), 1, white)
        if classic:
            buttons = self.subControlRect(QStyle.CC_SpinBox, option, QStyle.SC_SpinBoxUp, widget)
            painter.fillRect(buttons.adjusted(0, 0, 0, field.height() - 4 - buttons.height()), face)
        for sub_control, arrow, step_enabled in (
            (QStyle.SC_SpinBoxUp, SPIN_ARROW_UP, QAbstractSpinBox.StepUpEnabled),
            (QStyle.SC_SpinBoxDown, SPIN_ARROW_DOWN, QAbstractSpinBox.StepDownEnabled),
        ):
            button = self.subControlRect(QStyle.CC_SpinBox, option, sub_control, widget)
            pushed = bool(option.activeSubControls & sub_control and option.state & QStyle.State_Sunken)
            glyph = arrow
            if classic:
                if button.isEmpty():
                    continue
                if pushed:
                    painter.fillRect(button, shadow)
                    painter.fillRect(button.adjusted(1, 1, -1, -1), face)
                else:
                    self.paint_win95_raised_panel(painter, button, option.palette)
                left = (
                    button.left()
                    + (button.width() - button.height()) // 2
                    + max(3, (button.height() - 3) // 2)
                    + pushed
                )
                top = button.top() + (button.height() - 2) // 2 + pushed
                if option.buttonSymbols == QAbstractSpinBox.PlusMinus:
                    glyph = (".K.", "KKK", ".K.") if sub_control == QStyle.SC_SpinBoxUp else ("KKK",)
            else:
                paint_bitmap(
                    painter,
                    button.left(),
                    button.top(),
                    SPIN_BUTTON_PUSHED if pushed else SPIN_BUTTON_FACE,
                    {"W": white, "S": shadow, "K": black, ".": face, "L": light},
                )
                left, top = button.left() + SPIN_ARROW_AT[0] + pushed, button.top() + SPIN_ARROW_AT[1] + pushed
            if enabled and option.stepEnabled & step_enabled:
                paint_bitmap(painter, left, top, glyph, {"K": black})
            else:
                paint_bitmap(painter, left + 1, top + 1, glyph, {"K": white})
                paint_bitmap(painter, left, top, glyph, {"K": shadow})

    def drawComplexControl(self, control, option, painter, widget=None):
        if control == QStyle.CC_ScrollBar and self.look in CLASSIC_LOOKS:
            self.draw_win95_scrollbar(option, painter, widget)
            return
        if control == QStyle.CC_ComboBox and self.draw_scaled_combo(option, painter):
            return
        if control == QStyle.CC_SpinBox:
            self.draw_classic_spin_box(option, painter, widget)
            return
        if control == QStyle.CC_GroupBox and option.text and not option.subControls & QStyle.SC_GroupBoxCheckBox:
            draw = self.draw_group_box_120 if self.at_classic_120_dpi(painter) else self.draw_classic_group_box
            draw(option, painter, widget)
            return
        if control == QStyle.CC_Slider and self.win95_plain_slider(option):
            self.draw_win95_plain_slider(option, painter)
            if widget is not None and widget.property("showTrackbarFocus") and option.state & QStyle.State_HasFocus:
                paint_focus_dots(painter, QRectF(option.rect), inverted_colour(option.palette.window().color()))
            return
        if control == QStyle.CC_Slider and self.classic_slider(option):
            self.draw_classic_slider(option, painter)
            if not option.state & QStyle.State_Enabled:
                self.dither_disabled_slider_handle(option, painter, widget)
            return
        super().drawComplexControl(control, option, painter, widget)
        # A drop-down's field is white up to its 2px frame, and the window colour when disabled; Qt leaves the
        # button colour there, and a ring of it around the field (around the line edit of an editable one).
        if control == QStyle.CC_ComboBox:
            arrow = self.subControlRect(QStyle.CC_ComboBox, option, QStyle.SC_ComboBoxArrow, widget)
            inside = option.rect.adjusted(2, 2, -2, -2)
            inside.setRight(arrow.left() - 1)
            painter.fillRect(
                inside, option.palette.base() if option.state & QStyle.State_Enabled else option.palette.window()
            )
            if option.state & QStyle.State_HasFocus and not option.editable:
                self.paint_drop_down_focus(option, painter, inside.adjusted(1, 1, -1, -1))
            self.paint_drop_down_arrow(option, painter, arrow)
            self.paint_drop_down_light_edges(option, painter, arrow)
        if (
            control == QStyle.CC_Slider
            and not option.state & QStyle.State_Enabled
            and option.subControls & QStyle.SC_SliderHandle
        ):
            self.dither_disabled_slider_handle(option, painter, widget)

    def draw_scaled_scrollbar(self, option, painter, widget):
        """Paint scrollbar geometry on the physical grid, including disabled ranges."""
        transform = painter.deviceTransform()
        if transform.m11() != 1.25 or transform.m22() != 1.25:
            return False
        pressed = option.activeSubControls if option.state & QStyle.State_Sunken else QStyle.SC_None
        enabled = bool(option.state & QStyle.State_Enabled) and option.maximum > option.minimum
        if option.subControls != QStyle.SC_All:
            return False
        bounds = transform.mapRect(QRectF(option.rect))
        left, top, right, bottom = (floor(edge + 0.5) for edge in bounds.getCoords())
        width, height = right - left, bottom - top
        horizontal = option.orientation == Qt.Horizontal
        length, cross = (width, height) if horizontal else (height, width)
        stepper = SCROLLBAR_STEPPER_120
        if length <= 2 * stepper or cross < 18:
            return False

        palette = option.palette
        surface = QImage(width, height, QImage.Format_RGB32)
        tile = QImage(2, 2, QImage.Format_RGB32)
        tile.fill(palette.button().color())
        for x, y in CHECKER_HIGHLIGHT_PIXELS:
            tile.setPixelColor(x, y, palette.light().color())
        art = QPainter(surface)
        art.fillRect(surface.rect(), QBrush(QPixmap.fromImage(tile)))

        reverse = horizontal and option.direction == Qt.RightToLeft
        ends = (
            (QStyle.SC_ScrollBarAddLine, QStyle.SC_ScrollBarSubLine)
            if reverse
            else (
                QStyle.SC_ScrollBarSubLine,
                QStyle.SC_ScrollBarAddLine,
            )
        )
        panels = [(0, stepper, ends[0]), (length - stepper, stepper, ends[1])]
        if enabled:
            track = length - 2 * stepper
            value_range = option.maximum - option.minimum
            span = value_range + option.pageStep
            minimum = floor(self.pixelMetric(QStyle.PM_ScrollBarSliderMin, option, widget) * 1.25 + 0.5)
            thumb = min(track, max(minimum, (track * option.pageStep + span // 2) // span))
            travel = (track - thumb) * (option.sliderPosition - option.minimum) / value_range
            backward = option.upsideDown != (horizontal and option.direction == Qt.RightToLeft)
            offset = floor(travel + 0.5)
            start = stepper + (track - offset - thumb if backward else offset)
            if pressed & (QStyle.SC_ScrollBarSubPage | QStyle.SC_ScrollBarAddPage):
                # Apply the pressed checker to the page up to the painted thumb.
                # Keep the checker phase relative to the origin of the control.
                leading_page = QStyle.SC_ScrollBarAddPage if backward else QStyle.SC_ScrollBarSubPage
                low, high = (stepper, start) if pressed & leading_page else (start + thumb, length - stepper)
                region = QRect(low, 0, high - low, cross) if horizontal else QRect(0, low, cross, high - low)
                tile.fill(palette.dark().color())
                for x, y in CHECKER_HIGHLIGHT_PIXELS:
                    tile.setPixelColor(x, y, palette.shadow().color())
                art.fillRect(region, QBrush(QPixmap.fromImage(tile)))
            panels.insert(1, (start, thumb, QStyle.SC_ScrollBarSlider))
        for position, extent, part in panels:
            rect = QRect(position, 0, extent, cross) if horizontal else QRect(0, position, cross, extent)
            if enabled and pressed & part and part in ends:
                art.fillRect(rect, palette.shadow())
                art.fillRect(rect.adjusted(1, 1, -1, -1), palette.button())
            else:
                self.paint_win95_raised_panel(art, rect, palette)

        arrows = ("left", "right") if horizontal else ("up", "down")
        art.setPen(Qt.NoPen)
        cross_offset = (cross - SCROLLBAR_CROSS_120) // 2
        for offset, direction, part in zip((0, length - stepper), arrows, ends, strict=True):
            x0, y0 = (offset, cross_offset) if horizontal else (cross_offset, offset)
            shape = QPolygonF([QPointF(x0 + x, y0 + y) for x, y in arrow_points_120(direction)])
            if enabled and pressed & part:
                shape.translate(1, 1)
            if not enabled:
                art.setBrush(palette.light())
                art.drawPolygon(shape.translated(1, 1))
            art.setBrush(palette.buttonText() if enabled else palette.dark())
            art.drawPolygon(shape)
        art.end()
        target = transform.inverted()[0].mapRect(QRectF(left, top, width, height))
        painter.drawImage(target, surface)
        return True

    def draw_win95_scrollbar(self, option, painter, widget):
        if self.draw_scaled_scrollbar(option, painter, widget):
            return
        # Qt already draws the dithered track and pressed feedback. Replace the resting bevels and arrows.
        super().drawComplexControl(QStyle.CC_ScrollBar, option, painter, widget)
        palette = option.palette
        horizontal = option.orientation == Qt.Horizontal
        enabled = bool(option.state & QStyle.State_Enabled) and option.maximum > option.minimum
        pressed = option.activeSubControls if option.state & QStyle.State_Sunken else QStyle.SC_None
        for page in (QStyle.SC_ScrollBarSubPage, QStyle.SC_ScrollBarAddPage):
            if enabled and scrolls_a_view(widget) and option.subControls & page and not pressed & page:
                track = self.subControlRect(QStyle.CC_ScrollBar, option, page, widget)
                origin = option.rect.topLeft() if self.look in ("1995", "1998") else track.topLeft()
                self.paint_scrollbar_track(painter, track, origin, palette)
        for part in (QStyle.SC_ScrollBarSubLine, QStyle.SC_ScrollBarAddLine, QStyle.SC_ScrollBarSlider):
            if not option.subControls & part or pressed & part or (part == QStyle.SC_ScrollBarSlider and not enabled):
                continue
            rect = self.subControlRect(QStyle.CC_ScrollBar, option, part, widget)
            if rect.width() < 4 or rect.height() < 4:
                continue
            self.paint_win95_raised_panel(painter, rect, palette)
            if part != QStyle.SC_ScrollBarSlider:
                forward = part == QStyle.SC_ScrollBarAddLine
                if horizontal and option.direction == Qt.RightToLeft:
                    forward = not forward
                if not enabled:
                    self.draw_win95_scrollbar_arrow(
                        painter,
                        rect.translated(1, 1),
                        horizontal,
                        forward,
                        palette.light(),
                    )
                ink = palette.buttonText() if enabled else palette.dark()
                self.draw_win95_scrollbar_arrow(painter, rect, horizontal, forward, ink)

    @staticmethod
    def paint_scrollbar_track(painter, rect, origin, palette):
        """The checker of a list's own bar, white at its origin: the bar's corner on 95 and 98, while 2000 and XP start
        afresh on each side of the thumb."""
        painter.save()
        painter.setBrushOrigin(origin)
        painter.fillRect(rect, palette.light())
        painter.fillRect(rect, QBrush(palette.button().color(), Qt.Dense4Pattern))
        painter.restore()

    @staticmethod
    def paint_win95_raised_panel(painter, rect, palette, *, light_first=False, open_end=False, fill=True):
        if fill:
            painter.fillRect(rect, palette.button())
        lights = (palette.light(), palette.midlight()) if light_first else (palette.midlight(), palette.light())
        for depth, (leading, trailing) in enumerate(zip(lights, (palette.shadow(), palette.dark()), strict=True)):
            line = rect.adjusted(depth, depth, -depth, -depth)
            if line.isEmpty():
                break
            width = rect.right() - line.left() + 1 if open_end else line.width()
            painter.fillRect(line.left(), line.top(), width, 1, leading)
            painter.fillRect(line.left(), line.top(), 1, line.height() - 1, leading)
            painter.fillRect(line.left(), line.bottom(), width, 1, trailing)
            if not open_end:
                painter.fillRect(line.right(), line.top(), 1, line.height(), trailing)

    @staticmethod
    def draw_win95_scrollbar_arrow(painter, rect, horizontal, forward, ink):
        # Four rows of a symmetric triangle, rotated for the horizontal buttons.
        if horizontal and (rect.width() < 8 or rect.height() < 9):
            return
        if not horizontal and (rect.width() < 9 or rect.height() < 8):
            return
        if horizontal:
            left = rect.left() + (rect.width() - 8) // 2 + (2 if forward else 1)
            top = rect.top() + (rect.height() - 7) // 2
        else:
            left = rect.left() + (rect.width() - 8) // 2
            top = rect.top() + (rect.height() - 4) // 2
        for offset in range(4):
            run = 2 * offset + 1
            if horizontal:
                x = left + (3 - offset if forward else offset)
                painter.fillRect(x, top + 3 - offset, 1, run, ink)
            else:
                y = top + (3 - offset if forward else offset)
                painter.fillRect(left + 3 - offset, y, run, 1, ink)

    def dither_disabled_slider_handle(self, option, painter, widget):
        """The classic track bar greys its thumb with the 50% dither (tests/test_qt_controls_reference.py)."""
        from PySide6.QtWidgets import QSlider

        handle = self.subControlRect(QStyle.CC_Slider, option, QStyle.SC_SliderHandle, widget)
        ticks = option.tickPosition
        above, below = (
            ticks in (QSlider.TicksAbove, QSlider.TicksBothSides),
            ticks in (QSlider.TicksBelow, QSlider.TicksBothSides),
        )
        horizontal = option.orientation == Qt.Horizontal
        for x, y in slider_handle_inside(handle.width(), handle.height(), horizontal, above, below):
            if (x + y) % 2 == 0:
                painter.fillRect(handle.left() + x, handle.top() + y, 1, 1, option.palette.light())

    def paint_drop_down_light_edges(self, option, painter, button):
        """The sunken field's inner bottom and right edges and the arrow button's outer top and left edges are the 3D
        light, as Windows drew them (tests/test_control_panel_components_reference.py); Qt leaves the face there."""
        light, rect = option.palette.midlight().color(), option.rect
        painter.fillRect(rect.left() + 1, rect.bottom() - 1, rect.width() - 2, 1, light)
        painter.fillRect(rect.right() - 1, rect.top() + 1, 1, rect.height() - 2, light)
        if option.state & QStyle.State_Sunken:
            return
        painter.fillRect(button.left(), button.top(), button.width() - 1, 1, light)
        painter.fillRect(button.left(), button.top(), 1, button.height() - 1, light)

    def paint_drop_down_focus(self, option, painter, focus):
        """The focused drop-down's field, as the originals drew it (tests/references/win98datetime04.png): the highlight
        a pixel inside the white, and on its edge the dotted focus rectangle, every other dot inverted, the rest
        black."""
        highlight = option.palette.highlight().color()
        painter.fillRect(focus, highlight)
        inverted = QColor(255 - highlight.red(), 255 - highlight.green(), 255 - highlight.blue())
        origin = option.rect.topLeft()
        edge = [(x, y) for x in range(focus.left(), focus.right() + 1) for y in (focus.top(), focus.bottom())]
        edge += [(x, y) for y in range(focus.top() + 1, focus.bottom()) for x in (focus.left(), focus.right())]
        for x, y in edge:
            painter.fillRect(x, y, 1, 1, inverted if (x - origin.x() + y - origin.y()) % 2 == 0 else QColor("#000000"))

    def paint_drop_down_arrow(self, option, painter, button):
        """The originals' 7-5-3-1 arrow in the middle of the button; disabled, engraved."""
        painter.fillRect(button.adjusted(2, 2, -2, -2), option.palette.button())
        pushed = 1 if option.state & QStyle.State_Sunken else 0
        left = button.left() + (button.width() - 7) // 2 + pushed
        top = button.top() + (button.height() - 5) // 2 + pushed
        if option.state & QStyle.State_Enabled:
            paint_bitmap(painter, left, top, DROP_DOWN_ARROW, {"K": option.palette.buttonText().color()})
            return
        paint_bitmap(painter, left + 1, top + 1, DROP_DOWN_ARROW, {"K": option.palette.light().color()})
        paint_bitmap(painter, left, top, DROP_DOWN_ARROW, {"K": option.palette.dark().color()})

    def subControlRect(self, control, option, sub_control, widget=None):
        if (
            self.look in CLASSIC_LOOKS
            and control == QStyle.CC_ScrollBar
            and sub_control in (QStyle.SC_ScrollBarSlider, QStyle.SC_ScrollBarSubPage, QStyle.SC_ScrollBarAddPage)
        ):
            return self.win95_scrollbar_rect(option, sub_control, widget)
        if control == QStyle.CC_SpinBox:
            rect = option.rect
            if self.look in CLASSIC_LOOKS:
                if sub_control == QStyle.SC_SpinBoxFrame:
                    return rect
                interior = rect.adjusted(2, 2, -2, -2)
                button_width = 15 if option.buttonSymbols != QAbstractSpinBox.NoButtons else 0
                up = QRect(interior.right() - button_width + 1, interior.top(), button_width, interior.height() // 2)
                zones = {
                    QStyle.SC_SpinBoxEditField: interior.adjusted(0, 0, -button_width, 0),
                    QStyle.SC_SpinBoxUp: up,
                    QStyle.SC_SpinBoxDown: up.translated(0, interior.height() - up.height()),
                }
                if sub_control in zones:
                    return QStyle.visualRect(option.direction, rect, zones[sub_control])
            button_width, button_height = SPIN_BUTTON
            field = QRect(rect.left(), rect.top(), rect.width() - button_width, rect.height())
            spin_rects = {
                QStyle.SC_SpinBoxFrame: field,
                QStyle.SC_SpinBoxEditField: field.adjusted(2, 2, -2, -2),
                QStyle.SC_SpinBoxUp: QRect(field.right() + 1, rect.top(), button_width, button_height),
                QStyle.SC_SpinBoxDown: QRect(
                    field.right() + 1, rect.top() + button_height, button_width, button_height
                ),
            }
            if sub_control in spin_rects:
                return spin_rects[sub_control]
        if control == QStyle.CC_GroupBox and sub_control == QStyle.SC_GroupBoxLabel and option.text:
            label = super().subControlRect(control, option, sub_control, widget)
            frame = super().subControlRect(control, option, QStyle.SC_GroupBoxFrame, widget)
            origin = (GROUP_TITLE_INK, GROUP_TITLE_DROP)
            if self.follows_96_dpi_originals:
                origin = GROUP_TITLE_ORIGIN_96[self.look]
            return label.translated(frame.left() + origin[0] - label.left(), origin[1])
        if control == QStyle.CC_Slider and self.win95_plain_slider(option):
            groove, thumb = self.win95_slider_rects(option)
            if sub_control == QStyle.SC_SliderHandle:
                return self.orient_slider_rect(thumb, option)
            if sub_control == QStyle.SC_SliderGroove:
                return self.orient_slider_rect(groove, option)
        if control == QStyle.CC_Slider and self.classic_slider(option):
            if sub_control == QStyle.SC_SliderHandle:
                return QRect(
                    option.rect.left() + self.slider_handle_left(option),
                    option.rect.top(),
                    len(SLIDER_THUMB[0]),
                    len(SLIDER_THUMB),
                )
            if sub_control == QStyle.SC_SliderGroove:
                return QRect(option.rect.left(), option.rect.top() + SLIDER_GROOVE_TOP, option.rect.width(), 4)
        return super().subControlRect(control, option, sub_control, widget)

    def win95_scrollbar_rect(self, option, part, widget):
        groove = super().subControlRect(QStyle.CC_ScrollBar, option, QStyle.SC_ScrollBarGroove, widget)
        horizontal = option.orientation == Qt.Horizontal
        track = max(0, groove.width() if horizontal else groove.height())
        value_range = option.maximum - option.minimum
        page = option.pageStep
        if value_range > 0:
            span = value_range + page
            minimum = self.pixelMetric(QStyle.PM_ScrollBarSliderMin, option, widget)
            thumb = min(track, max(minimum, (track * page + (span - 1) // 2) // span))
            travelled = (track - thumb) * (option.sliderPosition - option.minimum)
            offset = (travelled + value_range // 2) // value_range
        else:
            thumb, offset = track, 0
        backward = option.upsideDown != (horizontal and option.direction == Qt.RightToLeft)
        if part == QStyle.SC_ScrollBarSlider:
            start, length = offset, thumb
        elif part == QStyle.SC_ScrollBarSubPage:
            start, length = 0, offset
        else:
            start, length = offset + thumb, track - offset - thumb
        if backward:
            start = track - start - length
        if horizontal:
            return QRect(groove.left() + start, groove.top(), length, groove.height())
        return QRect(groove.left(), groove.top() + start, groove.width(), length)

    def at_classic_120_dpi(self, painter):
        transform = painter.deviceTransform()
        return self.look in CLASSIC_LOOKS and transform.m11() == transform.m22() == 1.25

    def sizeFromContents(self, contents, option, size, widget=None):
        if contents == QStyle.CT_TabBarTab and option.shape == QTabBar.RoundedNorth:
            insets = (option.position in (option.TabPosition.Beginning, option.TabPosition.OnlyOneTab)) + (
                option.position in (option.TabPosition.End, option.TabPosition.OnlyOneTab)
            )
            if self.look in CLASSIC_LOOKS and self.caption_dpi == "120":
                # Twenty logical rows give a 23px header and 2px pane overlap at 125%.
                width = max(option.fontMetrics.horizontalAdvance(option.text) + 10, 34)
                return QSize(width + insets * TAB_INSET, max(20, option.fontMetrics.height() + 6))
            return QSize(tab_width(option.fontMetrics, option.text) + insets * TAB_INSET, TAB_HEIGHT)
        if contents == QStyle.CT_SpinBox:
            return QSize(size.width() + SPIN_BUTTON[0] + 4, SPIN_HEIGHT)
        if contents == QStyle.CT_Slider and self.win95_plain_slider(option):
            if option.orientation == Qt.Horizontal:
                return size.expandedTo(QSize(27, 25))
            return size.expandedTo(QSize(25, 27))
        if contents == QStyle.CT_Slider and self.classic_slider(option):
            from PySide6.QtWidgets import QSlider

            ticks = SLIDER_TICK_GAP + SLIDER_TICK_ROWS if option.tickPosition == QSlider.TicksBelow else 0
            return QSize(size.width(), len(SLIDER_THUMB) + ticks)
        grown = super().sizeFromContents(contents, option, size, widget)
        if (
            contents == QStyle.CT_HeaderSection
            and isinstance(widget, QHeaderView)
            and self.is_report_view_120(widget.parentWidget())
            and option.icon.isNull()
            and option.orientation == Qt.Horizontal
        ):
            grown.setHeight(max(size.height(), grown.height() - 5))
            return grown
        if contents == QStyle.CT_ItemViewItem and self.win95_tree(widget):
            grown.setHeight(max(grown.height(), 16))
        elif contents == QStyle.CT_ItemViewItem and self.tree_at_120_dpi(widget):
            grown.setHeight(TREE_ROW_LOGICAL_120)
        elif contents == QStyle.CT_HeaderSection and self.win95_horizontal_header(widget):
            grown.setHeight(grown.height() - 4)
        elif contents == QStyle.CT_ToolButton and self.win95_toolbar_label(option, widget):
            # The common controls of Windows 95 pad a captioned button two pixels less than its successors'.
            narrow = self.look == "1995" or self.caption_dpi == "120"
            grown.setWidth(grown.width() - (4 if narrow else 2))
        elif contents == QStyle.CT_ComboBox:
            grown.setHeight(grown.height() + 1)  # the originals' lists are a row taller than Qt's
            if self.look in CLASSIC_LOOKS and self.caption_dpi == "120":
                grown.setHeight(max(size.height() + 2, 19))
        elif contents == QStyle.CT_MenuBar and self.look in CLASSIC_LOOKS:
            grown.setHeight(max(grown.height(), 18))
        return grown

    def draw_classic_radio_button(self, option, painter, widget):
        """The circle where Qt puts it; the caption a pixel lower and closer to it than Qt's, and the focus
        rectangle hugging the caption's ink (tests/test_mouse_page.py, from Mouse Properties)."""
        from PySide6.QtWidgets import QStyleOptionButton, QStyleOptionFocusRect

        indicator = QStyleOptionButton(option)
        indicator.rect = self.subElementRect(QStyle.SE_RadioButtonIndicator, option, widget)
        self.drawPrimitive(QStyle.PE_IndicatorRadioButton, indicator, painter, widget)
        # A widget's "captionGap" property asks for the caption further from the circle than the usual
        # RADIO_CAPTION_GAP, as some originals space theirs.
        wider = (widget.property("captionGap") or RADIO_CAPTION_GAP) - RADIO_CAPTION_GAP if widget else 0
        label = QStyleOptionButton(option)
        label.rect = self.subElementRect(QStyle.SE_RadioButtonContents, option, widget).translated(
            wider - RADIO_CAPTION_SHIFT,
            -1 if widget is not None and widget.property("nativeCaption") else RADIO_CAPTION_DROP,
        )
        self.drawControl(QStyle.CE_RadioButtonLabel, label, painter, widget)
        if option.state & QStyle.State_HasFocus and option.text:
            focus = QStyleOptionFocusRect()
            focus.palette, focus.state = option.palette, option.state
            metrics = QFontMetrics(widget.font() if widget else painter.font())
            ink = metrics.boundingRect(label.rect, Qt.AlignLeft | Qt.AlignVCenter | Qt.TextShowMnemonic, option.text)
            focus.rect = ink.adjusted(*RADIO_FOCUS_INSETS)
            self.drawPrimitive(QStyle.PE_FrameFocusRect, focus, painter, widget)

    def pixelMetric(self, metric, option=None, widget=None):
        if metric == QStyle.PM_TreeViewIndentation and self.follows_96_dpi_originals and isinstance(widget, QTreeView):
            return 19
        if metric == QStyle.PM_TreeViewIndentation and self.tree_at_120_dpi(widget):
            return TREE_INDENT_LOGICAL_120
        if (
            metric in (QStyle.PM_ToolBarFrameWidth, QStyle.PM_ToolBarItemMargin)
            and self.look in CLASSIC_LOOKS
            and isinstance(widget, QToolBar)
        ):
            return 0
        if metric == QStyle.PM_ScrollBarSliderMin and self.follows_96_dpi_originals:
            return 8
        if metric == QStyle.PM_TabBarBaseOverlap:
            return TAB_SEAM
        if metric in (QStyle.PM_TabBarTabOverlap, QStyle.PM_TabBarTabShiftHorizontal, QStyle.PM_TabBarTabShiftVertical):
            return 0
        if metric in (QStyle.PM_IndicatorWidth, QStyle.PM_IndicatorHeight):
            return 13
        if metric in (QStyle.PM_ExclusiveIndicatorWidth, QStyle.PM_ExclusiveIndicatorHeight):
            return 12
        if metric == QStyle.PM_SliderLength:
            return len(SLIDER_THUMB[0])
        if metric in (QStyle.PM_SliderThickness, QStyle.PM_SliderControlThickness):
            return len(SLIDER_THUMB)
        return super().pixelMetric(metric, option, widget)

    def is_report_view_120(self, widget):
        classic_120 = self.look in CLASSIC_LOOKS and self.caption_dpi == "120"
        if not classic_120 or not isinstance(widget, QAbstractItemView) or widget.property("rootIsDecorated"):
            return False
        headers = widget.findChildren(QHeaderView, options=Qt.FindDirectChildrenOnly)
        return any(header.orientation() == Qt.Horizontal and not header.isHidden() for header in headers)

    def subElementRect(self, element, option, widget=None):
        rect = super().subElementRect(element, option, widget)
        if (
            element == QStyle.SE_ShapedFrameContents
            and rect.top() - option.rect.top() == 2
            and self.is_report_view_120(widget)
        ):
            origin = widget.mapTo(widget.window(), QPoint()).y()
            # At this backing-store phase one logical row already covers the two-pixel frame.
            first_row_height = floor((origin + 1) * 1.25 + 0.5) - floor(origin * 1.25 + 0.5)
            return rect.adjusted(0, -int(first_row_height == 2), 0, 0)
        if element == QStyle.SE_ItemViewItemText and self.list_at_120_dpi(widget):
            rect.translate(1 if option.direction == Qt.RightToLeft else -1, 0)
        if self.follows_96_dpi_originals and element == QStyle.SE_ItemViewItemText and not is_drop_down_list(widget):
            leading = -1 if option.direction == Qt.RightToLeft else 1
            if isinstance(widget, QListView):
                rect.translate(-leading, 0)
            elif isinstance(widget, QTreeView):
                if self.win95_tree(widget):
                    rect.translate(-leading, -1)
                else:
                    first_cell = REPORT_FIRST_CELL_INDENT_96.get(self.look, 1)
                    rect.translate(leading * (first_cell if option.index.column() == 0 else 3), 0)
        if element == QStyle.SE_LineEditContents and isinstance(widget, QLineEdit):
            spin_editor = isinstance(widget.parentWidget(), QAbstractSpinBox)
            if spin_editor and self.look in CLASSIC_LOOKS and window_scale(widget) == 1.25:
                # Move only the editor's text contents, retaining the real
                # field, caret, selection and button hit geometry.
                leading = 1 if option.direction == Qt.RightToLeft else -1
                rect.translate(leading, -3)
            elif self.look in CLASSIC_LOOKS and window_scale(widget) == 1.25 and widget.hasFrame():
                leading = 1 if option.direction == Qt.RightToLeft else -1
                masked = widget.echoMode() in (QLineEdit.Password, QLineEdit.PasswordEchoOnEdit)
                rect.translate(leading, -4 if masked else -3)
            elif widget.font().family() == "Chicago95 Windows 95" or self.follows_96_dpi_originals:
                masked = widget.echoMode() in (QLineEdit.Password, QLineEdit.PasswordEchoOnEdit)
                # A Win32 edit starts its line at the top of the field, whatever its height; Qt centres it.
                spin_rise = max(rect.height() - widget.fontMetrics().height(), 0) // 2
                rect.translate(-1, -spin_rise if spin_editor else -3 if masked else -2)
        return rect

    def styleHint(self, hint, option=None, widget=None, return_data=None):
        if hint == QStyle.SH_LineEdit_PasswordCharacter:
            look = self.look or look_settings()["style"]
            if look in CLASSIC_LOOKS:
                return ord(classic_password_character(look))
        return super().styleHint(hint, option, widget, return_data)


_CLASSIC_STYLE = []


def classic_style():
    """One shared style; made again when the application has replaced and deleted the previous one."""
    import shiboken6

    if not _CLASSIC_STYLE or not shiboken6.isValid(_CLASSIC_STYLE[0]):
        _CLASSIC_STYLE[:] = [ClassicStyle("Windows")]
    style = _CLASSIC_STYLE[0]
    style.look = selected_look()
    style.caption_dpi = look_settings()["captionDpi"]
    return style


class PlainDisabledTextStyle(ClassicStyle):
    """Fields (combo boxes, edits, spin boxes) show disabled text plain grey;
    the originals engrave only captions and labels."""

    def styleHint(self, hint, option=None, widget=None, return_data=None):
        if hint == QStyle.SH_EtchDisabledText:
            return 0
        if hint == QStyle.SH_ComboBox_PopupFrameStyle:
            return int(QFrame.Box | QFrame.Plain)
        return super().styleHint(hint, option, widget, return_data)


_FIELD_STYLE = []


def field_style():
    if widget_style() != "classic":
        return QApplication.style()
    if not _FIELD_STYLE:
        _FIELD_STYLE.append(PlainDisabledTextStyle("Windows"))
    style = _FIELD_STYLE[0]
    style.look = selected_look()
    style.caption_dpi = look_settings()["captionDpi"]
    return style


def read_only_field(edit):
    """A field that only shows text (a wizard's result): read only, on the window colour instead of white,
    its selection still navy with white letters (tests/test_qt_controls_reference.py)."""
    edit.setReadOnly(True)
    palette = edit.palette()
    palette.setColor(QPalette.Base, palette.color(QPalette.Window))
    edit.setPalette(palette)
    return edit


def plain_disabled_text(widget):
    """Gives a field the originals' disabled look: grey text, no engraving, on the window colour.
    Under Luna the application style already draws fields and is left on them."""
    if widget_style() != "classic":
        return widget
    widget.setStyle(field_style())
    return widget


LIST_ROW_HEIGHT = 13  # a list's rows (tests/references/listbox-selected.png)
DROP_DOWN_ROWS = 8  # rows an open drop-down shows before it scrolls (tests/references/combo-open.png)


class ListRowDelegate(QStyledItemDelegate):
    def sizeHint(self, option, index):
        hint = super().sizeHint(option, index)
        hint.setHeight(LIST_ROW_HEIGHT)
        return hint


def popup_item_bounds(painter, view, index, rect, row_height):
    """Map the item's face to the popup's physical pixel grid."""
    transform = painter.deviceTransform()
    bounds = transform.mapRect(QRectF(rect))
    first = view.visualRect(index.siblingAtRow(0)).topLeft()
    left, right = floor(bounds.left()), floor(bounds.right())
    height = floor(row_height * transform.m22())
    top = floor(transform.map(QPointF(first)).y()) + index.row() * height
    return QRectF(left, top, right - left, height)


def classic_combo(combo):
    """A drop-down as the originals had it: plain grey when disabled, and a list with a 1px black border,
    13px rows and eight rows before it scrolls."""
    if widget_style() != "classic":
        return combo
    plain_disabled_text(combo)
    combo.setMaxVisibleItems(DROP_DOWN_ROWS)
    combo.view().setItemDelegate(ListRowDelegate(combo.view()))
    return combo


def sunken_panel():
    panel = QFrame()
    panel.setFrameStyle(QFrame.Panel | QFrame.Sunken)
    panel.setLineWidth(2)
    return panel


def etched_line():
    line = QFrame()
    line.setFrameShape(QFrame.HLine)
    line.setFrameShadow(QFrame.Sunken)
    return line


# The window decoration Setup installs: its close button is the dialogs' too.
DECORATION = os.path.expanduser("~/.local/share/aurorae/themes/Chicago95")
DIALOG_FRAME, DIALOG_TITLE = 3, 18
CLOSE_FACE = (16, 14)


# At 120 DPI the decoration's close-120.svg holds the 21x19 face in device pixels, 2 right and 1 down in its cell;
# help-120.svg holds the help face at the cell's left, as the guests draw it two pixels before the close button.
CLOSE_FACE_120, CLOSE_CELL_120 = (21, 19), (25, 20)


def paint_bevel_rings(painter, rect, rings):
    """One-pixel rings from the outside in, each as (top and left, bottom and right)."""
    left, top, w, h = rect.getRect()
    for depth, (top_left, bottom_right) in enumerate(rings):
        painter.fillRect(left + depth, top + depth, w - 2 * depth - 1, 1, top_left)
        painter.fillRect(left + depth, top + depth, 1, h - 2 * depth - 1, top_left)
        painter.fillRect(left + depth, top + h - 1 - depth, w - 2 * depth, 1, bottom_right)
        painter.fillRect(left + w - 1 - depth, top + depth, 1, h - 2 * depth, bottom_right)


def gdi_blend_row(start, end, width):
    """One row of GDI's horizontal GradientFill: each channel advances by a truncated 8.24 fixed-point step
    and is truncated again, so the end colour itself comes first on the column after the row."""
    row = QImage(width, 1, QImage.Format_RGB32)
    ends = zip(start.getRgb()[:3], end.getRgb()[:3], strict=True)
    channels = [(first, ((last - first) << 24) // width) for first, last in ends]
    for column in range(width):
        row.setPixelColor(column, 0, QColor(*(first + (column * step >> 24) for first, step in channels)))
    return row


class ClassicDialog(QDialog):
    """A dialog that draws its own frame and title bar, as the originals' dialogs look and the window
    decoration can't: a 3px raised frame (light and dark, white and shadow, face), an 18px title with
    no icon, the caption 2px into it, the title's gradient ending 2px before the close button and
    holding its end colour behind it, and the close button 2px in from the title's corner. The
    contents go in body; dragging the title moves the dialog (tests/test_shutdown_reference.py)."""

    def __init__(self, title, style, body_size, body_inset=DIALOG_FRAME, help_button=False, close_button=True):
        super().__init__()
        self.setWindowTitle(title)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.style = style
        self.help_button = help_button
        self.close_button = close_button
        self.body_inset = body_inset
        self.held = False  # the close button, pressed and the mouse still on it
        width, height = body_size
        self.setFixedSize(width + 2 * body_inset, height + DIALOG_FRAME * 2 + DIALOG_TITLE)
        self.body = QWidget(self)
        self.body.setGeometry(body_inset, DIALOG_FRAME + DIALOG_TITLE, width, height)

    def resize_body(self, width, height):
        self.setFixedSize(width + 2 * self.body_inset, height + DIALOG_FRAME * 2 + DIALOG_TITLE)
        self.body.resize(width, height)

    def title_rect(self):
        return QRect(DIALOG_FRAME, DIALOG_FRAME, self.width() - 2 * DIALOG_FRAME, DIALOG_TITLE)

    def close_rect(self):
        """The close button's face: 16x14, 2px below and left of the title's top-right corner."""
        if not self.close_button:
            return QRect()
        title = self.title_rect()
        return QRect(title.right() + 1 - 2 - CLOSE_FACE[0], title.top() + 2, *CLOSE_FACE)

    def help_rect(self):
        """The help button's face, 2px left of the close button's."""
        return self.close_rect().translated(-18, 0)

    def caption_font(self):
        return ui_font(bold=True, look=self.style)

    def frame_scale(self):
        """Device pixels per frame pixel: at 120 DPI Windows keeps each frame ring one device pixel wide and
        enlarges the title, so the frame is painted on the device grid."""
        return 1.25 if window_scale(self) == 1.25 else 1

    def frame_size(self):
        """In frame pixels; half a device pixel rounds up, as Qt's backing store does."""
        scale = self.frame_scale()
        return floor(self.width() * scale + 0.5), floor(self.height() * scale + 0.5)

    def title_state(self):
        """Only the active window's title is in the active colours."""
        return "active" if self.isActiveWindow() else "inactive"

    def caption_baseline(self, title):
        """In frame pixels; the 120 DPI captures set Tahoma a row below the MS Sans Serif strike."""
        if self.frame_scale() == 1:
            return QPointF(title.left() + 2, title.top() + 13)
        return QPointF(title.left() + 2, title.top() + 16 + int(self.style in NT_CLASSIC_FONT_FAMILIES))

    def paintEvent(self, _event):
        scheme = read_scheme()
        face, bevel = scheme["face"], bevel_colors(scheme["face"], bevel_for_style(self.style))
        painter = QPainter(self)
        painter.fillRect(self.rect(), face)
        white = QColor("#ffffff")
        scale = self.frame_scale()
        painter.scale(1 / scale, 1 / scale)
        w, h = self.frame_size()
        paint_bevel_rings(
            painter, QRect(0, 0, w, h), [(bevel["light"], bevel["dark"]), (white, bevel["shadow"]), (face, face)]
        )
        large = scale == 1.25
        title = QRect(DIALOG_FRAME, DIALOG_FRAME, w - 2 * DIALOG_FRAME, floor(DIALOG_TITLE * scale + 0.5))
        close_size = CLOSE_FACE_120 if large else CLOSE_FACE
        close = QRect(title.right() + 1 - 2 - close_size[0], title.top() + 2, *close_size)
        help_face = close.translated(-2 - close.width(), 0) if large else self.help_rect()
        gradient_start = title.left()
        gradient_end = close.left() - 2 if self.close_button else title.right() + 1
        if self.help_button and self.style in NT_CLASSIC_FONT_FAMILIES:
            gradient_end = help_face.left() - 2
            if self.style == "2001" and large:
                # Match XP's blend across the face behind the caption buttons.
                gradient_start += 1.5
                gradient_end += 3.25
        state = self.title_state()
        blend = scheme[f"title_{state}"], scheme[f"title_{state}_blend"]
        if not large:
            # GradientFill holds its end colour behind the buttons; 2000's and XP's run right up to a help button.
            nt_help = self.help_button and self.style in NT_CLASSIC_FONT_FAMILIES
            blend_end = help_face.left() if nt_help else gradient_end
            painter.fillRect(title, blend[1])
            blended = QRect(title.left(), title.top(), blend_end - title.left(), title.height())
            painter.drawImage(blended, gdi_blend_row(*blend, blended.width()))
        else:
            gradient = QLinearGradient(gradient_start, 0, gradient_end, 0)
            gradient.setColorAt(0, blend[0])
            gradient.setColorAt(1, blend[1])
            painter.fillRect(title, gradient)
        caption_font = self.caption_font()
        if large:
            caption_font = device_grid_font(caption_font, scale)
            caption_font.setHintingPreference(QFont.PreferFullHinting)
        painter.setFont(caption_font)
        painter.setPen(scheme[f"title_{state}_text"])
        painter.drawText(self.caption_baseline(title), self.windowTitle())
        from PySide6.QtSvg import QSvgRenderer

        # Each element covers its button's cell, the face a row down: the close cell is 18 wide with the
        # face at its right, the help cell 16 wide.
        close_cell = QRectF(close.left() - 2, close.top() - 1, *(CLOSE_CELL_120 if large else (18, 16)))
        buttons = []
        if self.close_button:
            buttons.append(("close-120.svg" if large else "close.svg", close_cell, "pressed" if self.held else state))
        if self.help_button:
            help_cell = QRectF(help_face.left(), help_face.top() - 1, *(CLOSE_CELL_120 if large else (16, 16)))
            buttons.append(("help-120.svg" if large else "help.svg", help_cell, state))
        for file, cell, button_state in buttons:
            button = QSvgRenderer(os.path.join(DECORATION, file))
            element = {"active": "active-center", "inactive": "inactive-center", "pressed": "pressed-center"}[
                button_state
            ]
            if button.isValid():
                button.render(painter, element if button.elementExists(element) else "active-center", cell)
        painter.end()

    def changeEvent(self, event):
        if event.type() == QEvent.ActivationChange:
            self.update()
        super().changeEvent(event)

    def mousePressEvent(self, event):
        """The close button sinks while held and closes on release over it, as the decoration's do."""
        if self.close_rect().contains(event.position().toPoint()):
            self.held = True
            self.update()
        elif self.title_rect().contains(event.position().toPoint()) and self.windowHandle():
            self.windowHandle().startSystemMove()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton and self.held != self.close_rect().contains(event.position().toPoint()):
            self.held = not self.held
            self.update()

    def mouseReleaseEvent(self, event):
        if self.held:
            self.held = False
            self.update()
            if self.close_rect().contains(event.position().toPoint()):
                self.reject()


def dialog_frame_class(luna=None):
    """The class of the look's dialogs: one that draws its own classic frame, or under Luna a plain window KWin
    decorates."""
    if not (widget_style() in ("aero", "luna") if luna is None else luna):
        return ClassicDialog
    import chicago95lunaframe

    return chicago95lunaframe.LunaDialogFrame


def dialog_frame(title, style, body_size, body_inset=DIALOG_FRAME, help_button=False):
    return dialog_frame_class()(title, style, body_size, body_inset, help_button)
