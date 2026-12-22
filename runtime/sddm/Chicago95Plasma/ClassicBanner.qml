import QtQuick 2.15

// The product banner of the 2000 dialogs at 120 DPI, where Windows keeps the bitmap's own pixels: the artwork is
// drawn pixel for pixel, its edge columns fill the rest of the row, and its bottom strip runs the whole width.
Rectangle {
    id: banner
    property url source
    property size art: Qt.size(413, 77)
    property real sourceScale: 1
    property bool centred: false
    // One screen pixel in this item's units, and the screen pixels in one of the scene's units.
    property real hair: 1
    property real screenScale: 1
    readonly property int stripRows: 5
    readonly property real artScale: Math.min(hair, height / art.height)
    function clip(x, y, width, height) {
        return Qt.rect(x * sourceScale, y * sourceScale, width * sourceScale, height * sourceScale);
    }
    Image {
        id: logo
        x: banner.centred ? Math.floor((banner.width - width) * banner.screenScale / 2) / banner.screenScale : 0
        width: Math.min(banner.width, banner.art.width * banner.artScale)
        height: banner.height - banner.stripRows * banner.artScale
        source: banner.source
        // A narrower client shows the artwork's leading pixels.
        sourceClipRect: banner.clip(0, 0, width / banner.artScale, banner.art.height - banner.stripRows)
        smooth: false
    }
    Image {
        visible: !banner.centred
        width: logo.x
        height: logo.height
        source: banner.source
        sourceClipRect: banner.clip(0, 0, 1, banner.art.height - banner.stripRows)
        smooth: false
    }
    Image {
        visible: !banner.centred
        x: logo.x + logo.width
        width: parent.width - x
        height: logo.height
        source: banner.source
        sourceClipRect: banner.clip(banner.art.width - 1, 0, 1, banner.art.height - banner.stripRows)
        smooth: false
    }
    Image {
        y: logo.height
        width: parent.width
        height: banner.height - y
        source: banner.source
        // A narrower client shows the middle of the strip; a wider one stretches it.
        readonly property real shown: Math.min(banner.art.width, width / banner.artScale)
        sourceClipRect: banner.clip((banner.art.width - shown) / 2, banner.art.height - banner.stripRows, shown, banner.stripRows)
        smooth: false
    }
}
