#!/bin/bash
# run_all.sh : every automatic test. The author's suites run in parallel, on a throwaway copy of mod/, without network.
# Needs one finished build of the module in the test folder (ID_*.py and scripts.txt come from there).
# With --no-e2e the game is not started. Then every tests/e2e_*.sh, one at a time because they share the game. Exit 0 only if all pass.
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
. tools/box.sh
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; bad=0
cp -r mod "$W/mod"; cp launcher/py2run.py "$W/"; need lua5.1
# the Lua 5.1 library: Arch, then Debian (liblua5.1-0-dev or only liblua5.1-0)
LUA_LIB=$(ls /usr/lib/liblua5.1.so /usr/lib/*-linux-gnu/liblua5.1.so /usr/lib/*-linux-gnu/liblua5.1.so.0 2>/dev/null | head -1)
[ -n "$LUA_LIB" ] || { echo "missing the Lua 5.1 library (see docs/mediu-de-lucru.md)"; exit 1; }
ln -s "$LUA_LIB" "$W/lua5164.dll"
cp "$P"/build/module_system/ID_*.py "$W/mod/module_system/" || { echo "no module build in $P/build"; exit 1; }
mkdir -p "$W/built"; cp "$P/game/Modules/CoopCampaign/scripts.txt" "$W/built/"
# 1200 s only stops a test that hangs: a hot laptop may keep these waiting for minutes.
box() { bwrap --unshare-all --die-with-parent "${ROOTFS[@]}" --ro-bind /etc /etc \
  --proc /proc --dev /dev --tmpfs /tmp --tmpfs /home --bind "$W" /w --clearenv --setenv PATH /usr/bin --setenv HOME /tmp --setenv LANG C.UTF-8 \
  --setenv PYTHONDONTWRITEBYTECODE 1 --chdir /w/mod timeout 1200 "$@"; }
names=(); pids=()
job() { local n=$1; shift; "$@" >"$W/$n.log" 2>&1 & names+=("$n"); pids+=($!); }
grep -oP '^class \K\w+(?=\(.*Test)' mod/tools/test_coop_phase_ab.py | awk -v w="$W" '{print > (w "/part" NR%6)}'
for i in 0 1 2 3 4 5; do job logic$i box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/test_coop_phase_ab.py $(cat "$W/part$i"); done
cp mod/tools/test_coop_phase_ab.py "$W/mod/module_system/"; cp tests/logic_ransom.py tests/logic_quest_sound.py tests/logic_ghosts.py tests/logic_pause.py tests/logic_battle.py tests/logic_talk.py tests/logic_text.py tests/logic_quests.py tests/logic_life.py tests/logic_fiefs.py tests/logic_realm.py tests/logic_arena.py tests/logic_chars.py tests/logic_char.py tests/logic_loot.py tests/logic_spoils.py tests/logic_menus_two.py tests/logic_talk_two.py tests/logic_quests_two.py tests/logic_world_two.py tests/logic_rechecks.py tests/logic_village.py tests/logic_icon.py tests/logic_loading.py "$W/mod/tools/" # it takes the campaign in memory from there
job quest_sound box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_quest_sound.py
job ghosts box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_ghosts.py
job ransom box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_ransom.py
job pause box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_pause.py
job battle box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_battle.py
job char box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_char.py
job icon box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_icon.py
job loading box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_loading.py
job loot box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_loot.py
job spoils box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_spoils.py
job menus_two box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_menus_two.py
job talk box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_talk.py
job talk_two box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_talk_two.py
job quests_two box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_quests_two.py
job world_two box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_world_two.py
job text box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_text.py
job rechecks box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_rechecks.py
job quests box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_quests.py SameQuestTests KingdomTests PassedHimByTests
for t in handed_in run_out given_up; do job quests_$t box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_quests.py EveryQuestTests.test_$t; done
job life box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_life.py
job fiefs box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_fiefs.py
job realm box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_realm.py
job chars box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_chars.py
job arena box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_arena.py
job village box python3 /w/py2run.py /w/mod/module_system /w/mod/tools/logic_village.py
job sim timeout 1200 python3 -B tests/sim.py tests/scenarii/*.txt
job sim_random timeout 1200 python3 -B tests/sim.py --random 100 --seed 1
job ipc box python3 tools/test_coop_ipc.py
job metrics box python3 tools/test_connection_metrics.py
job strings box python3 tools/validate_coop_strings.py
job compiled box python3 tools/run_coop_tests.py --module-dir /w/built
# Each launcher test has its own temporary folder and free ports, so they run eight at a time, one process per test.
launcher() { grep -oP '^    def \Ktest_\w+' tests/test_launcher.py | xargs -P 8 -I{} sh -c 'python3 tests/test_launcher.py LauncherTest.{} >"$0/py-{}" 2>&1 || { echo "FAIL {}"; tail -8 "$0/py-{}"; exit 1; }' "$W" &&
  echo "PASS $(ls "$W"/py-* | wc -l) launcher tests"; }
job launcher launcher
for t in tests/test_*.py; do [ $t = tests/test_launcher.py ] || job "$(basename $t .py)" timeout 300 python3 -B $t; done
for i in "${!pids[@]}"; do
  if wait ${pids[i]}; then r=ok; else r=FAIL; bad=1; fi
  echo "$r ${names[i]}: $(grep -E '^Ran |OK|PASS|passed' "$W/${names[i]}.log" | tail -2 | tr '\n' ' ' | cut -c1-120)"
  [ $r = ok ] || tail -8 "$W/${names[i]}.log"
done
[ "$1" = --no-e2e ] && { echo "e2e tests skipped"; exit $bad; }
for t in tests/e2e_*.sh; do [ -e "$t" ] || { echo "MISSING e2e tests: nothing has been proven in the game"; bad=1; continue; }
  if bash "$t"; then echo "ok $t"; else echo "FAIL $t"; bad=1; fi; done
exit $bad
