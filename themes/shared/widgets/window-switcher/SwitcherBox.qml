import QtQuick
import org.kde.kirigami as Kirigami
import "classic" as Classic
import "aero" as Aero

// The switcher's box as the 1995 original's (tests/references/win95alttab.png, tests/test_switcher.py): a raised
// 2px frame around a 379px-wide face; 48px cells for the windows' 32px icons, seven to a row and a single row
// centred, the chosen one in a 1px navy frame; under them a 27px sunken field, 16px in from the sides, with the
// chosen window's title in bold. With a preview size, each cell holds a live preview of the window, 4:3, in a
// 1px sunken frame with the icon over its lower right corner, as many to a row as nine tenths of the screen take.
Item {
    id: box

    Classic.SwitcherStyle {
        id: classicStyle
    }
    Aero.SwitcherStyle {
        id: aeroStyle
    }
    readonly property QtObject metrics: aero ? aeroStyle : classicStyle

    property var model
    property int currentIndex: 0
    property int previewSize: 0
    property string look: "1995"
    property bool smoothText: false
    property color face: classicStyle.face
    property int widest: 1200   // the box never grows wider than this (the screen's nine tenths)

    signal activated(int index)

    readonly property int frame: metrics.frame
    readonly property int sidePad: metrics.sidePad
    readonly property int topPad: metrics.topPad
    readonly property int iconSize: metrics.iconSize
    readonly property int iconCell: metrics.iconCell
    readonly property int perRow: metrics.perRow
    readonly property int classicWidth: metrics.minimumWidth
    readonly property int captionGap: metrics.captionGap
    readonly property int captionHeight: metrics.captionHeight
    readonly property int captionInset: classicStyle.captionInset
    readonly property int bottomPad: metrics.bottomPad
    readonly property int previewHeight: Math.round(previewSize * 3 / 4)
    readonly property bool previews: previewSize > 0
    readonly property int cellWidth: previews ? previewSize + 2 * metrics.previewInset : iconCell
    readonly property int cellHeight: previews ? previewHeight + 2 * metrics.previewInset : iconCell
    readonly property int count: model ? (model.rowCount ? model.rowCount() : model.count) : 0
    readonly property int columns: Math.max(1, Math.min(count, previews ? Math.floor((widest - 2 * (frame + sidePad)) / cellWidth) : perRow))
    readonly property int rows: Math.max(1, Math.ceil(count / columns))
    readonly property int rowWidth: columns * cellWidth

    // The bevel as the look draws it: 1995 and 1998 light a shade above the face with a black dark line,
    // 2000 the face itself with #404040 (lib/chicago95ui.py bevel_colors).
    readonly property color light: look === "2000" ? face : Qt.lighter(face, 1.16)
    readonly property color shadow: metrics.shadow
    readonly property color dark: look === "2000" ? classicStyle.dark2000 : classicStyle.outerBorder
    readonly property color navy: classicStyle.selection

    readonly property bool aero: look === "aero"
    readonly property bool luna: look === "luna"

    width: luna && lunaLoader.item ? lunaLoader.item.width : previews ? 2 * (frame + sidePad) + rowWidth : aero ? rowWidth + 2 * sidePad : classicWidth
    height: luna && lunaLoader.item ? lunaLoader.item.height : aero ? grid.y + grid.height + bottomPad : frame + topPad + rows * cellHeight + captionGap + captionHeight + bottomPad + frame

    Loader {
        id: lunaLoader
        active: box.luna
        source: "luna/LunaSwitcherBox.qml"
        onLoaded: {
            item.model = Qt.binding(() => box.model);
            item.currentIndex = Qt.binding(() => box.currentIndex);
        }
    }
    Connections {
        target: lunaLoader.item
        function onActivated(index) {
            box.activated(index);
        }
    }

    Item {
        anchors.fill: parent
        visible: !box.luna

        Rectangle {
            anchors.fill: parent
            visible: box.aero
            radius: aeroStyle.cornerRadius
            border.width: aeroStyle.outerBorderWidth
            border.color: aeroStyle.outerBorder
            gradient: Gradient {
                GradientStop {
                    position: 0
                    color: aeroStyle.face
                }
                GradientStop {
                    position: 0.48
                    color: aeroStyle.gradientMiddle
                }
                GradientStop {
                    position: 1
                    color: aeroStyle.gradientBottom
                }
            }
            Rectangle {
                anchors.fill: parent
                anchors.margins: aeroStyle.outerBorderWidth
                radius: aeroStyle.cornerRadius - aeroStyle.outerBorderWidth
                color: "transparent"
                border.width: aeroStyle.outerBorderWidth
                border.color: aeroStyle.glassHighlight
            }
        }
        Item {
            anchors.fill: parent
            visible: !box.aero
            Rectangle {
                anchors.fill: parent
                color: box.face
            }
            // Raised frame: light and white along the top and left, dark and shadow along the bottom and right.
            Rectangle {
                x: 0
                y: 0
                width: parent.width - 1
                height: 1
                color: box.light
            }
            Rectangle {
                x: 0
                y: 0
                width: 1
                height: parent.height - 1
                color: box.light
            }
            Rectangle {
                x: 1
                y: 1
                width: parent.width - 3
                height: 1
                color: metrics.innerBorder
            }
            Rectangle {
                x: 1
                y: 1
                width: 1
                height: parent.height - 3
                color: metrics.innerBorder
            }
            Rectangle {
                x: 0
                y: parent.height - 1
                width: parent.width
                height: 1
                color: box.dark
            }
            Rectangle {
                x: parent.width - 1
                y: 0
                width: 1
                height: parent.height
                color: box.dark
            }
            Rectangle {
                x: 1
                y: parent.height - 2
                width: parent.width - 2
                height: 1
                color: box.shadow
            }
            Rectangle {
                x: parent.width - 2
                y: 1
                width: 1
                height: parent.height - 2
                color: box.shadow
            }
        }

        GridView {
            id: grid
            // A single row sits centred; rows that wrap start at the left pad, as the originals' did.
            x: box.rows === 1 ? Math.floor((box.width - box.rowWidth) / 2) : box.frame + box.sidePad
            y: box.aero ? box.captionHeight + box.topPad : box.frame + box.topPad
            width: box.rowWidth
            height: box.rows * box.cellHeight
            cellWidth: box.cellWidth
            cellHeight: box.cellHeight
            interactive: false
            model: box.model
            currentIndex: box.currentIndex
            highlightMoveDuration: 0
            highlightFollowsCurrentItem: false
            delegate: Item {
                id: cell
                required property int index
                required property var model
                readonly property bool chosen: index === grid.currentIndex
                width: box.cellWidth
                height: box.cellHeight

                // The chosen window's 1px navy frame on the cell's edge.
                Rectangle {
                    anchors.fill: parent
                    color: box.aero ? aeroStyle.selection : "transparent"
                    border.width: metrics.outerBorderWidth
                    border.color: box.aero ? aeroStyle.selectionBorder : box.navy
                    radius: box.aero ? aeroStyle.selectionRadius : 0
                    visible: cell.chosen
                }
                Kirigami.Icon {
                    visible: !box.previews
                    x: (box.iconCell - box.iconSize) / 2
                    y: (box.iconCell - box.iconSize) / 2
                    width: box.iconSize
                    height: box.iconSize
                    source: cell.model.icon
                    roundToIconSize: false
                }
                Item {
                    visible: box.previews
                    x: metrics.previewInset
                    y: metrics.previewInset
                    width: box.previewSize
                    height: box.previewHeight
                    // Sunken 1px frame: shadow above and left, white below and right.
                    Rectangle {
                        x: 0
                        y: 0
                        width: parent.width
                        height: 1
                        color: box.shadow
                    }
                    Rectangle {
                        x: 0
                        y: 0
                        width: 1
                        height: parent.height
                        color: box.shadow
                    }
                    Rectangle {
                        x: 0
                        y: parent.height - 1
                        width: parent.width
                        height: 1
                        color: metrics.innerBorder
                    }
                    Rectangle {
                        x: parent.width - 1
                        y: 0
                        width: 1
                        height: parent.height
                        color: metrics.innerBorder
                    }
                    Loader {
                        active: box.previews
                        source: "WindowThumbnail.qml"
                        onLoaded: item.wId = Qt.binding(() => cell.model.windowId)
                        anchors.fill: parent
                        anchors.margins: 1
                    }
                    Kirigami.Icon {
                        x: parent.width - 16 - 3
                        y: parent.height - 16 - 3
                        width: 16
                        height: 16
                        source: cell.model.icon
                        roundToIconSize: false
                    }
                }
                MouseArea {
                    anchors.fill: parent
                    onClicked: box.activated(cell.index)
                }
            }
        }

        Text {
            visible: box.aero
            anchors.top: parent.top
            anchors.topMargin: 8
            anchors.horizontalCenter: parent.horizontalCenter
            width: parent.width - 24
            horizontalAlignment: Text.AlignHCenter
            text: grid.currentItem ? grid.currentItem.model.caption : ""
            font.family: aeroStyle.captionFont
            font.pixelSize: aeroStyle.captionSize
            color: aeroStyle.captionColor
            style: Text.Raised
            styleColor: aeroStyle.captionShadow
            elide: Text.ElideRight
        }

        // The chosen window's title, bold, in a sunken field on the face under the grid.
        Item {
            id: caption
            visible: !box.aero
            x: box.captionInset
            y: grid.y + grid.height + box.captionGap
            width: box.width - 2 * box.captionInset
            height: box.captionHeight
            Rectangle {
                x: 0
                y: 0
                width: parent.width
                height: 1
                color: box.shadow
            }
            Rectangle {
                x: 0
                y: 0
                width: 1
                height: parent.height
                color: box.shadow
            }
            Rectangle {
                x: 1
                y: 1
                width: parent.width - 2
                height: 1
                color: box.dark
            }
            Rectangle {
                x: 1
                y: 1
                width: 1
                height: parent.height - 2
                color: box.dark
            }
            Rectangle {
                x: 0
                y: parent.height - 1
                width: parent.width
                height: 1
                color: metrics.innerBorder
            }
            Rectangle {
                x: parent.width - 1
                y: 0
                width: 1
                height: parent.height
                color: metrics.innerBorder
            }
            Rectangle {
                x: 1
                y: parent.height - 2
                width: parent.width - 2
                height: 1
                color: box.light
            }
            Rectangle {
                x: parent.width - 2
                y: 1
                width: 1
                height: parent.height - 2
                color: box.light
            }
            Text {
                x: 4
                y: 9
                width: parent.width - 8
                text: grid.currentItem ? grid.currentItem.model.caption : ""
                font.family: classicStyle.captionFont
                font.pixelSize: classicStyle.captionSize
                font.bold: true
                color: classicStyle.captionColor
                elide: Text.ElideRight
                renderType: Text.NativeRendering
                antialiasing: box.smoothText
            }
        }
    }
}
