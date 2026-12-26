#!/bin/bash
# ############################################################################
# NERULAT / NEVER RUN with the game (written 2026-12-26, L8). It proves nothing until its first PASS; then delete this block.
# Not part of run_all.sh: it takes over two hours. How to run it: docs/l8-durata.md
# ############################################################################
# soak.sh [--minutes N] [--battles N] : two real clients on one server, 120 minutes and 10 battles by default.
# Round after round both parties travel, then one of them fights looters while the other one keeps travelling; a save every 5 minutes.
# Less than 120 minutes or 10 battles is a trial: it also stops the server twice for 1.5 s on purpose, to see that pauses are measured,
# and it ends with code 3, never 0. The verdict comes from soak_report.py, from logs and process samples in $OUT.
# Bad luck (a lost battle, an attack on the road) gives the world up and the clock starts again; at most 4 worlds.
# Needs Steam running and the module built from this branch. Refuses to start if the test server or a client runs; stops only what it started.
ARGS=("$@"); MINUTES=120 BATTLES=10
usage() { echo "soak.sh [--minutes N] [--battles N]"; exit 2; }
while [ $# -gt 0 ]; do
  [[ ${2:-} =~ ^[1-9][0-9]{0,3}$ ]] || usage
  case $1 in --minutes) MINUTES=$2;; --battles) BATTLES=$2;; *) usage;; esac; shift 2; done
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
. tools/box.sh
S=tools/server-test.sh; L=$P/game/Logs/coop_campaign_server.log; R=$RANDOM; NAMES=(- Ana$R Dan$R); SAVE_EVERY=300
WORLD=${WORLD:-1}; OUT=${SOAK_OUT:-$P/logs/soak-$(date +%Y%m%d-%H%M%S)}; HERE=$OUT/world$WORLD
[ -z "$(coop_pids server)$(coop_pids client1)$(coop_pids client2)" ] || { echo "test server or client already runs"; exit 1; }
# the server must write every pause of a second: (this_or_next|ge, gap, 1000) in the compiled module
grep -A1 '^coop_server_stall_look ' "$P/game/Modules/CoopCampaign/scripts.txt" | grep -qE ' 1073741854 2 [0-9]+ 1000 ' || { echo "the module in $P is not built from this branch"; exit 1; }
mkdir -p "$HERE" || exit 1; touch "$HERE/.started"; sampler=
say() { echo "[$(date +%H:%M:%S)] $*"; }
ev() { printf '%s\t%s\t%s\n' "$(date +%s)" "$1" "$2" >>"$OUT/events.tsv"; }
c() { COOP_CLIENT=$1 tools/client-test.sh "${@:2}"; }
clean() { [ -n "$sampler" ] && kill $sampler 2>/dev/null; sampler=; kill -CONT ${PID[campaign]} 2>/dev/null; c 2 stop; c 1 stop; $S stop; }
trap 'trap - EXIT; clean' EXIT
trap 'exit 130' INT TERM
# collect : copies the logs before anything is stopped, so an "EXIT" in them means that a program ended by itself
collect() { local n; cp "$L" "$HERE/campaign.log"
  for n in 0 1; do cp "$P/game/Logs/coop_battle_$n.log" "$HERE/battle$n.log"; cp "$P/logs/battle$n.log" "$HERE/battle$n.out"; done
  for n in 1 2; do cp "$P/logs/client$n.log" "$HERE/client$n.out"; cp "$P/game/client${n}_log.txt" "$HERE/client$n.log"; done
  cp "$P/logs/server.log" "$HERE/server.out"; cp "$P/logs/tick.log" "$HERE/tick.out"
  find "$P/game" -maxdepth 2 -name '*_crash.txt' -newer "$HERE/.started" -exec cp -t "$HERE" {} +; } 2>/dev/null
finish() { local r; collect; trap - EXIT; clean; python3 tests/soak_report.py "$OUT" | tee "$OUT/report.txt"; r=${PIPESTATUS[0]}
  [ -z "$(coop_pids server)$(coop_pids client1)$(coop_pids client2)" ] || { echo "processes left"; r=1; }
  say "logs and report: $OUT"; exit $r; }
# luck WHY : the game went against the players, which is not a fault: new world, 4 at most
luck() { say "$1 on world $WORLD"; [ "$WORLD" -lt 4 ] || { ev FAIL "$1 on 4 worlds"; finish; }
  ev LUCK "$1"; collect; trap - EXIT; clean; WORLD=$((WORLD+1)) SOAK_OUT=$OUT exec bash tests/soak.sh "${ARGS[@]}"; }
fail() { local n f; say "FAIL: $*"
  for n in 1 2; do f=$HERE/screen$n; c $n text >"$f.txt" 2>/dev/null && { grep -qiE 'serial|key' "$f.txt" || c $n shot "$f.png"; }; done
  # a fallen program is a fault, whatever happened on the road
  if fallen >/dev/null && grep -qE "LORD SALDIRDI: .*oyuncu=#|HARITA ETKILESIM: ($PROFILE1|$PROFILE2) <->" "$L"; then luck AMBUSHED; fi
  ev FAIL "$*"; finish; }

# --- the watched programs. BORN[NAME] tells a program from a later one with the same pid
declare -A PID BORN; WATCHED=(campaign battle0 battle1 tick client1 client2)
born() { sed 's/.*) //' "/proc/$1/stat" 2>/dev/null | awk '$1 !~ /[ZX]/ {print $20}'; }
# find_pid NAME BOX EXE [WORD] : the one program of BOX whose own path ends in EXE (not the Wine helpers that started it)
find_pid() { local p a l=(); for p in $(coop_pids $2); do a=$(tr '\0' ' ' <"/proc/$p/cmdline" 2>/dev/null)
    [[ $a =~ ^[A-Za-z]:[^\ ]*[\\/]$3(\ |$) && $a == *"${4:-}"* ]] && l+=($p); done
  [ ${#l[@]} = 1 ] || fail "$1: ${#l[@]} programs found, not one"; PID[$1]=${l[0]} BORN[$1]=$(born ${l[0]}); }
runs() { [ -n "${BORN[$1]}" ] && [ "$(born ${PID[$1]})" = "${BORN[$1]}" ]; }
fallen() { local n; for n in "${!PID[@]}"; do runs $n || { echo "$n fell"; return 1; }; done; }
sample_all() { local n t; t=$(date +%s); for n in "${WATCHED[@]}"; do
    if runs $n; then awk -v h="$t\t$n\t${PID[$n]}" '/^VmRSS/{r=$2} /^VmSwap/{s=$2} END{print h "\t" r+0 "\t" s+0}' "/proc/${PID[$n]}/status"
    else printf '%s\t%s\t-\t0\t0\n' $t $n; fi; done >>"$OUT/samples.tsv"; }

# --- finding the way, as in e2e_two.sh and e2e_battle.sh, for client $1
count() { grep -cE -- "$1" "$L"; }
# has SECONDS REGEX [COUNT] : waits until the server log has COUNT such lines
has() { local i; for ((i=0; i<$1*2; i++)); do [ "$(count "$2")" -ge "${3:-1}" ] && return; sleep .5; done; return 1; }
sees() { [ -n "$(c $1 where "$2")" ]; }
click() { c $1 click $2 $3 >/dev/null; c $1 move 900 300 >/dev/null; }   # the mouse moves away: OCR cannot read a highlighted line
go() { local i seen xy; for ((i=0; i<15; i++)); do seen=$(c $1 where "$2|$3"); grep -qE " ($3)" <<<"$seen" && return
  xy=$(grep -m1 -E " ($2)" <<<"$seen" | cut -d' ' -f1,2); [ -n "$xy" ] && click $1 $xy; sleep .3; done; fail "client $1: no '$3' after '$2'"; }
at() { local i j; for ((i=0; i<4; i++)); do click $1 $2 $3; for ((j=0; j<4; j++)); do sleep .3; sees $1 "$4" && return; done; done; fail "client $1: no '$4' after click $2 $3"; }
# create CLIENT : the character, then a free banner
create() { local n=$1 i banner= w tries=0 x=(300 562 764 865); for w in 'Male veteran' 'veteran apprentice' 'apprentice university' 'university Wanderlust' 'Wanderlust destiny' 'destiny Praven|Swadia' 'Praven|Swadia visible'; do go $n $w; done
  { c $n click 460 350; c $n key 23; c $n key 08 30; c $n type ${NAMES[n]}; c $n click 512 455; } >/dev/null
  has 10 "KARAKTER: .* ad=${NAMES[n]} gecerli=1" || fail "client $n: character not created"
  for ((i=0; i<25; i++)); do if sees $n 'awarded|honour|carry'; then banner=1; c $n click ${x[(tries++ + n - 1) % 4]} 280 >/dev/null; sleep .5
    elif [ -n "$banner" ] && sees $n 'March|Not|Inventor|Charact|Repor'; then return; fi; sleep .3; done
  fail "client $n: banner screen not seen or not closed (seen=${banner:-0})"; }
# where_is CLIENT : waits for the next 15 s report; sets PARTY, X, Y of the client. Reports go by the profile names.
where_is() { local n=$1 name=PROFILE$1 re; re="-> #[0-9]+ ${!name} \[ip=127\.0\.0\.1\].*parti=#([0-9]+) konum=\((-?[0-9]+),(-?[0-9]+)\)"
  has 25 "$re" $(($(count "$re")+1)) || fail "no report of client $n"
  [[ $(grep -E -- "$re" "$L" | tail -1) =~ $re ]]; PARTY[n]=${BASH_REMATCH[1]} X[n]=${BASH_REMATCH[2]} Y[n]=${BASH_REMATCH[3]}; }
# men CLIENT : waits for the next report of the party; sets TOTAL and UNITS ("troop:men/wounded ...", the leader first)
men() { local re="TEST TRUPA: parti=#${PARTY[$1]} id=#0 .*toplam=([0-9]+) birlik= *(.*)"; has 25 "$re" $(($(count "$re")+1)) || fail "no report of party #${PARTY[$1]}"
  [[ $(grep -E "$re" "$L" | tail -1 | tr -d '\r') =~ $re ]]; TOTAL=${BASH_REMATCH[1]} UNITS=${BASH_REMATCH[2]}; }

# --- one round
WAY=('60 600' '960 120' '960 600' '60 120')
# walk CLIENT ROUND : travels until the server sees another place. Each round starts one direction further, and the next one is its opposite.
walk() { local n=$1 i j x y dx dy; where_is $n; x=${X[n]} y=${Y[n]}
  for ((i=0; i<4; i++)); do for j in 1 2 3; do c $n click ${WAY[($2+i)%4]} >/dev/null; sleep 2; done
    where_is $n; dx=$((X[n]-x)) dy=$((Y[n]-y)); [ $((dx*dx+dy*dy)) -ge 4 ] && { leave_town $n; return; }; leave_town $n; done; fail "client $n did not travel"; }
leave_town() { sees $1 '^Wait$' && click $1 340 717; }
# ready CLIENT : at least 30 healthy men, food and gold. Leaves the test menu open on "Settlements, diplomacy and battles".
ready() { local n=$1 i xy; at $n 159 749 CHEAT; at $n 340 594 'denars|renown'
  for i in '^[+]?10000$' '^Restore$'; do xy=$(c $n where "$i" | head -1 | cut -d' ' -f1,2)
    if [ -n "$xy" ]; then click $n $xy; sleep .5; else say "client $n: '$i' not read on the screen, so no gold or food this time"; fi; done
  at $n 193 685 'Upgrade|Wound|Heal'; click $n 341 595; sleep .7; men $n
  for ((i=0; i<3 && TOTAL<30; i++)); do click $n 341 472; sleep .7; click $n 341 472; sleep .7; click $n 341 513; sleep .7; men $n; done
  [ "$TOTAL" -ge 30 ] || fail "client $n: only $TOTAL men: $UNITS"
  for ((i=0; i<20; i++)); do [[ ${UNITS#* } =~ /[1-9] ]] || break; men $n; done; [ $i -lt 20 ] || fail "client $n: still wounded: $UNITS"
  click $n 341 717; sleep .8; at $n 341 717 'Teleport|relation'; }
# fight CLIENT OTHER : one battle against looters. The troops do the fighting; the other client keeps travelling.
fight() { local n=$1 o=$2 i id in hello k; k=$(count 'SAVAS.BASLADI: '); in=$(count 'KATILDI: .*yeni=0'); hello=$(count 'HELLO.OK')
  click $n 341 678; has 10 'SAVAS.BASLADI: id=#[0-9]+ .*vs Looters' $((k+1)) || fail "client $n: battle did not start"
  id=$(grep -E 'SAVAS.BASLADI: ' "$L" | tail -1 | grep -oE 'id=#[0-9]+' | tr -dc 0-9)
  has 60 "SAVAS.HAZIR: id=#$id " || fail "battle scene $id not ready"
  sleep 5
  for ((i=0; i<150; i++)); do grep -qE "SAVAS.BITTI: id=#$id |SAVAS.IPTAL" "$L" && break; fallen || fail "a program fell in battle $id"
    [ $i -lt 5 ] && { c $n key 70 >/dev/null; sleep .4; c $n key 72 >/dev/null; }   # F1, F3: everybody charges
    [ $((i%4)) = 3 ] && c $o click ${WAY[(i/4)%2]} >/dev/null; sleep 1.5; done
  has 1 "SAVAS.BITTI: id=#$id " || fail "battle $id did not end"
  has 40 'KATILDI: .*yeni=0' $((in+1)) && has 10 'HELLO.OK' $((hello+1)) || fail "client $n did not come back from battle $id"
  grep -qE "SAVAS.BITTI: id=#$id .*kazanan taraf=0 " "$L" || luck "LOST battle $id"
  at $n 345 643 'March|Inventor|Notes'; leave_town $o; }
save() { [ $((SECONDS-saved)) -ge $SAVE_EVERY ] || return; saved=$SECONDS; $S save >/dev/null || { say "save not confirmed"; ev SAVE_FAILED; }; }

# --- the session
[ "$WORLD" = 1 ] && ev OPTIONS "$MINUTES $BATTLES"
ev WORLD "$WORLD"; say "world $WORLD, $MINUTES minutes and $BATTLES battles, logs in $OUT"
PROFILE1=- PROFILE2=CoopTest2; declare -a PARTY X Y
$S start --test-world --two && $S battles || fail "servers did not start"
grep -q 'TEST IDENTITY IS ON' "$L" || fail "test identity is not on: is the module built from this branch?"
c 1 start || fail "client 1 did not start"
PROFILE1=$(strings -n 2 "$P/client-profiles/1.dat" | head -1); [[ $PROFILE1 =~ ^[A-Za-z0-9]+$ ]] || fail "profile of client 1 not clear"
has 40 'KATILDI: .*yeni=1' && has 10 'HELLO.OK' || fail "client 1 did not enter as new"
create 1
c 2 start || fail "client 2 did not start"
has 40 'KATILDI: .*yeni=1' 2 && has 10 'HELLO.OK' 2 || fail "client 2 did not enter as another new player"
create 2
find_pid campaign server 'mb_warband_wse2_dedicated_campaign_x64_coop\.exe'
for n in 0 1; do find_pid battle$n server 'mb_warband_wse2_dedicated_x64_coop\.exe' battle_config_$n.ini; done
find_pid tick server 'tick\.exe'
find_pid client1 client1 'mb_warband_wse2_x64_coop5\.exe'; find_pid client2 client2 'mb_warband_wse2_x64_coop5_c2\.exe'
where_is 1; where_is 2; [ "${PARTY[1]}" != "${PARTY[2]}" ] || fail "both have party #${PARTY[1]}"
ev PLAY; sample_all; while sleep 10; do sample_all; done & sampler=$!
play=$SECONDS saved=$SECONDS; say "both players in: party #${PARTY[1]} and #${PARTY[2]}; the clock starts"

if [ "$MINUTES" -lt 120 ] || [ "$BATTLES" -lt 10 ]; then   # a trial: does the server log see a pause made on purpose?
  sleep 7; for n in 1 2; do ev PAUSE_TEST; kill -STOP ${PID[campaign]}; sleep 1.5; kill -CONT ${PID[campaign]}; sleep 1.5; done; sleep 5; fi

for ((round=0; ; round++)); do
  played=$((SECONDS-play)) done=$(count 'SAVAS.BITTI: ')
  [ $played -ge $((MINUTES*60)) ] && [ "$done" -ge "$BATTLES" ] && break
  [ $played -lt $(((MINUTES+60)*60)) ] || fail "only $done battles in $((played/60)) minutes"
  [ -n "$(fallen)" ] && fail "$(fallen)"
  a=$((round%2+1)) b=$((2-round%2))
  walk 1 $round; walk 2 $round; save
  ready $a; fight $a $b; save
  say "round $((round+1)): client $a won a battle; $(count 'SAVAS.BITTI: ') battles in $(((SECONDS-play)/60)) minutes"
done
saved=-$SAVE_EVERY; save
ev END; say "session over"; finish
