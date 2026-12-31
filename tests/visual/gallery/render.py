"""Real controls painted by the toolkit in a private, installed desktop session."""

import json
import math
import os
import sys
from pathlib import Path

from geometry import (
    device_overhang,
    fit_axis,
    fit_control,
    fit_device_control,
    match_device_width,
    pixels,
    range_thumb,
    snap_child_span,
    whole_pixels,
)
from navigation import gtk_menu, gtk_views, qt_views

views = "--views" in sys.argv
layout = json.loads(Path(__file__).with_name("views.json" if views else "controls.json").read_text())
native_path = Path("gallery-native.json")
native = json.loads(native_path.read_text()) if native_path.is_file() else {}
scale = float(os.environ.get("GALLERY_SCALE", "1"))

REPO = Path(__file__).resolve().parents[3] / "runtime"


def default_application_icon(look):
    # A classic reference pair supplies the icon Windows itself drew in the caption.
    if "GALLERY_ICON" in os.environ:
        return Path(os.environ["GALLERY_ICON"])
    flags = REPO / "plasmoids/org.chicago95.start/contents/images"
    if look in ("1995", "2000"):
        return flags / "logo-flag-16.png"
    if look == "1998":
        return flags / "logo-flag-win98-20.png"
    return REPO / "data/icons" / ("windows-7-application.png" if look == "aero" else "windows-xp-application.png")


STOCK_FONT_FAMILIES = {1: "Chicago95 Windows 98", 1.25: "Chicago95 Windows 98 120 DPI"}
LINKED_TAHOMA_FAMILIES = {1: "Chicago95 Windows 2000 Tahoma", 1.25: "Chicago95 Windows XP Tahoma 120 DPI"}


def linked_tahoma_family(look, scale):
    """The Tahoma strike XP links into a field: at 96 DPI XP has its own, with the five-pixel bullet."""
    if scale == 1 and look in ("2001", "luna"):
        return "Chicago95 Windows XP Tahoma 96 DPI"
    return LINKED_TAHOMA_FAMILIES[scale]


def stock_control_font(look, scale):
    """The Win32 fixture explicitly sends DEFAULT_GUI_FONT to its children.

    At 96 and 120 DPI the 98, 2000 and XP native captures have the same MS Sans
    Serif bitmap glyphs, including when the desktop default is Tahoma.
    Use the imported equivalent, not the desktop's message font.
    """
    # Windows 7 maps the stock font to the outline Microsoft Sans Serif; its capture is at 96 DPI alone.
    if look == "aero" and scale == 1:
        return "Chicago95 Windows 7 MS Sans Serif", 8.25
    if look not in ("1998", "2000", "2001", "luna"):
        return None
    if scale not in STOCK_FONT_FAMILIES:
        return None
    return STOCK_FONT_FAMILIES[scale], 8.25


def control_rect(key, rect):
    x, y, width, height = rect
    # SS_ETCHEDHORZ reduces the requested span by its two end pixels.
    # GtkSeparator and QFrame accept the visible line width directly.
    if key == "separator/horizontal":
        width -= 2
    return x, y, width, height


def gtk_gallery(version):
    import gi

    gi.require_version("Gtk", f"{version}.0")
    from gi.repository import Gio, GLib, Gtk

    sys.path.insert(0, str(Path.home() / ".local/lib/chicago95"))
    from classic_input_geometry import classic_password_character
    from classic_theme import CLASSIC_LOOKS
    from gtk_inputs import bind_read_only_entry, stacked_spin_button

    modern = version == 4
    look = os.environ.get("GALLERY_LOOK")
    classic = look in CLASSIC_LOOKS
    stock_luna = (look, scale) == ("luna", 1)
    device_grid = modern and (classic or look in ("luna", "aero"))
    window = Gtk.Window(title="Controls")
    header = Gtk.HeaderBar()
    if look:
        # DWM starts the title five pixels after the icon.
        caption = Gtk.Box(spacing=5 if look == "aero" and scale == 1 else 2)
        # Win32 supplies its default application icon when the gallery class
        # has no hIcon. Give GTK the same icon at the ordinary menu allocation.
        icon = Gio.FileIcon.new(Gio.File.new_for_path(str(default_application_icon(look))))
        image = Gtk.Image.new_from_gicon(icon) if modern else Gtk.Image.new_from_gicon(icon, Gtk.IconSize.MENU)
        image.set_pixel_size(16)
        label = Gtk.Label(label=window.get_title())
        if modern:
            header.add_css_class("chicago95-caption")
            header.set_title_widget(Gtk.Box())
            label.add_css_class("title")
            caption.append(image)
            caption.append(label)
        else:
            header.get_style_context().add_class("chicago95-caption")
            header.set_custom_title(Gtk.Box())
            label.get_style_context().add_class("title")
            caption.pack_start(image, False, False, 0)
            caption.pack_start(label, False, False, 0)
        header.pack_start(caption)
    if modern:
        if not look:
            header.set_title_widget(Gtk.Label(label="Controls"))
        header.set_show_title_buttons(True)
    else:
        # GTK 3 copies this title to the window even with a custom title widget.
        header.set_title(window.get_title())
        if (classic and scale == 1) or look == "aero" or stock_luna:
            # The reference window has a single caption line.
            header.set_has_subtitle(False)
        header.set_show_close_button(True)
    window.set_titlebar(header)
    if look:
        # Keep the bitmap-derived caption glyphs on the device grid. GTK 3 holds the font the label had when its
        # context was made: outside a title bar that is the stock bold.
        label.get_pango_context().set_round_glyph_positions(True)
    canvas = Gtk.Fixed()
    font = stock_control_font(look, scale)
    if font:
        family, points = font
        # XP links Tahoma into a field for glyphs its font lacks: the password bullet is one.
        linked = f', "{linked_tahoma_family(look, scale)}"' if look in ("2001", "luna") else ""
        if look == "aero":
            linked = ', "Segoe UI"'
        # GTK 3 sets the text on the entry node itself.
        field = "entry > text" if modern else "entry"
        css = (
            f'.gallery-stock-font, .gallery-stock-font * {{ font-family: "{family}"; font-size: {points}pt; }}'
            f' .gallery-stock-font {field} {{ font-family: "{family}"{linked}; }}'
        )
        provider = Gtk.CssProvider()
        provider.load_from_data(css.encode())
        if modern:
            Gtk.StyleContext.add_provider_for_display(
                window.get_display(), provider, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1
            )
            canvas.add_css_class("gallery-stock-font")
        else:
            Gtk.StyleContext.add_provider_for_screen(
                window.get_screen(), provider, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1
            )
            canvas.get_style_context().add_class("gallery-stock-font")
    if device_grid and look == "aero" and scale != 1:
        # The Win32 list box keeps the item height of the font it was created with, 20 pixels at 144 DPI, when
        # the gallery sends it Segoe UI and its 24-pixel line.
        provider = Gtk.CssProvider()
        provider.load_from_string(
            ".gallery-stock-items > row { min-height: 13px; }"
            " .gallery-stock-items > row > label { margin-top: -2px; margin-bottom: -2px; }"
        )
        Gtk.StyleContext.add_provider_for_display(window.get_display(), provider, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
    content = canvas
    if modern and not classic:
        # A Win32 child can exceed the requested client area without resizing
        # its parent. GtkFixed instead propagates every child's minimum size.
        viewport = Gtk.Viewport()
        viewport.set_scroll_to_focus(False)
        viewport.set_child(canvas)
        content = Gtk.ScrolledWindow()
        content.set_policy(Gtk.PolicyType.EXTERNAL, Gtk.PolicyType.EXTERNAL)
        content.set_child(viewport)
        content.set_size_request(*layout["client"])
    if views:
        # Classic and Luna leave a strip between the menu bar and the canvas. On the device grid it is one device
        # pixel, which the menu bar's own box holds past its last painted row.
        strip = int(classic or look in ("luna", "aero")) and not (device_grid and scale != 1)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=int(strip))
        menu = gtk_menu(Gtk, modern)
        if modern:
            box.append(menu)
            box.append(content)
        else:
            box.pack_start(menu, False, True, 0)
            box.pack_start(canvas, True, True, 0)
        (window.set_child if modern else window.add)(box)
    else:
        (window.set_child if modern else window.add)(content)
        if classic and modern:
            window.set_default_size(*layout["client"])
    canvas.set_size_request(*layout["client"])
    marker = Gtk.DrawingArea()
    marker.set_size_request(5, 5)

    def draw(context):
        context.set_source_rgb(1, 0, 1)
        context.paint()

    if device_grid and scale != 1:
        marker.add_css_class("gallery-registration")
    elif modern:
        marker.set_draw_func(lambda _, context, w, h: draw(context))
    else:
        marker.connect("draw", lambda _, context: draw(context))
    canvas.put(marker, 0, 0)
    widgets = {}
    for key, rect in layout["controls"].items():
        x, y, width, height = control_rect(key, rect)
        kind, state = key.split("/")
        orientation = Gtk.Orientation.VERTICAL if state == "vertical" else Gtk.Orientation.HORIZONTAL
        if kind == "menu-bar":
            widgets[key] = menu
            continue
        if kind in ("toolbar", "status-bar", "tree", "table"):
            widget = gtk_views(
                Gtk,
                kind,
                modern,
                classic=classic,
                icon_size=round(16 / scale) if not classic else 16,
                device_scale=scale if device_grid else 1,
                xp_origin=(look, scale) == ("2001", 1),
                aero=(look, scale) == ("aero", 1),
                luna=stock_luna,
            )
        elif kind == "button":
            widget = Gtk.ToggleButton(label="Button") if state == "toggled" else Gtk.Button(label="Button")
            if state == "toggled":
                widget.set_active(True)
            if state == "pressed":
                widget.set_state_flags(Gtk.StateFlags.ACTIVE, False)
        elif kind == "entry":
            widget = Gtk.Entry()
            bind_read_only_entry(widget)
            widget.set_width_chars(1)
            widget.set_text("" if state == "empty" else "Sample")
            widget.set_editable(state != "read-only")
            if look == "aero" and scale == 1 and state == "password":
                widget.set_invisible_char("\u25cf")
            elif (device_grid or stock_luna) and state == "password":
                # GTK 4 lets the application choose the password mask: at 125% Tahoma's black circle is the XP one.
                widget.set_invisible_char(classic_password_character(look))
            widget.set_visibility(state != "password")
        elif kind in ("checkbox", "radio"):
            if kind == "radio":
                # An unchecked radio needs a second, selected member in its own group.
                peer = Gtk.CheckButton() if modern else Gtk.RadioButton()
                widget = Gtk.CheckButton() if modern else Gtk.RadioButton.new_from_widget(peer)
                if modern:
                    widget.set_group(peer)
                peer.set_active(True)
                widget._peer = peer
            else:
                widget = Gtk.CheckButton(label="Option") if state == "labelled" else Gtk.CheckButton()
            widget.set_active(state != "off")
            widget.set_inconsistent(state == "mixed")
        elif kind == "label":
            widget = Gtk.Label(label="Sample", xalign=0)
        elif kind == "combo":
            if modern:
                widget = Gtk.DropDown.new_from_strings(["First"])
            else:
                widget = Gtk.ComboBoxText()
                widget.append_text("First")
                widget.set_active(0)
        elif kind == "spin":
            widget = Gtk.SpinButton.new_with_range(0, 100, 1)
            widget.set_width_chars(1)
            widget.set_value(42)
            if classic or device_grid or look == "aero" or stock_luna:
                widget = stacked_spin_button(widget)
        elif kind == "progress":
            widget = Gtk.ProgressBar()
            widget.set_orientation(orientation)
            widget.set_inverted(state == "vertical")
            widget.set_fraction({"half": 0.5, "vertical": 0.5, "full": 1, "empty": 0}[state])
        elif kind == "scrollbar":
            adjustment = Gtk.Adjustment(value=25, lower=0, upper=100, step_increment=1, page_increment=20, page_size=20)
            widget = Gtk.Scrollbar(orientation=orientation, adjustment=adjustment)
        elif kind == "slider":
            widget = Gtk.Scale.new_with_range(orientation, 0, 100, 1)
            widget.set_draw_value(False)
            widget.set_value(25)
        elif kind == "group":
            widget = Gtk.Frame(label="Options")
        elif kind == "tabs":
            widget = Gtk.Notebook()
            for title in ("General", "Details"):
                widget.append_page(Gtk.Box(), Gtk.Label(label=title))
        elif kind == "list":
            widget = Gtk.ListBox()
            if modern:
                widget.add_css_class("gallery-stock-items")
            if not modern and classic:
                widget.get_style_context().add_class(Gtk.STYLE_CLASS_VIEW)
            row = Gtk.ListBoxRow()
            label = Gtk.Label(label="Selected", xalign=0)
            (row.set_child if modern else row.add)(label)
            (widget.append if modern else widget.add)(row)
            widget.select_row(row)
        elif kind == "text-area":
            widget = Gtk.TextView()
            widget.get_buffer().set_text("Sample")
        elif kind == "separator":
            widget = Gtk.Separator(orientation=orientation)
        else:
            raise ValueError(key)
        widget.set_sensitive(state != "disabled")
        # A closed Win32 combo box derives its field height from the font and
        # theme. Let the toolkit allocate its natural height for the comparison.
        if (classic or look in ("luna", "aero")) and scale == 1 and kind == "slider":
            # A Win32 trackbar keeps its thumb at its leading edge however thick the control is; a GTK scale centres
            # it. The scale keeps its natural thickness at the origin of a cell of the control's size.
            scale_widget, widget = widget, Gtk.Box()
            scale_widget.set_sensitive(state != "disabled")
            scale_widget.set_size_request(*((-1, height) if state == "vertical" else (width, -1)))
            scale_widget.set_halign(Gtk.Align.START)
            scale_widget.set_valign(Gtk.Align.START)
            widget.append(scale_widget) if modern else widget.add(scale_widget)
        widget.set_size_request(width, -1 if kind == "combo" else height)
        canvas.put(widget, x, y)
        widgets[key] = widget
        if key == "button/default":
            if modern:
                window.set_default_widget(widget)
            else:
                widget.set_can_default(True)
                widget.grab_default()
    (canvas.set_focusable if modern else canvas.set_can_focus)(True)
    (window.present if modern else window.show_all)()
    if views:
        widgets["tabs/second"].set_current_page(1)
        if look in ("1995", "1998"):
            # Windows 95 and 98 keep menu access keys visible at rest; 2000 and XP hide them until Alt.
            window.set_mnemonics_visible(True)
    canvas.grab_focus()

    def client_offset():
        if modern:
            ok, bounds = canvas.compute_bounds(window)
            assert ok
            x, y = window.get_surface_transform()
            return x + bounds.get_x(), y + bounds.get_y()
        return canvas.translate_coordinates(window, 0, 0)

    def client_origin(surface_origin):
        origin = tuple(a + b for a, b in zip(client_offset(), surface_origin, strict=True))
        # Graphene keeps single precision: a fractional position returns with noise a tie would round on.
        return tuple(round(start, 3) for start in origin) if device_grid else origin

    # GTK 4 paints a box edge between device pixels as a blend, and cannot snap it. On the classic looks the
    # gallery snaps every node itself and tells the theme how far each box passes its last painted pixel.
    overhangs = {}
    thumbs = {}
    placed_nodes = []
    device_rules = Gtk.CssProvider()
    if device_grid:
        # The client ends inside a device pixel, where GTK would cut a control snapped onto that whole pixel.
        canvas.add_css_class("gallery-client")
        client_rules = Gtk.CssProvider()
        client_rules.load_from_string(".gallery-client { margin-bottom: -1px; }")
        for rules in (device_rules, client_rules):
            Gtk.StyleContext.add_provider_for_display(window.get_display(), rules, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)

    def align_controls(surface_origin=(0, 0)):
        origin = client_origin(surface_origin)
        targets = native.get("controls", {})
        # Measure the layout again without the translations of an earlier alignment.
        if device_grid:
            device_rules.load_from_string("")
        while placed_nodes:
            placed_nodes.pop().remove_css_class(placed_nodes.pop())
        for key, widget in widgets.items():
            if key == "menu-bar/rest":
                if device_grid and key in targets:
                    overhangs[key] = tuple(
                        size - extent / scale
                        for size, extent in zip(
                            (widget.get_width(), widget.get_height()), targets[key][2:], strict=True
                        )
                    )
                continue
            x, y, width, height = control_rect(key, layout["controls"][key])
            if key in targets:
                # Set real GTK allocations on the same pixel grid as the native
                # controls. Natural minimum sizes still have to fit in the theme.
                widget.set_size_request(-1, -1)
                if modern:
                    minimum = tuple(
                        widget.measure(axis, -1)[0] for axis in (Gtk.Orientation.HORIZONTAL, Gtk.Orientation.VERTICAL)
                    )
                else:
                    minimum = widget.get_preferred_width()[0], widget.get_preferred_height()[0]
                if device_grid:
                    (x, y, width, height), overhangs[key] = fit_device_control(targets[key], origin, scale, minimum)
                    if isinstance(widget, (Gtk.Scrollbar, Gtk.Scale)):
                        reserve_thumb(widget, targets[key][2:])
                else:
                    x, y, width, height = fit_control((x, y, width, height), targets[key], origin, scale, minimum)
                widget.set_size_request(width, height)
                canvas.move(widget, x, y)
            elif not modern and classic and scale == 1.25 and key.startswith("button/"):
                canvas.move(widget, match_device_width(x, width, scale, origin[0]), y)
        if device_grid:
            # Measure the layout alone first, then where the theme's own translations put each node.
            device_rules.load_from_string("* { transform: none; }")
            GLib.timeout_add(50, measure_layout, targets, surface_origin)
        return False

    def reserve_thumb(control, extents):
        """Give the thumb a box that holds its whole device pixels, in pixels from the control's start."""
        orientation = control.get_orientation()
        axis = int(orientation == Gtk.Orientation.VERTICAL)
        scrolling = isinstance(control, Gtk.Scrollbar)
        bar = control.get_first_child() if scrolling else control
        trough = bar.get_first_child()
        slider = trough.get_last_child()
        track = [0, extents[axis]]
        for node in (bar, trough):
            padding = node.get_style_context().get_padding()
            lead, trail = ((padding.left, padding.right), (padding.top, padding.bottom))[axis]
            track = [track[0] + whole_pixels(lead * scale), track[1] - whole_pixels(trail * scale)]
        adjustment = bar.get_adjustment()
        page = adjustment.get_page_size() if scrolling else 0
        reach = adjustment.get_upper() - adjustment.get_lower()
        length = math.floor(slider.measure(orientation, -1)[0] * scale)
        if scrolling:
            length = (track[1] - track[0]) * page / reach
        thumb = range_thumb(track, length, (adjustment.get_value() - adjustment.get_lower()) / (reach - page))
        size = [-1, -1]
        size[axis] = math.ceil((thumb[1] - thumb[0]) / scale)
        slider.set_size_request(*size)
        thumbs[slider] = axis, thumb

    def spans(box):
        return (
            (box.get_x() * scale, (box.get_x() + box.get_width()) * scale),
            (box.get_y() * scale, (box.get_y() + box.get_height()) * scale),
        )

    def painted_nodes(root):
        """Every visible node below root with its spans in root's coordinates, parents first."""
        pending = [(root, None)]
        while pending:
            parent, parent_index = pending.pop()
            child = parent.get_first_child()
            while child:
                ok, box = child.compute_bounds(root)
                if ok and child.get_mapped() and box.get_width() > 0 and box.get_height() > 0:
                    yield child, parent_index, spans(box)
                    pending.append((child, child))
                child = child.get_next_sibling()

    def measure_layout(targets, surface_origin):
        layouts = {node: node_spans for key in overhangs for node, _, node_spans in painted_nodes(widgets[key])}
        device_rules.load_from_string("")
        GLib.timeout_add(50, snap_to_device_grid, targets, layouts, surface_origin)
        return False

    def text_origin(widget):
        if not isinstance(widget, (Gtk.Label, Gtk.Text)):
            return None
        ok, own = widget.compute_bounds(widget)
        assert ok
        x, y = widget.get_layout_offsets() if isinstance(widget, Gtk.Label) else (0, 0)
        return x - own.get_x(), y - own.get_y()

    def snap_to_device_grid(targets, layouts, surface_origin):
        rules = []

        def declare(widget, translation, themed, painted):
            name = f"gallery-device-{len(rules)}"
            widget.add_css_class(name)
            placed_nodes.extend((name, widget))
            x, y = (f"{offset / scale:.4g}px" for offset in translation)
            right, bottom = (
                f"{(span[1] - span[0] - (pixels[1] - pixels[0])) / scale:.4g}px"
                for span, pixels in zip(themed, painted, strict=True)
            )
            rules.append(
                f".{name} {{ transform: translate({x}, {y}); "
                f"--device-overhang-x: {right}; --device-overhang-y: {bottom}; }}"
            )

        for key in overhangs:
            root = widgets[key]
            ok, box = root.compute_bounds(root)
            assert ok, key
            # A widget's own coordinates start inside its border and padding.
            root_spans = spans(box)
            grid = tuple(span[0] for span in root_spans)
            root_painted = tuple((first, first + extent) for first, extent in zip(grid, targets[key][2:], strict=True))
            declare(root, (0, 0), root_spans, root_painted)
            # themed spans, painted pixels and the translation already applied to each node's subtree
            placed = {None: (root_spans, root_painted, (0, 0))}
            for node, parent, themed in painted_nodes(root):
                if node not in layouts:
                    continue
                if parent not in placed:
                    continue
                above_themed, above_painted, above_moved = placed[parent]
                painted = [
                    list(snap_child_span(*axis)) for axis in zip(above_themed, above_painted, themed, strict=True)
                ]
                text = text_origin(node)
                if text:
                    # Glyphs are sharp from a whole pixel: text snaps where the theme starts it, not where its box does.
                    for axis, offset in enumerate(text):
                        first, last = themed[axis]
                        phase = (first + offset * scale - grid[axis]) % 1
                        first += 1 - phase if phase > 0.5 - 1e-6 else -phase
                        painted[axis] = [first, first + math.floor(last - themed[axis][0] + 1e-6)]
                if node in thumbs:
                    axis, thumb = thumbs[node]
                    painted[axis] = [grid[axis] + edge for edge in thumb]
                moved = tuple(pixels[0] - span[0] for pixels, span in zip(painted, layouts[node], strict=True))
                declare(node, [own - above for own, above in zip(moved, above_moved, strict=True)], themed, painted)
                placed[node] = (themed, painted, moved)
        # The registration square covers whole device pixels from the client's first one.
        x, y = (f"{pixels(start, scale) / scale - start:.4g}px" for start in client_origin(surface_origin))
        side = f"{pixels(marker.get_width(), scale) / scale:.4g}px"
        rules.append(
            f".gallery-registration {{ transform: translate({x}, {y}); background: no-repeat 0 0 / {side} {side} "
            "linear-gradient(#FF00FF, #FF00FF); }"
        )
        ok, frame = window.compute_bounds(window)
        assert ok
        across, down = (device_overhang(extent, scale) for extent in (frame.get_width(), frame.get_height()))
        rules.append(f"window.csd {{ --frame-overhang-x: {across:.4g}px; --frame-overhang-y: {down:.4g}px; }}")
        device_rules.load_from_string("\n".join(rules))
        return False

    if scale != 1:
        if views and native:

            def fit_menu():
                origin_y = client_offset()[1] - menu.get_allocated_height() - box.get_spacing()
                target_height = native["controls"]["menu-bar/rest"][3]
                old_height = menu.get_allocated_height()
                _, height = fit_axis(0, old_height, 0, target_height, origin_y, scale, fixed_start=True)
                if height != old_height:
                    menu.set_size_request(-1, height)
                GLib.timeout_add(70, align_controls)
                return False

            GLib.idle_add(fit_menu)
        else:
            GLib.idle_add(align_controls)

    def record_client():
        boxes = {}
        for key, widget in widgets.items():
            if modern:
                ok, box = widget.compute_bounds(canvas)
                assert ok, key
                # Graphene keeps single precision: a fractional position returns with noise a tie would round on.
                right, bottom = overhangs.get(key, (0, 0))
                painted = (box.get_x(), box.get_y(), box.get_width() - right, box.get_height() - bottom)
                boxes[key] = [round(n, 3) for n in painted]
            else:
                x, y = widget.translate_coordinates(canvas, 0, 0)
                boxes[key] = [x, y, widget.get_allocated_width(), widget.get_allocated_height()]
        size = [content.get_allocated_width(), content.get_allocated_height()]
        origin = client_offset()
        Path(f"gallery-gtk{version}-client.json").write_text(
            json.dumps({"size": size, "origin": origin, "controls": boxes})
        )
        return False

    geometry_request = Path(f"gallery-gtk{version}-record")
    alignment_request = Path(f"gallery-gtk{version}-align")

    def align_requested_client():
        if not alignment_request.exists():
            return True
        if getattr(align_requested_client, "pending", False):
            return True
        align_requested_client.pending = True
        origin = json.loads(alignment_request.read_text())
        align_controls(origin)

        def finish_alignment():
            record_client()
            alignment_request.unlink()
            align_requested_client.pending = False
            return False

        GLib.timeout_add(150, finish_alignment)
        return True

    def record_requested_client():
        if geometry_request.exists():
            record_client()
            geometry_request.unlink()
        return True

    def select_text():
        if not Path(f"gallery-gtk{version}-select").exists():
            return True
        entry = widgets["entry/text"]
        entry.grab_focus()
        entry.select_region(0, -1)
        assert entry.get_selection_bounds() == (0, len("Sample"))
        if modern:
            # The click that establishes the Wayland selection clears GTK 4's
            # previous active flags. Restore the demo's independently pressed button.
            widgets["button/pressed"].set_state_flags(Gtk.StateFlags.ACTIVE, False)
        Path(f"gallery-gtk{version}-selected").touch()
        return False

    def report_hover():
        if widgets["button/rest"].get_state_flags() & Gtk.StateFlags.PRELIGHT:
            Path(f"gallery-gtk{version}-hovered").touch()
        return True

    GLib.timeout_add(300, record_client)
    if not views:
        GLib.timeout_add(50, report_hover)
    if os.environ.get("GALLERY_LOOK") in ("aero", "luna") or modern:
        GLib.timeout_add(50, record_requested_client)
    if scale != 1:
        GLib.timeout_add(50, align_requested_client)
    GLib.timeout_add(100, select_text)
    GLib.MainLoop().run()


def qt_gallery():
    from PySide6 import QtWidgets as W
    from PySide6.QtCore import QPoint, Qt, QTimer
    from PySide6.QtGui import QFont

    sys.path.insert(0, str(Path.home() / ".local/lib/chicago95"))
    import chicago95ui
    from classic_theme import CLASSIC_LOOKS

    look = os.environ.get("GALLERY_LOOK")
    classic = look in CLASSIC_LOOKS

    app = W.QApplication([])
    # A blinking caret would be in the picture only some of the time.
    app.setCursorFlashTime(0)
    chicago95ui.apply_style(app)
    # KWin composites an icon the client sends as if its straight alpha were premultiplied (Qt 6.11, KWin 6.8):
    # the caption icon comes from the program's desktop entry, as an installed program's does.
    entry = Path.home() / ".local/share/applications/org.chicago95.gallery.desktop"
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text(
        f"[Desktop Entry]\nType=Application\nName=Controls\nExec=true\nIcon={default_application_icon(look)}\n"
    )
    app.setDesktopFileName("org.chicago95.gallery")
    window = W.QWidget()
    window.setWindowTitle("Controls")
    root = window
    if views:
        box = W.QVBoxLayout(root)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(int(classic or look in ("luna", "aero")))
        menu = W.QMenuBar(root)
        menu.setNativeMenuBar(False)
        for title in ("&File", "&Edit", "&View", "&Help"):
            menu.addMenu(title).addAction("Item")
        if native and scale != 1:
            target_height = native["controls"]["menu-bar/rest"][3]
            _, height = fit_axis(0, menu.sizeHint().height(), 0, target_height, 0, scale, fixed_start=True)
            menu.setFixedHeight(height)
        box.addWidget(menu)
        window = W.QWidget(root)
        window.setFixedSize(*layout["client"])
        box.addWidget(window)
        root.adjustSize()
    else:
        window.resize(*layout["client"])
    font = stock_control_font(look, scale)
    if font and look == "aero":
        # Windows links Segoe UI into the stock font, where a field takes its password bullet from.
        stock = QFont([font[0], "Segoe UI"])
        stock.setPixelSize(11)
        window.setFont(chicago95ui.whole_pixel_font(stock))
    elif font:
        stock = chicago95ui.win9x_ui_font("1998", scale)
        if stock is not None:
            window.setFont(stock)
    marker = W.QWidget(window)
    marker.setGeometry(0, 0, 5, 5)
    marker.setStyleSheet("background-color: #ff00ff;")
    widgets = {}
    for key, rect in layout["controls"].items():
        x, y, width, height = control_rect(key, rect)
        kind, state = key.split("/")
        orientation = Qt.Vertical if state == "vertical" else Qt.Horizontal
        if kind == "menu-bar":
            widgets[key] = menu
            continue
        if kind in ("toolbar", "status-bar", "tree", "table"):
            widget = qt_views(
                W,
                window,
                kind,
                classic=classic,
                icon_size=round(16 / scale) if not classic else 16,
                # The Win32 gallery sets a 330-DIP first pane with SB_SETPARTS.
                sized_first_pane=classic or look in ("luna", "aero"),
            )
        elif kind == "button":
            widget = W.QPushButton("Button", window)
            widget.setDefault(state == "default")
            widget.setDown(state == "pressed")
            if state == "toggled":
                widget.setCheckable(True)
                widget.setChecked(True)
        elif kind == "entry":
            widget = W.QLineEdit("" if state == "empty" else "Sample", window)
            widget.setReadOnly(state == "read-only")
            if state == "password":
                widget.setEchoMode(W.QLineEdit.Password)
        elif kind == "checkbox":
            widget = W.QCheckBox("Option" if state == "labelled" else "", window)
            widget.setCheckState({"off": Qt.Unchecked, "mixed": Qt.PartiallyChecked}.get(state, Qt.Checked))
        elif kind == "radio":
            widget = W.QRadioButton(window)
            widget.setAutoExclusive(False)
            widget.setChecked(state != "off")
        elif kind == "label":
            widget = W.QLabel("Sample", window)
        elif kind == "combo":
            widget = W.QComboBox(window)
            widget.addItem("First")
            height = widget.sizeHint().height()
        elif kind == "spin":
            widget = W.QSpinBox(window)
            widget.setValue(42)
        elif kind == "progress":
            widget = W.QProgressBar(window)
            widget.setTextVisible(False)
            widget.setOrientation(orientation)
            widget.setValue({"empty": 0, "half": 50, "vertical": 50, "full": 100}[state])
        elif kind in ("slider", "scrollbar"):
            widget = (W.QSlider if kind == "slider" else W.QScrollBar)(orientation, window)
            if (classic or look in ("luna", "aero")) and kind == "slider" and state == "vertical":
                # The sampled Win32 trackbar's values increase downward.
                widget.setInvertedAppearance(True)
            widget.setRange(0, 100 if kind == "slider" else 80)
            widget.setPageStep(20)
            widget.setValue(25)
        elif kind == "group":
            widget = W.QGroupBox("Options", window)
        elif kind == "tabs":
            widget = W.QTabWidget(window)
            for title in ("General", "Details"):
                widget.addTab(W.QWidget(), title)
            widget.setCurrentIndex(int(state == "second"))
        elif kind == "list":
            widget = W.QListWidget(window)
            widget.addItem("Selected")
            widget.setCurrentRow(0)
        elif kind == "text-area":
            widget = W.QPlainTextEdit("Sample", window)
        elif kind == "separator":
            widget = W.QFrame(window)
            widget.setFrameShape(W.QFrame.HLine)
            widget.setFrameShadow(W.QFrame.Sunken)
        else:
            raise ValueError(key)
        widgets[key] = widget
        widget.setGeometry(x, y, width, height)
        widget.setEnabled(state != "disabled")
    window.setFocus()
    root.show()

    def hold_default_pulse(elapsed):
        """The moment of the default button's pulse each Windows 7 capture caught."""
        if look != "aero":
            return
        from chicago95aerobutton import DefaultPulse

        for pulse in window.findChildren(DefaultPulse):
            pulse.hold(elapsed)

    def hold_window_pulse(state):
        hold_default_pulse(878 if state == Qt.ApplicationActive else 1000)

    hold_window_pulse(app.applicationState())
    app.applicationStateChanged.connect(hold_window_pulse)

    if native and scale != 1:
        origin = window.mapTo(root, QPoint(0, 0))
        for key, widget in widgets.items():
            if key != "menu-bar/rest":
                widget.setGeometry(
                    *fit_control(
                        control_rect(key, layout["controls"][key]),
                        native["controls"][key],
                        (origin.x(), origin.y()),
                        scale,
                    )
                )

    def record_client():
        boxes = {}
        for key, widget in widgets.items():
            pos = window.mapFromGlobal(widget.mapToGlobal(QPoint(0, 0)))
            boxes[key] = [pos.x(), pos.y(), widget.width(), widget.height()]
        origin = window.mapTo(root, QPoint(0, 0))
        Path("gallery-qt-client.json").write_text(
            json.dumps(
                {
                    "size": [window.width(), window.height()],
                    "origin": [origin.x(), origin.y()],
                    "controls": boxes,
                }
            )
        )

    def select_text():
        if Path("gallery-qt-select").exists():
            entry = widgets["entry/text"]
            entry.setFocus()
            entry.selectAll()
            hold_default_pulse(624)
            assert entry.selectedText() == "Sample"
            Path("gallery-qt-selected").touch()
        else:
            QTimer.singleShot(100, select_text)

    QTimer.singleShot(100, select_text)

    def report_hover():
        if widgets["button/rest"].underMouse():
            Path("gallery-qt-hovered").touch()

    if not views:
        hover_watch = QTimer(root)
        hover_watch.timeout.connect(report_hover)
        hover_watch.start(50)

    QTimer.singleShot(300, record_client)
    app.exec()


if __name__ == "__main__":
    if sys.argv[1] == "qt":
        qt_gallery()
    else:
        gtk_gallery({"gtk3": 3, "gtk4": 4}[sys.argv[1]])
