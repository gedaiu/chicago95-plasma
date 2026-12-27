"""The KWin script that keeps the desktop painted beneath glass frames, for their blur to read."""

import pytest
from conftest import REPO
from PySide6.QtQml import QJSEngine

SCRIPT = REPO / "kwin-scripts/chicago95aeroglass/contents/code/main.js"
STUBS = """
function signal() {
    var handlers = [];
    return { connect: function (handler) { handlers.push(handler); },
             emit: function (value) { handlers.forEach(function (handler) { handler(value); }); } };
}
function fakeWindow(glass, fullScreen, opacity) {
    return { decorationHasAlpha: glass, fullScreen: fullScreen, opacity: opacity,
             decorationChanged: signal(), fullScreenChanged: signal() };
}
var windows = [];
var workspace = { windowAdded: signal(), windowList: function () { return windows; } };
"""


@pytest.fixture
def engine(qt_app):
    engine = QJSEngine()
    evaluate(engine, STUBS)
    return engine


def evaluate(engine, script):
    result = engine.evaluate(script)
    assert not result.isError(), result.toString()
    return result.toVariant()


def opacity_of(engine, window):
    evaluate(engine, SCRIPT.read_text())
    evaluate(engine, f"var one = {window}; workspace.windowAdded.emit(one)")
    return evaluate(engine, "one.opacity")


@pytest.mark.parametrize(
    ("window", "opacity"),
    (("fakeWindow(false, false, 1)", 1), ("fakeWindow(true, true, 1)", 1), ("fakeWindow(true, false, 0.8)", 0.8)),
    ids=("no glass frame", "full screen", "opacity the user chose"),
)
def test_a_window_keeps_its_opacity_with(engine, window, opacity):
    assert opacity_of(engine, window) == opacity


def test_a_glass_frame_leaves_its_window_a_hair_under_opaque_and_every_colour_level_unchanged(engine):
    opacity = opacity_of(engine, "fakeWindow(true, false, 1)")
    assert opacity < 1
    assert {round(level * opacity + under * (1 - opacity)) - level for level in range(256) for under in (0, 255)} == {0}


def test_windows_open_before_the_script_starts_are_treated_too(engine):
    evaluate(engine, "windows = [fakeWindow(true, false, 1)]")
    evaluate(engine, SCRIPT.read_text())
    assert evaluate(engine, "windows[0].opacity") < 1


def test_a_window_turns_opaque_in_full_screen_and_back_after_it(engine):
    under = opacity_of(engine, "fakeWindow(true, false, 1)")
    evaluate(engine, "one.fullScreen = true; one.fullScreenChanged.emit()")
    assert evaluate(engine, "one.opacity") == 1
    evaluate(engine, "one.fullScreen = false; one.fullScreenChanged.emit()")
    assert evaluate(engine, "one.opacity") == under
