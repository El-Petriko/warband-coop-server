#!/bin/bash
# e2e_spoils.sh : ONE real client. The window of prisoners after a won battle, then the loot, then one click on the map.
# World and battle server are started by the LAUNCHER, set up as in e2e_battle_two.sh (same folders; do not run both at once).
# Proof: server log and the log of the client; OCR only finds the way. Looters knocked out by the clubs and stones of the recruits
# become prisoners; to take them the character spends a free skill point on Prisoner Management. Under 10 minutes.
# NOT tried in the game yet: the "+" of the character screen and the gesture that moves a man in the exchange window (see give).
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
. tools/box.sh; . tools/spoils.sh
. tests/e2e_common.sh
R=$RANDOM; NAME=Ana$R; t0=$SECONDS checking=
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
c() { COOP_CLIENT=1 tools/client-test.sh "$@"; }
clean() { c stop; [ -e "$WORK/state.json" ] && coop stop --force; }
attacked() { grep -qE "LORD SALDIRDI: .*oyuncu=#|HARITA ETKILESIM: (${NAME}|${PROFILE:-x}) <->" "$L"; }
again() { [ "${WORLD:-1}" -lt 4 ] || { say "FAIL: $1 on 4 worlds"; exit 1; }
  say "$1 on world ${WORLD:-1}; starting over"; trap - EXIT; clean; WORLD=$((${WORLD:-1}+1)) exec bash tests/e2e_spoils.sh; }
fail() { local f=$W/fail1; say "FAIL: $*"; tail -8 "$L" | cut -c1-200; echo "launcher:"; tail -5 "$OUT"; echo "client:"; cm SPOILS | tail -5
  if c text >$f.txt 2>/dev/null; then   # nothing is kept from a screen about the serial key
    if grep -qiE 'serial|key' $f.txt; then echo "client shows a serial key screen" | tee $f.txt; else c shot $f.png; fi; fi
  [ -z "$checking" ] && attacked && again AMBUSHED
  exit 1; }
count() { grep -cE -- "$1" "$L"; }
has() { local i; for ((i=0; i<$1*2; i++)); do [ "$(count "$2")" -ge "${3:-1}" ] && return; sleep .5; done; return 1; }
last() { grep -E -- "$1" "$L" | tail -1 | tr -d '\r'; }
# cm REGEX : lines of the client's own log; cn REGEX : how many; cwait SECONDS REGEX COUNT
cm() { cat "$P"/pfx1/drive_c/users/steamuser/Documents/*/WSE/CoopCampaign/coop_metrics_client.log 2>/dev/null | grep -E -- "$1" | tr -d '\r'; }
cn() { cm "$1" | wc -l; }
cwait() { local end=$((SECONDS+$1)); while [ "$(cn "$2")" -lt $3 ]; do [ $SECONDS -lt $end ] || return 1; sleep .5; done; }
sees() { [ -n "$(c where "$1")" ]; }
click() { c click $1 $2 >/dev/null; c move 900 300 >/dev/null; }
go() { local i seen xy; for ((i=0; i<15; i++)); do seen=$(c where "$2|$1"); [ -n "$(awk -v r="$2" '$3 ~ r' <<<"$seen")" ] && return
  xy=$(awk -v r="$1" '$3 ~ r' <<<"$seen" | sort -k2n | tail -1 | cut -d' ' -f1,2); [ -n "$xy" ] && click $xy; sleep .3; done; fail "no '$2' after '$1'"; }
at() { local i j; for ((i=0; i<4; i++)); do click $1 $2; for ((j=0; j<4; j++)); do sleep .3; sees "$3" && return; done; done; fail "no '$3' after click $1 $2"; }
lowest() { local i xy; for ((i=0; i<20; i++)); do xy=$(c where "$1" | sort -k2n | tail -1 | cut -d' ' -f1,2); [ -n "$xy" ] && { echo $xy; return; }; sleep .5; done; return 1; }
MAP='March|Inventor|Notes'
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

# --- one player, recruits, one point of Prisoner Management (else no prisoner can be taken)
c start || fail "client did not start"
has 40 'KATILDI: .*yeni=1' && has 10 'HELLO OK' || fail "client did not enter as a new player"
tries=0 banner=; for w in 'Male veteran' 'veteran apprentice' 'apprentice university' 'university Wanderlust' 'Wanderlust destiny' 'destiny Praven|Swadia' 'Praven|Swadia visible'; do go $w; done
{ c click 460 350; c key 23; c key 08 30; c type $NAME; c click 512 455; } >/dev/null
has 10 "KARAKTER: .* ad=$NAME gecerli=1" || fail "character not created"
for ((i=0; i<25; i++)); do if sees 'awarded|honour|carry'; then banner=1; x=(300 562 764 865); c click ${x[tries++ % 4]} 280 >/dev/null; sleep .5
  elif [ -n "$banner" ] && sees 'March|Not|Inventor|Charact|Repor'; then break; fi; sleep .3; done
[ $i -lt 25 ] || fail "banner screen not seen or not closed"
PROFILE=$(strings -n 2 "$P/client-profiles/1.dat" | head -1); re="-> #[0-9]+ $PROFILE \[ip=127\.0\.0\.1\].*parti=#([0-9]+) "
has 25 "$re" || fail "no report of $PROFILE"; [[ $(last "$re") =~ $re ]]; PARTY=${BASH_REMATCH[1]}
at 159 749 CHEAT; at 340 594 'denars|renown'; at 193 685 'Upgrade|Wound|Heal'
click 341 472; sleep .7; click 341 472; sleep .7
c stop; has 40 "AYRILDI: .*parti=#$PARTY," || fail "server did not see the client leave"
c start && has 40 'KATILDI: .*yeni=0' && has 10 'HELLO OK' 2 || fail "client did not enter again"
# fixed places on the 1024x768 screen: OCR does not read the small rows. "+" of Prisoner Management twice (7 Charisma allow 2 points)
xy=$(lowest '^Charact') || fail "no Character button on the map"; click $xy
for ((i=0; i<20; i++)); do sees 'Ironf|Athletics|Tactics' && break; sleep .5; done; [ $i -lt 20 ] || fail "character screen not open"
click 660 637; sleep .5; click 660 637; sleep .5
c shot "$W/char.png" >/dev/null
click 940 731   # Done
for ((i=0; i<20; i++)); do sees "$MAP" && break; sleep .5; done; [ $i -lt 20 ] || fail "character screen not closed"
say "$NAME, party #$PARTY, 20 recruits more; skill point tried (see $W/char.png)"

# --- 1. a won battle that leaves at least 2 prisoners
checking=1
# offered : prisoners and rescued in the last offer of the server
offered() { local l; l=$(last 'COOP-SPOILS player=[0-9]+ offered '); [[ $l =~ prisoners=([0-9]+)\ rescued=([0-9]+) ]] && echo $((BASH_REMATCH[1]+BASH_REMATCH[2])); }
for ((id=1; id<=4; id++)); do
  joined=$(count 'KATILDI: .*yeni=0') off=$(count 'COOP-SPOILS player=[0-9]+ offered ')
  at 159 749 CHEAT; at 340 594 'denars|renown'; at 341 717 'Teleport|relation'
  click 341 678; has 10 "SAVAS.BASLADI: id=#$id .*vs Looters" || fail "battle $id did not start"
  has 60 "SAVAS.HAZIR: id=#$id " || fail "battle scene $id not ready"
  slot=$(grep -oE "SAVAS.HAZIR: id=#$id slot=[0-9]+" "$L" | grep -oE '[0-9]+$'); B=$WORK/game/Logs/coop_battle_$slot.log
  for ((i=0; i<120; i++)); do cat "$IPC"/coop_metrics_worker_*.log 2>/dev/null | grep -qE "stage=132 .* bid=$id " && break; sleep .5; done
  [ $i -lt 120 ] || fail "the player is not in battle $id"
  for ((i=0; i<150; i++)); do grep -qE "SAVAS.BITTI: id=#$id " "$L" && break; [ $i -lt 5 ] && { c key 70; sleep .4; c key 72; } >/dev/null; sleep 1.5; done
  [ $i -lt 150 ] || fail "battle $id did not end"; sleep 1
  [[ $(grep -aE "SAVAS.SONU: id=#$id " "$B" | tail -1) == *kazanan=0* ]] || again "LOST battle $id"
  for ((i=0; i<4; i++)); do sleep 2; c key 09 >/dev/null; has 10 'KATILDI: .*yeni=0' $((joined+1)) && break; done
  has 60 'KATILDI: .*yeni=0' $((joined+1)) || fail "did not come back from battle $id"
  has 30 'COOP-SPOILS player=[0-9]+ offered ' $((off+1)) && n=$(offered) || n=0
  [ $n -ge 2 ] && break
  say "battle $id left $n men to take, too few; another battle"; leave 1 || fail "no map after battle $id"; sleep 5
done
[ $id -le 4 ] || fail "four won battles without 2 prisoners"
say "1. battle $id won, $n prisoners and rescued men offered"

# --- 2. the button, at once
open() { local asked opened i xy; asked=$(cn 'client window asked') opened=$(cn 'client window opened')
  for ((i=0; i<3; i++)); do xy=$(lowest '^Choose') || fail "no 'Choose prisoners' in the menu"; click $xy
    cwait 3 'client window asked' $((asked+1)) && break; done   # no "asked" = the click missed the line, not the fault looked for
  [ $i -lt 3 ] || fail "'Choose prisoners' does nothing"
  cwait 10 'client window opened' $((opened+1)) || fail "asked, but the window did not open in 10 s"; sleep 2; }
# shut : "Done" of the window, then the server must answer, unless nothing was taken and it has nothing to say
shut() { local closed res xy; closed=$(cn 'client window closed') res=$(count 'COOP-SPOILS player=[0-9]+ result ')
  xy=$(lowest '^Done') && click $xy || c key 1B >/dev/null
  cwait 15 'client window closed' $((closed+1)) || fail "the window did not close"
  [[ $(cm 'client window closed' | tail -1) =~ left.prisoners=([0-9]+)\ left.rescued=([0-9]+) ]] || fail "window closed, nothing sent"
  left=$((BASH_REMATCH[1]+BASH_REMATCH[2]))
  has 20 'COOP-SPOILS player=[0-9]+ result ' $((res+1)) || fail "the server did not get the result"
  [[ $(last 'COOP-SPOILS player=[0-9]+ result ') =~ offered=([0-9]+)/left=([0-9]+)/given=([0-9]+)/refused=([0-9]+)/removed=([0-9]+) ]]
  SOFF=${BASH_REMATCH[1]} SLEFT=${BASH_REMATCH[2]} GIVEN=${BASH_REMATCH[3]} REF=${BASH_REMATCH[4]} REM=${BASH_REMATCH[5]}
  sees 'Victory|contribution|^Choose|^Return' && ! sees "$MAP" || fail "after the window: not in the menu of the battle"; }
# give : men of the left list go over. The first time every gesture is tried in one opening (picture of each: $W/w-NAME.png), then the one that worked.
GESTURE=
rows() { local i r; for ((i=0; i<6; i++)); do r=$(c text | grep -oiE 'prisoners: *[0-9]+' | head -1); [ -n "$r" ] && { echo $r; return; }; sleep .5; done; return 1; }   # called in $( ): the caller must check
give() { local g xy b was now; open; was=$(rows) || fail "the count of prisoners cannot be read"
  for g in ${GESTURE:-click button ctrl double drag}; do
    xy='165 535'   # the only row of the lower left list: a fixed place, OCR misses it every other time
    case $g in click) click $xy;; ctrl) c ctrlclick $xy;; double) c click $xy; c click $xy;; drag) c drag $xy 850 560;;
      button) b=$(c where '^(Take|Give|Transfer|All|One)$' | tail -1 | cut -d' ' -f1,2); [ -n "$b" ] && click $b;; esac >/dev/null
    c move 512 400 >/dev/null; sleep 1; c shot "$W/w-$g.png" >/dev/null; now=$(rows) || fail "the count of prisoners cannot be read after '$g'"
    [ "$now" != "$was" ] && { GESTURE=$g; say "gesture '$g': [$was] became [$now]"; break; }
  done; [ -n "$GESTURE" ] || fail "no gesture moved a man (see $W/w-*.png)"; shut; }
# take : give, and the server must have given exactly what left the window, and offer exactly the rest next
take() { local before=$n; give
  [ $SOFF = $before ] && [ $SLEFT = $left ] && [ $GIVEN = $((before-left)) ] && [ $REF = 0 ] && [ $REM = 0 ] ||
    fail "window: $before offered, $left left; server: offered=$SOFF left=$SLEFT given=$GIVEN refused=$REF removed=$REM (refused: no free prisoner cell, see char.png)"
  n=$left; sleep 1; [ "$(offered)" = $n ] || [ $n = 0 ] || fail "the server now offers $(offered), expected $n"; }

# --- 3. and 4.
take; TAKEN=$GIVEN; say "2./3. window opened; took $GIVEN, $n left, back in the menu"
if [ $n -gt 0 ]; then
  take; TAKEN=$((TAKEN+GIVEN)); say "4. opened again with the rest; took $GIVEN more, $n left"
else fail "the first take emptied the window, the rest cannot be checked"; fi

# --- 5. the loot (as in e2e_battle_two.sh)
given=$(count 'COOP-LOOT .*op=1') shown=$(count 'COOP-LOOT .*op=0')
for ((t=0; t<5; t++)); do k=$(c where '^loot' | awk '$2>350' | sort -k2n | tail -1 | cut -d' ' -f1,2); [ -n "$k" ] && click $k
  has 6 'COOP-LOOT .*op=0' $((shown+1)) && break; done
[ $t -lt 5 ] || fail "the server did not offer the loot"; sleep 4
c click 68 100 >/dev/null; sleep .4; c click 750 460 >/dev/null; sleep .4; c move 900 300 >/dev/null
for ((k=0; k<12; k++)); do click 586 718; has 3 'COOP-LOOT .*op=1' $((given+1)) && break; click $((750+90*(k%3))) $((100+90*(k/3))); done
has 20 'COOP-LOOT .*op=1' $((given+1)) || fail "the server did not get the loot choice"
[[ $(last 'COOP-LOOT .*op=1') =~ taken=[1-9] ]] || fail "nothing taken from the loot window"
leave 1 || fail "no map after the spoils"
say "5. one thing of the loot taken, on the map"

# --- 6. ONE click, no Space: the world runs at once
sleep 2; z=$(last 'IZ-ZAMAN: '); [[ $z == *'->0 '* ]] && fail "the world runs before any click: $z"
runs=$(count 'IZ-ZAMAN: [0-9]+->0 ')
pos="-> #[0-9]+ $PROFILE .*konum=\((-?[0-9]+),(-?[0-9]+)\)"; [[ $(last "$pos") =~ $pos ]] || fail "no position"; p0=${BASH_REMATCH[1]},${BASH_REMATCH[2]}
[[ $(last 'TELEMETRI: ') =~ kampanya_saati=([0-9]+) ]] || fail "no campaign hour"; h0=${BASH_REMATCH[1]}
tel=$(count 'TELEMETRI: ') reps=$(count "$pos")
click 60 600
has 5 'IZ-ZAMAN: [0-9]+->0 ' $((runs+1)) || fail "5 s after the click the world still does not run: $(last 'IZ-ZAMAN: ')"
has 35 'TELEMETRI: ' $((tel+2)) && has 20 "$pos" $((reps+1)) || fail "no new report of the server"
[[ $(last "$pos") =~ $pos ]]; p1=${BASH_REMATCH[1]},${BASH_REMATCH[2]}
[[ $(last 'TELEMETRI: ') =~ kampanya_saati=([0-9]+) ]]; h1=${BASH_REMATCH[1]}
[ $p1 != $p0 ] && [ $h1 -gt $h0 ] || fail "party $p0 -> $p1, hour $h0 -> $h1"
say "6. one click: party $p0 -> $p1, hour $h0 -> $h1"

# --- 7. prisoners (party screen) and men (report of the server) stay
troop="TEST TRUPA: parti=#$PARTY id=#0 "
snap() { local m xy; m=$(count "$troop"); has 25 "$troop" $((m+1)) || fail "no report of the party"
  MEN=$(last "$troop" | sed -E 's#.*(toplam=.*)#\1#; s#/[0-9]*##g')
  xy=$(lowest '^Party') || fail "no Party button on the map"; click $xy; sleep 1.5
  PRIS=$(rows) || fail "the count of prisoners cannot be read on the party screen"
  xy=$(lowest '^Done') && click $xy || c key 1B >/dev/null; sleep 1; sees "$MAP" || fail "party screen not closed"; }
snap; m0=$MEN q0=$PRIS; [ "${q0//[^0-9]/}" = $TAKEN ] || fail "took $TAKEN prisoners, the party screen says $q0"
 sleep 30; snap
[ "$m0" = "$MEN" ] && [ "$q0" = "$PRIS" ] || fail "changed in 30 s: $m0 [$q0] then $MEN [$PRIS]"
say "7. same after 30 s: $MEN; $PRIS"
checking=

c stop; coop stop || fail "normal stop"
wait $HOST || fail "launcher ended with an error"; trap - EXIT
[ -z "$(coop_pids client1)" ] || { echo "processes left"; exit 1; }
ss -lun | grep -qE ':724[01357] ' && { echo "UDP 7240-7247 still taken"; exit 1; }
say "PASS on world ${WORLD:-1}"
