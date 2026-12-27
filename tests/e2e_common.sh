# e2e_common.sh (sourced after tools/box.sh): what the e2e tests share.
# tools/build-mod.sh compiles only the module system; Lua and texts reach an install as plain files, so the test folder gets them here.
sync_module() { cp -r mod/module_files/lua mod/module_files/languages "$P/game/Modules/CoopCampaign/" || exit 1; }
# Nobody watches the hidden clients: 30 frames instead of 90 keep the laptop cooler. The game writes this file again when it closes.
slow_frames() { sed -i 's/^iMaxFrameRate=.*/iMaxFrameRate=30\r/; s/\r\r$/\r/' "$P"/pfx*/drive_c/users/steamuser/Documents/*WSE2/rgl_config.ini 2>/dev/null; return 0; }
