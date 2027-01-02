import QtQuick 2.15
import QtQuick.Window 2.15

// Luna's push button over a bare classic one, which keeps the size, the keys and the click: a soft halo, the
// navy outline, a face that darkens towards the bottom and the right, and the blue ring of the default button.
Item {
    id: dress
    required property Item button
    // The dotted focus rectangle shows once the keyboard is in use.
    property bool keyboardCues: false
    readonly property bool focusDotted: button.activeFocus && keyboardCues
    readonly property bool ringed: button.enabled && (button.isDefault || button.activeFocus)
    // Setup saves Windows' own faces beside this file; they are exact at 100% alone.
    Image {
        id: original
        readonly property string look: !dress.button.enabled ? "disabled" : dress.button.held ? "pressed" : dress.focusDotted ? "focused" : dress.ringed ? "default" : "normal"
        visible: Screen.devicePixelRatio === 1 && status === Image.Ready
        anchors.fill: parent
        source: "luna-dialog-button-" + look + ".png"
        smooth: false
    }
    Item {
        id: drawing
        visible: !original.visible
        anchors.fill: parent
        Rectangle {
            visible: dress.button.enabled
            anchors.fill: parent
            radius: 3
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop {
                    position: 0
                    color: "#e2decb"
                }
                GradientStop {
                    position: 1
                    color: "#f0eee0"
                }
            }
            Rectangle {
                x: 3
                width: parent.width - 6
                height: 1
                color: "#e0dcc9"
            }
            Rectangle {
                x: 3
                y: parent.height - 1
                width: parent.width - 6
                height: 1
                color: "#f8f7f0"
            }
        }
        Rectangle {
            id: face
            visible: dress.button.enabled
            x: 2
            y: 2
            width: parent.width - 4
            height: parent.height - 4
            gradient: Gradient {
                id: faceShade
                GradientStop {
                    position: 0.5 / 19
                    color: dress.button.held ? "#e5e4dd" : "#ffffff"
                }
                GradientStop {
                    position: 1.5 / 19
                    color: dress.button.held ? "#e4e3dc" : "#fefefe"
                }
                GradientStop {
                    position: 5.5 / 19
                    color: dress.button.held ? "#e2e2da" : "#f6f6f3"
                }
                GradientStop {
                    position: 15.5 / 19
                    color: dress.button.held ? "#ebeae4" : "#f0f0ea"
                }
                GradientStop {
                    position: 16.5 / 19
                    color: dress.button.held ? "#efeee9" : "#ebebe5"
                }
                GradientStop {
                    position: 17.5 / 19
                    color: dress.button.held ? "#f2f1ec" : "#e2dfd6"
                }
                GradientStop {
                    position: 18.5 / 19
                    color: dress.button.held ? "#f2f1ec" : "#d6d0c5"
                }
            }
        }
        Rectangle {
            visible: face.visible && !dress.ringed && !dress.button.held
            x: face.x + face.width - width
            y: face.y + 2
            width: 3
            height: face.height - 4
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop {
                    position: 0
                    color: "#00ad9982"
                }
                GradientStop {
                    position: 0.5
                    color: "#0cad9982"
                }
                GradientStop {
                    position: 1
                    color: "#2aad9982"
                }
            }
        }
        Rectangle {
            visible: dress.ringed && !dress.button.held
            anchors.fill: face
            gradient: Gradient {
                GradientStop {
                    position: 0.5 / 19
                    color: "#cee7ff"
                }
                GradientStop {
                    position: 1.5 / 19
                    color: "#bcd4f6"
                }
                GradientStop {
                    position: 16.5 / 19
                    color: "#89ade4"
                }
                GradientStop {
                    position: 17.5 / 19
                    color: "#89ade4"
                }
                GradientStop {
                    position: 18.5 / 19
                    color: "#6982ee"
                }
            }
            Item {
                x: 2
                y: 2
                width: parent.width - 4
                height: parent.height - 4
                clip: true
                Rectangle {
                    x: -2
                    y: -2
                    width: face.width
                    height: face.height
                    gradient: faceShade
                }
            }
        }
        Rectangle {
            x: 1
            y: 1
            width: parent.width - 2
            height: parent.height - 2
            radius: 3.5
            color: dress.button.enabled ? "transparent" : "#f5f4ea"
            border.width: 1
            border.color: dress.button.enabled ? "#003c74" : "#c9c7ba"
        }
    }
    // Windows draws the focus dots by inverting what is under them; over the ring that is this brown.
    Repeater {
        model: dress.focusDotted && !original.visible ? [3, dress.height - 4] : []
        Row {
            required property int modelData
            x: 4
            y: modelData
            spacing: 1
            Repeater {
                model: Math.floor((dress.width - 7) / 2)
                Rectangle {
                    width: 1
                    height: 1
                    color: "#4f3a2e"
                }
            }
        }
    }
    Repeater {
        model: dress.focusDotted && !original.visible ? [3, dress.width - 4] : []
        Column {
            required property int modelData
            x: modelData
            y: 4
            spacing: 1
            Repeater {
                model: Math.floor((dress.height - 7) / 2)
                Rectangle {
                    width: 1
                    height: 1
                    color: "#4f3a2e"
                }
            }
        }
    }
    ClassicText {
        id: caption
        anchors.centerIn: parent
        anchors.horizontalCenterOffset: dress.button.captionXOffset
        text: dress.button.label
        family: dress.button.family
        color: dress.button.enabled ? "#000000" : "#a1a192"
    }
    Rectangle {
        visible: dress.button.accessKeyWidth > 0
        x: caption.x - 1
        y: caption.y + caption.baselineOffset + 1
        width: dress.button.accessKeyWidth
        height: 1
        color: caption.color
    }
}
