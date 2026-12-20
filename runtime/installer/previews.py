"""Render the selected option using project artwork or a live sample."""

import json
import os
import signal
import sys
import tempfile
from pathlib import Path

from model import DATA, ROOT
from PySide6.QtCore import QProcess, QProcessEnvironment, QRect, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QLabel


def sound_sample(value):
    checkout = Path(os.getenv("CHICAGO95_SRC", Path.home() / "src/Chicago95"))
    for directory in (
        ROOT / "data/sound-themes",
        Path(os.getenv("XDG_DATA_HOME", Path.home() / ".local/share")) / "sounds",
        checkout / "sounds",
        Path("/usr/share/sounds"),
    ):
        for ext in ("ogg", "wav", "oga"):
            sample = directory / value / "stereo" / f"desktop-login.{ext}"
            if sample.is_file():
                return sample
    return None


def sound_url(value):
    sample = sound_sample(value)
    if sample:
        return QUrl.fromLocalFile(str(sample))
    upstream = {
        "Chicago95": "grassmunk/Chicago95/master/sounds/Chicago95/stereo/desktop-login.wav",
        "Windows7": "Pendrag00n/Windows7Sounds/0c0c85f2d0a8205f85582cb94a9f6520dfb9b8ae/sounds/Windows Logon Sound.wav",
    }
    return QUrl("https://raw.githubusercontent.com/" + upstream[value]) if value in upstream else QUrl()


def icon_gallery(theme):
    desktop, panel = {
        "chicago95": ("1995", "win95"),
        "se98": ("1998", "win98"),
        "classicos2000": ("2000", "win2k"),
        "windowsxp": ("2001", "winxp"),
        "windows7": ("aero", "win7"),
    }[theme]
    desktop_dir = ROOT / "data/desktop-icons/native" / desktop
    panel_dir = ROOT / DATA / "native" / panel
    if theme == "windows7":
        samples = [
            ("Recycle Bin", desktop_dir / "recycle.png"),
            ("Network", panel_dir / "network-and-internet.png"),
            ("Programs", panel_dir / "programs.png"),
            ("Hardware", panel_dir / "hardware-and-sound.png"),
            ("User Accounts", panel_dir / "user-accounts-and-family-safety.png"),
            ("Appearance", panel_dir / "appearance-and-personalization.png"),
        ]
    else:
        personal = "Inbox" if desktop == "1995" else "Documents"
        samples = [
            ("My Computer", desktop_dir / "computer.png"),
            (personal, desktop_dir / f"{personal.lower()}.png"),
            ("Network", desktop_dir / "network.png"),
            ("Recycle Bin", desktop_dir / "recycle.png"),
            ("Display", panel_dir / "display.png"),
            ("Mouse", panel_dir / "mouse.png"),
        ]
    gallery = QPixmap(344, 212)
    gallery.fill(QColor("#008080"))
    with QPainter(gallery) as painter:
        painter.setPen(Qt.white)
        for i, (caption, path) in enumerate(samples):
            icon = QPixmap(str(path))
            if icon.isNull():
                raise ValueError(f"Preview image unavailable: {path}")
            icon = icon.scaled(
                48, 48, Qt.KeepAspectRatio, Qt.FastTransformation if desktop != "aero" else Qt.SmoothTransformation
            )
            x, y = i % 3 * 114, i // 3 * 106
            painter.drawPixmap(x + (114 - icon.width()) // 2, y + 16 + (48 - icon.height()) // 2, icon)
            painter.drawText(QRect(x, y + 66, 114, 36), Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, caption)
    return gallery


class PreviewLabel(QLabel):
    """Render the latest choice offscreen without blocking navigation or applying a theme."""

    def __init__(self):
        super().__init__()
        self.process = QProcess(self)
        self.process.setUnixProcessParameters(QProcess.UnixProcessFlag.CreateNewSession)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.failed)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.start_render)
        self.scratch = None
        self.request = None
        self.generation = 0
        self.running_generation = 0

    def cancel_render(self):
        self.request = None
        self.stop_worker()

    def stop_worker(self):
        self.generation += 1
        self.timer.stop()
        pid = self.process.processId()
        if pid:
            try:
                os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                self.process.kill()

    def preview(self, key, value, state):
        self.cancel_render()
        messages = {
            "sounds": "Use Play sample to hear the selected login sound.",
            "saver": "Use Run screensaver to see the selected screensaver.",
            "idle": f"The screensaver starts after {value} minutes of inactivity.",
        }
        if key in messages:
            self.setText(messages[key])
            return
        if key == "icons":
            self.setPixmap(icon_gallery(value))
            return
        self.request = (key, value, dict(state))
        self.setText("Rendering preview…")
        if self.isVisible():
            self.timer.start(80)

    def showEvent(self, event):
        super().showEvent(event)
        if self.request and self.text() == "Rendering preview…":
            self.timer.start(0)

    def hideEvent(self, event):
        super().hideEvent(event)
        self.stop_worker()

    def start_render(self):
        if self.request is None or self.process.state() != QProcess.NotRunning:
            return
        self.running_generation = self.generation
        self.scratch = tempfile.TemporaryDirectory(prefix="chicago95-preview-")
        env = QProcessEnvironment.systemEnvironment()
        env.insert("QT_QPA_PLATFORM", "offscreen")
        env.insert("QT_QUICK_BACKEND", "software")
        env.insert("QT_SCALE_FACTOR", "1")
        env.insert("TMPDIR", self.scratch.name)
        env.insert("XDG_CONFIG_HOME", self.scratch.name)
        env.insert("XDG_CACHE_HOME", self.scratch.name)
        self.process.setProcessEnvironment(env)
        self.process.start(sys.executable, [str(ROOT / "installer/render_preview.py")])
        self.process.write(json.dumps(self.request).encode())
        self.process.closeWriteChannel()

    def failed(self, error):
        if error == QProcess.FailedToStart:
            self.setText(self.process.errorString())

    def finished(self, code, _status):
        output = bytes(self.process.readAllStandardOutput())
        self.process.readAllStandardError()
        self.scratch.cleanup()
        if self.request is None:
            return
        if not self.isVisible():
            return
        if self.running_generation != self.generation:
            self.timer.start(0)
            return
        image = QPixmap()
        if code == 0 and image.loadFromData(output, "PNG"):
            target = image.size().boundedTo(self.size())
            self.setPixmap(image.scaled(target, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            return
        self.setText(output.decode(errors="replace").strip() or "Preview unavailable on this system.")
