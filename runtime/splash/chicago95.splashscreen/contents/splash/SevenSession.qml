import QtQuick
import QtQuick.Window
import QtCore
import "settings.js" as Settings

Rectangle {
    id: page
    property bool shuttingDown: false
    property string statusText: shuttingDown ? qsTr("Shutting down...") : qsTr("Welcome")
    property int frame: 0
    property bool animated: true
    readonly property url art: {
        const folder = "chicago95/session/";
        const widthPixels = Math.round(width * Screen.devicePixelRatio);
        const heightPixels = Math.round(height * Screen.devicePixelRatio);
        const version = widthPixels === 1024 && heightPixels === 768 ? "background-1024x768.jpg" : Math.abs(width * 3 - height * 4) < 1 ? "background-4x3.jpg" : "";
        const fitted = version ? StandardPaths.locate(StandardPaths.GenericDataLocation, folder + version) : "";
        return fitted.toString() ? fitted : StandardPaths.locate(StandardPaths.GenericDataLocation, folder + "background");
    }
    readonly property string uiFamily: Qt.fontFamilies().includes("Segoe UI") ? "Segoe UI" : Qt.fontFamilies().includes("Selawik") ? "Selawik" : "sans-serif"
    readonly property url strip: {
        // At 100% Windows' own strip is exact; other scales take the drawing.
        const names = Screen.devicePixelRatio === 1 ? ["spinner.png", "spinner.svg"] : ["spinner.svg", "spinner.png"];
        const found = names.map(name => StandardPaths.locate(StandardPaths.GenericDataLocation, "chicago95/session/" + name));
        return found.find(file => file.toString()) ?? "";
    }
    readonly property bool stockBrand: Settings.brandText === "Windows 7" && Settings.edition === "Professional" && /AeroBrandFlag\.svg$/.test(Settings.brandLogo)
    color: "#196ba4"
    Image {
        anchors.fill: parent
        source: page.art
        fillMode: Image.PreserveAspectCrop
    }
    Row {
        // Windows centres Welcome with five spare pixels at its end.
        x: page.shuttingDown ? Math.round(parent.width / 2) - 103 : Math.round((parent.width - width - 5) / 2)
        anchors.verticalCenter: parent.verticalCenter
        // The SP1 Welcome and shutdown rows sit 50 logical pixels above centre at both 600 and 768 px.
        anchors.verticalCenterOffset: -50
        spacing: 10
        Item {
            objectName: "sessionSpinner"
            width: 20
            height: 20
            clip: true
            anchors.verticalCenter: parent.verticalCenter
            Image {
                width: 18 * parent.width
                height: parent.height
                x: -page.frame * parent.width
                source: page.strip
            }
        }
        Text {
            id: status
            text: page.statusText
            color: "white"
            font.family: page.uiFamily
            font.pixelSize: 24
            // Windows' shadow: black, a pixel down, blurred by 1.6 pixels, at the strength that gives its
            // darkness under the words. Built from copies of them, as the boot export has no blur effect.
            Repeater {
                model: 25
                Text {
                    required property int index
                    readonly property int across: index % 5 - 2
                    readonly property int down: Math.floor(index / 5) - 2
                    x: across
                    y: down + 1
                    z: -1
                    text: status.text
                    color: "black"
                    font: status.font
                    opacity: 0.74 * Math.exp(-(across * across + down * down) / (2 * 1.6 * 1.6)) / (2 * Math.PI * 1.6 * 1.6)
                }
            }
        }
    }
    Timer {
        running: page.animated && page.visible
        repeat: true
        interval: page.shuttingDown ? 46 : 67
        onTriggered: page.frame = (page.frame + 1) % 18
    }
    Image {
        visible: page.stockBrand
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 23
        source: visible ? "AeroProfessionalWordmark.png" : ""
    }
    Row {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: Settings.edition ? 29 : 22
        spacing: 7
        visible: !page.stockBrand && (!!Settings.brandText || !!Settings.brandLogo)
        Image {
            width: Settings.edition ? 28 : 35
            height: width
            anchors.verticalCenter: parent.verticalCenter
            source: Settings.brandLogo
            visible: status === Image.Ready
            fillMode: Image.PreserveAspectFit
        }
        Text {
            id: brandName
            anchors.verticalCenter: parent.verticalCenter
            text: Settings.brandText
            color: "white"
            font.family: page.uiFamily
            font.pixelSize: Settings.edition ? 27 : 26
        }
        Text {
            anchors.baseline: brandName.baseline
            visible: !!Settings.brandText && !!Settings.edition
            text: Settings.edition
            color: "white"
            font.family: page.uiFamily
            font.pixelSize: 19
        }
    }
}
