import QtQuick 2.15

// The frame Luna gives a dialog on XP's sign-in screen, which keeps Luna under the Classic theme: Setup's
// luna-dialog-frame.png stretched around the body, with the caption in the title's own face.
Item {
    id: frame
    property string title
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
        source: "luna-dialog-frame.png"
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
                "colour": "#ffffff",
                "offset": 0
            }
        ]
        Text {
            required property var modelData
            x: 8 + modelData.offset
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
