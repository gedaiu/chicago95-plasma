import QtQuick 2.15

// The frame Luna gives a dialog on XP's sign-in screen, which keeps Luna under the Classic theme: Setup's
// luna-dialog-frame.png stretched around the body, with the caption in the title's own face.
Item {
    id: frame
    property string title
    // Setup draws the pictures: the dialog's frame, its "-inactive" twin and the "-message" box's with a close button.
    property string variant: ""
    readonly property bool active: variant !== "-inactive"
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
    // The sign-in theme brings these along, as its user cannot read a home folder; elsewhere they are installed.
    FontLoader {
        source: "Caption-96-Bold.ttf"
    }
    FontLoader {
        source: "Caption-Shadow-96-Bold.ttf"
    }
    Repeater {
        model: [
            {
                "colour": "#0a1883",
                "family": "Chicago95 Windows XP Caption Shadow 96 DPI",
                "offset": 1
            },
            {
                "colour": frame.active ? "#ffffff" : "#d8e4f8",
                "family": "Chicago95 Windows XP Caption 96 DPI",
                "offset": 0
            }
        ]
        Text {
            required property var modelData
            visible: frame.active || modelData.offset === 0
            x: 7 + modelData.offset
            y: 21 + modelData.offset - baselineOffset
            text: frame.title
            color: modelData.colour
            font.family: Qt.fontFamilies().includes(modelData.family) ? modelData.family : "Trebuchet MS"
            font.pixelSize: 13
            font.bold: true
            font.hintingPreference: Font.PreferFullHinting
            renderType: Text.NativeRendering
        }
    }
}
