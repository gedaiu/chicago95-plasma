#!/bin/sh
# Use a physical-pixel canvas for the 2000 artwork. Preserve an explicit
# administrator scale, and remove our default when switching themes.
set -eu
conf=${2:-/etc/plymouth/plymouthd.conf}
scale=$(kreadconfig6 --file "$conf" --group Daemon --key DeviceScale)
case "$1" in
enable)
    if [ -z "$scale" ]; then
        kwriteconfig6 --file "$conf" --group Chicago95 --key InstalledDeviceScale true
        kwriteconfig6 --file "$conf" --group Daemon --key DeviceScale 1
    fi
    ;;
restore)
    if [ "$(kreadconfig6 --file "$conf" --group Chicago95 --key InstalledDeviceScale)" = true ]; then
        if [ "$scale" = 1 ]; then
            kwriteconfig6 --file "$conf" --group Daemon --key DeviceScale --delete
        fi
        kwriteconfig6 --file "$conf" --group Chicago95 --key InstalledDeviceScale --delete
    fi
    ;;
esac
