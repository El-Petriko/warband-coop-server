#!/bin/bash
# client-libs.sh : puts the 64-bit DirectX files next to the TEST game (the client is 64-bit; the old files there were 32-bit).
# Sources are already on disk: Microsoft's June 2010 redistributable from the winetricks cache, and DXVK from Proton.
. "$(dirname "$(readlink -f "$0")")/box.sh"
set -e; X=$HOME/.cache/winetricks/directx9/directx_Jun2010_redist.exe; K=$P/removed/x86; W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
7z e -y -o"$W" "$X" Jun2010_d3dx9_43_x64.cab Jun2010_D3DCompiler_43_x64.cab >/dev/null
for c in "$W"/*.cab; do cabextract -q -d "$W" -F '*.dll' "$c" 2>/dev/null; done
cp "$P/proton/files/lib/wine/dxvk/x86_64-windows/d3d9.dll" "$W/"; mkdir -p "$K"
for f in d3d9 d3dx9_43 D3DCompiler_43; do
  file "$W/$f.dll" | grep -q 'PE32+' || { echo "$f is not 64-bit"; exit 1; }
  [ -f "$P/game/$f.dll" ] && file "$P/game/$f.dll" | grep -q 'PE32 ' && mv -n "$P/game/$f.dll" "$K/"
  cp -f "$W/$f.dll" "$P/game/$f.dll"
done
file "$P"/game/{d3d9,d3dx9_43,D3DCompiler_43}.dll | cut -c1-140
