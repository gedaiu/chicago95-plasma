import QtQuick 2.15

// Optional rehearsal of the text loader, not an emulated BIOS or a boot console.
Rectangle {
    id: root
    color: "black"
    property bool ntLoader: false
    property string systemName: "Windows 95"
    property real progress: 0
    property string consoleText: "Starting " + systemName + "..."
    property real uiScale: 1
    // NTLDR runs in the 720x400 VGA text mode: 80 columns of 9x16 cells.
    readonly property int screenWidth: ntLoader ? 720 : 640
    readonly property int screenHeight: ntLoader ? 400 : 480
    readonly property real unit: Math.min(width / screenWidth, height / screenHeight, ntLoader ? uiScale : Infinity)
    readonly property string loaderText: "Starting Windows..."
    // The VGA font's rows for the letters of loaderText, the leftmost pixel in the highest bit. No installed font
    // has these exact shapes, and the splash cannot count on one.
    readonly property var glyphRows: ({
            "S": [0x00, 0x00, 0x7c, 0xc6, 0xc6, 0x60, 0x38, 0x0c, 0x06, 0xc6, 0xc6, 0x7c, 0x00, 0x00, 0x00, 0x00],
            "t": [0x00, 0x00, 0x10, 0x30, 0x30, 0xfc, 0x30, 0x30, 0x30, 0x30, 0x36, 0x1c, 0x00, 0x00, 0x00, 0x00],
            "a": [0x00, 0x00, 0x00, 0x00, 0x00, 0x78, 0x0c, 0x7c, 0xcc, 0xcc, 0xcc, 0x76, 0x00, 0x00, 0x00, 0x00],
            "r": [0x00, 0x00, 0x00, 0x00, 0x00, 0xdc, 0x76, 0x66, 0x60, 0x60, 0x60, 0xf0, 0x00, 0x00, 0x00, 0x00],
            "i": [0x00, 0x00, 0x18, 0x18, 0x00, 0x38, 0x18, 0x18, 0x18, 0x18, 0x18, 0x3c, 0x00, 0x00, 0x00, 0x00],
            "n": [0x00, 0x00, 0x00, 0x00, 0x00, 0xdc, 0x66, 0x66, 0x66, 0x66, 0x66, 0x66, 0x00, 0x00, 0x00, 0x00],
            "g": [0x00, 0x00, 0x00, 0x00, 0x00, 0x76, 0xcc, 0xcc, 0xcc, 0xcc, 0xcc, 0x7c, 0x0c, 0xcc, 0x78, 0x00],
            "W": [0x00, 0x00, 0xc3, 0xc3, 0xc3, 0xc3, 0xc3, 0xdb, 0xdb, 0xff, 0x66, 0x66, 0x00, 0x00, 0x00, 0x00],
            "d": [0x00, 0x00, 0x1c, 0x0c, 0x0c, 0x3c, 0x6c, 0xcc, 0xcc, 0xcc, 0xcc, 0x76, 0x00, 0x00, 0x00, 0x00],
            "o": [0x00, 0x00, 0x00, 0x00, 0x00, 0x7c, 0xc6, 0xc6, 0xc6, 0xc6, 0xc6, 0x7c, 0x00, 0x00, 0x00, 0x00],
            "w": [0x00, 0x00, 0x00, 0x00, 0x00, 0xc3, 0xc3, 0xc3, 0xdb, 0xdb, 0xff, 0x66, 0x00, 0x00, 0x00, 0x00],
            "s": [0x00, 0x00, 0x00, 0x00, 0x00, 0x7c, 0xc6, 0x60, 0x38, 0x0c, 0xc6, 0x7c, 0x00, 0x00, 0x00, 0x00],
            ".": [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x18, 0x18, 0x00, 0x00, 0x00, 0x00]
        })

    // The lit pixels of loaderText as horizontal runs, in screen pixels from its first cell.
    function loaderTextRuns() {
        const runs = [];
        for (let cell = 0; cell < loaderText.length; cell++) {
            (glyphRows[loaderText[cell]] || []).forEach((bits, row) => {
                const pixels = bits.toString(2).padStart(8, "0");
                for (let start = pixels.indexOf("1"); start >= 0; ) {
                    const end = (pixels + "0").indexOf("0", start);
                    runs.push({
                        "x": cell * 9 + start,
                        "y": row,
                        "length": end - start
                    });
                    start = pixels.indexOf("1", end);
                }
            });
        }
        return runs;
    }

    Item {
        width: root.screenWidth * root.unit
        height: root.screenHeight * root.unit
        anchors.centerIn: parent
        clip: true
        Text {
            visible: !root.ntLoader
            width: parent.width
            text: root.consoleText
            color: "#aaaaaa"
            font.family: "Monospace"
            font.pixelSize: 16 * root.unit
            renderType: Text.NativeRendering
        }
        Item {
            objectName: "loaderText"
            visible: root.ntLoader
            x: 29 * 9 * root.unit
            y: 21 * 16 * root.unit
            Repeater {
                model: root.ntLoader ? root.loaderTextRuns() : []
                Rectangle {
                    required property var modelData
                    x: modelData.x * root.unit
                    y: modelData.y * root.unit
                    width: modelData.length * root.unit
                    height: root.unit
                    color: "#a8a8a8"
                }
            }
        }
        Row {
            objectName: "loaderProgress"
            visible: root.ntLoader
            y: 22 * 16 * root.unit
            Repeater {
                model: 80
                Item {
                    required property int index
                    readonly property bool filled: index < Math.floor(root.progress * 80)
                    width: 9 * root.unit
                    height: 16 * root.unit
                    // A loaded cell is the full block character, one still to load the right half block.
                    Rectangle {
                        x: (parent.filled ? 0 : 4) * root.unit
                        width: (parent.filled ? 9 : 5) * root.unit
                        height: parent.height
                        color: "#a8a8a8"
                    }
                }
            }
        }
    }
}
