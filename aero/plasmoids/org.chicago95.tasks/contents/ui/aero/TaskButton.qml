import QtQuick
import ".."
import QtCore
import org.kde.ksvg as KSvg
import org.kde.kirigami as Kirigami

// A Windows 7 superbar button: the program's icon on TaskBand2's glass, lighter while its window has the focus,
// lit in the icon's colour under the pointer. A program's combined windows stack at its right: one card for two windows,
// two for three or more (widgets/taskgroup), the face 8 pixels narrower for them.
Item {
    id: task
    property string text
    readonly property url folderArt: fileManager ? StandardPaths.locate(StandardPaths.GenericDataLocation, "icons/Windows-7-SVG/scalable/aero/file-manager.svg") : ""
    property bool fileManager
    property var icon
    property bool hovered: pointer.hovered
    property bool pressed // the window is the active one
    property int windows: 1 // the windows combined into this button

    readonly property int stackWidth: windows > 1 ? 8 : 0
    property string bevel: "1995"
    property string look: "1995"

    readonly property int iconSize: 32

    HoverHandler {
        id: pointer
    }

    KSvg.FrameSvgItem {
        anchors.fill: parent
        anchors.rightMargin: task.stackWidth
        imagePath: "widgets/tasks"
        prefix: (task.pressed ? "focus" : "") + (task.pressed && task.hovered ? "-" : "") + (task.hovered ? "hover" : "") || "normal"
    }
    KSvg.FrameSvgItem {
        visible: task.windows > 1
        x: parent.width - task.stackWidth
        width: task.stackWidth
        height: parent.height
        imagePath: "widgets/taskgroup"
        prefix: (task.pressed ? "group-selected-" : "group-") + (task.windows > 2 ? "3" : "2")
    }
    Kirigami.ImageColors {
        id: iconColours
        source: task.icon
    }
    HoverGlow {
        anchors.fill: parent
        visible: task.hovered
        tint: iconColours.dominant
        pointerX: pointer.point.position.x
    }
    PixelAlignedIcon {
        desiredX: (parent.width - width) / 2
        desiredY: (parent.height - height) / 2
        width: task.iconSize
        height: task.iconSize
        source: task.icon
        visible: folder.status !== Image.Ready
    }
    Image {
        id: folder
        anchors.centerIn: parent
        width: task.iconSize
        height: width
        source: task.folderArt
        fillMode: Image.PreserveAspectFit
        mipmap: true
    }
}
