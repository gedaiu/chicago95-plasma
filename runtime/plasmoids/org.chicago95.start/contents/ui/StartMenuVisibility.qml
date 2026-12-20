import org.kde.plasma.workspace.dbus

DBusServiceWatcher {
    signal launchRequested

    function toggle() {
        if (typeof SessionBus === "undefined") {
            launchRequested();
            return;
        }
        SessionBus.asyncCall({
            service: "org.chicago95.StartMenu",
            path: "/StartMenu",
            iface: "org.chicago95.StartMenu",
            member: "toggle"
        }, () => {}, reply => {
            // Retry only undelivered calls. A timed-out toggle may already have run.
            if (["ServiceUnknown", "NameHasNoOwner", "UnknownObject", "UnknownInterface", "UnknownMethod"].some(code => reply.error.name === "org.freedesktop.DBus.Error." + code))
                launchRequested();
        });
    }

    busType: BusType.Session
    watchedService: "org.chicago95.StartMenu.Visible"
}
