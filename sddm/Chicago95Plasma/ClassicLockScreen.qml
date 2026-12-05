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
    property var authenticator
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
    FontLoader {
        id: dialogRegular
        source: root.useStrike ? "Dialog120-Regular.ttf" : ""
    }
    FontLoader {
        source: root.useStrike ? "Dialog120-Bold.ttf" : ""
    }
    FontLoader {
        id: messageFont
        source: root.useStrike ? "Dialog120-Message.ttf" : ""
    }
    readonly property string messageFamily: useStrike && messageFont.status === FontLoader.Ready ? messageFont.name : fontFamily
    readonly property string fontFamily: useStrike && dialogRegular.status === FontLoader.Ready ? dialogRegular.name : xpClassic ? (Qt.fontFamilies().includes("Tahoma") ? "Tahoma" : "Liberation Sans") : modern ? (Qt.fontFamilies().includes("Chicago95 Windows 2000 Tahoma") ? "Chicago95 Windows 2000 Tahoma" : "Tahoma") : large9x ? "Chicago95 Windows 98 120 DPI" : "Chicago95 Windows 95"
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
        anchors.verticalCenterOffset: root.modern ? -root.height / 8 - 0.4 : 0
        width: root.modern ? 388.8 : root.large9x ? 380 : 287
        height: root.modern ? 261.6 : root.large9x ? 126 : 103
        scale: root.dialogScale
        style: "window"

        readonly property real fieldX: root.modern ? 129.6 : root.large9x ? 17 : 14
        readonly property real passwordY: root.modern ? 190.4 : root.large9x ? 65 : 53

        ClassicTitleBar {
            modern: root.modern
            highColorScale: root.modern ? root.screenScale : 0
            gradientSource: root.gradientSource
            x: root.modern ? 2.4 : 3
            y: root.modern ? 2.4 : 3
            width: parent.width - (root.modern ? 4.8 : 6)
            height: root.large9x ? 23 : root.modern ? 18.4 : 18
            captionInset: root.modern ? 1.8 : 2
            captionColor: message.visible ? root.faceColor : "white"
            title: root.title
            family: root.fontFamily
            pinned: root.modern ? (message.visible ? "#808080,#c0c0c0" : "#0a246a,#a6caf0") : message.visible ? "#808080" : "#000080"
        }

        Rectangle {
            id: banner
            color: root.xpClassic ? "#5a7edc" : root.faceColor
            visible: root.modern && !!root.bannerSource.toString()
            x: 2.4
            y: 21.6
            width: dialog.width - 4.8
            height: 61.6
            readonly property real artScale: Math.min(root.pixelScale, height / 77)
            Image {
                id: logo
                x: root.xpClassic ? Math.floor((banner.width - width) * root.screenScale / 2) / root.screenScale : 0
                width: Math.min(banner.width, 413 * banner.artScale)
                height: banner.height - 5 * banner.artScale
                source: root.bannerSource
                sourceClipRect: Qt.rect(0, 0, 413, 72)
                smooth: false
            }
            Image {
                visible: !root.xpClassic
                width: logo.x
                height: logo.height
                source: root.bannerSource
                sourceClipRect: Qt.rect(0, 0, 1, 72)
                smooth: false
            }
            Image {
                visible: !root.xpClassic
                x: logo.x + logo.width
                width: parent.width - x
                height: logo.height
                source: root.bannerSource
                sourceClipRect: Qt.rect(412, 0, 1, 72)
                smooth: false
            }
            Image {
                y: logo.height
                width: parent.width
                height: banner.height - y
                source: root.bannerSource
                sourceClipRect: Qt.rect(0, 72, 413, 5)
                smooth: false
            }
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
            x: 20.8
            y: 94.4
            width: 32 * root.pixelScale
            height: width
            source: "UnlockComputer.png"
            smooth: false
        }

        ClassicText {
            id: promptText
            family: root.fontFamily
            x: root.modern ? (root.useStrike ? 70 : 69) : dialog.fieldX
            y: root.modern ? 95 : root.large9x ? 41 : 33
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
            y: promptText.y + 22.4
            width: promptText.width
            lineHeight: root.useStrike ? 12.8 : 1
            lineHeightMode: root.useStrike ? Text.FixedHeight : Text.ProportionalHeight
            wrapMode: Text.WordWrap
            text: "Only " + root.lockedAccount + " or an administrator can unlock this computer."
        }

        ClassicText {
            family: root.fontFamily
            visible: root.modern
            x: promptText.x
            anchors.verticalCenterOffset: root.useStrike ? -0.8 : 0
            anchors.verticalCenter: userField.verticalCenter
            text: "User name:"
            Rectangle {
                x: -0.8
                width: 6.4
                height: root.pixelScale
                y: parent.baselineOffset + 0.4
                color: parent.color
            }
            Shortcut {
                sequence: "Alt+U"
                enabled: root.modern && dialog.enabled
                onActivated: userField.input.forceActiveFocus()
            }
        }

        ClassicField {
            id: userField
            edge: root.modern ? root.pixelScale : 1
            face: root.faceColor
            visible: root.modern
            modern: root.modern
            family: root.fontFamily
            x: dialog.fieldX
            y: 163.2
            width: 176.8
            height: 19.2
            text: root.userName
            input.readOnly: true
            input.activeFocusOnTab: false
        }

        ClassicText {
            family: root.fontFamily
            x: promptText.x
            anchors.verticalCenterOffset: root.useStrike ? 0.8 : 0
            visible: root.modern
            anchors.verticalCenter: passwordField.verticalCenter
            text: "Password:"
            Rectangle {
                x: -0.8
                width: 5.6
                height: root.pixelScale
                y: parent.baselineOffset + 0.4
                color: parent.color
            }
            Shortcut {
                sequence: "Alt+P"
                enabled: root.modern && dialog.enabled
                onActivated: root.focusPassword()
            }
        }

        ClassicField {
            id: passwordField
            edge: root.modern ? root.pixelScale : 1
            face: root.faceColor
            objectName: "lockPassword"
            lockEntry: true
            modern: root.modern
            family: root.fontFamily
            x: dialog.fieldX
            y: dialog.passwordY
            width: root.modern ? 176.8 : root.large9x ? 196 : 147
            height: root.modern ? 19.2 : root.large9x ? 28 : 23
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
            x: root.modern ? dialog.width - 157.6 : dialog.width - (root.large9x ? 117 : 89)
            y: root.modern ? 225.6 : root.large9x ? 41 : 33
            width: root.modern ? 70.4 : root.large9x ? 100 : 75
            height: root.modern ? 22.4 : root.large9x ? 28 : 23
            captionOffset: root.modern || root.large9x ? 0 : -1
            captionXOffset: root.large9x ? 1 : 0
            label: "OK"
            onClicked: root.unlock()
        }

        ClassicButton {
            edge: root.modern ? root.pixelScale : 1
            face: root.faceColor
            objectName: "lockCancel"
            modern: root.modern
            family: root.fontFamily
            x: dialog.width - (root.modern ? 82.4 : root.large9x ? 117 : 89)
            y: root.modern ? 225.6 : root.large9x ? 77 : 63
            width: root.modern ? 70.4 : root.large9x ? 100 : 75
            height: root.modern ? 22.4 : root.large9x ? 28 : 23
            enabled: !root.modern
            captionOffset: root.modern || root.large9x ? 0 : -1
            captionXOffset: root.useStrike ? 0.8 : 0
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
        anchors.horizontalCenterOffset: root.modern && parent.width >= 638 ? 3.2 : root.modern ? 0 : (root.large9x ? 3 : 4) * root.dialogScale
        anchors.verticalCenterOffset: root.xpClassic ? 20 : root.modern ? 8.8 : (root.large9x ? 11 : 9) * root.dialogScale
        width: root.modern ? Math.min(617.6, parent.width - 20) : Math.min(root.large9x ? 366 : 368, parent.width / root.dialogScale - 10)
        height: root.modern ? Math.max(116, messageText.y + messageText.implicitHeight + 46) : root.large9x ? 138 : 119
        scale: root.dialogScale
        style: "window"

        function close() {
            visible = false;
            root.clear();
        }

        ClassicTitleBar {
            modern: root.modern
            highColorScale: root.modern ? root.screenScale : 0
            gradientSource: root.gradientSource
            x: root.modern ? 2.4 : 3
            y: root.modern ? 2.4 : 3
            width: parent.width - (root.modern ? 4.8 : 6)
            family: root.fontFamily
            height: root.large9x ? 23 : 18
            buttonReserve: root.modern ? 20 : 0
            captionInset: root.modern ? 1.8 : root.large9x ? 2.5 : 2
            title: root.modern ? "Computer Locked." : "Passwords"
            pinned: root.modern ? "#0a246a,#a6caf0" : "#000080"
        }

        ClassicButton {
            edge: root.modern ? root.pixelScale : 1
            face: root.faceColor
            modern: root.modern
            family: root.fontFamily
            x: message.width - (root.large9x ? 26 : root.modern ? 20.8 : 21)
            y: root.modern ? 4 : 5
            width: root.modern ? 16.8 : root.large9x ? 21 : 16
            height: root.modern ? 14.8 : root.large9x ? 19 : 14
            enabled: root.modern
            largeGlyph: root.modern || root.large9x
            glyphScale: root.modern ? 0.8 : 1
            glyph: root.modern ? "CaptionClose120.svg" : root.large9x ? "CaptionClose120Disabled.svg" : "CaptionCloseDisabled.svg"
            onClicked: message.close()
        }

        Image {
            x: root.modern ? 13.6 : root.large9x ? 17 : 14
            y: root.modern ? 33.6 : root.large9x ? 41 : 33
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
            x: root.modern ? 60.8 - leftPadding : root.large9x ? 69.5 : 62
            y: root.modern ? 33.6 : root.large9x ? 41 : 42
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
            anchors.horizontalCenterOffset: root.modern ? -0.8 : 0
            y: root.modern ? Math.max(77.6, messageText.y + messageText.implicitHeight + 9) : message.height - (root.large9x ? 45 : 37)
            width: root.modern ? 80 : root.large9x ? 100 : 75
            height: root.modern ? 24 : root.large9x ? 28 : 23
            captionOffset: root.modern || root.large9x ? 0 : -1
            captionXOffset: root.large9x ? 1.5 : 0
            label: "OK"
            onClicked: message.close()
            Keys.onEnterPressed: message.close()
        }
    }
}
