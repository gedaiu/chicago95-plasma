/*
 * The Windows XP lock screen: the Welcome screen (luna/sddm/LunaLogin.qml) with the locked user as its only tile
 * and "Type your password". The lock screen's own code keeps the authenticator; this file only reports the typed
 * password through passwordEntered and clears the field when the authenticator says the password was wrong.
 * Installed as lockscreen/luna/lockscreen next to lockscreen/luna/sddm, qml and images.
 */
import QtQuick 2.15
import "../sddm"

Item {
    id: root

    property string userName
    property url userPicture
    property var authenticator: null
    property real configuredScale: 0
    property bool shuttingDown: false

    function focusPassword() {
        if (welcome.selectedName)
            welcome.openLockedAccount(userName, "");
        else
            root.forceActiveFocus();
    }

    focus: true
    Keys.onPressed: event => {
        if (welcome.selectedName || event.modifiers & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier))
            return;
        const activate = event.key === Qt.Key_Return || event.key === Qt.Key_Enter || event.key === Qt.Key_Tab;
        if (activate || (event.text.length && event.text >= " ")) {
            welcome.openLockedAccount(root.userName, activate ? "" : event.text);
            event.accepted = true;
        }
    }

    signal passwordEntered(string password)
    signal suspendRequested

    readonly property alias welcome: welcome
    readonly property int interactiveFailure: 0

    QtObject {
        id: greeter
        signal loginFailed
        property bool canSuspend: true
        function login(name, password, sessionIndex) {
            root.passwordEntered(password);
        }
        function suspend() {
            root.suspendRequested();
        }
        function powerOff() {
        }
        function reboot() {
        }
    }

    ListModel {
        id: users
        ListElement {
            name: ""
            realName: ""
            icon: ""
        }
    }
    ListModel {
        id: sessions
        ListElement {
            name: "Plasma"
        }
    }

    onUserNameChanged: users.set(0, {
        "name": userName,
        "realName": userName
    })
    onUserPictureChanged: users.setProperty(0, "icon", userPicture.toString())

    Connections {
        target: root.authenticator
        function onFailed(kind) {
            if (kind === root.interactiveFailure)
                greeter.loginFailed();
        }
    }

    LunaLogin {
        id: welcome
        anchors.fill: parent
        greeter: greeter
        users: users
        sessions: sessions
        selectedName: ""
        sessionIndex: 0
        shuttingDown: root.shuttingDown
        displayScale: root.configuredScale % 1 && Screen.devicePixelRatio % 1 === 0 ? root.configuredScale : Screen.devicePixelRatio
        locked: true
    }
}
