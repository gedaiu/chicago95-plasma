import QtQuick 2.15

// A push button: raised, pressed while held, with the dotted focus rectangle inside when focused.
Bevel {
    id: button
    property alias label: caption.text
    property alias family: caption.family
    property alias glyph: captionGlyph.source
    property real captionOffset: 0
    property real captionXOffset: 0
    property real disabledShadowX: edge / 2
    // The underline of the caption's first letter, its access key; none at zero.
    property real accessKeyWidth: 0
    property bool largeGlyph: false
    property real glyphScale: 1
    property bool held: mouse.pressed && mouse.containsMouse
    signal clicked
    width: 75
    height: 23
    style: held ? "pressed" : "raised"
    activeFocusOnTab: true
    ClassicText {
        visible: button.modern && !button.enabled && !captionGlyph.visible && !button.bare
        x: caption.x + button.disabledShadowX
        y: caption.y + button.edge
        text: caption.text
        family: button.family
        color: "white"
    }
    ClassicText {
        id: caption
        visible: !captionGlyph.visible && !button.bare
        color: button.modern && !button.enabled ? button.shadow : "black"
        anchors.centerIn: parent
        anchors.horizontalCenterOffset: button.captionXOffset + (button.held ? 1 : 0)
        anchors.verticalCenterOffset: button.captionOffset + (button.held ? 1 : 0)
    }
    Rectangle {
        visible: button.accessKeyWidth > 0 && !button.bare
        x: caption.x
        y: caption.y + caption.baselineOffset + button.edge
        width: button.accessKeyWidth
        height: button.edge
        color: caption.color
    }
    Image {
        id: captionGlyph
        visible: source.toString() !== ""
        width: (button.largeGlyph ? 21 : 16) * button.glyphScale
        height: (button.largeGlyph ? 19 : 14) * button.glyphScale
        sourceSize: button.largeGlyph ? Qt.size(Math.round(21 / Screen.devicePixelRatio), Math.round(19 / Screen.devicePixelRatio)) : Qt.size(-1, -1)
        x: button.held ? 1 : 0
        y: x
        smooth: false
    }
    Item {
        id: focusFrame
        x: 4 * button.edge
        y: x
        width: Math.round(button.width / button.edge) - 8
        height: Math.round(button.height / button.edge) - 8
        transformOrigin: Item.TopLeft
        scale: button.edge
        // One dot per pair of pixels. Scene rectangles stay sharp at fractional output scales.
        Repeater {
            model: button.activeFocus && !button.bare ? Math.ceil(focusFrame.width / 2) : 0
            Item {
                required property int index
                x: 2 * index
                Rectangle {
                    x: 1
                    visible: parent.x + x < focusFrame.width
                    width: 1
                    height: 1
                    color: "black"
                }
                Rectangle {
                    x: focusFrame.height % 2
                    y: focusFrame.height - 1
                    visible: parent.x + x < focusFrame.width
                    width: 1
                    height: 1
                    color: "black"
                }
            }
        }
        Repeater {
            model: button.activeFocus && !button.bare ? Math.ceil(focusFrame.height / 2) : 0
            Item {
                required property int index
                y: 2 * index
                Rectangle {
                    y: 1
                    visible: parent.y + y < focusFrame.height
                    width: 1
                    height: 1
                    color: "black"
                }
                Rectangle {
                    x: focusFrame.width - 1
                    y: focusFrame.width % 2
                    visible: parent.y + y < focusFrame.height
                    width: 1
                    height: 1
                    color: "black"
                }
            }
        }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        onClicked: button.clicked()
    }
    Keys.onSpacePressed: button.clicked()
    Keys.onReturnPressed: button.clicked()
}
