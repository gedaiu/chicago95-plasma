import QtQuick
import org.kde.kwin.decoration
import org.kde.ksvg as KSvg
import "."
import "Theme.js" as Theme

SystemAurorae {
    id: frame
    readonly property real outputScale: decoration.client.scale || 1
    readonly property bool classicCaptionAt120Dpi: auroraeTheme.followsScheme && outputScale === 1.25
    readonly property bool lunaCaptionAt120Dpi: auroraeTheme.alignCaptionPixels && outputScale === 1.25 && auroraeTheme.buttonSizeFactor === 1
    readonly property var buttonGroups: children.filter(item => item.animate !== undefined && item.buttons !== undefined)
    readonly property var auroraeTheme: {
        const borderSize = decorationSettings.borderSize;
        const theme = Theme.metrics(borderSize, decoration.readConfig("ButtonSize", 1));
        if (theme.alignCaptionPixels && outputScale === 1.25) {
            // Three logical pixels paint the four-pixel XP sizing frame at 120 DPI.
            if (borderSize === 3) {
                theme.borderLeft = 3;
                theme.borderRight = 3;
                theme.borderBottom = 3;
                theme.decorationPath = theme.decorationPath.replace(/\.svg$/, "-120.svg");
            }
            // The restored native title band is 36 device pixels high.
            if (theme.buttonSizeFactor === 1)
                theme.borderTop -= 1;
        }
        if (theme.followsScheme && !decoration.client.active)
            theme.inactiveTextColor = scheme.fontColor;
        return theme;
    }
    DecorationOptions {
        id: scheme
        deco: decoration
    }
    readonly property Item caption: children.find(item => item.elide !== undefined && item.textFormat !== undefined) ?? null
    readonly property bool classicRestoredCaption: auroraeTheme.followsScheme && (outputScale === 1 || classicCaptionAt120Dpi) && !decoration.client.maximized && caption !== null
    Binding {
        target: frame.caption
        property: "anchors.leftMargin"
        when: frame.classicRestoredCaption
        value: frame.auroraeTheme.titleBorderLeft - 1 / frame.outputScale
    }
    Binding {
        target: frame.caption
        property: "anchors.topMargin"
        when: frame.classicRestoredCaption
        value: frame.auroraeTheme.titleEdgeTop + frame.padding.top - 1 / frame.outputScale
    }
    Loader {
        parent: frame.caption ?? frame
        z: -1
        width: frame.caption?.width ?? 0
        height: frame.caption?.height ?? 0
        x: frame.auroraeTheme.textShadowX ?? 0
        y: frame.auroraeTheme.textShadowY ?? 0
        active: frame.caption !== null && frame.auroraeTheme.useTextShadow
        sourceComponent: Text {
            text: frame.caption.text
            font: frame.caption.font
            elide: frame.caption.elide
            horizontalAlignment: frame.caption.horizontalAlignment
            verticalAlignment: frame.caption.verticalAlignment
            textFormat: Text.PlainText
            renderType: Text.NativeRendering
            color: decoration.client.active ? frame.auroraeTheme.activeTextShadowColor : frame.auroraeTheme.inactiveTextShadowColor
        }
    }

    // KSvg scales the frame's nine pieces off a 125% output's pixel grid. Cover each frame with the artwork
    // drawn in device pixels, inside it so the caption and buttons stay above.
    Repeater {
        model: frame.classicCaptionAt120Dpi ? frame.children.filter(item => item instanceof KSvg.FrameSvgItem && ["decoration", "decoration-inactive"].includes(item.prefix)) : []
        delegate: Repeater {
            id: deviceFrame
            required property Item modelData
            model: Theme.deviceFramePieces(Math.round(modelData.width * frame.outputScale), Math.round(modelData.height * frame.outputScale))
            delegate: KSvg.SvgItem {
                required property var modelData
                parent: deviceFrame.modelData
                x: modelData.x / frame.outputScale
                y: modelData.y / frame.outputScale
                width: modelData.width / frame.outputScale
                height: modelData.height / frame.outputScale
                smooth: false
                imagePath: frame.auroraeTheme.decorationPath.replace(/\.svg$/, "-120.svg")
                elementId: deviceFrame.modelData.prefix + "-" + modelData.name
                visible: !decoration.client.maximized
            }
        }
    }

    // Paint the caption SVG elements on the output's pixel grid, following
    // Aurorae's button positions and state transitions.
    Repeater {
        model: frame.classicCaptionAt120Dpi || (frame.auroraeTheme.alignCaptionPixels && frame.outputScale % 1 !== 0) ? 2 : 0
        delegate: Item {
            id: groupDelegate
            required property int index
            readonly property Item group: frame.buttonGroups[index] ?? null
            readonly property Item row: group?.children[0] ?? null
            readonly property var faces: {
                const types = [DecorationOptions.DecorationButtonMinimize, DecorationOptions.DecorationButtonClose, DecorationOptions.DecorationButtonMaximizeRestore, DecorationOptions.DecorationButtonMaximizeRestore + 100];
                const states = [];
                for (const item of row?.children ?? []) {
                    for (const control of item.buttonType === undefined ? item.children : [item]) {
                        if (types.includes(control.buttonType)) {
                            for (const child of control.children) {
                                if (child instanceof KSvg.FrameSvgItem)
                                    states.push(child);
                            }
                        }
                    }
                }
                return states;
            }
            Repeater {
                model: groupDelegate.faces
                delegate: Item {
                    id: stateDelegate
                    required property Item modelData
                    readonly property Item control: modelData.parent
                    readonly property point origin: {
                        let left = 0;
                        let top = 0;
                        for (let item = control; item && item !== frame; item = item.parent) {
                            left += item.x;
                            top += item.y;
                        }
                        return Qt.point(left, top);
                    }
                    Binding {
                        target: stateDelegate.modelData
                        property: "visible"
                        value: false
                    }
                    KSvg.SvgItem {
                        x: Math.round(stateDelegate.origin.x * frame.outputScale) / frame.outputScale
                        y: Math.round(stateDelegate.origin.y * frame.outputScale) / frame.outputScale
                        // KSvg multiplies the requested size by the output DPR.
                        // Classic has a device-size master for this scale.
                        readonly property bool deviceCanvas: frame.classicCaptionAt120Dpi || frame.lunaCaptionAt120Dpi
                        readonly property real rasterScale: deviceCanvas ? frame.outputScale : 1
                        readonly property int extraPixel: frame.lunaCaptionAt120Dpi ? 1 : 0
                        width: (Math.ceil(stateDelegate.control.width * frame.outputScale) + extraPixel) / rasterScale
                        height: (Math.ceil(stateDelegate.control.height * frame.outputScale) + extraPixel) / rasterScale
                        scale: rasterScale / frame.outputScale
                        transformOrigin: Item.TopLeft
                        smooth: false
                        imagePath: deviceCanvas ? stateDelegate.modelData.imagePath.replace(/\.svg$/, "-120.svg") : stateDelegate.modelData.imagePath
                        elementId: stateDelegate.modelData.prefix + "-center"
                        opacity: stateDelegate.modelData.opacity * stateDelegate.control.opacity
                        visible: opacity > 0 && stateDelegate.control.visible
                    }
                }
            }
        }
    }

    // Keep Aurorae's faces and button layout. Handle the three caption actions
    // with the same release bounds as the Aero decoration.
    Repeater {
        model: 2
        delegate: Item {
            id: inputGroup
            required property int index
            readonly property Item group: frame.buttonGroups[index] ?? null
            Repeater {
                model: inputGroup.group?.children[0]?.children ?? []
                delegate: Loader {
                    id: inputLoader
                    required property Item modelData
                    readonly property int buttonType: modelData.buttonType ?? modelData.children[0]?.buttonType ?? DecorationOptions.DecorationButtonNone
                    readonly property Item oldInput: modelData.children.find(item => item instanceof MouseArea) ?? null
                    parent: modelData
                    anchors.fill: parent
                    active: oldInput !== null && [DecorationOptions.DecorationButtonMinimize, DecorationOptions.DecorationButtonMaximizeRestore, DecorationOptions.DecorationButtonClose].includes(buttonType)
                    sourceComponent: CaptionInput {
                        buttonType: inputLoader.buttonType
                    }
                    Binding {
                        target: inputLoader.oldInput
                        property: "enabled"
                        value: false
                        when: inputLoader.active
                    }
                    Binding {
                        target: inputLoader.modelData
                        property: "hovered"
                        value: inputLoader.item?.containsMouse ?? false
                        when: inputLoader.active
                    }
                    Binding {
                        target: inputLoader.modelData
                        property: "pressed"
                        value: inputLoader.item?.containsPress ?? false
                        when: inputLoader.active
                    }
                }
            }
        }
    }
}
