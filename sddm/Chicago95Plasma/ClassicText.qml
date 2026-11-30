import QtQuick 2.15

// The classic dialogs' 8pt UI text. The login sets the family to the font it ships beside the theme, since the
// greeter cannot see the user's fonts; the lock screen runs as the user and finds it installed.
Text {
    property string family: "MS W98 UI"
    readonly property bool native9x: family.startsWith("Chicago95 Windows 9")
    readonly property bool strike: native9x || family.endsWith("Unlock Dialog")
    readonly property bool monochrome: strike || family.includes("Tahoma")
    font.family: family
    font.pixelSize: family.endsWith("120 DPI") ? 14 : 11
    font.letterSpacing: family.endsWith("120 DPI") ? -0.1 : 0
    font.hintingPreference: strike ? Font.PreferNoHinting : monochrome ? Font.PreferFullHinting : Font.PreferDefaultHinting
    renderType: monochrome ? Text.NativeRendering : Text.QtRendering
    antialiasing: !monochrome
    color: "#000000"
}
