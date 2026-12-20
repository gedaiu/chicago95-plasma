import QtQuick
import QtQuick.Window
import org.kde.kirigami as Kirigami

// A taskbar icon is a small texture. Avoid sampling it between output pixels
// when the panel's fractional cell widths accumulate along the taskbar.
Kirigami.Icon {
    id: icon
    property real desiredX: 0
    property real desiredY: 0
    readonly property real pixelScale: Window.window?.devicePixelRatio ?? Screen.devicePixelRatio
    // Taskbar cells are translated, not rotated or scaled. Reading every
    // ancestor's position keeps the binding live when a cell is moved.
    readonly property point sceneOrigin: {
        let x = 0;
        let y = 0;
        for (let item = parent; item; item = item.parent) {
            x += item.x;
            y += item.y;
        }
        return Qt.point(x, y);
    }
    function aligned(origin, offset) {
        return Math.round((origin + offset) * pixelScale) / pixelScale - origin;
    }
    x: aligned(sceneOrigin.x, desiredX)
    y: aligned(sceneOrigin.y, desiredY)
    // Kirigami requests a whole logical icon size from QIcon. Preserve that
    // request, but make the resulting texture occupy whole output pixels.
    transformOrigin: Item.TopLeft
    scale: width > 0 ? Math.round(width * pixelScale) / (width * pixelScale) : 1
    roundToIconSize: false
}
