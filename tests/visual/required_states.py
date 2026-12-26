"""The native states each theme is compared on, by the parity case that compares them.

The list is closed: test_coverage passes once pytest collects every case named here. A case is collected only when
its theme has a native capture at 96 DPI, so a state is missing until its guest has been captured.

Left out on purpose, for want of anything native to compare or of any screen of ours that shows it:
- output scales other than 100%: the visual comparisons run at 96 DPI;
- the Effects page of Display Properties, which holds Plasma's own options, and 98's and 2000's Web page, which
  ours has not;
- the Run dialog's Browse window and Thunar's file list, which are the toolkit's and not a copy of Explorer's;
- an account chooser at the classic log-on dialogs, which take a typed name.
"""

SIGN_IN_SIZE = {"win95": "640x480", "win98": "640x480", "win2k": "1024x768", "winxp-classic": "1024x768"}
SHUTDOWN_CHOOSER = {"win95": "shutdown-96dpi.png", "winxp-classic": "shutdown-96dpi.png"}
SHUTDOWN_CHOICES = {
    "win2k": ("log-off", "shutdown", "restart", "standby"),
    "winxp-classic": ("log-off", "shutdown", "restart", "standby", "hibernate"),
}


def cases(function, states):
    return {state: f"{function}[{case}]" for state, case in states.items()}


def shell_states(theme):
    """What the desktop of every theme is compared on."""
    return {
        "desktop": {
            **cases("test_desktop_surface", {"idle": f"idle-{theme}", "context menu": f"context-menu-{theme}"}),
            "context menu row under the pointer": f"test_desktop_menu_hover_band[{theme}]",
        },
        "taskbar": {
            "empty band": f"test_taskbar_band[{theme}]",
            "one active window": f"test_desktop_surface[populated-taskbar-{theme}]",
        },
        "start-menu": {
            "root": f"test_start_menu[{theme}]",
            **cases(
                "test_start_menu_interaction",
                {f"Programs {state}": f"{theme}-programs-{state}" for state in ("selection", "popup")},
            ),
        },
        "device-manager": {"window": f"test_device_manager[{theme}]"},
        "control-panel": {"window": f"test_properties[control-panel-{theme}]"},
        "display-properties": {"first page": f"test_properties[display-properties-{theme}]"},
        "file-manager": {"GTK 3 navigation": f"test_file_manager_navigation[{theme}]"},
        "widget-gallery": cases(
            "test_widget_gallery_window_matches_windows",
            {
                f"{renderer} {state}": f"{state}-{theme}-{renderer}"
                for renderer in ("gtk3", "gtk4", "qt")
                for state in ("active", "inactive", "interaction")
            },
        ),
    }


def classic_states(theme):
    size = SIGN_IN_SIZE[theme]
    nt = theme in SHUTDOWN_CHOICES
    states = shell_states(theme)
    states["taskbar"] |= cases(
        "test_start_button_states",
        {
            f"Start button {state}": f"{state}-{theme}"
            for state in ("idle", "held-outside", "released-outside", "dismissed")
        },
    )
    states["run"] = {
        "dialog": f"test_run_dialog[{theme}]",
        **cases(
            "test_run_native_states",
            {state: f"{theme}-{state}" for state in ("empty", "typed", "ok-focus", "cancel-focus", "cancel-held")},
        ),
        **cases("test_run_history_popup", {f"history {state}": f"{state}-{theme}" for state in ("open", "down")}),
    }
    states["sign-in"] = cases(
        "test_session_screen",
        {
            "idle": f"{theme}-sign-in-{size}",
            "password typed": f"{theme}-sign-in-{size}-typed",
            "rejected": f"{theme}-sign-in-{size}-rejected",
        },
    )
    states["lock-screen"] = cases(
        "test_session_screen",
        {
            "idle": f"{theme}-lock-screen-{size}",
            "password typed": f"{theme}-lock-screen-password-typed",
            "rejected": f"{theme}-lock-screen-rejected",
        },
    )
    pages = (
        ("themes", "desktop", "screen-saver", "appearance")
        if theme == "winxp-classic"
        else (
            "background",
            "screen-saver",
            *(() if theme == "win95" else ("web",)),
            "settings",
        )
    )
    states["display-properties"] |= cases(
        "test_display_properties_tabs", {f"{page} page": f"{theme}-{page}" for page in pages}
    )
    states["shutdown"] = {
        "chooser": f"test_shutdown_chooser[{theme}-{SHUTDOWN_CHOOSER.get(theme, 'shutdown.png')}]",
        "button states": f"test_shutdown_button_states[{theme}]",
    }
    states["motion"] = {
        "title strip": f"test_title_strip_motion[{theme}-1]",
        "maximize and restore": f"test_legacy_maximize_motion[{theme}]"
        if theme in ("win98", "winxp-classic")
        else f"test_zoom_maximize_keeps_the_full_client_painted[{theme}-1]",
    }
    if nt:
        states["device-manager"]["toolbar button states"] = f"test_device_manager_console_states[{theme}]"
        states["file-manager"]["GTK 4 navigation"] = f"test_file_manager_navigation_gtk4[{theme}]"
        states["shutdown"] |= cases(
            "test_shutdown_combo_states", {state: f"{state}-{theme}" for state in ("dropdown", "choices")}
        )
        states["shutdown"] |= cases(
            "test_shutdown_dropdown_keyboard_full_frame",
            {f"{choice} highlighted": f"{theme}-{choice}" for choice in SHUTDOWN_CHOICES[theme]},
        )
    else:
        states["device-manager"]["Refresh button states"] = f"test_device_manager_actions[full-{theme}]"
        states["shutdown"]["radio states"] = f"test_shutdown_radio_states[{theme}]"
    if theme in ("win98", "win2k"):
        states["control-panel"]["icon selected"] = f"test_control_panel_selection[{theme}]"
    else:
        states["control-panel"]["last icon"] = f"test_control_panel_end[{theme}]"
    if theme == "winxp-classic":
        states["control-panel"] |= {
            "category view": f"test_control_panel_category[{theme}]",
            "category link under the pointer": f"test_control_panel_category_link_hover[{theme}]",
        }
    return states


def luna_states(theme):
    states = shell_states(theme)
    states["run"] = {
        "dialog": f"test_run_dialog[{theme}]",
        **cases(
            "test_run_native_states",
            {state: f"{theme}-{state}" for state in ("empty", "typed", "ok-focus", "cancel-focus", "cancel-held")},
        ),
        **cases("test_run_history_popup", {f"history {state}": f"{state}-{theme}" for state in ("open", "down")}),
    }
    states["start-menu"] |= cases(
        "test_start_menu_interaction",
        {f"Recent Documents {state}": f"{theme}-recent-{state}" for state in ("selection", "popup")},
    )
    states["display-properties"] |= cases(
        "test_display_properties_tabs",
        {
            f"{page} page": f"{theme}-{page}"
            for page in (
                "themes",
                "desktop",
                "screen-saver",
                "screen-saver-blank",
                "screen-saver-settings",
                "appearance",
            )
        },
    )
    states["control-panel"] |= {
        "category view": f"test_control_panel_category[{theme}]",
        "category link under the pointer": f"test_control_panel_category_link_hover[{theme}]",
    }
    states["device-manager"]["toolbar button states"] = f"test_device_manager_console_states[{theme}]"
    states["file-manager"]["GTK 4 navigation"] = f"test_file_manager_navigation_gtk4[{theme}]"
    states["lock-screen"] = {"idle": f"test_session_screen[{theme}-lock-screen-1024x768]"}
    states["shutdown"] = {
        "chooser": f"test_shutdown_chooser[{theme}-shutdown-96dpi.png]",
        "button states": f"test_shutdown_button_states[{theme}]",
    }
    states["motion"] = {
        "title strip": f"test_title_strip_motion[{theme}-1]",
        "maximize and restore": f"test_legacy_maximize_motion[{theme}]",
    }
    return states


def aero_states(theme):
    states = shell_states(theme)
    states["run"] = {
        "dialog": f"test_run_dialog[{theme}]",
        **cases("test_run_history_popup", {f"history {state}": f"{state}-{theme}" for state in ("open", "down")}),
    }
    states["display-properties"] |= cases(
        "test_display_resolution_picker",
        {f"resolutions {state}": f"{state}-{theme}" for state in ("open", "up", "click")},
    )
    states["control-panel"] |= {
        "category under the pointer": f"test_control_panel_hover[hover-{theme}]",
        "category fade": f"test_control_panel_hover[hover-opening-{theme}]",
        "category pressed": f"test_control_panel_category_press[category-press-{theme}]",
        "category focused": f"test_control_panel_category_press[category-focus-{theme}]",
    }
    states["device-manager"]["toolbar button states"] = f"test_device_manager_console_states[{theme}]"
    states["file-manager"]["GTK 4 navigation"] = f"test_file_manager_navigation_gtk4[{theme}]"
    states["sign-in"] = cases(
        "test_session_screen",
        {
            state: f"{theme}-sign-in-{state}"
            for state in (
                "800x600",
                "password-typed",
                "password-selected",
                "password-cleared",
                "rejected-800x600",
                "submit-hover",
                "submit-held",
                "power-menu-open",
            )
        },
    )
    states["lock-screen"] = {"idle": f"test_session_screen[{theme}-lock-screen-800x600]"}
    states["shutdown"] = {
        "chooser": f"test_shutdown_chooser[{theme}-shutdown.png]",
        "button states": f"test_shutdown_button_states[{theme}]",
        **cases("test_shutdown_combo_states", {state: f"{state}-{theme}" for state in ("dropdown", "choices")}),
    }
    states["motion"] = {"window": f"test_window_motion[{theme}]"}
    return states


REQUIRED_STATES = {
    **{theme: classic_states(theme) for theme in SIGN_IN_SIZE},
    "winxp": luna_states("winxp"),
    "win7": aero_states("win7"),
}


def missing_states(required, collected):
    """The required states whose case pytest does not collect, as "component: state (case)"."""
    return [
        f"{component}: {state} ({case})"
        for component, states in required.items()
        for state, case in states.items()
        if case not in collected
    ]
