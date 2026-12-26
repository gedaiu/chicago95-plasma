"""Toolkit equivalents of the native navigation and data-view controls."""

import math

from geometry import whole_pixels


def gtk_menu(Gtk, modern):
    if modern:
        from gi.repository import Gio

        model = Gio.Menu()
        for name in ("File", "Edit", "View", "Help"):
            menu = Gio.Menu()
            menu.append("Item", "win.item")
            model.append_submenu("_" + name, menu)
        return Gtk.PopoverMenuBar.new_from_model(model)
    bar = Gtk.MenuBar()
    for name in ("File", "Edit", "View", "Help"):
        item = Gtk.MenuItem.new_with_mnemonic("_" + name)
        menu = Gtk.Menu()
        menu.append(Gtk.MenuItem(label="Item"))
        item.set_submenu(menu)
        bar.append(item)
    return bar


def gtk_views(
    Gtk, kind, modern, *, classic=False, icon_size=16, device_scale=1, xp_origin=False, aero=False, luna=False
):
    if kind == "toolbar":
        toolbar = Gtk.Box() if modern else Gtk.Toolbar()
        if modern:
            toolbar.add_css_class("toolbar")
            toolbar.add_css_class("flat")
            toolbar.set_overflow(Gtk.Overflow.HIDDEN)
        else:
            toolbar.set_style(Gtk.ToolbarStyle.BOTH)
            toolbar.set_icon_size(Gtk.IconSize.SMALL_TOOLBAR)
        for text in ("Back", "Next", "Open"):
            if modern:
                button = Gtk.Button(label=text)
                button.add_css_class("flat")
                # A flat Win32 toolbar keeps the image lane even on a text-only action.
                contents = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
                icon = Gtk.Box()
                icon.set_size_request(-1, icon_size)
                contents.append(icon)
                contents.append(Gtk.Label(label=text))
                button.set_child(contents)
                button.add_css_class("text-below")
                toolbar.append(button)
            else:
                button = Gtk.ToolButton(label=text)
                # I_IMAGENONE reserves the toolbar's 16px image row without drawing an icon.
                icon = Gtk.Box()
                icon.set_size_request(icon_size, icon_size)
                button.set_icon_widget(icon)
                button.set_homogeneous(False)
                toolbar.insert(button, -1)
            button.set_sensitive(text != "Next")
        if not modern or aero:
            # Win32's CCS_NORESIZE keeps this toolbar shorter than its contents.
            viewport = Gtk.ScrolledWindow()
            viewport.set_policy(Gtk.PolicyType.EXTERNAL, Gtk.PolicyType.EXTERNAL)
            (viewport.set_child if modern else viewport.add)(toolbar)
            return viewport
        return toolbar
    if kind == "status-bar":
        # At 125% the 330-DIP pane is 413 device pixels and the next starts on 415: GTK gets whole logical
        # boxes that hold them.
        pane = math.floor(330 * device_scale + 0.5)
        pane_width = math.ceil(pane / device_scale - 1e-9)
        gap = round((pane + whole_pixels(2 * device_scale)) / device_scale - pane_width)
        container = Gtk.Box(spacing=gap if classic else 0)
        if not classic:
            if modern:
                container.add_css_class("statusbar")
            else:
                container.get_style_context().add_class("statusbar")
        for text in ("Ready", "1 item"):
            first_part = text == "Ready"
            label = Gtk.Statusbar()
            label.push(0, text)
            # The Win32 gallery sets a 330-DIP first pane with SB_SETPARTS.
            if modern:
                if not classic:
                    label.add_css_class("status-pane")
                if first_part:
                    label.set_size_request(pane_width, -1)
                label.set_hexpand(not first_part)
                container.append(label)
            else:
                pane = Gtk.Box()
                if not classic:
                    pane.get_style_context().add_class("status-pane")
                pane.pack_start(label, True, True, 0)
                if first_part:
                    pane.set_size_request(330, -1)
                container.pack_start(pane, not first_part, True, 0)
        return container
    if not modern:
        if kind == "tree":
            model = Gtk.TreeStore(str)
            parent = model.append(None, ["Folder"])
            model.append(parent, ["Document"])
            tree = Gtk.TreeView(model=model)
            tree.set_headers_visible(False)
            if classic or aero or luna:
                from gtk_tree import classic_gtk3_tree

                classic_gtk3_tree(tree, 0, **({"aero": True} if aero else {"xp_origin": xp_origin, "luna": luna}))
            else:
                tree.append_column(Gtk.TreeViewColumn("", Gtk.CellRendererText(), text=0))
            tree.expand_all()
            tree.get_selection().select_path(Gtk.TreePath.new_from_string("0:0"))
            return gtk_data_view(Gtk, tree) if classic or aero or luna else tree
        model = Gtk.ListStore(str, str)
        model.append(["Document", "File"])
        table = Gtk.TreeView(model=model)
        for index, label in enumerate(("Name", "Type")):
            renderer = Gtk.CellRendererText()
            if classic:
                # The report view uses tight text rows and leading insets for each column; XP Classic at 96 DPI
                # starts the first two pixels further in.
                renderer.set_padding((3 if xp_origin else 1) if index == 0 else 3, 0)
                renderer.set_alignment(0.0, 0.0)
            elif aero or luna:
                renderer.set_padding(4, 2 if aero else 0)
                renderer.set_alignment(0.0, 0.5 if aero else 0.0)
            column = Gtk.TreeViewColumn(label, renderer, text=index)
            column.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
            column.set_fixed_width(120)
            table.append_column(column)
        if classic or aero or luna:
            # The report's unused header area occupies the width after the last data column.
            filler = Gtk.TreeViewColumn("")
            filler.set_expand(True)
            table.append_column(filler)
            filler.get_button().get_style_context().add_class("filler")
            return gtk_data_view(Gtk, table)
        return table

    if kind == "tree":
        roots = Gtk.StringList.new(["Folder"])

        def children(item):
            return Gtk.StringList.new(["Document"]) if item.get_string() == "Folder" else None

        model = Gtk.TreeListModel.new(roots, False, True, children)
        selection = Gtk.SingleSelection(model=model)
        selection.set_selected(1)
        factory = Gtk.SignalListItemFactory()

        def setup(_, row):
            expander = Gtk.TreeExpander()
            expander.set_child(Gtk.Label(xalign=0))
            row.set_child(expander)

        def bind(_, row):
            expander = row.get_child()
            node = row.get_item()
            expander.set_list_row(node)
            expander.get_child().set_label(node.get_item().get_string())

        factory.connect("setup", setup)
        factory.connect("bind", bind)
        return Gtk.ListView(model=selection, factory=factory)

    selection = Gtk.NoSelection(model=Gtk.StringList.new(["Document"]))
    table = Gtk.ColumnView(model=selection)
    for title in ("Name", "Type"):
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", lambda _, row: row.set_child(Gtk.Label(xalign=0)))
        factory.connect(
            "bind",
            lambda _, row, column: row.get_child().set_label(
                row.get_item().get_string() if column == "Name" else "File"
            ),
            title,
        )
        column = Gtk.ColumnViewColumn(title=title, factory=factory)
        column.set_fixed_width(120)
        table.append_column(column)
    return table


def gtk_data_view(Gtk, view):
    frame = Gtk.ScrolledWindow()
    frame.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
    frame.set_shadow_type(Gtk.ShadowType.IN)
    frame.add(view)
    return frame


def qt_views(W, window, kind, *, classic=False, icon_size=16, sized_first_pane=False):
    if kind == "toolbar":
        bar = W.QToolBar(window)
        from PySide6.QtCore import QSize, Qt
        from PySide6.QtGui import QIcon, QPixmap

        # An I_IMAGENONE button still reserves the default 16px image row in this Win32 toolbar.
        bar.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        bar.setIconSize(QSize(icon_size, icon_size))
        image = QPixmap(bar.iconSize())
        image.fill(Qt.transparent)
        icon = QIcon(image)
        for text in ("Back", "Next", "Open"):
            action = bar.addAction(icon, text)
            action.setEnabled(text != "Next")
        return bar
    if kind == "status-bar":
        bar = W.QStatusBar(window)
        bar.setSizeGripEnabled(False)
        if not sized_first_pane:
            bar.addWidget(W.QLabel("Ready"), 1)
            bar.addPermanentWidget(W.QLabel("1 item"))
            return bar
        primary = W.QLabel("Ready")
        # QStatusBar draws two pixels beyond the child on each side of the pane.
        primary.setFixedWidth(326)
        bar.addWidget(primary)
        bar.addPermanentWidget(W.QLabel("1 item"), 1)
        return bar
    view = W.QTreeWidget(window)
    if kind == "tree":
        view.setHeaderHidden(True)
        parent = W.QTreeWidgetItem(view, ["Folder"])
        child = W.QTreeWidgetItem(parent, ["Document"])
        view.expandAll()
        view.setCurrentItem(child)
    else:
        view.setRootIsDecorated(False)
        view.setColumnCount(2)
        view.setHeaderLabels(["Name", "Type"])
        W.QTreeWidgetItem(view, ["Document", "File"])
        view.header().setStretchLastSection(False)
        for index in range(2):
            view.setColumnWidth(index, 120)
    return view
