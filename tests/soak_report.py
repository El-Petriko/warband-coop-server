#!/usr/bin/env python3
"""soak_report.py FOLDER : reads what tests/soak.sh left in FOLDER and says whether the long session is proof.

FOLDER has events.tsv (time, what, text), samples.tsv (time, process, pid or -, RAM in KB, swap in KB) and, for every world,
world<N>/ with campaign.log, battle<slot>.log, the output of every program (*.out) and the crash files of the game.
Exit code: 0 proof, 1 fault or not enough, 3 a short trial without faults (never proof).

Pauses come from the DURAKLAMA lines of the campaign server ("the last turn of the game loop took so long"). The module of this
branch writes every pause of a second or more; shorter ones once in 5 s, but `toplam` counts them all. Older modules hide long
pauses, so soak.sh refuses them. As a second witness, TELEMETRI comes every 15 s while a player is on the map.
"""
import glob
import os
import re
import sys
import time
from collections import Counter, defaultdict

NEED_MINUTES, NEED_BATTLES = 120, 10   # less than this is a trial
PAUSE_MS = 1000
TELEMETRY = 15          # s, plus one because the log has whole seconds
WATCH_GAP = 60          # s without samples
PROCESSES = ["campaign", "battle0", "battle1", "tick", "client1", "client2"]


def rows(path):
    with open(path, errors="replace") as f:
        return [line.rstrip("\n").split("\t") for line in f if line.strip()]


def read(path):
    with open(path, errors="replace") as f:
        return f.read()


def log_lines(path, start):
    """(time, text) of every line. The log has only HH:MM:SS, so the day comes from the start of the world."""
    offset, last, result = None, 0, []
    for line in read(path).splitlines():
        m = re.match(r"(\d\d:\d\d:\d\d) - (.*)", line)
        if not m:
            continue
        t = time.mktime(time.strptime(time.strftime("%Y-%m-%d ", time.localtime(start)) + m[1], "%Y-%m-%d %H:%M:%S"))
        if offset is None:
            offset = round((start - t) / 86400) * 86400
        t += offset
        if t < last - 43200:
            offset += 86400
            t += 86400
        last = t
        result.append((t, m[2].replace("_", " ")))
    return result


class World:
    def __init__(self, folder, number, start, events, samples, trial):
        self.number, self.events, self.samples, self.trial, self.faults = number, events, samples, trial, []
        self.folder = os.path.join(folder, f"world{number}")
        self.play = next((t for t, kind, _ in events if kind == "PLAY"), None)
        self.end = next((t for t, kind, _ in events if kind in ("END", "LUCK", "FAIL")), None) or max(
            [start] + [t for t, *_ in events] + [t for t, *_ in samples])
        self.minutes = (self.end - self.play) / 60 if self.play else 0
        path = os.path.join(self.folder, "campaign.log")
        self.log = log_lines(path, start) if os.path.exists(path) else []
        if not self.log:
            self.fault("no campaign log")
        self.pauses, self.saves, self.applied, self.closed, self.cancelled, self.won, self.withdrawn = [], [], Counter(), Counter(), 0, set(), set()
        self.places, self.trail = defaultdict(list), defaultdict(list)
        self.errors = Counter()
        self.read_log()
        self.check_results()
        self.check_pauses()
        self.check_processes()
        for t, kind, text in events:
            if kind == "SAVE_FAILED":
                self.fault(f"save not confirmed at {clock(t)}")
            if kind == "BAD_RESULT":
                self.fault(text)
            if kind == "FAIL":
                self.fault(f"the script gave up at {clock(t)}: {text}")

    def fault(self, text):
        self.faults.append(f"{text} (world {self.number})" if f"world {self.number}" not in text else text)

    def read_log(self):
        self.first_player, online, telemetry = None, 0, None
        self.silences = []
        for t, s in self.log:
            if "KATILDI: " in s:
                online += 1
                self.first_player = self.first_player or t
            elif "] AYRILDI: " in s:   # not SAVASTAN AYRILDI, which is a party leaving a battle
                online -= 1
                if self.play and self.play <= t <= self.end and "savas sunucusuna gecti" not in s:
                    self.fault(f"party {re.search(r'parti=#(-?[0-9]+)', s)[1]} left the game at {clock(t)}")
            elif "TELEMETRI: " in s:
                if telemetry and t - telemetry > TELEMETRY + 2:
                    self.silences.append((telemetry, t))
                telemetry = t
            elif m := re.search(r"DURAKLAMA: sure=(\d+)ms kayit=(\d) .*toplam=(\d+)", s):
                self.pauses.append((t, int(m[1]), m[2] == "1", int(m[3])))
            elif m := re.search(r"KAYIT: dunya kaydedildi .*?sure=(\d+)ms", s):
                self.saves.append((t, int(m[1])))
            elif m := re.search(r"TEST TRUPA: parti=#(\d+) id=#(\d+) olu=(\d+) .*altin=(-?\d+) toplam=(\d+)", s):
                party, battle, dead, gold, men = map(int, m.groups())
                self.trail[party].append((battle, dead, gold, men))
                if battle:
                    self.applied[battle, party] += 1
            elif m := re.search(r"SAVAS BITTI: id=#(\d+)", s):
                self.closed[int(m[1])] += 1
                if "kazanan taraf=0 " in s:
                    self.won.add(int(m[1]))
            elif m := re.search(r"SAVASTAN AYRILDI: id=#(\d+) parti=#(\d+)", s):
                self.withdrawn.add((int(m[1]), int(m[2])))
            elif "SAVAS IPTAL" in s:
                self.cancelled += 1
            elif self.play and t >= self.play and (m := re.search(r"-> #\d+ .*parti=#(\d+) konum=\((-?\d+),(-?\d+)\)", s)):
                self.places[int(m[1])].append((int(m[2]), int(m[3])))
            if online <= 0:
                telemetry = None

    def check_results(self):
        for (battle, party), n in self.applied.items():
            if n > 1:
                self.fault(f"result of battle {battle} of world {self.number} applied {n} times to party {party}")
        for battle, n in self.closed.items():
            if n > 1:
                self.fault(f"battle {battle} of world {self.number} closed {n} times")
        for battle in sorted(self.won):   # both players fight in every battle
            for party in sorted(self.places):
                if (battle, party) not in self.applied and (battle, party) not in self.withdrawn:
                    self.fault(f"battle {battle} of world {self.number} has no result for party {party}")
        for party, trail in self.trail.items():
            for before, result, after in zip(trail, trail[1:], trail[2:]):
                battle, dead, gold, men = result
                if before[0] or after[0] or not battle:
                    continue
                gain = gold - before[2]
                if (dead and after[3] <= men - dead) or (gain > 0 and after[2] >= gold + gain):
                    self.fault(f"battle {battle} of world {self.number}: party {party} changed again after its result: "
                               f"men {before[3]}, {men}, {after[3]}; gold {before[2]}, {gold}, {after[2]}")

    def check_pauses(self):
        """Fills self.worst; pauses before the first player do not count: the world is still loading."""
        self.worst, self.short, self.seen = 0, 0, []
        wanted = [t for t, kind, _ in self.events if kind == "PAUSE_TEST"] if self.trial else []
        count = 0
        for t, ms, saving, total in self.pauses:
            hidden, count = total - count - 1, total
            if not self.first_player or t < self.first_player or t > self.end + 1:
                continue
            self.short += hidden
            if saving:
                ms = max(0, ms - max([took for s, took in self.saves if t - ms / 1000 - 2 <= s <= t], default=0))
            made = next((w for w in wanted if ms > PAUSE_MS and w <= t <= w + 12), None)
            if made:
                wanted.remove(made)
                continue
            self.seen.append((t, ms))
            self.worst = max(self.worst, ms)
            if ms > PAUSE_MS:
                self.fault(f"pause of {ms} ms outside a save at {clock(t)}")
        for w in wanted:
            self.fault(f"the pause made on purpose at {clock(w)} is not in the log, so pauses are not measured")
        for a, b in self.silences:
            known = sum(ms / 1000 + 1 for t, ms, *_ in self.pauses if a <= t <= b + 1)
            if b - a - TELEMETRY - 1 > known:
                self.fault(f"server silent for {b - a:.0f} s at {clock(a)}, with a player on the map")

    def check_processes(self):
        for path in filter(os.path.isfile, sorted(glob.glob(os.path.join(self.folder, "*")))):
            name, text = os.path.basename(path), read(path)
            if name.endswith("_crash.txt") or "Dumping call stack" in text:
                self.fault(f"crash: {name}")
            if name.endswith(".out") and (m := re.search(r"^(?:TICK )?EXIT .*", text, re.M)):
                self.fault(f"a program ended: {name}: {m[0].strip()}")
            for line in re.findall(r"^.*\bERROR\b.*$", text, re.M | re.I):
                self.errors[f"{name}: {re.sub(r'^[0-9: -]+', '', line).strip()[:140]}"] += 1
        self.memory = {}
        if not self.play:
            return
        for name in PROCESSES:
            mine = [x for x in self.samples if x[1] == name and self.play <= x[0] <= self.end + 1]
            fell = next((x for x in mine if x[2] == "-" or x[2] != mine[0][2]), None)
            if fell:
                self.fault(f"{name} fell at {clock(fell[0])}")
            times = [self.play] + [x[0] for x in mine] + [self.end]
            gap, at = max((b - a, a) for a, b in zip(times, times[1:]))
            if gap > WATCH_GAP:
                self.fault(f"{name} not watched for {gap:.0f} s from {clock(at)}")
            self.memory[name] = [(x[0], int(x[3]) / 1024, int(x[4]) / 1024) for x in mine if x[2] != "-"]


def clock(t):
    return time.strftime("%H:%M:%S", time.localtime(t))


def main(folder):
    events = [(float(t), kind, text) for t, kind, text in (r + [""] * (3 - len(r)) for r in rows(os.path.join(folder, "events.tsv")))]
    path = os.path.join(folder, "samples.tsv")
    samples = [(float(r[0]), *r[1:5]) for r in rows(path) if len(r) == 5] if os.path.exists(path) else []
    minutes, battles = map(int, next(text for _, kind, text in events if kind == "OPTIONS").split())
    trial = minutes < NEED_MINUTES or battles < NEED_BATTLES
    starts = [(t, int(text)) for t, kind, text in events if kind == "WORLD"]
    worlds = []
    for (t, number), nxt in zip(starts, [t for t, _ in starts[1:]] + [float("inf")]):
        mine = events[events.index((t, "WORLD", str(number))) + 1:]   # by order: one world can end in the second the next one starts
        mine = mine[:next((i for i, e in enumerate(mine) if e[1] == "WORLD"), None)]
        worlds.append(World(folder, number, t, mine, [s for s in samples if t <= s[0] <= nxt], trial))
    if not worlds:
        sys.exit("no world was started")
    # Bad luck gives up a world. Its faults count, its time does not: the proof is one session without interruption.
    w = worlds[-1]
    faults = [f for x in worlds for f in x.faults]
    if w.minutes < minutes:
        faults.append(f"only {int(w.minutes)} min without interruption, {minutes} needed")
    if len(w.closed) < battles:
        faults.append(f"only {len(w.closed)} battles, {battles} needed")
    if not w.saves:
        faults.append("no save")
    if len(w.places) < 2:
        faults.append(f"{len(w.places)} parties on the map, 2 needed")
    faults += [f"party {p} never moved" for p, seen in w.places.items() if len(set(seen)) < 2]

    print(f"Session: {int(w.minutes)} min in world {w.number}, {len(w.closed)} battles, {w.cancelled} cancelled, {len(w.saves)} saves")
    if any("TEST QUIET ROADS" in s for _, s in w.log):
        print("Quiet roads: nobody could attack the players on the map, so such attacks are not tested here")
    for x in worlds[:-1]:
        why = next((text for _, kind, text in x.events if kind == "LUCK"), "?")
        print(f"World {x.number} given up after {int(x.minutes)} min, {len(x.closed)} battles: {why}")
    spoils = defaultdict(Counter)
    for _, kind, text in w.events:
        if kind == "BATTLE":
            _, party, *numbers = map(int, text.split())
            spoils[party].update(dict(zip(("dead", "wounded", "gold", "share", "offered", "took"), numbers)))
        if kind == "GOLD_LOWER":
            print(f"Less gold than won, wages perhaps: {text}")
    for party, n in sorted(spoils.items()):
        print(f"  party {party}: {n['dead']} dead, {n['wounded']} wounded, {n['gold']} denars, {n['took']} of {n['offered']} things taken")
    print(f"Pauses logged with a player in: {len(w.seen)}, longest part outside a save {w.worst} ms; "
          f"{w.short} shorter than {PAUSE_MS} ms only counted")
    if w.saves:
        times = [w.play or w.saves[0][0]] + [t for t, _ in w.saves] + [w.end]
        print(f"Saves: longest {max(ms for _, ms in w.saves)} ms, at most {max(b - a for a, b in zip(times, times[1:])) / 60:.1f} min apart")
    print("Memory, MB     first highest    last  per hour   swap   every 15 min")
    for name, seen in w.memory.items():
        if seen:
            hours = max(seen[-1][0] - seen[0][0], 1) / 3600
            step = [f"{next(r for t, r, _ in seen if t >= at):.0f}" for at in range(int(seen[0][0]), int(seen[-1][0]) + 1, 900)]
            print(f"  {name:9} {seen[0][1]:8.0f} {max(r for _, r, _ in seen):7.0f} {seen[-1][1]:7.0f} {(seen[-1][1] - seen[0][1]) / hours:+9.0f} "
                  f"{max(s for *_, s in seen):6.0f}   {' '.join(step)}")
    errors = sum((x.errors for x in worlds), Counter())
    print(f"Error lines in the logs: {sum(errors.values())}")
    for line, n in errors.most_common(10):
        print(f"  {n} x {line}")
    for f in faults:
        print(f"FAULT: {f}")
    if faults:
        print("RESULT: FAIL")
        return 1
    print("RESULT: TRIAL ONLY, no faults, but too short to prove anything" if trial else "RESULT: PASS")
    return 3 if trial else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
