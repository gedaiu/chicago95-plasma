"""Toolkit equivalents of the native navigation and data-view controls."""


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


def gtk_views(Gtk, kind, modern, *, win95=False):
    if kind == "toolbar":
        toolbar = Gtk.Box() if modern else Gtk.Toolbar()
        if modern:
            toolbar.add_css_class("toolbar")
        else:
            toolbar.set_style(Gtk.ToolbarStyle.TEXT)
        for text in ("Back", "Next", "Open"):
            if modern:
                button = Gtk.Button(label=text)
                button.add_css_class("flat")
                toolbar.append(button)
            else:
                button = Gtk.ToolButton(label=text)
                toolbar.insert(button, -1)
            button.set_sensitive(text != "Next")
        return toolbar
    if kind == "status-bar":
        if not win95:
            container = Gtk.Box()
            for text in ("Ready", "1 item"):
                primary = text == "Ready"
                if modern:
                    label = Gtk.Label(label=text, xalign=0)
                    label.add_css_class("statusbar")
                    container.append(label)
                else:
                    label = Gtk.Statusbar()
                    label.push(0, text)
                    container.pack_start(label, primary, True, 0)
                label.set_hexpand(primary)
            return container
        container = Gtk.Box(spacing=2)
        for text in ("Ready", "1 item"):
            first_part = text == "Ready"
            label = Gtk.Statusbar()
            label.push(0, text)
            if modern:
                if first_part:
                    label.set_size_request(330, -1)
                label.set_hexpand(not first_part)
                container.append(label)
            else:
                pane = Gtk.Box()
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
            tree.append_column(Gtk.TreeViewColumn("", Gtk.CellRendererText(), text=0))
            tree.expand_all()
            tree.get_selection().select_path(Gtk.TreePath.new_from_string("0:0"))
            return tree
        model = Gtk.ListStore(str, str)
        model.append(["Document", "File"])
        table = Gtk.TreeView(model=model)
        for index, label in enumerate(("Name", "Type")):
            column = Gtk.TreeViewColumn(label, Gtk.CellRendererText(), text=index)
            column.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
            column.set_fixed_width(120)
            table.append_column(column)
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


def qt_views(W, window, kind, *, win95=False):
    if kind == "toolbar":
        bar = W.QToolBar(window)
        for text in ("Back", "Next", "Open"):
            bar.addAction(text).setEnabled(text != "Next")
        return bar
    if kind == "status-bar":
        bar = W.QStatusBar(window)
        bar.setSizeGripEnabled(False)
        if not win95:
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
