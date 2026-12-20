import QtQuick 2.15

// A window's title bar: the colour scheme's selection colour (navy in the classic schemes), or pinned:
// one colour, or start,end for a gradient. 9x ends the gradient early; 2000 runs it to the end.
Rectangle {
    id: titleBar
    property alias title: titleText.text
    property alias family: titleText.family
    property bool modern: false
    property string pinned: ""
    property real captionInset: 4
    property color captionColor: "white"
    property real highColorScale: 0
    property real buttonReserve: 0
    property url gradientSource
    readonly property var colors: pinned ? pinned.split(",") : [scheme.highlight]
    x: 3
    y: 3
    width: parent.width - 6
    height: 18
    SystemPalette {
        id: scheme
        colorGroup: SystemPalette.Active
    }
    gradient: Gradient {
        orientation: Gradient.Horizontal
        GradientStop {
            position: 0
            color: titleBar.colors[0]
        }
        GradientStop {
            position: titleBar.modern ? 1 : 0.95
            color: titleBar.colors[titleBar.colors.length - 1]
        }
    }
    Loader {
        anchors.fill: parent
        anchors.rightMargin: titleBar.buttonReserve
        active: titleBar.highColorScale > 0 && titleBar.gradientSource.toString() !== ""
        source: titleBar.gradientSource
        onLoaded: {
            item.startColor = Qt.binding(() => titleBar.colors[0]);
            item.endColor = Qt.binding(() => titleBar.colors[titleBar.colors.length - 1]);
            item.pixelRatio = Qt.binding(() => titleBar.highColorScale);
        }
    }
    Rectangle {
        visible: !titleBar.modern || titleBar.buttonReserve > 0
        readonly property real ratio: titleBar.highColorScale || 1
        x: titleBar.width - (titleBar.modern ? titleBar.buttonReserve : 36)
        width: Math.round((titleBar.width - x) * ratio)
        height: Math.round(titleBar.height * ratio)
        transformOrigin: Item.TopLeft
        scale: 1 / ratio
        color: titleBar.colors[titleBar.colors.length - 1]
    }
    ClassicText {
        id: titleText
        leftPadding: titleBar.highColorScale ? 1.6 : 0
        x: titleBar.captionInset - leftPadding
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: titleBar.highColorScale ? 0.8 : 0
        color: titleBar.captionColor
        font.bold: true
    }
}
