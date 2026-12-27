#!/bin/bash
# e2e_battle.sh : one real client on a new test world: character, recruits, field battles until one costs men, map, save, restart, return.
# The menu only gives recruits and a looter party; the battle servers fight the battles and write the results. Takes about 4-6 minutes.
# Proof: server logs and the result file of the battle server, compared with the party before, after and after the restart. OCR only finds the way.
# COOP_SLOW=N waits N times longer everywhere, for a bad line (tests/e2e_remote.sh); it does not click more often.
# Needs Steam running. Refuses to start if the test server or client already runs, and stops only what it started.
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
. tools/box.sh; . tools/spoils.sh
. tests/e2e_common.sh
C=tools/client-test.sh; S=tools/server-test.sh; L=$P/game/Logs/coop_campaign_server.log; NAME=Test$RANDOM; t0=$SECONDS; IPC=$P/game/WSE/CoopCampaign; SLOW=${COOP_SLOW:-1}
[[ $SLOW =~ ^[1-9]$ ]] || { echo "bad COOP_SLOW"; exit 2; }
[ -z "$(coop_pids server)$(coop_pids client1)" ] || { echo "test server or client already runs"; exit 1; }
sync_module; slow_frames
W=$(mktemp -d); catcher=
clean() { [ -n "$catcher" ] && kill $catcher 2>/dev/null; catcher=; rm -rf "$W"; $C stop; $S stop; }
trap 'trap - EXIT; clean' EXIT
trap 'exit 130' INT TERM
say() { echo "[$((SECONDS-t0))s] $*"; }
# again WHY : bad luck in the game (bandits on the road, a lost battle) is not a fault: new world, 4 at most
again() { [ "${WORLD:-1}" -lt 4 ] || { say "FAIL: $1 on 4 worlds"; exit 1; }
  say "$1 on world ${WORLD:-1}; starting over"; trap - EXIT; clean; WORLD=$((${WORLD:-1}+1)) exec bash tests/e2e_battle.sh; }
fail() { say "FAIL: $*"; tail -5 "$L" | cut -c1-200
  if $C text >"$P/logs/e2e_battle-fail.txt" 2>/dev/null; then grep -qiE 'serial|key' "$P/logs/e2e_battle-fail.txt" || $C shot "$P/logs/e2e_battle-fail.png"; fi
  grep -qE "LORD SALDIRDI: .*oyuncu=#|HARITA ETKILESIM: $NAME <->" "$L" && again AMBUSHED
  exit 1; }
# has SECONDS REGEX [COUNT] : waits until the server log has COUNT such lines
has() { local i; for ((i=0; i<$1*2*SLOW; i++)); do [ "$(grep -cE "$2" "$L")" -ge "${3:-1}" ] && return; sleep .5; done; return 1; }
nap() { sleep $(($1*SLOW))e-1; }   # tenths of a second
sees() { [ -n "$($C where "$1")" ]; }
click() { $C click $1 $2 >/dev/null; $C move 900 300 >/dev/null; }   # the mouse moves away: OCR cannot read a highlighted line
# go WORD NEXT : clicks WORD until the screen with NEXT appears
go() { local i seen xy; for ((i=0; i<15*SLOW; i++)); do seen=$($C where "$1|$2"); grep -qE " ($2)" <<<"$seen" && return
  xy=$(grep -m1 -E " ($1)" <<<"$seen" | cut -d' ' -f1,2); [ -n "$xy" ] && click $xy; sleep .3; done; fail "no '$2' after '$1'"; }
# at X Y NEXT : clicks a fixed place until the screen with NEXT appears; looks four times (more on a slow line) before it clicks again
at() { local i j; for ((i=0; i<4; i++)); do click $1 $2; for ((j=0; j<4*SLOW; j++)); do sleep .3; sees "$3" && return; done; done; fail "no '$3' after click $1 $2"; }
# men : waits for the next 15 s sample of the party; sets PARTY GOLD TOTAL UNITS ("troop:men/wounded ...")
men() { local n; n=$(grep -c 'TEST TRUPA: .* id=#0 ' "$L"); has 25 'TEST TRUPA: .* id=#0 ' $((n+1)) || fail "no party sample"; parse "$(grep 'TEST TRUPA: .* id=#0 ' "$L" | tail -1)"; }
parse() { [[ $1 =~ parti=#([0-9]+)\ .*altin=(-?[0-9]+)\ toplam=([0-9]+)\ birlik=\ *(.*) ]] || fail "unreadable: $1"
  PARTY=${BASH_REMATCH[1]} GOLD=${BASH_REMATCH[2]} TOTAL=${BASH_REMATCH[3]} UNITS=$(tr -d '\r' <<<"${BASH_REMATCH[4]}"); }
sizes() { sed 's#/[0-9]*##g' <<<"$1"; }   # without the wounded, who heal as time passes
game() { ps -o pid=,comm= -p "$(coop_pids client1 | paste -sd,)" | awk '/Main Thread/{print $1}'; }

$S start --test-world && $S battles || exit 1
$C start || fail "client did not start"
has 40 'KATILDI: .*yeni=1' && has 10 'HELLO OK' || fail "player did not enter as new"
go Male veteran; go veteran apprentice; go apprentice university; go university Wanderlust; go Wanderlust destiny; go destiny 'Praven|Swadia'; go 'Praven|Swadia' visible
$C click 460 350 >/dev/null; $C key 23 >/dev/null; $C key 08 30 >/dev/null; $C type $NAME >/dev/null; $C click 512 455 >/dev/null
has 10 "KARAKTER: .* ad=$NAME gecerli=1" || fail "character not created"
banner=; for ((i=0; i<25*SLOW; i++)); do if sees 'awarded|honour|carry'; then banner=1; $C click 300 300 >/dev/null; nap 5
  elif [ -n "$banner" ] && sees 'March|Not|Inventor|Charact|Repor'; then break; fi; sleep .3; done
[ $i -lt $((25*SLOW)) ] || fail "banner screen not seen or not closed (seen=${banner:-0})"
PID=$(game); [[ $PID =~ ^[0-9]+$ ]] || fail "client process not clear: '$PID'"
say "character $NAME created, client process $PID"

# ten trained men and ten recruits: enough to win, green enough to lose somebody
at 159 749 CHEAT; at 340 594 'denars|renown'; at 193 685 'Upgrade|Wound|Heal'
for y in 472 513 472; do click 341 $y; nap 7; done
men; [ "$TOTAL" -gt 10 ] || fail "no recruits: $UNITS"; say "party #$PARTY: $TOTAL men, gold $GOLD"
click 341 717; nap 8

for ((id=1; id<=4; id++)); do
  # the wounded heal between a sample and the battle, so wait until nobody is wounded: only then the comparison below is exact
  [ $id = 1 ] || { at 159 749 CHEAT; at 340 594 'denars|renown'; men
    for ((i=0; i<20; i++)); do [[ ${UNITS#* } =~ /[1-9] ]] || break; men; done; [ $i -lt 20 ] || fail "still wounded after 5 minutes: $UNITS"; }
  at 341 717 'Teleport|relation'
  units=$UNITS total=$TOTAL gold=$GOLD
  # the campaign deletes the result file after use, sometimes within 0.1 s, so keep a copy of it while it is there
  rm -f "$W"/*; python3 -B tests/battle_catch.py "$IPC" "$W" & catcher=$!
  click 341 678; has 10 "SAVAS.BASLADI: id=#$id .*oyuncu=$NAME vs Looters" || fail "battle $id did not start"
  has 60 "SAVAS.HAZIR: id=#$id " || fail "battle scene $id not ready"
  slot=$(grep -oE "SAVAS.HAZIR: id=#$id slot=[0-9]+" "$L" | grep -oE '[0-9]+$'); B=$P/game/Logs/coop_battle_$slot.log
  sleep 5
  for ((i=0; i<150; i++)); do grep -qE "SAVAS.BITTI: id=#$id |SAVAS.IPTAL" "$L" && break
    [ $i -lt $((5*SLOW)) ] && { $C key 70 >/dev/null; sleep .4; $C key 72 >/dev/null; }; sleep 1.5; done   # F1, F3: everybody charges
  has 1 "SAVAS.BITTI: id=#$id " || fail "battle $id did not end"
  kill $catcher; wait $catcher 2>/dev/null; catcher=
  sonu=$(grep -aE "SAVAS.SONU: id=#$id " "$B" | tail -1 | tr -d '\r')
  [[ $sonu == *oyuncu=1\ sonucsuz=0* ]] || fail "battle server: '$sonu'"
  # a won battle keeps the player on the field, as in vanilla: Tab leads back to the map
  for ((i=0; i<4; i++)); do sleep 2; $C key 09 >/dev/null; has 10 'KATILDI: .*yeni=0' $id && break; done
  has 40 'KATILDI: .*yeni=0' $id && has 10 'HELLO OK' $((id+1)) || fail "client did not come back from battle $id"
  [ "$(game)" = "$PID" ] || fail "other client process after battle $id: $(game)"
  [[ $sonu == *kazanan=0* ]] || again "LOST battle $id"
  leave ${COOP_CLIENT:-1} || fail "no map after the spoils of battle $id"
  [ "$(grep -c "TEST TRUPA: .* id=#$id " "$L")" = 1 ] || fail "result of battle $id not applied exactly once"
  parse "$(grep "TEST TRUPA: .* id=#$id " "$L")"
  # every stack must be what it was, less the dead in the result file, plus its wounded; the leader is left out
  # only the result: the commit file next to it has the same battle and winner, but no troops
  python3 - "$units" "$UNITS" "$id" "$W"/*" res.ini" <<'PY' || fail "party is not what the result says: $units, then $UNITS"
import re, sys
def party(s): return {int(t): (int(n), int(w)) for t, n, w in re.findall(r"(\d+):(\d+)/(\d+)", s.split(None, 1)[1])}
for f in sys.argv[4:]:
    d = dict(l.strip().split("=", 1) for l in open(f, encoding="utf-8", errors="replace") if "=" in l)
    if d.get("battle id") == sys.argv[3] and d.get("winner") == "0": break
else: sys.exit("no result file seen for this battle")
want = party(sys.argv[1])
for i in range(int(d["p0 n"])):
    t, dead, wnd = (int(d[f"p0 s{i} {k}"]) for k in ("t", "dead", "wnd"))
    n, w = want[t]; want[t] = (n - dead, w + wnd)
want = {t: v for t, v in want.items() if v[0]}
sys.exit(0 if want == party(sys.argv[2]) else f"expected {want}, got {party(sys.argv[2])}")
PY
  u=$UNITS t=$TOTAL g=$GOLD; men
  [ "$(grep -c "SAVAS.BITTI: id=#$id " "$L")" = 1 ] && [ "$(sizes "$UNITS")" = "$(sizes "$u")" ] || fail "result of battle $id applied again: $u, then $UNITS"
  say "battle $id won and applied once: $total men to $t, gold $gold to $g; back on the map, same client process"
  [ "$t" -lt "$total" ] && break
done
[ $id -le 4 ] || fail "four battles without a loss: the change of the party is not proven"

units=$UNITS gold=$((GOLD+$(paid "$L" $PARTY "$(grep "TEST TRUPA: .* id=#0 " "$L" | tail -1)"))) party=$PARTY
$S save || fail "not saved"
$C stop; $S stop; $S start --load-game --test-world && $S battles || fail "servers did not start from the save"
$C start || fail "client did not start again"
has 40 'KATILDI: .*yeni=0' || fail "player did not come back as known"
men; parse "$(unpaid "$L" | grep "TEST TRUPA: .* id=#0 " | tail -1)"; [ "$PARTY" = "$party" ] && grep -qE -- "-> #[0-9]+ $NAME .*parti=#$party " "$L" || fail "other character or party: #$party, then #$PARTY"
[ "$(sizes "$UNITS")" = "$(sizes "$units")" ] && [ "$GOLD" = "$gold" ] || fail "other state after restart: $units gold $gold, then $UNITS gold $GOLD"
grep -q 'KARAKTER: ' "$L" && fail "character created again"
say "after restart: $NAME, party #$PARTY, $TOTAL men, gold $GOLD, as before"

trap - EXIT; clean
[ -z "$(coop_pids server)$(coop_pids client1)" ] || { echo "processes left"; exit 1; }
ss -lun | grep -qE ':724[013] ' && { echo "UDP 7240, 7241 or 7243 still taken"; exit 1; }
say "PASS on world ${WORLD:-1}"
