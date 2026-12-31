/*
 * The Windows XP "Welcome" screen at 800x600, the layout measured from tests/references/xplogin.png.
 *
 * Fitted gradients. The screenshot is JPEG-like quantised, so every profile was averaged over text-free
 * columns or rows, smoothed with a 3-sample moving average, and reduced to the fewest linear stops that stay
 * within 12 per channel of that average (positions are fractions of the 800px width or the 424px middle band):
 *
 *   top rule rows 78 and 79         columns 0..799 of each row, 4 stops each (max deviation 6.0 and 6.0)
 *   bottom rule rows 504 and 505    columns 0..799 of each row, 6 stops each (max deviation 8.0 and 9.0)
 *   bottom band                     rows 562..574 averaged, columns 0..799, 2 stops (max deviation 1.0)
 *   divider                         column 398, rows 80..503, 3 stops (max deviation 7.0)
 *   glow                            white alpha over the sky, rows 80..329, columns 0..299: the centre (60, 120)
 *                                   minimises the residual of the radial profile, which is a straight ramp from
 *                                   alpha 0.38 at the centre to 0 at radius 165, 2 stops (max deviation 6.5 along row 100, 7.5 down column 60)
 */
pragma ComponentBehavior: Bound
import QtQuick 2.15
import QtQuick.Shapes 1.15
import QtQuick.Window
import Qt.labs.folderlistmodel 2.15
import "../qml"

Item {
    id: root
    objectName: "lunaWelcome"

    property var greeter: null
    property var users: null
    property var sessions: null
    property var theme: ({})
    property var keyboardState: null
    property bool shuttingDown: false
    property string shutdownStatus: "Windows is shutting down..."
    // After log on (luna/splash/LunaWelcome.qml): the chosen user's tile says this, the rest is put away.
    property string loadingStatus: ""
    readonly property bool loggingOn: loadingStatus !== ""
    property bool locked: false
    // Preview models may supply loggedIn. Live status comes from logind, not lastUser.
    readonly property var loggedOnUsers: sessionStatus.item ? sessionStatus.item.users : ({})
    Loader {
        id: sessionStatus
        active: !root.theme.previewMode && !root.loggingOn && !root.shuttingDown
        source: "ActiveSessions.qml"
    }
    property string family: "Trebuchet MS"
    readonly property string panelFamily: locked ? "Tahoma" : family

    readonly property real unit: 1
    property real displayScale: Screen.devicePixelRatio
    readonly property bool layoutAt120Dpi: displayScale === 1.25
    // GDI's own spacing at 96 DPI, which the guest's captures show, is wider than the outlines'.
    readonly property bool lockedAt96Dpi: locked && displayScale === 1
    readonly property bool statusAt96Dpi: (locked || shuttingDown) && displayScale === 1
    // An automatic log-on has no account to show: the page says "welcome" alone.
    readonly property bool plainWelcome: loggingOn && selectedName === ""
    readonly property real firstRuleHeight: Math.floor(unit * displayScale) / displayScale
    readonly property real secondRuleHeight: Math.round(2 * unit * displayScale) / displayScale - firstRuleHeight
    readonly property real topBandHeight: Math.floor(78 * unit * displayScale) / displayScale
    readonly property real middleBandTop: topBandHeight + firstRuleHeight + secondRuleHeight
    // The SP3 120-DPI footer, including its three device-pixel accent, occupies 122 device rows.
    readonly property real bottomBandTop: height - (layoutAt120Dpi ? 122 / displayScale : 96 * unit)
    readonly property real middleCenterY: (middleBandTop + bottomBandTop) / 2
    readonly property real dividerX: width / 2 - (locked && layoutAt120Dpi ? 40 : 2) * unit
    readonly property color skyBlue: "#5a7edc"
    readonly property color bandBlue: "#00309c"

    property string selectedName: users && userRepeater.count === 1 ? users.lastUser : ""
    property int sessionIndex: sessions ? Math.max(0, sessions.lastIndex) : 0
    property int failureCount: 0
    property string message: ""
    onSelectedNameChanged: message = ""
    readonly property var sessionNames: namesOf(sessionRepeater)

    function namesOf(repeater) {
        const names = [];
        for (let index = 0; index < repeater.count; index++)
            names.push(repeater.itemAt(index).label);
        return names;
    }

    // XP hands each account without its own picture one of its stock pictures, no two alike while there are enough.
    FolderListModel {
        id: stockPictures
        folder: Qt.resolvedUrl("../images/account-pictures")
        nameFilters: ["*.png", "*.jpg", "*.jpeg", "*.bmp", "*.svg"]
        showDirs: false
    }
    readonly property var stockPictureOrder: shuffled(stockPictures.count)

    function shuffled(count) {
        const order = Array.from({
            length: count
        }, (_, index) => index);
        for (let index = count - 1; index > 0; index--) {
            const other = Math.floor(Math.random() * (index + 1));
            [order[index], order[other]] = [order[other], order[index]];
        }
        return order;
    }

    // SDDM fills in its own generic face for an account without one; that is not the user's picture.
    function ownPicture(icon) {
        return !!icon && !String(icon).endsWith("/faces/.face.icon");
    }

    function pictureFor(icon, index) {
        if (ownPicture(icon))
            return icon;
        const count = stockPictureOrder.length;
        return count === 0 ? "" : stockPictures.get(stockPictureOrder[index % count], "fileUrl");
    }

    function openLockedAccount(name, firstCharacter) {
        if (!locked || !name || accountTiles.count !== 1)
            return;
        selectedName = name;
        accountTiles.itemAt(0).enterPassword(firstCharacter);
    }

    function logIn(userName, password) {
        message = "";
        greeter.login(userName, password, sessionIndex);
    }

    Connections {
        target: root.greeter
        ignoreUnknownSignals: true
        function onLoginSucceeded() {
            root.loadingStatus = "Loading your personal settings...";
        }
        function onLoginFailed() {
            root.loadingStatus = "";
            root.message = "The password is incorrect. Try again.";
            root.failureCount++;
        }
    }

    Repeater {
        id: sessionRepeater
        model: root.sessions
        delegate: Item {
            id: sessionEntry
            required property var model
            readonly property string label: model.name
        }
    }

    Rectangle {
        anchors.fill: parent
        color: root.skyBlue
    }

    Item {
        id: middleBand
        y: root.middleBandTop
        width: parent.width
        height: root.bottomBandTop - y
        clip: true
        Image {
            z: -1
            width: 219 * root.unit
            height: 207 * root.unit
            source: "../images/welcome-glow.svg"
        }
    }

    Rectangle {
        id: divider
        visible: !root.shuttingDown && !root.plainWelcome
        x: root.dividerX
        y: root.middleBandTop
        width: Math.max(1, root.unit)
        height: root.bottomBandTop - y
        gradient: Gradient {
            GradientStop {
                position: 0
                color: "#5a7edc"
            }
            GradientStop {
                position: 0.1816
                color: "#6e90e3"
            }
            GradientStop {
                position: 0.4079
                color: "#8daaec"
            }
            GradientStop {
                position: 0.5397
                color: "#91aeee"
            }
            GradientStop {
                position: 0.7171
                color: "#7f9ee8"
            }
            GradientStop {
                position: 0.9586
                color: "#5d81dd"
            }
            GradientStop {
                position: 1
                color: "#5a7edc"
            }
        }
    }

    Item {
        width: parent.width
        height: root.middleBandTop
        clip: true

        Rectangle {
            width: parent.width
            height: root.topBandHeight
            color: root.bandBlue
        }
        Rectangle {
            y: root.topBandHeight
            width: parent.width
            height: root.firstRuleHeight
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop {
                    position: 0
                    color: "#466dcd"
                }
                GradientStop {
                    position: 0.0015
                    color: "#5076d4"
                }
                GradientStop {
                    position: 0.0396
                    color: "#5d81d9"
                }
                GradientStop {
                    position: 0.1235
                    color: "#8faceb"
                }
                GradientStop {
                    position: 0.1724
                    color: "#aec7f5"
                }
                GradientStop {
                    position: 0.2183
                    color: "#c2d9fd"
                }
                GradientStop {
                    position: 0.272
                    color: "#c8deff"
                }
                GradientStop {
                    position: 0.4097
                    color: "#bdd5fc"
                }
                GradientStop {
                    position: 0.6323
                    color: "#95b1ee"
                }
                GradientStop {
                    position: 0.897
                    color: "#5d82db"
                }
                GradientStop {
                    position: 0.9282
                    color: "#587dd7"
                }
                GradientStop {
                    position: 0.9985
                    color: "#5076d4"
                }
                GradientStop {
                    position: 1
                    color: "#456dcd"
                }
            }
        }
        Rectangle {
            y: root.topBandHeight + root.firstRuleHeight
            width: parent.width
            height: root.secondRuleHeight
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop {
                    position: 0
                    color: "#5a7edc"
                }
                GradientStop {
                    position: 0.0542
                    color: "#6e90e2"
                }
                GradientStop {
                    position: 0.1841
                    color: "#b8d0fa"
                }
                GradientStop {
                    position: 0.2368
                    color: "#c7ddff"
                }
                GradientStop {
                    position: 0.3569
                    color: "#c3dafd"
                }
                GradientStop {
                    position: 0.5454
                    color: "#a8c2f5"
                }
                GradientStop {
                    position: 0.8784
                    color: "#688ae0"
                }
                GradientStop {
                    position: 1
                    color: "#5a7edc"
                }
            }
        }
    }

    Rectangle {
        id: bottomBand
        y: root.bottomBandTop
        width: parent.width
        height: parent.height - y
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop {
                position: 0
                color: root.layoutAt120Dpi ? "#3c34b0" : "#3834ac"
            }
            GradientStop {
                position: 1
                color: root.layoutAt120Dpi ? "#03339f" : "#00309c"
            }
        }
    }
    HighColorGradient {
        y: bottomBand.y
        width: bottomBand.width
        // Extend the final brush tile to the bottom of the output.
        height: Math.ceil(bottomBand.height * pixelRatio / 4) * 4 / pixelRatio
        visible: root.locked && root.layoutAt120Dpi
        startColor: "#3934ad"
        endColor: "#00309c"
        pixelRatio: root.displayScale
        phaseX: 1
        phaseY: (Math.round(bottomBand.y * pixelRatio) + 1) % 4
    }

    Rectangle {
        y: root.bottomBandTop
        width: parent.width
        height: root.firstRuleHeight
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop {
                position: 0
                color: "#0c3ca1"
            }
            GradientStop {
                position: 0.0015
                color: "#06379d"
            }
            GradientStop {
                position: 0.0298
                color: "#183f95"
            }
            GradientStop {
                position: 0.0669
                color: "#3e4d85"
            }
            GradientStop {
                position: 0.1714
                color: "#c6834d"
            }
            GradientStop {
                position: 0.2104
                color: "#ea913e"
            }
            GradientStop {
                position: 0.2407
                color: "#f89737"
            }
            GradientStop {
                position: 0.3071
                color: "#f79637"
            }
            GradientStop {
                position: 0.4097
                color: "#e28d40"
            }
            GradientStop {
                position: 0.5249
                color: "#b87d51"
            }
            GradientStop {
                position: 0.8218
                color: "#364a87"
            }
            GradientStop {
                position: 0.9468
                color: "#0f3c98"
            }
            GradientStop {
                position: 0.9771
                color: "#09399b"
            }
            GradientStop {
                position: 0.978
                color: "#10409e"
            }
            GradientStop {
                position: 0.9839
                color: "#1643a1"
            }
            GradientStop {
                position: 0.9956
                color: "#1241a2"
            }
            GradientStop {
                position: 0.9985
                color: "#0d3ea0"
            }
            GradientStop {
                position: 1
                color: "#1c4ca9"
            }
        }
    }
    Rectangle {
        y: root.bottomBandTop + root.firstRuleHeight
        width: parent.width
        height: root.secondRuleHeight
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop {
                position: 0
                color: "#003399"
            }
            GradientStop {
                position: 0.0347
                color: "#193d8f"
            }
            GradientStop {
                position: 0.0796
                color: "#4d527a"
            }
            GradientStop {
                position: 0.1626
                color: "#be7f4e"
            }
            GradientStop {
                position: 0.2075
                color: "#ea913c"
            }
            GradientStop {
                position: 0.2407
                color: "#f99736"
            }
            GradientStop {
                position: 0.3159
                color: "#f69538"
            }
            GradientStop {
                position: 0.4253
                color: "#dd8b42"
            }
            GradientStop {
                position: 0.5659
                color: "#a87657"
            }
            GradientStop {
                position: 0.8267
                color: "#334785"
            }
            GradientStop {
                position: 0.9507
                color: "#0a3795"
            }
            GradientStop {
                position: 1
                color: "#003399"
            }
        }
    }

    XpWordmark {
        id: wordmark
        objectName: "loginWordmark"
        visible: !root.loggingOn && !nativeWordmark.visible
        x: root.shuttingDown ? root.width / 2 + 39 * root.unit : root.dividerX - 21 * root.unit - wordmark.inkWidth
        y: root.middleCenterY - 59 * root.unit
        unit: root.unit
        family: root.family
        // The branding Setup writes into theme.conf; the logo is a file next to the theme (brand-logo.*).
        name: root.theme.brandText || ""
        company: root.theme.company || ""
        edition: root.theme.brandText ? root.theme.edition || "" : ""
        logo: !root.theme.brandLogo ? "" : String(root.theme.brandLogo).indexOf("/") === 0 ? root.theme.brandLogo : Qt.resolvedUrl("../../" + root.theme.brandLogo)
    }

    // LOGONUI bitmap 123 is specified in physical pixels, including at 120 DPI.
    Image {
        id: nativeWordmark
        visible: (root.locked || root.shuttingDown) && !root.loggingOn && !wordmark.branded
        width: 137 / root.displayScale
        height: 86 / root.displayScale
        x: (root.shuttingDown ? root.width / 2 + 172 * root.unit : root.dividerX - 20 * root.unit) - width
        y: Math.round(root.middleCenterY * root.displayScale - height * root.displayScale / 2 - (root.statusAt96Dpi ? 21 : 26)) / root.displayScale
        source: "../images/welcome-wordmark.png"
        smooth: false
    }

    Text {
        objectName: "welcomeCaption"
        visible: root.loggingOn
        text: "welcome"
        x: root.plainWelcome ? root.width / 2 - 41 * root.unit : root.dividerX - 30 * root.unit - width
        y: root.middleCenterY + 16 * root.unit - baselineOffset
        color: "#eff7ff"
        font.family: "Arial"
        font.pixelSize: 48 * root.unit
        font.bold: true
        font.italic: true
        Text {
            z: -1
            x: 2 * root.unit
            y: 3 * root.unit
            text: parent.text
            color: "#3151b5"
            font: parent.font
        }
    }

    Text {
        objectName: "screenStatus"
        x: root.shuttingDown ? root.width / 2 + 151 * root.unit - width : root.locked ? root.dividerX - (root.lockedAt96Dpi ? 43 : 42) * root.unit - width : root.dividerX - 171.5 * root.unit - width / 2
        y: root.middleCenterY + ((root.locked || root.shuttingDown) && !root.statusAt96Dpi ? 34 : 44) * root.unit
        visible: !root.loggingOn
        text: root.shuttingDown ? root.shutdownStatus : root.locked && root.selectedName ? "To unlock, type your password" : "To begin, click your user name"
        color: "#ffffff"
        font.family: root.locked || root.shuttingDown ? "Arial" : root.family
        font.pixelSize: (root.shuttingDown || root.locked ? 18 : 16) * root.unit
        font.letterSpacing: root.statusAt96Dpi ? 0.45 : 0
    }

    Repeater {
        id: userRepeater
        model: root.shuttingDown ? null : root.users
        delegate: Item {
            id: userEntry
            required property var model
            readonly property string label: model.name
        }
    }

    Column {
        id: tiles
        visible: !root.shuttingDown
        readonly property real unit: root.unit
        x: root.dividerX + 27 * root.unit
        y: root.middleCenterY - height / 2 - (root.lockedAt96Dpi ? 4 : 4.5) * root.unit
        spacing: 10 * root.unit
        Repeater {
            id: accountTiles
            model: root.shuttingDown ? null : root.users
            delegate: LunaUserTile {
                id: userTile
                objectName: "userTile-" + model.name
                required property var model
                name: model.realName || model.name
                required property int index
                picture: root.pictureFor(model.icon, index)
                lockedAccount: root.locked
                selected: model.name === root.selectedName
                loggedIn: root.locked || !!root.loggedOnUsers[model.name] || (!!root.theme.previewMode && !!model.loggedIn)
                visible: !root.loggingOn || selected
                enabled: !root.loggingOn
                status: root.loadingStatus
                failureCount: root.failureCount
                family: root.panelFamily
                lockedAt96Dpi: root.lockedAt96Dpi
                onChosen: root.selectedName = model.name
                onPasswordAccepted: password => root.logIn(model.name, password)
            }
        }
    }

    Text {
        visible: !root.shuttingDown && !root.loggingOn && root.message !== ""
        x: tiles.x + 75 * root.unit
        y: tiles.y + tiles.height + 10 * root.unit
        text: root.message
        color: "#ffffff"
        font.family: root.family
        font.pixelSize: 11 * root.unit
    }
    Text {
        visible: !root.shuttingDown && !root.loggingOn && !!root.keyboardState && root.keyboardState.capsLock
        x: tiles.x + 75 * root.unit
        y: tiles.y + tiles.height + 26 * root.unit
        text: "Caps Lock is on"
        color: "#ffffff"
        font.family: root.family
        font.pixelSize: 11 * root.unit
    }

    Item {
        id: bottomContent
        visible: !root.shuttingDown && !root.loggingOn
        readonly property bool hasPowerActions: powerChoices.names.length > 0
        readonly property bool nativePicture: root.displayScale === 1
        y: root.bottomBandTop

        Rectangle {
            id: powerIcon
            visible: bottomContent.hasPowerActions && !root.locked && !bottomContent.nativePicture
            x: 25 * root.unit
            y: 23 * root.unit
            width: 22 * root.unit
            height: 22 * root.unit
            radius: 3 * root.unit
            border.width: root.unit
            border.color: "#ffffff"
            gradient: Gradient {
                GradientStop {
                    position: 0
                    color: "#e7785a"
                }
                GradientStop {
                    position: 1
                    color: "#ce441d"
                }
            }
            Shape {
                anchors.centerIn: parent
                width: 12 * root.unit
                height: 12 * root.unit
                ShapePath {
                    strokeColor: "#ffffff"
                    strokeWidth: 2 * root.unit
                    fillColor: "transparent"
                    capStyle: ShapePath.RoundCap
                    startX: 6 * root.unit
                    startY: 0
                    PathLine {
                        x: 6 * root.unit
                        y: 5 * root.unit
                    }
                }
                ShapePath {
                    strokeColor: "#ffffff"
                    strokeWidth: 2 * root.unit
                    fillColor: "transparent"
                    capStyle: ShapePath.RoundCap
                    startX: 3 * root.unit
                    startY: 2.5 * root.unit
                    PathArc {
                        x: 9 * root.unit
                        y: 2.5 * root.unit
                        radiusX: 5 * root.unit
                        radiusY: 5 * root.unit
                        useLargeArc: true
                        direction: PathArc.Counterclockwise
                    }
                }
            }
        }
        Image {
            visible: bottomContent.hasPowerActions && bottomContent.nativePicture
            x: 25
            y: 22
            smooth: false
            source: "../images/windows-xp-welcome-turn-off.png"
        }
        Image {
            visible: bottomContent.hasPowerActions && root.locked && !bottomContent.nativePicture
            x: 25 * root.unit
            y: 22 * root.unit
            width: 27 * root.unit
            height: 27 * root.unit
            source: "../images/welcome-turn-off.svg"
            sourceSize: Qt.size(width * root.displayScale, height * root.displayScale)
        }
        Text {
            id: turnOffLabel
            visible: bottomContent.hasPowerActions
            x: 55 * root.unit
            y: 23 * root.unit
            text: "Turn off computer"
            color: "#ffffff"
            font.family: root.panelFamily
            font.pixelSize: (root.locked ? 19 : 17) * root.unit
            font.letterSpacing: root.lockedAt96Dpi ? 0.3 : 0
        }
        MouseArea {
            enabled: bottomContent.hasPowerActions
            x: powerIcon.x
            y: powerIcon.y
            width: turnOffLabel.x + turnOffLabel.width - powerIcon.x
            height: powerIcon.height
            onClicked: powerChoices.visible = !powerChoices.visible
        }
        Text {
            x: root.width - 330 * root.unit
            y: (root.lockedAt96Dpi ? 21 : 23) * root.unit
            lineHeightMode: root.lockedAt96Dpi ? Text.FixedHeight : Text.ProportionalHeight
            lineHeight: root.lockedAt96Dpi ? 14 : 1.1
            visible: !root.locked || !root.selectedName
            text: "After you log on, you can add or change accounts.\nJust go to Control Panel and click User Accounts."
            color: "#ffffff"
            font.family: root.panelFamily
            font.pixelSize: (root.locked ? 12 : 11) * root.unit
            font.letterSpacing: root.lockedAt96Dpi ? 0.27 : 0
        }
        Text {
            id: sessionLink
            visible: !root.locked
            x: root.width - 330 * root.unit
            y: 75 * root.unit
            text: "Session: " + (root.sessionNames[root.sessionIndex] || "")
            color: "#c7ddff"
            font.family: root.family
            font.pixelSize: 10 * root.unit
            font.underline: true
            MouseArea {
                anchors.fill: parent
                onClicked: sessionChoices.visible = !sessionChoices.visible
            }
        }
    }

    component ChoiceList: Column {
        id: choiceList
        property var names: []
        signal picked(int index)
        visible: false
        Repeater {
            model: choiceList.names
            delegate: Rectangle {
                id: choice
                required property string modelData
                required property int index
                width: 150 * root.unit
                height: 22 * root.unit
                color: pick.containsMouse ? "#316ac5" : "#ece9d8"
                Text {
                    x: 8 * root.unit
                    anchors.verticalCenter: parent.verticalCenter
                    text: choice.modelData
                    color: pick.containsMouse ? "#ffffff" : "#000000"
                    font.family: root.family
                    font.pixelSize: 11 * root.unit
                }
                MouseArea {
                    id: pick
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: {
                        choiceList.visible = false;
                        choiceList.picked(choice.index);
                    }
                }
            }
        }
    }

    ChoiceList {
        id: powerChoices
        x: 25 * root.unit
        y: root.bottomBandTop - height - 4 * root.unit
        readonly property var actions: root.locked ? [] : [() => root.greeter.powerOff(), () => root.greeter.reboot()]
        names: (root.locked ? [] : ["Turn Off", "Restart"]).concat(root.greeter && root.greeter.canSuspend ? ["Stand By"] : [])
        onPicked: index => actions.concat([() => root.greeter.suspend()])[index]()
    }
    ChoiceList {
        id: sessionChoices
        x: root.width - 330 * root.unit
        y: root.bottomBandTop + 72 * root.unit - height
        names: root.sessionNames
        onPicked: index => root.sessionIndex = index
    }

    Component.onCompleted: if (!locked && selectedName === "" && userRepeater.count === 1)
        selectedName = userRepeater.itemAt(0).label
}
