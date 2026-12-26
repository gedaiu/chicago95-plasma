import QtQuick
import org.kde.ksvg as KSvg
import org.kde.kirigami as Kirigami

// One task button as the originals draw it (tests/test_plasma_taskbar_reference.py): the Plasma
// style's task frame ("normal" raised, "focus" sunken with the checkerboard), 22px tall at the bottom
// of its applet; the window's icon 16px at 4,3 and its title from 23px (22px on 2000, where Tahoma has no blank
// column before its capitals; 25px on XP Classic), both a pixel lower while pressed (not further right); the active window's title bold.
Item {
    id: task
    property alias text: label.text
    property var icon
    property bool hovered: false
    property bool pressed
    property string bevel: "1995"
    property string look: "1995"
    property color textColor: Kirigami.Theme.textColor
    property int referenceDpi: 96
    property bool smoothText: false
    readonly property bool win9x120: referenceDpi === 120 && (look === "1995" || look === "1998")
    readonly property real pixelScale: Window.window?.devicePixelRatio ?? Screen.devicePixelRatio
    readonly property bool win9xGrid96: pixelScale === 1 && (look === "1995" || look === "1998")
    readonly property bool ntClassic: look === "2000" || look === "2001"
    readonly property bool classicGrid: pixelScale === 1.25 && (win9x120 || (ntClassic && referenceDpi === 120))
    readonly property bool ntGrid: classicGrid && ntClassic
    // XP's checkerboard starts on the pressed face's first row, without 2000's white line.
    readonly property bool xpGrid96: pixelScale === 1 && look === "2001"
    readonly property bool ntFace: ntGrid || xpGrid96
    readonly property bool win98Grid: classicGrid && look === "1998"
    readonly property real pixel: 1 / pixelScale
    readonly property string strikeFamily: "Chicago95 Windows " + (look === "2000" ? "2000" : "XP") + " Taskbar 120 DPI"
    readonly property bool hasTaskStrike: ntGrid && Qt.fontFamilies().includes(strikeFamily)
    // Use the full Tahoma font for titles that need shaping or glyphs outside the imported strike.
    readonly property bool useStrike: hasTaskStrike && pressed && !/[^ -~\u00a0-\u00ff\u2026]/.test(text)
    readonly property string nativeFont: {
        if (useStrike)
            return strikeFamily;
        if (ntClassic) {
            const family = look === "2001" ? "Tahoma" : "Chicago95 Windows 2000 Tahoma";
            return Qt.fontFamilies().includes(family) ? family : "";
        }
        if (!win9xGrid96 && !(win9x120 && pixelScale === 1.25))
            return "";
        const family = "Chicago95 Windows " + look.slice(-2) + (win9xGrid96 ? "" : " 120 DPI");
        return Qt.fontFamilies().includes(family) ? family : "";
    }

    readonly property real buttonHeight: ntGrid && look === "2001" ? 22 - pixel : 22
    // The button's left edge in the taskbar's window.
    property real windowLeft: 0
    readonly property bool shiftsChecker: win9xGrid96 && pressed && Math.abs(Math.round(windowLeft)) % 2 === 1
    readonly property real iconLeft: xpGrid96 ? 5 : win98Grid || (ntGrid && look === "2000") ? 4 * pixel : 4
    readonly property real iconTop: win98Grid || ntGrid ? 3 - pixel : 3
    readonly property int labelLeft: look === "2001" ? (ntGrid ? 24 : 25) : bevel === "2000" ? 22 : 23
    readonly property real labelTop: ntGrid ? 6 - (look === "2000" ? pixel : 2 * pixel) : 6
    // Account for the baseline phase of the 33-device-pixel panel at 120 DPI.
    readonly property real labelPhase: classicGrid && look !== "2001" ? 0.5 : 0
    readonly property real labelRight: ntGrid ? 2 * pixel : 4
    readonly property int shift: pressed ? 1 : 0

    Item {
        id: surface
        readonly property bool nativePressed: (task.classicGrid || task.xpGrid96) && task.pressed
        y: task.height - task.buttonHeight + (task.classicGrid ? task.pixel : 0)
        width: task.width
        height: task.buttonHeight
        KSvg.FrameSvgItem {
            anchors.fill: parent
            visible: !surface.nativePressed
            imagePath: "widgets/tasks"
            prefix: task.pressed ? (task.win9x120 ? "focus-solid" : "focus") : "normal"
        }
        // Windows 95 and 98 align the checkerboard to the screen, not to the button.
        Item {
            visible: task.shiftsChecker
            x: 2
            width: parent.width - 4
            height: parent.height
            clip: true
            KSvg.FrameSvgItem {
                x: -3
                width: surface.width + 2
                height: surface.height
                imagePath: "widgets/tasks"
                prefix: "focus"
            }
        }
        Rectangle {
            anchors.fill: parent
            visible: surface.nativePressed
            color: "#ffffff"
            Rectangle {
                width: parent.width - task.pixel
                height: parent.height - task.pixel
                color: task.ntFace ? "#404040" : "#000000"
            }
            Rectangle {
                anchors.fill: parent
                anchors.margins: task.pixel
                color: task.ntFace ? "#d4d0c8" : "#c0c0c0"
            }
            Rectangle {
                x: task.pixel
                y: task.pixel
                width: parent.width - 3 * task.pixel
                height: parent.height - 3 * task.pixel
                color: "#808080"
            }
            Rectangle {
                anchors.fill: parent
                anchors.margins: 2 * task.pixel
                color: "#ffffff"
                Image {
                    anchors.fill: parent
                    source: task.ntFace ? "../images/task-checker.svg" : ""
                    // The drawing is 10 device pixels at 120 DPI's 8 units.
                    sourceSize: task.xpGrid96 ? Qt.size(10, 10) : undefined
                    fillMode: Image.Tile
                    horizontalAlignment: Image.AlignLeft
                    verticalAlignment: Image.AlignTop
                    smooth: false
                }
                Rectangle {
                    visible: task.ntFace && task.look === "2000"
                    width: parent.width
                    height: task.pixel
                    color: "white"
                }
            }
        }

        PixelAlignedIcon {
            desiredX: task.iconLeft
            desiredY: task.iconTop + task.shift
            width: 16
            height: 16
            source: task.icon
        }
        Text {
            id: label
            readonly property real inset: task.labelLeft + (task.nativeFont && !task.win9xGrid96 ? (task.ntClassic && task.pixelScale === 1 ? task.pixel : -task.pixel) : 0)
            // The Windows 98 bitmap caption starts 28 physical pixels inside the button.
            x: task.useStrike ? inset + task.pixel : task.win98Grid && task.nativeFont ? Math.round(inset * task.pixelScale) * task.pixel : inset
            y: task.labelTop + task.shift - task.labelPhase - (task.useStrike ? task.pixel : task.nativeFont ? 2 * task.pixel : 0)
            width: Math.max(0, parent.width - x - task.labelRight)
            leftPadding: task.nativeFont ? -0.125 : 0
            font.family: task.nativeFont || "MS W98 UI"
            font.pixelSize: 11
            font.bold: task.pressed
            font.hintingPreference: task.nativeFont ? (task.ntClassic && !task.useStrike ? Font.PreferFullHinting : Font.PreferNoHinting) : Font.PreferDefaultHinting
            color: task.textColor
            elide: Text.ElideRight
            renderType: Text.NativeRendering
            antialiasing: task.smoothText
        }
    }
}
