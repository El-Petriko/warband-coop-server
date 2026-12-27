#!/bin/bash
# e2e_map.sh : one real client on a new world: enters, creates a character, travels, quits from the game menu, comes back.
# Proof comes from the server log only; the screen (OCR) is used just to know where to click. Takes about 2 minutes.
# Needs Steam running. Refuses to start if the test server or client already runs, and stops only what it started.
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
. tools/box.sh
. tests/e2e_common.sh
C=tools/client-test.sh; S=tools/server-test.sh; L=$P/game/Logs/coop_campaign_server.log; NAME=Test$RANDOM; t0=$SECONDS
[ -z "$(coop_pids server)$(coop_pids client1)" ] || { echo "test server or client already runs"; exit 1; }
sync_module; slow_frames
trap 'trap - EXIT; $C stop; $S stop' EXIT
trap 'exit 130' INT TERM
say() { echo "[$((SECONDS-t0))s] $*"; }
fail() { say "FAIL: $*"; tail -5 "$L" | cut -c1-200
  if $C text >"$P/logs/e2e_map-fail.txt" 2>/dev/null; then grep -qiE 'serial|key' "$P/logs/e2e_map-fail.txt" || $C shot "$P/logs/e2e_map-fail.png"; fi
  # Bandits or deserters may stop a lone new party. That is the game working, not a fault: say so and try again on a new world, 4 worlds at most.
  if attacked && [ "${WORLD:-1}" -lt 4 ]; then
    say "AMBUSHED on world ${WORLD:-1} ($(grep -m1 -oE "$NAME <-> .*" "$L")); starting over"; $C stop; $S stop; trap - EXIT; WORLD=$((${WORLD:-1}+1)) exec bash tests/e2e_map.sh; fi
  exit 1; }
# has SECONDS REGEX : waits for a server log line
has() { local i; for ((i=0; i<$1*2; i++)); do grep -qE "$2" "$L" && return; sleep .5; done; return 1; }
attacked() { grep -qE "LORD SALDIRDI: .*oyuncu=#|HARITA ETKILESIM: $NAME <->" "$L"; }
# go WORD NEXT : clicks WORD until the screen with NEXT appears; the mouse moves away because OCR cannot read a highlighted line
go() { local i seen xy; for ((i=0; i<15; i++)); do seen=$($C where "$1|$2"); grep -qE " ($2)" <<<"$seen" && return
  xy=$(grep -m1 -E " ($1)" <<<"$seen" | cut -d' ' -f1,2); [ -n "$xy" ] && { $C click $xy; $C move 900 300; } >/dev/null; sleep .3; done; fail "no '$2' after '$1'"; }
# the server writes every player's party and position each 15 s; sample waits for a new line and sets PARTY X Y
sample() { local re="-> #[0-9]+ $NAME .*parti=#([0-9]+) konum=\((-?[0-9]+),(-?[0-9]+)\)" n i; n=$(grep -cE -- "$re" "$L")
  for ((i=0; i<40; i++)); do [ "$(grep -cE -- "$re" "$L")" -gt "$n" ] && { [[ $(grep -E -- "$re" "$L" | tail -1) =~ $re ]]
    PARTY=${BASH_REMATCH[1]} X=${BASH_REMATCH[2]} Y=${BASH_REMATCH[3]}; return; }; sleep .5; done; fail "no position for $NAME"; }
far() { local dx=$((X - ($1))) dy=$((Y - ($2))); [ $((dx*dx+dy*dy)) -ge 4 ]; }

$S start || exit 1
$C start || fail "client did not start"
has 40 'KATILDI: .*yeni=1' && has 10 'HELLO OK' || fail "player did not enter as new"
say "entered as a new player"
go Male veteran; go veteran apprentice; go apprentice university; go university Wanderlust; go Wanderlust destiny; go destiny 'Praven|Swadia'; go 'Praven|Swadia' visible
$C click 460 350 >/dev/null; $C key 23 >/dev/null; $C key 08 30 >/dev/null; $C type $NAME >/dev/null; $C click 512 455 >/dev/null
has 10 "KARAKTER: .* ad=$NAME gecerli=1" || fail "character not created"
say "character $NAME created"
# Every new character must pick a banner. The map shows for a moment before that screen, so the map alone proves nothing.
banner=; for ((i=0; i<25; i++)); do if [ -n "$($C where 'awarded|honour|carry')" ]; then banner=1; $C click 300 300 >/dev/null
  elif [ -n "$banner" ] && [ -n "$($C where 'March|Not|Inventor|Charact|Repor')" ]; then break; fi; sleep .3; done
[ $i -lt 25 ] || fail "banner screen not seen or not closed (seen=${banner:-0})"

sample; x0=$X y0=$Y; sample; [ "$X $Y" = "$x0 $y0" ] || fail "party moves before any click: $x0,$y0 to $X,$Y"
# one click walks only 1-2 units; the camera follows the party, so repeated clicks on one side keep it going
for xy in '60 600' '960 600' '60 120' '960 120'; do
  for i in 1 2 3 4; do $C click $xy >/dev/null; sleep 3; done; sample; far $x0 $y0 && break
  attacked && fail "attacked on the road"
  [ -n "$($C where '^Wait$')" ] && $C click 340 717 >/dev/null   # walked into a town: leave it
done
far $x0 $y0 || fail "party did not travel: $x0,$y0 to $X,$Y"
say "party #$PARTY travelled from $x0,$y0 to $X,$Y"

$C key 1B >/dev/null; for i in 1 2 3 4 5; do sleep .5; xy=$($C where '^with?out' | head -1 | cut -d' ' -f1,2); [ -n "$xy" ] && break; done; [ -n "$xy" ] || fail "no game menu"
sample; p1=$PARTY x1=$X y1=$Y
$C click $xy >/dev/null; has 15 "AYRILDI: .*parti=#$p1," || fail "server did not see the player leave"
$C stop; $C start || fail "client did not start again"
has 40 'KATILDI: .*yeni=0' || fail "player did not come back as known"
sample; [ "$PARTY" = "$p1" ] || fail "other party: #$p1, then #$PARTY"
far $x1 $y1 && fail "other place: $x1,$y1, then $X,$Y"
[ "$(grep -c 'KARAKTER: ' "$L")" = 1 ] || fail "character created twice"
say "came back as $NAME, party #$PARTY, at $X,$Y"

$C stop; $S stop; trap - EXIT
[ -z "$(coop_pids server)$(coop_pids client1)" ] || { echo "processes left"; exit 1; }
ss -lun | grep -q ':7240 ' && { echo "UDP 7240 still taken"; exit 1; }
say "PASS on world ${WORLD:-1}"
