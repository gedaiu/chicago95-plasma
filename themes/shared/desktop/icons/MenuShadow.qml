import QtQuick

// The menu shadow of XP and 7 is a black rectangle five pixels down and right of the menu whose edges fade over
// five pixels. XP's strengths are the 120 DPI guest's over its flat desktop, whose 16-bit colour hides the fifth.
ShaderEffect {
    property real unit: 1
    property bool trueColour: false
    readonly property size pixels: Qt.size(width / unit, height / unit)
    readonly property real strength: trueColour ? 0.505 : 0.51
    readonly property vector4d falloff: trueColour ? Qt.vector4d(0.115, 0.333, 0.659, 0.88) : Qt.vector4d(0.137, 0.341, 0.659, 0.863)
    readonly property real tail: trueColour ? 0.98 : 1

    x: 5 * unit
    y: 5 * unit
    z: -1
    width: parent.width - unit
    height: parent.height - unit
    fragmentShader: "menu-shadow.frag.qsb"
}
