import QtQuick 2.15

// XP's "Please wait..." dialog under the Classic theme, in the Luna frame its winlogon screen keeps. The banner is
// the edition's 413x77 bitmap, whose last five rows are a strip that travels.
Item {
    id: root
    objectName: "startupStatus"
    property string statusText: "Loading your personal settings..."
    property url banner: "brand-banner.png"
    property real stripPhase: -1
    readonly property int pictureRows: 72
    // The guest's own MS Sans Serif, when Setup imported it from a Windows XP disc.
    readonly property string importedStrike: "Chicago95 Windows XP MS Sans Serif"
    readonly property bool strikeImported: Qt.fontFamilies().indexOf(importedStrike) !== -1
    width: 417
    height: 151
    LunaDressFrame {
        id: frame
        anchors.fill: parent
        title: "Please wait..."
        captionX: 7
    }
    Item {
        id: picture
        x: frame.border
        y: frame.titleHeight
        width: parent.width - 2 * frame.border
        height: root.pictureRows
        clip: true
        Image {
            source: root.banner
            smooth: false
        }
    }
    Item {
        id: strip
        objectName: "sessionStatusStrip"
        x: picture.x
        y: picture.y + picture.height
        width: picture.width
        height: 5
        clip: true
        property real travel: 0
        readonly property real phase: root.stripPhase >= 0 ? root.stripPhase : travel
        NumberAnimation on travel {
            running: root.visible && root.stripPhase < 0
            from: 0
            to: 1
            // The guest moves its strip 5 pixels every 31 ms.
            duration: strip.width / 5 * 31
            loops: Animation.Infinite
        }
        Repeater {
            model: 2
            Image {
                required property int index
                // The client is two pixels narrower than the bitmap and shows the middle of its strip.
                x: -1 + Math.round(strip.phase * strip.width) - index * strip.width
                y: -root.pictureRows
                source: root.banner
                smooth: false
            }
        }
    }
    Text {
        objectName: "sessionStatusText"
        x: root.strikeImported ? 14 : 15
        y: root.strikeImported ? 119 : 121
        text: root.statusText
        color: "black"
        font.family: root.strikeImported ? root.importedStrike : "MS W98 UI"
        font.pixelSize: 11
        renderType: Text.NativeRendering
    }
}
