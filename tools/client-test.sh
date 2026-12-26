#!/bin/bash
# client-test.sh : starts, stops and controls the TEST client only (own copy of the game, hidden screen, running Steam).
#   start [debug] | stop | status | text | shot FILE.png | click X Y | move X Y | key HEX [TIMES] | type TEXT | where REGEX
# The client number comes from COOP_CLIENT (1 or 2, default 1). Client 2 joins the Wine session of client 1, so it starts after
# it and stops before it, and the server sees it as 127.0.0.2: it can enter only with `server-test.sh start --two`.
# Nothing here runs caller-supplied commands.
. "$(dirname "$(readlink -f "$0")")/box.sh"
N=${COOP_CLIENT:-1}; [[ $N =~ ^[12]$ ]] || { echo "bad COOP_CLIENT"; exit 2; }
B=client$N; R=$P/tmp/box-client1; SHOT=$R/tmp/shot$N.png; LOG=$P/logs/$B.log
die() { echo "$*" >&2; exit 2; }
input() { (coop_box $B input "$@") | grep -v fsync; }
shot() { (coop_box $B shot) >/dev/null 2>&1; [ -s "$SHOT" ] || die "no screenshot"; }
ocr() { shot; magick "$SHOT" -resize 200% -colorspace Gray "$R/tmp/ocr$N.png"; OMP_THREAD_LIMIT=2 timeout 20 tesseract "$R/tmp/ocr$N.png" - -l afr --psm 11 "$@" 2>/dev/null; }
num() { [[ $1 =~ ^[0-9]{1,4}$ ]] || die "not a number: $1"; }
case $1 in
  start) [[ ${2:-} =~ ^(debug)?$ ]] || die "start [debug]"
    pgrep -x steam >/dev/null || die "Steam is not running; not starting it"
    [ -z "$(coop_pids $B)" ] || die "client $N already runs"
    "$T/prepare.sh" || exit 1
    if [ $N = 1 ]; then [ -d "$P/pfx1" ] || cp -a --reflink=auto "$P/pfx" "$P/pfx1"
    else [ -n "$(coop_pids client1)" ] || die "start client 1 first"; fi
    C=$P/game/Modules/CoopCampaign/client; [ -f "$C/c$N.ini" ] || sed "s/client1_log/client${N}_log/" "$C/c1.ini" > "$C/c$N.ini"
    if [ $N = 1 ]; then rm -rf "${R:?}"; else rm -f "$R"/tmp/{display,gamescope}$N "$SHOT"; fi; (coop_box $B client "$2") </dev/null >"$LOG" 2>&1 & disown
    for i in $(seq 50); do [ -s "$R/tmp/display$N" ] && break; sleep .2; done; [ -s "$R/tmp/display$N" ] || die "no hidden screen, see $LOG"
    echo "client $N started on $(cat "$R/tmp/display$N"), log $LOG";;
  stop) [ $N = 1 ] && [ -n "$(coop_pids client2)" ] && die "stop client 2 first"; coop_stop $B && echo "client $N stopped";;
  status) l=$(coop_pids $B); [ -n "$l" ] || { echo "not running"; exit 1; }; ps -o pid=,etimes=,comm= -p $(echo $l | tr ' ' ,);;
  text) ocr | grep '[A-Za-z0-9]\{2\}';;
  where) ocr tsv | awk -F'\t' -v r="$2" '$12 ~ r {printf "%d %d %s\n",($7+$9/2)/2,($8+$10/2)/2,$12}';;
  shot) [[ $2 == *.png ]] || die "shot FILE.png"; shot; cp "$SHOT" "$2";;
  click|move) num "$2"; num "$3"; input $1 $2 $3;;
  key) [[ $2 =~ ^[0-9A-Fa-f]{1,2}$ ]] || die "key HEX [TIMES]"; num "${3:-1}"; k=(); for ((i=0; i<${3:-1}; i++)); do k+=(key $2); done; input "${k[@]}";;
  type) [[ $2 =~ ^[A-Za-z0-9\ ]{1,32}$ ]] || die "letters, digits and spaces only"; input text "$2";;
  *) sed -n '2,4p' "$0"; exit 2;;
esac
