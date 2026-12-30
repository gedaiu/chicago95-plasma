import QtQuick
import QtQuick.Window
import org.kde.ksvg as KSvg

Item {
    id: face
    required property string artwork
    property real outputScale: Window.window?.devicePixelRatio ?? Screen.devicePixelRatio
    readonly property string scaledArtwork: outputScale >= 1.5 ? artwork.replace(/\.svg$/, "-large.svg") : artwork
    // Windows 7's own bitmaps, which only fit whole device pixels at 100%.
    readonly property string originals: outputScale === 1 && /\/(minimize|maximize|restore|close)\.svg$/.test(artwork) ? "file://" + artwork.replace(/([a-z]+)\.svg$/, "originals/$1-") : ""
    readonly property string restingState: (!enabled ? "deactivated" + suffix : held ? "pressed" + suffix : activeWindow ? "active" : "inactive")
    required property bool activeWindow
    required property bool hovered
    required property bool held
    required property bool closeButton
    property Item haloLayer
    property point haloPosition
    readonly property bool hot: enabled && hovered && !held
    readonly property string suffix: activeWindow ? "" : "-inactive"
    property real highlight: hot ? 1 : 0
    // Compensate for the translucent hot face composited over the resting one.
    readonly property real restingOpacity: (1 - highlight) / (1 - 0.85 * highlight)
    Behavior on highlight {
        id: fade
        enabled: face.enabled && !face.held
        NumberAnimation {
            duration: fade.targetValue === 1 ? (face.closeButton ? 40 : 80) : (face.closeButton ? 176 : 160)
        }
    }
    // The native halo falls to about three quarters of its previous opacity
    // per pixel outside the bottom edge. Paint the rings outside the face.
    Item {
        parent: face.haloLayer ?? face
        z: face.originals ? 1 : 0
        x: face.haloPosition.x
        y: face.haloPosition.y
        width: face.width
        height: face.height
        opacity: face.highlight
        visible: opacity > 0
        Image {
            x: -10
            y: -9
            source: face.originals && face.originals + "glow.png"
        }
        KSvg.SvgItem {
            anchors.fill: parent
            anchors.margins: -12 * face.height / 20
            visible: !face.originals && face.scaledArtwork === face.artwork
            imagePath: face.artwork
            elementId: "hover-glow"
        }
        Repeater {
            model: face.scaledArtwork === face.artwork ? 0 : 12
            delegate: Rectangle {
                required property int index
                readonly property real pixel: face.height / 20
                anchors.fill: parent
                anchors.margins: -(index + 1) * pixel
                radius: (4 + index) * pixel
                color: "transparent"
                border.width: pixel
                border.color: face.closeButton ? "#ff805e" : "#60d2ff"
                opacity: face.closeButton ? 0.66 * Math.pow(0.71, index) : 0.8 * Math.pow(0.76, index)
            }
        }
    }
    component FaceLayer: KSvg.SvgItem {
        // KSvg rasterizes the element at an integer item size. A 40-pixel
        // Maximize cell at 150% is 26⅔ logical pixels wide.
        readonly property real rasterScale: Number.isInteger(face.width) && Number.isInteger(face.height) ? 1 : face.outputScale
        width: Math.round(face.width * rasterScale)
        height: Math.round(face.height * rasterScale)
        scale: 1 / rasterScale
        transformOrigin: Item.TopLeft
        smooth: false
        visible: !face.originals
        imagePath: face.scaledArtwork
    }
    FaceLayer {
        elementId: face.restingState + "-center"
        opacity: face.restingOpacity
    }
    FaceLayer {
        elementId: "hover" + face.suffix + "-center"
        opacity: face.highlight
    }
    Image {
        source: face.originals && face.originals + face.restingState + ".png"
        opacity: face.restingOpacity
    }
    Image {
        source: face.originals && face.originals + "hover" + face.suffix + ".png"
        opacity: face.highlight
    }
}
