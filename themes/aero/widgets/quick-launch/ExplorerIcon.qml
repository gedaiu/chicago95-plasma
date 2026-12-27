import QtQuick
import QtCore

Image {
    required property bool fileManager
    height: width
    source: {
        if (!fileManager)
            return "";
        const icons = "icons/Windows-7-SVG/";
        const nativeSize = width === 32 && (Window.window?.devicePixelRatio ?? Screen.devicePixelRatio) === 1;
        const explorer = nativeSize ? StandardPaths.locate(StandardPaths.GenericDataLocation, icons + "taskbar/32/system-file-manager.png").toString() : "";
        if (explorer)
            return explorer;
        return StandardPaths.locate(StandardPaths.GenericDataLocation, icons + "scalable/aero/file-manager.svg");
    }
    fillMode: Image.PreserveAspectFit
    mipmap: true
}
