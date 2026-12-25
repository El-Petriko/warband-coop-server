#!/bin/bash
# inside.sh : fixed steps that run inside a box (see box.sh); refuses to run outside one
[ -n "$COOP_BOX" ] || { echo "only inside a box"; exit 1; }
export WINEDEBUG=${WINEDEBUG:--all} WINEFSYNC=1 WINEDLLOVERRIDES="mscoree,mshtml=" SteamAppId=48700 SteamGameId=48700
export LD_LIBRARY_PATH=$P/proton/files/lib/x86_64-linux-gnu:$P/proton/files/lib/i386-linux-gnu PATH=$P/proton/files/bin:$PATH
W=$P/proton/files/bin/wine; D=/tmp/display; N=${COOP_BOX#client}
case $COOP_BOX in client*) export WINEPREFIX=$P/pfx$N;; *) export WINEPREFIX=$P/pfx;; esac
S='Modules\CoopCampaign\server\'
screen() { exec env -u DISPLAY gamescope --backend headless -W 1024 -H 768 --xwayland-count 1 -- bash "$T/inside.sh" "$@"; }
use_screen() { export DISPLAY=$(cat $D); case $DISPLAY in :[1-9][0-9]) ;; *) echo "bad display '$DISPLAY' (may be the desktop)"; exit 1;; esac; }
save_screen() { echo $DISPLAY > $D; use_screen; }
case $1 in
  client) screen _client "$2";;
  _client) save_screen; ls -t $XDG_RUNTIME_DIR | grep -E '^gamescope-[0-9]+$' | head -1 > /tmp/gamescope
    [ "$2" = debug ] && export WINEDEBUG=err+all,fixme-all,+loaddll,warn+module,+process
    export WINEDLLOVERRIDES="mscoree,mshtml=;d3d9=n;d3dx9_43=n;d3dcompiler_43=n"
    $W 'c:\windows\system32\steam.exe' "$P/game/mb_warband_wse2_x64_coop5.exe" --config-path "Modules\\CoopCampaign\\client\\c$N.ini" \
      --module CoopCampaign --no-intro --address 127.0.0.1 --campaign; echo "EXIT $?";;
  input) use_screen; shift; export WINEDLLOVERRIDES=; $W "$P/tmp/bin/inp.exe" 'Mount&Blade Warband WSE2' "$@";;
  shot) export GAMESCOPE_WAYLAND_DISPLAY=$(cat /tmp/gamescope); rm -f /tmp/shot.png; gamescopectl screenshot /tmp/shot.png >/dev/null 2>&1
    for i in $(seq 20); do [ -s /tmp/shot.png ] && break; sleep .2; done; sleep .3;;
  server) screen _server "$2";;
  _server) save_screen; $W mb_warband_wse2_dedicated_campaign_x64_coop.exe --config-path "${S}server_config.ini" -r "${S}campaign.txt" --module CoopCampaign $2 --save-no 0; echo "EXIT $?";;
  battle) use_screen; $W mb_warband_wse2_dedicated_x64_coop.exe --config-path "${S}battle_config_$2.ini" -r "${S}battle_$2.txt" --module CoopCampaign; echo "EXIT $?";;
  tick) use_screen; export WINEDLLOVERRIDES=; $W "$P/tmp/bin/tick.exe" "Z:$P/tmp/concmd"; echo "TICK EXIT $?";;
  *) echo "unknown step"; exit 2;;
esac
