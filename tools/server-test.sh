#!/bin/bash
# server-test.sh : test campaign server on UDP 7240, with the console helper that keeps an empty world running.
#   start [--load-game] [--test-world] [--two] [--quiet-roads] | battles | save | stop
# --test-world switches on the mod's own test menu (Camp, "CHEAT MENU!") for this start; a plain start switches it off.
# --two lets a second client of the same Steam account in as another player (test identity); a plain start switches it off.
# --quiet-roads (only with --two): bandits and lords do not attack the players on the map.
# battles adds the two battle servers, UDP 7241 and 7243, next to a running campaign server.
. "$(dirname "$(readlink -f "$0")")/box.sh"
L=$P/game/Logs/coop_campaign_server.log; INI=$P/game/Modules/CoopCampaign/server/server_config.ini
case $1 in
  start) load=; world=; two=; quiet=; shift; for a; do case $a in --load-game) load=$a;; --test-world) world=1;; --two) two=1;; --quiet-roads) quiet=1;; *) exit 2;; esac; done
    [ -z "$(coop_pids server)" ] || { echo "server already runs"; exit 1; }
    ss -lun | grep -q ':7240 ' && { echo "UDP 7240 is taken by another program"; exit 1; }
    "$T/prepare.sh" || exit 1
    sed -i '/^test_\(world\|uids\|identity\|quiet_roads\)=/d' "$INI" "${INI%/*}"/battle_config_[01].ini; [ -n "$world" ] && sed -i 's/^\[Coop\]\r\?$/&\ntest_world=1\ntest_uids=all/' "$INI"
    [ -n "$two" ] && sed -i 's/^\[Coop\]\r\?$/&\ntest_identity=1/' "$INI" "${INI%/*}"/battle_config_[01].ini
    [ -n "$quiet" ] && sed -i 's/^\[Coop\]\r\?$/&\ntest_quiet_roads=1/' "$INI"
    [ -f "$L" ] && mv "$L" "$L.$(date +%Y%m%d%H%M%S)"; rm -rf "$P/tmp/box-server" "$P/tmp/concmd"
    (coop_box server server "$load") </dev/null >"$P/logs/server.log" 2>&1 & disown
    for i in $(seq 200); do grep -q HAZIR "$L" 2>/dev/null && break; sleep .3; done
    grep -q HAZIR "$L" || { echo "server not ready, see $L and $P/logs/server.log"; exit 1; }
    (coop_box server tick) </dev/null >"$P/logs/tick.log" 2>&1 & disown
    echo "server ready";;
  battles) [ -n "$(coop_pids server)" ] || { echo "start the campaign server first"; exit 1; }
    ss -lun | grep -qE ':724[13] ' && { echo "UDP 7241 or 7243 is taken"; exit 1; }
    for n in 0 1; do (coop_box server battle $n) </dev/null >"$P/logs/battle$n.log" 2>&1 & disown; done
    for i in $(seq 100); do [ $(ss -lun | grep -cE ':724[13] ') = 2 ] && { echo "battle servers ready"; exit; }; sleep .3; done
    echo "battle servers not ready, see $P/logs/battle?.log"; exit 1;;
  save) n=$(grep -c 'KAYIT: dunya kaydedildi' "$L"); echo wsave > "$P/tmp/concmd"
    for i in $(seq 50); do [ $(grep -c 'KAYIT: dunya kaydedildi' "$L") -gt $n ] && { echo saved; exit; }; sleep .2; done; echo "save not confirmed"; exit 1;;
  stop) coop_stop server && echo "server stopped";;
  *) sed -n '2,7p' "$0"; exit 2;;
esac
