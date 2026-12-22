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
    // GDI's GradientFill truncates each column's colour where the scene graph's gradient rounds it.
    property bool truncatedGradient: false
    readonly property color startColor: colors[0]
    readonly property color endColor: colors[colors.length - 1]
    readonly property var colors: pinned ? pinned.split(",") : [scheme.highlight]
    x: 3
    y: 3
    width: parent.width - 6
    height: 18
    SystemPalette {
        id: scheme
        colorGroup: SystemPalette.Active
    }
    color: "transparent"
    // A fill of its own: the lock screen's greeter keeps a gradient that the title bar itself drops as black.
    Rectangle {
        visible: !titleBar.truncatedGradient
        anchors.fill: parent
        z: -1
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
    // One rectangle a column: the lock screen's greeter paints no Canvas.
    Item {
        id: truncated
        visible: titleBar.truncatedGradient
        anchors.fill: parent
        anchors.rightMargin: titleBar.buttonReserve
        z: -1
        function level(name, column) {
            const first = Math.round(titleBar.startColor[name] * 255);
            const step = Math.floor((Math.round(titleBar.endColor[name] * 255) - first) * 16777216 / width) / 16777216;
            return Math.floor(first + column * step) / 255;
        }
        Repeater {
            model: truncated.visible ? Math.round(truncated.width) : 0
            Rectangle {
                x: index
                width: 1
                height: truncated.height
                color: Qt.rgba(truncated.level("r", index), truncated.level("g", index), truncated.level("b", index), 1)
            }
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
