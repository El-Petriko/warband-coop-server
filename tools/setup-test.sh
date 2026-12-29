#!/bin/bash
# setup-test.sh [joc] : makes the test folder ($COOP_TEST_DIR, else ~/Games/warband-omerf-test). It never starts the game.
#   no argument  for the tests in memory and the simulator: needs nothing from the game
#   joc          also for the hidden game: copies from ~/Games/warband-coop (after `instaleaza` and a first `coop host`)
#                and from Steam's Proton Experimental; it only reads from them. The serial key is typed by you, not copied.
. "$(dirname "$(readlink -f "$0")")/box.sh"
[[ ${1:-} =~ ^(joc)?$ ]] || { echo "usage: setup-test.sh [joc]"; exit 2; }
P=$(realpath -m "$P"); W=$HOME/Games/warband-coop
if [ -e "$P" ] && [ ! -e "$P/.coop-test" ] && [ -n "$(ls -A "$P")" ]; then
  echo "$P exists and was not made by this script; not touching it (choose another one with COOP_TEST_DIR)"; exit 1; fi
if [ "${1:-}" = joc ]; then
  need mcs gamescope tesseract ss
  [ -f "$W/game/Modules/CoopCampaign/scripts.txt" ] || { echo "no game in $W: run 'instaleaza', then 'coop host' once"; exit 1; }
fi
mkdir -p "$P"/{build,logs,game/Modules/CoopCampaign} && touch "$P/.coop-test" || exit 1
if [ "${1:-}" = joc ]; then
  python3 -B - "$T/../launcher/coop" "$P" <<'PY' || exit 1
import shutil, subprocess, sys
from importlib.machinery import SourceFileLoader
from pathlib import Path
coop = SourceFileLoader("coop_launcher", sys.argv[1]).load_module()
paths, test = coop.Paths(), Path(sys.argv[2])
def copy(source, target, done):  # reflink where the file system can, so it costs no space
    if (target / done).exists():
        return
    print(f"copying {source} ...", flush=True)
    target.mkdir(parents=True, exist_ok=True)
    subprocess.run(["cp", "-a", "--reflink=auto", f"{source}/.", str(target)], check=True)
try:
    proton, game, archive = paths.proton(), paths.game, paths.wse2_zip()
    copy(proton, test / "proton", "files/bin/wine")
    copy(game, test / "game", "mb_warband.exe")
    for name in ("Logs", "Dumps", "WSE"):  # what the player's own games left behind
        shutil.rmtree(test / "game" / name, ignore_errors=True)
    (test / "game/Logs").mkdir()
    (test / "dl").mkdir(exist_ok=True)
    shutil.copy2(archive, test / "dl/WSE2.zip")
    profiles = "drive_c/users/steamuser/AppData/Roaming/Mount&Blade Warband WSE2/profiles.dat"
    player = paths.client_prefix / profiles
    paths.work, paths.logs, paths.module = test, test / "logs", test / "game/Modules/CoopCampaign"
    coop.configure_servers(paths)
    for name in ("pfx", "pfx1"):
        coop.prepare_prefix(paths, test / name)
    if player.is_file():  # the character profile (no key in it), so the game does not ask for a new one
        (test / "client-profiles").mkdir(exist_ok=True)
        shutil.copy2(player, test / "client-profiles/1.dat")
except coop.CoopError as error:
    sys.exit(str(error))
PY
  # the settings of the hidden client; client 2 gets its own copy from client-test.sh
  printf '%s\n' '[General]' bCheatMode=true bHasMultiplayerCampaign=true bPauseWhenMinimized=false bSuppressScriptErrors=false \
    bSuppressWarnings=false '' '[Graphics]' bWindowed=true iWindowedDisplayWidth=1024 iWindowedDisplayHeight=768 '' '[Log]' \
    bAutoFlushLog=true bBackupOnExit=true iMaxNumStoredLogs=50 sLogPath=client1_log.txt sStoredLogDirectory=Logs '' '[Network]' \
    bBreakWarbandCompatibility=true bLoopbackServer=true iNumPlayersLimit=250 iServerPort=7240 '' '[Coop]' native_orders=1 kill_list=1 \
    > "$P/game/Modules/CoopCampaign/client/c1.ini" || exit 1
fi
COOP_TEST_DIR=$P "$T/build-mod.sh" || exit 1
if [ "${1:-}" = joc ]; then
  cp -r "$T"/../mod/module_files/{lua,languages} "$P/game/Modules/CoopCampaign/" && COOP_TEST_DIR=$P "$T/prepare.sh" || exit 1
  grep -q '^"serial_key"=' "$P/pfx1/user.reg" || echo "Now type your serial key, once, yourself:  tools/enter-key.sh '$P/pfx1'"
fi
echo "test folder ready: $P"
