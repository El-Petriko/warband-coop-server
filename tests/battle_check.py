#!/usr/bin/env python3
"""Checks one battle of two players against the files of the battle server.
battle_check.py FOLDER BATTLE PARTY BEFORE AFTER FINAL WITHDRAWN : BEFORE and AFTER are lines "TEST TRUPA" of that party, FINAL is the line
of the result of this battle or "", WITHDRAWN the line "SAVASTAN AYRILDI" or "". FOLDER has copies of "coop battle <slot>.ini" (who takes part), "coop battle * res.ini",
"* w<row>.ini" and "coop pb <uid>.ini". Prints "<dead> <wounded> <gold> <share> <things>"; exit 1 with the reason if something does not fit."""
import re, sys
from pathlib import Path


def read(path):
    return dict(line.strip().split("=", 1) for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if "=" in line)


def state(line):
    m = re.search(r"olu=(\d+) yarali=(\d+) esya=(\d+) altin=(-?\d+) toplam=\d+ birlik= *(.*)", line)
    if not m: raise ValueError(f"unreadable: {line}")
    # the leader is always the first and cannot fall
    men = {int(t): int(n) for t, n in re.findall(r"(\d+):(\d+)/\d+", m[5].split(None, 1)[1] if " " in m[5].strip() else "")}
    return {"dead": int(m[1]), "wounded": int(m[2]), "gold": int(m[4]), "men": men}


def row_losses(d, row):
    stacks = [[int(d.get(f"p{row} s{i} {k}", 0)) for k in ("t", "dead", "wnd")] for i in range(int(d[f"p{row} n"]))]
    return stacks, sum(s[1] for s in stacks), sum(s[2] for s in stacks)


def check(folder, battle, party, before, after, final, withdrawn):
    folder, before, after = Path(folder), state(before), state(after)
    results = [d for d in map(read, sorted(folder.glob("* res.ini"))) if d.get("battle id") == battle]
    if len(results) != 1: raise ValueError(f"{len(results)} result files for battle {battle}")
    result, dead, wounded, uid, stayed = results[0], 0, 0, None, False
    if result.get("winner") != "0": raise ValueError("the players did not win")
    want = dict(before["men"])
    def lose(stacks):
        for troop, fell, _ in stacks: want[troop] = want.get(troop, 0) - fell
    parts = next((d for d in map(read, folder.glob("coop battle ?.ini")) if d.get("battle id") == battle), {})
    rows = [i for i in range(int(result["num parties"])) if result.get(f"p{i} id") == party]
    if not rows: raise ValueError(f"party {party} is not in battle {battle}")
    left = 0
    for i in rows:
        if parts.get(f"p{i} id") != party: raise ValueError(f"row {i} is another party in the list of the battle")
        uid = parts[f"p{i} uid"]
        if result.get(f"p{i} wd", "0") == "0":
            if stayed: raise ValueError("the party counts twice in the result")
            stayed = True
            stacks, d, w = row_losses(result, i); lose(stacks)
            line = state(final) if final else None
            if not line or (line["dead"], line["wounded"]) != (d, w): raise ValueError(f"result says {d} dead {w} wounded, the campaign: {final!r}")
        else:
            left += 1
            files = [d for d in map(read, folder.glob(f"* w{i}.ini")) if d.get("battle id") == battle]
            if len(files) != 1: raise ValueError(f"{len(files)} files for the early leave of row {i}")
            stacks, d, w = row_losses(files[0], i); lose(stacks)
            if f"olu={d} yarali={w}," not in withdrawn: raise ValueError(f"early leave with {d} dead {w} wounded, the campaign: {withdrawn!r}")
        dead, wounded = dead + d, wounded + w
    if bool(left) != bool(withdrawn): raise ValueError(f"{left} early leaves in the result, the campaign: {withdrawn!r}")
    want = {t: n for t, n in want.items() if n}
    if want != after["men"]: raise ValueError(f"expected men {want}, got {after['men']}")
    gold = share = things = 0
    if stayed:
        spoils = read(folder / f"coop pb {uid}.ini")
        if spoils.get("bid") != battle: raise ValueError(f"spoils of battle {spoils.get('bid')}, not {battle}")
        gold, share, things = int(spoils["gold"]), int(spoils["pct"]), int(spoils["lt n"])
    if after["gold"] != before["gold"] + gold: raise ValueError(f"gold {before['gold']} + {gold} is not {after['gold']}")
    return dead, wounded, gold, share, things


if __name__ == "__main__":
    try: print(*check(*sys.argv[1:]))
    except (ValueError, KeyError, OSError) as error: sys.exit(f"{type(error).__name__}: {error}")
