#!/usr/bin/env python3
"""Runs soak.sh for a minute against stand-ins for the servers and the clients: no game, no network, no Steam.

It proves the order of the steps, the reading of the server log, the watching of processes and the verdicts. It does not
prove that the screen texts and the places to click are right: the stand-in client answers every question about them with yes.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MARK = "Z:\\game\\"
EXES = {"campaign": "mb_warband_wse2_dedicated_campaign_x64_coop.exe", "battle": "mb_warband_wse2_dedicated_x64_coop.exe",
        "tick": "tick.exe", "client1": "mb_warband_wse2_x64_coop5.exe", "client2": "mb_warband_wse2_x64_coop5_c2.exe"}

BOX = r'''P=$SOAK_FAKE
coop_pids() { local b p; while read -r b p; do [ "$b" = "$1" ] && kill -0 "$p" 2>/dev/null && echo "$p"; done <"$P/pids"; return 0; }
coop_stop() { local l; l=$(coop_pids $1); [ -z "$l" ] || kill -KILL $l; for i in 1 2 3 4 5; do [ -z "$(coop_pids $1)" ] && return; sleep 1; done; }
program() { local box=$1 exe=$2; shift 2; (exec -a "Z:\\game\\$exe" "$@") </dev/null >/dev/null 2>&1 & echo "$box $!" >>"$P/pids"; }
'''
SERVER = r'''#!/bin/bash
. "$(dirname "$0")/box.sh"
L=$P/game/Logs/coop_campaign_server.log
case $1 in
  start) rm -f "$L"; : >"$P/commands"; program server @campaign@ python3 "$P/campaign.py"
    for i in $(seq 100); do grep -q HAZIR "$L" 2>/dev/null && break; sleep 1; done; program server @tick@ tail -f /dev/null;;
  battles) for n in 0 1; do program server @battle@ tail -f /dev/null battle_config_$n.ini; done;;
  save) n=$(grep -c 'dunya kaydedildi' "$L"); echo "0 save" >>"$P/commands"
    for i in $(seq 100); do [ $(grep -c 'dunya kaydedildi' "$L") -gt $n ] && exit 0; sleep 1; done; exit 1;;
  stop) coop_stop server;;
esac
'''
CLIENT = r'''#!/bin/bash
. "$(dirname "$0")/box.sh"
N=$COOP_CLIENT
case $1 in
  start) rm -f "$P/banner$N"; program client$N $([ $N = 1 ] && echo @client1@ || echo @client2@) tail -f /dev/null; echo "$N enter" >>"$P/commands";;
  stop) coop_stop client$N;;
  text) echo "stand-in";;
  shot) : >"$2";;
  where) case $2 in '^.?(Leave|'*) [ ! -e "$P/village$N" ] || echo "334 677 Leave...";; awarded*) [ -e "$P/banner$N" ] || echo "1 1 awarded";;
    '^(back-'*) echo "77 77 backpack";;
    *) tr '|' '\n' <<<"$2" | tr -dc 'A-Za-z0-9\n' | sed 's/^/10 10 /';; esac;;
  click) # each client walks into a village once; there a click does nothing, except on "Leave..."
    if [ -e "$P/village$N" ]; then [ "$2 $3" = "334 677" ] && rm "$P/village$N"; exit 0; fi
    [ "$2 $3" = "60 120" ] && [ ! -e "$P/visited$N" ] && touch "$P/village$N" "$P/visited$N"
    [ "$3" = 280 ] && touch "$P/banner$N"; echo "$N click $2 $3" >>"$P/commands";;
  type) echo "$N name $2" >>"$P/commands";;
esac
exit 0
'''
CAMPAIGN = r'''
import os, sys, time
P = os.environ["SOAK_FAKE"]; fault = os.environ.get("SOAK_FAKE_FAULT", ""); once = os.path.join(P, "lost-once")
log = open(P + "/game/Logs/coop_campaign_server.log", "w", buffering=1)
def say(s): log.write(time.strftime("%H:%M:%S - [COOP] ") + s + "\n")
say("TEST IDENTITY IS ON"); say("TEST QUIET ROADS"); say("HAZIR: dunya calisiyor")
who = {1: "Ana", 2: "CoopTest2"}; on = {}; men = {1: 1, 2: 1}; x = {1: 0, 2: 0}; gold = {1: 500, 2: 500}; things = {1: 3, 2: 3}
IPC = P + "/game/WSE/CoopCampaign"; battles = 0; busy = None; stalls = 0; loot = set()
commands = open(P + "/commands"); report = last = time.time()
def party(n, battle=0, dead=0):
    say(f"TEST TRUPA: parti=#{239 + n} id=#{battle} olu={dead} yarali=0 esya={things[n]} altin={gold[n]} toplam={men[n]} birlik= 900:1/0 {30 + n}:{men[n] - 1}/0")
def ini(name, d):
    with open(f"{IPC}/{name}", "w") as f: f.writelines(f"{k}={v}\n" for k, v in d.items())
while True:
    time.sleep(0.01); now = time.time()
    if now - last > 0.5:
        stalls += 1; say(f"DURAKLAMA: sure={int((now - last) * 1000)}ms kayit=0 kampanya saati=6 toplam={stalls}")
    last = now
    if busy and now > busy[0]:
        _, b = busy; busy = None; lost = fault == "lost" and not os.path.exists(once)
        if lost: open(once, "w").close()
        res = {"battle id": b, "winner": int(lost), "num parties": 2}
        for n in who:
            res.update({f"p{n - 1} id": 239 + n, f"p{n - 1} n": 1, f"p{n - 1} s0 t": 30 + n, f"p{n - 1} s0 dead": 1, f"p{n - 1} s0 wnd": 0})
            ini(f"coop pb {n}.ini", {"bid": b, "gold": 60, "pct": 50, "lt n": 2})
        ini("coop battle 1.ini", {"battle id": b, **{f"p{n - 1} {k}": v for n in who for k, v in (("id", 239 + n), ("uid", n))}})
        ini("coop battle 1 g1 res.ini", res); time.sleep(0.2); last = time.time()
        for n in who:
            for _ in range(2 if fault == "twice" and b == 2 and n == 2 else 1): men[n] -= 1; gold[n] += 60; party(n, b, 1)
        loot = set(who)
        say(f"SAVAS BITTI: id=#{b} slot=1 kazanan taraf={int(lost)} yenilen dusman=15")
        for n in who: say(f"KATILDI: player no={n}, wse2=1158, ping=0ms, yeni=0"); say("HELLO OK: player no=2"); on[n] = 1
    if now - report > 0.3 and on:
        report = now; say("TELEMETRI: calisma=1sn")
        for n in on:
            say(f"  -> #{n} {who[n]} [ip=127.0.0.1]: ping=1ms, durum=2, parti=#{239 + n} konum=({x[n]},5), sure=1sn"); party(n)
    for line in commands:
        n, what, *rest = line.split(); n = int(n)
        if what == "save": say("KAYIT: dunya kaydedildi (kampanya saati=1h, sure=90ms, boyut=-1 bayt)")
        if what == "enter": on[n] = 1; say(f"KATILDI: player no={n}, wse2=1158, ping=0ms, yeni=1"); say("HELLO OK: player no=2")
        if what == "name": say(f"KARAKTER: player no={n} ({who[n]}) ad={rest[0]} gecerli=1")
        if what == "click" and n in on:
            if rest == ["341", "472"]: men[n] += 10
            if rest == ["77", "77"] and n in loot: loot.discard(n); things[n] += 1
            if rest[0] in ("60", "960"): x[n] += 1 if rest[0] == "60" else -1
            if rest == ["341", "678"]:
                battles += 1; busy = (now + 2, battles); on.clear()
                say(f"SAVAS BASLADI: id=#{battles} slot=1 port=7243 oyuncu={who[n]} vs Looters (toplam parti=3)"); say(f"SAVAS HAZIR: id=#{battles} slot=1")
                with open(IPC + "/coop_metrics_worker_1_1.log", "a") as f:
                    for n in who: f.write(f"[COOP-LINK] stage=132 conn={n} slot=1 bid={battles} gen=1\n") if n == 1 or fault != "alone" else None
                for n in who: say(f"AYRILDI: player no={n}, parti=#{239 + n}, oturum suresi=1sn (savas sunucusuna gecti)")
'''


class SoakTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="soak-test-")
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.addCleanup(self.stop_all)
        for d in ("repo/tests", "repo/tools", "bin", "fake/game/Logs", "fake/game/WSE/CoopCampaign", "fake/logs", "fake/client-profiles",
                  "repo/mod/module_system", "fake/build/module_system"):
            os.makedirs(os.path.join(self.root, d))
        for name in ("soak.sh", "soak_report.py", "battle_check.py", "battle_catch.py"):
            shutil.copy(os.path.join(HERE, name), os.path.join(self.root, "repo/tests"))
        shutil.copy(os.path.join(HERE, "../tools/spoils.sh"), os.path.join(self.root, "repo/tools"))
        for name, text in (("tools/box.sh", BOX), ("tools/server-test.sh", SERVER), ("tools/client-test.sh", CLIENT)):
            for key, exe in EXES.items():
                text = text.replace(f"@{key}@", exe)
            self.put("repo/" + name, text)
        self.put("fake/campaign.py", CAMPAIGN)
        self.put("fake/client-profiles/1.dat", "Ana\n")
        self.put("fake/pids", "")
        for folder in ("repo/mod", "fake/build"):
            self.put(folder + "/module_system/module_x.py", "same")
        # Waiting is 20 times shorter, except the pause made on purpose.
        self.put("bin/sleep", '#!/bin/bash\n[ "$1" = 1.5 ] && exec /usr/bin/sleep 1.5\nexec /usr/bin/sleep $(awk "BEGIN{print $1/20}")\n')

    def put(self, name, text):
        path = os.path.join(self.root, name)
        with open(path, "w") as f:
            f.write(text)
        os.chmod(path, 0o755)

    def pids(self):
        with open(os.path.join(self.root, "fake/pids")) as f:
            return [line.split() for line in f]

    def stop_all(self):
        for _, pid in self.pids():
            try:
                with open(f"/proc/{pid}/cmdline", "rb") as f:
                    if f.read().startswith(MARK.encode()):
                        os.kill(int(pid), 9)
            except (FileNotFoundError, ProcessLookupError):
                pass

    def start(self, fault="", minutes=1):
        env = dict(os.environ, SOAK_FAKE=os.path.join(self.root, "fake"), SOAK_FAKE_FAULT=fault, PATH=self.root + "/bin:" + os.environ["PATH"])
        return subprocess.Popen(["bash", os.path.join(self.root, "repo/tests/soak.sh"), "--minutes", str(minutes), "--battles", "2"],
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def finish(self, run):
        out = run.communicate(timeout=250)[0]
        self.assertEqual([], [p for _, p in self.pids() if os.path.exists(f"/proc/{p}")], out)
        return run.returncode, out

    def test_lost_battle_starts_a_new_world_and_the_trial_ends_there(self):
        code, out = self.finish(self.start("lost"))
        self.assertEqual(3, code, out)
        self.assertIn("RESULT: TRIAL ONLY", out)
        self.assertRegex(out, r"party 241: (\d+) dead, 0 wounded, \d+ denars, \1 of \d+ things taken")
        self.assertRegex(out, r"World 1 given up after 0 min, 1 battles: LOST battle 1")

    def test_fallen_battle_server_and_doubled_result_are_faults(self):
        run = self.start("twice")
        folder = os.path.join(self.root, "fake")
        for _ in range(1200):   # the doubled result was seen: now a server falls
            if subprocess.run(f"grep -qs BAD_RESULT {folder}/logs/soak-*/events.tsv", shell=True).returncode == 0:
                break
            time.sleep(0.1)
        subprocess.run(["bash", "-c", f"SOAK_FAKE={folder}; . {self.root}/repo/tools/box.sh; kill -KILL $(coop_pids server | tail -1)"], check=True)
        code, out = self.finish(run)
        self.assertEqual(1, code, out)
        self.assertRegex(out, r"FAULT: battle1 fell")
        self.assertRegex(out, r"FAULT: result of battle 2 of world 1 applied 2 times to party 241")
        self.assertRegex(out, r"FAULT: battle 2, client 2: .*expected men")
        self.assertNotIn("client 1:", out)

    def test_battle_with_one_player_only_stops_the_session(self):
        code, out = self.finish(self.start("alone"))
        self.assertEqual(1, code, out)
        self.assertIn("1 of 2 players are in battle 1", out)

    def test_refuses_an_old_module(self):
        self.put("fake/build/module_system/module_x.py", "older")
        code, out = self.finish(self.start())
        self.assertEqual(1, code)
        self.assertIn("not built from this branch", out)

    def test_refuses_nonsense(self):
        self.assertEqual(2, self.finish(self.start(minutes="1; ls"))[0])


if __name__ == "__main__":
    if len(sys.argv) > 1:
        unittest.main()
    # Every test has its own folder and programs and mostly waits, so they run at the same time, one process each.
    names = unittest.TestLoader().getTestCaseNames(SoakTest)
    runs = [subprocess.Popen([sys.executable, __file__, "SoakTest." + n], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for n in names]
    outs = [r.communicate()[0] for r in runs]
    print(*[o for r, o in zip(runs, outs) if r.returncode], f"Ran {len(runs)} tests", sep="\n")
    sys.exit("FAILED" if not runs or any(r.returncode for r in runs) else 0)
