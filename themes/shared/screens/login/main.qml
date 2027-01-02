pragma ComponentBehavior: Bound
import QtQuick 2.15
import SddmComponents 2.0

// Chicago95 log on dialog. The greeter draws classic pixel measurements at the active display scale.
// loginStyle in theme.conf: "classic" (1995/1998 key dialog on teal), "2000" (branded banner on blue) or
// "luna" (Windows XP welcome screen, luna/sddm/LunaLogin.qml, loaded in place of the dialog below).
Rectangle {
    id: root
    width: Screen.width
    height: Screen.height
    readonly property bool modern: config.loginStyle === "2000"
    readonly property bool aero: config.loginStyle === "aero"
    readonly property bool luna: config.loginStyle === "luna"
    color: config.desktopColor || (modern ? "#3A6EA5" : "#008080")

    // Qt already scales the scene by the greeter's own device pixel ratio.
    property real screenScale: Screen.devicePixelRatio
    readonly property real screenPixels: {
        const configured = Number(config.scale);
        if (configured > 0) {
            if (!config.scaleResolution)
                return configured;
            const [w, h] = String(config.scaleResolution).split("x").map(Number);
            // Fractional output scales round the logical window size to whole pixels.
            if (Math.abs(width * screenScale - w) <= screenScale && Math.abs(height * screenScale - h) <= screenScale)
                return Math.max(configured, screenScale);
        }
        if (modern)
            return screenScale;
        return Math.max(screenScale, Math.floor(Math.min(width * screenScale / 640, height * screenScale / 720)));
    }
    readonly property real pixelScale: screenPixels / screenScale
    // At 120 DPI Windows lays the 2000 dialog out again for its larger font instead of enlarging the 96 DPI one;
    // that layout is given in screen pixels, hair being one of them in the dialog's units.
    readonly property bool large: modern && screenPixels === 1.25
    readonly property real hair: large ? 1 / screenPixels : 1
    readonly property bool small2000: modern && !large
    // XP keeps Luna on its sign-in screen under the Classic theme: the 2000 dialog in Luna's frame and controls.
    readonly property bool lunaDress: small2000 && String(theme.dialogDress) === "luna"
    // Luna underlines the access keys only once the keyboard moves the focus or Alt is pressed.
    property bool keyboardCues: !lunaDress
    readonly property string uiFamily: strikes.family || (uiFont.status === FontLoader.Ready ? uiFont.name : "sans-serif")
    readonly property bool native9x: !modern && uiFamily.startsWith("Chicago95 Windows 9")
    readonly property bool native98: native9x && uiFamily.endsWith("98")
    property int sessionIndex: Math.max(0, sessionModel?.lastIndex ?? 0)
    property bool showOptions: false
    readonly property bool classicOptions: !modern && (showOptions || sessionNames.length > 1)

    // qmllint disable unqualified
    // The SDDM greeter injects these as context properties, which qmllint cannot see; every other use goes through them.
    readonly property var greeter: sddm
    readonly property var theme: config
    readonly property var sessions: sessionModel
    readonly property var users: userModel
    readonly property var keyboardState: typeof keyboard !== "undefined" ? keyboard : null
    // qmllint enable unqualified

    FontLoader {
        id: uiFont
        source: root.theme.loginFont || "MSW98UI-Regular.otf"
    }
    FontLoader {
        source: root.theme.loginFontBold || ""
    }
    FontLoader {
        id: fieldFont
        source: root.theme.loginFontField || ""
    }
    NtDialogFonts {
        id: strikes
        active: root.large && String(root.theme.dialogFonts) === "true"
    }
    TextConstants {
        id: textConstants
    }

    function logIn() {
        if (userField.text === "") {
            userField.forceActiveFocus();
            return;
        }
        sddm.login(userField.text, passwordField.text, sessionIndex);
    }

    Connections {
        target: root.greeter
        enabled: !root.luna && !root.aero
        function onLoginFailed() {
            // 2000 keeps the rejected password in its greyed field until the message box is closed; 9x clears it.
            if (!root.modern)
                passwordField.text = "";
            logonMessage.visible = true;
        }
    }

    component RetroLabel: ClassicText {
        family: root.uiFamily
    }

    // 2000 underlines the access key; the 9x labels carry theirs in the text.
    component AccessLabel: ClassicAccessLabel {
        family: root.uiFamily
        x: dialog.labelX
        hair: root.hair
        underlined: root.modern && root.keyboardCues
        // The labels of the dialog a message box covers are greyed and embossed.
        embossed: root.modern && !dialog.enabled
        color: !root.modern || dialog.enabled ? "#000000" : root.lunaDress ? "#aca899" : "#808080"
        underlineX: root.small2000 ? 0 : -root.hair
        underlineDrop: root.hair
        shortcutEnabled: root.large && dialog.enabled
    }

    component RetroField: ClassicField {
        family: fieldFont.status === FontLoader.Ready && root.pixelScale === 1 && root.screenScale === 1 ? fieldFont.name : root.uiFamily
        bare: root.lunaDress
        passwordCharacter: root.lunaDress ? "\u25cf" : "*"
        dimmed: root.modern && !dialog.enabled
        dimmedText: root.lunaDress ? "#aca899" : shadow
        Loader {
            anchors.fill: parent
            z: -1
            active: root.lunaDress
            sourceComponent: LunaDressField {}
        }
        edge: root.hair
        lockEntry: root.large
        // The 9x password box is a row taller than its text's.
        textRise: root.large ? root.hair : root.small2000 ? 2 : height - dialog.rowHeight
        textInset: root.small2000 ? 6 : defaultTextInset
        textOverhang: root.lunaDress ? 1 : 0
        onAccepted: root.logIn()
    }

    component RetroButton: ClassicButton {
        id: retroButton
        family: root.uiFamily
        bare: root.lunaDress
        Loader {
            anchors.fill: parent
            active: root.lunaDress
            sourceComponent: LunaDressButton {
                button: retroButton
                keyboardCues: root.keyboardCues
            }
        }
        edge: root.hair
        width: root.large ? 88 * root.hair : 75
        height: root.large ? 28 * root.hair : 23
        captionOffset: root.native9x || root.small2000 ? -1 : 0
        captionXOffset: root.small2000 ? -1 : 0
    }

    // theme.conf can pin the title bar's colour, or start,end for a gradient, with titleActive.
    component TitleBar: ClassicTitleBar {
        family: root.uiFamily
        captionInset: root.native9x ? 2 : 4
        modern: root.modern
        // 2000 greys the title of the dialog its message box covers.
        property bool active: true
        pinned: !active ? (root.modern ? "#808080,#C0C0C0" : "#808080") : root.theme.titleActive ? String(root.theme.titleActive) : ""
        captionColor: active ? "white" : root.modern ? "#d4d0c8" : "#c0c0c0"
    }

    // A sunken list of names under whatever opens it: the dropdowns' lists and the Shutdown... choices.
    component PopupList: Bevel {
        id: popup
        property var names: []
        signal picked(int index)
        visible: false
        z: 1
        height: column.height + 4
        style: "sunken"
        Column {
            id: column
            x: 2
            y: 2
            width: parent.width - 4
            Repeater {
                model: popup.names
                delegate: Rectangle {
                    id: row
                    required property string modelData
                    required property int index
                    width: column.width
                    height: 18
                    color: pick.containsMouse ? "#000080" : "#ffffff"
                    RetroLabel {
                        x: 4
                        anchors.verticalCenter: parent.verticalCenter
                        text: row.modelData
                        color: pick.containsMouse ? "#ffffff" : "#000000"
                    }
                    MouseArea {
                        id: pick
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: {
                            popup.visible = false;
                            popup.picked(row.index);
                        }
                    }
                }
            }
        }
    }

    // The arrow button inside a dropdown's right edge.
    component ArrowButton: Bevel {
        property bool open
        x: parent.width - 2 - width
        y: 2
        width: 16
        height: parent.height - 4
        style: open ? "pressed" : "window"
        // A black arrow, rows 7, 5, 3 and 1 pixels wide.
        Item {
            x: Math.floor((parent.width - 7) / 2) + (parent.open ? 1 : 0)
            y: Math.floor((parent.height - 4) / 2) + (parent.open ? 1 : 0)
            Repeater {
                model: 4
                Rectangle {
                    required property int index
                    x: index
                    y: index
                    width: 7 - 2 * index
                    height: 1
                    color: "#000000"
                }
            }
        }
    }

    // A check box: a sunken white 13px box with the classic 7x7 check mark, and its label.
    component RetroCheck: Item {
        id: check
        property bool checked
        property alias label: caption.text
        signal toggled
        width: caption.x + caption.implicitWidth + 2
        height: 13
        activeFocusOnTab: true
        Keys.onSpacePressed: check.toggled()
        Bevel {
            width: 13
            height: 13
            style: "sunken"
            Repeater {
                // The check mark, one run of pixels per row: [first column, last column].
                model: check.checked ? [[6, 6], [5, 6], [0, 0, 4, 6], [0, 1, 3, 5], [0, 4], [1, 3], [2, 2]] : []
                Item {
                    id: pixelRow
                    required property var modelData
                    required property int index
                    readonly property var runs: modelData
                    y: 3 + index
                    Repeater {
                        model: pixelRow.runs.length / 2
                        Rectangle {
                            required property int index
                            x: 3 + pixelRow.runs[index * 2]
                            width: pixelRow.runs[index * 2 + 1] - pixelRow.runs[index * 2] + 1
                            height: 1
                            color: "#000000"
                        }
                    }
                }
            }
        }
        RetroLabel {
            id: caption
            x: 17
            anchors.verticalCenter: parent.verticalCenter
        }
        // The classic dotted focus rectangle, around the label.
        Rectangle {
            visible: check.activeFocus
            x: caption.x - 1
            y: caption.y - 1
            width: caption.implicitWidth + 2
            height: caption.implicitHeight + 2
            color: "transparent"
            border.width: 1
            border.color: "#000000"
            opacity: 0.6
        }
        MouseArea {
            anchors.fill: parent
            onClicked: check.toggled()
        }
    }

    // A dropdown drawn like the Shut Down dialog's: a sunken white field with the choice in it and an
    // arrow button inside its right edge; its list opens under it.
    component RetroCombo: Bevel {
        id: combo
        property var names: []
        property int currentIndex: 0
        signal activated(int index)
        style: "sunken"
        activeFocusOnTab: true
        z: list.visible ? 2 : 0
        Keys.onSpacePressed: list.visible = !list.visible
        Keys.onUpPressed: if (currentIndex > 0)
            activated(currentIndex - 1)
        Keys.onDownPressed: if (currentIndex + 1 < names.length)
            activated(currentIndex + 1)
        Keys.onEscapePressed: list.visible = false
        onVisibleChanged: list.visible = false
        RetroLabel {
            x: 4
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width - 24
            elide: Text.ElideRight
            text: combo.names[combo.currentIndex] || ""
        }
        ArrowButton {
            open: list.visible
        }
        MouseArea {
            anchors.fill: parent
            onClicked: list.visible = !list.visible
        }
        PopupList {
            id: list
            y: parent.height
            width: parent.width
            names: combo.names
            onPicked: index => combo.activated(index)
        }
    }

    // One invisible item per row of a model, carrying the row's name role.
    component NamedItem: Item {
        required property string name
    }

    // The session names, and the keyboard layouts when there is more than one to pick from.
    Repeater {
        id: sessionRepeater
        model: root.sessions
        delegate: NamedItem {}
    }
    readonly property var sessionNames: {
        const names = [];
        for (let index = 0; index < sessionRepeater.count; index++)
            names.push((sessionRepeater.itemAt(index) as NamedItem).name);
        return names;
    }
    readonly property var layoutNames: {
        const names = [];
        const layouts = typeof keyboard !== "undefined" && keyboard ? keyboard.layouts : [];
        for (let index = 0; index < layouts.length; index++)
            names.push(layouts[index].longName);
        return names;
    }
    readonly property bool canPickLayout: modern && layoutNames.length > 1
    Repeater {
        id: userRepeater
        model: root.users
        delegate: NamedItem {}
    }
    readonly property var userNames: {
        const names = [];
        for (let index = 0; index < userRepeater.count; index++)
            names.push((userRepeater.itemAt(index) as NamedItem).name);
        return names;
    }
    readonly property bool hasKeyboard: !!keyboardState
    property bool showPassword: false

    // 2000's Options: collapsed shows only the user name and password; expanded grows the dialog
    // downwards by one row each for the session, the keyboard layout (when there are several) and the
    // Num Lock and Show password check boxes, which sit where the original's dial-up box does.
    readonly property int optionRows: showOptions ? 2 + (canPickLayout ? 1 : 0) : 0
    readonly property int checkRow: canPickLayout ? 4 : 3
    Shortcut {
        sequence: "Alt+O"
        enabled: root.modern
        onActivated: root.showOptions = !root.showOptions
    }

    // Setup's full-screen preview (theme.conf closeOnEscape=true) covers the terminal, so it closes itself; the
    // installed login screen never has the key.
    readonly property bool closesOnEscape: String(config.closeOnEscape) === "true"
    Shortcut {
        sequence: "Escape"
        context: Qt.ApplicationShortcut
        enabled: root.closesOnEscape
        onActivated: Qt.quit()
    }
    Rectangle {
        objectName: "previewCloseHint"
        visible: root.closesOnEscape
        z: 1000
        anchors.horizontalCenter: parent.horizontalCenter
        y: 8
        width: hint.implicitWidth + 16
        height: hint.implicitHeight + 8
        color: "#000000"
        opacity: 0.75
        Text {
            id: hint
            anchors.centerIn: parent
            text: "Preview: press Escape to close"
            color: "#FFFFFF"
        }
    }

    Bevel {
        id: dialog
        objectName: "logonDialog"
        Keys.priority: Keys.BeforeItem
        Keys.onPressed: event => {
            if (event.key === Qt.Key_Alt || event.key === Qt.Key_Tab || event.key === Qt.Key_Backtab)
                root.keyboardCues = true;
            event.accepted = false;
        }
        visible: !root.luna && !root.aero
        enabled: !logonMessage.visible
        // 2000's top edge sits a third of the way down the free space above its expanded size, like the
        // original, and stays there while Options grows the dialog; classic is centred.
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.alignWhenCentered: !root.large && !root.lunaDress
        // XP rounds the dialog's place down to a whole pixel.
        anchors.horizontalCenterOffset: root.lunaDress ? -((parent.width - width) % 2) / 2 : 0
        bare: root.lunaDress
        y: root.lunaDress ? Math.floor((parent.height - 314 * root.pixelScale) / 3) : root.large ? Math.floor((Math.round(parent.height * root.screenScale) - 295) / 3) / root.screenScale : root.modern ? Math.floor((parent.height - 256 * root.pixelScale) / 3) : Math.round((parent.height - 142 * root.pixelScale) * 0.2633)
        transformOrigin: root.modern ? Item.Top : Item.Center
        width: root.modern ? px(417, 486) : 459
        height: root.modern ? px(230, 261) + dressDrop + rowPitch * root.optionRows : 142 + (root.classicOptions ? 30 : 0)
        scale: root.pixelScale
        style: "window"
        edge: root.hair

        // One grid for every row: labels at labelX, controls at fieldX, rows rowPitch apart,
        // each label centred on its control. Classic puts OK and Cancel beside the first two rows,
        // 2000 puts four buttons along the bottom under its banner. 2000's numbers are the original's
        // (tests/test_login_reference.py).
        // A 2000 measure: the 96 DPI layout's, or the 120 DPI layout's screen pixels.
        function px(standard, largePixels) {
            return root.large ? largePixels * root.hair : standard;
        }
        readonly property real labelX: root.modern ? px(12, 14.5) : 93
        readonly property real fieldX: root.modern ? px(87, 101) : 165
        readonly property real fieldWidth: root.modern ? px(243, 284) : 135
        readonly property real rowHeight: root.modern ? px(20, 24) : 23
        // Luna's title is 7 pixels taller than the classic one, and its rows start 4 lower again.
        readonly property real titleDrop: root.lunaDress ? 7 : 0
        readonly property real dressDrop: root.lunaDress ? 11 : 0
        readonly property real firstRowY: root.modern ? px(130, 138) + dressDrop : 68
        readonly property real rowPitch: root.modern ? px(27, 34) : 30
        function rowY(row) {
            return firstRowY + row * rowPitch;
        }
        function besideRow(row) {
            return rowY(row) + (rowHeight - 23) / 2;
        }
        readonly property real bottomButtonsY: height - px(37, 45)

        Loader {
            anchors.fill: parent
            z: -1
            active: root.lunaDress
            sourceComponent: LunaDressFrame {
                title: dialogTitle.title
                variant: dialog.enabled ? "" : "-inactive"
            }
        }
        TitleBar {
            id: dialogTitle
            visible: !root.lunaDress
            active: dialog.enabled
            title: String(root.theme.loginTitle || "Log On to %h").replace("%h", root.greeter?.hostName || "this computer")
            x: 3 * root.hair
            y: 3 * root.hair
            width: parent.width - 2 * x
            height: dialog.px(18, 23)
            captionInset: root.large ? 1.8 : root.native9x || root.small2000 ? 2 : 4
            highColorScale: root.large ? root.screenPixels : 0
            truncatedGradient: root.small2000
            gradientSource: root.theme.titleGradient ? Qt.resolvedUrl(root.theme.titleGradient) : ""
        }

        Row {
            visible: !root.modern
            x: parent.width - 39
            y: 5
            spacing: 2
            RetroButton {
                width: 16
                height: 14
                label: "?"
                glyph: "CaptionHelp.svg"
                onClicked: root.showOptions = !root.showOptions
            }
            RetroButton {
                width: 16
                height: 14
                label: "×"
                glyph: "CaptionClose.svg"
                onClicked: cancelButton.clicked()
            }
        }

        Image {
            visible: !root.modern
            x: 25
            y: 33
            width: 45
            height: 48
            source: root.theme.loginIcon || "key-9x.png"
            smooth: false
        }

        RetroLabel {
            visible: !root.modern
            x: dialog.labelX
            y: root.native9x ? 33 : 34
            width: okButton.x - x - 8
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            elide: Text.ElideRight
            text: root.theme.loginMessage || "Type a user name and password to log on."
        }

        // 2000: the product banner under the title bar. Setup draws it (chicago95-shutdown --login-banner,
        // the Shut Down banner's code) with the user's logo and texts, 4 times the original's pixels.
        ClassicBanner {
            visible: root.large
            x: 3 * root.hair
            y: 27 * root.hair
            width: parent.width - 2 * x
            height: 93 * root.hair
            color: dialog.face
            source: root.large ? "brand-banner.png" : ""
            art: Qt.size(411, 93)
            sourceScale: 4
            hair: root.hair
            screenScale: root.screenPixels
        }
        Image {
            visible: root.modern && !root.large
            x: 3
            y: 22 + dialog.titleDrop
            width: 411
            height: 93
            source: visible ? "brand-banner.png" : ""
            sourceSize.width: 411 * 4
            sourceSize.height: 93 * 4
            smooth: true
            mipmap: true
        }

        AccessLabel {
            anchors.verticalCenter: userField.verticalCenter
            anchors.verticalCenterOffset: root.native9x ? -2 : 0
            text: root.modern ? "User name:" : "<u>U</u>ser name:"
            underlineWidth: root.small2000 ? 7 : 8 * root.hair
            sequence: "Alt+U"
            onActivated: userField.input.forceActiveFocus()
        }
        RetroField {
            id: userField
            x: dialog.fieldX
            y: dialog.rowY(0)
            width: dialog.fieldWidth
            height: dialog.rowHeight
            text: root.users?.lastUser ?? ""
            KeyNavigation.tab: passwordField.input
            arrowSpace: root.userNames.length > 1 ? 18 : 0
            // The users of this computer, like an editable dropdown: type a name or pick one.
            ArrowButton {
                visible: root.userNames.length > 1
                open: userList.visible
                MouseArea {
                    anchors.fill: parent
                    onClicked: userList.visible = !userList.visible
                }
            }
            PopupList {
                id: userList
                y: parent.height
                width: parent.width
                names: root.userNames
                onPicked: index => {
                    userField.text = root.userNames[index];
                    passwordField.input.forceActiveFocus();
                }
            }
            Keys.onDownPressed: if (root.userNames.length > 0)
                userList.visible = true
            Keys.onEscapePressed: userList.visible = false
        }

        AccessLabel {
            anchors.verticalCenter: passwordField.verticalCenter
            anchors.verticalCenterOffset: root.native9x ? -1 : root.small2000 ? 1 : 0
            text: root.modern ? "Password:" : "<u>P</u>assword:"
            underlineWidth: root.small2000 ? 6 : 7 * root.hair
            sequence: "Alt+P"
            onActivated: passwordField.input.forceActiveFocus()
        }
        RetroField {
            id: passwordField
            objectName: "passwordField"
            Component.onCompleted: input.objectName = "passwordInput"
            x: dialog.fieldX
            y: dialog.rowY(1)
            width: dialog.fieldWidth
            height: dialog.rowHeight + (root.modern ? 0 : 1)
            echoMode: root.showPassword ? TextInput.Normal : TextInput.Password
            KeyNavigation.tab: okButton
        }
        // A balloon under the password while Caps Lock is on, as later versions of the dialog show.
        Rectangle {
            visible: root.hasKeyboard && root.keyboardState.capsLock && passwordField.input.activeFocus
            z: 3
            x: passwordField.x + 10
            y: passwordField.y + passwordField.height + 6
            width: 230
            height: capsText.y + capsText.implicitHeight + 6
            color: "#ffffe1"
            border.color: "#000000"
            radius: 6
            Canvas {  // the tail pointing at the password field
                x: 14
                y: -7
                width: 12
                height: 8
                onPaint: {
                    const context = getContext("2d");
                    context.fillStyle = "#ffffe1";
                    context.strokeStyle = "#000000";
                    context.lineWidth = 1;
                    context.beginPath();
                    context.moveTo(0.5, 8);
                    context.lineTo(0.5, 0.5);
                    context.lineTo(11.5, 8);
                    context.fill();
                    context.stroke();
                }
            }
            RetroLabel {
                id: capsTitle
                x: 8
                y: 6
                font.bold: true
                text: "Caps Lock is On"
            }
            RetroLabel {
                id: capsText
                x: 8
                y: capsTitle.y + capsTitle.implicitHeight + 4
                width: parent.width - 16
                wrapMode: Text.WordWrap
                text: "Having Caps Lock on may cause you to enter your password incorrectly."
            }
        }

        // The 9x guests show this dialog without the last column of its frame; 95 draws it behind its message box.
        Rectangle {
            visible: !root.modern && (dialog.enabled || root.native98)
            x: parent.width - 1
            width: 1
            height: parent.height
            color: root.color
        }

        RetroButton {
            id: okButton
            x: root.modern ? dialog.px(root.showOptions ? 86 : 167, root.showOptions ? 100 : 194) : 371
            y: root.modern ? dialog.bottomButtonsY : 33
            label: "OK"
            // A 9x dialog behind its message box has no default button.
            isDefault: root.modern || dialog.enabled
            KeyNavigation.tab: cancelButton
            onClicked: root.logIn()
        }
        RetroButton {
            id: cancelButton
            width: root.modern ? okButton.width : 74
            x: root.modern ? dialog.px(root.showOptions ? 167 : 248, root.showOptions ? 194 : 289) : 372
            y: root.modern ? dialog.bottomButtonsY : 63
            // Windows 2000 has nothing to cancel here.
            enabled: !root.modern
            captionXOffset: root.large ? root.hair / 2 : root.small2000 ? -1 : 0
            disabledShadowX: root.hair
            label: "Cancel"
            KeyNavigation.tab: root.modern ? shutDownButton : sessionCombo.visible ? sessionCombo : userField.input
            onClicked: {
                passwordField.text = "";
                userField.input.selectAll();
                userField.input.forceActiveFocus();
            }
        }

        // 2000: Shutdown... offers to shut down or restart; Options hides and shows the session row.
        RetroButton {
            id: shutDownButton
            // Windows 2000 shows Shutdown... with the options.
            visible: root.modern && root.showOptions
            x: dialog.px(248, 289)
            y: dialog.bottomButtonsY
            label: "Shutdown..."
            KeyNavigation.tab: optionsButton
            onClicked: powerList.visible = !powerList.visible
        }
        RetroButton {
            id: optionsButton
            visible: root.modern
            x: dialog.px(329, 383)
            y: dialog.bottomButtonsY
            label: root.showOptions ? "Options <<" : "Options >>"
            accessKeyWidth: root.large ? 10 * root.hair : !root.keyboardCues ? 0 : root.lunaDress ? 9 : root.small2000 ? 8 : 0
            KeyNavigation.tab: sessionCombo.visible ? sessionCombo : userField.input
            onClicked: root.showOptions = !root.showOptions
        }
        PopupList {
            id: powerList
            x: shutDownButton.x
            y: shutDownButton.y + shutDownButton.height
            width: 100
            // Stand by and Hibernate only where the machine can do them.
            readonly property var choices: !root.greeter ? [] : [
                {
                    name: "Shut down",
                    run: () => root.greeter.powerOff()
                },
                {
                    name: "Restart",
                    run: () => root.greeter.reboot()
                }
            ].concat(root.greeter?.canSuspend ? [
                {
                    name: "Stand by",
                    run: () => root.greeter.suspend()
                }
            ] : []).concat(root.greeter?.canHibernate ? [
                {
                    name: "Hibernate",
                    run: () => root.greeter.hibernate()
                }
            ] : [])
            names: choices.map(choice => choice.name)
            onPicked: index => choices[index].run()
        }

        RetroLabel {
            visible: sessionCombo.visible
            x: dialog.labelX
            anchors.verticalCenter: sessionCombo.verticalCenter
            text: "Session:"
        }
        RetroCombo {
            id: sessionCombo
            visible: root.modern ? root.showOptions : root.classicOptions
            x: dialog.fieldX
            y: dialog.rowY(2)
            width: dialog.fieldWidth
            height: dialog.rowHeight
            names: root.sessionNames
            currentIndex: root.sessionIndex
            onActivated: index => root.sessionIndex = index
            KeyNavigation.tab: layoutCombo.visible ? layoutCombo : numLockCheck
        }
        RetroLabel {
            visible: layoutCombo.visible
            x: dialog.labelX
            anchors.verticalCenter: layoutCombo.verticalCenter
            text: "Keyboard:"
        }
        RetroCombo {
            id: layoutCombo
            visible: root.canPickLayout && root.showOptions
            x: dialog.fieldX
            y: dialog.rowY(3)
            width: dialog.fieldWidth
            height: dialog.rowHeight
            names: root.layoutNames
            currentIndex: visible ? root.keyboardState.currentLayout : 0
            onActivated: index => root.keyboardState.currentLayout = index
            KeyNavigation.tab: numLockCheck
        }
        Row {
            visible: root.modern && root.showOptions
            x: dialog.fieldX
            y: dialog.rowY(root.checkRow) + 4
            spacing: 16
            RetroCheck {
                id: numLockCheck
                visible: root.hasKeyboard
                label: "Turn on Num Lock"
                checked: root.hasKeyboard && root.keyboardState.numLock
                onToggled: root.keyboardState.numLock = !root.keyboardState.numLock
                KeyNavigation.tab: showPasswordCheck
            }
            RetroCheck {
                id: showPasswordCheck
                label: "Show password"
                checked: root.showPassword
                onToggled: root.showPassword = !root.showPassword
                KeyNavigation.tab: userField.input
            }
        }
    }

    // 2000's answer to a wrong password: a modal message box over the disabled dialog, its text as Windows
    // 2000 words it (Microsoft KB 258289). OK, Return, Space or Escape close it and the password is typed again.
    Bevel {
        id: logonMessage
        objectName: "logonMessage"
        readonly property alias title: messageTitle.title
        readonly property alias text: messageText.text
        // The 96 DPI guests' boxes: 632 wide in 2000, 614 in Luna and 296 in 9x, a few pixels right of and below
        // the screen's centre; 98 hangs its box 13 rows lower than 95.
        readonly property bool measured: root.small2000 || !root.modern
        readonly property int textX: !root.modern ? 62 : measured ? 65 : 52
        readonly property int textWidth: !root.modern ? 224 : root.lunaDress ? 539 : measured ? 557 : 380
        readonly property int titleDrop: root.lunaDress ? 7 : 0
        visible: false
        z: 10
        bare: root.lunaDress
        anchors.centerIn: measured ? undefined : parent
        x: measured ? Math.floor((parent.width - width) / 2) + 4 : 0
        y: measured ? Math.floor((parent.height - height) / 2) + (root.lunaDress ? 28 : root.modern ? 6 : root.native98 ? 22 : 9) : 0
        width: textX + textWidth + (measured ? 10 : 14)
        height: messageOk.y + messageOk.height + (measured ? 14 : 11)
        Loader {
            anchors.fill: parent
            z: -1
            active: root.lunaDress
            sourceComponent: LunaDressFrame {
                title: messageTitle.title
                variant: "-message"
            }
        }
        scale: root.pixelScale
        style: "window"
        function close() {
            visible = false;
            passwordField.text = "";
            passwordField.input.forceActiveFocus();
        }
        onVisibleChanged: {
            if (visible)
                messageOk.forceActiveFocus();
        }
        TitleBar {
            id: messageTitle
            visible: !root.lunaDress
            title: root.modern ? "Logon Message" : "Windows Networking"
            height: logonMessage.measured ? 18 : implicitHeight
            captionInset: logonMessage.measured ? 2 : 4
            truncatedGradient: logonMessage.measured
            buttonReserve: logonMessage.measured ? 20 : 0
        }
        RetroButton {
            // Luna's close button is in its frame picture; this one only takes its clicks.
            visible: logonMessage.measured
            opacity: root.lunaDress ? 0 : 1
            x: parent.width - (root.lunaDress ? 26 : 21)
            y: 5
            width: root.lunaDress ? 21 : 16
            height: root.lunaDress ? 21 : 14
            // The 9x box cannot be closed from its title.
            enabled: root.modern
            glyph: root.modern ? "CaptionClose.svg" : "CaptionCloseDisabled.svg"
            activeFocusOnTab: false
            onClicked: logonMessage.close()
        }
        Image {
            id: messageIcon
            x: logonMessage.measured ? 14 : 11
            y: logonMessage.measured ? 33 + logonMessage.titleDrop : 32
            width: 32
            height: 32
            smooth: !logonMessage.measured
            source: root.lunaDress ? "LogonWarningXp.png" : !root.modern ? "Error9x.png" : logonMessage.measured ? "Warning9x.png" : "error.svg"
            sourceSize.width: Math.round(32 * root.pixelScale)
            sourceSize.height: Math.round(32 * root.pixelScale)
        }
        RetroLabel {
            id: messageText
            x: logonMessage.textX
            y: !root.modern ? 42 : logonMessage.measured ? 37 + logonMessage.titleDrop : 32 + Math.max(0, (messageIcon.height - implicitHeight) / 2)
            width: logonMessage.textWidth
            wrapMode: Text.WordWrap
            readonly property string advice: "The system could not log you on.  Make sure your User name and domain are correct, then type your password again.  Letters in passwords must be typed using the correct case."
            text: !root.modern ? "The Windows password you typed is incorrect." : root.lunaDress ? advice : advice + "  Make sure that Caps Lock is not accidentally on."
        }
        RetroButton {
            id: messageOk
            objectName: "logonMessageOk"
            captionXOffset: root.small2000 ? -1 : 0
            x: logonMessage.measured ? Math.floor((logonMessage.width - width) / 2) : Math.round((logonMessage.width - width) / 2)
            y: logonMessage.measured ? 82 + logonMessage.titleDrop : Math.max(messageIcon.y + messageIcon.height, messageText.y + messageText.height) + 12
            label: "OK"
            isDefault: true
            onClicked: logonMessage.close()
            Keys.onEscapePressed: logonMessage.close()
        }
    }

    Loader {
        anchors.centerIn: parent
        width: parent.width / root.pixelScale
        height: parent.height / root.pixelScale
        scale: root.pixelScale
        active: root.luna
        source: "luna/sddm/LunaLogin.qml"
        onLoaded: {
            item.greeter = root.greeter;
            item.users = root.users;
            item.sessions = root.sessions;
            item.theme = root.theme;
            item.displayScale = Qt.binding(() => root.screenPixels);
            item.keyboardState = root.keyboardState;
        }
    }

    Loader {
        anchors.centerIn: parent
        width: parent.width / root.pixelScale
        height: parent.height / root.pixelScale
        scale: root.pixelScale
        active: root.aero
        // By name: the page imports Plasma modules the other looks' screens must not need.
        Component.onCompleted: setSource("AeroLogin.qml", {
            greeter: root.greeter,
            users: root.userNames,
            sessions: root.sessionNames,
            lastSession: root.sessionIndex,
            lastUser: root.users?.lastUser || ""
        })
        onLoaded: {
            item.users = Qt.binding(() => root.userNames);
            item.sessions = Qt.binding(() => root.sessionNames);
            item.lastSession = Qt.binding(() => root.sessionIndex);
            item.lastUser = Qt.binding(() => root.users?.lastUser || "");
            item.brandText = Qt.binding(() => root.theme.brandText || "");
            item.brandEdition = Qt.binding(() => root.theme.edition || "");
            item.brandLogo = Qt.binding(() => root.theme.brandLogo ? Qt.resolvedUrl(root.theme.brandLogo) : "");
        }
    }

    Component.onCompleted: {
        if (!root.luna && !root.aero)
            (userField.text === "" ? userField : passwordField).input.forceActiveFocus();
    }
}
