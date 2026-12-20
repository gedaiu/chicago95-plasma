import QtQuick
import "quickLaunchBand.js" as Band

// The originals' toolbar separator on the taskbar (tests/test_taskbar_reference.py): after a 2px gap an
// etched line (shadow, then white) as tall as the buttons, 2px of face, then a 3px grip 18px tall (white
// left and top, shadow right and bottom), then 4px before the next item. Bottom-aligned like the
// buttons. The gap before the line is the look's: 2px, 3px on 2000 after its wider Start button.
// A draggable one shows the left-right cursor and reports where its left edge is dragged to, in its parent.
Item {
    id: separator

    SeparatorStyle {
        id: metrics
    }

    property url artwork
    property bool draggable: false
    signal dragged(int x)
    signal released(int x)
    property color shadow: metrics.shadow
    property color white: metrics.highlight

    property int lead: Band.metrics().separatorLead
    readonly property int lineHeight: metrics.lineHeight
    readonly property int gripHeight: metrics.gripHeight

    implicitWidth: Band.separatorWidth(lead)
    implicitHeight: lineHeight

    Image {
        id: gripImage
        source: separator.artwork
        visible: source.toString() !== ""
        x: separator.lead
        // The native 120-DPI rail is bottom-aligned, two device pixels above the panel edge.
        y: separator.height - height + 1 / 1.25
        smooth: false
    }

    Item {
        visible: !gripImage.visible
        x: separator.lead
        y: separator.height - separator.lineHeight
        width: 7
        height: separator.lineHeight

        Rectangle {
            x: 0
            width: 1
            height: parent.height
            color: separator.shadow
        }
        Rectangle {
            x: 1
            width: 1
            height: parent.height
            color: separator.white
        }

        Item {
            x: metrics.gripLeft
            y: metrics.gripTop
            width: 3
            height: separator.gripHeight
            Rectangle {
                x: 0
                y: 0
                width: 1
                height: parent.height - 1
                color: separator.white
            }
            Rectangle {
                x: 0
                y: 0
                width: 2
                height: 1
                color: separator.white
            }
            Rectangle {
                x: 2
                y: 0
                width: 1
                height: parent.height
                color: separator.shadow
            }
            Rectangle {
                x: 0
                y: parent.height - 1
                width: 3
                height: 1
                color: separator.shadow
            }
        }
    }

    MouseArea {
        anchors.fill: parent
        enabled: separator.draggable
        hoverEnabled: true
        preventStealing: true
        cursorShape: Qt.SizeHorCursor
        property int grabbedAt
        function leftEdge(mouse) {
            return Math.round(mapToItem(separator.parent, mouse.x - grabbedAt, 0).x);
        }
        onPressed: mouse => grabbedAt = mouse.x
        onPositionChanged: mouse => {
            if (pressed)
                separator.dragged(leftEdge(mouse));
        }
        onReleased: mouse => separator.released(leftEdge(mouse))
    }
}
