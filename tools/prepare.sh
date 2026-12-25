#!/bin/bash
# prepare.sh : builds the two helpers in the test folder (only when the source is newer)
. "$(dirname "$(readlink -f "$0")")/box.sh"
mkdir -p "$P/tmp/bin" "$P/logs"
for f in inp tick; do [ "$P/tmp/bin/$f.exe" -nt "$T/$f.cs" ] || mcs -out:"$P/tmp/bin/$f.exe" "$T/$f.cs" || exit 1; done
