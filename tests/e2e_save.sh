#!/bin/bash
# e2e_save.sh : the world is started by the LAUNCHER; one real client gets gold, men and a place on the map; then
#   1. the campaign server is killed with SIGKILL: the launcher must bring the world back from the last save, by itself;
#   2. everything is stopped by force and the save is cut in half: the next `coop host` must return to the good copy.
# Both times the same player must come back with the gold, men and place of the last save, not of the moment of the crash.
# The launcher runs from a copy with four changes: test world on, a save every 120 s, no host client, own work folder ($W).
# The client is the one of the test folder, with its own prefix (pfx1); the serial key is never read or copied.
# Needs Steam running and UDP 7240-7247 free. Stops only what it started. First run about 7 minutes, later about 5.
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
. tools/box.sh
C=tools/client-test.sh; NAME=Test$RANDOM; t0=$SECONDS checking=
W=${COOP_SAVE_TEST_DIR:-$HOME/Games/warband-coop-e2e-save}; WORK=$W/work; H=$W/home; COPY=$W/repo; OUT=$W/host.out
L=$WORK/game/Logs/coop_campaign_server.log; SAVES="$WORK/pfx/drive_c/users/steamuser/Documents/Mount&Blade Warband WSE2/CoopCampaign/Savegames"
if [ "${COOP_E2E_SETUP_ONLY:-}" != 1 ]; then   # setup only: prepares the launcher's copy, starts nothing
  [ -z "$(coop_pids server)$(coop_pids client1)$(coop_pids client2)" ] || { echo "test server or client already runs"; exit 1; }
  ss -lun | grep -qE ':724[01357] ' && { echo "UDP 7240-7247 taken"; exit 1; }
fi
# The client is the one in the test folder, the servers are built from this copy: both must come from the same module source.
diff -rq -x 'ID_*' -x module_info.py -x __pycache__ mod/module_system "$P/build/module_system" >&2 ||
  { echo "the test client was built from another module source; run this from the copy it was built from"; exit 1; }
[ -e "$W" ] && [ ! -e "$W/.e2e-save" ] && { echo "$W exists and is not from this test"; exit 1; }
say() { echo "[$((SECONDS-t0))s] $*"; }
coop() { env HOME="$H" python3 -u "$COPY/launcher/coop" "$@"; }
clean() { $C stop; [ -e "$WORK/state.json" ] && coop stop --force; }
fail() { say "FAIL: $*"; tail -5 "$L" | cut -c1-200; echo "launcher:"; tail -5 "$OUT"
  if $C text >"$W/fail.txt" 2>/dev/null; then   # nothing is kept from a screen about the serial key
    if grep -qiE 'serial|key' "$W/fail.txt"; then echo "the client shows a serial key screen" | tee "$W/fail.txt"; else $C shot "$W/fail.png"; fi; fi
  # bandits on the road are the game working, not a fault: new world, 4 at most. Never an excuse once the saved state is being checked.
  if [ -z "$checking" ] && attacked && [ "${WORLD:-1}" -lt 4 ]; then
    say "AMBUSHED on world ${WORLD:-1}; starting over"; trap - EXIT; clean; WORLD=$((${WORLD:-1}+1)) exec bash tests/e2e_save.sh; fi
  exit 1; }
# has SECONDS REGEX [FILE] : waits for a line, by default in the server log
has() { local i; for ((i=0; i<$1*2; i++)); do grep -qE -- "$2" "${3:-$L}" 2>/dev/null && return; sleep .5; done; return 1; }
attacked() { grep -qE "LORD SALDIRDI: .*oyuncu=#|HARITA ETKILESIM: $NAME <->" "$L"; }
sees() { [ -n "$($C where "$1")" ]; }
click() { $C click $1 $2 >/dev/null; $C move 900 300 >/dev/null; }
go() { local i seen xy; for ((i=0; i<15; i++)); do seen=$($C where "$1|$2"); grep -qE " ($2)" <<<"$seen" && return
  xy=$(grep -m1 -E " ($1)" <<<"$seen" | cut -d' ' -f1,2); [ -n "$xy" ] && click $xy; sleep .3; done; fail "no '$2' after '$1'"; }
at() { local i j; for ((i=0; i<4; i++)); do click $1 $2; for ((j=0; j<4; j++)); do sleep .3; sees "$3" && return; done; done; fail "no '$3' after click $1 $2"; }
# state : waits for the next 15 s sample of both lines; sets PARTY X Y GOLD UNITS (without the wounded, who heal)
state() { local a="-> #[0-9]+ $NAME .*parti=#([0-9]+) konum=\((-?[0-9]+),(-?[0-9]+)\)" b='TEST TRUPA: parti=#([0-9]+) id=#0 .*altin=(-?[0-9]+) toplam=[0-9]+ birlik= *(.*)' n m i
  n=$(grep -cE -- "$a" "$L"); m=$(grep -cE "$b" "$L")
  for ((i=0; i<50; i++)); do [ "$(grep -cE -- "$a" "$L")" -gt "$n" ] && [ "$(grep -cE "$b" "$L")" -gt "$m" ] && break; sleep .5; done; [ $i -lt 50 ] || fail "no sample of the player"
  [[ $(grep -E -- "$a" "$L" | tail -1) =~ $a ]]; PARTY=${BASH_REMATCH[1]} X=${BASH_REMATCH[2]} Y=${BASH_REMATCH[3]}
  [[ $(grep -E "$b" "$L" | tail -1 | tr -d '\r') =~ $b ]]; [ "${BASH_REMATCH[1]}" = "$PARTY" ] || fail "sample of another party: ${BASH_REMATCH[1]}, not $PARTY"
  GOLD=${BASH_REMATCH[2]} UNITS=$(sed 's#/[0-9]*##g' <<<"${BASH_REMATCH[3]}"); }
near() { local dx=$((X - x1)) dy=$((Y - y1)); [ $((dx*dx+dy*dy)) -lt 4 ]; }
towns() { grep -c "MERKEZ: .*($NAME) ->" "$L"; }
copies() { ls "$WORK/backups"/sg00-*.sav 2>/dev/null | sort | tail -1; }
host() { : >"$OUT"; coop host >"$OUT" 2>&1 & HOST=$!
  for ((i=0; i<1200; i++)); do grep -q 'Totul e pornit' "$OUT" && return; kill -0 $HOST 2>/dev/null || break; sleep .5; done; fail "launcher did not start the world"; }
# back WHAT : the client comes back and must have the state of the last save
back() { checking=1; $C stop; $C start || fail "client did not start again"
  has 40 'KATILDI: .*yeni=0' || fail "$1: player did not come back as known"
  state; [ "$PARTY $GOLD $UNITS" = "$party $gold $units" ] || fail "$1: saved #$party gold $gold, $units; now #$PARTY gold $GOLD, $UNITS"
  near || fail "$1: saved at $x1,$y1, now at $X,$Y"
  grep -q 'KARAKTER: ' "$L" && fail "$1: character created again"
  say "$1: $NAME is back as saved: party #$PARTY, gold $GOLD, men $UNITS, at $X,$Y"; }

# --- the launcher's copy; everything lives in $W, nothing in the Steam install or in ~/.config
mkdir -p "$W" "$H/.config" "$H/.local/share" && touch "$W/.e2e-save" || exit 1
[ -e "$WORK/state.json" ] && coop stop --force
rm -rf "${W:?}/repo" "$SAVES" "$WORK/backups"; mkdir -p "$COPY"; cp -r launcher mod "$COPY/" || exit 1
ln -sfn "$HOME/.local/share/Steam" "$H/.local/share/Steam"; ln -sfn "$(readlink -f "$HOME/.steam")" "$H/.steam"
printf '[paths]\nwork = %s\nwse2 = %s\n' "$WORK" "${COOP_WSE2_ZIP:-$P/dl/WSE2.zip}" >"$H/.config/warband-coop.ini"
sed -i 's/^\[Coop\]\r\?$/&\ntest_world=1\ntest_uids=all/' "$COPY/mod/module_files/server/server_config.ini"
sed -i -e 's/^SAVE_EVERY = 300/SAVE_EVERY = 120/' -e 's/^        client = start_client(paths, state, "127.0.0.1")$/        client = None/' "$COPY/launcher/coop"
grep -q '^test_world=1' "$COPY/mod/module_files/server/server_config.ini" && grep -q '^SAVE_EVERY = 120' "$COPY/launcher/coop" &&
  grep -q '^        client = None$' "$COPY/launcher/coop" || { echo "the launcher or the template changed; fix the sed lines above"; exit 1; }
[ "${COOP_E2E_SETUP_ONLY:-}" = 1 ] && { echo "setup ok"; exit 0; }
trap 'trap - EXIT; clean' EXIT
trap 'exit 130' INT TERM

# --- a player with men, gold and a place of their own
host; say "the launcher started the world"
$C start || fail "client did not start"
has 40 'KATILDI: .*yeni=1' && has 10 'HELLO OK' || fail "player did not enter as new"
go Male veteran; go veteran apprentice; go apprentice university; go university Wanderlust; go Wanderlust destiny; go destiny 'Praven|Swadia'; go 'Praven|Swadia' visible
$C click 460 350 >/dev/null; $C key 23 >/dev/null; $C key 08 30 >/dev/null; $C type $NAME >/dev/null; $C click 512 455 >/dev/null
has 10 "KARAKTER: .* ad=$NAME gecerli=1" || fail "character not created"
banner=; for ((i=0; i<25; i++)); do if sees 'awarded|honour|carry'; then banner=1; $C click 300 300 >/dev/null
  elif [ -n "$banner" ] && sees 'March|Not|Inventor|Charact|Repor'; then break; fi; sleep .3; done
[ $i -lt 25 ] || fail "banner screen not seen or not closed (seen=${banner:-0})"
at 159 749 CHEAT; at 340 594 'denars|renown'; at 193 685 'Upgrade|Wound|Heal'
for y in 472 513; do click 341 $y; sleep .7; done
state; [ "$(wc -w <<<"$UNITS")" -gt 1 ] || fail "no recruits: $UNITS"
say "character $NAME: party #$PARTY, gold $GOLD, men $UNITS, at $X,$Y"
# the way out of the test menu is below the visible part of the list; a client that enters again starts on the map
$C stop; has 40 "AYRILDI: .*parti=#$PARTY," || fail "server did not see the player leave"   # until then it refuses the same account
$C start && has 40 'KATILDI: .*yeni=0' || fail "client did not enter again"

# --- the last save: a copy made while the party stands still; then the party walks away, so the state of the crash differs from
# the save. The mod saves by itself every minute, so a save may fall on the walk: then the same again with the next copy.
for ((try=1; try<=4; try++)); do
  c0=$(copies); for ((i=0; i<300; i++)); do [ "$(copies)" != "$c0" ] && break; sleep .5; done; [ $i -lt 300 ] || fail "no new copy in 150 s"
  saved=$(copies); state; party=$PARTY gold=$GOLD units=$UNITS x1=$X y1=$Y; say "saved in $(basename "$saved"): gold $gold, at $x1,$y1"
  for xy in '60 600' '960 600' '60 120' '960 120'; do m=$(towns); for i in 1 2 3; do $C click $xy >/dev/null; sleep 3
      [ "$(towns)" = "$m" ] || break; done; state; near || break   # in a town the next click would choose from its menu
    sees '^Wait$' && click 340 717; done
  near && fail "party did not travel after the save"
  [ "$(copies)" = "$saved" ] && break; say "saved again on the road, at $X,$Y"
done
[ $try -le 4 ] || fail "the world was saved on the road 4 times"

# --- 1. the server dies
pid=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["campaign"])' "$WORK/state.json")
tr '\0' '\n' <"/proc/$pid/environ" | grep -qx "WINEPREFIX=$WORK/pfx" || fail "process $pid is not the campaign server of this test"
kill -KILL "$pid"; [ "$(copies)" = "$saved" ] || fail "saved again just before the kill; run the test again"; say "campaign server killed at $X,$Y"
has 240 'Lumea merge din nou' "$OUT" || fail "the launcher did not restart the world"
back "after the crash"

# --- 2. forced stop and a damaged save
$C stop; coop stop --force || fail "forced stop"
wait $HOST; cp "$(copies)" "$W/last-good.sav"
truncate -s 1000000 "$SAVES/sg00.sav"; host
grep -q 'Revin la cea mai nou' "$OUT" || fail "the launcher did not say that it returned to a copy"
back "after a damaged save"

$C stop; coop stop || fail "normal stop"
wait $HOST || fail "launcher ended with an error"; trap - EXIT
[ -z "$(coop_pids client1)" ] || { echo "processes left"; exit 1; }
ss -lun | grep -qE ':724[01357] ' && { echo "UDP 7240-7247 still taken"; exit 1; }
say "PASS on world ${WORLD:-1}"
