import QtQuick 2.15

// A sunken one-line text box. accepted is Return or Enter.
Bevel {
    id: field
    property alias text: input.text
    property alias echoMode: input.echoMode
    property alias input: input
    property string family: "MS W98 UI"
    property bool lockEntry: false
    property int arrowSpace: 0  // room on the right for a dropdown arrow button
    signal accepted
    style: "sunken"
    width: 170
    height: 21
    TextInput {
        id: input
        anchors.fill: parent
        anchors.leftMargin: field.family.endsWith("Unlock Dialog") ? 5 : native9x ? 3 : 4
        anchors.rightMargin: 4 + field.arrowSpace
        readonly property bool largeLock: field.lockEntry && field.family.endsWith("120 DPI")
        anchors.topMargin: largeLock ? -4 : native9x ? -2 : 0
        anchors.bottomMargin: native9x ? 2 : 0
        verticalAlignment: TextInput.AlignVCenter
        font.family: field.family
        font.pixelSize: field.family.endsWith("120 DPI") ? 14 : 11
        readonly property bool native9x: field.family.startsWith("Chicago95 Windows 9")
        font.hintingPreference: (native9x || field.family.endsWith("Unlock Dialog")) ? Font.PreferNoHinting : Font.PreferDefaultHinting
        renderType: (native9x || field.family.endsWith("Unlock Dialog") || field.family.includes("Tahoma")) ? TextInput.NativeRendering : TextInput.QtRendering
        antialiasing: !native9x && !field.family.endsWith("Unlock Dialog") && !field.family.includes("Tahoma")
        cursorDelegate: native9x || (field.lockEntry && field.family.endsWith("Unlock Dialog")) ? classicCursor : null
        color: "#000000"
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
        Item {
            id: caret
            property bool lit: true
            readonly property bool nt: !input.native9x
            width: nt ? field.edge : 1
            height: input.largeLock ? 16 : 13
            Rectangle {
                visible: input.cursorVisible && caret.lit
                y: field.lockEntry ? 0 : -1
                width: caret.nt ? 1 : caret.width
                height: caret.nt ? 16 : input.largeLock ? 16 : caret.height
                transformOrigin: Item.TopLeft
                scale: caret.nt ? field.edge : 1
                color: "black"
            }
            Timer {
                id: blink
                interval: Math.max(1, Qt.styleHints.cursorFlashTime / 2)
                running: input.cursorVisible && Qt.styleHints.cursorFlashTime > 0
                repeat: true
                onTriggered: caret.lit = !caret.lit
            }
            Connections {
                target: input
                function onCursorPositionChanged() {
                    caret.lit = true;
                    if (blink.running)
                        blink.restart();
                }
                function onCursorVisibleChanged() {
                    caret.lit = true;
                }
            }
        }
    }
}
