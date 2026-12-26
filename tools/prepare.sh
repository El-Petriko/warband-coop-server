#!/bin/bash
# prepare.sh : builds the helpers in the test folder (only when the source is newer)
. "$(dirname "$(readlink -f "$0")")/box.sh"
mkdir -p "$P/tmp/bin" "$P/logs"
for f in "$T/inp.cs" "$T/../launcher/tick.cs"; do e=$P/tmp/bin/$(basename "$f" .cs).exe
  [ "$e" -nt "$f" ] || mcs -out:"$e" "$f" || exit 1; done
