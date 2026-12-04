import QtQuick
import "classicFonts.js" as ClassicFonts

Text {
    property string look: "1995"
    property string formattedTime
    property bool luna: false
    readonly property string nativeFont: ClassicFonts.nativeFamily(look,
        Window.window?.devicePixelRatio ?? Screen.devicePixelRatio, Qt.fontFamilies())

    // The imported Classic faces place their baseline two rows lower in Qt.
    y: luna ? 8 : (look === "2001" ? 8 : 9) - (nativeFont ? 2 : 0)
    // Some locales insert a narrow no-break space before the time suffix.
    text: formattedTime.replace(/[\u00a0\u202f]/g, " ")
    font.family: luna ? "Tahoma" : nativeFont || "MS W98 UI"
    font.pixelSize: 11
    // The fallback bitmap face has narrower advances than the Windows fonts.
    font.letterSpacing: !luna && !nativeFont ? 0.6 : 0
    font.wordSpacing: !luna && (!nativeFont || look === "2000" || look === "2001") ? -1 : 0
    renderType: luna ? Text.QtRendering : Text.NativeRendering
}
