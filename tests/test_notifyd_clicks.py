"""The window that holds the alerts is a tall see-through column: only the alerts in it take the mouse."""

import json
import os
import shutil
import sys
from pathlib import Path

import pytest
from conftest import REPO, load_script
from plasma_session import quote, run_session
from PySide6.QtCore import QEvent, QPoint, QRect
from PySide6.QtGui import QRegion
from PySide6.QtWidgets import QApplication

SCREEN = (1280, 800)
HOST = QRect(940, 180, 340, 620)
ABOVE_THE_ALERT, ON_THE_ALERT = (1100, 300), (1100, 775)

WINDOW_BEHIND = """
import json, sys
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget

class Behind(QWidget):
    clicks = []
    def mousePressEvent(self, event):
        self.clicks.append([round(event.globalPosition().x()), round(event.globalPosition().y())])
        Path(sys.argv[1]).write_text(json.dumps(self.clicks))

app = QApplication(sys.argv)
window = Behind(None, Qt.Window | Qt.FramelessWindowHint)
window.showMaximized()
app.exec()
"""

KWIN_RULE = f"""[General]
count=1
rules=alerts
[alerts]
title=chicago95-notifyd-host
titlematch=1
position={HOST.x()},{HOST.y()}
positionrule=2
above=true
aboverule=2
"""

SESSION = """#!/bin/sh
{python} behind.py clicks.json &
behind=$!
sleep 2
{python} {notifyd} &
alerts=$!
sleep 2
alert() {{ notify-send -t 60000 "$1" "World"; sleep 1; }}
click() {{ {python} {pointer} "move:$1" wait:0.3 click:left wait:0.5; }}
alert First
click {above}
click {on}
sleep 1
click {on}
alert Second
click {above}
click {on}
kill $alerts $behind
"""


@pytest.fixture
def notifyd(qt_app, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    (tmp_path / "chicago95rc").write_text("[Animations]\nANIM_NOTIFICATIONS=none\n")
    return load_script("chicago95-notifyd")


@pytest.fixture
def stack(notifyd):
    popup_stack = notifyd.PopupStack()
    yield popup_stack
    popup_stack.host.close()
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)


def show_alert(notifyd, stack, notification_id):
    stack.show(notifyd.Notification(notification_id, "Test", "", "Hello", "World", [], {}, 5000))


def mouse_area(stack):
    return stack.host.windowHandle().mask()


def test_space_around_two_alerts_leaves_the_mouse_to_the_windows_behind(notifyd, stack):
    show_alert(notifyd, stack, 1)
    show_alert(notifyd, stack, 2)

    upper, lower = (stack.popups[key].geometry() for key in (1, 2))
    assert mouse_area(stack) == QRegion(upper).united(QRegion(lower))


def test_closed_alert_gives_its_place_back_at_once(notifyd, stack):
    show_alert(notifyd, stack, 1)
    place = stack.popups[1].geometry()
    stack.close(1, notifyd.CLOSED_DISMISSED)

    # An empty mask would mean the whole window takes the mouse.
    assert (mouse_area(stack).isEmpty(), mouse_area(stack).intersects(place)) == (False, False)


def test_moving_alert_takes_the_mouse_where_it_is_now(notifyd, stack):
    show_alert(notifyd, stack, 1)
    stack.popups[1].move(QPoint(200, 30))

    assert mouse_area(stack) == QRegion(stack.popups[1].geometry())


@pytest.mark.skipif(
    not all(map(shutil.which, ("kwin_wayland", "notify-send", "kscreen-doctor"))), reason="needs KWin and notify-send"
)
def test_clicks_reach_the_window_behind_everywhere_but_on_the_alert(tmp_path):
    config, runtime = tmp_path / "config", tmp_path / "run"
    config.mkdir()
    runtime.mkdir(mode=0o700)
    (config / "kwinrulesrc").write_text(KWIN_RULE)
    (tmp_path / "behind.py").write_text(WINDOW_BEHIND)
    script = tmp_path / "session.sh"
    script.write_text(
        SESSION.format(
            python=quote(sys.executable),
            notifyd=quote(str(REPO / "bin/chicago95-notifyd")),
            pointer=quote(str(Path(__file__).with_name("eis_pointer.py"))),
            above="{},{}".format(*ABOVE_THE_ALERT),
            on="{},{}".format(*ON_THE_ALERT),
        )
    )
    environment = {
        **os.environ,
        "HOME": str(tmp_path),
        "XDG_CONFIG_HOME": str(config),
        "XDG_RUNTIME_DIR": str(runtime),
        "QT_QPA_PLATFORM": "wayland",
        "KWIN_WAYLAND_NO_PERMISSION_CHECKS": "1",
    }
    environment.pop("WAYLAND_DISPLAY", None)
    environment.pop("DISPLAY", None)
    run_session(tmp_path, script, environment, SCREEN)

    # The second click dismisses the first alert, so the third one finds nothing in its way.
    clicks = json.loads((tmp_path / "clicks.json").read_text())
    assert clicks == [list(ABOVE_THE_ALERT), list(ON_THE_ALERT), list(ABOVE_THE_ALERT)]
