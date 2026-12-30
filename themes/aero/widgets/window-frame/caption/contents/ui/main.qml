// The qmldir maps SystemAurorae to the distribution's installed Aurorae renderer.
import QtQuick
import Qt5Compat.GraphicalEffects
import org.kde.kwin.decoration
import org.kde.ksvg as KSvg
import "."
import "Theme.js" as Theme

SystemAurorae {
    id: frame
    readonly property real outputScale: decoration.client.scale || 1
    readonly property var auroraeTheme: {
        const theme = Theme.metrics(decorationSettings.borderSize, decoration.readConfig("ButtonSize", 1), outputScale);
        if (outputScale === 1)
            theme.decorationPath = theme.decorationPath.replace(/\.svg$/, "-100.svg");
        if (theme.aeroFrameAt144Dpi)
            theme.titleEdgeRight = Theme.aeroTitleEdgeRightAt144Dpi(width, decoration.client.width);
        return theme;
    }
    readonly property Item titleLabel: children.find(item => item.elide !== undefined && item.textFormat !== undefined) ?? null
    readonly property Item menuGroup: children.find(item => item.buttons?.length === 1 && item.buttons[0] === DecorationOptions.DecorationButtonMenu) ?? null

    // Aurorae reserves the title width for the configured buttons. Use the themed
    // row when the group consists entirely of the Windows caption controls.
    Repeater {
        model: 2
        delegate: Loader {
            id: groupLoader
            required property int index
            readonly property Item group: frame.children.filter(item => item.animate !== undefined && item.buttons !== undefined)[index] ?? null
            active: group?.buttons?.length > 0 && Array.from(group.buttons).every(type => [DecorationOptions.DecorationButtonMinimize, DecorationOptions.DecorationButtonMaximizeRestore, DecorationOptions.DecorationButtonClose].includes(type))
            // Aurorae positions the row in logical units. At fractional scale its
            // upper border can fall halfway between two output pixels.
            x: Math.round((group?.x ?? 0) * frame.outputScale) / frame.outputScale
            y: Math.round((group?.y ?? 0) * frame.outputScale) / frame.outputScale
            Binding {
                target: groupLoader.group
                property: "visible"
                value: false
                when: groupLoader.active
            }
            sourceComponent: CaptionButtons {
                buttons: groupLoader.group.buttons
                theme: frame.auroraeTheme
            }
        }
    }

    // KSvg scales the 96 DPI frame's lines to a pixel and a half on a 150% output. Paint the artwork drawn in
    // device pixels in its place, under the caption and buttons.
    Instantiator {
        model: frame.auroraeTheme.aeroFrameAt144Dpi ? frame.children.filter(item => item instanceof KSvg.FrameSvgItem && ["decoration", "decoration-inactive"].includes(String(item.prefix))) : []
        delegate: Binding {
            required property Item modelData
            target: modelData
            property: "visible"
            value: false
        }
    }
    Repeater {
        model: frame.auroraeTheme.aeroFrameAt144Dpi && !decoration.client.maximized ? Theme.aeroFramePiecesAt144Dpi(decoration.client.width, decoration.client.height) : []
        delegate: KSvg.SvgItem {
            required property var modelData
            z: -1
            x: modelData.left / frame.outputScale
            y: modelData.top / frame.outputScale
            width: modelData.width / frame.outputScale
            height: modelData.height / frame.outputScale
            smooth: false
            imagePath: frame.auroraeTheme.decorationPath
            elementId: (decoration.client.active ? "decoration-144-" : "decoration-144-inactive-") + modelData.name
        }
    }

    // DWM's light on the glass: a glow in each upper corner and a reflection on the side borders.
    Repeater {
        model: frame.outputScale === 1 && !decoration.client.maximized && frame.auroraeTheme.borderLeft > 0 ? ["glow-left", "glow-right", "reflection", "reflection"] : []
        delegate: KSvg.SvgItem {
            required property string modelData
            required property int index
            readonly property bool onSide: modelData === "reflection"
            z: -1
            x: index % 2 ? frame.width - width - (onSide ? 1 : 0) : (onSide ? 1 : 0)
            width: onSide ? 6 : 224
            height: onSide ? Math.round(30 + (frame.height - 38) * 0.2475) : 224
            imagePath: frame.auroraeTheme.decorationPath
            elementId: modelData + (decoration.client.active ? "-active" : "-inactive")
        }
    }

    Binding {
        target: frame.menuGroup
        property: "anchors.topMargin"
        when: frame.menuGroup !== null
        value: frame.titleLabel ? frame.titleLabel.y + Math.round((frame.titleLabel.height - auroraeTheme.buttonHeight * auroraeTheme.buttonSizeFactor) / 2) : 0
    }

    Glow {
        parent: frame.titleLabel
        visible: parent && parent.text.length > 0
        anchors.left: parent ? parent.left : undefined
        anchors.verticalCenter: parent ? parent.verticalCenter : undefined
        width: parent ? Math.min(parent.width, Math.ceil(parent.contentWidth)) : 0
        height: parent ? parent.height : 0
        z: -1
        radius: 16
        samples: 33
        opacity: decoration.client.active ? .43 : .33
        spread: .78
        color: "white"
        transparentBorder: true
        cached: true
        source: Text {
            width: frame.titleLabel ? Math.min(frame.titleLabel.width, Math.ceil(frame.titleLabel.contentWidth)) : 0
            height: frame.titleLabel?.height ?? 0
            text: frame.titleLabel?.text ?? ""
            font: frame.titleLabel ? frame.titleLabel.font : Qt.font({})
            textFormat: Text.PlainText
            renderType: Text.NativeRendering
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
            color: "white"
            visible: false
        }
    }
}
