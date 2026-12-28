#!/usr/bin/env bash
# heavy.sh <command...>: one build or heavy test at a time in total; waits while the computer is hot or somebody plays.
# The lock is released when the command ends (-o: leftovers of the command do not keep it).
L=${XDG_RUNTIME_DIR:-/tmp}/coop-heavy.lock
[ "$1" = --locked ] || exec flock -o "$L" bash "$(readlink -f "$0")" --locked "$@"
shift
temp() { sensors 2>/dev/null | sed -nE 's/^(Tctl|Package id 0):[ ]*\+([0-9]+).*/\2/p' | head -1; }
playing() { local p d; for p in $(pgrep -f 'mb_warband|wse2'); do d=$(readlink "/proc/$p/cwd") || continue
  case $d/ in "$HOME"/Games/warband-coop/*) return 0;; esac; done; return 1; }
# A test with the real game cannot be paused, so it starts cooler.
start=92; case "$*" in *e2e_*|*soak*) start=85;; esac
while :; do
  t=$(temp); [ -n "$t" ] || echo "heavy: no temperature reading (lm-sensors), running without pauses for heat" >&2
  if playing; then echo "heavy: the game is being played, waiting" >&2; sleep 60
  elif [ "${t:-0}" -gt "$start" ]; then echo "heavy: ${t}C, waiting" >&2; sleep 20
  else break; fi
done
echo "heavy: ${t:-?}C, start $(date +%T)" >&2
# In a suite only the tests in memory: launcher, soak and others start real programs with time limits.
# (" /w/" = inside the box of run_all; test_battle_loading starts py2run itself, with a time limit)
# By session, not by process group: `timeout` puts its command in a group of its own.
# Builds and tests in memory are frozen above 95C and go on at 88C (fewer pauses, only near 100). The real game is not: frozen clocks would break its tests.
# The whole suite starts some 40 jobs: on 4 threads it heats less and needs fewer pauses, which made tests with time limits fail.
few=(); only=(); case "$*" in *run_all*) [ "$(nproc)" -le 4 ] || few=(taskset -c 0-3); only=(-f " /w/|sim[.]py|build-mod|py2run[.]py [^ ]*/build");; esac
setsid nice -n 19 "${few[@]}" "$@" & c=$!
trap 'pkill -CONT -s $c; pkill -TERM -s $c; exit 143' TERM INT HUP
frozen=0
case "$*" in *e2e_*|*soak*|*client-test*|*server-test*|*test_launcher*) ;; *)
  while kill -0 $c 2>/dev/null; do
    t=$(temp); t=${t:-0}
    if [ "$t" -gt 95 ]; then pkill -STOP -s $c "${only[@]}"
      while [ "$t" -gt 88 ]; do sleep 2 & wait $!; frozen=$((frozen+2)); t=$(temp); t=${t:-99}; done
      pkill -CONT -s $c; fi
    sleep 1 & wait $!
  done;;
esac
wait $c; r=$?
[ $frozen = 0 ] || echo "heavy: paused ${frozen}s for cooling" >&2
echo "heavy: exit $r, $(temp)C, $(date +%T)" >&2
exit $r
