#!/bin/bash
# ############################################################################
# NERULAT / NEVER RUN with the game (written 2026-12-26, L8). It proves nothing until its first PASS; then delete this block.
# Not part of run_all.sh: it takes over two hours. How to run it: docs/l8-durata.md
# ############################################################################
# soak.sh [--minutes N] [--battles N] : two real clients on one server, 120 minutes and 10 battles by default.
# Round after round both parties travel, then fight looters together, in turns called by one and by the other; a save every 5 minutes.
# Losses, gold and loot of each are compared with the files of the battle server (battle_check.py); a mismatch is a fault, and the session goes on.
# Less than 120 minutes or 10 battles is a trial: it also stops the server twice for 1.5 s on purpose, to see that pauses are measured,
# and it ends with code 3, never 0. The verdict comes from soak_report.py, from logs and process samples in $OUT.
# The roads are quiet (server-test.sh --quiet-roads): in the L5 runs bandits attacked about every 10 minutes, so two hours would never pass.
# Bad luck (a lost battle, an attack on the road all the same) gives the world up and the clock starts again; at most 4 worlds.
# Needs Steam running and the module built from this branch. Refuses to start if the test server or a client runs; stops only what it started.
ARGS=("$@"); MINUTES=120 BATTLES=10
usage() { echo "soak.sh [--minutes N] [--battles N]"; exit 2; }
while [ $# -gt 0 ]; do
  [[ ${2:-} =~ ^[1-9][0-9]{0,3}$ ]] || usage
  case $1 in --minutes) MINUTES=$2;; --battles) BATTLES=$2;; *) usage;; esac; shift 2; done
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
. tools/box.sh; . tools/spoils.sh
S=tools/server-test.sh; L=$P/game/Logs/coop_campaign_server.log; R=$RANDOM; NAMES=(- Ana$R Dan$R); SAVE_EVERY=300
IPC=$P/game/WSE/CoopCampaign; MAP='March|Inventor|Notes'
WORLD=${WORLD:-1}; OUT=${SOAK_OUT:-$P/logs/soak-$(date +%Y%m%d-%H%M%S)}; HERE=$OUT/world$WORLD
[ -z "$(coop_pids server)$(coop_pids client1)$(coop_pids client2)" ] || { echo "test server or client already runs"; exit 1; }
# older modules hide long pauses and have no quiet roads
diff -rq -x 'ID_*' -x module_info.py -x __pycache__ mod/module_system "$P/build/module_system" >&2 || { echo "the module in $P is not built from this branch; run tools/build-mod.sh first"; exit 1; }
mkdir -p "$HERE" || exit 1; touch "$HERE/.started"; sampler=; catcher=; attacks=0 checking=   # checking: from the start of a battle until it is counted an attack on the map is no excuse
say() { echo "[$(date +%H:%M:%S)] $*"; }
ev() { printf '%s\t%s\t%s\n' "$(date +%s)" "$1" "$2" >>"$OUT/events.tsv"; }
c() { COOP_CLIENT=$1 tools/client-test.sh "${@:2}"; }
uncatch() { [ -n "$catcher" ] && { kill $catcher; wait $catcher; } 2>/dev/null; catcher=; }
clean() { uncatch; [ -n "$sampler" ] && kill $sampler 2>/dev/null; sampler=; kill -CONT ${PID[campaign]} 2>/dev/null; c 2 stop; c 1 stop; $S stop; }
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
# attacked : attacks on the road so far; `attacks` has their number when the round began, so one survived long ago excuses nothing
attacked() { count "LORD SALDIRDI: .*oyuncu=#|HARITA ETKILESIM: (${NAMES[1]}|${NAMES[2]}|$PROFILE1|$PROFILE2) <->"; }
fail() { local n f; say "FAIL: $*"
  for n in 1 2; do f=$HERE/screen$n; c $n text >"$f.txt" 2>/dev/null && { grep -qiE 'serial|key' "$f.txt" || c $n shot "$f.png"; }; done
  # a fallen program is a fault, whatever happened on the road
  if [ -z "$checking" ] && fallen >/dev/null && [ "$(attacked)" -gt $attacks ]; then luck AMBUSHED; fi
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
# go CLIENT WORD NEXT : clicks the lowest WORD (menu lines are below the text) until the screen with NEXT appears
go() { local i seen xy; for ((i=0; i<15; i++)); do seen=$(c $1 where "$2|$3"); [ -n "$(awk -v r="$3" '$3 ~ r' <<<"$seen")" ] && return
  xy=$(awk -v r="$2" '$3 ~ r' <<<"$seen" | sort -k2n | tail -1 | cut -d' ' -f1,2); [ -n "$xy" ] && click $1 $xy; sleep .3; done; fail "client $1: no '$3' after '$2'"; }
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
# sample : waits for the next 15 s report of both parties, LINE[1] and LINE[2]
sample() { local n m=(0 0 0); for n in 1 2; do m[n]=$(count "TEST TRUPA: parti=#${PARTY[n]} id=#0 "); done
  for n in 1 2; do has 25 "TEST TRUPA: parti=#${PARTY[n]} id=#0 " $((m[n]+1)) || fail "no report of party #${PARTY[n]}"; LINE[n]=$(last $n 0); done; }
last() { grep -E "TEST TRUPA: parti=#${PARTY[$1]} id=#$2 " "$L" | tail -1 | tr -d '\r'; }
num() { [[ $2 =~ $1=(-?[0-9]+) ]] && echo ${BASH_REMATCH[1]}; }

# --- one round
WAY=('60 600' '960 120' '960 600' '60 120')
# walk CLIENT ROUND : travels until the server sees another place. Each round starts one direction further, and the next one is its opposite.
walk() { local n=$1 i j m x y dx dy; leave_town $n; where_is $n; x=${X[n]} y=${Y[n]}
  for ((i=0; i<4; i++)); do m=$(towns); for j in 1 2 3; do c $n click ${WAY[($2+i)%4]} >/dev/null; sleep 2
      [ "$(towns)" = "$m" ] || break; done   # in a town the next click would choose from its menu
    where_is $n; dx=$((X[n]-x)) dy=$((Y[n]-y)); [ $((dx*dx+dy*dy)) -ge 4 ] && { leave_town $n; return; }; leave_town $n; done; fail "client $n did not travel"; }
towns() { count "MERKEZ: .*\((${NAMES[1]}|${NAMES[2]}|$PROFILE1|$PROFILE2)\) ->"; }
# leave_town CLIENT : out of the town, castle or village he walked into, if any: there the next click for the road would choose from the menu.
# "Leave" is the last line of every such menu; in a town it may be unreadable, but it is always at the same height there. A click can get lost, and
# then the line stays highlighted and cannot be read, so its place is remembered; the mouse waits a little before it moves away.
leave_town() { local i seen new xy=; for ((i=0; i<8; i++)); do seen=$(c $1 where '^.?(Leave|Wait|Recruit|Buy)'); [ -n "$seen" ] || return 0
  new=$(awk '$3 ~ /Leave/' <<<"$seen" | sort -k2n | tail -1 | cut -d' ' -f1,2); [ -n "$new" ] && xy=$new
  [ -z "$xy" ] && grep -q ' Wait$' <<<"$seen" && xy='340 717'
  [ -n "$xy" ] && { c $1 click $xy; sleep .7; c $1 move 900 300; } >/dev/null; sleep 1; done; fail "client $1 cannot leave the place he entered"; }
# ready CLIENT : food, healthy men, at least 20 of them; gold only when it is gone, because bandits look for the rich. Those of client 2 are trained, so that the parties cannot be mistaken for each
# other. Few enough to lose somebody now and then. Leaves the first page of the test menu open: its way out ("Back to camp") is below the visible part
# of the list. That does not hold him back: the server knows of no menu there, and the battle takes a client from that page (e2e_battle_two.sh).
ready() { local n=$1 i j y xy; leave_town $n; at $n 159 749 CHEAT; at $n 340 594 'denars|renown'
  sample; for i in $([ "$(num altin "${LINE[n]}")" -lt 100 ] && echo '^[+]?10000$') '^(Restore|health,?|morale)$'; do
    for ((j=0; j<4; j++)); do xy=$(c $n where "$i" | head -1 | cut -d' ' -f1,2); [ -n "$xy" ] && break; sleep .5; done
    if [ -n "$xy" ]; then click $n $xy; sleep .5; click $n $xy; sleep .5; else say "client $n: '$i' not read on the screen, so no gold or food this time"; fi; done
  at $n 193 685 'Upgrade|Wound|Heal'; click $n 341 595; sleep .7; sample
  for ((i=0; i<3 && $(num toplam "${LINE[n]}")<21; i++)); do for y in 472 472 $([ $n = 2 ] && echo 513); do click $n 341 $y; sleep .7; done; sample; done
  [ "$(num toplam "${LINE[n]}")" -ge 21 ] || fail "client $n: too few men: ${LINE[n]}"
  click $n 341 717; sleep .8; }

# --- the battle of two, as e2e_battle_two.sh does it, which passed with the game. If it changes, change
# join (how both get into one battle) and spoils (the screens after it); the rest depends only on log lines.
# join CLIENT : he calls the looters from his test menu, which brings the other one along; sets ID, and FIRST[1..2], the parties just before
join() { local n=$1 k name=PROFILE$1 start; start="SAVAS.BASLADI: id=#[0-9]+ .*oyuncu=${!name} vs Looters \\(toplam parti=3\\)"; k=$(count "$start")
  at $n 341 717 'Teleport|relation'; sample; FIRST=(x "${LINE[1]}" "${LINE[2]}")
  click $n 341 678; has 10 "$start" $((k+1)) || fail "client $n: battle did not start with both parties"; checking=1
  ID=$(grep -E 'SAVAS.BASLADI: ' "$L" | tail -1 | grep -oE 'id=#[0-9]+' | tr -dc 0-9)
  has 60 "SAVAS.HAZIR: id=#$ID " || fail "battle scene $ID not ready"
  for ((k=0; k<120; k++)); do [ "$(inside)" -ge 2 ] && return; sleep .5; done; fail "$(inside) of 2 players are in battle $ID"; }
# inside : how many times the battle servers of this world put a player on the field of battle ID
inside() { find "$IPC" -name 'coop_metrics_worker_*.log' -newer "$HERE/.started" -exec cat {} + | grep -cE "stage=132 .* bid=$ID "; }
# spoils CLIENT THINGS PACK : claims his loot, if there is any (-1 = not known) and the pack has room (food needs some), and goes back to the map
spoils() { local i xy= y=; go $1 nothing '^contribution|^Experience|^Renown'
  if [ $2 -gt 0 ] && [ $(($2+$3)) -le 25 ]; then
    for ((i=0; i<20; i++)); do xy=$(c $1 where '^(back-?pack|available|slots)' | tail -1 | cut -d' ' -f1,2); [ -n "$xy" ] && break; sleep .5; done   # messages lie over the menu for some seconds
    [ -n "$xy" ] || fail "client $1: no loot to claim"; click $1 $xy; sleep 2; y=$((${xy#* }+45)); fi
  leave $1 $y || fail "client $1: no map after the spoils"; }
bad() { say "WRONG: $*"; ev BAD_RESULT "$*"; }

# fight CLIENT : one battle of both, called by CLIENT. The troops do the fighting. Then every party against the files of the battle server.
fight() { local i n in hello files got shares=0 final gone after=(x) offered=(0 0 0) took; in=$(count 'KATILDI: .*yeni=0'); hello=$(count 'HELLO.OK')
  files=$HERE/files; rm -rf "$files"; mkdir "$files"
  # the campaign deletes these files after use, so keep a copy while they are there
  python3 -B tests/battle_catch.py "$IPC" "$files" & catcher=$!
  join $1
  for ((i=0; i<150; i++)); do grep -qE "SAVAS.BITTI: id=#$ID |SAVAS.IPTAL" "$L" && break; fallen || fail "a program fell in battle $ID"
    [ $i -lt 5 ] && for n in 1 2; do c $n key 70 >/dev/null; sleep .4; c $n key 72 >/dev/null; done; sleep 1.5; done   # F1, F3: everybody charges
  has 1 "SAVAS.BITTI: id=#$ID " || fail "battle $ID did not end"
  sleep 1; uncatch
  has 60 'KATILDI: .*yeni=0' $((in+2)) && has 10 'HELLO.OK' $((hello+2)) || fail "not everybody came back from battle $ID"
  grep -qE "SAVAS.BITTI: id=#$ID .*kazanan taraf=0 " "$L" || luck "LOST battle $ID"
  for n in 1 2; do final=$(last $n $ID); gone=$(grep -E "SAVASTAN.AYRILDI: id=#$ID parti=#${PARTY[n]} " "$L" | tr -d '\r')
    after[n]=$final; [ -n "$final" ] || { sample; after[n]=${LINE[n]}; }
    if got=$(python3 -B tests/battle_check.py "$files" $ID ${PARTY[n]} "${FIRST[n]}" "${after[n]}" "$final" "$gone" 2>&1); then
      GOT[n]=$got; read -r _ _ _ i offered[n] <<<"$got"; shares=$((shares+i))
    else GOT[n]= offered[n]=-1; shares=100; cp -r "$files" "$HERE/files-battle$ID"   # kept to look at
      # less gold than expected may be the weekly wages; more gold, or other men, may not
      if [[ $got =~ gold\ (-?[0-9]+)\ \+\ ([0-9]+)\ is\ not\ (-?[0-9]+) && ${BASH_REMATCH[3]} -lt $((BASH_REMATCH[1]+BASH_REMATCH[2])) ]]; then ev GOLD_LOWER "battle $ID, client $n: $got"
      else bad "battle $ID, client $n: $got"; fi; fi; done
  [ -z "${GOT[1]}" ] || [ -z "${GOT[2]}" ] || { [ $shares -ge 90 ] && [ $shares -le 110 ]; } || bad "battle $ID: the shares make $shares%"
  for n in 1 2; do spoils $n ${offered[n]} $(num esya "${after[n]}"); done; sample
  for n in 1 2; do took=$(($(num esya "${LINE[n]}") - $(num esya "${after[n]}")))
    [ -z "${GOT[n]}" ] || { ev BATTLE "$ID ${PARTY[n]} ${GOT[n]} $took"; [ $took -le ${offered[n]} ] || bad "battle $ID, client $n: $took things from ${offered[n]}"; }; done
  after=(x "${LINE[1]}" "${LINE[2]}"); sample   # nothing may come a second time; food is eaten and wages are paid, so less is allowed
  for n in 1 2; do [ "$(num esya "${LINE[n]}")" -le "$(num esya "${after[n]}")" ] && [ "$(num altin "${LINE[n]}")" -le "$(num altin "${after[n]}")" ] &&
    [ "$(num toplam "${LINE[n]}")" = "$(num toplam "${after[n]}")" ] || bad "battle $ID counted again for client $n: ${after[n]}, then ${LINE[n]}"; done; checking=; }
save() { [ $((SECONDS-saved)) -ge $SAVE_EVERY ] || return; saved=$SECONDS; $S save >/dev/null || { say "save not confirmed"; ev SAVE_FAILED; }; }

# --- the session
[ "$WORLD" = 1 ] && ev OPTIONS "$MINUTES $BATTLES"
ev WORLD "$WORLD"; say "world $WORLD, $MINUTES minutes and $BATTLES battles, logs in $OUT"
PROFILE1=- PROFILE2=CoopTest2; declare -a PARTY X Y LINE FIRST GOT
rm -f "$IPC"/coop\ battle\ *.ini "$IPC"/coop\ pb\ *.ini   # an older world had battles with the same numbers
$S start --test-world --two --quiet-roads && $S battles || fail "servers did not start"
grep -q 'TEST IDENTITY IS ON' "$L" || fail "test identity is not on: is the module built from this branch?"
grep -q 'TEST QUIET ROADS' "$L" || fail "the roads are not quiet"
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
  a=$((done%2+1)) b=$((2-done%2)) attacks=$(attacked)
  walk 1 $round; walk 2 $round; save
  # half as many battles again as needed, evenly spread: every battle is also a chance to lose it and the world
  [ $((done*MINUTES*60)) -gt $((played*BATTLES*3/2)) ] && continue
  ready $b; ready $a; fight $a; save
  say "round $((round+1)): battle $ID, called by client $a, won by both; $(count 'SAVAS.BITTI: ') battles in $(((SECONDS-play)/60)) minutes"
done
saved=-$SAVE_EVERY; save
ev END; say "session over"; finish
