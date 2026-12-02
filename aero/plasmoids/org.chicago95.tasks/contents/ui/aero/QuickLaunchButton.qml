import QtQuick
import ".."
import QtCore
import org.kde.ksvg as KSvg
import org.kde.kirigami as Kirigami

// A program pinned to the superbar: its icon alone at rest; under the pointer the running task's glass, lit in the
// icon's colour, and pressed while held.
Item {
    id: cell
    readonly property url folderArt: fileManager ? StandardPaths.locate(StandardPaths.GenericDataLocation, "icons/Windows-7-SVG/scalable/aero/file-manager.svg") : ""
    property bool fileManager
    property var icon
    property bool hovered
    property bool held

    readonly property int iconSize: 32

    HoverHandler {
        id: pointer
    }

    KSvg.FrameSvgItem {
        anchors.fill: parent
        anchors.leftMargin: 1 // a slot is the 62-pixel pitch; its button is 60 wide in the middle
        anchors.rightMargin: 1
        imagePath: "widgets/tasks"
        visible: cell.hovered || cell.held
        prefix: cell.held ? "pressed" : "hover"
    }
    Kirigami.ImageColors {
        id: iconColours
        source: cell.icon
    }
    HoverGlow {
        anchors.fill: parent
        anchors.leftMargin: 1
        anchors.rightMargin: 1
        visible: cell.hovered && !cell.held
        tint: iconColours.dominant
        pointerX: pointer.point.position.x - 1
    }
    PixelAlignedIcon {
        desiredX: (parent.width - width) / 2
        desiredY: (parent.height - height) / 2
        width: cell.iconSize
        height: cell.iconSize
        source: cell.icon
        visible: folder.status !== Image.Ready
    }
    Image {
        id: folder
        anchors.centerIn: parent
        width: cell.iconSize
        height: width
        source: cell.folderArt
        fillMode: Image.PreserveAspectFit
        mipmap: true
    }
}
