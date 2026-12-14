import QtQuick 2.15

// The 120 DPI strikes of the edition's Tahoma that Setup builds beside this file (setup/make_nt_dialog_fonts.py).
// family and messageFamily stay empty until the fonts are loaded.
Item {
    id: fonts
    property bool active: false
    readonly property string family: active && regular.status === FontLoader.Ready ? regular.name : ""
    readonly property string messageFamily: active && message.status === FontLoader.Ready ? message.name : ""
    FontLoader {
        id: regular
        source: fonts.active ? "Dialog120-Regular.ttf" : ""
    }
    FontLoader {
        source: fonts.active ? "Dialog120-Bold.ttf" : ""
    }
    FontLoader {
        id: message
        source: fonts.active ? "Dialog120-Message.ttf" : ""
    }
}
