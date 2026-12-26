#!/bin/bash
# e2e_two.sh : NOT RUN YET with the game (written 2026-12-26, see docs/l3-doi-jucatori.md).
# Two real clients of one Steam account on a new world: two characters, two parties; only the second one travels, leaves and comes back.
# Then the same two clients on a normal server: the second one must be refused. Proof: the server log; OCR only finds the way. About 5 minutes.
# Needs Steam running and the module built from this branch. Refuses to start if the test server or a client runs, and stops only what it started.
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
. tools/box.sh
S=tools/server-test.sh; L=$P/game/Logs/coop_campaign_server.log; R=$RANDOM; NAME1=Ana$R NAME2=Dan$R; t0=$SECONDS
[ -z "$(coop_pids server)$(coop_pids client1)$(coop_pids client2)" ] || { echo "test server or client already runs"; exit 1; }
c() { COOP_CLIENT=$1 tools/client-test.sh "${@:2}"; }
clean() { c 2 stop; c 1 stop; $S stop; }   # client 2 lives in the Wine session of client 1
trap 'trap - EXIT; clean' EXIT
trap 'exit 130' INT TERM
say() { echo "[$((SECONDS-t0))s] $*"; }
fail() { local n f; say "FAIL: $*"; tail -8 "$L" | cut -c1-200
  for n in 1 2; do f=$P/logs/e2e_two-fail$n; c $n text >$f.txt 2>/dev/null && { grep -qiE 'serial|key' $f.txt || c $n shot $f.png; }; done
  # bandits on the road are the game working, not a fault: new world, 4 at most
  if grep -qE "LORD SALDIRDI: .*oyuncu=#|HARITA ETKILESIM: ($NAME1|$NAME2) <->" "$L" && [ "${WORLD:-1}" -lt 4 ]; then
    say "AMBUSHED on world ${WORLD:-1}; starting over"; trap - EXIT; clean; WORLD=$((${WORLD:-1}+1)) exec bash tests/e2e_two.sh; fi
  exit 1; }
# has SECONDS REGEX [COUNT] : waits until the server log has COUNT such lines
has() { local i; for ((i=0; i<$1*2; i++)); do [ "$(grep -cE -- "$2" "$L")" -ge "${3:-1}" ] && return; sleep .5; done; return 1; }
# go CLIENT WORD NEXT : clicks WORD until the screen with NEXT appears; the mouse moves away because OCR cannot read a highlighted line
go() { local i seen xy; for ((i=0; i<15; i++)); do seen=$(c $1 where "$2|$3"); grep -qE " ($3)" <<<"$seen" && return
  xy=$(grep -m1 -E " ($2)" <<<"$seen" | cut -d' ' -f1,2); [ -n "$xy" ] && { c $1 click $xy; c $1 move 900 300; } >/dev/null; sleep .3; done; fail "client $1: no '$3' after '$2'"; }
# create CLIENT NAME : the character, then the banner every new character must pick; one already taken by somebody is refused
create() { local i banner= w tries=0 at=(300 562 764 865); for w in 'Male veteran' 'veteran apprentice' 'apprentice university' 'university Wanderlust' 'Wanderlust destiny' 'destiny Praven|Swadia' 'Praven|Swadia visible'; do go $1 $w; done
  { c $1 click 460 350; c $1 key 23; c $1 key 08 30; c $1 type $2; c $1 click 512 455; } >/dev/null
  has 10 "KARAKTER: .* ad=$2 gecerli=1" || fail "client $1: character not created"
  for ((i=0; i<25; i++)); do if [ -n "$(c $1 where 'awarded|honour|carry')" ]; then banner=1; c $1 click ${at[(tries++ + $1 - 1) % 4]} 280 >/dev/null; sleep .5
    elif [ -n "$banner" ] && [ -n "$(c $1 where 'March|Not|Inventor|Charact|Repor')" ]; then return; fi; sleep .3; done
  fail "client $1: banner screen not seen or not closed (seen=${banner:-0})"; }
# sample : waits for the next 15 s report of both players, who go by their profile names while the test identity is on; sets PARTY, X and Y, each by client number
sample() { local n re name; for n in 1 2; do name=PROFILE$n; re="-> #[0-9]+ ${!name} \[ip=127\.0\.0\.1\].*parti=#([0-9]+) konum=\((-?[0-9]+),(-?[0-9]+)\)"
    [ $n = 1 ] && { has 25 "$re" $(($(grep -cE -- "$re" "$L")+1)) || fail "no report of $PROFILE1"; sleep .5; }
    [[ $(grep -E -- "$re" "$L" | tail -1) =~ $re ]] || fail "no report of ${!name}"
    PARTY[$n]=${BASH_REMATCH[1]} X[$n]=${BASH_REMATCH[2]} Y[$n]=${BASH_REMATCH[3]}; done; }
far() { local dx=$((X[$1] - ($2))) dy=$((Y[$1] - ($3))); [ $((dx*dx+dy*dy)) -ge 4 ]; }

$S start --two || exit 1
grep -q 'TEST IDENTITY IS ON' "$L" || fail "test identity is not on: is the module built from this branch?"
c 1 start || fail "client 1 did not start"
PROFILE1=$(strings -n 2 "$P/client-profiles/1.dat" | head -1) PROFILE2=CoopTest2; [[ $PROFILE1 =~ ^[A-Za-z0-9]+$ ]] || fail "profile of client 1 not clear: $PROFILE1"
has 40 'KATILDI: .*yeni=1' && has 10 'HELLO OK' || fail "client 1 did not enter as new"
create 1 $NAME1; say "$NAME1 created"
c 2 start || fail "client 2 did not start"
has 40 'KATILDI: .*yeni=1' 2 && has 10 'HELLO OK' 2 || fail "client 2 did not enter as another new player"
create 2 $NAME2; say "$NAME2 created"
grep -q 'AYRILDI' "$L" && fail "client 1 left when client 2 came"

sample; p1=${PARTY[1]} p2=${PARTY[2]} x1=${X[1]} y1=${Y[1]} x2=${X[2]} y2=${Y[2]}
[ "$p1" != "$p2" ] || fail "both have party #$p1"
say "two players at once: party #$p1 at $x1,$y1 and party #$p2 at $x2,$y2"
for xy in '60 600' '960 600' '60 120' '960 120'; do
  for i in 1 2 3 4; do c 2 click $xy >/dev/null; sleep 3; done; sample; far 2 $x2 $y2 && break
  [ -n "$(c 2 where '^Wait$')" ] && c 2 click 340 717 >/dev/null   # walked into a town: leave it
done
far 2 $x2 $y2 || fail "$NAME2 did not travel"
far 1 $x1 $y1 && fail "$NAME1 moved too: the clicks for client 2 reached client 1"
[ "${PARTY[1]} ${PARTY[2]}" = "$p1 $p2" ] || fail "parties changed: ${PARTY[*]}"
say "only $NAME2 travelled, to ${X[2]},${Y[2]}"

c 2 stop; has 40 "AYRILDI: .*parti=#$p2," || fail "server did not see $NAME2 leave"
c 2 start || fail "client 2 did not start again"
has 40 'KATILDI: .*yeni=0' || fail "$NAME2 did not come back as known"
sample; [ "${PARTY[1]} ${PARTY[2]}" = "$p1 $p2" ] || fail "other parties: ${PARTY[*]}, not $p1 $p2"
[ "$(grep -c 'KATILDI: ' "$L")" = 3 ] && [ "$(grep -c 'KARAKTER: ' "$L")" = 2 ] || fail "somebody entered or was created once too often"
say "$NAME2 came back to party #$p2; $NAME1 stayed in"

# the same two clients, a server without the test identity: the second one is a duplicate (reason 4)
clean; $S start || fail "normal server did not start"
grep -q 'TEST IDENTITY IS ON' "$L" && fail "test identity is on by default"
c 1 start && has 40 'KATILDI: .*yeni=1' || fail "client 1 did not enter the normal server"
c 2 start && has 40 'Oyuncu cikariliyor: .*sebep=4' || fail "client 2 was not refused"
[ "$(grep -c 'KATILDI: ' "$L")" = 1 ] || fail "client 2 entered the normal server"
say "normal server refused the second client"

trap - EXIT; clean
[ -z "$(coop_pids server)$(coop_pids client1)$(coop_pids client2)" ] || { echo "processes left"; exit 1; }
ss -lun | grep -q ':7240 ' && { echo "UDP 7240 still taken"; exit 1; }
say "PASS on world ${WORLD:-1}"
