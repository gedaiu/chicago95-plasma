import QtQuick

// The menu shadow of XP and 7 is a black rectangle five pixels down and right of the menu whose edges fade over
// five pixels. XP's strengths are the 120 DPI guest's over its flat desktop, whose 16-bit colour hides the fifth.
// In true colour the 96 DPI guest shows that fifth pixel, past the right and bottom edges only.
ShaderEffect {
    property real unit: 1
    property bool trueColour: false
    property bool fifthPixel: false
    readonly property size pixels: Qt.size(width / unit, height / unit)
    readonly property real strength: fifthPixel ? 0.50076 : trueColour ? 0.505 : 0.51
    readonly property vector4d falloff: fifthPixel ? Qt.vector4d(0.11316, 0.33476, 0.65925, 0.88558) : trueColour ? Qt.vector4d(0.115, 0.333, 0.659, 0.88) : Qt.vector4d(0.137, 0.341, 0.659, 0.863)
    readonly property real tail: fifthPixel ? 0.99441 : trueColour ? 0.98 : 1
    readonly property real outermost: 0.02167
    readonly property size nearStart: Qt.size(1, 1)
    readonly property size farStart: fifthPixel ? Qt.size(0, 0) : Qt.size(1, 1)

    x: 5 * unit
    y: 5 * unit
    z: -1
    width: parent.width - (fifthPixel ? 0 : unit)
    height: parent.height - (fifthPixel ? 0 : unit)
    fragmentShader: "menu-shadow.frag.qsb"
}
