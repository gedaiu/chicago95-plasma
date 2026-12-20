import importlib.machinery
import importlib.util
import os
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

CHECKOUT = Path(__file__).resolve().parent.parent
REPO = CHECKOUT / "runtime"
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_SCALE_FACTOR"] = "1"
# An empty settings folder, set before our modules load: tests see the defaults, never the colour
# scheme, look or icon set of whoever runs them (CI and every machine get the same results).
test_config = tempfile.TemporaryDirectory(prefix="chicago95-tests-config-")
os.environ["XDG_CONFIG_HOME"] = test_config.name
sys.path.insert(0, str(CHECKOUT))
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "lib"))
sys.path.insert(0, str(REPO / "luna/lib"))
# The originals are 1x screenshots: the tools' font choice follows a 1x screen, whatever this machine's is,
# from the first application any test creates.
import chicago95ui  # noqa: E402

chicago95ui.detect_scale = lambda: "1"
chicago95ui.screen_scale.cache_clear()


@pytest.fixture(autouse=True)
def forget_screen_scale():
    """A test that pretends another scale leaves it cached otherwise."""
    yield
    chicago95ui.screen_scale.cache_clear()


@pytest.fixture(autouse=True)
def close_windows_left_open():
    """Windows a test leaves shown pile up across the run, and a later real event loop crashes on one of them."""
    yield
    from PySide6.QtWidgets import QApplication

    application = QApplication.instance()
    for widget in application.topLevelWidgets() if application is not None else []:
        if widget.isVisible():
            widget.close()


@pytest.fixture(autouse=True)
def forget_shared_session_bus():
    """dbus-python hands every caller one session bus: a test that opens it without a main loop breaks the next
    test that needs signals on it."""
    yield
    dbus = sys.modules.get("dbus")
    for bus in list(dbus.Bus._shared_instances.values()) if dbus is not None else []:
        bus.set_exit_on_disconnect(False)  # libdbus ends the process when a session bus closes
        bus.close()


def run_bash_with_steps(tmp_path, script):
    """The output lines of a script that has setup/steps.sh's functions, in a home of its own."""
    return run_bash_with_steps_result(tmp_path, script).stdout.splitlines()


def run_bash_with_steps_result(tmp_path, script):
    """The finished process of a script that has setup/steps.sh's functions, in a home of its own."""
    return subprocess.run(
        ["bash", "-c", f"REPO={REPO}; source {REPO}/setup/steps.sh; {script}"],
        capture_output=True,
        text=True,
        timeout=30,
        env={"PATH": "/usr/bin:/bin", "SETUP_OS_RELEASE": "/dev/null", "HOME": str(tmp_path)},
        cwd=tmp_path,  # a relative path in the script lands in the test's home, never in the checkout
        check=False,
    )


def installed_menus_qss(home, choices):
    """plasmashell's menu style sheet as Setup's shell_menu applier installs it into home, for these choices."""
    run_bash_with_steps(home, f"{choices} SETUP_DRY_RUN=0 apply_shell_menu")
    return (home / ".local/share/chicago95/plasmashell-menus.qss").read_text()


def load_script(name):
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(REPO / "bin" / name))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def ui_font_installed():
    import subprocess

    families = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True, check=False).stdout
    return "MS W98 UI" in families


# The UI font can't be redistributed (CI machines don't have it); tests that measure our lettering
# are only meaningful with it, so they skip without it instead of failing for the wrong reason.
needs_ui_font = pytest.mark.skipif(not ui_font_installed(), reason="MS W98 UI font is not installed")


def icon_set_installed(name):
    return any(
        (Path(base) / name / "index.theme").exists()
        for base in (Path.home() / ".icons", Path.home() / ".local/share/icons", "/usr/share/icons")
    )


# Icon sets come from other projects (Chicago95, SE98, ClassicOS-2000) and are installed by Setup, not
# shipped here; tests that compare icons skip without them.
needs_chicago95_icons = pytest.mark.skipif(
    not icon_set_installed("Chicago95"), reason="Chicago95 icon set is not installed"
)


@pytest.fixture(scope="session")
def qt_app():
    """The application as the tools make it (chicago95ui.make_app): style, palette and UI font."""
    import chicago95ui  # sets the platform and style, which only work before the application exists
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or chicago95ui.make_app("chicago95-tests")


@pytest.fixture
def aero_desktop_icon_theme(tmp_path, qt_app, request):
    from PySide6.QtGui import QIcon

    source = tmp_path / "source"
    source.mkdir()
    (source / "index.theme").write_text(
        "[Icon Theme]\nName=Windows-7\nInherits=Windows-7-SVG,hicolor\nDirectories=apps\n"
    )
    theme = tmp_path / "icons/Windows7Test"
    subprocess.run([sys.executable, REPO / "aero/vector_art.py", "icons", source, theme], check=True)
    old_paths, old_theme = QIcon.themeSearchPaths(), QIcon.themeName()
    request.addfinalizer(lambda: QIcon.setThemeName(old_theme))
    request.addfinalizer(lambda: QIcon.setThemeSearchPaths(old_paths))
    QIcon.setThemeSearchPaths([str(theme.parent), str(Path.home() / ".local/share/icons"), *old_paths])
    QIcon.setThemeName(theme.name)


@pytest.fixture(scope="session")
def shutdown():
    return load_script("chicago95-shutdown")


@pytest.fixture(scope="session")
def startmenu():
    return load_script("chicago95-startmenu")


@pytest.fixture
def path_with(tmp_path, monkeypatch):
    def install(*binaries):
        for binary in binaries:
            executable = tmp_path / binary
            executable.write_text("#!/bin/sh\n")
            executable.chmod(0o755)
        monkeypatch.setenv("PATH", str(tmp_path))

    return install


needs_se98_icons = pytest.mark.skipif(not icon_set_installed("SE98"), reason="SE98 icon set is not installed")


@pytest.fixture(scope="session")
def desktops():
    """The desktop of a look as Plasma and KWin draw it (plasma_session.py): each drawn once, and Setup run once
    for those that differ only in what the desktop then shows."""
    from plasma_session import Desktops

    desktop = Desktops()
    yield desktop
    desktop.remove_folders()


@pytest.fixture
def short_runtime_dir(monkeypatch):
    """A runtime folder under /tmp: unix socket paths stop at 108 bytes, too short for pytest's tmp_path."""
    with tempfile.TemporaryDirectory(dir="/tmp") as runtime_dir:
        monkeypatch.setenv("XDG_RUNTIME_DIR", runtime_dir)
        yield runtime_dir


@pytest.fixture
def listening_compositor(short_runtime_dir, monkeypatch):
    """A Wayland socket somebody listens on, so the tools believe a compositor is there to ask."""
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-test")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as compositor:
        compositor.bind(os.path.join(short_runtime_dir, "wayland-test"))
        compositor.listen()
        yield compositor


def pytest_collection_modifyitems(config, items):
    """A test marked in_a_process_of_its_own belongs only to the run its starting test makes for it."""
    if os.environ.get("CHICAGO95_EVENT_LOOP_TESTS_IN_CHILD"):
        return
    elsewhere = [item for item in items if item.get_closest_marker("in_a_process_of_its_own")]
    config.hook.pytest_deselected(items=elsewhere)
    items[:] = [item for item in items if item not in elsewhere]


def pytest_addoption(parser):
    parser.addoption(
        "--exact-originals",
        action="store_true",
        help="Require exact RGB in Windows reference comparisons that support it",
    )


@pytest.fixture
def exact_original(request):
    def check(original, actual, mask=None):
        if request.config.getoption("--exact-originals"):
            from original_pixels import compare

            output = request.getfixturevalue("tmp_path") / "windows-reference-comparison.png"
            compare(original, actual, output, mask)

    return check
