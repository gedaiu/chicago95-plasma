import QtQuick
import org.kde.ksvg as KSvg

Item {
    id: panel

    required property string themes
    required property url startSource
    required property url taskSource
    required property url logo
    required property url icon
    required property string label
    required property string look
    required property string style
    required property string bevel
    required property color face
    required property bool stockLogo
    required property bool quickLaunch
    required property bool grouped
    required property int taskWidth

    Component.onCompleted: {
        KSvg.ImageSet.basePath = themes;
        KSvg.ImageSet.imageSetName = "SetupPreview";
        content.active = true;
    }

    Loader {
        id: content
        anchors.fill: parent
        active: false
        sourceComponent: KSvg.FrameSvgItem {
            imagePath: "widgets/panel-background"
            Row {
                height: parent.height
                spacing: 2
                Loader {
                    width: item ? item.implicitWidth : 0
                    height: panel.style === "classic" && item ? item.implicitHeight : panel.height
                    anchors.verticalCenter: parent.verticalCenter
                    source: panel.startSource
                    onLoaded: {
                        item.text = panel.label;
                        item.logoSource = panel.logo;
                        item.face = panel.face;
                        item.bevel = panel.bevel;
                        if ("look" in item)
                            item.look = panel.look;
                        if ("windowsLogo" in item)
                            item.windowsLogo = panel.stockLogo;
                        if ("customLogo" in item)
                            item.customLogo = !panel.stockLogo;
                    }
                }
                Image {
                    visible: panel.quickLaunch
                    anchors.verticalCenter: parent.verticalCenter
                    width: 20
                    height: 20
                    source: panel.icon
                    fillMode: Image.PreserveAspectFit
                }
                Repeater {
                    model: panel.grouped ? ["Documents (2)"] : ["Documents", "Pictures"]
                    Loader {
                        required property string modelData
                        width: panel.taskWidth
                        height: panel.height - 2
                        source: panel.taskSource
                        onLoaded: {
                            item.text = modelData;
                            item.icon = panel.icon;
                            item.bevel = panel.bevel;
                            if ("look" in item)
                                item.look = panel.look;
                            if ("windows" in item)
                                item.windows = panel.grouped ? 2 : 1;
                        }
                    }
                }
            }
        }
    }
}
