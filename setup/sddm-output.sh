#!/bin/sh
# Run as the greeter account, with the Plasma output profile on stdin.
set -eu
cd "$HOME"
profile=.config/kwinoutputconfig.json
original=$profile.chicago95-original
absent=$profile.chicago95-absent
case "$1" in
install)
    umask 077
    mkdir -p .config
    if [ ! -e "$original" ] && [ ! -e "$absent" ]; then
        if [ -e "$profile" ]; then cp -p "$profile" "$original"; else touch "$absent"; fi
    fi
    tmp=$(mktemp "$profile.XXXXXX")
    trap 'rm -f "$tmp"' EXIT
    cat > "$tmp"
    mv "$tmp" "$profile"
    ;;
restore)
    if [ -e "$original" ]; then
        mv "$original" "$profile"
    elif [ -e "$absent" ]; then
        rm -f "$profile" "$absent"
    fi
    ;;
esac
