import QtQuick

QtObject {
    readonly property color face: Qt.rgba(0.7529411764705882, 0.7529411764705882, 0.7529411764705882, 1)
    readonly property color selection: Qt.rgba(0, 0, 0.5019607843137255, 1)
    readonly property color outerBorder: Qt.rgba(0, 0, 0, 1)
    readonly property color innerBorder: Qt.rgba(1, 1, 1, 1)
    readonly property color captionColor: Qt.rgba(0, 0, 0, 1)
    readonly property color shadow: Qt.rgba(0.5019607843137255, 0.5019607843137255, 0.5019607843137255, 1)
    readonly property color dark2000: Qt.rgba(0.25098039215686274, 0.25098039215686274, 0.25098039215686274, 1)
    readonly property int frame: 2
    readonly property int outerBorderWidth: 1
    readonly property int sidePad: 19
    readonly property int topPad: 18
    readonly property int iconSize: 32
    readonly property int iconCell: 48
    readonly property int minimumWidth: 379
    readonly property int captionGap: 10
    readonly property int captionHeight: 27
    readonly property int bottomPad: 9
    readonly property int captionSize: 11
    readonly property int previewInset: 5
    readonly property int captionInset: 16
    readonly property int perRow: 7
    readonly property string captionFont: "MS W98 UI"
}
