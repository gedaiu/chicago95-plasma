import QtQuick 2.15

// Classic two-pixel bevel. "raised" for buttons, "window" for window frames (light outside, white
// inside), "sunken" for text fields, "pressed" for a button held down; isDefault adds the black outline
// of the default button. The 2000 login style uses 2000's greys: light is the face itself, and the
// shadows are #808080 and #404040 instead of a derived grey and black.
Rectangle {
    id: bevel
    property string style: "raised"
    property bool isDefault: false
    // Nothing drawn: another look's dress stands in (the Luna dialog XP keeps on its sign-in screen).
    property bool bare: false
    // A disabled text box: the face inside, where an enabled one is the scheme's base.
    property bool dimmed: false
    // Face from the colour scheme ("Apply Plasma Settings" in System Settings > Login Screen copies it
    // to the login screen); light and shadow derive from it as #DFDFDF and #808080 do from #C0C0C0.
    SystemPalette {
        id: scheme
        colorGroup: SystemPalette.Active
    }
    // qmllint disable unqualified
    // "config" is the SDDM theme configuration, injected by the greeter; the lock screen sets modern itself.
    property bool modern: typeof config !== "undefined" && config.loginStyle === "2000"
    // qmllint enable unqualified
    property color face: scheme.window
    readonly property color white: "#ffffff"
    readonly property color light: modern ? face : Qt.rgba(Math.floor((face.r * 255 + 255) / 2) / 255, Math.floor((face.g * 255 + 255) / 2) / 255, Math.floor((face.b * 255 + 255) / 2) / 255, 1)
    readonly property color shadow: modern ? "#808080" : Qt.darker(face, 1.5)  // two thirds of the face
    readonly property color dark: modern ? "#404040" : "#000000"
    readonly property bool sunken: style === "sunken" || style === "pressed"
    property real edge: 1
    // A held button is dark outside, a text field is grey outside; both are white at the bottom right.
    readonly property color outerTopLeft: style === "pressed" ? dark : sunken ? shadow : style === "window" ? light : white
    readonly property color innerTopLeft: style === "pressed" ? shadow : sunken ? dark : style === "window" ? white : light

    color: bare ? "transparent" : style === "sunken" && edge === 1 && !dimmed ? scheme.base : face

    Item {
        id: grid
        visible: !bevel.bare
        // Lay out the bevel in whole device pixels. Rounding each nested logical
        // rectangle independently doubles some borders at 125 percent scale.
        width: bevel.edge === 1 ? bevel.width : Math.round(bevel.width / bevel.edge)
        height: bevel.edge === 1 ? bevel.height : Math.round(bevel.height / bevel.edge)
        transformOrigin: Item.TopLeft
        scale: bevel.edge
        readonly property int inset: bevel.isDefault ? 1 : 0
        Rectangle {
            visible: bevel.isDefault
            anchors.fill: parent
            color: "transparent"
            border.width: 1
            border.color: "#000000"
        }
        Item {
            x: grid.inset
            y: grid.inset
            width: grid.width - 2 * grid.inset
            height: grid.height - 2 * grid.inset
            Rectangle {
                visible: bevel.style === "sunken" && bevel.edge !== 1
                x: 2
                y: 2
                width: Math.max(0, parent.width - 4)
                height: Math.max(0, parent.height - 4)
                color: scheme.base
            }

            Rectangle {
                x: 0
                y: 0
                width: parent.width - 1
                height: 1
                color: bevel.outerTopLeft
            }
            Rectangle {
                x: 0
                y: 0
                width: 1
                height: parent.height - 1
                color: bevel.outerTopLeft
            }
            Rectangle {
                x: 0
                y: parent.height - 1
                width: parent.width
                height: 1
                color: bevel.sunken ? bevel.white : bevel.dark
            }
            Rectangle {
                x: parent.width - 1
                y: 0
                width: 1
                height: parent.height
                color: bevel.sunken ? bevel.white : bevel.dark
            }

            Rectangle {
                x: 1
                y: 1
                width: parent.width - 3
                height: 1
                color: bevel.innerTopLeft
            }
            Rectangle {
                x: 1
                y: 1
                width: 1
                height: parent.height - 3
                color: bevel.innerTopLeft
            }
            Rectangle {
                x: 1
                y: parent.height - 2
                width: parent.width - 2
                height: 1
                color: bevel.sunken ? bevel.light : bevel.shadow
            }
            Rectangle {
                x: parent.width - 2
                y: 1
                width: 1
                height: parent.height - 2
                color: bevel.sunken ? bevel.light : bevel.shadow
            }
        }
    }
}
