import QtQuick
import org.kde.kwin.private.kdecoration as KDecoration

Item {
    KDecoration.Bridge {
        id: previewBridge
        plugin: "org.kde.kwin.aurorae"
        theme: "org.chicago95.setup-preview"
    }

    KDecoration.Settings {
        id: previewSettings
        bridge: previewBridge.bridge
    }

    KDecoration.Decoration {
        anchors.fill: parent
        bridge: previewBridge.bridge
        settings: previewSettings
        Component.onCompleted: {
            if (client) {
                client.caption = "Run";
                client.active = true;
            }
        }
    }
}
