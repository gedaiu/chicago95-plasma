import QtQuick 2.15

// A sunken one-line text box. accepted is Return or Enter.
Bevel {
    id: field
    property alias text: input.text
    property alias echoMode: input.echoMode
    property alias passwordCharacter: input.passwordCharacter
    property alias input: input
    property string family: "MS W98 UI"
    property bool lockEntry: false
    property int arrowSpace: 0  // room on the right for a dropdown arrow button
    property real textRise: 0
    readonly property real defaultTextInset: family.endsWith("Unlock Dialog") ? 5 : family.startsWith("Chicago95 Windows 9") ? 3 : 4
    property real textInset: defaultTextInset
    // Room inside the clip for a first glyph that starts left of its origin.
    property real textOverhang: 0
    property color dimmedText: shadow
    signal accepted
    style: "sunken"
    width: 170
    height: 21
    TextInput {
        id: input
        anchors.fill: parent
        anchors.leftMargin: field.textInset - field.textOverhang
        leftPadding: field.textOverhang
        anchors.rightMargin: 4 + field.arrowSpace
        readonly property bool largeLock: field.lockEntry && field.family.endsWith("120 DPI")
        anchors.topMargin: largeLock ? -4 : native9x ? -2 : 0
        anchors.bottomMargin: (native9x ? 2 : 0) + field.textRise
        verticalAlignment: TextInput.AlignVCenter
        font.family: field.family
        font.pixelSize: field.family.endsWith("120 DPI") ? 14 : 11
        readonly property bool native9x: field.family.startsWith("Chicago95 Windows 9")
        // Qt Quick smooths a field's text whatever it is told: only a font of whole pixels stays sharp.
        readonly property bool strike: native9x || field.family.endsWith("Unlock Dialog") || field.family.endsWith("Tahoma 96 DPI")
        font.hintingPreference: strike ? Font.PreferNoHinting : field.family.includes("Tahoma") ? Font.PreferFullHinting : Font.PreferDefaultHinting
        renderType: strike || field.family.includes("Tahoma") ? TextInput.NativeRendering : TextInput.QtRendering
        antialiasing: !strike && !field.family.includes("Tahoma")
        cursorDelegate: native9x || (field.lockEntry && field.family.endsWith("Unlock Dialog")) ? classicCursor : null
        color: field.dimmed ? field.dimmedText : "#000000"
        selectionColor: "#000080"
        selectedTextColor: "#ffffff"
        selectByMouse: true
        clip: true
        passwordCharacter: "*"
        Keys.onReturnPressed: field.accepted()
        Keys.onEnterPressed: field.accepted()
    }
    Component {
        id: classicCursor
        BlinkingCaret {
            id: caret
            entry: input
            readonly property bool nt: !input.native9x
            width: nt ? field.edge : 1
            height: input.largeLock ? 16 : 13
            Rectangle {
                visible: input.cursorVisible && caret.lit
                y: field.lockEntry || input.native9x ? 0 : -1
                width: caret.nt ? 1 : caret.width
                height: caret.nt ? 16 : input.largeLock ? 16 : caret.height
                transformOrigin: Item.TopLeft
                scale: caret.nt ? field.edge : 1
                color: "black"
            }
        }
    }
}
