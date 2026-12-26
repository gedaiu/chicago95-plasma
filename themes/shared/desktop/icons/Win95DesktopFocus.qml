import QtQuick

ShaderEffect {
    id: outline

    required property Item wallpaper
    required property real scaleFactor
    required property point itemPosition
    // DrawFocusRect skips every other pixel of the screen, whichever the item it surrounds.
    readonly property bool dotted: scaleFactor === 1
    readonly property point origin: visible && wallpaper && itemPosition ? mapToItem(wallpaper, 0, 0) : Qt.point(0, 0)
    readonly property size edge: Qt.size(1 / (width * scaleFactor), 1 / (height * scaleFactor))

    function snap(value: real): real {
        return Math.round(value * scaleFactor) / scaleFactor;
    }

    fragmentShader: "win95-focus.frag.qsb"
    property var source: ShaderEffectSource {
        sourceItem: outline.wallpaper
        sourceRect: {
            if (!outline.wallpaper || !outline.visible || !outline.itemPosition)
                return Qt.rect(0, 0, 1, 1);
            return outline.mapToItem(outline.wallpaper, 0, 0, outline.width, outline.height);
        }
        textureSize: Qt.size(Math.round(outline.width * outline.scaleFactor), Math.round(outline.height * outline.scaleFactor))
        smooth: false
    }
}
