import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes

// The Start button as the originals draw it (tests/test_taskbar_reference.py): 22px tall at the bottom of
// its applet (the panel's margin puts it 2px above the taskbar's bottom edge); a two-pixel raised bevel that presses in while held; the logo 16px square 2px
// inside the bevel, the bold text 3px after it, spaced half a pixel wider than the font's own (the
// original's letters are wider), and 3px of face between its last stroke and the bevel.
Item {
    id: button
    property string text
    property bool smoothText: false
    property url logoSource
    property bool hovered: false
    property bool held
    // 2000's lettering is wider than this font's: its button has a pixel more face after the text.
    property string bevel: "1995"
    // XP Classic's Start button is tighter than 2000's: 2px before the logo, 4px between logo and text,
    // 2px of face after the last stroke (tests/references/xpclassic.png).
    property string look: "1995"
    readonly property bool isXpClassic: look === "2001"
    // Bevel colours: 1995 and 1998 derive light and shadow from the face (#DFDFDF and #808080 for
    // #C0C0C0) with a black outer shadow; 2000 uses the face itself as light, #808080 and #404040.
    property color face: "#c0c0c0"
    property color light: bevel === "2000" ? face : Qt.tint(face, "#7fffffff")  // halfway to white
    property color shadow: bevel === "2000" ? "#808080" : Qt.darker(face, 1.5)  // two thirds of the face
    property color dark: bevel === "2000" ? "#404040" : "#000000"
    property color textColor: "#000000"

    readonly property real pixelScale: Window.window?.devicePixelRatio ?? Screen.devicePixelRatio
    readonly property bool win95DeviceGrid: look === "1995" && pixelScale === 1.25
    readonly property bool usesWin98Inset: look === "1998" && pixelScale === 1.25
    readonly property string ntStrikeFamily: "Chicago95 Windows " + (isXpClassic ? "XP" : "2000") + " Taskbar 120 DPI"
    readonly property bool useNtStrike: (isXpClassic || look === "2000") && pixelScale === 1.25 && Qt.fontFamilies().includes(ntStrikeFamily) && !/[^ -~\u00a0-\u00ff\u2026]/.test(text)
    readonly property bool useXpStrike: useNtStrike && isXpClassic
    // At 120 DPI Windows 2000 puts the flag two pixels further in than XP Classic, the text a third
    // pixel after it, and a second pixel of face after the text.
    readonly property bool use2000Strike: useNtStrike && !isXpClassic
    readonly property string tahoma2000Family: "Chicago95 Windows 2000 Tahoma"
    // GDI grid-fits the imported Tahoma Bold at 96 DPI; the 120 DPI strikes are already whole pixels.
    readonly property bool gridFitsTahoma: nativeStartFont === "Tahoma" || nativeStartFont === tahoma2000Family
    readonly property string nativeStartFont: {
        if (useNtStrike)
            return ntStrikeFamily;
        if (isXpClassic)
            return Qt.fontFamilies().includes("Tahoma") ? "Tahoma" : "";
        if (look === "2000" && pixelScale === 1)
            return Qt.fontFamilies().includes(tahoma2000Family) ? tahoma2000Family : "";
        if ((pixelScale !== 1.25 && pixelScale !== 1) || (look !== "1995" && look !== "1998"))
            return "";
        const family = "Chicago95 Windows " + look.slice(2) + (pixelScale === 1 ? "" : " 120 DPI");
        return Qt.fontFamilies().includes(family) ? family : "";
    }
    // At 120 DPI the XP Classic button is 26 pixels tall, one shorter than the Windows 2000 bevel.
    readonly property real buttonHeight: isXpClassic && pixelScale === 1.25 ? 22 - 1 / pixelScale : 22
    // The native 120 DPI taskbar leaves two full pixels below these bevels.
    readonly property real bottomCorrection: win95DeviceGrid || usesWin98Inset ? 1 / pixelScale : bevel === "2000" ? (Math.round(2 * pixelScale) - Math.floor(2 * pixelScale)) / pixelScale : 0
    readonly property int logoSize: 16

    readonly property real contentX: use2000Strike ? 2 + 2 / pixelScale : isXpClassic ? 2 : 4
    // XP Classic at 96 DPI, measured on the guest: the caption two pixels after the flag and a pixel higher.
    readonly property bool xpClassic96: isXpClassic && pixelScale === 1 && nativeStartFont !== ""
    readonly property real trailingFace: useNtStrike ? 1 - label.leftPadding + (use2000Strike ? 1 / pixelScale : 0) : bevel !== "2000" ? 0 : xpClassic96 ? 1 : isXpClassic ? -2 : 1
    // The text's advance runs 3px past its last stroke: the original's face before the bevel.
    implicitWidth: contentX + content.implicitWidth + (label.visible ? 0 : 3) + 2 + trailingFace + (win95DeviceGrid ? -1 / pixelScale : (usesWin98Inset || pixelScale === 1 && bevel !== "2000") && nativeStartFont ? 2 : 0)
    implicitHeight: buttonHeight

    Item {
        id: buttonFace
        // At 120 DPI the Windows 98 bevel sits one pixel inside its slot and leaves three pixels at the other end.
        readonly property real line: button.win95DeviceGrid || button.usesWin98Inset || button.useNtStrike ? 1 / button.pixelScale : 1
        x: button.usesWin98Inset || button.win95DeviceGrid || button.useNtStrike ? 1 / button.pixelScale : 0
        y: button.height - height + button.bottomCorrection
        width: button.width - ((button.usesWin98Inset ? 4 : button.useNtStrike ? 2 : 0) / button.pixelScale)
        height: button.buttonHeight

        Rectangle {
            anchors.fill: parent
            color: button.face
        }
        // Outer ring: white and dark raised, dark and white held; inner ring: light and shadow, swapped
        // when held. The dark lines own the top-right and bottom-left corners.
        Rectangle {
            x: 0
            y: 0
            width: parent.width - buttonFace.line
            height: buttonFace.line
            color: button.held ? button.dark : "#ffffff"
        }
        Rectangle {
            x: 0
            y: 0
            width: buttonFace.line
            height: parent.height - buttonFace.line
            color: button.held ? button.dark : "#ffffff"
        }
        Rectangle {
            x: 0
            y: parent.height - buttonFace.line
            width: parent.width
            height: buttonFace.line
            color: button.held ? "#ffffff" : button.dark
        }
        Rectangle {
            x: parent.width - buttonFace.line
            y: 0
            width: buttonFace.line
            height: parent.height
            color: button.held ? "#ffffff" : button.dark
        }
        Rectangle {
            x: buttonFace.line
            y: buttonFace.line
            width: parent.width - 3 * buttonFace.line
            height: buttonFace.line
            color: button.held ? button.shadow : button.win95DeviceGrid ? button.face : button.light
        }
        Rectangle {
            x: buttonFace.line
            y: buttonFace.line
            width: buttonFace.line
            height: parent.height - 3 * buttonFace.line
            color: button.held ? button.shadow : button.win95DeviceGrid ? button.face : button.light
        }
        Rectangle {
            x: buttonFace.line
            y: parent.height - 2 * buttonFace.line
            width: parent.width - 2 * buttonFace.line
            height: buttonFace.line
            color: button.held ? button.light : button.shadow
        }
        Rectangle {
            x: parent.width - 2 * buttonFace.line
            y: buttonFace.line
            width: buttonFace.line
            height: parent.height - 2 * buttonFace.line
            color: button.held ? button.light : button.shadow
        }

        Shape {
            id: focusOutline
            anchors.fill: parent
            visible: button.held && (button.look === "1995" || button.look === "1998")
            readonly property real pixel: 1 / button.pixelScale
            readonly property real inset: 3.5 * pixel
            ShapePath {
                strokeWidth: focusOutline.pixel
                strokeColor: button.textColor
                fillColor: "transparent"
                strokeStyle: ShapePath.DashLine
                capStyle: ShapePath.FlatCap
                dashPattern: [1, 1]
                dashOffset: 1.5
                startX: focusOutline.inset
                startY: focusOutline.inset
                PathLine {
                    x: focusOutline.width - focusOutline.inset
                    y: focusOutline.inset
                }
                PathLine {
                    x: focusOutline.width - focusOutline.inset
                    y: focusOutline.height - focusOutline.inset
                }
                PathLine {
                    x: focusOutline.inset
                    y: focusOutline.height - focusOutline.inset
                }
                PathLine {
                    x: focusOutline.inset
                    y: focusOutline.inset
                }
            }
        }

        RowLayout {
            id: content
            spacing: button.use2000Strike ? 2 + 1 / button.pixelScale : button.useXpStrike || button.xpClassic96 ? 2 : button.isXpClassic ? 4 : 3
            // Whole pixels: a half-pixel offset would resample the pixel-art logo.
            readonly property real pressOffset: button.held ? (button.useNtStrike ? 1 / button.pixelScale : 1) : 0
            x: button.contentX - (button.win95DeviceGrid || button.useNtStrike ? buttonFace.x : 0) + pressOffset
            y: Math.round((parent.height - height) / 2) + pressOffset

            Image {
                id: logoImage
                visible: button.logoSource.toString() !== ""
                readonly property bool win98Flag: button.usesWin98Inset && button.logoSource.toString() === Qt.resolvedUrl("../images/logo-flag-16.png").toString()
                readonly property bool xpFlag: button.isXpClassic && button.pixelScale === 1.25 && button.logoSource.toString() === Qt.resolvedUrl("../images/logo-xp-16.png").toString()
                // Explorer dithers the flag and its shadow against the classic face in 16-bit colour.
                readonly property bool nativeXpFace: xpFlag && Qt.colorEqual(button.face, "#d4d0c8")
                // At 96 DPI Explorer blends the flag's soft edge into the classic face: the guest's pixels hold only there.
                readonly property bool nativeXpFace96: button.xpClassic96 && Qt.colorEqual(button.face, "#d4d0c8") && button.logoSource.toString() === Qt.resolvedUrl("../images/logo-xp-16.png").toString()
                // Explorer XORs the flag's trail onto the face: the 120 DPI capture holds only for the default face.
                readonly property bool native2000Flag: button.use2000Strike && Qt.colorEqual(button.face, "#d4d0c8") && button.logoSource.toString() === Qt.resolvedUrl("../images/logo-flag-16.png").toString()
                source: nativeXpFace96 ? Qt.resolvedUrl("../images/logo-xp-16-classic-face.png") : native2000Flag ? Qt.resolvedUrl("../images/logo-flag-2000-20-rgb565.png") : nativeXpFace ? Qt.resolvedUrl("../images/logo-xp-20-rgb565.png") : xpFlag ? Qt.resolvedUrl("../images/logo-xp-20.png") : win98Flag ? Qt.resolvedUrl("../images/logo-flag-win98-20.png") : button.logoSource
                // Align the native frame to the physical grid inside the centered row.
                transform: Translate {
                    x: logoImage.win98Flag ? -1 / button.pixelScale : 0
                    y: logoImage.native2000Flag ? 0.375 / button.pixelScale : logoImage.nativeXpFace || logoImage.win98Flag ? -0.5 / button.pixelScale : logoImage.xpFlag ? -2 / button.pixelScale : button.pixelScale === 1.25 && (button.win95DeviceGrid || button.look === "2000") ? -0.125 / button.pixelScale : 0
                }
                Layout.preferredWidth: button.logoSize
                Layout.preferredHeight: button.logoSize
                // Pixel art (PNG) loads at its own size and is drawn unscaled when it is 16px, like the
                // flag; vector logos are rasterised at twice the size and drawn smooth.
                readonly property bool pixelArt: String(button.logoSource).endsWith(".png")
                sourceSize: pixelArt ? undefined : Qt.size(button.logoSize * 2, button.logoSize * 2)
                fillMode: Image.PreserveAspectFit
                smooth: !pixelArt
                cache: false  // the logo file can be replaced by the user; always read the current one
            }
            Text {
                id: label
                visible: button.text !== ""
                text: button.text
                font.family: button.nativeStartFont || "MS W98 UI"
                font.bold: true
                font.pixelSize: 11
                font.letterSpacing: button.nativeStartFont ? 0 : 0.5
                leftPadding: button.useNtStrike ? 0.3 : (button.win95DeviceGrid || button.usesWin98Inset) && button.nativeStartFont ? 0.125 : 0
                font.hintingPreference: button.gridFitsTahoma ? Font.PreferFullHinting : button.nativeStartFont ? Font.PreferNoHinting : Font.PreferDefaultHinting
                transform: Translate {
                    x: button.nativeStartFont && !button.isXpClassic ? (button.usesWin98Inset ? -2 : -1) / button.pixelScale : 0
                    y: button.use2000Strike ? 0.25 / button.pixelScale : button.useXpStrike ? -0.75 / button.pixelScale : button.nativeStartFont && (!button.isXpClassic || button.xpClassic96) ? -1 / button.pixelScale : 0
                }
                color: button.textColor
                // A pixel font: drawn without smoothing, like the original's text.
                renderType: Text.NativeRendering
                antialiasing: button.smoothText
            }
        }

        // DrawFocusRect inverts what it crosses: on Windows 95 and 98 three of its dots fall on the flag's black foot.
        Repeater {
            model: focusOutline.visible && ["1995", "1998"].includes(button.look) && button.pixelScale === 1 && String(button.logoSource).endsWith("/logo-flag-16.png") ? 3 : 0
            Rectangle {
                required property int index
                x: 7 + 2 * index
                y: 18
                width: 1
                height: 1
                color: button.face
            }
        }
    }
}
