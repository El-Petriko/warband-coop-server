#!/bin/bash
# prepare.sh : builds the helpers in the test folder (only when the source is newer)
. "$(dirname "$(readlink -f "$0")")/box.sh"
need mcs
mkdir -p "$P/tmp/bin" "$P/logs"
for f in "$T/inp.cs" "$T/../launcher/tick.cs"; do e=$P/tmp/bin/$(basename "$f" .cs).exe
  [ "$e" -nt "$f" ] || mcs -out:"$e" "$f" || exit 1; done
# The test client runs the same engine as the package: patched like the launcher does it, again whenever the patches change.
python3 -B - "$T/../launcher/coop" "$P/game" <<'PY' || exit 1
import os, sys
from importlib.machinery import SourceFileLoader
launcher = SourceFileLoader("coop_launcher", sys.argv[1]).load_module()
source, target, before, after, changes = launcher.patch_tables()[0]
source, target = (os.path.join(sys.argv[2], n) for n in (source, target))
read = lambda path: open(path, "rb").read()
if not os.path.exists(target) or launcher.sha256(read(target)) != after:
    data = launcher.patched(read(source), source, before, after, changes)
    open(target + ".new", "wb").write(data); os.replace(target + ".new", target)
    print("test client: engine patched again")
PY
