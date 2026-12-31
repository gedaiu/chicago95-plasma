import QtQuick
import org.kde.ksvg as KSvg

Item {
    id: button
    property string text
    property url logoSource
    // A logo of the user's own (a distribution's, the penguin) takes the XP flag's place; the bundled flags keep it.
    property bool customLogo: false
    property bool hovered: pointer.hovered
    property bool held
    property string bevel: "1995"
    property color face: "#ece9d8"
    property color textColor: "#ffffff"

    // The guest uses a narrower pill at 120 DPI, with tighter spacing after the label.
    readonly property real pixelScale: Window.window?.devicePixelRatio ?? Screen.devicePixelRatio
    readonly property bool at120Dpi: pixelScale === 1.25
    // At 100% the guest's own bitmaps are the button; other scales take the drawings.
    readonly property bool nativePictures: pixelScale === 1
    readonly property string pointerState: held ? "pressed" : hovered ? "hover" : "normal"
    readonly property int inkRightMargin: at120Dpi ? 18 : 26
    readonly property int pillWidth: Math.max(at120Dpi ? 91 : 98, Math.round(inkLeft + letteringWidth + inkRightMargin))
    readonly property int pillHeight: 30
    // The 120 DPI guest keeps the flag's 96 DPI origin in device pixels and enlarges only its picture.
    readonly property real flagLeft: at120Dpi ? 10 / pixelScale : 10
    readonly property real flagTop: at120Dpi ? 5.5 / pixelScale : 6
    readonly property size flagInk: Qt.size(20, 18)
    readonly property int flagShadowPadding: 4
    // At 120 DPI the lettering covers device columns 41..88 and rows 11..25.
    readonly property real inkLeft: at120Dpi ? 41 / pixelScale : 35
    readonly property real inkWidth: at120Dpi ? 48 / pixelScale : 37
    readonly property real inkHeight: at120Dpi ? 16 / pixelScale : 12.7
    readonly property real baselineRow: at120Dpi ? 26 / pixelScale : 21
    readonly property int probeSize: 100
    readonly property string lettering: text.toLowerCase()
    readonly property int lettersPixelSize: Math.round(inkHeight * probeSize / probe.tightBoundingRect.height)
    readonly property real lettersStretch: inkWidth / (probe.tightBoundingRect.width * lettersPixelSize / probeSize)

    implicitWidth: pillWidth
    implicitHeight: pillHeight

    HoverHandler {
        id: pointer
    }

    BorderImage {
        visible: button.nativePictures
        // The bitmap's round end reaches a column past the button.
        width: button.width + 1
        height: button.height
        source: `../../images/windows-xp-start-${button.pointerState}.png`
        border {
            left: 6
            right: 13
        }
        smooth: false
    }

    KSvg.FrameSvgItem {
        visible: !button.nativePictures
        anchors.fill: parent
        imagePath: "widgets/startbutton"
        prefix: button.pointerState
    }

    Image {
        visible: button.nativePictures && !button.customLogo
        x: 10
        y: 5
        source: "../../images/windows-xp-start-flag.png"
        smooth: false
    }

    // The original's flag casts a soft dark green shadow below and to the right (xprunning.png, rows 20..24),
    // baked from the flag's own outline by luna/images/render_logo.py.
    Item {
        visible: !button.customLogo && !button.nativePictures
        width: button.width
        height: button.flagTop + button.flagInk.height + 1
        clip: true
        // The reference shadow ends one row below the flag, not in the pill's bottom rim.
        Image {
            x: button.flagLeft - button.flagShadowPadding
            y: button.flagTop - button.flagShadowPadding
            width: button.flagInk.width + 2 * button.flagShadowPadding
            height: button.flagInk.height + 2 * button.flagShadowPadding
            source: "../../images/logo-flag-xp-shadow.png"
            smooth: true
        }
    }

    Image {
        visible: button.customLogo || !button.nativePictures
        x: button.flagLeft
        y: button.flagTop
        width: button.flagInk.width
        height: button.flagInk.height
        sourceSize: Qt.size(width * button.pixelScale, height * button.pixelScale)
        source: button.customLogo ? button.logoSource : "../../images/windows-xp-flag.svg"
        fillMode: Image.PreserveAspectFit
        smooth: true
    }

    readonly property string lettersFamilies: "Franklin Gothic Medium, Libre Franklin, Trebuchet MS, Noto Sans, DejaVu Sans"

    Text {
        id: sample
        visible: false
        text: "start"
        font.family: button.lettersFamilies
        font.pixelSize: button.probeSize
        font.bold: true
        font.italic: true
    }
    TextMetrics {
        id: probe
        text: sample.text
        font: sample.font
    }

    TextMetrics {
        id: letters
        text: button.lettering
        font: sample.font
    }

    readonly property real lettersX: inkLeft - probe.tightBoundingRect.x * lettersPixelSize / probeSize * lettersStretch
    readonly property real letteringWidth: letters.tightBoundingRect.width * lettersPixelSize / probeSize * lettersStretch

    component Lettering: Text {
        property point shadowOffset: Qt.point(0, 0)
        text: button.lettering
        visible: button.text !== ""
        font.family: button.lettersFamilies
        font.pixelSize: button.lettersPixelSize
        font.bold: true
        font.italic: true
        font.hintingPreference: Font.PreferNoHinting
        x: button.lettersX + shadowOffset.x
        y: button.baselineRow - baselineOffset + shadowOffset.y
        renderType: Text.CurveRendering
        transform: Scale {
            xScale: button.lettersStretch
        }
    }

    // XP's lettering casts a soft olive shadow, spread two pixels to the right and down.
    Repeater {
        model: 16
        Lettering {
            required property int index
            color: "#404A10"
            opacity: 0.11
            shadowOffset: Qt.point(index % 4 - 0.5, Math.floor(index / 4) - 0.5)
            z: 1
        }
    }
    Lettering {
        color: "#ffffff"
        z: 2
    }
}
