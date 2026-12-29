#!/usr/bin/env python3
"""Meniul de încercat cu mâna, pe un calculator fals: jocul, serverele și Steam sunt programe goale. Nimic nu atinge jocul adevărat.
python3 tests/try_menu.py [ro|en] [folder]     (implicit ~/Games/coop-t-l25-meniu; se șterge la ieșire doar ce a făcut el)"""
import json, os, shutil, struct, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent / "launcher")]
import test_menu
from test_launcher import sha, write


def save(text, hours, version=1601):
    """O salvare cu antetul adevărat, ca meniul să vadă ziua."""
    word = lambda t: len(t).to_bytes(4, "little") + t
    return (b"WRDR" + (1174).to_bytes(4, "little") + version.to_bytes(4, "little") + word(b"Eu") + word(b"Eu") + (1).to_bytes(4, "little")
            + struct.pack("<f", hours) + text.encode() + b"." * 1000)


HEROES = [{"nr": 0, "owner": 77, "chosen": 1, "inside": 0, "level": 9, "renown": 120, "gold": 450, "men": 31, "fiefs": 2, "near": "Praven",
           "kingdom": "Kingdom of Swadia", "name": "Alaric"},
          {"nr": 1, "owner": 88, "chosen": 1, "inside": 0, "level": 7, "renown": 64, "gold": 1210, "men": 24, "fiefs": 0, "near": "Suno", "kingdom": "", "name": "Berta"}]


def prepare(computer):
    """Umple calculatorul fals cu o lume jucată, un prieten și câteva programe goale."""
    computer.setUp()
    for name, code in {"ip": 'echo \'[{"ifname":"zt0","addr_info":[{"local":"10.147.17.5"}]}]\'', "steam": "exit 0", "notify-send": "exit 0",
                       "ping": 'for i in $(seq 20); do sleep 0.15; echo "64 bytes: time=2$((i % 10)) ms"; done; echo "20 packets transmitted, 20 received"'}.items():
        write(computer.root / "bin" / name, f"#!/bin/sh\n{code}\n")
        (computer.root / "bin" / name).chmod(0o755)
    write(computer.root / "docs/ghid.md", (test_menu.LAUNCHER.parent / "docs/ghid.md").read_bytes())
    coop, p = computer.launcher()
    shutil.copytree(computer.steam / "MountBlade Warband", p.game, dirs_exist_ok=True)  # copia de joc, ca după prima pornire
    (p.prefix / ".coop-ready").touch()
    for number, (text, hours) in enumerate((("unu", 400), ("doi", 448), ("trei", 520.6)), 1):
        data = save(text, hours)
        copy = p.backups / f"sg00-{number:06}-202612{20 + number}.201500-{sha(data)[:16]}.sav"
        write(copy, data)
        write(copy.with_suffix(".json"), json.dumps({"characters": HEROES}))
    write(p.saves / "sg00.sav", data)
    write(p.work / "jucat", "15000")
    write(p.work / "menu.json", json.dumps({"friends": [{"name": "Ana", "address": "10.147.17.9"}], "names": {"77": "Eu (tu)", "88": "Ana"}}))
    write(computer.root / "players", "Eu\nAna")
    return [sys.executable, str(computer.root / "launcher/coop")]


def main():
    chosen = [a for a in sys.argv[1:] if a in ("ro", "en")]
    folder = Path(next((a for a in sys.argv[1:] if a not in chosen), "~/Games/coop-t-l25-meniu")).expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    tempfile.tempdir = str(folder)
    computer = test_menu.TerminalTests()
    try:
        command = prepare(computer)
        env = {**computer.env, **{k: v for k, v in os.environ.items() if k in ("TERM", "COLORTERM", "LANG", "LC_ALL", "LC_MESSAGES", "LC_CTYPE", "NO_COLOR")}}
        if chosen:
            write(computer.home / ".config/warband-coop.ini", f"[menu]\nlanguage = {chosen[0]}\n")
        return subprocess.run(command, env=env).returncode
    finally:
        computer.doCleanups()


if __name__ == "__main__":
    sys.exit(main())
