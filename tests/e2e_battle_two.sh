#!/bin/bash
# e2e_battle_two.sh : the world and the battle servers are started by the LAUNCHER; two real clients of one Steam account, two characters.
#   1. both fight in the same battle until somebody falls: each party loses its own men, gets its own gold and its own loot, once;
#   2. in another battle client 2 is killed with SIGKILL. He starts the game again, rides back into the same battle, and the two stays count once each.
# Proof: server logs and the files of the battle server, compared by tests/battle_check.py. OCR only finds the way.
# The launcher runs from a copy with three changes: test world and test identity on, no host client, own work folder ($W).
# The clients are those of the test folder, with their own prefix (pfx1); the serial key is never read or copied.
# Needs Steam running and UDP 7240-7247 free. Stops only what it started. About 10 minutes, the first run about 13.
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
. tools/box.sh; . tools/spoils.sh
. tests/e2e_common.sh
R=$RANDOM; NAME=(x Ana$R Dan$R); t0=$SECONDS checking=   # checking: from the start of a battle until it is counted an attack on the map is no excuse
W=${COOP_TWO_TEST_DIR:-$HOME/Games/warband-coop-e2e-two}; WORK=$W/work; H=$W/home; COPY=$W/repo; OUT=$W/host.out; FILES=$W/files
L=$WORK/game/Logs/coop_campaign_server.log; IPC=$WORK/game/WSE/CoopCampaign
SAVES="$WORK/pfx/drive_c/users/steamuser/Documents/Mount&Blade Warband WSE2/CoopCampaign/Savegames"
if [ "${COOP_E2E_SETUP_ONLY:-}" != 1 ]; then   # setup only: prepares the launcher's copy, starts nothing
  [ -z "$(coop_pids server)$(coop_pids client1)$(coop_pids client2)" ] || { echo "test server or client already runs"; exit 1; }
  ss -lun | grep -qE ':724[01357] ' && { echo "UDP 7240-7247 taken"; exit 1; }
  # The clients are in the test folder, the servers are built from this copy: both must come from the same module source.
  diff -rq -x 'ID_*' -x module_info.py -x __pycache__ mod/module_system "$P/build/module_system" >&2 ||
    { echo "the test client was built from another module source; run tools/build-mod.sh first"; exit 1; }
fi
[ -e "$W" ] && [ ! -e "$W/.e2e-two" ] && { echo "$W exists and is not from this test"; exit 1; }
say() { echo "[$((SECONDS-t0))s] $*"; }
coop() { env HOME="$H" python3 -u "$COPY/launcher/coop" "$@"; }
c() { COOP_CLIENT=$1 tools/client-test.sh "${@:2}"; }
catcher=
uncatch() { [ -n "$catcher" ] && { kill $catcher; wait $catcher; } 2>/dev/null; catcher=; }
clean() { uncatch; c 2 stop; c 1 stop; [ -e "$WORK/state.json" ] && coop stop --force; }   # client 2 lives in the Wine session of client 1
attacked() { grep -qE "LORD SALDIRDI: .*oyuncu=#|HARITA ETKILESIM: (${NAME[1]}|${NAME[2]}|${PROFILE[1]:-x}|${PROFILE[2]:-x}) <->" "$L"; }
# again WHY : bandits on the road or a lost battle are the game working, not a fault: new world, 4 at most
again() { [ "${WORLD:-1}" -lt 4 ] || { say "FAIL: $1 on 4 worlds"; exit 1; }
  say "$1 on world ${WORLD:-1}; starting over"; trap - EXIT; clean; WORLD=$((${WORLD:-1}+1)) exec bash tests/e2e_battle_two.sh; }
fail() { local n f; say "FAIL: $*"; tail -8 "$L" | cut -c1-200; echo "launcher:"; tail -5 "$OUT"
  for n in 1 2; do f=$W/fail$n; c $n text >$f.txt 2>/dev/null || continue   # nothing is kept from a screen about the serial key
    if grep -qiE 'serial|key' $f.txt; then echo "client $n shows a serial key screen" | tee $f.txt; else c $n shot $f.png; fi; done
  [ -z "$checking" ] && attacked && again AMBUSHED
  exit 1; }
# count REGEX ; has SECONDS REGEX [COUNT] : waits until the server log has COUNT such lines
count() { grep -cE -- "$1" "$L"; }
has() { local i; for ((i=0; i<$1*2; i++)); do [ "$(count "$2")" -ge "${3:-1}" ] && return; sleep .5; done; return 1; }
sees() { [ -n "$(c $1 where "$2")" ]; }
click() { c $1 click $2 $3 >/dev/null; c $1 move 900 300 >/dev/null; }   # the mouse moves away: OCR cannot read a highlighted line
# go CLIENT WORD NEXT : clicks the lowest WORD (menu lines are below the text) until the screen with NEXT appears
go() { local i seen xy; for ((i=0; i<15; i++)); do seen=$(c $1 where "$2|$3"); [ -n "$(awk -v r="$3" '$3 ~ r' <<<"$seen")" ] && return
  xy=$(awk -v r="$2" '$3 ~ r' <<<"$seen" | sort -k2n | tail -1 | cut -d' ' -f1,2); [ -n "$xy" ] && click $1 $xy; sleep .3; done; fail "client $1: no '$3' after '$2'"; }
at() { local i j; for ((i=0; i<4; i++)); do click $1 $2 $3; for ((j=0; j<4; j++)); do sleep .3; sees $1 "$4" && return; done; done; fail "client $1: no '$4' after click $2 $3"; }
MAP='March|Inventor|Notes'
# create CLIENT : the character, then the banner; one already taken by somebody is refused
create() { local i banner= w tries=0 at=(300 562 764 865); for w in 'Male veteran' 'veteran apprentice' 'apprentice university' 'university Wanderlust' 'Wanderlust destiny' 'destiny Praven|Swadia' 'Praven|Swadia visible'; do go $1 $w; done
  { c $1 click 460 350; c $1 key 23; c $1 key 08 30; c $1 type ${NAME[$1]}; c $1 click 512 455; } >/dev/null
  has 10 "KARAKTER: .* ad=${NAME[$1]} gecerli=1" || fail "client $1: character not created"
  for ((i=0; i<25; i++)); do if sees $1 'awarded|honour|carry'; then banner=1; c $1 click ${at[(tries++ + $1 - 1) % 4]} 280 >/dev/null; sleep .5
    elif [ -n "$banner" ] && sees $1 'March|Not|Inventor|Charact|Repor'; then return; fi; sleep .3; done
  fail "client $1: banner screen not seen or not closed (seen=${banner:-0})"; }
# troops CLIENT : ten recruits; client 2 trains his, so that the two parties cannot be mistaken for each other
troops() { at $1 159 749 CHEAT; at $1 340 594 'denars|renown'; at $1 193 685 'Upgrade|Wound|Heal'; click $1 341 472; sleep .7
  [ $1 = 1 ] || { click $1 341 513; sleep .7; }; 
  # the way out of the test menu is below the visible part of the list; a client that enters again starts on the map
  c $1 stop; has 40 "AYRILDI: .*parti=#${PARTY[$1]}," || fail "server did not see client $1 leave"   # until then it refuses the same account
  c $1 start && has 40 'KATILDI: .*yeni=0' $1 && has 10 'HELLO OK' $((2*$1)) || fail "client $1 did not enter again"; }
last() { unpaid "$L" | grep -E "TEST TRUPA: parti=#${PARTY[$1]} id=#$2 " | tail -1 | tr -d '\r'; }
num() { [[ $2 =~ $1=(-?[0-9]+) ]] && echo ${BASH_REMATCH[1]}; }
# sample : waits for the next 15 s report of both parties, LINE[1] and LINE[2]
sample() { local n m=(0 0 0); for n in 1 2; do m[$n]=$(count "TEST TRUPA: parti=#${PARTY[$n]} id=#0 "); done
  for n in 1 2; do has 25 "TEST TRUPA: parti=#${PARTY[$n]} id=#0 " $((m[n]+1)) || fail "no report of party #${PARTY[$n]}"; LINE[$n]=$(last $n 0); done; }
state() { sed -E 's#.*(esya=.*)#\1#; s#/[0-9]*##g' <<<"$1"; }   # things, gold and men, without the wounded, who heal
# inside BATTLE COUNT SECONDS : waits until COUNT times a player was put on the battlefield
inside() { local i; for ((i=0; i<$3*2; i++)); do [ "$(cat "$IPC"/coop_metrics_worker_*.log 2>/dev/null | grep -cE "stage=132 .* bid=$1 ")" -ge $2 ] && return; sleep .5; done; return 1; }
over() { grep -qE "SAVAS.BITTI: id=#$1 " "$L"; }
charge() { c $1 key 70 >/dev/null; sleep .4; c $1 key 72 >/dev/null; }   # F1, F3: everybody charges
game() { ps -o pid=,comm= -p "$(coop_pids client2 | paste -sd,)" | awk '/Main Thread/{print $1}'; }

# lowest CLIENT WORD : "x y" of the lowest WORD on the screen, waiting up to 10 s (messages lie over the menu for some seconds)
lowest() { local i xy; for ((i=0; i<20; i++)); do xy=$(c $1 where "$2" | sort -k2n | tail -1 | cut -d' ' -f1,2); [ -n "$xy" ] && { echo $xy; return; }; sleep .5; done; return 1; }
# take_loot CLIENT COUNT : "Claim the loot" opens the game's own loot window. It has no "Take All" here, so each thing (9 at most) is
# picked up on the left and put down in a low slot of the own pack on the right; then "Return". The server must write that it gave things.
take_loot() { local k t given shown; given=$(count 'COOP-LOOT .*op=1') shown=$(count 'COOP-LOOT .*op=0')
  # only a menu line, far below the text that also says "loot"; messages can lie over it for some seconds, so up to 5 tries
  for ((t=0; t<5; t++)); do k=$(c $1 where '^loot' | awk '$2>350' | sort -k2n | tail -1 | cut -d' ' -f1,2); [ -n "$k" ] && click $1 $k
    has 6 'COOP-LOOT .*op=0' $((shown+1)) && break; done
  [ $t -lt 5 ] || fail "client $1: the server did not offer the loot"; sleep 4
  for ((k=0; k<$2 && k<9; k++)); do c $1 click $((68+90*(k%3))) $((100+90*(k/3))) >/dev/null; sleep .4; c $1 click $((750+90*(k%3))) $((460+90*(k/3))) >/dev/null; sleep .4; done
  c $1 move 900 300 >/dev/null; sleep .5; c $1 shot "$W/loot$1.png" >/dev/null
  # "Return", a fixed place: OCR reads the words of this window differently each time. It does nothing while a thing hangs on the mouse
  # (a full slot gives its own thing in exchange), so then that thing goes into the next slot, until an empty one takes it.
  for ((k=0; k<12; k++)); do click $1 586 718; has 3 'COOP-LOOT .*op=1' $((given+1)) && break; click $1 $((750+90*(k%3))) $((100+90*(k/3))); done
  has 20 'COOP-LOOT .*op=1' $((given+1)) || fail "client $1: the server did not get the loot choice"
  [[ $(grep -E 'COOP-LOOT .*op=1' "$L" | tail -1) =~ taken=[1-9] ]] || fail "client $1: nothing taken from the loot window"; }

# ride N : client 1 rides to and fro, the wounded heal only while the world goes on and it stands when nobody moves
ride() { local k xy='60 600'; [ $(($1 % 2)) = 0 ] || xy='960 120'
  for k in 1 2 3 4 5; do c 1 click $xy >/dev/null; sleep 3; sees 1 '^Wait$' && click 1 340 717; done; c 1 move 900 300 >/dev/null; }

# battle ID [kill] : both in one battle, checked, spoils taken; with "kill" client 2 dies in it and rides back. Sets FELL and BACK
battle() { local id=$1 n j y joined slot B sonu want first=(x) result=(x) out=(x) i pid dead wounded gold share things; BACK= FELL=0
  for ((i=0; i<20; i++)); do sample; [[ "${LINE[1]#*birlik=} ${LINE[2]#*birlik=}" =~ /[1-9] ]] || break; ride $i; done; [ $i -lt 20 ] || fail "still wounded after 20 rides"
  for n in 1 2; do sees $n "$MAP" || fail "client $n is not on the map"; done
  joined=$(count 'KATILDI: .*yeni=0')
  rm -rf "$FILES"; mkdir "$FILES"
  python3 -B tests/battle_catch.py "$IPC" "$FILES" & catcher=$!
  at 1 159 749 CHEAT; at 1 340 594 'denars|renown'; at 1 341 717 'Teleport|relation'; sample; first=(x "${LINE[1]}" "${LINE[2]}")
  click 1 341 678; has 10 "SAVAS.BASLADI: id=#$id .*oyuncu=${PROFILE[1]} vs Looters \(toplam parti=3\)" || fail "battle $id did not start with both parties"; checking=1
  has 60 "SAVAS.HAZIR: id=#$id " || fail "battle scene $id not ready"
  slot=$(grep -oE "SAVAS.HAZIR: id=#$id slot=[0-9]+" "$L" | grep -oE '[0-9]+$'); B=$WORK/game/Logs/coop_battle_$slot.log
  inside $id 2 60 || fail "the two players are not both in battle $id"
  want=2
  if [ "$2" = kill ]; then
    c 1 key 70 >/dev/null; sleep .4; c 1 key 70 >/dev/null   # F1, F1: his men hold, so the battle lasts longer
    pid=$(game); [[ $pid =~ ^[0-9]+$ ]] || fail "game of client 2 not clear: '$pid'"
    kill -KILL $pid; say "battle $id: client 2 killed"; c 2 stop; c 2 start || fail "client 2 did not start again"
    has 60 'KATILDI: .*yeni=0' $((joined+1)) || fail "client 2 did not come back as known"; joined=$((joined+1))
    has 30 "SAVASTAN.AYRILDI: id=#$id parti=#${PARTY[2]} " || fail "party of client 2 did not leave battle $id"
    # first the losses ("Continue..."), then the question whether he rides back
    for ((i=0; i<40; i++)); do over $id && break; grep -qE "SAVAS.DESTEK: id=#$id .*taraf=0" "$L" && { BACK=1; break; }
      n=$(c 2 where '^(Continue|Ride)' | sort -k2n | tail -1 | cut -d' ' -f1,2); [ -n "$n" ] && click 2 $n; sleep .4; done
    if [ -n "$BACK" ]; then inside $id 3 60 || fail "client 2 rode back but is not in battle $id"; say "battle $id: client 2 is back in it"
    else over $id || fail "client 2 was not asked to ride back"; say "battle $id ended before client 2 could ride back"; fi
  fi
  for ((i=0; i<150; i++)); do over $id && break; [ $i -lt 5 ] && { charge 1; [ "$2" = kill ] && [ -z "$BACK" ] || charge 2; }; sleep 1.5; done
  over $id || fail "battle $id did not end"
  sleep 1; uncatch
  sonu=$(grep -aE "SAVAS.SONU: id=#$id " "$B" | tail -1 | tr -d '\r'); [ "$2" = kill ] && [ -z "$BACK" ] && want=1
  [[ $sonu == *kazanan=0* ]] || again "LOST battle $id"
  [[ $sonu == *oyuncu=$want\ sonucsuz=0* ]] || fail "battle server: '$sonu', expected $want players"
  # a won battle keeps the players on the field, as in vanilla: Tab leads back to the map
  for ((i=0; i<4; i++)); do sleep 2; for ((n=1; n<=want; n++)); do c $n key 09 >/dev/null; done; has 10 'KATILDI: .*yeni=0' $((joined+want)) && break; done
  has 60 'KATILDI: .*yeni=0' $((joined+want)) || fail "not everybody came back from battle $id"
  for n in 1 2; do result[$n]=$(last $n $id); [ "$(count "TEST TRUPA: parti=#${PARTY[$n]} id=#$id ")" -le 1 ] || fail "result of battle $id applied more than once to party $n"
    out[$n]=$(grep -E "SAVASTAN.AYRILDI: id=#$id parti=#${PARTY[$n]} " "$L" | tr -d '\r'); [ "$(grep -c . <<<"${out[$n]}")" -le 1 ] || fail "party $n left battle $id more than once"; done
  [ "$2" = kill ] || [ -z "${out[1]}${out[2]}" ] || fail "somebody left battle $id: ${out[*]}"
  [ -n "${result[2]}" ] || sample   # he left and did not come back: his losses are in the next report
  for n in 1 2; do [ -z "${result[$n]}" ] || LINE[$n]=${result[$n]}; done
  local shares=0; things=(0 0 0)
  for n in 1 2; do i=$(python3 -B tests/battle_check.py "$FILES" $id ${PARTY[$n]} "${first[$n]}" "${LINE[$n]}" "${result[$n]}" "${out[$n]}") || fail "battle $id, client $n"
    read -r dead wounded gold share things[$n] <<<"$i"; shares=$((shares+share)); FELL=$((FELL+dead+wounded))
    say "battle $id: ${NAME[$n]} lost $dead dead and $wounded wounded, got $gold denars, ${share}% and ${things[$n]} things to choose from"; done
  [ $shares -ge 90 ] && [ $shares -le 110 ] || fail "the shares of battle $id make $shares%"
  # the loot: each takes his own, then leaves the screen
  for n in 1 2; do if [ $n = 2 ] && [ $want = 1 ]; then go 2 '^Continue' "$MAP"; continue; fi
    go $n nothing '^contribution|^Experience|^Renown'
    [ "${things[$n]}" -eq 0 ] || take_loot $n $([ $id = 1 ] && echo ${things[$n]} || echo 1)   # later the low slots are full: each more would throw a thing of his own away
    leave $n || fail "client $n: no map after the spoils"; done
  first=(x "${LINE[1]}" "${LINE[2]}"); sample
  for n in 1 2; do i=$(($(num esya "${LINE[$n]}") - $(num esya "${first[$n]}")))
    if [ "${things[$n]}" -gt 0 ]; then [ $i -gt 0 ] && [ $i -le ${things[$n]} ] || fail "${NAME[$n]} got $i of ${things[$n]} things"; else [ $i -le 0 ] || fail "${NAME[$n]} got $i things from nowhere"; fi
    [ "$(num altin "${LINE[$n]}")" = "$(num altin "${first[$n]}")" ] || fail "gold of ${NAME[$n]} changed after battle $id"
    say "${NAME[$n]} took $i things"; done
  first=(x "${LINE[1]}" "${LINE[2]}"); sample
  for n in 1 2; do [ "$(state "${LINE[$n]}")" = "$(state "${first[$n]}")" ] || fail "battle $id counted again for ${NAME[$n]}: ${first[$n]}, then ${LINE[$n]}"; done
  [ "$(count "SAVAS.BITTI: id=#$id ")" = 1 ] || fail "battle $id ended more than once"; checking=; }

# --- the launcher's copy; everything lives in $W, nothing in the Steam install or in ~/.config
mkdir -p "$W" "$H/.config" "$H/.local/share" && touch "$W/.e2e-two" || exit 1
[ -e "$WORK/state.json" ] && coop stop --force
rm -rf "${W:?}/repo" "$SAVES" "$WORK/backups"; rm -f "$IPC"/coop_metrics_*.log "$IPC"/coop\ pb\ *.ini; mkdir -p "$COPY"; cp -r launcher mod "$COPY/" || exit 1
ln -sfn "$HOME/.local/share/Steam" "$H/.local/share/Steam"; ln -sfn "$(readlink -f "$HOME/.steam")" "$H/.steam"
printf '[paths]\nwork = %s\nwse2 = %s\ndirectx = %s\n' "$WORK" "${COOP_WSE2_ZIP:-$P/dl/WSE2.zip}" "$HOME/.cache/winetricks/directx9/directx_Jun2010_redist.exe" >"$H/.config/warband-coop.ini"
I=$COPY/mod/module_files/server
sed -i 's/^\[Coop\]\r\?$/&\ntest_world=1\ntest_uids=all\ntest_identity=1/' "$I/server_config.ini"
sed -i 's/^\[Coop\]\r\?$/&\ntest_identity=1/' "$I/battle_config_0.ini"   # the launcher makes the settings of every battle server from this one
sed -i 's/^def open_game(paths, state):$/&\n    return/' "$COPY/launcher/coop"
grep -q '^test_world=1' "$I/server_config.ini" && grep -q '^test_identity=1' "$I/server_config.ini" && grep -q '^test_identity=1' "$I/battle_config_0.ini" &&
  grep -A1 '^def open_game(' "$COPY/launcher/coop" | grep -qx '    return' || { echo "the launcher or the templates changed; fix the sed lines above"; exit 1; }
[ "${COOP_E2E_SETUP_ONLY:-}" = 1 ] && { echo "setup ok"; exit 0; }
sync_module; slow_frames
trap 'trap - EXIT; clean' EXIT
trap 'exit 130' INT TERM

: >"$OUT"; coop host >"$OUT" 2>&1 & HOST=$!
for ((i=0; i<1200; i++)); do grep -q 'Totul e pornit' "$OUT" && break; kill -0 $HOST 2>/dev/null || fail "launcher did not start the world"; sleep .5; done
[ $i -lt 1200 ] || fail "launcher did not start the world in 10 minutes"
grep -q 'TEST IDENTITY IS ON' "$L" || fail "test identity is not on"
say "the launcher started the world and the battle servers"

# --- two players, two different parties
for n in 1 2; do c $n start || fail "client $n did not start"
  has 40 'KATILDI: .*yeni=1' $n && has 10 'HELLO OK' $((2*n-1)) || fail "client $n did not enter as a new player"; create $n; say "${NAME[$n]} created"
  PROFILE=(x "$(strings -n 2 "$P/client-profiles/1.dat" | head -1)" CoopTest2); re="-> #[0-9]+ ${PROFILE[$n]} \[ip=127\.0\.0\.1\].*parti=#([0-9]+) "; has 25 "$re" || fail "no report of ${PROFILE[$n]}"
  [[ $(grep -E -- "$re" "$L" | tail -1) =~ $re ]]; PARTY[$n]=${BASH_REMATCH[1]}; troops $n; done
[ "${PARTY[1]}" != "${PARTY[2]}" ] || fail "both have party #${PARTY[1]}"
sample
for n in 1 2; do [ "$(num toplam "${LINE[$n]}")" -gt 10 ] || fail "no recruits: ${LINE[$n]}"; done
[ "$(state "${LINE[1]#*birlik=}")" != "$(state "${LINE[2]#*birlik=}")" ] || fail "the two parties look the same, their losses could be mistaken"
say "party #${PARTY[1]}:${LINE[1]#*birlik=}; party #${PARTY[2]}:${LINE[2]#*birlik=}"

id=0; fell=0
while [ $fell = 0 ]; do [ $((++id)) -le 4 ] || fail "four battles without a loss: the separate losses are not proven"; battle $id; fell=$FELL; done
say "PART 1 PASS: one battle, two parties, each with its own losses and spoils"
last=$((id+4)); BACK=
while [ -z "$BACK" ]; do [ $((++id)) -le $last ] || fail "client 2 was too late in four battles: the way back is not proven"; battle $id kill; done
say "PART 2 PASS: killed in battle $id, rode back, both stays counted once"

c 2 stop; c 1 stop; coop stop || fail "normal stop"
wait $HOST || fail "launcher ended with an error"; trap - EXIT
[ -z "$(coop_pids client1)$(coop_pids client2)" ] || { echo "processes left"; exit 1; }
ss -lun | grep -qE ':724[01357] ' && { echo "UDP 7240-7247 still taken"; exit 1; }
say "PASS on world ${WORLD:-1}"
