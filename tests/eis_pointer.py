"""Drives KWin's pointer through its libei server (org.kde.KWin.EIS.RemoteDesktop), for tests that need a
right-click or a hover in the headless session.

Usage: eis_pointer.py STEP...  where a STEP is move:X,Y  press:left|right  release:left|right  click:left|right
                              or snapshot:NAME to save NAME.png while the pointer state is held
or wait:SECONDS. Coordinates are in the compositor's logical pixels.
"""

import ctypes
import json
import os
import subprocess
import sys
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path
from select import select

import dbus
from dbus.mainloop.glib import DBusGMainLoop

POINTER_ABSOLUTE, BUTTON = 1 << 1, 1 << 5
SEAT_ADDED, DEVICE_ADDED, DEVICE_RESUMED = 3, 5, 8
BUTTONS = {"left": 0x110, "right": 0x111}
LIBEI = ctypes.CDLL("libei.so.1")
for name in ("ei_new_sender", "ei_get_event", "ei_event_get_seat", "ei_event_get_device"):
    getattr(LIBEI, name).restype = ctypes.c_void_p
LIBEI.ei_now.restype = ctypes.c_uint64
LIBEI.ei_device_pointer_motion_absolute.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.c_double]
LIBEI.ei_device_button_button.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_bool]
LIBEI.ei_device_frame.argtypes = [ctypes.c_void_p, ctypes.c_uint64]


def connect():
    DBusGMainLoop(set_as_default=True)
    remote = dbus.SessionBus().get_object("org.kde.KWin", "/org/kde/KWin/EIS/RemoteDesktop")
    descriptor, _cookie = remote.connectToEIS(dbus.Int32(7), dbus_interface="org.kde.KWin.EIS.RemoteDesktop")
    context = ctypes.c_void_p(LIBEI.ei_new_sender(None))
    LIBEI.ei_setup_backend_fd(context, descriptor.take())
    return context


def resumed_pointer(context):
    deadline = time.time() + 10
    while time.time() < deadline:
        LIBEI.ei_dispatch(context)
        event = LIBEI.ei_get_event(context)
        while event:
            kind = LIBEI.ei_event_get_type(ctypes.c_void_p(event))
            device = LIBEI.ei_event_get_device(ctypes.c_void_p(event))
            if kind == SEAT_ADDED:
                LIBEI.ei_seat_bind_capabilities(
                    ctypes.c_void_p(LIBEI.ei_event_get_seat(ctypes.c_void_p(event))), POINTER_ABSOLUTE, BUTTON, 0
                )
            if kind == DEVICE_ADDED:
                LIBEI.ei_device_ref(ctypes.c_void_p(device))
            if kind == DEVICE_RESUMED and LIBEI.ei_device_has_capability(ctypes.c_void_p(device), POINTER_ABSOLUTE):
                return ctypes.c_void_p(device)
            LIBEI.ei_event_unref(ctypes.c_void_p(event))
            event = LIBEI.ei_get_event(context)
        time.sleep(0.05)
    raise RuntimeError("KWin offered no absolute pointer")


def emit(context, device, action):
    action(device)
    LIBEI.ei_device_frame(device, LIBEI.ei_now(context))
    LIBEI.ei_dispatch(context)


def record_window_state(work, snapshot):
    path = work / "snapshot-window-states" / f"{snapshot}.js"
    if path.is_file():
        bus = dbus.SessionBus()
        scripting = bus.get_object("org.kde.KWin", "/Scripting")
        script_id = scripting.loadScript(
            str(path),
            snapshot,
            dbus_interface="org.kde.kwin.Scripting",
            signature="ss",
        )
        script = bus.get_object("org.kde.KWin", f"/Scripting/Script{script_id}")
        script.run(dbus_interface="org.kde.kwin.Script")


def run_step(context, device, step):
    verb, _, argument = step.partition(":")
    if verb == "wait":
        time.sleep(float(argument))
        return
    if verb == "snapshot":
        work = Path(os.environ["WORK"])
        record_window_state(work, argument)
        subprocess.run(["spectacle", "-b", "-n", "-f", "-o", work / f"{argument}.png"], check=True, timeout=15)
        return
    if verb == "capture-drag":
        # Keep dragging throughout Spectacle startup and capture a moving compositor frame.
        x, y, distance = map(int, argument.split(","))
        output = os.path.join(os.environ["WORK"], "drag.png")
        with subprocess.Popen(["spectacle", "-b", "-n", "-f", "-o", output]) as shot:
            for tick in range(500):
                phase = tick % 40
                position = x + distance * (phase if phase <= 20 else 40 - phase) / 20
                emit(context, device, lambda d, px=position: LIBEI.ei_device_pointer_motion_absolute(d, px, y))
                time.sleep(0.012)
                if shot.poll() is not None:
                    break
            shot.wait(timeout=5)
        return
    if verb == "move":
        x, y = map(float, argument.split(","))
        emit(context, device, lambda d: LIBEI.ei_device_pointer_motion_absolute(d, x, y))
        return
    buttons = {"press": [True], "release": [False], "click": [True, False]}[verb]
    for pressed in buttons:
        emit(context, device, lambda d, pressed=pressed: LIBEI.ei_device_button_button(d, BUTTONS[argument], pressed))
        time.sleep(0.05)


def wait_for_recording(capture):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if capture.poll() is not None:
            raise RuntimeError(f"Spectacle exited before recording started ({capture.returncode})")
        graph = json.loads(subprocess.check_output(["pw-dump"], timeout=5))
        for entry in graph:
            if entry["type"] != "PipeWire:Interface:Node":
                continue
            info = entry["info"]
            props = info["props"]
            if (
                info["state"] == "running"
                and props.get("media.class") == "Stream/Input/Video"
                and props.get("node.name") == "spectacle"
            ):
                return
        time.sleep(0.1)
    raise RuntimeError("Spectacle did not start receiving video from the isolated PipeWire server")


def wait_for_bus_message(stream, member):
    deadline = time.monotonic() + 30
    data = b""
    while (remaining := deadline - time.monotonic()) > 0 and select([stream], [], [], remaining)[0]:
        chunk = os.read(stream.fileno(), 4096)
        if not chunk:
            break
        data += chunk
        if f"member={member}".encode() in data:
            return
    raise RuntimeError(f"timed out waiting for {member} on the isolated session bus")


def stop(process):
    if process.poll() is None:
        process.terminate()
        process.wait(timeout=10)


@contextmanager
def isolated_pipewire():
    """Start PipeWire before KWin and its portals try to connect."""
    with ExitStack() as processes:
        processes.callback(stop, subprocess.Popen(["pipewire"]))
        deadline = time.monotonic() + 10
        while not os.path.exists(os.path.join(os.environ["XDG_RUNTIME_DIR"], "pipewire-0")):
            if time.monotonic() >= deadline:
                raise RuntimeError("the isolated PipeWire server did not start")
            time.sleep(0.05)
        processes.callback(stop, subprocess.Popen(["wireplumber"]))
        yield


def record(steps, output):
    """Record the nested KWin output using the session's PipeWire server."""
    target, *steps = steps
    if not target.startswith("select-window:"):
        raise ValueError("screen recording requires a point in the window used to select the output")
    rule = "type='method_call',interface='org.kde.KWin',member='queryWindowInfo'"
    with ExitStack() as processes:
        bus = dbus.SessionBus()
        service = "org.freedesktop.Notifications"
        if bus.name_has_owner(service):
            notifications = dbus.Interface(bus.get_object(service, "/org/freedesktop/Notifications"), service)
            cookie = notifications.Inhibit("org.kde.spectacle", "Visual test capture", dbus.Dictionary(signature="sv"))
            processes.callback(notifications.UnInhibit, cookie)
        monitor = subprocess.Popen(["dbus-monitor", "--session", rule], stdout=subprocess.PIPE)
        processes.callback(monitor.stdout.close)
        processes.callback(stop, monitor)
        wait_for_bus_message(monitor.stdout, "NameLost")
        capture = subprocess.Popen(["spectacle", "-R", "s", "-b", "-n", "-o", output])
        processes.callback(stop, capture)
        # Spectacle asks KWin to pick a window on the output before starting the stream.
        wait_for_bus_message(monitor.stdout, "queryWindowInfo")
        main([target.replace("select-window:", "move:", 1), "wait:0.2", "click:left"])
        wait_for_recording(capture)
        main(steps)
        subprocess.run(["spectacle", "-R", "s", "-b", "-n"], check=True, timeout=15)
        capture.wait(timeout=15)


def main(steps):
    if steps and steps[0].startswith("record:"):
        record(steps[1:], steps[0].removeprefix("record:"))
        return
    context = connect()
    device = resumed_pointer(context)
    LIBEI.ei_device_start_emulating(device, 1)
    for step in steps:
        run_step(context, device, step)
    LIBEI.ei_dispatch(context)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--with-pipewire"]:
        with isolated_pipewire():
            sys.exit(subprocess.run(sys.argv[2:], check=False).returncode)
    else:
        main(sys.argv[1:])
