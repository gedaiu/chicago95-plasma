# Executed after plasma_session.COMMON in the nested compositor.
set -eu
cd "$WORK"
python3 "$WORK/qt.py" org.chicago95.gallery.focus "Gallery focus" >focus.log 2>&1 &
states=(active inactive interaction)
options=()
if [ "$GALLERY_PAGE" = views ]; then
    states=(views)
    options=(--views)
fi
for renderer in gtk3 gtk4 qt; do
    python3 "$WORK/eis_pointer.py" move:790,550
    if [[ "$renderer" == gtk* ]]; then
        GTK_THEME=$(sed -n 's/^gtk-theme-name=//p' "$HOME/.config/gtk-${renderer#gtk}.0/settings.ini")
        export GTK_THEME
        test -s "$HOME/.themes/$GTK_THEME/gtk-${renderer#gtk}.0/gtk.css"
    else
        unset GTK_THEME
    fi
    rm -f "gallery-$renderer-select" "gallery-$renderer-selected" "gallery-$renderer-client.json"
    python3 "$REPO/tests/visual/gallery/render.py" "$renderer" "${options[@]}" >"gallery-$renderer.log" 2>&1 &
    child=$!
    for state in "${states[@]}"; do
        cat >"arrange-$renderer-$state.js" <<EOF
const windows = workspace.windowList();
const gallery = windows.find(w => w.caption === 'Controls');
const focus = windows.find(w => w.caption === 'Gallery focus');
if (gallery && focus) {
    const size = gallery.frameGeometry;
    focus.frameGeometry = {x: 620, y: 440, width: 120, height: 90};
    gallery.frameGeometry = {x: 20, y: 16, width: size.width, height: size.height};
    workspace.activeWindow = '$state' === 'inactive' ? focus : gallery;
}
EOF
        for attempt in $(seq 1 20); do
            kill -0 "$child"
            kwin_script "$WORK/arrange-$renderer-$state.js" "arrange-$renderer-$state-$attempt"
            sleep .25
            cat >"probe.js" <<EOF
const w = workspace.windowList().find(w => w.caption === 'Controls');
if (w && w.active === ('$state' !== 'inactive') && w.frameGeometry.x === 20) {
    // GTK 3 reports its classic painted frame in the surface's shadow insets.
    const b = '$renderer' === 'gtk3' && '$GALLERY_GTK3_BUFFER' === '1' ? w.bufferGeometry : w.frameGeometry;
    console.warn('gallery-bounds ' + JSON.stringify(['$renderer','$state',b.x,b.y,b.width,b.height,w.noBorder]));
}
EOF
            kwin_script "$WORK/probe.js" "probe-$renderer-$state-$attempt"
            if grep -Fq "gallery-bounds [\"$renderer\",\"$state\"" "$GALLERY_LOG"; then break; fi
        done
        grep -Fq "gallery-bounds [\"$renderer\",\"$state\"" "$GALLERY_LOG"
        if [ "$state" = interaction ]; then
            if [ "$renderer" = gtk4 ]; then
                # Wayland requires a recent input serial to publish the primary selection.
                entry=$(python3 "$REPO/tests/visual/gallery/registration.py" \
                    "$WORK/gallery-$renderer-active.png" "$GALLERY_SCALE" entry/text)
                python3 "$WORK/eis_pointer.py" "move:$entry" "click:left"
            fi
            touch "gallery-$renderer-select"
            for tick in $(seq 1 30); do
                [ -f "gallery-$renderer-selected" ] && break
                sleep .1
            done
            test -f "gallery-$renderer-selected"
            point=$(python3 "$REPO/tests/visual/gallery/registration.py" "$WORK/gallery-$renderer-active.png" "$GALLERY_SCALE")
            python3 "$WORK/eis_pointer.py" "move:$point"
        fi
        sleep .8
        spectacle -b -n -f -o "$WORK/gallery-$renderer-$state.png"
    done
    kill "$child"
    wait "$child" || true
done
