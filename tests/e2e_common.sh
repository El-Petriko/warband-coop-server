# e2e_common.sh (sourced after tools/box.sh): what the e2e tests share.
# tools/build-mod.sh compiles only the module system; Lua and texts reach an install as plain files, so the test folder gets them here.
sync_module() { cp -r mod/module_files/lua mod/module_files/languages "$P/game/Modules/CoopCampaign/" || exit 1; }
