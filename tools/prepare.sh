#!/bin/bash
# prepare.sh : builds the helpers in the test folder (only when the source is newer)
. "$(dirname "$(readlink -f "$0")")/box.sh"
mkdir -p "$P/tmp/bin" "$P/logs"
for f in inp tick; do [ "$P/tmp/bin/$f.exe" -nt "$T/$f.cs" ] || mcs -out:"$P/tmp/bin/$f.exe" "$T/$f.cs" || exit 1; done
l=$P/tmp/bin/second_ip.so; [ "$l" -nt "$T/second_ip.c" ] || gcc -O2 -shared -fPIC -o "$l" "$T/second_ip.c" || exit 1
