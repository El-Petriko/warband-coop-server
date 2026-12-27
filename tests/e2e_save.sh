#!/bin/bash
# e2e_save.sh : the world is started by the LAUNCHER; two real clients of one Steam account get two characters, with other men, gold and places; then
#   1. the campaign server is killed with SIGKILL: the launcher must bring the world back from the last save, by itself;
#   2. everything is stopped by force and the save is cut in half: the next `coop host` must return to the good copy.
# Before each, client 2 travels after the save. Both times both players must come back, each with the gold, men and place of the last save.
# The launcher runs from a copy with five changes: test world and test identity on, a save every 120 s, no host client, own work folder ($W).
# The clients are those of the test folder, with their own prefix (pfx1); the serial key is never read or copied.
# Needs Steam running and UDP 7240-7247 free. Stops only what it started. About 10 minutes.
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
. tools/box.sh; . tools/spoils.sh
. tests/e2e_common.sh
R=$RANDOM; NAME=(x Ana$R Dan$R); t0=$SECONDS checking=   # checking: while the restored state is compared an attack on the map is no excuse
W=${COOP_SAVE_TEST_DIR:-$HOME/Games/warband-coop-e2e-save}; WORK=$W/work; H=$W/home; COPY=$W/repo; OUT=$W/host.out
L=$WORK/game/Logs/coop_campaign_server.log; SAVES="$WORK/pfx/drive_c/users/steamuser/Documents/Mount&Blade Warband WSE2/CoopCampaign/Savegames"
if [ "${COOP_E2E_SETUP_ONLY:-}" != 1 ]; then   # setup only: prepares the launcher's copy, starts nothing
  [ -z "$(coop_pids server)$(coop_pids client1)$(coop_pids client2)" ] || { echo "test server or client already runs"; exit 1; }
  ss -lun | grep -qE ':724[01357] ' && { echo "UDP 7240-7247 taken"; exit 1; }
fi
# The clients are in the test folder, the servers are built from this copy: both must come from the same module source.
diff -rq -x 'ID_*' -x module_info.py -x __pycache__ mod/module_system "$P/build/module_system" >&2 ||
  { echo "the test client was built from another module source; run this from the copy it was built from"; exit 1; }
[ -e "$W" ] && [ ! -e "$W/.e2e-save" ] && { echo "$W exists and is not from this test"; exit 1; }
say() { echo "[$((SECONDS-t0))s] $*"; }
coop() { env HOME="$H" python3 -u "$COPY/launcher/coop" "$@"; }
c() { COOP_CLIENT=$1 tools/client-test.sh "${@:2}"; }
quit_clients() { c 2 stop; c 1 stop; }   # client 2 lives in the Wine session of client 1
clean() { quit_clients; [ -e "$WORK/state.json" ] && coop stop --force; }
attacked() { grep -qE "LORD SALDIRDI: .*oyuncu=#|HARITA ETKILESIM: (${NAME[1]}|${NAME[2]}|${PROFILE[1]:-x}|${PROFILE[2]:-x}) <->" "$L"; }
fail() { local n f; say "FAIL: $*"; tail -8 "$L" | cut -c1-200; echo "launcher:"; tail -5 "$OUT"
  for n in 1 2; do f=$W/fail$n; c $n text >$f.txt 2>/dev/null || continue   # nothing is kept from a screen about the serial key
    if grep -qiE 'serial|key' $f.txt; then echo "client $n shows a serial key screen" | tee $f.txt; else c $n shot $f.png; fi; done
  # bandits on the road are the game working, not a fault: new world, 4 at most. Never an excuse while the restored state is being checked.
  if [ -z "$checking" ] && attacked && [ "${WORLD:-1}" -lt 4 ]; then
    say "AMBUSHED on world ${WORLD:-1}; starting over"; trap - EXIT; clean; WORLD=$((${WORLD:-1}+1)) exec bash tests/e2e_save.sh; fi
  exit 1; }
# count REGEX [FILE] ; has SECONDS REGEX [COUNT] [FILE] : waits until the file, by default the server log, has COUNT such lines
count() { grep -scE -- "$1" "${2:-$L}"; }
has() { local i n; for ((i=0; i<$1*2; i++)); do n=$(count "$2" "$4"); [ "${n:-0}" -ge "${3:-1}" ] && return; sleep .5; done; return 1; }
sees() { [ -n "$(c $1 where "$2")" ]; }
click() { c $1 click $2 $3 >/dev/null; c $1 move 900 300 >/dev/null; }   # the mouse moves away: OCR cannot read a highlighted line
# go CLIENT WORD NEXT : clicks the lowest WORD (menu lines are below the text) until the screen with NEXT appears
go() { local i seen xy; for ((i=0; i<15; i++)); do seen=$(c $1 where "$2|$3"); [ -n "$(awk -v r="$3" '$3 ~ r' <<<"$seen")" ] && return
  xy=$(awk -v r="$2" '$3 ~ r' <<<"$seen" | sort -k2n | tail -1 | cut -d' ' -f1,2); [ -n "$xy" ] && click $1 $xy; sleep .3; done; fail "client $1: no '$3' after '$2'"; }
at() { local i j; for ((i=0; i<4; i++)); do click $1 $2 $3; for ((j=0; j<4; j++)); do sleep .3; sees $1 "$4" && return; done; done; fail "client $1: no '$4' after click $2 $3"; }
# create CLIENT : the character, then the banner; one already taken by somebody is refused
create() { local i banner= w tries=0 at=(300 562 764 865); for w in 'Male veteran' 'veteran apprentice' 'apprentice university' 'university Wanderlust' 'Wanderlust destiny' 'destiny Praven|Swadia' 'Praven|Swadia visible'; do go $1 $w; done
  { c $1 click 460 350; c $1 key 23; c $1 key 08 30; c $1 type ${NAME[$1]}; c $1 click 512 455; } >/dev/null
  has 10 "KARAKTER: .* ad=${NAME[$1]} gecerli=1" || fail "client $1: character not created"
  for ((i=0; i<25; i++)); do if sees $1 'awarded|honour|carry'; then banner=1; c $1 click ${at[(tries++ + $1 - 1) % 4]} 280 >/dev/null; sleep .5
    elif [ -n "$banner" ] && sees $1 'March|Not|Inventor|Charact|Repor'; then return; fi; sleep .3; done
  fail "client $1: banner screen not seen or not closed (seen=${banner:-0})"; }
# troops CLIENT : ten recruits; client 2 trains his and gets more gold, so that the two parties cannot be mistaken for each other
troops() { local i xy; at $1 159 749 CHEAT; at $1 340 594 'denars|renown'
  if [ $1 = 2 ]; then for ((i=0; i<10; i++)); do xy=$(c 2 where 'denars' | head -1 | cut -d' ' -f1,2); [ -n "$xy" ] && break; sleep .3; done
    [ -n "$xy" ] || fail "client 2: no gold in the test menu"; click 2 $xy; sleep .7; fi
  at $1 193 685 'Upgrade|Wound|Heal'; click $1 341 472; sleep .7; [ $1 = 1 ] || { click $1 341 513; sleep .7; }
  # the way out of the test menu is below the visible part of the list; a client that enters again starts on the map
  c $1 stop; has 40 "AYRILDI: .*parti=#${PARTY[$1]}," || fail "server did not see client $1 leave"   # until then it refuses the same account
  c $1 start && has 40 'KATILDI: .*yeni=0' $1 && has 10 'HELLO OK' $((2*$1)) || fail "client $1 did not enter again"; }
# state CLIENT... : waits for the next 15 s report of each; sets PARTY X Y GOLD UNITS by client number (UNITS without the wounded, who heal;
# GOLD as if no pay day had come since this server started: the launcher begins a new log at every start)
state() { local n a b na=() nb=()
  for n in "$@"; do na[n]=$(count "-> #[0-9]+ ${PROFILE[n]} .*parti=#"); nb[n]=$(count "TEST TRUPA: parti=#${PARTY[n]:-x} id=#0 "); done
  for n in "$@"; do a="-> #[0-9]+ ${PROFILE[n]} .*parti=#([0-9]+) konum=\((-?[0-9]+),(-?[0-9]+)\)"
    has 25 "$a" $((na[n]+1)) || fail "no report of ${PROFILE[n]}"; [[ $(grep -E -- "$a" "$L" | tail -1) =~ $a ]]
    PARTY[n]=${BASH_REMATCH[1]} X[n]=${BASH_REMATCH[2]} Y[n]=${BASH_REMATCH[3]}
    b="TEST TRUPA: parti=#${PARTY[n]} id=#0 .*altin=(-?[0-9]+) toplam=[0-9]+ birlik= *(.*)"
    has 5 "$b" $((nb[n]+1)) || fail "no report of party #${PARTY[n]}"; [[ $(unpaid "$L" | grep -E "$b" | tail -1 | tr -d '\r') =~ $b ]]
    GOLD[n]=${BASH_REMATCH[1]} UNITS[n]=$(sed 's#/[0-9]*##g' <<<"${BASH_REMATCH[2]}"); done; }
near() { local dx=$(($1 - ($3))) dy=$(($2 - ($4))); [ $((dx*dx+dy*dy)) -lt 4 ]; }
copies() { ls "$WORK/backups"/sg00-*.sav 2>/dev/null | sort | tail -1; }
saves() { count 'KAYIT: dunya kaydedildi'; }
# wages_saved PARTY : gold paid to that party before the save in $saved, so already in it (nothing else runs in the server while it saves)
wages_saved() { paid <(awk -v n=$nsaved '{ print } /KAYIT: dunya kaydedildi/ && ++c == n { exit }' "$L") $1 -; }
towns() { count "MERKEZ: .*\(${PROFILE[2]}\) ->"; }
# walk : client 2 travels away from where the last report saw him
walk() { local x=${X[2]} y=${Y[2]} xy m i
  for xy in '60 600' '960 600' '60 120' '960 120'; do m=$(towns)
    for i in 1 2 3; do c 2 click $xy >/dev/null; sleep 3; [ "$(towns)" = "$m" ] || break; done   # in a town the next click would choose from its menu
    state 1 2; near ${X[2]} ${Y[2]} $x $y || return 0
    sees 2 '^Wait$' && click 2 340 717; done
  fail "${NAME[2]} did not travel"; }
# save_then_walk : a copy made while both parties stand still, in different places; then client 2 walks away, so the state of the crash differs
# from the save. The mod saves by itself every minute, so a save may fall on the walk: then the same again with the next copy.
save_then_walk() { local try i n c0 was
  for ((try=1; try<=6; try++)); do state 1 2; near ${X[1]} ${Y[1]} ${X[2]} ${Y[2]} && walk
    was="${X[*]} ${Y[*]}"; c0=$(copies); for ((i=0; i<300; i++)); do [ "$(copies)" != "$c0" ] && break; sleep .5; done; [ $i -lt 300 ] || fail "no new copy in 150 s"
    saved=$(copies) nsaved=$(saves); state 1 2
    [ "${X[*]} ${Y[*]}" = "$was" ] || { say "still on the road when saved"; continue; }
    near ${X[1]} ${Y[1]} ${X[2]} ${Y[2]} && continue
    for n in 1 2; do SAVED[n]="party #${PARTY[n]}, gold $((GOLD[n]+$(wages_saved ${PARTY[n]}))), men ${UNITS[n]}" SX[n]=${X[n]} SY[n]=${Y[n]}
      say "$(basename "$saved"): ${NAME[n]}, ${SAVED[n]}, at ${SX[n]},${SY[n]}"; done
    walk; unsaved && return; say "saved again on the road, at ${X[2]},${Y[2]}"; done
  fail "no save with both parties standing still, followed by a walk, in 6 tries"; }
unsaved() { [ "$(copies) $(saves)" = "$saved $nsaved" ]; }
host() { : >"$OUT"; coop host >"$OUT" 2>&1 & HOST=$!
  for ((i=0; i<1200; i++)); do grep -q 'Totul e pornit' "$OUT" && return; kill -0 $HOST 2>/dev/null || break; sleep .5; done; fail "launcher did not start the world"; }
# back WHAT : both clients come back and each must have his own state of the last save, without the wages paid since the restart
back() { local n; checking=1
  for n in 1 2; do c $n start || fail "client $n did not start again"
    has 40 'KATILDI: .*yeni=0' $n || fail "$1: ${NAME[n]} did not come back as known"; done
  state 1 2
  for n in 1 2; do i="party #${PARTY[n]}, gold ${GOLD[n]}, men ${UNITS[n]}"; [ "$i" = "${SAVED[n]}" ] || fail "$1: ${NAME[n]} saved with ${SAVED[n]}; now $i"
    near ${X[n]} ${Y[n]} ${SX[n]} ${SY[n]} || fail "$1: ${NAME[n]} saved at ${SX[n]},${SY[n]}, now at ${X[n]},${Y[n]}"
    say "$1: ${NAME[n]} is back as saved: $i, at ${X[n]},${Y[n]}"; done
  [ "$(count 'KATILDI: ')" = 2 ] && [ "$(count 'KARAKTER: ')" = 0 ] || fail "$1: somebody entered twice or was created again"
  checking=; }

# --- the launcher's copy; everything lives in $W, nothing in the Steam install or in ~/.config
mkdir -p "$W" "$H/.config" "$H/.local/share" && touch "$W/.e2e-save" || exit 1
[ -e "$WORK/state.json" ] && coop stop --force
rm -rf "${W:?}/repo" "$SAVES" "$WORK/backups"; mkdir -p "$COPY"; cp -r launcher mod "$COPY/" || exit 1
ln -sfn "$HOME/.local/share/Steam" "$H/.local/share/Steam"; ln -sfn "$(readlink -f "$HOME/.steam")" "$H/.steam"
printf '[paths]\nwork = %s\nwse2 = %s\n' "$WORK" "${COOP_WSE2_ZIP:-$P/dl/WSE2.zip}" >"$H/.config/warband-coop.ini"
sed -i 's/^\[Coop\]\r\?$/&\ntest_world=1\ntest_uids=all\ntest_identity=1/' "$COPY/mod/module_files/server/server_config.ini"
sed -i -e 's/^SAVE_EVERY = 300/SAVE_EVERY = 120/' -e 's/^def open_game(paths, state):$/&\n    return/' "$COPY/launcher/coop"
grep -q '^test_world=1' "$COPY/mod/module_files/server/server_config.ini" && grep -q '^test_identity=1' "$COPY/mod/module_files/server/server_config.ini" && grep -q '^SAVE_EVERY = 120' "$COPY/launcher/coop" &&
  grep -A1 '^def open_game(' "$COPY/launcher/coop" | grep -qx '    return' || { echo "the launcher or the template changed; fix the sed lines above"; exit 1; }
[ "${COOP_E2E_SETUP_ONLY:-}" = 1 ] && { echo "setup ok"; exit 0; }
sync_module; slow_frames
trap 'trap - EXIT; clean' EXIT
trap 'exit 130' INT TERM

# --- two players, each with his own men, gold and place
host; grep -q 'TEST IDENTITY IS ON' "$L" || fail "test identity is not on"; say "the launcher started the world"
for n in 1 2; do c $n start || fail "client $n did not start"
  has 40 'KATILDI: .*yeni=1' $n && has 10 'HELLO OK' $((2*n-1)) || fail "client $n did not enter as a new player"
  PROFILE=(x "$(strings -n 2 "$P/client-profiles/1.dat" | head -1)" CoopTest2); [[ ${PROFILE[1]} =~ ^[A-Za-z0-9_]+$ ]] || fail "profile of client 1 not clear: ${PROFILE[1]}"
  create $n; state $n; troops $n; done
state 1 2
for n in 1 2; do [ "$(wc -w <<<"${UNITS[n]}")" -gt 1 ] || fail "no recruits: ${UNITS[n]}"
  say "${NAME[n]}: party #${PARTY[n]}, gold ${GOLD[n]}, men ${UNITS[n]}, at ${X[n]},${Y[n]}"; done
[ "${PARTY[1]}" != "${PARTY[2]}" ] && [ "${GOLD[1]}" != "${GOLD[2]}" ] && [ "${UNITS[1]#* }" != "${UNITS[2]#* }" ] || fail "the two players look the same, a mix-up would not be seen"

# --- 1. the server dies
save_then_walk
pid=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["campaign"])' "$WORK/state.json")
tr '\0' '\n' <"/proc/$pid/environ" | grep -qx "WINEPREFIX=$WORK/pfx" || fail "process $pid is not the campaign server of this test"
kill -KILL "$pid"; unsaved || fail "saved again just before the kill; run the test again"; say "campaign server killed, ${NAME[2]} at ${X[2]},${Y[2]}"
quit_clients   # before the world is back, so that no old client enters it
has 240 'Lumea merge din nou' 1 "$OUT" || fail "the launcher did not restart the world"
back "after the crash"

# --- 2. forced stop and a damaged save
save_then_walk
coop stop --force || fail "forced stop"   # before the clients: the world is saved when a player leaves
unsaved || fail "saved again just before the stop; run the test again"; say "stopped by force, ${NAME[2]} at ${X[2]},${Y[2]}"
quit_clients; wait $HOST; cp "$(copies)" "$W/last-good.sav"
truncate -s 1000000 "$SAVES/sg00.sav"; host
grep -q 'Revin la cea mai nou' "$OUT" || fail "the launcher did not say that it returned to a copy"
back "after a damaged save"

quit_clients; coop stop || fail "normal stop"
wait $HOST || fail "launcher ended with an error"; trap - EXIT
[ -z "$(coop_pids client1)$(coop_pids client2)" ] || { echo "processes left"; exit 1; }
ss -lun | grep -qE ':724[01357] ' && { echo "UDP 7240-7247 still taken"; exit 1; }
say "PASS on world ${WORLD:-1}"
