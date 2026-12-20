import QtQuick 2.15
import "../../../runtime/luna/lockscreen"

LunaLockScreen {
    property bool selectAccount: false
    onSelectAccountChanged: if (selectAccount)
        welcome.openLockedAccount(userName, "")
    width: 800
    height: 600
    authenticator: lockAuthenticator
    userName: "Administrator"
    onPasswordEntered: password => lockAuthenticator.respond(password)
}
