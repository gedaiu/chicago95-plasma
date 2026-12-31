import QtQuick
import ".."
import org.kde.ksvg as KSvg
import org.kde.kirigami as Kirigami

Item {
    id: task
    property alias text: label.text
    property var icon
    property bool hovered: pointer.hovered
    property bool pressed
    property string bevel: "1995"
    property color textColor: "#ffffff"
    property bool smoothText: false

    readonly property real pixelScale: Window.window?.devicePixelRatio ?? Screen.devicePixelRatio
    // XP at 120 DPI keeps the 16px icon and grows the button to 29 of the taskbar's 34 device rows.
    readonly property bool grid120: pixelScale === 1.25
    readonly property real pixel: 1 / pixelScale
    readonly property real buttonHeight: grid120 ? 29 * pixel : 25
    readonly property real labelLeft: grid120 ? 34 * pixel : 31
    readonly property real buttonTop: grid120 ? 3 * pixel : 3
    readonly property real iconLeft: grid120 ? 11 * pixel : 11
    readonly property real iconTop: grid120 ? 5 * pixel : 5

    // At 100% XP's own button, as high as the taskbar.
    readonly property bool nativePictures: pixelScale === 1
    readonly property string pictureState: (pressed ? "active" : "") + (pressed && hovered ? "-" : "")
        + (hovered ? "hover" : "") || "normal"

    HoverHandler {
        id: pointer
    }

    BorderImage {
        visible: task.nativePictures
        width: task.width
        height: 30
        border.left: 17
        border.right: 5
        smooth: false
        source: "originals/windows-xp-task-button-" + task.pictureState + ".png"
    }
    Item {
        y: task.buttonTop
        width: task.width
        height: task.buttonHeight

        KSvg.FrameSvgItem {
            id: pill
            anchors.fill: parent
            visible: !task.nativePictures
            imagePath: "widgets/tasks"
            prefix: task.pressed ? "focus" : task.hovered ? "hover" : "normal"
        }

        PixelAlignedIcon {
            desiredX: task.iconLeft
            desiredY: task.iconTop
            width: 16
            height: 16
            source: task.icon
        }
        Text {
            id: label
            x: task.labelLeft
            y: pill.margins.top
            width: Math.max(0, parent.width - task.labelLeft - pill.margins.right)
            height: parent.height - pill.margins.top - pill.margins.bottom
            verticalAlignment: Text.AlignVCenter
            font.family: "Tahoma"
            font.pixelSize: 11
            color: task.textColor
            elide: Text.ElideRight
            renderType: Text.NativeRendering
            antialiasing: task.smoothText
        }
    }
}
