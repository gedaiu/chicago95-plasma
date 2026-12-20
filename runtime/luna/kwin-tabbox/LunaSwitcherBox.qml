/*
 * Alt+Tab in Windows XP: a face-coloured box, 1px black outside and a 2px white line inside, 32px icons in 48px
 * cells seven to a row, the chosen window's cell a flat Luna selection blue square, and its title in
 * black Tahoma under the icons. No XP Alt+Tab screenshot is bundled (none found in lossless form), so the
 * layout follows the classic box's measured geometry (tests/test_switcher.py) in Luna colours.
 */
import QtQuick
import org.kde.kirigami as Kirigami

Item {
    id: box

    property var model
    property int currentIndex: 0

    signal activated(int index)

    SwitcherStyle {
        id: metrics
    }

    readonly property int count: model ? (model.rowCount ? model.rowCount() : model.count) : 0
    readonly property int columns: Math.max(1, Math.min(count, metrics.perRow))
    readonly property int rows: Math.max(1, Math.ceil(count / columns))
    readonly property int rowWidth: columns * metrics.iconCell

    width: metrics.minimumWidth
    height: metrics.frame + metrics.topPad + rows * metrics.iconCell + metrics.captionGap + metrics.captionHeight + metrics.bottomPad + metrics.frame

    Rectangle {
        anchors.fill: parent
        color: metrics.outerBorder
    }
    Rectangle {
        anchors.fill: parent
        anchors.margins: metrics.outerBorderWidth
        color: metrics.innerBorder
    }
    Rectangle {
        anchors.fill: parent
        anchors.margins: metrics.frame
        color: metrics.face
    }

    GridView {
        id: grid
        x: box.rows === 1 ? Math.floor((box.width - box.rowWidth) / 2) : metrics.frame + metrics.sidePad
        y: metrics.frame + metrics.topPad
        width: box.rowWidth
        height: box.rows * metrics.iconCell
        cellWidth: metrics.iconCell
        cellHeight: metrics.iconCell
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
            width: metrics.iconCell
            height: metrics.iconCell

            Rectangle {
                anchors.fill: parent
                color: metrics.selection
                visible: cell.chosen
            }
            Kirigami.Icon {
                x: (metrics.iconCell - metrics.iconSize) / 2
                y: (metrics.iconCell - metrics.iconSize) / 2
                width: metrics.iconSize
                height: metrics.iconSize
                source: cell.model.icon
                roundToIconSize: false
            }
            MouseArea {
                anchors.fill: parent
                onClicked: box.activated(cell.index)
            }
        }
    }

    Text {
        x: metrics.frame + metrics.sidePad
        y: grid.y + grid.height + metrics.captionGap
        width: box.width - 2 * (metrics.frame + metrics.sidePad)
        height: metrics.captionHeight
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        text: grid.currentItem ? grid.currentItem.model.caption : ""
        font.family: metrics.captionFont
        font.pixelSize: metrics.captionSize
        color: metrics.captionColor
        elide: Text.ElideRight
    }
}
