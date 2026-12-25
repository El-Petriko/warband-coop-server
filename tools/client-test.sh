#!/bin/bash
# client-test.sh : starts, stops and controls the TEST client only (own copy of the game, hidden screen, running Steam).
#   start [debug] | stop | status | text | shot FILE.png | click X Y | move X Y | key HEX [TIMES] | type TEXT | where REGEX
# The client number comes from COOP_CLIENT (1-9, default 1). Nothing here runs caller-supplied commands.
. "$(dirname "$(readlink -f "$0")")/box.sh"
N=${COOP_CLIENT:-1}; [[ $N =~ ^[1-9]$ ]] || { echo "bad COOP_CLIENT"; exit 2; }
B=client$N; R=$P/tmp/box-$B; LOG=$P/logs/$B.log
die() { echo "$*" >&2; exit 2; }
input() { (coop_box $B input "$@") | grep -v fsync; }
shot() { (coop_box $B shot) >/dev/null 2>&1; [ -s "$R/tmp/shot.png" ] || die "no screenshot"; }
ocr() { shot; magick "$R/tmp/shot.png" -resize 200% -colorspace Gray "$R/tmp/ocr.png"; OMP_THREAD_LIMIT=2 timeout 20 tesseract "$R/tmp/ocr.png" - -l afr --psm 11 "$@" 2>/dev/null; }
num() { [[ $1 =~ ^[0-9]{1,4}$ ]] || die "not a number: $1"; }
case $1 in
  start) [[ ${2:-} =~ ^(debug)?$ ]] || die "start [debug]"
    pgrep -x steam >/dev/null || die "Steam is not running; not starting it"
    [ -z "$(coop_pids $B)" ] || die "client $N already runs"
    "$T/prepare.sh" || exit 1
    [ -d "$P/pfx$N" ] || cp -a --reflink=auto "$P/pfx" "$P/pfx$N"
    C=$P/game/Modules/CoopCampaign/client; [ -f "$C/c$N.ini" ] || sed "s/client1_log/client${N}_log/" "$C/c1.ini" > "$C/c$N.ini"
    rm -rf "${R:?}"; (coop_box $B client "$2") </dev/null >"$LOG" 2>&1 & disown
    for i in $(seq 50); do [ -s "$R/tmp/display" ] && break; sleep .2; done; [ -s "$R/tmp/display" ] || die "no hidden screen, see $LOG"
    echo "client $N started on $(cat "$R/tmp/display"), log $LOG";;
  stop) coop_stop $B && echo "client $N stopped";;
  status) l=$(coop_pids $B); [ -n "$l" ] || { echo "not running"; exit 1; }; ps -o pid=,etimes=,comm= -p $(echo $l | tr ' ' ,);;
  text) ocr | grep '[A-Za-z0-9]\{2\}';;
  where) ocr tsv | awk -F'\t' -v r="$2" '$12 ~ r {printf "%d %d %s\n",($7+$9/2)/2,($8+$10/2)/2,$12}';;
  shot) [[ $2 == *.png ]] || die "shot FILE.png"; shot; cp "$R/tmp/shot.png" "$2";;
  click|move) num "$2"; num "$3"; input $1 $2 $3;;
  key) [[ $2 =~ ^[0-9A-Fa-f]{1,2}$ ]] || die "key HEX [TIMES]"; num "${3:-1}"; k=(); for ((i=0; i<${3:-1}; i++)); do k+=(key $2); done; input "${k[@]}";;
  type) [[ $2 =~ ^[A-Za-z0-9\ ]{1,32}$ ]] || die "letters, digits and spaces only"; input text "$2";;
  *) sed -n '2,4p' "$0"; exit 2;;
esac
