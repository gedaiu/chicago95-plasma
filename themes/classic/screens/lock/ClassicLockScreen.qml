pragma ComponentBehavior: Bound
import QtQuick 2.15

/*
 * The classic lock screen, drawn with the log on dialog's parts on the desktop colour and shown from the start:
 * 9x locks with the screen saver's password box, 2000 and XP Classic with Unlock Computer. A wrong password brings up a message
 * box over it. The lock screen's own code keeps the authenticator; this file only reports the typed password
 * through passwordEntered. Installed as lockscreen/classic next to the lock screen's own files.
 */
Rectangle {
    id: root

    property string userName
    property var authenticator: null
    property bool modern: false
    property bool xpClassic: false
    property string fullName
    property string hostName
    property url bannerSource
    property color desktopColor: modern ? "#3A6EA5" : "#000000"
    readonly property int interactiveFailure: 0
    // The session's sizes are already multiplied by the screen's scale; a classic pixel is drawn as that scale
    // rounded to whole screen pixels, so its lines stay crisp, as Winamp's Double Size does.
    property real configuredScale: 0
    // Some greeters expose the integer backing scale even on a fractional output.
    property real screenScale: configuredScale % 1 && Screen.devicePixelRatio % 1 === 0 ? configuredScale : Screen.devicePixelRatio
    property color faceColor: modern ? "#d4d0c8" : "#c0c0c0"
    readonly property real pixelScale: Math.max(1, Math.round(screenScale)) / screenScale
    readonly property real dialogScale: modern ? 1 : pixelScale
    readonly property string title: modern ? "Unlock Computer" : "Windows Screen Saver"
    readonly property bool large9x: !modern && screenScale >= 1.2 && screenScale < 1.5
    property bool dialogFonts: false
    property url gradientSource
    readonly property bool useStrike: modern && dialogFonts && screenScale === 1.25
    // The NT dialog is laid out in dialog units: its 96 DPI pixels are not the 120 DPI ones scaled.
    readonly property bool native96: modern && screenScale === 1

    function nt(at96, at120) {
        return native96 ? at96 : at120;
    }
    NtDialogFonts {
        id: strikes
        active: root.useStrike
    }
    readonly property string messageFamily: strikes.messageFamily || fontFamily
    readonly property string fontFamily: strikes.family || (xpClassic ? (Qt.fontFamilies().includes("Tahoma") ? "Tahoma" : "Liberation Sans") : modern ? (Qt.fontFamilies().includes("Chicago95 Windows 2000 Tahoma") ? "Chicago95 Windows 2000 Tahoma" : "Tahoma") : large9x ? "Chicago95 Windows 98 120 DPI" : "Chicago95 Windows 95")
    readonly property string lockedAccount: userName ? (hostName ? hostName + "\\" + userName + (!xpClassic && fullName ? " (" + fullName + ")" : "") : userName) : "the user who locked it"

    signal passwordEntered(string password)

    color: desktopColor

    function unlock() {
        root.passwordEntered(passwordField.text);
    }

    function focusPassword() {
        passwordField.input.forceActiveFocus();
    }

    function clear() {
        passwordField.text = "";
        focusPassword();
    }

    Connections {
        target: root.authenticator
        function onFailed(kind) {
            if (kind !== root.interactiveFailure)
                return;
            passwordField.text = "";
            message.visible = true;
            messageOk.forceActiveFocus();
        }
    }

    Component.onCompleted: focusPassword()

    Bevel {
        id: dialog
        edge: root.modern ? root.pixelScale : 1
        face: root.faceColor
        objectName: "lockDialog"
        modern: root.modern
        enabled: !message.visible
        anchors.centerIn: parent
        anchors.alignWhenCentered: !root.modern
        // Windows places the odd-sized dialog on the whole pixel before the centre.
        anchors.horizontalCenterOffset: root.nt(-0.5, 0)
        anchors.verticalCenterOffset: root.modern ? -root.height / 8 + root.nt(4.5, -0.4) : 0
        width: root.modern ? root.nt(417, 388.8) : root.large9x ? 380 : 287
        height: root.modern ? root.nt(279, 261.6) : root.large9x ? 126 : 103
        scale: root.dialogScale
        style: "window"

        readonly property real fieldX: root.modern ? root.nt(140, 129.6) : root.large9x ? 17 : 14
        readonly property real passwordY: root.modern ? root.nt(208, 190.4) : root.large9x ? 65 : 53

        ClassicTitleBar {
            modern: root.modern
            // The 96 DPI guest shows true colour; the 120 DPI one dithers its gradient to high colour.
            highColorScale: root.modern && !root.native96 ? root.screenScale : 0
            truncatedGradient: root.native96
            gradientSource: root.gradientSource
            x: root.modern ? root.nt(3, 2.4) : 3
            y: root.modern ? root.nt(3, 2.4) : 3
            width: parent.width - (root.modern ? root.nt(6, 4.8) : 6)
            height: root.large9x ? 23 : root.modern ? root.nt(18, 18.4) : 18
            captionInset: root.modern ? root.nt(2, 1.8) : 2
            captionColor: message.visible ? root.faceColor : "white"
            title: root.title
            family: root.fontFamily
            pinned: root.modern ? (message.visible ? "#808080,#c0c0c0" : "#0a246a,#a6caf0") : message.visible ? "#808080" : "#000080"
        }

        ClassicBanner {
            color: root.xpClassic ? "#5a7edc" : root.faceColor
            visible: root.modern && !!root.bannerSource.toString()
            x: root.nt(3, 2.4)
            y: root.nt(22, 21.6)
            width: dialog.width - root.nt(6, 4.8)
            height: root.nt(77, 61.6)
            source: root.bannerSource
            centred: root.xpClassic
            hair: root.pixelScale
            screenScale: root.screenScale
        }

        ClassicButton {
            edge: root.modern ? root.pixelScale : 1
            face: root.faceColor
            visible: !root.modern
            modern: root.modern
            x: parent.width - (root.large9x ? 26 : 21)
            y: 5
            width: root.large9x ? 21 : 16
            height: root.large9x ? 19 : 14
            largeGlyph: root.large9x
            glyph: root.large9x ? "CaptionClose120.svg" : "CaptionClose.svg"
            onClicked: root.clear()
        }

        Image {
            visible: root.modern
            x: root.nt(23, 20.8)
            y: root.nt(110, 94.4)
            width: 32 * root.pixelScale
            height: width
            source: "UnlockComputer.png"
            smooth: false
        }

        ClassicText {
            id: promptText
            family: root.fontFamily
            x: root.modern ? (root.useStrike ? 70 : root.nt(75, 69)) : dialog.fieldX
            y: root.modern ? root.nt(110, 95) : root.large9x ? 41 : 33
            width: dialog.width - x - (root.modern ? 12 : 90)
            wrapMode: Text.WordWrap
            lineHeight: 1.0
            text: root.modern ? "This computer is in use and has been locked." : "Type your screen saver password:"
            TextMetrics {
                id: mnemonic
                font: promptText.font
                text: "T"
            }
            Rectangle {
                visible: !root.modern
                y: root.large9x ? 14 : 12
                width: root.large9x ? 9 : Math.round(mnemonic.advanceWidth)
                height: 1
                color: promptText.color
            }
            Shortcut {
                sequence: "Alt+T"
                enabled: !root.modern && dialog.enabled
                onActivated: root.focusPassword()
            }
        }

        ClassicText {
            visible: root.modern
            family: root.fontFamily
            x: promptText.x
            y: promptText.y + root.nt(23, 22.4)
            width: promptText.width
            lineHeight: root.useStrike ? 12.8 : 1
            lineHeightMode: root.useStrike ? Text.FixedHeight : Text.ProportionalHeight
            wrapMode: Text.WordWrap
            text: "Only " + root.lockedAccount + " or an administrator can unlock this computer."
        }

        ClassicAccessLabel {
            family: root.fontFamily
            visible: root.modern
            x: promptText.x
            anchors.verticalCenterOffset: root.useStrike ? -0.8 : root.nt(-1, 0)
            anchors.verticalCenter: userField.verticalCenter
            text: "User name:"
            hair: root.pixelScale
            underlineX: root.nt(0, -hair)
            underlineWidth: root.nt(7, 6.4)
            underlineDrop: root.nt(1, hair / 2)
            sequence: "Alt+U"
            shortcutEnabled: root.modern && dialog.enabled
            onActivated: userField.input.forceActiveFocus()
        }

        ClassicField {
            id: userField
            edge: root.modern ? root.pixelScale : 1
            face: root.faceColor
            visible: root.modern
            modern: root.modern
            family: root.fontFamily
            textInset: root.nt(6, defaultTextInset)
            textRise: root.nt(2, 0)
            x: dialog.fieldX
            y: root.nt(180, 163.2)
            width: root.nt(189, 176.8)
            height: root.nt(20, 19.2)
            text: root.userName
            input.readOnly: true
            input.activeFocusOnTab: false
        }

        ClassicAccessLabel {
            family: root.fontFamily
            x: promptText.x
            anchors.verticalCenterOffset: root.useStrike ? 0.8 : 0
            visible: root.modern
            anchors.verticalCenter: passwordField.verticalCenter
            text: "Password:"
            hair: root.pixelScale
            underlineX: root.nt(0, -hair)
            underlineWidth: root.nt(6, 5.6)
            underlineDrop: root.nt(1, hair / 2)
            sequence: "Alt+P"
            shortcutEnabled: root.modern && dialog.enabled
            onActivated: root.focusPassword()
        }

        ClassicField {
            id: passwordField
            edge: root.modern ? root.pixelScale : 1
            face: root.faceColor
            objectName: "lockPassword"
            lockEntry: true
            modern: root.modern
            family: root.fontFamily
            textInset: root.nt(6, defaultTextInset)
            textRise: root.nt(2, 0)
            x: dialog.fieldX
            y: dialog.passwordY
            width: root.modern ? root.nt(189, 176.8) : root.large9x ? 196 : 147
            height: root.modern ? root.nt(20, 19.2) : root.large9x ? 28 : 23
            echoMode: TextInput.Password
            input.passwordCharacter: root.xpClassic ? "\u25cf" : "*"
            onAccepted: root.unlock()
        }

        ClassicButton {
            edge: root.modern ? root.pixelScale : 1
            face: root.faceColor
            objectName: "lockOk"
            modern: root.modern
            family: root.fontFamily
            isDefault: !root.modern || activeFocus
            x: root.modern ? dialog.width - root.nt(169, 157.6) : dialog.width - (root.large9x ? 117 : 89)
            y: root.modern ? root.nt(242, 225.6) : root.large9x ? 41 : 33
            width: root.modern ? root.nt(75, 70.4) : root.large9x ? 100 : 75
            height: root.modern ? root.nt(23, 22.4) : root.large9x ? 28 : 23
            captionOffset: root.modern && !root.native96 || root.large9x ? 0 : -1
            captionXOffset: root.large9x ? 1 : root.nt(-1, 0)
            label: "OK"
            onClicked: root.unlock()
        }

        ClassicButton {
            edge: root.modern ? root.pixelScale : 1
            face: root.faceColor
            objectName: "lockCancel"
            modern: root.modern
            family: root.fontFamily
            x: dialog.width - (root.modern ? root.nt(88, 82.4) : root.large9x ? 117 : 89)
            y: root.modern ? root.nt(242, 225.6) : root.large9x ? 77 : 63
            width: root.modern ? root.nt(75, 70.4) : root.large9x ? 100 : 75
            height: root.modern ? root.nt(23, 22.4) : root.large9x ? 28 : 23
            enabled: !root.modern
            captionOffset: root.modern && !root.native96 || root.large9x ? 0 : -1
            captionXOffset: root.useStrike ? 0.8 : root.nt(-1, 0)
            disabledShadowX: root.nt(1, edge / 2)
            label: "Cancel"
            onClicked: root.clear()
        }
    }

    Bevel {
        id: message
        edge: root.modern ? root.pixelScale : 1
        face: root.faceColor
        objectName: "lockMessage"
        modern: root.modern
        visible: false
        z: 10
        anchors.centerIn: parent
        anchors.alignWhenCentered: !root.modern
        anchors.horizontalCenterOffset: root.modern && parent.width >= 638 ? root.nt(2.5, 3.2) : root.modern ? 0 : (root.large9x ? 3 : 4) * root.dialogScale
        anchors.verticalCenterOffset: root.xpClassic ? root.nt(21.5, 20) : root.modern ? root.nt(7.5, 8.8) : (root.large9x ? 11 : 9) * root.dialogScale
        width: root.modern ? Math.min(root.nt(615, 617.6), parent.width - 20) : Math.min(root.large9x ? 366 : 368, parent.width / root.dialogScale - 10)
        height: root.modern ? Math.max(root.nt(119, 116), messageText.y + messageText.implicitHeight + root.nt(55, 46)) : root.large9x ? 138 : 119
        scale: root.dialogScale
        style: "window"

        function close() {
            visible = false;
            root.clear();
        }

        ClassicTitleBar {
            modern: root.modern
            highColorScale: root.modern && !root.native96 ? root.screenScale : 0
            truncatedGradient: root.native96
            gradientSource: root.gradientSource
            x: root.modern ? root.nt(3, 2.4) : 3
            y: root.modern ? root.nt(3, 2.4) : 3
            width: parent.width - (root.modern ? root.nt(6, 4.8) : 6)
            family: root.fontFamily
            height: root.large9x ? 23 : 18
            buttonReserve: root.modern ? 20 : 0
            captionInset: root.modern ? root.nt(2, 1.8) : root.large9x ? 2.5 : 2
            title: root.modern ? "Computer Locked." : "Passwords"
            pinned: root.modern ? "#0a246a,#a6caf0" : "#000080"
        }

        ClassicButton {
            edge: root.modern ? root.pixelScale : 1
            face: root.faceColor
            modern: root.modern
            family: root.fontFamily
            x: message.width - (root.large9x ? 26 : root.modern ? root.nt(21, 20.8) : 21)
            y: root.modern ? root.nt(5, 4) : 5
            width: root.modern ? root.nt(16, 16.8) : root.large9x ? 21 : 16
            height: root.modern ? root.nt(14, 14.8) : root.large9x ? 19 : 14
            enabled: root.modern
            largeGlyph: root.modern && !root.native96 || root.large9x
            glyphScale: root.modern ? root.nt(1, 0.8) : 1
            glyph: root.native96 ? "CaptionClose.svg" : root.modern ? "CaptionClose120.svg" : root.large9x ? "CaptionClose120Disabled.svg" : "CaptionCloseDisabled.svg"
            onClicked: message.close()
        }

        Image {
            x: root.modern ? root.nt(14, 13.6) : root.large9x ? 17 : 14
            y: root.modern ? root.nt(33, 33.6) : root.large9x ? 41 : 33
            width: root.modern ? 32 * root.pixelScale : 32
            height: width
            source: root.xpClassic ? "LockErrorXp.png" : root.modern ? "LockError2000.png" : "Warning9x.png"
            smooth: false
        }

        ClassicText {
            id: messageText
            family: root.messageFamily
            clip: root.useStrike
            bottomPadding: root.useStrike ? 0.8 : 0
            leftPadding: root.useStrike ? 0.8 : 0
            x: root.modern ? root.nt(65, 60.8) - leftPadding : root.large9x ? 69.5 : 62
            y: root.modern ? root.nt(37, 33.6) : root.large9x ? 41 : 42
            lineHeight: root.useStrike ? 13.6 : root.large9x ? 16 : 1
            lineHeightMode: root.useStrike || root.large9x ? Text.FixedHeight : Text.ProportionalHeight
            width: message.width - x - (root.modern ? 12 : 6)
            wrapMode: Text.WordWrap
            text: root.modern ? "The password is incorrect.  Please retype your password.  Letters in passwords must be typed using the correct case." + (root.xpClassic ? "" : "  Make sure that Caps Lock is not accidentally on.") : "The password that you typed is not correct. Try typing it again."
        }

        ClassicButton {
            id: messageOk
            edge: root.modern ? root.pixelScale : 1
            face: root.faceColor
            objectName: "lockMessageOk"
            modern: root.modern
            family: root.messageFamily
            isDefault: true
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.horizontalCenterOffset: root.modern ? root.nt(0, -0.8) : 0
            y: root.modern ? Math.max(root.nt(82, 77.6), messageText.y + messageText.implicitHeight + root.nt(18, 9)) : message.height - (root.large9x ? 45 : 37)
            width: root.modern ? root.nt(75, 80) : root.large9x ? 100 : 75
            height: root.modern ? root.nt(23, 24) : root.large9x ? 28 : 23
            captionOffset: root.modern && !root.native96 || root.large9x ? 0 : -1
            captionXOffset: root.large9x ? 1.5 : 0
            label: "OK"
            onClicked: message.close()
            Keys.onEnterPressed: message.close()
        }
    }
}
