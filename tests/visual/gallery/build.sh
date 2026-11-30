#!/bin/sh
# Build the same i386 GUI executable for Windows 95 through Windows 7.
set -eu
output=$(realpath -m "${1:?Usage: build.sh path/to/gallery.exe}")
source_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
sdk=${MINGW32_SYSROOT:-/usr/i686-w64-mingw32/sys-root/mingw}
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
python3 "$source_dir/layout_header.py" "${2:-controls}" >layout.h
printf '1 24 "%s/gallery.manifest"\n' "$source_dir" >gallery.rc
llvm-rc /fo gallery.res gallery.rc
clang -target i686-w64-windows-gnu -march=i386 -mno-sse -isystem "$sdk/include" -I . \
    -Os -fno-stack-protector -ffreestanding -c "$source_dir/windows.c" -o gallery.obj
lld-link /subsystem:windows,4.0 /osversion:4.0 /entry:start@0 /safeseh:no "/out:$output" \
    gallery.obj gallery.res "$sdk/lib/libuser32.a" "$sdk/lib/libcomctl32.a" "$sdk/lib/libgdi32.a" "$sdk/lib/libkernel32.a"
