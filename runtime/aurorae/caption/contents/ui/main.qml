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
            const nativeButtons = theme.buttonSizeFactor === 1;
            // The restored native title band is 36 device pixels high.
            if (nativeButtons)
                theme.borderTop -= 1;
            // The XP sizing frame and, around buttons of its own size, its caption row in device pixels.
            if (borderSize === 3) {
                theme.decorationPath = theme.decorationPath.replace(/\.svg$/, "-120.svg");
                Object.assign(theme, nativeButtons ? Theme.lunaLayoutAt120Dpi() : Theme.lunaBordersAt120Dpi());
            }
        }
        // The 120 DPI layout moves the icon's row; a caption Aurorae lays out itself keeps the theme's.
        theme.captionEdgeTop = theme.titleEdgeTop;
        if (theme.followsScheme && outputScale === 1.25)
            Object.assign(theme, Theme.classicLayoutAt120Dpi());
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
        value: frame.auroraeTheme.captionEdgeTop + frame.padding.top - 1 / frame.outputScale
    }
    // Qt Quick accumulates the caption's advances in fractions of a logical pixel, which spaces a bitmap
    // strike unevenly at 125%. Start each glyph on the output's pixel grid, as GDI does.
    readonly property bool captionOnPixelGrid: classicCaptionAt120Dpi && caption !== null && Theme.isPrintableLatin1(caption.text)
    readonly property font captionGridFont: {
        const font = caption?.font ?? Qt.font({});
        const family = Theme.captionFamilyAt120Dpi(font.family, Qt.fontFamilies());
        return family === font.family ? font : Qt.font({
            family,
            pixelSize: font.pixelSize,
            weight: font.weight,
            hintingPreference: Font.PreferNoHinting
        });
    }
    FontMetrics {
        id: captionMetrics
        font: frame.captionGridFont
    }
    Binding {
        target: frame.caption
        property: "opacity"
        value: 0
        when: frame.captionOnPixelGrid
    }
    Repeater {
        id: captionGlyphs
        readonly property string text: frame.captionOnPixelGrid ? captionMetrics.elidedText(frame.caption.text, Qt.ElideRight, frame.caption.width) : ""
        model: text.length
        delegate: Text {
            required property int index
            x: Math.round((frame.caption.x + captionMetrics.advanceWidth(captionGlyphs.text.substring(0, index))) * frame.outputScale) / frame.outputScale
            y: Theme.captionTopAt120Dpi(Math.round((captionMetrics.ascent + captionMetrics.descent) * frame.outputScale)) / frame.outputScale
            text: captionGlyphs.text[index]
            font: frame.captionGridFont
            color: frame.caption.color
            textFormat: Text.PlainText
            renderType: Text.NativeRendering
            antialiasing: false
        }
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

    // The Luna artwork ends on a whole device pixel, before the right border's remainder. KWin renders the frame a
    // fraction of a pixel wider than its logical size: sample the artwork's own pixels instead of blending two.
    Instantiator {
        model: frame.auroraeTheme.frameArtworkMarginRight ? frame.children.filter(item => item instanceof KSvg.FrameSvgItem && ["decoration", "decoration-inactive"].includes(String(item.prefix))) : []
        delegate: QtObject {
            id: artwork
            required property Item modelData
            readonly property Binding margin: Binding {
                target: artwork.modelData
                property: "anchors.rightMargin"
                value: frame.auroraeTheme.frameArtworkMarginRight
            }
            readonly property Binding sampling: Binding {
                target: artwork.modelData
                property: "smooth"
                value: false
            }
        }
    }

    // The artwork's gradient is stretched and rounded to the window's width. At 100% paint the columns GDI paints,
    // from the window icon to the caption buttons, over the title of each frame piece and under its text.
    KSvg.Svg {
        id: artworkHints
        // hasElement() is a plain call: ask again whenever the artwork loads or Setup recolours it.
        property bool gdiTitleRamp: false
        function readHints() {
            gdiTitleRamp = hasElement("gdi-title-ramp");
        }
        imagePath: frame.auroraeTheme.decorationPath
        Component.onCompleted: readHints()
        onRepaintNeeded: readHints()
    }
    Instantiator {
        model: frame.outputScale === 1 && artworkHints.gdiTitleRamp ? frame.children.filter(item => item instanceof KSvg.FrameSvgItem && String(item.prefix).startsWith("decoration")) : []
        delegate: Canvas {
            required property Item modelData
            readonly property int edge: decoration.client.maximized ? 0 : Theme.CLASSIC_TITLE.edge
            readonly property Item icon: frame.buttonGroups[0] ?? null
            readonly property Item buttons: frame.buttonGroups[1] ?? null
            readonly property color startColor: scheme.titleBarColor
            readonly property color endColor: scheme.titleBarBlendColor
            readonly property int rampStart: icon?.width > 0 ? Theme.CLASSIC_TITLE.icon : 0
            readonly property int rampEnd: buttons?.width > 0 ? buttons.x - Theme.CLASSIC_TITLE.buttonGap - edge : width
            parent: modelData
            x: edge
            y: edge
            width: Math.max(0, frame.width - 2 * edge)
            height: Theme.CLASSIC_TITLE.height
            visible: modelData.opacity > 0
            smooth: false
            renderStrategy: Canvas.Immediate
            onStartColorChanged: requestPaint()
            onEndColorChanged: requestPaint()
            onRampStartChanged: requestPaint()
            onRampEndChanged: requestPaint()
            onPaint: {
                const context = getContext("2d");
                const levels = color => [color.r, color.g, color.b].map(level => Math.round(level * 255));
                context.fillStyle = startColor;
                context.fillRect(0, 0, width, height);
                Theme.titleRamp(levels(startColor), levels(endColor), rampEnd - rampStart).forEach((color, column) => {
                    context.fillStyle = color;
                    context.fillRect(rampStart + column, 0, 1, height);
                });
                context.fillStyle = endColor;
                context.fillRect(rampEnd, 0, width - rampEnd, height);
            }
        }
    }

    // KSvg scales the frame's nine pieces off a 125% output's pixel grid. Paint the artwork drawn in device
    // pixels in their place, under the caption and buttons.
    Instantiator {
        model: frame.classicCaptionAt120Dpi ? frame.children.filter(item => item instanceof KSvg.FrameSvgItem && ["decoration", "decoration-inactive"].includes(String(item.prefix))) : []
        delegate: Binding {
            required property Item modelData
            target: modelData
            property: "visible"
            value: false
        }
    }
    Repeater {
        model: frame.classicCaptionAt120Dpi && !decoration.client.maximized ? Theme.deviceFramePieces(Math.round(decoration.client.width * frame.outputScale), Math.round(decoration.client.height * frame.outputScale)) : []
        delegate: KSvg.SvgItem {
            required property var modelData
            z: -1
            x: modelData.left / frame.outputScale
            y: modelData.top / frame.outputScale
            width: modelData.width / frame.outputScale
            height: modelData.height / frame.outputScale
            smooth: false
            imagePath: frame.auroraeTheme.decorationPath.replace(/\.svg$/, "-120.svg")
            elementId: (decoration.client.active ? "decoration-" : "decoration-inactive-") + modelData.name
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
                        // KSvg rasterises whole logical pixels. A device canvas is drawn at its own size.
                        readonly property size deviceSize: deviceCanvas ? naturalSize : Qt.size(Math.ceil(stateDelegate.control.width * frame.outputScale), Math.ceil(stateDelegate.control.height * frame.outputScale))
                        width: deviceSize.width / rasterScale
                        height: deviceSize.height / rasterScale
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
