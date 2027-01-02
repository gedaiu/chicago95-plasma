"""Chicago95 as Plasma and KWin draw it, for tests that compare the desktop with the originals.

Setup (install.sh) installs the base theme, the look, the taskbar and the fonts into a throwaway home,
in a first headless session; a second one, like logging in again, runs KWin and plasmashell at the
originals' 640x480 and 1x scale with the windows, Quick Launch entries and tray icons each original
shows. The windows come from each toolkit (Qt, GTK 3, GTK 4, X11 through Xwayland) and sit where the
original's windows are, or are minimized. Every icon is a themed one whose sizes are each a solid
square of that size, so where an icon is drawn, and at which size, can be measured exactly. The result
is a full-screen screenshot.

Nothing touches the user's session: the home, the D-Bus session and the compositor are the test's own
(systemctl and pkill are stubbed). The UI font, the icon themes and the Chicago95 checkout are linked
in from the user's home and read only.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from collections import namedtuple
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parent.parent / "runtime"
SCREEN = (640, 480)
SCREENS = {"2001": (800, 600), "luna": (800, 600)}  # the originals' sizes, where they are not 640x480
ICON_COLOUR = (0, 200, 0)  # in none of the originals: not the title bars, not the faces
ICON_SIZE = 16
TEST_ICON = "c95-test-square"
TEST_ICON_SIZES = (16, 22, 24, 32, 48)
CHICAGO95_SRC = Path(os.environ.get("CHICAGO95_SRC", Path.home() / "src/Chicago95"))

# Each original's desktop: its windows in the taskbar's order (title, toolkit, the frame's box
# (left, top, right, bottom) inclusive, or "minimized", and optionally a program ID that windows share to be
# one program), the active one, its Quick Launch entries and
# its tray icons.
CONTENT = {
    "1995": dict(
        windows=[
            ("My Computer", "x11", "minimized"),
            ("Windows", "gtk3", (213, 207, 636, 444)),
            ("My Folder", "qt", (130, 94, 581, 284)),
        ],
        active="Windows",
        launchers=0,
        tray=1,
    ),
    "1998": dict(
        windows=[("WinPopup", "gtk3", "minimized"), ("Untitled - Notepad", "qt", (6, 6, 410, 364))],
        active="Untitled - Notepad",
        launchers=4,
        tray=2,
    ),
    "2000": dict(
        windows=[
            ("Administrative Tools", "x11", (280, 155, 627, 433)),
            ("Computer Management", "gtk4", (2, 2, 534, 392)),
        ],
        active="Administrative Tools",
        launchers=3,
        tray=1,
    ),
    "2001": dict(  # XP Classic: three inactive windows (the Start menu was open), no Quick Launch, the clock alone
        windows=[
            ("My Computer", "x11", (105, 30, 562, 269)),
            ("Local Disk (C:)", "gtk4", (259, 142, 595, 429)),
            ("Program Files", "qt", (349, 235, 708, 552)),
        ],
        active="",
        launchers=0,
        tray=0,
    ),
    "luna": dict(  # three task buttons, the last (Windows XP Tour) active
        windows=[
            ("Control Panel", "gtk4", "minimized"),
            ("My Computer", "x11", "minimized"),
            ("Windows XP Tour", "qt", (100, 50, 699, 453)),
        ],
        active="Windows XP Tour",
        launchers=0,
        tray=1,
    ),
}
REQUIRED_PROGRAMS = (
    "kwin_wayland",
    "plasmashell",
    "spectacle",
    "dbus-run-session",
    "kbuildsycoca6",
    "gdbus",
    "Xwayland",
    "xmessage",
)

PROGRAMS = {
    "qt": """
import sys
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QWidget
app = QApplication(sys.argv)
QGuiApplication.setDesktopFileName(sys.argv[1])
window = QWidget()
window.setWindowTitle(sys.argv[2])
if "--fixed-size" in sys.argv:
    window.setFixedSize(380, 240)
window.show()
app.exec()
""",
    "gtk3": """
import sys
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk
GLib.set_prgname(sys.argv[1])
window = Gtk.Window(title=sys.argv[2])
window.connect("destroy", Gtk.main_quit)
window.show_all()
Gtk.main()
""",
    "gtk4": """
import sys
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
app = Gtk.Application(application_id=sys.argv[1])
app.connect("activate", lambda app: Gtk.ApplicationWindow(application=app, title=sys.argv[2]).present())
app.run([])
""",
}

TRAY_PROGRAM = """
import sys
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QSystemTrayIcon
app = QApplication(sys.argv)
icons = []
for index in range(int(sys.argv[2])):
    icon = QSystemTrayIcon(QIcon.fromTheme(sys.argv[1]))
    icon.setToolTip(f"tray {index}")
    icon.show()
    icons.append(icon)
app.exec()
"""

COMMON = (
    """#!/bin/bash
set -u
cd "$REPO"
evaluate() {{ gdbus call --session --dest org.kde.plasmashell --object-path /PlasmaShell """
    """--method org.kde.PlasmaShell.evaluateScript "$1"; }}
wait_for_plasma() {{ for _ in $(seq 60); do evaluate 'print("ready")' >/dev/null 2>&1 && return; sleep 0.5; done; }}
kwin_script() {{
    local id
    id=$(gdbus call --session --dest org.kde.KWin --object-path /Scripting """
    """--method org.kde.kwin.Scripting.loadScript "$1" "$2" | grep -o '[0-9]\\+')
    gdbus call --session --dest org.kde.KWin --object-path /Scripting/Script$id """
    """--method org.kde.kwin.Script.run >/dev/null
}}
start_plasmashell() {{
    local command
    command=$(grep -m1 '^ExecStart=/' \\
        "$REPO/config/systemd/plasma-plasmashell.service.d-chicago95-menus.conf" | cut -d= -f2-)
    ${{command//%h/$HOME}} >"$1" 2>&1 &
}}
# Screenshots until two in a row match: Plasma settles its widgets on timers, later when the machine is busy. Each
# waits for Plasma to answer first: its answer comes from the thread that paints it, so two matching shots cannot
# be one frame held while it loads a widget (a classic Start button before the style's own one is drawn).
screenshot_settled() {{
    local shots="${{1%.png}}-shot"
    for shot in 1 2 3 4 5 6 7 8 9 10; do
        evaluate 'print("ready")' >/dev/null 2>&1
        spectacle --background --nonotify --fullscreen --output "$shots-$shot.png" >"$WORK/spectacle.log" 2>&1
        if [ "$shot" -gt 1 ] && cmp -s "$shots-$shot.png" "$shots-$((shot - 1)).png"; then break; fi
        sleep 1
    done
    cp "$shots-$shot.png" "$1"
}}
"""
)

SETUP = (
    COMMON + """
# The first session: Setup, as on a desktop that runs Plasma.
kbuildsycoca6 >/dev/null 2>&1
plasmashell --no-respawn >"$WORK/plasma-setup.log" 2>&1 &
wait_for_plasma
TMPDIR="$WORK" ./install.sh --plain --yes --components=base,look,taskbar,fonts{components} """
    """--look={look} --screen={screen}@{setup_scale}{taskbar_style}{font_smoothing}{windows_text}{settings} """
    """>"$WORK/install.log" 2>&1 </dev/null
status=$?
if [ "$status" -ne 0 ]; then exit "$status"; fi
# The test's launchers; the tray with the given applets only (none: the test's icons only).
evaluate 'panels().forEach(panel => {{
    panel.widgets("org.chicago95.tasks").forEach(widget => {{
        widget.currentConfigGroup = ["General"]; widget.writeConfig("launchers", {launchers});
        Object.entries({tasks_config}).forEach(([key, value]) => widget.writeConfig(key, value));
    }});
    panel.widgets("org.kde.plasma.systemtray").forEach(widget => {{
        widget.currentConfigGroup = ["General"]; widget.writeConfig("extraItems", """
    """{tray_applets}.concat({hidden_applets}));
        widget.writeConfig("shownItems", {tray_applets}); widget.writeConfig("hiddenItems", {hidden_applets});
    }});
}})' >>"$WORK/install.log" 2>&1
# The taskbar Setup just restarted, before anyone touches it: its settings arrive after it is up.
sleep 4
screenshot_settled "$WORK/setup-screen.png"
kill %1; wait
"""
)

DESKTOP = (
    COMMON + """
# The second session, as after logging in again: everything Setup wrote is read from the start.
kbuildsycoca6 >/dev/null 2>&1   # the windows' programs are written into the home Setup left
{windows_before_plasma}
start_plasmashell "$WORK/plasma.log"
wait_for_plasma
python3 "$WORK/tray.py" {icon} {tray} >"$WORK/tray.log" 2>&1 &
{windows_after_plasma}
sleep 2
cat >"$WORK/arrange.js" <<'SCRIPT'
const places = {places};
for (const window of workspace.windowList()) {{
    const place = places[window.caption];
    if (place === "minimized") window.minimized = true;
    else if (place) window.frameGeometry = """
    """{{x: place[0], y: place[1], width: place[2] - place[0] + 1, height: place[3] - place[1] + 1}};
}}
for (const window of workspace.windowList()) {{ if (window.caption === {active}) workspace.activeWindow = window; }}
if ({active} === "") workspace.activeWindow = null;
SCRIPT
kwin_script "$WORK/arrange.js" arrange
sleep 4
{window_state_before}
{pointer_command}
{window_state_after}
screenshot_settled "$WORK/screen.png"
gdbus call --session --dest org.kde.KWin --object-path /Effects --method org.freedesktop.DBus.Properties.Get \
    org.kde.kwin.Effects loadedEffects >"$WORK/effects.txt" 2>&1
"""
)

WINDOW_STATE_JS = """
const places = {places};
for (const window of workspace.windowList()) {{
    if (places[window.caption]) {{
        const box = window.frameGeometry;
        console.warn("c95-window " + JSON.stringify({{
            phase: {phase},
            title: window.caption, closeable: window.closeable, maximizable: window.maximizable,
            minimized: window.minimized,
            bounds: [box.x, box.y, box.x + box.width, box.y + box.height]
        }}));
    }}
}}
"""

WINDOW_STATE = """
cat >"$WORK/window-state.js" <<'SCRIPT'
{script}
SCRIPT
kwin_script "$WORK/window-state.js" window-state-{phase}
"""


def right_click_at(x, y):
    return (f"move:{x},{y}", "wait:0.5", "click:right", "wait:1.5")


CLICK = (300, 120)
MENU_OPENERS = {
    "desktop": lambda look: right_click_at(CLICK[0], CLICK[1]),
    "task": lambda look: right_click_at(150, screen_of(look)[1] - 12),
    "start": lambda look: right_click_at(30, screen_of(look)[1] - 12),
}


def hover_steps(point):
    x, y = point
    return (f"move:{x - 12},{y - 6}", "wait:0.3", f"move:{x - 4},{y - 2}", "wait:0.3", f"move:{x},{y}", "wait:1")


def menu_steps(look, kind, hover=None):
    """pointer_steps that open the desktop's, a task button's or the Start button's context menu in look, and
    then move the pointer to hover (x, y) when given."""
    return (*MENU_OPENERS[kind](look), *(hover_steps(hover) if hover else ()))


ICON_SET_CLONES = ("Windows-XP", "Win98SE", "ClassicOS-2000-Icons")  # setup/steps.sh install_icon_pack


def work_folder(name, memory=Path("/dev/shm")):
    """A new folder for a session's home and logs: its path short (Wayland's socket path stops at 108 bytes), and in
    memory where the machine has such a filesystem. Setup syncs every setting it writes and copies thousands of
    files, which stalls for seconds at a time on a busy disk."""
    memory = Path(os.environ.get("CHICAGO95_TEST_WORK_DIR", str(memory)))
    parent = memory if os.access(memory, os.W_OK) else Path("/tmp")
    return Path(tempfile.mkdtemp(prefix=f"c95-{name}-", dir=parent))


def screen_of(look):
    return SCREENS.get(look, SCREEN)


def missing_programs():
    return [program for program in REQUIRED_PROGRAMS if not shutil.which(program)]


def built_for_kwin(plugin, kwin_version):
    """KWin loads a native effect only when its plugin names KWin's own release ("kwin 6.8.4")."""
    release = kwin_version.split()[-1].encode() if kwin_version.split() else None
    return (
        bool(release)
        and plugin.is_file()
        and b"org.kde.kwin.EffectPluginFactory" + release + b"\0" in plugin.read_bytes()
    )


def desktop_file(folder, name, title, icon, extra=""):
    path = folder / f"{name}.desktop"
    path.write_text(f"[Desktop Entry]\nType=Application\nName={title}\nIcon={icon}\nExec=true\n{extra}")
    return path


def launcher_urls(applications, launchers):
    def url(index, launcher):
        if launcher.endswith(".desktop"):
            app_id = launcher.removesuffix(".desktop")
            return desktop_file(applications, app_id, app_id, app_id).as_uri()
        return desktop_file(applications, f"c95-launcher-{index}", f"Launcher {index}", launcher).as_uri()

    return [url(index, launcher) for index, launcher in enumerate(launchers)]


def link_children(source, target, copy=(), *, exclude=()):
    """target as a folder of links to source's entries (the named ones copied): Setup can write into
    target without reaching the user's files."""
    target.mkdir(parents=True, exist_ok=True)
    for entry in source.iterdir() if source.exists() else ():
        if entry.name in exclude:
            continue
        if entry.name in copy:
            if entry.is_dir():
                shutil.copytree(entry, target / entry.name, symlinks=True)
            else:
                shutil.copy(entry, target / entry.name)
        elif entry.is_file() or entry.name != "Chicago95":
            (target / entry.name).symlink_to(entry.resolve())


def link_user_assets(home, *, include_aero_vectors=True):
    """Provide private copies of the icon themes Setup writes and link its read-only inputs."""
    real = Path.home()
    link_children(real / ".local/share/fonts", home / ".local/share/fonts", copy=("Chicago95",))
    editable = (
        "Chicago95-Toolbar",
        "Windows-7",
        "Windows-7-SVG",
        "Windows-7-Aero-Cursors_Default",
        "Windows-XP",
        "Windows-XP-Originals",
    )
    # Only an Aero installation reads the prebuilt Windows 7 vector pack.
    # Copying it into every classic home and reset snapshot costs nearly a
    # gigabyte per session on a host with the complete pack installed.
    exclude = () if include_aero_vectors else ("Windows-7-SVG",)
    link_children(real / ".local/share/icons", home / ".local/share/icons", copy=editable, exclude=exclude)
    link_children(real / ".icons/Chicago95", home / ".icons/Chicago95", copy=("index.theme",))
    (home / ".themes").mkdir(exist_ok=True)
    (home / ".themes/Chicago95").symlink_to(CHICAGO95_SRC / "Theme/Chicago95")
    # The icon sets Setup would otherwise clone from GitHub in every session, and nothing else of ~/src.
    (home / "src").mkdir(exist_ok=True)
    for clone in ICON_SET_CLONES:
        source, target = real / "src" / clone, home / "src" / clone
        if not source.is_dir():
            continue
        if clone == "ClassicOS-2000-Icons" and not (source / "build/ClassicOS-2000").is_dir():
            shutil.copytree(source, target, symlinks=True)
        else:
            target.symlink_to(source)


def enforce_screenshot(path, session):
    """A session KWin's time limit cut off, or one that crashed, must not pass as a half-built desktop."""
    if not path.exists():
        message = f"{session} session took no screenshot ({path.name}); see the logs in {path.parent}"
        log = path.parent / ("install.log" if path.name == "setup-screen.png" else "pointer.log")
        if log.is_file():
            message += "\n" + "\n".join(log.read_text(errors="replace").splitlines()[-30:])
        raise RuntimeError(message)


def stub(folder, *programs):
    folder.mkdir(parents=True, exist_ok=True)
    for program in programs:
        (folder / program).write_text("#!/bin/sh\nexit 0\n")
        (folder / program).chmod(0o755)


def window_commands(work, applications, windows):
    commands = []
    for index, (title, toolkit, _place, *program_id) in enumerate(windows):
        name = program_id[0] if program_id else f"org.chicago95.test.window{index}"  # windows sharing one: one program
        icon = program_id[1] if len(program_id) > 1 else TEST_ICON
        if toolkit == "x11":
            desktop_file(applications, name, title, icon, "StartupWMClass=Xmessage\n")
            program = f"xmessage -title {quote(title)} -geometry 200x100 {quote(title)}"
        elif toolkit == "run":
            program = '"$HOME/.local/bin/chicago95-run" --dry-run'
        else:
            desktop_file(applications, name, title, icon)
            if toolkit == "qt-fixed":
                program = f'python3 "$WORK/qt.py" {name} {quote(title)} --fixed-size'
            else:
                program = f'python3 "$WORK/{toolkit}.py" {name} {quote(title)}'
        commands.append(f'{program} >"$WORK/window-{index}.log" 2>&1 &\nsleep 1.5')
    return "\n".join(commands)


def commands_with_home(home):
    """The names of the running processes whose home is this folder."""
    listing = subprocess.run(
        ["pgrep", "--env", f"HOME={home}", "--list-name"], capture_output=True, text=True, check=False
    )
    return sorted(line.split(maxsplit=1)[1] for line in listing.stdout.splitlines())


def run_reaping(command, *, env, log, cwd=None):
    """Run command and stop whatever it leaves running. A private bus activates desktop services (the portal, the
    secret service, gvfs and its discovery helper) that outlive it in sessions of their own and would pile up under
    the user's service manager; each inherits the mark this run puts in its environment."""
    mark = f"CHICAGO95_TEST_RUN={uuid.uuid4()}"
    name, value = mark.split("=")
    subprocess.run(command, env={**env, name: value}, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, check=False)
    # A dying service may still be starting a helper: ask until none carries the mark, then insist.
    for signal_name in ["TERM"] * 20 + ["KILL"] * 5:
        if subprocess.run(["pkill", f"--signal={signal_name}", "--env", mark], check=False).returncode:
            return
        time.sleep(0.1)


def run_session(work, script, environment, screen, xwayland=False, scale=1, recording=False):
    """Run script in a nested KWin whose logical screen is screen, at scale device pixels per logical pixel."""
    (work / script.name).chmod(0o755)
    # A desktop inherited from Setup may retain a different scale. Force
    # the requested DPI even at 1x; verify KWin's actual output before any
    # screenshot can be published. A failed scale command is not a comparison.
    log_name = f"kwin-{'scaled-' if scale != 1 else ''}{script.stem}.log"
    verified = work / f"{script.stem}-capture-scale.json"
    verified.unlink(missing_ok=True)
    preload = f"export LD_PRELOAD={quote(environment['LD_PRELOAD'])}\n" if "LD_PRELOAD" in environment else ""
    wrapper = work / f"checked-{script.name}"
    wrapper.write_text(
        "#!/bin/sh\nset -eu\n"
        # KWin's file capabilities make the loader drop LD_PRELOAD for all it starts; at a log on, systemd passes it.
        f"{preload}"
        f"kscreen-doctor output.Virtual-0.scale.{scale}\n"
        f"kscreen-doctor -j | {quote(sys.executable)} {quote(str(REPO.parent / 'tests/check_capture_scale.py'))} "
        f"{scale} {quote(str(verified))}\n"
        f"exec {quote(str(script))}\n"
    )
    wrapper.chmod(0o755)
    script = wrapper
    command = [
        "timeout",
        "240",
        "dbus-run-session",
        *([sys.executable, str(REPO.parent / "tests/eis_pointer.py"), "--with-pipewire"] if recording else []),
        "kwin_wayland",
        "--virtual",
        "--width",
        str(round(screen[0] * scale)),
        "--height",
        str(round(screen[1] * scale)),
        "--no-lockscreen",
        *(["--xwayland"] if xwayland else []),
        "--exit-with-session",
        str(script),
    ]
    with open(work / log_name, "w") as log:
        run_reaping(command, env=environment, cwd=work, log=log)
    if not verified.is_file():
        raise RuntimeError(f"Could not verify {scale * 96:g} DPI in nested KWin. See {work / log_name}")


SETUP_OPTIONS = (
    "tray_applets",
    "hidden_applets",
    "tasks_config",
    "taskbar_style",
    "font_smoothing",
    "windows_text",
    "settings",
    "components",
    "launchers",
    "screen",
    "setup_scale",
)
Installed = namedtuple("Installed", "look work screen environment")


def frozen(value):
    return tuple(frozen(item) for item in value) if isinstance(value, (list, tuple)) else value


def setup_key(look, options):
    """What Setup's session depends on, of a desktop's options: desktops that differ only in what is then shown
    (the windows, the tray's icons, the pointer) share one Setup."""
    return (look, *sorted((name, frozen(value)) for name, value in options.items() if name in SETUP_OPTIONS))


def install(
    look,
    work,
    tray_applets=(),
    hidden_applets=(),
    tasks_config=(),
    taskbar_style=None,
    settings=(),
    components=(),
    launchers=None,
    screen=None,
    setup_scale=1,
    font_smoothing=None,
    windows_text=None,
):
    """Runs Setup's session for a look in work (see work_folder) and keeps a copy of the home it leaves, for
    show() to start each desktop from. tray_applets are Plasma applets shown in the tray (such as
    org.kde.plasma.notifications), hidden_applets ones behind its "show hidden icons" arrow; tasks_config (key,
    value) pairs for the taskbar widget's settings; taskbar_style the taskbar Setup installs whatever the look
    (classic, luna or aero); settings (key, value) pairs Setup applies with its animations step too; components
    further Setup components to install (such as desktop); launchers supplies either a count of test icons or
    the themed icon names or desktop entry names for Quick Launch;
    screen (width, height) replaces the look's own size, 640x480 or SCREENS'. setup_scale supplies the
    display scale to Setup. font_smoothing overrides text smoothing for the installed theme;
    windows_text="yes" adds Windows 7's coloured text, loaded into every later session as at a log on."""
    work = Path(work)
    screen_size = screen or screen_of(look)
    home, runtime = work / "home", work / "run"
    for folder in (home / ".config", runtime):
        folder.mkdir(parents=True, exist_ok=True)
    runtime.chmod(0o700)
    stub(work / "stubs", "systemctl", "pkill")
    if "startmenu" in components:
        # Keep launches on this compositor's session bus rather than the host's service manager.
        systemd_run = work / "stubs/systemd-run"
        systemd_run.write_text(
            "#!/bin/sh\n"
            'if [ "$1 $2 $3" = "--user --quiet --collect" ] && '
            '[ "$4" = "$HOME/.local/bin/chicago95-startmenu" ]; then\n'
            '    exec "$4"\n'
            "fi\n"
            "exit 1\n"
        )
        systemd_run.chmod(0o755)
    link_user_assets(home, include_aero_vectors=look == "aero" or dict(settings).get("ICONS") == "windows7")
    (home / ".config/plasma-welcomerc").write_text("[General]\nShouldShow=false\nLastSeenVersion=99.0.0\n")
    (home / ".config/networkmanagement.notifyrc").write_text("[Event/LimitedConnectivity]\nAction=\n")
    # This computer's own failing disk would put its warning in the pictures.
    (home / ".config/org.kde.kded.smart.notifyrc").write_text("[Event/imminentDeviceFailure]\nAction=\n")
    for size in TEST_ICON_SIZES:
        folder = work / f"data/icons/hicolor/{size}x{size}/apps"
        folder.mkdir(parents=True, exist_ok=True)
        Image.new("RGBA", (size, size), ICON_COLOUR + (255,)).save(folder / f"{TEST_ICON}.png")
    # Another desktop's notification program (swaync) may claim the same name; the session's own folder comes first.
    services = work / "data/dbus-1/services"
    services.mkdir(parents=True, exist_ok=True)
    (services / "org.freedesktop.Notifications.service").write_text(PLASMA_NOTIFICATIONS)
    for toolkit, program in PROGRAMS.items():
        (work / f"{toolkit}.py").write_text(program)
    (work / "tray.py").write_text(TRAY_PROGRAM)
    shutil.copy(REPO.parent / "tests/eis_pointer.py", work / "eis_pointer.py")

    applications = home / ".local/share/applications"
    applications.mkdir(parents=True, exist_ok=True)
    if launchers is None:
        launchers = CONTENT["luna" if look == "aero" else look]["launchers"]
    icons = [TEST_ICON] * launchers if isinstance(launchers, int) else launchers
    launcher_files = launcher_urls(applications, icons)
    (work / "setup.sh").write_text(
        SETUP.format(
            look=look,
            screen="x".join(map(str, screen_size)),
            setup_scale=setup_scale,
            taskbar_style=f" --taskbar-style={taskbar_style}" if taskbar_style else "",
            font_smoothing=f" --font-smoothing={font_smoothing}" if font_smoothing else "",
            windows_text=f" --windows-text={windows_text}" if windows_text else "",
            launchers=json.dumps(launcher_files),
            tray_applets=json.dumps(list(tray_applets)),
            hidden_applets=json.dumps(list(hidden_applets)),
            tasks_config=json.dumps(dict(tasks_config)),
            components="".join(f",{component}" for component in (*(["animations"] if settings else []), *components)),
            settings=f" --settings={work / 'chosen.conf'}" if settings else "",
        )
    )
    environment = {
        "SETUP_OS_RELEASE": "/dev/null",
        "HOME": str(home),
        "PATH": f"{work / 'stubs'}:{os.environ['PATH']}",
        "LANG": "en_US.UTF-8",
        "LC_ALL": "en_US.UTF-8",
        "XDG_RUNTIME_DIR": str(runtime),
        "XDG_DATA_DIRS": f"{work / 'data'}:/usr/local/share:/usr/share",
        "XDG_CURRENT_DESKTOP": "KDE",
        "XDG_SESSION_TYPE": "wayland",
        "CHICAGO95_SRC": str(CHICAGO95_SRC),
        "WORK": str(work),
        "REPO": str(REPO),
        "QT_QPA_PLATFORMTHEME": "kde",
        "QT_FORCE_STDERR_LOGGING": "1",
    }
    if os.environ.get("AERO_TEST_PLUGIN_DIR"):
        environment["QT_PLUGIN_PATH"] = os.environ["AERO_TEST_PLUGIN_DIR"]
        environment["SETUP_QT_PLUGIN_DIR"] = os.environ["AERO_TEST_PLUGIN_DIR"]
    (work / "chosen.conf").write_text("".join(f"{key}={value}\n" for key, value in settings))
    run_session(work, work / "setup.sh", environment, screen_size, scale=setup_scale)
    enforce_screenshot(work / "setup-screen.png", "Setup's")
    shutil.copytree(home, work / HOME_AFTER_SETUP, symlinks=True)
    if windows_text == "yes":
        library = home / ".local/share/chicago95/text/libchicago95windowstext.so"
        assert library.is_file(), f"Setup did not build the text library. See {work / 'setup-screen.png'}"
        environment["LD_PRELOAD"] = str(library)
    return Installed(look, work, screen_size, environment)


HOME_AFTER_SETUP = "home-after-setup"
PLASMA_NOTIFICATIONS = """[D-BUS Service]
Name=org.freedesktop.Notifications
Exec=/usr/bin/plasma_waitforname org.freedesktop.Notifications
"""
DESKTOP_LEAVINGS = ("screen.png", "screen-shot-*.png", "effects.txt", "pointer.log")


def show(
    installed,
    windows=None,
    windows_first=False,
    tray_icons=None,
    pointer_steps=(),
    scale=1,
    window_state=False,
    active_window=None,
    window_state_snapshots=False,
):
    """Runs the desktop's session, as after logging in again, from the home Setup left; returns the screenshot.
    windows replaces the look's own windows (an empty list: none, for the desktop behind them); windows_first
    opens them before Plasma starts, as a login that restores the last session does; tray_icons is the number of
    the test's icons in the tray, beside the original's; pointer_steps (see eis_pointer.py) drive the pointer
    before the screenshot, to open a context menu (see MENU_OPENERS) and hover one of its rows.
    window_state records frame bounds and caption capabilities before and after the pointer steps.
    window_state_snapshots also records them immediately before each named pointer screenshot.
    active_window overrides the default foreground title; "" leaves the desktop focused.
    The screenshot's info holds KWin's loaded effects, its log, and Setup's own session's screenshot
    ("setup_screen": the taskbar right after Setup restarted Plasma, before anyone touched it)."""
    look, work, screen_size, environment = installed
    home = work / "home"
    shutil.rmtree(home)
    # A helper exiting from the preceding session can recreate a cache directory.
    shutil.copytree(work / HOME_AFTER_SETUP, home, symlinks=True, dirs_exist_ok=True)
    recording = bool(pointer_steps and pointer_steps[0].startswith("record:"))
    for leaving in DESKTOP_LEAVINGS:  # an earlier desktop's in this folder: a session that dies must show nothing
        for path in work.glob(leaving):
            path.unlink()

    content = CONTENT["luna" if look == "aero" else look]
    if windows is not None:
        shown = [title for title, _toolkit, place, *_program in windows if place != "minimized"]
        content = {**content, "windows": list(windows), "active": shown[0] if shown else ""}  # minimized: not active
    places = {title: place for title, _toolkit, place, *_program in content["windows"]}
    places_json = json.dumps(places)
    window_states = work / "snapshot-window-states"
    if window_states.exists():
        shutil.rmtree(window_states)
    if window_state_snapshots:
        window_states.mkdir()
        for step in pointer_steps:
            if step.startswith("snapshot:"):
                name = step.removeprefix("snapshot:")
                script = WINDOW_STATE_JS.format(places=places_json, phase=json.dumps(name))
                (window_states / f"{name}.js").write_text(script)
    window_script = window_commands(work, home / ".local/share/applications", content["windows"])

    def window_state_script(phase):
        script = WINDOW_STATE_JS.format(places=places_json, phase=json.dumps(phase))
        return WINDOW_STATE.format(script=script, phase=phase)

    (work / "desktop.sh").write_text(
        DESKTOP.format(
            icon=TEST_ICON,
            tray=content["tray"] if tray_icons is None else tray_icons,
            windows_before_plasma=window_script if windows_first else "",
            windows_after_plasma="" if windows_first else window_script,
            places=places_json,
            active=json.dumps(content["active"] if active_window is None else active_window),
            window_state_before=window_state_script("before") if window_state else "",
            window_state_after=window_state_script("after") if window_state else "",
            pointer_command=(
                f'python3 "$WORK/eis_pointer.py" {" ".join(quote(step) for step in pointer_steps)} '
                '>"$WORK/pointer.log" 2>&1 || exit $?; sleep 1'
                if pointer_steps
                else ""
            ),
        )
    )
    (work / "drag.png").unlink(missing_ok=True)
    run_session(work, work / "desktop.sh", environment, screen_size, xwayland=True, scale=scale, recording=recording)
    enforce_screenshot(work / "screen.png", "the desktop's")
    image = Image.open(work / "screen.png").convert("RGB")
    effects, kwin_log = work / "effects.txt", work / ("kwin-desktop.log" if scale == 1 else "kwin-scaled-desktop.log")
    image.info["loaded_effects"] = effects.read_text() if effects.exists() else ""
    image.info["kwin_log"] = kwin_log.read_text(errors="replace") if kwin_log.exists() else ""
    if (work / "drag.png").exists():
        image.info["drag"] = Image.open(work / "drag.png").convert("RGB")
    image.info["setup_screen"] = Image.open(work / "setup-screen.png").convert("RGB")
    return image


def split_options(options):
    setup = {name: value for name, value in options.items() if name in SETUP_OPTIONS}
    return setup, {name: value for name, value in options.items() if name not in SETUP_OPTIONS}


def desktop_session(look, work, **options):
    """Runs both sessions for a look in work, with install()'s and show()'s options; returns the screenshot."""
    setup_options, desktop_options = split_options(options)
    return show(install(look, work, **setup_options), **desktop_options)


class Desktops:
    """Desktops by their options, each drawn once, with one Setup for those that share its options (setup_key)."""

    def __init__(self):
        self.screens, self.installed = {}, {}

    def __call__(self, look, **options):
        key = (look, *sorted((name, frozen(value)) for name, value in options.items()))
        if key not in self.screens:
            setup_options, desktop_options = split_options(options)
            shared = setup_key(look, options)
            if shared not in self.installed:
                self.installed[shared] = install(look, work_folder(look), **setup_options)
            self.screens[key] = show(self.installed[shared], **desktop_options)
        return self.screens[key]

    def remove_folders(self):
        for installed in self.installed.values():
            shutil.rmtree(installed.work, ignore_errors=True)


def quote(text):
    return "'" + text.replace("'", "'\\''") + "'"
