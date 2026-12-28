# box.sh (sourced): isolated box for the test copy of the game, and the way to stop what runs inside it.
# coop_box NAME verb args... runs inside.sh in a bubblewrap box; boxes with the same NAME share /tmp, /run and /dev/shm,
# so a second call can reach the display and the Wine session of the first one. Clients 2-9 join the session of client 1.
T=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
P=${COOP_TEST_DIR:-$HOME/Games/warband-omerf-test}

# The root layout differs between distributions (Arch: /lib64 -> usr/lib, Debian: /lib64 -> usr/lib64), so boxes copy this machine's.
ROOTFS=(--ro-bind /usr /usr)
for d in bin sbin lib lib64; do
  if [ -L /$d ]; then ROOTFS+=(--symlink "$(readlink /$d)" /$d); elif [ -d /$d ]; then ROOTFS+=(--ro-bind /$d /$d); fi
done
# Steam: ~/.steam/root points to the installation (Debian's installer uses ~/.steam/debian-installation).
STEAM=$(readlink -f "$HOME/.steam/root"); [ -d "$STEAM/linux64" ] || STEAM=$HOME/.local/share/Steam

# need PROGRAM... : stops with the names of the missing programs
need() { local c m=; for c; do command -v "$c" >/dev/null || m+=" $c"; done
  [ -z "$m" ] || { echo "missing programs:$m (see docs/mediu-de-lucru.md)" >&2; exit 1; }; }
need bwrap python3

coop_box() {
  local name=$1 R=$P/tmp/box-${1/#client[2-9]/client1} S=$STEAM H=$HOME steam=() nv=() d; shift
  mkdir -p "$R"/{tmp/.X11-unix,run,shm}; chmod 1777 "$R"/tmp/.X11-unix; chmod 700 "$R"/run
  # displays :0-:9 are marked as taken: the box shares the host network, so it must never pick the real desktop
  for d in 0 1 2 3 4 5 6 7 8 9; do printf '%10d\n' 1 > "$R/tmp/.X$d-lock"; done
  for d in /dev/nvidia*; do nv+=(--dev-bind-try "$d" "$d"); done
  # Only clients see Steam: its pipe, pid, shared memory and libraries. No config, userdata, tokens or desktop.
  case $name in client*) steam=(--bind /dev/shm/u$UID-ValveIPCSharedObj-Steam /dev/shm/u$UID-ValveIPCSharedObj-Steam
    --ro-bind $S/linux64 $S/linux64 --ro-bind $S/linux32 $S/linux32 --ro-bind $S/legacycompat $S/legacycompat
    --dir $H/.steam --symlink $S $H/.steam/root --symlink $S $H/.steam/steam --symlink $S/linux64 $H/.steam/sdk64 --symlink $S/linux32 $H/.steam/sdk32
    --bind $H/.steam/steam.pipe $H/.steam/steam.pipe --ro-bind $H/.steam/steam.pid $H/.steam/steam.pid
    --setenv STEAM_COMPAT_CLIENT_INSTALL_PATH $S);; esac
  exec bwrap --unshare-ipc "${ROOTFS[@]}" \
    --ro-bind /etc /etc --proc /proc --dev /dev --dev-bind /dev/dri /dev/dri "${nv[@]}" --ro-bind /sys /sys \
    --bind "$R/tmp" /tmp --dir /run/user --bind "$R/run" /run/user/$UID --bind "$R/shm" /dev/shm --tmpfs /home \
    --bind "$P" "$P" --ro-bind "$T" "$T" --clearenv --setenv HOME "$H" --setenv PATH /usr/bin:/usr/games --setenv LANG C.UTF-8 --setenv USER "$USER" \
    --setenv XDG_RUNTIME_DIR /run/user/$UID --setenv P "$P" --setenv T "$T" --setenv COOP_BOX "$name" --setenv COOP_ID "$P:$name" "${steam[@]}" \
    --chdir "$P/game" bash "$T/inside.sh" "$@"
}

# pids started inside box NAME of this test folder (marked COOP_ID=folder:NAME in their environment). Looks at every thread: when the main thread
# has ended but others live on, the process shows as defunct, its own environ is unreadable, yet it still holds its ports.
coop_pids() {
  grep -lszxF -- "COOP_ID=$P:$1" /proc/[0-9]*/task/*/environ | cut -d/ -f3 | sort -un
}

# polite first, then hard; afterwards the box starts clean
coop_stop() {
  local sig i l; for sig in TERM KILL; do
    l=$(coop_pids $1); [ -z "$l" ] && break; kill -$sig $l 2>/dev/null
    for i in 1 2 3 4 5 6 7 8 9 10; do [ -z "$(coop_pids $1)" ] && break; sleep .3; done; done
  [ -z "$(coop_pids $1)" ] || { echo "box $1 did not stop"; return 1; }
  rm -rf "${P:?}/tmp/box-$1"
}
