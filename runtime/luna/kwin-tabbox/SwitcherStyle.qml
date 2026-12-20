import QtQuick

QtObject {
    readonly property color face: Qt.rgba(0.9254901960784314, 0.9137254901960784, 0.8470588235294118, 1)
    readonly property color selection: Qt.rgba(0.19215686274509805, 0.41568627450980394, 0.7725490196078432, 1)
    readonly property color outerBorder: Qt.rgba(0, 0, 0, 1)
    readonly property color innerBorder: Qt.rgba(1, 1, 1, 1)
    readonly property color captionColor: Qt.rgba(0, 0, 0, 1)
    readonly property int frame: 3
    readonly property int outerBorderWidth: 1
    readonly property int sidePad: 19
    readonly property int topPad: 18
    readonly property int iconSize: 32
    readonly property int iconCell: 48
    readonly property int minimumWidth: 379
    readonly property int captionGap: 10
    readonly property int captionHeight: 20
    readonly property int bottomPad: 9
    readonly property int captionSize: 11
    readonly property int perRow: 7
    readonly property string captionFont: "Tahoma"
}
