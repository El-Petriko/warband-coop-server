#!/bin/bash
# ############################################################################
# NERULAT / NEVER RUN with the game (written 2026-12-26, L7). It proves nothing until its first PASS.
# Refuses to start without COOP_E2E_REMOTE=1. After the first PASS: delete this block and the check below.
# ############################################################################
# e2e_remote.sh : map, battle, return to the map and restart (all of e2e_battle.sh), over a bad line: 80 ms and 1% loss in each direction.
# The servers move to UDP 7260, 7261 and 7263. tools/relay.py takes their usual ports 7240, 7241 and 7243 and passes the packets on, so
# the client cannot reach a server except through the relay. No sudo and no change to the network of the computer.
# The other tests stay as they are: this one runs a copy of tools/, launcher/ and tests/ with the ports changed, and its own server/ folder and client file.
#   COOP_DELAY=80 COOP_LOSS=1        the line; the delay is one way, so 80 means a ping of about 160 ms
#                                    COOP_DELAY=0 COOP_LOSS=0: only the relay, to tell a refusal of the relay from a slow line
#   COOP_SLOW=3                      how many times longer than on a good line e2e_battle.sh waits
#   COOP_REMOTE_ADDRESS=10.147.17.5  an address of THIS computer (for example the ZeroTier one) that the client uses instead of 127.0.0.1;
#                                    the module must be compiled from this branch, so that it reads server_address
#   COOP_E2E_SETUP_ONLY=1            prepares and checks the copy in COOP_TEST_DIR, starts nothing
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
[ "${COOP_E2E_REMOTE:-}" = 1 ] || { echo "NERULAT: tests/e2e_remote.sh was never run with the game; start it with COOP_E2E_REMOTE=1"; exit 1; }
. tools/box.sh
A=${COOP_REMOTE_ADDRESS:-127.0.0.1}; M=$P/game/Modules/CoopCampaign; W=$P/tmp/remote; STATS=$W/stats.json; relay=
[[ $A =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]] || { echo "bad COOP_REMOTE_ADDRESS"; exit 1; }
[ "$A" = 127.0.0.1 ] || grep -q server_address "$M/quick_strings.txt" || { echo "the compiled module does not read server_address; run tools/build-mod.sh"; exit 1; }
if [ "${COOP_E2E_SETUP_ONLY:-}" != 1 ]; then
  [ -z "$(coop_pids server)$(coop_pids client1)$(coop_pids client2)" ] || { echo "test server or client already runs"; exit 1; }
  ss -lun | grep -qE ':72[46][013] ' && { echo "UDP 7240, 7241, 7243, 7260, 7261 or 7263 taken"; exit 1; }
  diff -rq -x 'ID_*' -x module_info.py -x __pycache__ mod/module_system "$P/build/module_system" >&2 ||
    { echo "the test copy was built from another module source; run tools/build-mod.sh first"; exit 1; }
fi

# --- the copy, with its own ports, server folder and client file
rm -rf "$W" "$M/server-remote"; mkdir -p "$W/tests" && cp -rp tools launcher "$W/" && cp -p tests/{e2e_battle.sh,battle_catch.py} "$W/tests/" && cp -r "$M/server" "$M/server-remote" || exit 1
sed -i 's/724/726/g' "$W/tools/server-test.sh" "$W/tests/e2e_battle.sh"
sed -i 's#/server/server_config.ini#/server-remote/server_config.ini#' "$W/tools/server-test.sh"
sed -i -e 's#CoopCampaign\\server\\#CoopCampaign\\server-remote\\#' -e 's#client\\\\c\$N\.ini#client\\\\remote$N.ini#' -e "s/--address 127\.0\.0\.1/--address $A/" "$W/tools/inside.sh"
sed -i -E 's/^(iServerPort=|set_port )724([013])/\1726\2/' "$M"/server-remote/{server_config.ini,campaign.txt,battle_config_[01].ini,battle_[01].txt}
sed '/^server_address *=/d' "$M/client/c1.ini" >"$M/client/remote1.ini"
grep -q '^\[Coop\]' "$M/client/remote1.ini" || printf '\n[Coop]\n' >>"$M/client/remote1.ini"
sed -i "s/^\[Coop\].*/&\nserver_address=$A/" "$M/client/remote1.ini"
# every change above must have found its place: a missed one would test the wrong ports without saying so
want() { [ "$(cat "${@:3}" | grep -cE -- "$2")" = "$1" ] || { echo "the tools or the configurations changed ('$2' not found $1 times); fix the sed lines above"; exit 1; }; }
want 0 '724' "$W/tools/server-test.sh" "$W/tests/e2e_battle.sh"; want 1 '/server-remote/server_config.ini' "$W/tools/server-test.sh"
want 1 "^S='Modules.CoopCampaign.server-remote" "$W/tools/inside.sh"; want 1 'client..remote\$N\.ini' "$W/tools/inside.sh"; want 1 "address $A " "$W/tools/inside.sh"
want 3 '^iServerPort=726[013]' "$M"/server-remote/{server_config,battle_config_0,battle_config_1}.ini; want 3 '^set_port 726[013]' "$M"/server-remote/{campaign,battle_0,battle_1}.txt
want 0 '^(iServerPort=|set_port )724' "$M"/server-remote/*.{ini,txt}
want 1 "^server_address=$A\$" "$M/client/remote1.ini"
bash -n "$W/tools/server-test.sh" && bash -n "$W/tools/inside.sh" && bash -n "$W/tests/e2e_battle.sh" && bash "$W/tools/prepare.sh" || exit 1
[ "${COOP_E2E_SETUP_ONLY:-}" = 1 ] && { echo "setup ok"; exit 0; }

clean() { [ -n "$relay" ] && kill $relay 2>/dev/null; relay=; rm -rf "$M/server-remote" "$M/client/remote1.ini"; }
trap clean EXIT
trap 'exit 130' INT TERM
python3 tools/relay.py --listen "$A" --shift 20 --delay "${COOP_DELAY:-80}" --loss "${COOP_LOSS:-1}" --stats "$STATS" 7240 7241 7243 >"$W/relay.log" 2>&1 & relay=$!
for i in $(seq 50); do grep -q ready "$W/relay.log" && break; sleep .1; done; grep -q ready "$W/relay.log" || { cat "$W/relay.log"; exit 1; }
echo "line: ${COOP_DELAY:-80} ms one way, ${COOP_LOSS:-1}% loss, client goes to $A"
COOP_SLOW=${COOP_SLOW:-3} bash "$W/tests/e2e_battle.sh" || {
  grep -qi 'authori[sz]' "$P/logs/e2e_battle-fail.txt" 2>/dev/null && [ "$P/logs/e2e_battle-fail.txt" -nt "$W/relay.log" ] && echo "the server refused the client that came through the relay (Incorrect authorization key)"
  echo "FAIL over the bad line; compare with tests/e2e_battle.sh on a good one"; exit 1; }
kill -0 $relay 2>/dev/null || { echo "FAIL: the relay stopped during the test"; exit 1; }
kill $relay; wait $relay; relay=
# the proof that the traffic of the map and of a battle really went over the bad line
python3 - "$STATS" "${COOP_LOSS:-1}" <<'PY' || exit 1
import json, sys
ports, loss = json.load(open(sys.argv[1])), float(sys.argv[2])
battles = [p for p in ("7241", "7243") if ports[p]["up"] > 100 and ports[p]["down"] > 100]
if ports["7240"]["up"] < 100 or ports["7240"]["down"] < 100 or not battles: sys.exit(f"FAIL: too little traffic through the relay: {ports}")
for way in ("up", "down"):
    sent, lost = (sum(p[k] for p in ports.values()) for k in (way, way + "_lost"))
    if loss and not lost: sys.exit(f"FAIL: nothing was lost ({way})")
    print(f"{way}: {sent} packets passed, {lost} lost ({100 * lost / (sent + lost):.2f}%)")
PY
echo "PASS over the bad line"
