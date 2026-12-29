#!/bin/bash
# verifica.sh memorie            the whole suite and the simulator (no game needed; its own temporary test folder)
# verifica.sh joc [e2e test]     the test for two in the hidden game (default tests/e2e_battle_two.sh); needs setup-test.sh joc and Steam
# Every step goes through heavy.sh: one heavy job at a time, pauses for heat, nothing while somebody plays.
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
S=${XDG_RUNTIME_DIR:-/tmp/coop-$(id -u)}/coop-verificare; mkdir -p "$S" || exit 1
run() { tools/heavy.sh bash tools/verifica.sh "$@" >"$S/${1#_}.log" 2>&1; r=$?; echo "${1#_}: exit $r, ok $(grep -c '^ok ' "$S/${1#_}.log"), log $S/${1#_}.log"
  grep -A8 -E '^FAIL|^heavy|^joc:|^\[|missing' "$S/${1#_}.log" | cut -c1-240; [ $r = 0 ] || exit 1; }
# all scenarios for two and 20 random games of 200 actions, 4 at a time
one() { n=$(basename "${1%.txt}"); case $1 in *.txt) a=("$1");; *) a=(--random 200 --seed "$1");; esac
  if timeout 600 python3 -B tests/sim.py "${a[@]}" >"$S/simlog/$n.log" 2>&1; then echo "ok $n"; else echo "FAIL $n"; tail -8 "$S/simlog/$n.log"; exit 1; fi; }
case ${1:-} in
  memorie) export COOP_TEST_DIR=${COOP_TEST_DIR:-$S/t}; run _run_all; run _sim;;
  joc) t=${2:-tests/e2e_battle_two.sh}; [ -f "$t" ] || { echo "no test $t"; exit 2; }; run _joc "$t";;
  _run_all) tools/setup-test.sh && bash tests/run_all.sh --no-e2e;;
  _sim) export S; export -f one; rm -rf "${S:?}/simlog"; mkdir -p "$S/simlog"
    { ls tests/scenarii/*.txt; seq 5201 5220; } | xargs -P4 -I{} bash -c 'one {}';;
  _joc) . tools/box.sh
    [ -f "$P/game/mb_warband.exe" ] || { echo "no test game in $P: run tools/setup-test.sh joc"; exit 1; }
    tools/build-mod.sh | tail -1; [ "${PIPESTATUS[0]}" = 0 ] || exit 1
    # runs the test, notes the highest temperature, stops it if somebody plays, lists leftovers
    bash "$2" & p=$!; trap 'kill -TERM $p 2>/dev/null; wait $p; exit 143' TERM INT HUP
    max=0; t0=$SECONDS
    while kill -0 $p 2>/dev/null; do
      t=$(sensors 2>/dev/null | sed -nE 's/^(Tctl|Package id 0):[ ]*\+([0-9]+).*/\2/p' | head -1); [ "${t:-0}" -gt $max ] && max=$t
      for q in $(pgrep -f 'mb_warband|wse2'); do case $(readlink /proc/$q/cwd)/ in "$HOME"/Games/warband-coop/*) echo "joc: the game is being played, stopping"; kill -TERM $p;; esac; done
      sleep 3 & wait $!
    done
    wait $p; r=$?
    echo "joc: exit $r, $((SECONDS-t0))s, max ${max}C, left: $(coop_pids server) $(coop_pids client1) $(coop_pids client2)"
    exit $r;;
  *) sed -n '2,3p' tools/verifica.sh; exit 2;;
esac
