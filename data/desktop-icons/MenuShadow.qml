import QtQuick

// XP's menu shadow is a black rectangle five pixels down and right of the menu whose edges fade over
// four pixels. The strengths are the 120 DPI guest's over its flat desktop.
ShaderEffect {
    property real unit: 1
    readonly property size pixels: Qt.size(width / unit, height / unit)
    readonly property real strength: 0.51
    readonly property vector4d falloff: Qt.vector4d(0.137, 0.341, 0.659, 0.863)

    x: 5 * unit
    y: 5 * unit
    z: -1
    width: parent.width - unit
    height: parent.height - unit
    fragmentShader: "menu-shadow.frag.qsb"
}
