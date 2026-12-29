# e2e_common.sh (sourced after tools/box.sh): what the e2e tests share.
# tools/build-mod.sh compiles only the module system; Lua and texts reach an install as plain files, so the test folder gets them here.
sync_module() { cp -r mod/module_files/lua mod/module_files/languages "$P/game/Modules/CoopCampaign/" || exit 1; }
# Nobody watches the hidden clients: 30 frames instead of 90 keep the laptop cooler. The game writes this file again when it closes.
slow_frames() { sed -i 's/^iMaxFrameRate=.*/iMaxFrameRate=30\r/; s/\r\r$/\r/' "$P"/pfx*/drive_c/users/steamuser/Documents/*WSE2/rgl_config.ini 2>/dev/null; return 0; }

# --- the windows after a victory: "Continue..." opens the men, their "Done" leads to the loot by itself, its "Return" to the map.
# These use $L, the log of the server, $P and fail of the test that calls them.
cc() { COOP_CLIENT=$1 tools/client-test.sh "${@:2}"; }
tap() { cc $1 click $2 $3 >/dev/null; cc $1 move 900 300 >/dev/null; }
said() { grep -cE -- "$1" "$L"; }
# Both clients share the prefix of client 1 and so one log; they are led through the windows one at a time, so an open one is of the client led.
client_said() { cat "$P"/pfx1/drive_c/users/steamuser/Documents/*/WSE/CoopCampaign/coop_metrics_client.log 2>/dev/null | grep -cE -- "$1"; }
VICTORY='contribution|Experience|Renown'   # the menu after a won battle; its "Continue..." is at 342 513
LOOT_SHOWN='COOP-LOOT .*op=0 rows.offered=[1-9]' LOOT_CLOSED='COOP-LOOT .*op=1'
loot_open() { [ "$(said "$LOOT_SHOWN")" -gt "$(said "$LOOT_CLOSED")" ]; }
men_open() { [ "$(client_said 'client window opened')" -gt "$(client_said 'client window closed')" ]; }
# onmap CLIENT : the map is there within 15 s, with no click
onmap() { local i; for ((i=0; i<30*${SLOW:-1}; i++)); do [ -n "$(cc $1 where 'March|Inventor|Notes')" ] && return; sleep .5; done; return 1; }
# to_loot CLIENT : on from the menu of the victory, or from the window of the men, taking nothing of them. 0 = the loot window is
# asked for, 1 = the map. Once the men are shut it clicks nothing: the loot or the map must come by itself.
to_loot() { local k=$1 i last=-8 shut=
  men_open || loot_open || for ((i=0; i<10*${SLOW:-1}; i++)); do   # the spoils can come after the map: the menu first
    [ -n "$(cc $k where "$VICTORY")" ] && break; sleep .5; done
  for ((i=0; i<60*${SLOW:-1}; i++)); do
    loot_open && return 0
    if men_open; then sleep 2; tap $k 596 721; shut=1; sleep 2; continue; fi
    [ -n "$(cc $k where 'March|Inventor|Notes')" ] && return 1
    if [ -z "$shut" ] && [ $((i-last)) -ge 8 ]; then # a fixed place: OCR reads it as "CGontinue"
      [ -n "$(cc $k where "$VICTORY")" ] && { tap $k 342 513; last=$i; }; fi
    sleep .5; done; fail "client $k: neither the loot window nor the map after the victory"; }
# leave CLIENT : through what is left of the windows, taking nothing, to the map (replaces the one of tools/spoils.sh)
leave() { local i; if to_loot $1; then sleep 4
    for ((i=0; i<4; i++)); do tap $1 586 718; sleep 3; loot_open || break; done; fi   # "Return"
  onmap $1; }
