"""Render GTK controls in a separate process (GTK 3 and 4 cannot share a process).

Invoked inside a disposable KWin session by showcase.gtk_controls; never uses the user's display.
"""

import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import gi
from capture_waits import once_active, presentation_is_overdue

VERSION, THEME, OUTPUT = sys.argv[1:4]
AUDIT = "--consistency" in sys.argv[4:]
CAPTION_CROPS = "--caption-crops" in sys.argv[4:]
COMPOSITOR_CAPTIONS = "--compositor-captions" in sys.argv[4:]
CANCELLATION_CAPTURES = "--caption-cancellations" in sys.argv[4:]
COMPOSITOR_RADIOS = "--compositor-radios" in sys.argv[4:]
RADIO_BACKDROP = sys.argv[sys.argv.index("--radio-backdrop") + 1] if "--radio-backdrop" in sys.argv[4:] else None
CAPTION_MARKER_RGB = (225, 12, 207)
gi.require_version("Gtk", VERSION)
from gi.repository import GLib, Gtk  # noqa: E402

V4 = VERSION == "4.0"
AERO_CAPTION_CROPS = CAPTION_CROPS and THEME == "Chicago95Aero"
CLASSIC_CAPTION_CROPS = CAPTION_CROPS and THEME == "Chicago95"
LUNA_CAPTION_CROPS = CAPTION_CROPS and THEME == "Chicago95Luna"
NATIVE_CAPTION = AERO_CAPTION_CROPS or CLASSIC_CAPTION_CROPS or LUNA_CAPTION_CROPS
# A window that only carries the maximized class keeps a size the compositor has to stretch onto the screen.
REALLY_MAXIMIZED = AERO_CAPTION_CROPS if V4 else CLASSIC_CAPTION_CROPS
if AERO_CAPTION_CROPS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
    from aero.gtk.caption import FACE_HEIGHT, caption_widths, gtk4_caption_top, maximized_caption_top
elif CLASSIC_CAPTION_CROPS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
    from lib.gtk_header import CAPTION_H, CAPTION_H_120, CAPTION_W, DEVICE_FACE_TOP_120, gtk3_caption_cells_120
elif LUNA_CAPTION_CROPS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime/luna/aurorae"))
    from make_luna_aurorae import BUTTON as LUNA_CAPTION_SIZE
    from make_luna_aurorae import LARGE_CAPTION as LUNA_CAPTION_PIXELS_120
if V4:
    gi.require_version("Gsk", "4.0")
    gi.require_version("Graphene", "1.0")
    from gi.repository import Graphene, Gsk


def add(box, widget):
    if V4:
        box.append(widget)
    else:
        box.pack_start(widget, False, False, 0)


def caption_marker(position):
    red, green, blue = CAPTION_MARKER_RGB
    return red, green, (blue + position) % 256


def frame_has_caption_marker(path, marker):
    import numpy as np
    from PIL import Image

    with Image.open(path) as image:
        pixels = np.asarray(image.convert("RGB"))
    return np.any(np.all(pixels == marker, axis=-1))


def radio_capture_layout(radio, colour):
    canvas = Gtk.Fixed()
    canvas.set_size_request(64, 48)
    canvas.put(radio, 12, 12)
    marker = Gtk.DrawingArea()
    marker.set_size_request(32, 8)
    if V4:
        marker.add_css_class("capture-marker")
        provider = Gtk.CssProvider()
        css = ".capture-marker {{ background: #{:02x}{:02x}{:02x}; }}".format(*colour)
        provider.load_from_data(css.encode())
        marker.get_style_context().add_provider(provider, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    else:

        def draw_marker(_widget, painter):
            painter.set_source_rgb(*(channel / 255 for channel in colour))
            painter.paint()
            return True

        marker.connect("draw", draw_marker)
    canvas.put(marker, 12, 36)
    return canvas


def input_widgets():
    for kind in ("dropdown", "spinbox"):
        for state in ("normal", "disabled", "hovered", "pressed"):
            if kind == "dropdown":
                control = Gtk.DropDown.new_from_strings(["First item", "Second item"]) if V4 else Gtk.ComboBoxText()
                if not V4:
                    control.append_text("First item")
                    control.append_text("Second item")
                    control.set_active(0)
            else:
                control = Gtk.SpinButton.new_with_range(0, 100, 1)
                control.set_value(42)
            control.set_size_request(160, -1)
            control.set_sensitive(state != "disabled")
            control.set_can_focus(False)
            if state in ("hovered", "pressed"):
                control.set_state_flags(Gtk.StateFlags.PRELIGHT if state == "hovered" else Gtk.StateFlags.ACTIVE, False)
            yield kind, state, control


def widgets():
    buttons = []
    for caption, state in (
        ("Normal", None),
        ("Hovered", Gtk.StateFlags.PRELIGHT),
        ("Pressed", Gtk.StateFlags.ACTIVE),
        ("Disabled", Gtk.StateFlags.INSENSITIVE),
    ):
        button = Gtk.Button(label=caption)
        if state is not None:
            button.set_state_flags(state, False)
        buttons.append(button)
    yield "Buttons", "Push buttons: normal, hovered, pressed, disabled", buttons
    checks = []
    for label, active, disabled in (("Off", False, False), ("On", True, False), ("Disabled", True, True)):
        check = Gtk.CheckButton(label=label)
        check.set_active(active)
        check.set_sensitive(not disabled)
        checks.append(check)
    mixed = Gtk.CheckButton(label="Mixed")
    mixed.set_inconsistent(True)
    yield "Buttons", "Check boxes: off, on, disabled, mixed", [*checks, mixed]
    radios = []
    for label in ("Selected", "Other", "Disabled"):
        radio = (
            Gtk.CheckButton(label=label)
            if V4
            else Gtk.RadioButton.new_with_label_from_widget(radios[0] if radios else None, label)
        )
        if V4 and radios:
            radio.set_group(radios[0])
        radios.append(radio)
    radios[0].set_active(True)
    radios[-1].set_sensitive(False)
    yield "Buttons", "Radio buttons", radios
    entries = []
    for text in ("Editable text", "Read only", "Disabled"):
        entry = Gtk.Entry()
        entry.set_text(text)
        entry.set_width_chars(12)
        entry.set_editable(text != "Read only")
        entry.set_sensitive(text != "Disabled")
        entries.append(entry)
    yield "Inputs", "Text fields", entries
    inputs = list(input_widgets())
    for kind, title in (("dropdown", "Drop-down"), ("spinbox", "Spin box")):
        yield (
            "Inputs",
            f"{title}: normal, disabled, hovered, pressed",
            [control for control_kind, _state, control in inputs if control_kind == kind],
        )
    for point in (None, "after"):
        for orientation in ("horizontal", "vertical"):
            label = "with ticks" if point else "plain"
            yield (
                "Ranges",
                f"Sliders: {orientation}, {label}, normal, disabled, hovered, pressed",
                [
                    control
                    for state, axis, control in slider_widgets(point)
                    if axis == orientation and state in ("normal", "disabled", "hovered", "pressed")
                ],
            )
    progress = Gtk.ProgressBar()
    progress.set_fraction(0.55)
    progress.set_size_request(260, -1)
    yield "Ranges", "Progress bar", [progress]
    states = []
    for fraction, enabled in ((0, True), (1, True), (0.55, False)):
        bar = Gtk.ProgressBar()
        bar.set_fraction(fraction)
        bar.set_sensitive(enabled)
        bar.set_size_request(160, -1)
        states.append(bar)
    yield "Ranges", "Progress bars: empty, full, disabled", states
    directions = []
    for vertical, inverted in ((False, True), (True, False), (True, True)):
        bar = Gtk.ProgressBar()
        bar.set_fraction(0.55)
        bar.set_inverted(inverted != vertical)
        bar.set_orientation(Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL)
        bar.set_size_request(-1, 90) if vertical else bar.set_size_request(160, -1)
        bar.set_valign(Gtk.Align.CENTER)
        directions.append(bar)
    yield "Ranges", "Progress bars: reversed, vertical, vertical reversed", directions
    for orientation, name in ((Gtk.Orientation.HORIZONTAL, "horizontal"), (Gtk.Orientation.VERTICAL, "vertical")):
        bars = []
        for state in ("normal", "disabled", "hovered", "pressed"):
            bar = Gtk.Scrollbar(
                orientation=orientation, adjustment=Gtk.Adjustment(value=25, lower=0, upper=100, page_size=20)
            )
            bar.set_size_request(220 if name == "horizontal" else -1, 100 if name == "vertical" else -1)
            bar.set_sensitive(state != "disabled")
            if state in ("hovered", "pressed"):
                bar._audit_interaction = state
            bars.append(bar)
        label = f"Scroll bars: {name}, normal / disabled / thumb hover / thumb pressed"
        yield "Ranges", label + (" (GTK4 end arrows are decorative)" if V4 else ""), bars
    for state in ("first", "second", "disabled", "hovered"):
        tabs = Gtk.Notebook()
        for name in ("General", "Details", "Advanced"):
            tabs.append_page(Gtk.Label(label=f"{name} settings"), Gtk.Label(label=name))
        tabs.set_size_request(350, 90)
        tabs._audit_page = 1 if state == "second" else 0
        tabs._audit_tab_hover = state == "hovered"
        tabs.set_sensitive(state != "disabled")
        yield "Navigation", "Tabs" if state == "first" else f"Tabs: {state}", [tabs]
    listing = Gtk.ListBox()
    for name in ("Documents", "Pictures", "Downloads"):
        listing.append(Gtk.Label(label=name)) if V4 else listing.add(Gtk.Label(label=name))
    listing.select_row(listing.get_row_at_index(1))
    listing.set_size_request(260, 90)
    yield "Views", "List: selected row", [listing]
    for state in ("normal", "disabled", "unlabelled"):
        frame = Gtk.Frame(label="Options" if state != "unlabelled" else None)
        frame.set_size_request(240, 80)
        child = Gtk.CheckButton(label="Enable previews")
        frame.set_child(child) if V4 else frame.add(child)
        frame.set_sensitive(state != "disabled")
        yield "Containers and text", f"Group box: {state}", [frame]
    for active in (False, True):
        yield (
            "Indicators",
            f"Switches: {'on' if active else 'off'}, normal, disabled, hovered, pressed, focused",
            [widget for state, widget in switch_widgets() if state.startswith("on-" if active else "off-")],
        )


def switch_widgets():
    for active in (False, True):
        for state in ("normal", "disabled", "hovered", "pressed", "focused"):
            widget = Gtk.Switch()
            widget.set_active(active)
            widget.set_sensitive(state != "disabled")
            widget.set_valign(Gtk.Align.CENTER)
            widget.set_halign(Gtk.Align.CENTER)
            flag = {
                "hovered": Gtk.StateFlags.PRELIGHT,
                "pressed": Gtk.StateFlags.ACTIVE,
                "focused": Gtk.StateFlags.FOCUSED,
            }.get(state)
            if flag is not None:
                widget._audit_switch_flag = flag
                widget.set_state_flags(flag, False)
            yield f"{'on' if active else 'off'}-{state}", widget


def consistency_widgets():
    caption_states = [
        ("normal", None, None),
        ("hovered", Gtk.StateFlags.PRELIGHT, None),
        ("pressed", Gtk.StateFlags.ACTIVE, None),
        ("backdrop", Gtk.StateFlags.BACKDROP, None),
    ]
    if CAPTION_CROPS:
        caption_states = [
            ("normal", None, None),
            ("disabled", None, None),
            ("restore", None, None),
            *[
                (f"{state}-{kind}", flag, kind)
                for state, flag in (("hovered", Gtk.StateFlags.PRELIGHT), ("pressed", Gtk.StateFlags.ACTIVE))
                for kind in ("minimize", "maximize", "close")
            ],
        ]
    if CANCELLATION_CAPTURES:
        caption_states = [(f"cancelled-{kind}", None, kind) for kind in ("minimize", "maximize", "close")]
    for state, flag, target in caption_states:
        bar = Gtk.HeaderBar()
        bar._caption_buttons = {}
        if NATIVE_CAPTION:
            bar.set_decoration_layout(":minimize,maximize,close")
            if not V4:
                bar.set_show_close_button(True)
            if (CLASSIC_CAPTION_CROPS or LUNA_CAPTION_CROPS) and not V4:
                # The title bar has a single line; a second one would centre the buttons lower.
                bar.set_has_subtitle(False)
            bar._caption_state = state, flag, target
            yield "Window decorations", "caption " + state, [bar]
            continue
        if V4:
            bar.set_show_title_buttons(False)
        bar.get_style_context().add_class("titlebar")
        # pack_end inserts from right to left.
        for kind in ("close", "maximize", "minimize"):
            button = Gtk.Button()
            button.get_style_context().add_class("titlebutton")
            button.get_style_context().add_class(kind)
            action = "restore" if state == "restore" and kind == "maximize" else kind
            icon = f"window-{action}-symbolic"
            if V4:
                button.set_child(Gtk.Image.new_from_icon_name(icon))
            else:
                button.add(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.BUTTON))
            button._caption_flag = flag if target in (None, kind) else None
            bar._caption_buttons[kind] = button
            if state == "disabled" and kind != "minimize":
                button.set_sensitive(False)
            if button._caption_flag is not None:
                button.set_state_flags(button._caption_flag, False)
            bar.pack_end(button)
        if not V4:
            bar.show_all()
        yield "Window decorations", "caption " + state, [bar]

    # Empty labels isolate the indicator pixels from font rasterisation and label padding.
    for kind in ("checkbox", "radio"):
        for state in (
            "normal",
            "checked",
            "mixed",
            "disabled",
            "hovered",
            "pressed",
            "checked-hovered",
            "checked-pressed",
            "focused",
        ):
            if kind == "radio" and state == "mixed":
                continue
            widget = Gtk.CheckButton() if kind == "checkbox" or V4 else Gtk.RadioButton()
            if kind == "radio":
                peer = Gtk.CheckButton() if V4 else Gtk.RadioButton()
                widget.set_group(peer) if V4 else widget.join_group(peer)
                peer.set_active(True)
                widget._peer = peer  # the group must survive until the screenshot
            widget.set_active(state.startswith("checked") or state == "disabled")
            widget.set_inconsistent(state == "mixed")
            widget.set_sensitive(state != "disabled")
            widget.set_can_focus(False)
            if state.endswith("hovered"):
                widget.set_state_flags(Gtk.StateFlags.PRELIGHT, False)
            if state.endswith("pressed"):
                widget.set_state_flags(Gtk.StateFlags.ACTIVE, False)
            if state == "focused":
                widget.set_state_flags(Gtk.StateFlags.FOCUSED, False)
            yield "Indicators", f"{kind} {state}", [widget]

    for state, switch in switch_widgets():
        yield "Indicators", f"switch {state}", [switch]

    for state, flag in (
        ("hovered", Gtk.StateFlags.PRELIGHT),
        ("pressed", Gtk.StateFlags.ACTIVE),
        ("checked", Gtk.StateFlags.CHECKED),
        ("checked-hovered", Gtk.StateFlags.CHECKED | Gtk.StateFlags.PRELIGHT),
    ):
        flat = Gtk.ToggleButton()
        if V4:
            flat.add_css_class("flat")
        else:
            flat.get_style_context().add_class("flat")
        flat.set_size_request(40, 30)
        flat.set_state_flags(flag, False)
        yield "Buttons", f"flat {state}", [flat]
    for name in ("button", "disabled-button", "entry", "disabled-entry", "selection"):
        control = Gtk.Button() if "button" in name else Gtk.Entry()
        control.set_size_request(140, 24)
        control.set_sensitive(not name.startswith("disabled"))
        if name == "selection":
            control.set_text("Selected text")
            control.select_region(0, -1)
            control._audit_focus = True
        yield "Palette", f"palette {name}", [control]

    yield "Typography", "tabfont normal", [Gtk.Label(label="General Details Advanced")]

    for position in ("top", "bottom", "left", "right"):
        for state in ("first", "second", "disabled", "hovered"):
            tabs = Gtk.Notebook()
            # Fixed label boxes isolate tab chrome from Pango's differing glyph metrics.
            for width in (42, 35, 52):
                label = Gtk.Label()
                label.set_size_request(width, 13)
                tabs.append_page(Gtk.Label(), label)
            tabs.set_tab_pos(getattr(Gtk.PositionType, position.upper()))
            tabs.set_size_request(350, 120)
            tabs._audit_page = 1 if state == "second" else 0
            tabs._audit_tab_hover = state == "hovered"
            tabs.set_sensitive(state != "disabled")
            yield "Navigation", f"tabs {state}-{position}", [tabs]

    for orientation in ("horizontal", "vertical"):
        for state, fraction in (
            ("empty", 0),
            ("low", 0.01),
            ("half", 0.55),
            ("full", 1),
            ("disabled", 0.55),
            ("inverted", 0.55),
            ("rtl", 0.55),
        ):
            progress = Gtk.ProgressBar()
            progress.set_orientation(getattr(Gtk.Orientation, orientation.upper()))
            progress.set_size_request(260, -1) if orientation == "horizontal" else progress.set_size_request(-1, 160)
            progress.set_fraction(fraction)
            progress.set_sensitive(state != "disabled")
            # Qt's vertical progress starts at the bottom; GTK's starts at the top.
            # Request the same visual direction explicitly for cross-toolkit audits.
            progress.set_inverted((state == "inverted") != (orientation == "vertical"))
            if state == "rtl":
                progress.set_direction(Gtk.TextDirection.RTL)
            yield "Ranges", f"progress {state}-{orientation}", [progress]

    for orientation in ("horizontal", "vertical"):
        for state, value in (
            ("normal", 25),
            ("start", 0),
            ("end", 80),
            ("disabled", 25),
            ("hovered", 25),
            ("pressed", 25),
        ):
            bar = Gtk.Scrollbar(
                orientation=getattr(Gtk.Orientation, orientation.upper()),
                adjustment=Gtk.Adjustment(value=value, lower=0, upper=100, page_size=20),
            )
            bar.set_size_request(220, -1) if orientation == "horizontal" else bar.set_size_request(-1, 180)
            bar.set_sensitive(state != "disabled")
            if state in ("hovered", "pressed"):
                bar._audit_interaction = state
            yield "Ranges", f"scrollbar {state}-{orientation}", [bar]

    for point in (None, "before", "after"):
        for state, orientation, scale in slider_widgets(point):
            kind = "slider" if point is None else f"slider-{point}"
            yield "Ranges", f"{kind} {state}-{orientation}", [scale]

    for state in ("normal", "disabled", "unlabelled"):
        frame = Gtk.Frame()
        if state != "unlabelled":
            # Fixed label geometry isolates frame layout from Pango glyph rasterisation.
            label = Gtk.Label()
            label.set_size_request(48, 18)
            frame.set_label_widget(label)
        frame.set_size_request(240, 80)
        child = Gtk.DrawingArea()
        child.set_size_request(8, 8)
        child.set_halign(Gtk.Align.CENTER)
        child.set_valign(Gtk.Align.CENTER)

        def draw_marker(_area, context, *_args):
            context.set_source_rgb(0, 0, 0)
            context.paint()
            return False

        child.set_draw_func(draw_marker) if V4 else child.connect("draw", draw_marker)
        frame.set_child(child) if V4 else frame.add(child)
        frame.set_sensitive(state != "disabled")
        yield "Containers and text", f"groupbox {state}", [frame]

    for kind, state, control in input_widgets():
        yield "Inputs", f"{kind} {state}", [control]


def slider_widgets(point=None):
    for orientation in ("horizontal", "vertical"):
        for state, value in (
            ("normal", 40),
            ("start", 0),
            ("end", 100),
            ("disabled", 40),
            ("hovered", 40),
            ("pressed", 40),
        ):
            scale = Gtk.Scale.new_with_range(getattr(Gtk.Orientation, orientation.upper()), 0, 100, 1)
            scale.set_draw_value(False)
            if point:
                side = (
                    (Gtk.PositionType.TOP if point == "before" else Gtk.PositionType.BOTTOM)
                    if orientation == "horizontal"
                    else (Gtk.PositionType.LEFT if point == "before" else Gtk.PositionType.RIGHT)
                )
                for mark in (0, 25, 50, 75, 100):
                    scale.add_mark(mark, side, None)
            scale.set_value(value)
            scale.set_size_request(180, 21) if orientation == "horizontal" else scale.set_size_request(21, 180)
            scale.set_sensitive(state != "disabled")
            if state in ("hovered", "pressed"):
                scale._audit_interaction = state
            yield state, orientation, scale


def native_caption_controls(header):
    """Keep GTK's button layout and set the test state on the resulting controls."""
    pending = [header]
    controls = {}
    while pending:
        widget = pending.pop()
        if isinstance(widget, Gtk.Button):
            has_class = widget.has_css_class if V4 else widget.get_style_context().has_class
            for kind in ("minimize", "maximize", "close"):
                if has_class(kind):
                    controls[kind] = widget
        if V4:
            child = widget.get_first_child()
            while child is not None:
                pending.append(child)
                child = child.get_next_sibling()
        elif isinstance(widget, Gtk.Container):
            widget.forall(pending.append)
    assert set(controls) == {"minimize", "maximize", "close"}, controls.keys()
    return controls


def gtk_caption_regions(header, root, label, scale, origin):
    allocations, faces = {}, {}
    for kind, button in header._caption_buttons.items():
        xy = button.translate_coordinates(root, 0, 0)
        if xy is None:
            raise RuntimeError(f"GTK did not place the {kind} button in {label}")
        x, y = xy[-2:]
        x, y = x - origin[0], y - origin[1]
        width = button.get_width() if V4 else button.get_allocated_width()
        height = button.get_height() if V4 else button.get_allocated_height()
        allocation = [round(edge * scale) for edge in (x, y, x + width, y + height)]
        allocations[kind] = allocation
        if AERO_CAPTION_CROPS or CLASSIC_CAPTION_CROPS or LUNA_CAPTION_CROPS:
            # Setup paints a fixed-size image within the button's border box. A
            # GTK3 allocation still includes the CSS margins, including the
            # negative leading margin between adjacent title buttons.
            if not V4:
                style = button.get_style_context()
                margin = style.get_margin(style.get_state())
                x, y = x + margin.left, y + margin.top
                width -= margin.left + margin.right
                height -= margin.top + margin.bottom
            if AERO_CAPTION_CROPS:
                face_kind = "restore" if label == "caption restore" and kind == "maximize" else kind
                image_width, image_height = caption_widths(round(96 * scale))[face_kind], FACE_HEIGHT
            elif LUNA_CAPTION_CROPS:
                image_width = image_height = LUNA_CAPTION_PIXELS_120 / scale if scale == 1.25 else LUNA_CAPTION_SIZE
            else:
                image_width = CAPTION_W
                image_height = CAPTION_H_120 / scale if scale == 1.25 else CAPTION_H
            top_left = CLASSIC_CAPTION_CROPS and scale == 1.25
            if top_left and not V4:
                # The cell starts on a device pixel and its artwork holds the face whole device pixels inside it.
                across, down = gtk3_caption_cells_120(label == "caption restore")[kind][1]
                x0, y0 = round(x * scale) + across, round(y * scale) + down
                faces[kind] = [x0, y0, x0 + round(image_width * scale), y0 + round(image_height * scale)]
                continue
            left = (x + (0 if top_left else (width - image_width) / 2)) * scale
            if V4 and AERO_CAPTION_CROPS and label == "caption restore" and kind == "maximize":
                left = (x + width) * scale - image_width * scale
            vertical_inset = 0 if top_left else (height - image_height) / 2
            if V4 and top_left:
                vertical_inset = DEVICE_FACE_TOP_120 / scale
            if V4 and AERO_CAPTION_CROPS:
                vertical_inset = gtk4_caption_top(round(96 * scale))
            if AERO_CAPTION_CROPS and label == "caption restore":
                vertical_inset = maximized_caption_top(round(96 * scale))
            top = (y + vertical_inset) * scale
            # Compare at the size of the painted face, sampling the pixels
            # whose centers lie inside it. Partial coverage and KWin's
            # resampling still affect the RGB values on the sampled edges.
            visible_top = max(y * scale, top)
            x0, y0, physical_width, physical_height = (
                math.floor(value + 0.5 + 1e-8)
                for value in (left, visible_top, image_width * scale, top + image_height * scale - visible_top)
            )
            faces[kind] = [x0, y0, x0 + physical_width, y0 + physical_height]
        else:
            faces[kind] = allocation
    return allocations, faces


def apply_gtk3_caption_state(header):
    for button in header._caption_buttons.values():
        flag = button._caption_flag
        if flag is not None:
            button.set_state_flags(flag, False)


def main():
    Gtk.init() if V4 else Gtk.init([])
    settings = Gtk.Settings.get_default()
    settings.set_property("gtk-theme-name", THEME)
    settings.set_property("gtk-enable-animations", False)
    font_family = os.environ.get("CHICAGO95_SHOWCASE_FONT")
    if font_family:
        settings.set_property("gtk-font-name", f"{font_family} 11px")
        settings.set_property("gtk-xft-dpi", 96 * 1024)
        settings.set_property("gtk-xft-antialias", 0 if font_family == "MS W98 UI" else 1)
    output = Path(OUTPUT)
    output.mkdir(parents=True, exist_ok=True)
    catalogue = list(consistency_widgets() if AUDIT else widgets())
    if AUDIT and "--only" in sys.argv:
        kinds = sys.argv[sys.argv.index("--only") + 1].split(",")
        catalogue = [row for row in catalogue if row[1].split()[0] in kinds]
    if "--sample" in sys.argv:
        sample = sys.argv[sys.argv.index("--sample") + 1]
        catalogue = [row for row in catalogue if row[1] == sample]
        assert catalogue, sample
    manifest = []
    caption_crops = {}
    loop = GLib.MainLoop()
    position = 0
    window = None
    capture_attempts = 0
    window_opened = 0
    screenshots = 0
    cancellation = None
    render_scale = float(os.environ.get("CHICAGO95_RENDER_SCALE", os.environ.get("CHICAGO95_CAPTION_SCALE", "0")))

    def show_next():
        nonlocal position, window, capture_attempts, window_opened, screenshots, cancellation
        cancellation = None
        capture_attempts = 0
        window_opened = time.monotonic()
        screenshots = 0
        if position == len(catalogue):
            (output / "manifest.json").write_text(json.dumps(manifest))
            if CAPTION_CROPS:
                (output / "caption-crops.json").write_text(json.dumps(caption_crops))
            loop.quit()
            return False
        group, label, children = catalogue[position]
        if COMPOSITOR_RADIOS:
            box = radio_capture_layout(children[0], caption_marker(position))
        else:
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            for child in children:
                add(box, child)
            for edge in ("top", "bottom", "start", "end"):
                getattr(box, f"set_margin_{edge}")(12)
        native_caption = label.startswith("caption ") and (not V4 or NATIVE_CAPTION)
        if native_caption:
            box.remove(children[0])
        if COMPOSITOR_CAPTIONS:
            # A solid marker ties the widget crop coordinates to the on-screen
            # frame. Each state has its own color so a delayed capture cannot
            # mistake the previous window for the current one.
            box.set_size_request(360, 140)
            box.get_style_context().add_class("capture-marker")
            provider = Gtk.CssProvider()
            colour = "#{:02x}{:02x}{:02x}".format(*caption_marker(position))
            provider.load_from_data(f".capture-marker {{ background-color: {colour}; }}".encode())
            box.get_style_context().add_provider(provider, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        # A real window, never Gtk.OffscreenWindow: only a real one follows the screen's scale.
        window = Gtk.Window()
        if COMPOSITOR_RADIOS and RADIO_BACKDROP:
            context = window.get_style_context()
            context.add_class("radio-capture")
            background = Gtk.CssProvider()
            background.load_from_data(f".radio-capture {{ background: {RADIO_BACKDROP}; }}".encode())
            context.add_provider(background, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        if CAPTION_CROPS and label == "caption restore":
            window.get_style_context().add_class("maximized")
            if REALLY_MAXIMIZED:
                window.maximize()
        if native_caption:
            window.set_titlebar(children[0])
        elif not V4:
            window.set_decorated(False)
        window.set_child(box) if V4 else window.add(box)
        window.present() if V4 else window.show_all()
        for child in children:
            if isinstance(child, Gtk.Notebook):
                child.set_current_page(getattr(child, "_audit_page", 0))
        for child in children:
            if getattr(child, "_audit_tab_hover", False):
                if V4:

                    def hover_tab(node):
                        if node.get_css_name() == "tabs":
                            tab = node.get_first_child()
                            while tab is not None and tab.get_css_name() != "tab":
                                tab = tab.get_next_sibling()
                            tab.get_next_sibling().set_state_flags(Gtk.StateFlags.PRELIGHT, False)
                        node = node.get_first_child()
                        while node is not None:
                            hover_tab(node)
                            node = node.get_next_sibling()

                    hover_tab(child)
                else:
                    from gi.repository import Gdk

                    label = child.get_tab_label(child.get_nth_page(1))
                    x, y = label.translate_coordinates(
                        window, label.get_allocated_width() // 2, label.get_allocated_height() // 2
                    )
                    event_window = child.get_window()
                    for candidate in event_window.get_children():
                        geometry = candidate.get_geometry()
                        if (
                            geometry.x <= x < geometry.x + geometry.width
                            and geometry.y <= y < geometry.y + geometry.height
                        ):
                            event_window = candidate
                            x, y = x - geometry.x, y - geometry.y
                            break
                    event = Gdk.Event.new(Gdk.EventType.MOTION_NOTIFY)
                    event.window, event.x, event.y = event_window, x, y
                    event.set_device(window.get_display().get_default_seat().get_pointer())
                    child.event(event)
        window.set_focus(None)
        for child in children:
            if getattr(child, "_audit_focus", False):
                child.grab_focus()
                child.select_region(0, -1)
            if hasattr(child, "_audit_switch_flag"):
                child.set_state_flags(child._audit_switch_flag, False)
        for child in children:
            state = getattr(child, "_audit_interaction", None)
            if state:
                if V4:

                    def flag_slider(widget, state=state):
                        if widget.get_css_name() == "slider":
                            widget.set_state_flags(
                                Gtk.StateFlags.PRELIGHT if state == "hovered" else Gtk.StateFlags.ACTIVE, False
                            )
                        node = widget.get_first_child()
                        while node is not None:
                            flag_slider(node)
                            node = node.get_next_sibling()

                    flag_slider(child)
                else:
                    from gi.repository import Gdk

                    start, end = child.get_slider_range()
                    allocation = child.get_allocation()
                    horizontal = child.get_orientation() == Gtk.Orientation.HORIZONTAL
                    event = Gdk.Event.new(Gdk.EventType.MOTION_NOTIFY)
                    event.window = child.get_window()
                    # GtkRange owns an input-only child window; events use its local coordinates.
                    for candidate in event.window.get_children():
                        geometry = candidate.get_geometry()
                        if (geometry.x, geometry.y, geometry.width, geometry.height) == (
                            allocation.x,
                            allocation.y,
                            allocation.width,
                            allocation.height,
                        ):
                            event.window = candidate
                            break
                    event.x = (start + end) / 2 if horizontal else allocation.width / 2
                    event.y = allocation.height / 2 if horizontal else (start + end) / 2
                    event.set_device(window.get_display().get_default_seat().get_pointer())
                    crossing = Gdk.Event.new(Gdk.EventType.ENTER_NOTIFY)
                    crossing.window, crossing.x, crossing.y = event.window, event.x, event.y
                    crossing.mode = Gdk.CrossingMode.NORMAL
                    crossing.detail = Gdk.NotifyType.NONLINEAR
                    crossing.set_device(window.get_display().get_default_seat().get_pointer())
                    child.event(crossing)
                    child.event(event)
                    if state == "pressed":
                        press = Gdk.Event.new(Gdk.EventType.BUTTON_PRESS)
                        press.window, press.x, press.y = event.window, event.x, event.y
                        press.button = 1
                        press.set_device(window.get_display().get_default_seat().get_pointer())
                        child.event(press)
        if native_caption and NATIVE_CAPTION:
            once_active(window, GLib.timeout_add, 200, lambda: prepare_native_caption(children[0]))
        elif COMPOSITOR_CAPTIONS:
            once_active(window, GLib.timeout_add, 200, lambda: prepare_compositor_caption(children[0]))
        else:
            once_active(window, GLib.timeout_add, 200, capture)
        return False

    def prepare_native_caption(header):
        # Apply the state after the compositor configures the window and GTK
        # has created its native header buttons.
        header._caption_buttons = native_caption_controls(header)
        state, flag, target = header._caption_state
        for kind, button in header._caption_buttons.items():
            if state == "disabled" and kind != "minimize":
                button.set_sensitive(False)
            button._caption_flag = flag if kind == target else None
            if button._caption_flag is not None:
                button.set_state_flags(button._caption_flag, False)
        GLib.timeout_add(100, capture)
        return False

    def prepare_compositor_caption(header):
        apply_gtk3_caption_state(header)
        GLib.timeout_add(100, capture)
        return False

    def start_cancelled_click(record, device_scale, header, label):
        """Use a real compositor pointer; never synthesize an idle state as cancelled."""
        nonlocal cancellation
        import numpy as np
        from PIL import Image

        def marker_box(path):
            with Image.open(path) as image:
                mask = np.all(np.asarray(image.convert("RGB")) == caption_marker(position), axis=2)
            counts = mask.sum(axis=1)
            assert counts.max() > 0
            rows = np.flatnonzero(counts * 2 >= counts.max())
            columns = np.flatnonzero(mask[rows].sum(axis=0) * 2 >= len(rows))
            return columns[0], rows[0], columns[-1] + 1, rows[-1] + 1

        local = marker_box(output / record["frame"])
        placed = marker_box(output / record["compositor"])
        dx, dy = placed[0] - local[0], placed[1] - local[1]
        kind = label.rsplit("-", 1)[1]
        x0, y0, x1, y1 = record["faces"][kind]
        x, y = ((x0 + x1) / 2 + dx) / device_scale, ((y0 + y1) / 2 + dy) / device_scale
        away_x = (placed[0] + placed[2]) / (2 * device_scale)
        away_y = (placed[1] + placed[3]) / (2 * device_scale)
        button = header._caption_buttons[kind]
        evidence = {"pressed": False, "clicked": False, "cancelled": False}
        cancellation = evidence
        button.connect("clicked", lambda *_: evidence.update(clicked=True))
        subprocess_args = [
            sys.executable,
            str(Path(__file__).with_name("eis_pointer.py")),
            f"move:{x},{y}",
            "wait:0.3",
            "press:left",
            "wait:0.6",
            f"move:{away_x},{away_y}",
            "wait:0.4",
            "release:left",
            "wait:0.5",
        ]
        pointer = subprocess.Popen(subprocess_args)
        deadline = time.monotonic() + 15

        def observe():
            evidence["pressed"] |= bool(button.get_state_flags() & Gtk.StateFlags.ACTIVE)
            if pointer.poll() is None and time.monotonic() < deadline:
                return True
            if pointer.poll() is None:
                pointer.kill()
                pointer.wait()
            flags = button.get_state_flags()
            evidence["cancelled"] = bool(
                pointer.returncode == 0
                and evidence["pressed"]
                and not evidence["clicked"]
                and window.get_mapped()
                and not window.is_maximized()
                and not flags & (Gtk.StateFlags.ACTIVE | Gtk.StateFlags.PRELIGHT)
            )
            if not evidence["cancelled"]:
                loop.quit()
                raise RuntimeError(f"GTK did not cancel {kind} after real press and release outside: {evidence}")
            GLib.timeout_add(150, capture)
            return False

        GLib.timeout_add(25, observe)

    def capture():
        nonlocal position, capture_attempts, screenshots
        group, label, children = catalogue[position]
        if label == "tabfont normal":
            from gi.repository import Pango

            context = children[0].get_pango_context()
            description = context.get_font_description()
            resolved = context.load_font(description).describe()
            (output / "font.json").write_text(
                json.dumps(
                    {
                        "requested_family": description.get_family(),
                        "resolved_family": resolved.get_family(),
                        "size": description.get_size() / Pango.SCALE,
                        "absolute": description.get_size_is_absolute(),
                    }
                )
            )
        if not V4 and label.startswith("caption "):
            apply_gtk3_caption_state(children[0])
        native_caption = NATIVE_CAPTION and label.startswith("caption ")
        if native_caption:
            header = children[0]
            state, flag, target = header._caption_state
            if REALLY_MAXIMIZED and state == "restore" and not window.is_maximized():
                capture_attempts += 1
                if capture_attempts <= 10:
                    return True
                loop.quit()
                raise RuntimeError("The GTK window did not maximize before its Restore capture")
            assert header._caption_buttons == native_caption_controls(header), label
            if state == "disabled":
                for kind in ("maximize", "close"):
                    assert header._caption_buttons[kind].get_state_flags() & Gtk.StateFlags.INSENSITIVE, kind
            if flag is not None:
                assert header._caption_buttons[target].get_state_flags() & flag, label
        path = output / f"{position}.png"
        origin = (0, 0)
        if COMPOSITOR_RADIOS:
            try:
                subprocess.run(["spectacle", "-b", "-n", "-f", "-o", str(path)], check=True, timeout=15)
            except (OSError, subprocess.SubprocessError):
                loop.quit()
                raise
            if not frame_has_caption_marker(path, caption_marker(position)):
                screenshots += 1
                if not presentation_is_overdue(screenshots, time.monotonic() - window_opened):
                    window.present()
                    window.queue_draw()
                    return True
                loop.quit()
                raise RuntimeError(f"The GTK window did not paint its capture marker for {label}")
        elif V4:
            root = window if native_caption else window.get_child()
            # Snapshot the real widget tree, including the native theme's state styling.
            paintable = Gtk.WidgetPaintable.new(root)
            width, height = root.get_width(), root.get_height()
            if native_caption:
                # The paintable includes any frame outside GTK's content coordinates.
                # Use its natural size so the window chrome is never rescaled to fit.
                valid, bounds = root.compute_bounds(root)
                assert valid
                origin = (bounds.get_x(), bounds.get_y())
                width, height = paintable.get_intrinsic_width(), paintable.get_intrinsic_height()
            snapshot = Gtk.Snapshot()
            device_scale = render_scale or window.get_scale_factor()
            snapshot.scale(device_scale, device_scale)
            paintable.snapshot(snapshot, width, height)
            node = snapshot.to_node()
            if node is None:
                # A busy compositor may not have produced the first frame yet.
                capture_attempts += 1
                if capture_attempts <= 10:
                    return True
                raise RuntimeError(f"GTK4 did not paint {label} after repeated capture attempts")
            if native_caption:
                renderer = window.get_renderer()
            else:
                renderer = Gsk.CairoRenderer.new()
                renderer.realize(window.get_surface())
            # The widget's whole allocation, not the node's bounds: text can leave those fractional,
            # which rounds differently at each scale.
            viewport = Graphene.Rect().init(0, 0, width * device_scale, height * device_scale)
            texture = renderer.render_texture(node, viewport)
            texture.save_to_png(str(path))
            if not native_caption:
                renderer.unrealize()
        else:
            import cairo

            root = window
            device_scale = render_scale or window.get_scale_factor()
            surface = cairo.ImageSurface(
                cairo.FORMAT_ARGB32,
                round(window.get_allocated_width() * device_scale),
                round(window.get_allocated_height() * device_scale),
            )
            surface.set_device_scale(device_scale, device_scale)
            window.draw(cairo.Context(surface))
            surface.write_to_png(str(path))
        if CAPTION_CROPS and label.startswith("caption "):
            allocations, faces = gtk_caption_regions(children[0], root, label, device_scale, origin)
            caption_crops[label] = {"frame": path.name, "allocations": allocations, "faces": faces}
            if V4:
                surface = window.get_surface()
                caption_crops[label]["rendering"] = {
                    "surface_scale": surface.get_scale() if hasattr(surface, "get_scale") else None,
                    "integer_scale_factor": surface.get_scale_factor(),
                    "renderer": window.get_renderer().__gtype__.name,
                }
            if COMPOSITOR_CAPTIONS:
                screen = output / f"{position}-compositor.png"
                screen.unlink(missing_ok=True)
                try:
                    subprocess.run(["spectacle", "-b", "-n", "-f", "-o", str(screen)], check=True, timeout=15)
                except (OSError, subprocess.SubprocessError):
                    loop.quit()
                    raise
                marker = caption_marker(position)
                if not frame_has_caption_marker(screen, marker):
                    screenshots += 1
                    if not presentation_is_overdue(screenshots, time.monotonic() - window_opened):
                        window.present()
                        window.queue_draw()
                        return True
                    loop.quit()
                    raise RuntimeError(
                        f"The compositor did not present the GTK window for {label}. Last frame: {screen}"
                    )
                caption_crops[label]["compositor"] = screen.name
                caption_crops[label]["marker"] = "#{:02x}{:02x}{:02x}".format(*marker)
                if CANCELLATION_CAPTURES:
                    if cancellation is None:
                        start_cancelled_click(caption_crops[label], device_scale, children[0], label)
                        return False
                    assert cancellation["cancelled"], label
                    caption_crops[label]["interaction"] = cancellation
        manifest.append([group, label, path.name])
        window.destroy()
        position += 1
        GLib.idle_add(show_next)
        return False

    GLib.idle_add(show_next)
    loop.run()
    if position != len(catalogue):
        raise SystemExit("GTK capture ended before all samples were written")


if __name__ == "__main__":
    main()
