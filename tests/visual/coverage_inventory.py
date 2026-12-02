"""Expected image captures, independently of the latest test-run output.

Core comparison paths mirror parity.py's parameterization; reference-driven
variants come from the same manifests. Specialized historical comparisons are
also recovered from the review policy by the editor.
"""

import json
from pathlib import Path

HERE = Path(__file__).parent


def expected_captures():
    controls = set()
    for name in ("controls", "views"):
        controls.update(json.loads((HERE / "gallery" / f"{name}.json").read_text())["controls"])
    controls.update(("button/hover", "button/pressed-interaction", "entry/selected"))
    result = set()
    for manifest in sorted((HERE.parent / "references" / "themes").glob("*/manifest.json")):
        theme = manifest.parent.name
        metadata = json.loads(manifest.read_text())

        def add(*parts, theme=theme):
            result.add("/".join((theme, *parts)))

        for renderer in ("svg", "kwin", "gtk3", "gtk4"):
            for state in ("rest", "hover", "pressed", "disabled", "restore", "cancelled"):
                if state == "cancelled" and renderer.startswith("gtk"):
                    continue
                buttons = ("close", "maximize", "minimize")
                if state == "disabled":
                    buttons = ("close", "maximize")
                elif state == "restore":
                    buttons = ("restore",)
                for button in buttons:
                    add("caption", renderer, state, button)
        for renderer in ("gtk3", "gtk4", "qt"):
            for control in controls:
                add("widget-controls", renderer, control)
            for state in ("active", "inactive", "interaction", "views"):
                add("widget-gallery", renderer, state)
        for renderer in ("gtk3", "gtk4", "kwin"):
            for state in ("active", "inactive"):
                for part in ("title-bar", "left-border", "right-border", "bottom-border",
                             "top-left", "top-right", "bottom-left", "bottom-right"):
                    add("window-frame", renderer, state, part)
        for component in ("run", "start-menu", "control-panel", "display-properties", "device-manager", "shutdown"):
            add(component, "qt")
        for state in ("idle", "context-menu"):
            add("desktop", "plasma", state)
        for state in ("empty-band", "populated"):
            add("taskbar", "plasma", state)
        if "taskbar_truecolor" in metadata:
            add("taskbar", "plasma", "truecolor-band")
        for component, states in metadata.get("session_screens", {}).items():
            for state in states:
                add(component, "qt", state)
        for page in metadata.get("display_pages", {}):
            add("display-properties", "qt", page)
        for icon in metadata.get("control_panel_icons", {}):
            add("control-panel", "qt", "icons", icon)
        if metadata.get("control_panel_end"):
            add("control-panel", "qt", "end")
        for path in (manifest.parent / "start-menu").glob("*.png"):
            add("start-menu", path.stem)
        for dpi, key in ((96, "shutdown_standard_dpi"), (120, "shutdown_120dpi")):
            if key in metadata:
                add("shutdown", "qt", f"{dpi}dpi")
        for renderer in ("qt", "plymouth"):
            add("boot", renderer, "frame")
        if theme in ("win98", "win2k", "winxp-classic"):
            for state in ("normal", "checked"):
                add("widget-controls", "svg", state)
        if theme == "win7":
            for matte in ("dark", "light", "blue"):
                for layer in ("glass", "buttons"):
                    add("caption", "kwin", "mattes", matte, layer)
    return result
