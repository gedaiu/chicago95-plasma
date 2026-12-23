import QtQuick 2.15

// Luna's flat text box: white inside one line of its border blue.
Rectangle {
    z: -1
    color: enabled ? "#ffffff" : "#ece9d8"
    border.width: 1
    border.color: "#7f9db9"
}
