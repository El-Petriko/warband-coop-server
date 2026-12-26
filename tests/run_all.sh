#!/bin/bash
# run_all.sh : every automatic test. The author's suites run in parallel, on a throwaway copy of mod/, without network.
# Needs one finished build of the module in the test folder (ID_*.py and scripts.txt come from there).
# With --no-e2e the game is not started. Then tests/test_*.py, then every tests/e2e_*.sh, one at a time because they share the game. Exit 0 only if all pass.
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
. tools/box.sh
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; bad=0
cp -r mod "$W/mod"; cp launcher/py2run.py "$W/"; ln -s /usr/lib/liblua5.1.so "$W/lua5164.dll"
cp "$P"/build/module_system/ID_*.py "$W/mod/module_system/" || { echo "no module build in $P/build"; exit 1; }
mkdir -p "$W/built"; cp "$P/game/Modules/CoopCampaign/scripts.txt" "$W/built/"
box() { bwrap --unshare-all --die-with-parent --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib /lib64 --ro-bind /etc /etc \
  --proc /proc --dev /dev --tmpfs /tmp --tmpfs /home --bind "$W" /w --clearenv --setenv PATH /usr/bin --setenv HOME /tmp --setenv LANG C.UTF-8 \
  --setenv PYTHONDONTWRITEBYTECODE 1 --chdir /w/mod timeout 300 "$@"; }
names=(); pids=()
job() { local n=$1; shift; "$@" >"$W/$n.log" 2>&1 & names+=("$n"); pids+=($!); }
grep -oP '^class \K\w+(?=\(.*Test)' mod/tools/test_coop_phase_ab.py | awk -v w="$W" '{print > (w "/part" NR%6)}'
for i in 0 1 2 3 4 5; do job logic$i box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/test_coop_phase_ab.py $(cat "$W/part$i"); done
job ipc box python3 tools/test_coop_ipc.py
job metrics box python3 tools/test_connection_metrics.py
job strings box python3 tools/validate_coop_strings.py
job compiled box python3 tools/run_coop_tests.py --module-dir /w/built
# In the foreground: bash starts background jobs with SIGINT ignored, and the launcher test stops its host with SIGINT.
for t in tests/test_*.py; do [ -e "$t" ] || continue
  if timeout --foreground 300 python3 "$t" >"$W/py.log" 2>&1; then echo "ok $t: $(grep '^Ran ' "$W/py.log")"; else echo "FAIL $t"; tail -8 "$W/py.log"; bad=1; fi; done
for i in "${!pids[@]}"; do
  if wait ${pids[i]}; then r=ok; else r=FAIL; bad=1; fi
  echo "$r ${names[i]}: $(grep -E '^Ran |OK|PASS|passed' "$W/${names[i]}.log" | tail -2 | tr '\n' ' ' | cut -c1-120)"
  [ $r = ok ] || tail -8 "$W/${names[i]}.log"
done
[ "$1" = --no-e2e ] && { echo "e2e tests skipped"; exit $bad; }
for t in tests/e2e_*.sh; do [ -e "$t" ] || { echo "MISSING e2e tests: nothing has been proven in the game"; bad=1; continue; }
  if bash "$t"; then echo "ok $t"; else echo "FAIL $t"; bad=1; fi; done
exit $bad
