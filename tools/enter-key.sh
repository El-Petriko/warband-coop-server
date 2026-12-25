#!/bin/bash
# enter-key.sh [prefix]: El-Petriko types the game's serial key; it goes only into the probe prefix registry.
# The key is not echoed, logged or passed as an argument. Run by hand, never by an agent.
set -euo pipefail
PFX=${1:-$HOME/Games/warband-omerf-test/pfx1}; REG=$PFX/user.reg
[ -f "$REG" ] || { echo "Nu găsesc $REG"; exit 1; }
# Wine rewrites user.reg when it closes, so the prefix must not be in use.
for e in /proc/[0-9]*/task/*/environ; do
  if tr '\0' '\n' < "$e" 2>/dev/null | grep -qxF "WINEPREFIX=$PFX"; then echo "Jocul de probă rulează încă. Oprește-l întâi."; exit 1; fi
done 2>/dev/null
if grep -qF '[Software\\MountAndBladeWarbandKeys]' "$REG"; then echo "Prefixul are deja o cheie. Nu am schimbat nimic."; exit 1; fi
read -rsp "Cheia serială (nu se vede cât scrii): " KEY; echo
KEY=${KEY^^}
[[ $KEY =~ ^[A-Z0-9]{4}(-[A-Z0-9]{4}){3}$ ]] || { echo "Format greșit: aștept XXXX-XXXX-XXXX-XXXX. Nu am scris nimic."; exit 1; }
printf '\n[Software\\\\MountAndBladeWarbandKeys]\n"serial_key"="%s"\n' "$KEY" >> "$REG"
echo "Gata: cheia e în prefixul de probă."
