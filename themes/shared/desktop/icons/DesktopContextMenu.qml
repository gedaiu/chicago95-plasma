pragma ComponentBehavior: Bound

import QtQuick
import "classicFonts.js" as ClassicFonts
import QtQuick.Controls as Controls
import QtQuick.Shapes

import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as Plasma5Support

Controls.Menu {
    id: desktopMenu

    required property var folder
    required property var desktopConfiguration
    property string look
    property string builtLook
    readonly property bool win95: look === "1995"
    readonly property bool win9x: win95 || look === "1998"
    // On Wayland, Screen rounds fractional scales up. The window has the scale used to draw the menu.
    readonly property real windowScale: parent?.Window.window?.devicePixelRatio ?? Screen.devicePixelRatio
    readonly property string nativeFont: desktopConfiguration.chicago95NativeDesktopFont ? ClassicFonts.nativeFamily(look, windowScale, Qt.fontFamilies()) : ""
    readonly property string menuStrike: desktopConfiguration.chicago95NativeDesktopFont ? ClassicFonts.menuStrikeFamily(look, windowScale, Qt.fontFamilies()) : ""
    // Bitmap strikes are drawn unsmoothed on the device grid, with the classic embossed disabled text.
    readonly property bool bitmapText: win9x || classic96 || menuStrike !== ""
    font.family: aero ? "Segoe UI" : menuStrike || nativeFont || (nt || luna ? "Tahoma" : "MS W98 UI")
    readonly property bool aero: look === "aero"
    readonly property bool aero96: aero && windowScale === 1
    readonly property bool luna: look === "luna"
    readonly property bool nt: look === "2000" || look === "2001"
    readonly property bool etched: win9x || nt
    readonly property bool classic96: (etched || luna) && windowScale === 1
    // XP and 7 cast a soft shadow four pixels past the right and bottom edges of their menus.
    readonly property bool castsShadow: look === "2001" || luna || aero
    // The profiles count the guests' 120 DPI pixels. Aero's and the classic menus' 96 DPI layouts count their own.
    readonly property real unit: aero || classic96 ? 1 : 0.8
    readonly property real highlightHeight: aero ? 22 : classic96 ? 17 : (nt || luna ? 21 : 20) * unit
    readonly property color face: aero ? "#f0f0f0" : luna ? "#ffffff" : nt ? "#d4d0c8" : "#c0c0c0"
    readonly property color dark: aero ? "#979797" : luna ? "#aca899" : nt ? "#404040" : "#000000"
    readonly property var profiles: ({
            "1995": {
                width: 138,
                width96: 118,
                rows: ["arrange", "line-up", "", "paste", "paste-shortcut", "", "new", "", "properties"],
                heights: [20, 20, 11, 20, 20, 11, 20, 11, 22]
            },
            "1998": {
                width: 143,
                width96: 121,
                rows: ["active", "", "arrange", "line-up", "", "refresh", "", "paste", "paste-shortcut", "", "new", "", "properties"],
                heights: [20, 11, 20, 20, 11, 20, 11, 20, 20, 11, 20, 11, 22]
            },
            "2000": {
                width: 146,
                width96: 116,
                rows: ["active", "", "arrange", "line-up", "refresh", "", "paste", "paste-shortcut", "", "new", "", "properties"],
                heights: [21, 11, 21, 21, 21, 11, 21, 21, 11, 21, 11, 21]
            },
            "2001": {
                width: 159,
                width96: 127,
                rows: ["arrange-by", "refresh", "", "paste", "paste-shortcut", "", "new", "", "properties"],
                heights: [21, 21, 11, 21, 21, 11, 21, 11, 21]
            },
            "luna": {
                width: 159,
                width96: 127,
                rows: ["arrange-by", "refresh", "", "paste", "paste-shortcut", "", "new", "", "properties"],
                heights: [21, 21, 12, 21, 21, 12, 21, 12, 21]
            },
            "aero": {
                width: 167,
                rows: ["view", "sort", "refresh", "", "paste", "paste-shortcut", "", "new", "", "resolution", "gadgets", "personalize"],
                heights: [22, 22, 22, 8, 22, 22, 8, 22, 8, 22, 22, 22]
            }
        })
    readonly property var labels: ({
            "arrange": qsTr("Arrange Icons"),
            "arrange-by": qsTr("Arrange Icons By"),
            "view": qsTr("View"),
            "sort": qsTr("Sort by"),
            "line-up": qsTr("Line Up Icons"),
            "refresh": qsTr("Refresh"),
            "paste": qsTr("Paste"),
            "paste-shortcut": aero ? qsTr("Paste shortcut") : qsTr("Paste Shortcut"),
            "active": qsTr("Active Desktop"),
            "new": qsTr("New"),
            "properties": qsTr("Properties"),
            "resolution": qsTr("Screen resolution"),
            "gadgets": qsTr("Gadgets"),
            "personalize": qsTr("Personalize")
        })
    readonly property var win9xLabels: ({
            "arrange": qsTr("Arrange &Icons"),
            "line-up": win95 ? qsTr("Lin&e up Icons") : qsTr("Line &Up Icons"),
            "active": qsTr("&Active Desktop"),
            "refresh": qsTr("Re&fresh"),
            "paste": qsTr("&Paste"),
            "paste-shortcut": qsTr("Paste &Shortcut"),
            "new": win95 ? qsTr("Ne&w") : qsTr("&New"),
            "properties": qsTr("P&roperties")
        })
    readonly property var submenus: ({
            "arrange": sorting,
            "arrange-by": sorting,
            "sort": sorting,
            "view": [[qsTr("Small icons"), () => desktopConfiguration.iconSize = 1], [qsTr("Medium icons"), () => desktopConfiguration.iconSize = 2], [qsTr("Large icons"), () => desktopConfiguration.iconSize = 3]],
            "active": [[qsTr("Desktop and Wallpaper"), () => launch("kcmshell6 kcm_wallpaper")]],
            "new": [[qsTr("Folder"), () => folder.createFolder()]]
        })
    readonly property var sorting: [[qsTr("Name"), () => desktopConfiguration.sortMode = 0], [qsTr("Size"), () => desktopConfiguration.sortMode = 1], [qsTr("Item type"), () => desktopConfiguration.sortMode = 6], [qsTr("Date modified"), () => desktopConfiguration.sortMode = 2],]
    readonly property var icons: ({
            "resolution": "preferences-desktop-display",
            "gadgets": "preferences-desktop-widgets",
            "personalize": "preferences-desktop-theme"
        })
    readonly property var profile: profiles[look] ?? profiles["1995"]
    readonly property var rowHeights: classic96 ? profile.rows.map(action => action ? 17 : 9) : profile.heights

    popupType: Controls.Popup.Item
    width: classic96 ? profile.width96 : profile.width * unit
    height: topPadding + bottomPadding + rowHeights.reduce((height, row) => height + row, 0) * unit
    padding: (win9x && !classic96 ? 2 : 3) * unit
    leftPadding: padding
    rightPadding: padding
    topPadding: padding
    bottomPadding: padding
    overlap: unit

    function launch(command) {
        runner.connectSource("systemd-run --user --quiet --collect " + command);
    }

    function run(action) {
        switch (action) {
        case "line-up":
            desktopConfiguration.sortMode = 0;
            break;
        case "refresh":
            folder.refresh();
            break;
        case "paste":
            folder.paste();
            break;
        case "properties":
        case "resolution":
            launch("chicago95-control-panel --page display");
            break;
        case "personalize":
            launch("chicago95-control-panel --page themes");
            break;
        case "gadgets":
            launch("gdbus call --session --dest org.kde.plasmashell --object-path /PlasmaShell " + "--method org.kde.PlasmaShell.toggleWidgetExplorer");
            break;
        }
    }

    function showAt(point) {
        if (builtLook !== look) {
            while (count > 0) {
                const item = itemAt(count - 1);
                if (item.subMenu)
                    removeMenu(item.subMenu);
                else
                    removeItem(item);
            }
            builtLook = look;
            for (let i = 0; i < profile.rows.length; ++i) {
                const action = profile.rows[i];
                const rowHeight = rowHeights[i] * unit;
                if (!action) {
                    addItem(separator.createObject(contentItem, {
                        height: rowHeight
                    }));
                    continue;
                }
                if (submenus[action]) {
                    const child = cascade.createObject(desktopMenu, {
                        title: labels[action],
                        flyout: submenus[action]
                    });
                    insertMenu(count, child);
                    const delegate = itemAt(count - 1);
                    delegate.height = rowHeight;
                    delegate.command = action;
                } else {
                    addItem(row.createObject(contentItem, {
                        command: action,
                        height: rowHeight
                    }));
                }
            }
        }
        folder.updateActions();
        // Screen.devicePixelRatio is 2 under 125% scaling; only the window knows its device pixel.
        x = Math.round(point.x * windowScale) / windowScale;
        // Windows 2000 and classic XP open their menus a row below the pointer, Luna right at it.
        y = Math.round(point.y * windowScale) / windowScale + (classic96 && nt ? 1 : 0);
        open();
    }

    delegate: row

    contentItem: ListView {
        model: desktopMenu.contentModel
        implicitHeight: contentHeight
        interactive: false
        clip: true
        currentIndex: desktopMenu.currentIndex
    }

    background: Rectangle {
        color: desktopMenu.face
        border.width: desktopMenu.unit
        border.color: desktopMenu.dark
        Rectangle {
            visible: desktopMenu.etched
            width: parent.width - desktopMenu.unit
            height: parent.height - desktopMenu.unit
            color: desktopMenu.win9x ? "#dfdfdf" : desktopMenu.face
            Rectangle {
                x: desktopMenu.unit
                y: desktopMenu.unit
                width: parent.width - x
                height: parent.height - y
                color: "#808080"
                Rectangle {
                    width: parent.width - desktopMenu.unit
                    height: parent.height - desktopMenu.unit
                    color: desktopMenu.face
                }
            }
        }
        Rectangle {
            visible: desktopMenu.aero
            anchors.fill: parent
            anchors.margins: 1
            color: "transparent"
            border.width: 2
            border.color: "#f5f5f5"
        }
        Image {
            visible: desktopMenu.aero
            x: desktopMenu.padding
            y: desktopMenu.padding
            height: parent.height - 2 * y
            source: "aero-menu-gutter.svg"
            fillMode: Image.TileVertically
        }
        Rectangle {
            visible: !desktopMenu.aero && !desktopMenu.luna
            x: desktopMenu.unit
            y: desktopMenu.unit
            width: parent.width - (desktopMenu.etched ? 3 : 2) * desktopMenu.unit
            height: desktopMenu.unit
            color: "white"
        }
        Rectangle {
            visible: !desktopMenu.aero && !desktopMenu.luna
            x: desktopMenu.unit
            y: desktopMenu.unit
            width: desktopMenu.unit
            height: parent.height - (desktopMenu.etched ? 3 : 2) * desktopMenu.unit
            color: "white"
        }
        MenuShadow {
            visible: desktopMenu.castsShadow
            unit: desktopMenu.unit
            trueColour: desktopMenu.aero
            fifthPixel: desktopMenu.classic96
        }
    }

    Component {
        id: row
        Controls.MenuItem {
            id: item
            property string command
            text: (desktopMenu.win9x ? desktopMenu.win9xLabels : desktopMenu.labels)[command] ?? ""
            enabled: command !== "paste-shortcut" && (command !== "paste" || (desktopMenu.folder.action("paste")?.enabled ?? false))
            onTriggered: if (!subMenu)
                desktopMenu.run(command)
            background: Item {
                visible: item.highlighted
                Rectangle {
                    visible: !desktopMenu.aero
                    width: item.width
                    height: desktopMenu.highlightHeight
                    y: Math.round((item.y + (item.height - height) / 2) * Screen.devicePixelRatio) / Screen.devicePixelRatio - item.y
                    color: desktopMenu.nt ? "#0a246a" : desktopMenu.luna ? "#316ac5" : "#000080"
                }
                BorderImage {
                    visible: desktopMenu.aero
                    width: item.width
                    source: "aero-menu-selection.svg"
                    border.left: 4
                    border.right: 4
                }
            }
            contentItem: Item {
                Kirigami.Icon {
                    visible: desktopMenu.aero && !!desktopMenu.icons[item.command]
                    readonly property string themedIcon: desktopMenu.icons[item.command] ?? ""
                    readonly property bool gadgets: desktopMenu.aero96 && item.command === "gadgets"
                    source: gadgets ? "desktop-gadgets" : themedIcon
                    Binding on fallback {
                        when: gadgets
                        value: themedIcon
                    }
                    x: desktopMenu.aero96 ? 3 - item.leftPadding : 3
                    width: 16
                    height: 16
                    anchors.verticalCenter: parent.verticalCenter
                }
                Text {
                    visible: !desktopMenu.bitmapText
                    x: (desktopMenu.aero96 ? 35 : desktopMenu.aero ? 34 : 24) * desktopMenu.unit - desktopMenu.padding - item.leftPadding
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.verticalCenterOffset: desktopMenu.aero ? -1 : 0
                    text: item.text
                    color: !item.enabled ? desktopMenu.aero96 ? "#6d6d6d" : "#808080" : item.highlighted && !desktopMenu.aero ? "#ffffff" : "#000000"
                    font.family: desktopMenu.font.family
                    font.pixelSize: desktopMenu.aero ? 12 : 11
                }
                Repeater {
                    model: desktopMenu.bitmapText ? 2 : 0
                    Text {
                        id: caption
                        required property int index
                        readonly property bool shadow: index === 0
                        readonly property int mnemonic: item.text.indexOf("&")
                        visible: !shadow || (!item.enabled && desktopMenu.etched)
                        x: ((desktopMenu.classic96 && !desktopMenu.win9x ? 20 : 24) + (shadow ? 1 : 0)) * desktopMenu.unit - desktopMenu.padding - item.leftPadding
                        y: ((desktopMenu.win9x && !desktopMenu.classic96 ? 2 : 1) + (shadow ? 1 : 0)) * desktopMenu.unit - item.topPadding
                        text: item.text.replace("&", "")
                        textFormat: Text.PlainText
                        // Match the subpixel origin used by the other native 120 DPI Plasma labels.
                        leftPadding: desktopMenu.bitmapText && desktopMenu.windowScale === 1.25 ? 0.125 : 0
                        font.family: desktopMenu.font.family
                        font.pixelSize: 11
                        font.kerning: !desktopMenu.classic96
                        font.hintingPreference: desktopMenu.classic96 && !desktopMenu.win9x ? Font.PreferFullHinting : Font.PreferNoHinting
                        renderType: Text.NativeRendering
                        antialiasing: false
                        color: shadow || item.highlighted && item.enabled ? "white" : item.enabled ? "black" : desktopMenu.luna ? "#aca899" : "#808080"
                        TextMetrics {
                            id: prefix
                            font: caption.font
                            text: caption.text.slice(0, caption.mnemonic)
                        }
                        TextMetrics {
                            id: letter
                            font: caption.font
                            text: caption.text.charAt(caption.mnemonic)
                        }
                        Rectangle {
                            readonly property real scale: desktopMenu.windowScale
                            visible: caption.mnemonic >= 0
                            x: Math.round(prefix.advanceWidth * scale) / scale
                            y: (Math.round(caption.baselineOffset * scale) + 1) / scale
                            width: Math.round(letter.advanceWidth * scale) / scale
                            height: 1 / scale
                            color: caption.color
                        }
                    }
                }
            }
            arrow: Shape {
                visible: !!item.subMenu
                x: desktopMenu.availableWidth + desktopMenu.padding - (desktopMenu.aero ? 16 : desktopMenu.classic96 ? 13 : 14) * desktopMenu.unit
                y: (desktopMenu.classic96 ? 4 : desktopMenu.win9x ? 6 : desktopMenu.aero ? 7 : 5) * desktopMenu.unit
                width: 4 * desktopMenu.unit
                height: 7 * desktopMenu.unit
                Repeater {
                    model: desktopMenu.classic96 ? 4 : 0
                    Rectangle {
                        required property int index
                        x: index
                        y: index
                        width: 1
                        height: 7 - 2 * index
                        color: item.highlighted ? "white" : "black"
                    }
                }
                ShapePath {
                    strokeWidth: -1
                    fillColor: desktopMenu.classic96 ? "transparent" : desktopMenu.aero ? "#282828" : item.highlighted ? "white" : "black"
                    startX: 0
                    startY: -0.5 * desktopMenu.unit
                    PathLine {
                        x: 4 * desktopMenu.unit
                        y: 3.5 * desktopMenu.unit
                    }
                    PathLine {
                        x: 0
                        y: 7.5 * desktopMenu.unit
                    }
                }
            }
        }
    }

    Component {
        id: separator
        Controls.MenuSeparator {
            contentItem: Item {}
            Rectangle {
                x: (desktopMenu.aero ? 31 : desktopMenu.win95 ? 3 : 4) * desktopMenu.unit - desktopMenu.padding
                y: (desktopMenu.classic96 ? 3 : desktopMenu.aero || desktopMenu.nt ? 4 : 5) * desktopMenu.unit
                width: desktopMenu.availableWidth - x - (desktopMenu.aero ? 0 : x)
                height: desktopMenu.unit
                color: desktopMenu.aero ? "#e0e0e0" : desktopMenu.luna ? "#aca899" : "#808080"
                Rectangle {
                    visible: desktopMenu.etched || desktopMenu.aero
                    y: parent.height
                    width: parent.width
                    height: parent.height
                    color: "white"
                }
            }
        }
    }

    Component {
        id: cascade
        Controls.Menu {
            id: child
            font.family: desktopMenu.font.family
            property var flyout
            Instantiator {
                model: child.flyout
                delegate: Controls.MenuItem {
                    required property var modelData
                    text: modelData[0]
                    onTriggered: modelData[1]()
                }
                onObjectAdded: (index, object) => child.insertItem(index, object)
                onObjectRemoved: (index, object) => child.removeItem(object)
            }
        }
    }

    Plasma5Support.DataSource {
        id: runner
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => disconnectSource(source)
    }
}
