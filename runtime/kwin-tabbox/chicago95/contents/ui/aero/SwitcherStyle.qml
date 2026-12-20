import QtQuick

QtObject {
    readonly property color face: Qt.rgba(0.7294117647058823, 0.8352941176470589, 0.9098039215686274, 0.8823529411764706)
    readonly property color selection: Qt.rgba(0.6078431372549019, 0.8313725490196079, 0.9568627450980393, 0.40784313725490196)
    readonly property color outerBorder: Qt.rgba(0.3254901960784314, 0.41568627450980394, 0.4745098039215686, 1)
    readonly property color innerBorder: Qt.rgba(1, 1, 1, 1)
    readonly property color captionColor: Qt.rgba(0.06666666666666667, 0.09411764705882353, 0.12549019607843137, 1)
    readonly property color shadow: Qt.rgba(0.5019607843137255, 0.5019607843137255, 0.5019607843137255, 1)
    readonly property color gradientMiddle: Qt.rgba(0.5333333333333333, 0.6549019607843137, 0.7294117647058823, 0.8588235294117647)
    readonly property color gradientBottom: Qt.rgba(0.34509803921568627, 0.4666666666666667, 0.5529411764705883, 0.8588235294117647)
    readonly property color glassHighlight: Qt.rgba(1, 1, 1, 0.7294117647058823)
    readonly property color selectionBorder: Qt.rgba(0.9333333333333333, 0.9803921568627451, 1, 1)
    readonly property color captionShadow: Qt.rgba(1, 1, 1, 0.8549019607843137)
    readonly property int frame: 2
    readonly property int outerBorderWidth: 1
    readonly property int sidePad: 19
    readonly property int topPad: 7
    readonly property int iconSize: 32
    readonly property int iconCell: 48
    readonly property int minimumWidth: 379
    readonly property int captionGap: 10
    readonly property int captionHeight: 27
    readonly property int bottomPad: 14
    readonly property int captionSize: 13
    readonly property int previewInset: 5
    readonly property int cornerRadius: 7
    readonly property int selectionRadius: 4
    readonly property int perRow: 7
    readonly property string captionFont: "Segoe UI"
}
