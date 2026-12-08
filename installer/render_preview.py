"""Render one installer choice in the preview process's private Qt configuration."""

import configparser
import json
import os
import runpy
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from types import SimpleNamespace

from model import COMPONENTS, FIELDS, OS_NAMES, ROOT, backend, validate
from PySide6.QtCore import QBuffer, QCoreApplication, QEvent, QIODevice, QRect, QSize, Qt, QUrl
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPalette, QPixmap
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import QApplication, QLabel

COMPONENT_FIELDS = {
    "base": "widget-style",
    "look": "look",
    "taskbar": "panel",
    "startmenu": "start-menu-style",
    "controlpanel": "control-panel-style",
    "background": "background",
    "desktop": "look",
    "splash": "splash",
    "plymouth": "boot-style",
    "sddm": "login-style",
    "clippy": "clippy",
    "explorer": "explorer",
    "screensaver": "saver",
    "sounds": "sounds",
    "animations": "wobbly",
    "mouse": "cursor",
    "icons": "icons",
}


def settings(key, value, state):
    look = value if key == "look" else state.get("look", "1995")
    if look not in OS_NAMES:
        raise ValueError("Unknown desktop theme.")
    result = backend.read_key_values(ROOT / f"looks/{look}.conf")
    result.update({k.upper().replace("-", "_"): v for k, v in (state | {key: value}).items()})
    if result.get("LOGIN_LOGO") == "start":
        result["LOGIN_LOGO"] = result["START_LOGO"]
    result["FACE"] = result["FACE"] or "192,192,192"
    result["SELECTION"] = result["SELECTION"] or "0,0,128"
    return result | {"LOOK": look, "REPO": str(ROOT)}


def write_config(folder, values):
    def write(name, sections):
        config = configparser.ConfigParser(interpolation=None)
        config.optionxform = str
        config.read_dict(sections)
        with (folder / name).open("w") as stream:
            config.write(stream, space_around_delimiters=False)

    write(
        "chicago95rc",
        {
            "StartMenu": {
                "style": values["START_MENU_STYLE"],
                "bannerText": values["BANNER_TEXT"],
                "bannerBackground": values["BANNER_BG"],
                "bannerTextColor": values["BANNER_FG"],
            },
            "Look": {
                "widgetStyle": values["WIDGET_STYLE"],
                "taskbarStyle": values["TASKBAR_STYLE"],
                "controlPanelStyle": values["CONTROL_PANEL_STYLE"],
                "decoration": values["DECORATION"],
                "bevel": values["BEVEL"],
            },
        },
    )

    def rgb(value):
        return ",".join(map(str, QColor(value).getRgb()[:3]))

    active, inactive = (values[key].split(",") for key in ("TITLE_ACTIVE", "TITLE_INACTIVE"))
    write(
        "kdeglobals",
        {
            "Colors:Window": {"BackgroundNormal": values["FACE"]},
            "Colors:Button": {"BackgroundNormal": values["FACE"]},
            "Colors:Selection": {"BackgroundNormal": values["SELECTION"]},
            "WM": {
                "activeBackground": rgb(active[0]),
                "activeBlend": rgb(active[-1]),
                "inactiveBackground": rgb(inactive[0]),
                "inactiveBlend": rgb(inactive[-1]),
            },
        },
    )
    setup = folder / "chicago95/setup.conf"
    setup.parent.mkdir(exist_ok=True)
    setup.write_text("".join(f"{key}={value}\n" for key, value in values.items()))


def grab(widget):
    widget.show()
    QApplication.processEvents()
    return widget.grab()


def qml_image(source, size, properties):
    view = QQuickWidget()
    view.setResizeMode(QQuickWidget.SizeRootObjectToView)
    view.setFixedSize(size)
    view.setInitialProperties(properties)
    view.setSource(QUrl.fromLocalFile(str(source)))
    if view.rootObject() is None:
        raise ValueError(
            f"{source.stem} preview unavailable: " + "; ".join(error.description() for error in view.errors())
        )
    view.show()
    QApplication.processEvents()
    image = QPixmap.fromImage(view.grabFramebuffer())
    view.setSource(QUrl())
    view.close()
    return image


def task_strip(panel, values, width):
    style = values["TASKBAR_STYLE"]
    parts = Path(os.environ["XDG_CONFIG_HOME"]) / "parts"
    base = ROOT / "plasmoids"
    start = base / "org.chicago95.start/contents/ui"
    tasks = base / "org.chicago95.tasks/contents/ui"
    if style == "luna":
        panel["luna_previews"]().copy_panel_parts(ROOT / "luna", parts)
        start = parts / "start/contents/ui/luna"
        tasks = parts / "tasks/contents/ui/luna"
    if style == "aero":
        shutil.copytree(ROOT / "aero/plasmoids/org.chicago95.tasks/contents/ui", parts)
        shutil.copy(tasks / "PixelAlignedIcon.qml", parts)
        tasks = parts / "aero"
        start = ROOT / "aero/plasmoids/org.chicago95.start/contents/ui/aero"
    quick = values.get("QUICK_LAUNCH", "auto")
    group = values.get("TASK_GROUPING", "auto")
    logo = values["START_LOGO"]
    properties = {
        "themes": str(parts.parent / "data/plasma/desktoptheme"),
        "startSource": QUrl.fromLocalFile(str(start / "StartButton.qml")),
        "taskSource": QUrl.fromLocalFile(str(tasks / "TaskButton.qml")),
        "logo": QUrl.fromLocalFile(str(panel["picture_file"](logo, ROOT))),
        "icon": QUrl.fromLocalFile(str(ROOT / "data/desktop-icons/native/2000/documents.png")),
        "label": values.get("START_TEXT", "Start"),
        "look": values["LOOK"],
        "style": style,
        "bevel": values["BEVEL"],
        "face": QColor(*map(int, values["FACE"].split(","))),
        "stockLogo": logo in ("flag", "xp"),
        "quickLaunch": quick == "yes" or (quick == "auto" and values["LOOK"] != "1995"),
        "grouped": group == "always" or (group == "auto" and style == "aero"),
        "taskWidth": min(width, int(values.get("TASK_BUTTON_WIDTH", 0)) or (60 if style == "aero" else 128)),
    }
    height = int(values.get("PANEL", {"aero": 40, "luna": 30}.get(style, 28)))
    return qml_image(ROOT / "installer/TaskbarPreview.qml", QSize(width, min(256, height)), properties)


def decorated_run(panel, values):
    dialog = panel["load_tool"]("chicago95-run").RunDialog(history=[])
    dialog.show()
    QApplication.processEvents()
    style = values["DECORATION"]
    if style == "classic" and isinstance(dialog, panel["chicago95ui"].ClassicDialog):
        return dialog.grab()
    client = getattr(dialog, "body", dialog).grab()
    folder = Path(os.environ["XDG_CONFIG_HOME"]) / "data"
    name = {"classic": "Chicago95", "aero": "Chicago95Aero", "luna": "Chicago95Luna"}[style]
    artwork = folder / "aurorae/themes" / name
    source = ROOT if style == "classic" else ROOT / style
    artwork.parent.mkdir(parents=True, exist_ok=True)
    artwork.symlink_to(source / "aurorae/theme", target_is_directory=True)
    package = folder / "kwin/decorations/org.chicago95.setup-preview"
    caption = ROOT / "aero/aurorae/caption" if style == "aero" else ROOT / "aurorae/caption"
    shutil.copytree(caption, package)
    shutil.copy(ROOT / "aurorae/Theme.js", package / "contents/ui")
    if style == "aero":
        shutil.copy(ROOT / "aurorae/caption/contents/ui/CaptionInput.qml", package / "contents/ui")
    renderer = Path("/usr/share/kwin/aurorae/aurorae.qml")
    if not renderer.is_file():
        raise ValueError("The KWin Aurorae renderer is unavailable.")
    configure = runpy.run_path(str(ROOT / "aero/aurorae/install_caption.py"))["configure"]
    configure(package, artwork, renderer)
    metadata = package / "metadata.json"
    manifest = json.loads(metadata.read_text())
    manifest["KPlugin"]["Id"] = package.name
    metadata.write_text(json.dumps(manifest))
    layout = configparser.ConfigParser()
    layout.read(artwork / f"{name}rc")
    metrics = layout["Layout"]
    top = sum(metrics.getint(key) for key in ("TitleHeight", "TitleEdgeTop", "TitleEdgeBottom"))
    left = metrics.getint("BorderLeft")
    size = client.size() + QSize(left + metrics.getint("BorderRight"), top + metrics.getint("BorderBottom"))
    frame = qml_image(ROOT / "installer/DecorationPreview.qml", size, {})
    with QPainter(frame) as painter:
        painter.drawPixmap(left, top, client)
    return frame


def paint_desktop_icons(painter, values):
    from chicago95appliers import desktop_icon_images, desktop_icon_source, desktop_icons_chosen, desktop_link_name

    choices = backend.Choices(values)
    setup = SimpleNamespace(choices=choices, repo=ROOT)
    painter.setPen(Qt.white)
    for index, icon in enumerate(desktop_icons_chosen(choices)):
        images = desktop_icon_images(setup, icon, values["START_MENU_STYLE"])
        image = images.get("EmptyIcon") or images.get("Icon")
        pixmap = QPixmap(str(image)).scaled(32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        y = 8 + index * 75
        painter.drawPixmap((88 - pixmap.width()) // 2, y, pixmap)
        name = desktop_link_name(desktop_icon_source(setup, icon))
        painter.drawText(QRect(2, y + 34, 84, 36), Qt.AlignHCenter | Qt.TextWordWrap, name)


def desktop(panel, values, background_only):
    dimensions, scale = values.get("SCREEN", "640x400@1").split("@")
    width, height = map(int, dimensions.split("x"))
    logical = QSize(max(1, round(width / float(scale))), max(1, round(height / float(scale))))
    screen = QPixmap(
        logical.scaled(1280, 800, Qt.KeepAspectRatio) if logical.width() > 1280 or logical.height() > 800 else logical
    )
    screen.fill(QColor(values["BACKGROUND_COLOR"]))
    with QPainter(screen) as painter:
        if values.get("BACKGROUND_MODE") == "image":
            image = QPixmap(str(ROOT / values["BACKGROUND_IMAGE"]))
            if image.isNull():
                raise ValueError("The selected wallpaper is unavailable.")
            if values["BACKGROUND_FILL"] == "cover":
                image = image.scaled(screen.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                painter.drawPixmap(
                    (screen.width() - image.width()) // 2, (screen.height() - image.height()) // 2, image
                )
            if values["BACKGROUND_FILL"] != "cover":
                painter.drawPixmap(screen.rect(), image)
        if background_only:
            return screen
        paint_desktop_icons(painter, values)
        window = decorated_run(panel, values)
        painter.drawPixmap((screen.width() - window.width()) // 2, (screen.height() - window.height()) // 2, window)
        strip = task_strip(panel, values, screen.width())
        painter.drawPixmap(0, screen.height() - strip.height(), strip)
    return screen


def cursor_sample(values, size):
    theme = "Chicago95_Animated_Hourglass_Cursors_HiDPI"
    if values["WIDGET_STYLE"] == "aero":
        theme = "Windows-7-Aero-Cursors_Default"
    roots = [
        Path.home() / ".icons",
        Path.home() / ".local/share/icons",
        Path("/usr/share/icons"),
        Path(os.environ.get("CHICAGO95_SRC", Path.home() / "src/Chicago95")) / "Cursors",
    ]
    path = next((p for root in roots if (p := root / theme / "cursors/left_ptr").is_file()), None)
    if path is None:
        raise ValueError(f"Pointer artwork from {theme} is unavailable.")
    data = path.read_bytes()
    count = struct.unpack_from("<I", data, 12)[0]
    entries = struct.iter_unpack("<III", data[16 : 16 + count * 12])
    _, _, offset = min((entry for entry in entries if entry[0] == 0xFFFD0002), key=lambda entry: abs(entry[1] - size))
    header, _, _, _, width, height = struct.unpack_from("<6I", data, offset)
    image = QImage(data[offset + header :], width, height, width * 4, QImage.Format_ARGB32_Premultiplied)
    return QPixmap.fromImage(image.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation))


def firefox_preferences(values):
    firefox = shutil.which("firefox")
    if not firefox:
        raise ValueError("Install Firefox to preview its preferences.")
    import firefox_chrome

    profile = Path(os.environ["XDG_CONFIG_HOME"]) / "firefox"
    chrome = profile / "chrome"
    chrome.mkdir(parents=True)
    shutil.copy(ROOT / "config/firefox-user.js", profile / "user.js")
    style = values["WIDGET_STYLE"]
    if style == "classic":
        chrome.joinpath("userChrome.css").write_text(
            firefox_chrome.user_chrome(firefox_chrome.chicago95ui.read_scheme(), values["BEVEL"])
        )
    if style == "aero":
        shutil.copy(ROOT / "aero/firefox-controls.css", chrome / "userChrome.css")
    shot = profile / "preferences.png"
    subprocess.run(
        [
            firefox,
            "--headless",
            "--no-remote",
            "--profile",
            str(profile),
            "--window-size",
            "900,650",
            "--screenshot",
            str(shot),
            "about:preferences",
        ],
        cwd=profile,
        env=os.environ | {"HOME": str(profile.parent), "MOZ_CRASHREPORTER_DISABLE": "1"},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=15,
        check=True,
    )
    return QPixmap(str(shot))


def draw(key, value, values):
    from previews import icon_gallery

    if key == "firefox":
        return firefox_preferences(values)
    if key == "icons":
        return icon_gallery(value)
    if key == "cursor":
        return cursor_sample(values, int(value))
    if key in ("font", "font-scope", "font-smoothing"):
        sample = QLabel("File    Edit    View\n\nThe quick brown fox jumps over the lazy dog.\nAa Bb Cc   0123456789")
        font = QFont(values.get("FONT", "Sans Serif"))
        if values.get("FONT_SCOPE") == "none":
            font = QApplication.font()
        font.setStyleStrategy(QFont.PreferAntialias if values.get("FONT_SMOOTHING") == "yes" else QFont.NoAntialias)
        sample.setFont(font)
        sample.setMargin(8)
        return grab(sample)
    panel = runpy.run_path(str(ROOT / "bin/chicago95-control-panel"))
    if key == "winamp":
        skin = Path.home() / ".qmmp/skins/base-2.91.wsz"
        if not skin.is_file():
            raise ValueError("The Winamp Base 2.91 skin is unavailable.")
        with zipfile.ZipFile(skin) as archive:
            main = next((name for name in archive.namelist() if Path(name).name.lower() == "main.bmp"), None)
            if main is None:
                raise ValueError("The selected skin has no main window artwork.")
            return QPixmap.fromImage(QImage.fromData(archive.read(main)))
    if key == "lockscreen":
        look = values["LOOK"]
        source = ROOT / "sddm/Chicago95Plasma/ClassicLockScreen.qml"
        props = {"userName": os.environ.get("USER", "User")}
        if look in ("2000", "2001"):
            props.update(
                {"modern": True, "xpClassic": look == "2001", "desktopColor": QColor(values["BACKGROUND_COLOR"])}
            )
        if look == "aero":
            source = ROOT / "sddm/Chicago95Plasma/AeroLockScreen.qml"
        if look == "luna":
            source = ROOT / "luna/lockscreen/LunaLockScreen.qml"
        return qml_image(source, QSize(640, 480), props)
    if key == "switcher":
        with tempfile.TemporaryDirectory() as tmp:
            ui = Path(tmp) / "ui"
            shutil.copytree(ROOT / "kwin-tabbox/chicago95/contents/ui", ui)
            shutil.copytree(ROOT / "luna/kwin-tabbox", ui / "luna", dirs_exist_ok=True)
            scene = ui / "Preview.qml"
            scene.write_text(
                "import QtQuick\nSwitcherBox { model: ListModel {\n"
                'ListElement { caption: "Documents"; icon: "folder" } } }'
            )
            return qml_image(scene, QSize(379, 114), {"look": values["LOOK"]})
    if key in ("extras", "branding"):
        tool = panel["load_tool"]("chicago95-sysprops")
        return grab(tool.build_window(tool.gather_system_facts()))
    if key == "notifications":
        tool = panel["load_tool"]("chicago95-notifyd")
        return grab(tool.NotificationPopup(tool.sample_notifications()[0]))
    if key == "clippy":
        tool = panel["load_tool"]("chicago95-clippy")
        pack = ROOT / "data/clippy"
        animations = tool.parse_agent_js((pack / "agent.js").read_text())
        sprites = tool.SpriteSheet(QPixmap(str(pack / "map.png")), QSize(124, 93))
        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp) / "assistant.png"
            tool.render_screenshot(animations, sprites, QApplication.font(), image)
            return QPixmap(str(image))
    if key in ("screen", "look", "background"):
        return desktop(panel, values, key == "background")
    if key in ("panel", "task-button-width", "quick-launch", "task-grouping", "start-text", "taskbar-style"):
        return task_strip(panel, values, 480)
    if key in ("start-menu-style", "banner-text", "BANNER_BG", "BANNER_FG"):
        menu = panel["load_tool"]("chicago95-startmenu").build_menu()
        menu.adjustSize()
        return menu.grab()
    if key in ("TITLE_ACTIVE", "TITLE_INACTIVE"):
        sample = panel["AppearancePreview"]()
        sample.show_colors(values["TITLE_ACTIVE"], values["TITLE_INACTIVE"], values["BACKGROUND_COLOR"], values["LOOK"])
        return grab(sample)
    if key in ("widget-style", "decoration"):
        return decorated_run(panel, values)
    if key == "wobbly":
        window = panel["ControlPanel"]()
        return grab(panel["effects_tab"](values | {"ANIM_WOBBLY": value}, window.actions))
    if key == "explorer":
        window = panel["ControlPanel"]()
        return grab(panel["explorer_tab"](values, window.actions))
    if key == "control-panel-style":
        return grab(panel["ControlPanel"]())
    if key == "start-logo":
        return QPixmap(str(panel["picture_file"](value, ROOT)))
    if key in ("login-style", "LOGIN_TITLE", "LOGIN_MESSAGE", "LOGIN_ICON", "LOGIN_LOGO", "TAGLINE"):
        return screen_image(panel["LogOnPreview"](), values)
    loading_fields = (
        "boot-style",
        "splash",
        "EDITION",
        "COMPANY",
        "COMPANY_LOGO",
        "LOADING_TEXT",
        "LOADING_FOOTER",
        "SPLASH_IMAGE",
    )
    if key not in loading_fields:
        raise ValueError(f"No embedded preview is available for {key}.")
    view = panel["AfterLogOnPreview" if key == "splash" else "LoadingPreview"]()
    view.fit((640, 480), 1)
    return screen_image(view, values)


def screen_image(view, values):
    view.refresh(values)
    view.show()
    QApplication.processEvents()
    if view.dialog() is None:
        raise ValueError("The selected screen’s QML dependencies are unavailable.")
    return QPixmap.fromImage(view.grabFramebuffer())


def main():
    key, value, state = json.load(sys.stdin)
    if key == "component" and value not in COMPONENTS:
        raise ValueError("Unknown Setup component.")
    if key == "component":
        component = value
        key = COMPONENT_FIELDS.get(component, component)
        value = state.get(key, COMPONENTS[component])
    if key not in FIELDS and key not in COMPONENTS:
        raise ValueError("Unknown preview option.")
    if (
        key in FIELDS
        and (not key.isupper() or FIELDS[key].kind == "image")
        and (key, value) != ("LOGIN_LOGO", "aero-flag")
    ):
        validate(key, value)
    if value == "waving-flag" and not (Path.home() / ".local/share/chicago95/waving-flag.png").is_file():
        raise ValueError("The waving flag artwork is unavailable.")
    values = settings(key, value, state)
    with tempfile.TemporaryDirectory() as scratch:
        os.environ["XDG_CONFIG_HOME"] = scratch
        folder = Path(scratch)
        write_config(folder, values)
        # KSvg resolves panel artwork through the Plasma theme, independent of the Qt widget style.
        style = values["TASKBAR_STYLE"]
        theme = ROOT / style / "plasma-style/theme" if style in ("luna", "aero") else ROOT / "plasma-style/theme"
        local_theme = folder / "data/plasma/desktoptheme/SetupPreview"
        local_theme.parent.mkdir(parents=True)
        local_theme.symlink_to(theme, target_is_directory=True)
        os.environ["XDG_DATA_DIRS"] = os.pathsep.join(
            [str(folder / "data"), os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share")]
        )
        (folder / "plasmarc").write_text("[Theme]\nname=SetupPreview\n")
        sys.path.insert(0, str(ROOT / "luna/lib"))
        import chicago95ui

        os.environ["XDG_DATA_HOME"] = str(folder / "data")
        app = chicago95ui.make_app("Control Panel" if key == "control-panel-style" else "Setup preview")
        if values["WIDGET_STYLE"] == "aero":
            palette = app.palette()
            for role in (QPalette.WindowText, QPalette.ButtonText, QPalette.Text):
                palette.setColor(QPalette.Active, role, Qt.black)
                palette.setColor(QPalette.Inactive, role, Qt.black)
            app.setPalette(palette)
            app.setStyleSheet(app.styleSheet() + " QLabel { color: black; }")
        image = draw(key, value, values)
        data = QBuffer()
        data.open(QIODevice.WriteOnly)
        if image.isNull() or not image.save(data, "PNG"):
            raise ValueError("The selected preview could not be rendered.")
        sys.stdout.buffer.write(bytes(data.data()))
        # QML objects still queued for deletion corrupt the heap when they die at interpreter exit.
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        app.quit()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print(str(error))
        sys.exit(1)
