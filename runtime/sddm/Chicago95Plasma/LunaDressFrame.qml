import QtQuick 2.15

// The frame Luna gives a dialog on XP's sign-in screen, which keeps Luna under the Classic theme: Setup's
// luna-dialog-frame.png stretched around the body, with the caption in the title's own face.
Item {
    id: frame
    property string title
    // Setup draws the pictures: the dialog's frame, its "-inactive" twin and the "-message" box's with a close button.
    property string variant: ""
    readonly property bool active: variant !== "-inactive"
    // The sign-in dialog starts its caption a pixel later than the guest's other dialogs.
    property int captionX: variant === "-message" ? 7 : 8
    readonly property int titleHeight: 29
    readonly property int border: 3
    z: -1
    Rectangle {
        x: frame.border
        y: frame.titleHeight
        width: frame.width - 2 * frame.border
        height: frame.height - frame.titleHeight - frame.border
        color: "#ece9d8"
    }
    BorderImage {
        anchors.fill: parent
        source: "luna-dialog-frame" + frame.variant + ".png"
        border.left: 28
        border.right: 28
        border.top: frame.titleHeight
        border.bottom: frame.border
        smooth: false
    }
    Repeater {
        model: [
            {
                "colour": "#0a1883",
                "offset": 1
            },
            {
                "colour": frame.active ? "#ffffff" : "#d8e4f8",
                "offset": 0
            }
        ]
        Text {
            required property var modelData
            visible: frame.active || modelData.offset === 0
            x: frame.captionX + modelData.offset
            y: 21 + modelData.offset - baselineOffset
            text: frame.title
            color: modelData.colour
            font.family: "Trebuchet MS"
            font.pixelSize: 13
            font.bold: true
            font.hintingPreference: Font.PreferFullHinting
            renderType: Text.NativeRendering
        }
    }
}
