#!/bin/bash
# build-mod.sh : compiles mod/module_system into the test copy of the game (about a minute, no network, stop the game first).
. "$(dirname "$(readlink -f "$0")")/box.sh"
[ -z "$(coop_pids server)$(coop_pids client1)" ] || { echo "stop the test server and client first"; exit 1; }
B=$P/build/module_system; OUT=$P/game/Modules/CoopCampaign; L=$(readlink -f "$T/../launcher")
rm -rf "${B:?}" && cp -r "$T/../mod/module_system" "$B" && echo "export_dir = \"$OUT/\"" > "$B/module_info.py" || exit 1
STEPS=$(grep -o 'STEPS=.*"' "$B/build_module.bat" | cut -d= -f2 | tr -d '"'); [ -n "$STEPS" ] || { echo "no build steps"; exit 1; }
for s in $STEPS; do
  bwrap --unshare-all --die-with-parent --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib /lib64 --ro-bind /etc /etc \
    --proc /proc --dev /dev --tmpfs /tmp --tmpfs /home --ro-bind "$L" "$L" --bind "$B" "$B" --bind "$OUT" "$OUT" --clearenv --setenv PATH /usr/bin \
    --setenv HOME /tmp --setenv LANG C.UTF-8 --setenv PYTHONDONTWRITEBYTECODE 1 --chdir "$B" python3 "$L/py2run.py" "$B" "$s" >>"$P/logs/build.log" 2>&1 \
    || { echo "FAILED $s, see $P/logs/build.log"; exit 1; }
done; echo BUILD_OK
