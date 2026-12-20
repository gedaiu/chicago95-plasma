import QtQuick 2.15

// A text cursor delegate's blink: lit goes on and off, and comes back on whenever the cursor moves.
Item {
    id: caret
    required property Item entry
    property bool lit: true
    Timer {
        id: blink
        interval: Math.max(1, Qt.styleHints.cursorFlashTime / 2)
        running: caret.entry.cursorVisible && Qt.styleHints.cursorFlashTime > 0
        repeat: true
        onTriggered: caret.lit = !caret.lit
    }
    Connections {
        target: caret.entry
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
