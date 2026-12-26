# spoils.sh (sourced): the way out of the menu after a battle. OCR does not read "Return to the map." well, so its place is worked out:
# 45 below the last "Claim ..." line, or at 513 when the player has neither loot nor prisoners to claim.
# way_out CLIENT : prints the y of "Return to the map."; messages can lie over the menu, so it looks three times
way_out() { local i y; for i in 1 2 3; do y=$(COOP_CLIENT=$1 tools/client-test.sh where '^(Claim|back-?pack|available|slots)' | sort -k2n | tail -1 | cut -d' ' -f2)
  [ -n "$y" ] && { echo $((y+45)); return; }; sleep .5; done; echo 513; }
# leave CLIENT [Y] : clicks the way out until the map is there; Y, if known, is tried first. The menu is read again before every other click.
leave() { local i j y=${2:-}   # the spoils can come after the map: without this wait the first click would send the party walking
  for ((i=0; i<10*${SLOW:-1}; i++)); do [ -n "$(COOP_CLIENT=$1 tools/client-test.sh where 'contribution|Experience|Renown')" ] && break; sleep .5; done
  for i in 1 2 3 4 5 6; do [ -n "$y" ] || y=$(way_out $1)
    COOP_CLIENT=$1 tools/client-test.sh click 345 $y >/dev/null; COOP_CLIENT=$1 tools/client-test.sh move 900 300 >/dev/null; y=
    for ((j=0; j<4*${SLOW:-1}; j++)); do sleep .3; [ -n "$(COOP_CLIENT=$1 tools/client-test.sh where 'March|Inventor|Notes')" ] && return; done; done; return 1; }
# Pay day (every 168 hours of the game, about 11 minutes) takes gold from both players at once and can fall between any two samples.
# The server writes "MAAS: parti=#P altin degisimi=N" for it. unpaid LOG : the log with "altin=" of every party as if nobody had been paid.
unpaid() { awk 'match($0, /MAAS: parti=#[0-9]+ altin degisimi=-?[0-9]+/) { split(substr($0, RSTART, RLENGTH), a, /[#=]/); split(a[3], p, " "); sum[p[1]] += a[4] }
  match($0, /TEST TRUPA: parti=#[0-9]+/) { p[1] = substr($0, RSTART+19, RLENGTH-19)
    if (match($0, /altin=-?[0-9]+/)) $0 = substr($0, 1, RSTART+5) (substr($0, RSTART+6, RLENGTH-6) - sum[p[1]]) substr($0, RSTART+RLENGTH) }
  { print }' "$1"; }
# paid LOG PARTY LINE : gold paid to (or, below 0, by) that party after that line of the log
paid() { awk -v p="$2" -v line="$3" '$0 == line { n = 0 } match($0, "MAAS: parti=#" p " altin degisimi=-?[0-9]+") { a = substr($0, RSTART, RLENGTH); sub(/.*=/, "", a); n += a } END { print n+0 }' "$1"; }
