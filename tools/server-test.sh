#!/bin/bash
# server-test.sh : test campaign server on UDP 7240, with the console helper that keeps an empty world running.
#   start [--load-game] | save | stop
. "$(dirname "$(readlink -f "$0")")/box.sh"
L=$P/game/Logs/coop_campaign_server.log
case $1 in
  start) [[ ${2:-} =~ ^(--load-game)?$ ]] || exit 2
    [ -z "$(coop_pids server)" ] || { echo "server already runs"; exit 1; }
    ss -lun | grep -q ':7240 ' && { echo "UDP 7240 is taken by another program"; exit 1; }
    "$T/prepare.sh" || exit 1
    [ -f "$L" ] && mv "$L" "$L.$(date +%Y%m%d%H%M%S)"; rm -rf "$P/tmp/box-server" "$P/tmp/concmd"
    (coop_box server server "$2") </dev/null >"$P/logs/server.log" 2>&1 & disown
    for i in $(seq 200); do grep -q HAZIR "$L" 2>/dev/null && break; sleep .3; done
    grep -q HAZIR "$L" || { echo "server not ready, see $L and $P/logs/server.log"; exit 1; }
    (coop_box server tick) </dev/null >"$P/logs/tick.log" 2>&1 & disown
    echo "server ready";;
  save) n=$(grep -c 'KAYIT: dunya kaydedildi' "$L"); echo wsave > "$P/tmp/concmd"
    for i in $(seq 50); do [ $(grep -c 'KAYIT: dunya kaydedildi' "$L") -gt $n ] && { echo saved; exit; }; sleep .2; done; echo "save not confirmed"; exit 1;;
  stop) coop_stop server && echo "server stopped";;
  *) sed -n '2,3p' "$0"; exit 2;;
esac
