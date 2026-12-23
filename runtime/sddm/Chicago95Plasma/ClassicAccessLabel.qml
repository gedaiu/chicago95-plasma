import QtQuick 2.15

// A field's label with its access key underlined, as Windows shows it once the keyboard is in use.
ClassicText {
    id: label
    property real hair: 1
    property real underlineWidth: 0
    property bool underlined: true
    property real underlineX: -hair
    // Below the baseline. The lock screen's labels sit half a screen pixel off the grid.
    property real underlineDrop: hair / 2
    property alias sequence: shortcut.sequence
    property alias shortcutEnabled: shortcut.enabled
    // A disabled label: its white twin a pixel down and right, as Windows embosses greyed text but not its underline.
    property bool embossed: false
    signal activated
    ClassicText {
        visible: label.embossed
        x: label.hair
        y: label.hair
        z: -1
        width: label.width
        text: label.text
        family: label.family
        color: "#ffffff"
    }
    Rectangle {
        visible: label.underlined
        x: label.underlineX
        y: label.baselineOffset + label.underlineDrop
        width: label.underlineWidth
        height: label.hair
        color: label.color
    }
    Shortcut {
        id: shortcut
        onActivated: label.activated()
    }
}
