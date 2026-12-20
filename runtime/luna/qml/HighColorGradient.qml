import QtQuick 2.15

// GDI High Color uses a four-row ordered dither. Paint the brush locally so
// the greeter can display it under its restricted resource-loading policy.
Item {
    id: gradient
    property color startColor
    property color endColor
    property real pixelRatio: Screen.devicePixelRatio
    property int phaseX: 0
    property int phaseY: 0
    onStartColorChanged: brush.requestPaint()
    onEndColorChanged: brush.requestPaint()
    onPhaseXChanged: brush.requestPaint()
    onPhaseYChanged: brush.requestPaint()

    Canvas {
        id: brush
        readonly property int brushWidth: Math.round(gradient.width * gradient.pixelRatio)
        readonly property int brushHeight: Math.round(gradient.height * gradient.pixelRatio)
        // Pad the backing texture so fractional Qt scaling lands on a whole texel.
        width: Math.ceil(brushWidth / 4) * 4
        height: brushHeight
        onBrushWidthChanged: requestPaint()
        onBrushHeightChanged: requestPaint()
        scale: 1 / gradient.pixelRatio
        transformOrigin: Item.TopLeft
        smooth: false
        onPaint: {
            const ctx = getContext("2d");
            ctx.clearRect(0, 0, width, height);
            if (!brushWidth || !brushHeight)
                return;
            const tile = ctx.createImageData(brushWidth, 4);
            const pixels = tile.data;
            const phase = [[5, 15, 7, 13], [10, 0, 8, 2], [6, 12, 4, 14], [9, 3, 11, 1]];
            for (let i = 3; i < pixels.length; i += 4)
                pixels[i] = 255;
            for (let channel = 0; channel < 3; ++channel) {
                const name = ["r", "g", "b"][channel];
                const first = Math.round(gradient.startColor[name] * 255);
                const last = Math.round(gradient.endColor[name] * 255);
                const step = Math.floor((last - first) * 16777216 / brushWidth) / 16777216;
                const bits = channel === 1 ? 6 : 5;
                for (let row = 0; row < 4; ++row) {
                    for (let x = 0; x < brushWidth; ++x) {
                        const bias = phase[(row + gradient.phaseY) % 4][(x + gradient.phaseX) % 4] / 16;
                        const level = Math.min((1 << bits) - 1, Math.floor((first + x * step) / (1 << (8 - bits)) + bias));
                        pixels[(row * brushWidth + x) * 4 + channel] = (level << (8 - bits)) | (level >> (2 * bits - 8));
                    }
                }
            }
            for (let y = 0; y < brushHeight; y += 4)
                ctx.putImageData(tile, 0, y, 0, 0, brushWidth, 4);
        }
    }
}
