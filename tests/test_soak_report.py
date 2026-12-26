#!/usr/bin/env python3
"""Checks soak_report.py on short logs: a good session, then one session for every fault it must catch. No game needed."""
import os
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
T0 = int(time.mktime((2026, 12, 26, 22, 30, 0, 0, 0, -1)))  # the good session passes midnight
PIDS = {"campaign": 11, "battle0": 12, "battle1": 13, "tick": 14, "client1": 21, "client2": 22}


def real(text):
    """The game writes every underscore of a message as a space."""
    return text.replace("_", " ")


class Session:
    """A session as soak.sh leaves it. Log lines have the form of the real ones; times are seconds after the server start."""

    def __init__(self, minutes=125, battles=12):
        self.minutes, self.log, self.events, self.extra = minutes, [], [], {}
        self.end = 60 + minutes * 60
        self.events += [(0, "OPTIONS", "120 10"), (0, "WORLD", "1"), (60, "PLAY", ""), (self.end, "END", "")]
        self.samples = [(t, n, p, 1000000 + t if n == "client1" else 200000, 0) for t in range(60, self.end, 10) for n, p in PIDS.items()]
        self.say(1, "HAZIR: dunya calisiyor (kampanya saati=0h, acilistan 2sn sonra)")
        self.say(2, "DURAKLAMA: sure=1672ms kayit=0 kampanya_saati=6 toplam=2")  # the world loads: nobody is in yet
        self.say(10, "KATILDI: player_no=2, wse2=1158, ping=0ms, yeni=1")
        self.say(40, "KATILDI: player_no=3, wse2=1158, ping=0ms, yeni=1")
        for t in range(15, self.end, 15):
            self.say(t, f"TELEMETRI: calisma={t}sn, kampanya saati=6h, aktif oyuncu=2, iptal karsilasma=0, ai savas turu=0")
            for i in (2, 3):
                self.say(t, f"  -> #{i} P{i} [ip=127.0.0.1]: ping=1ms, durum=2, parti=#{238 + i} konum=({t // 60 % 5},{i}), sure=1sn")
                self.party(t, 238 + i)
        for t in range(300, self.end, 300):
            self.save(t + 7)
        self.battles = [100 + i * (self.end - 400) // max(battles, 1) // 15 * 15 for i in range(battles)]
        for i, t in enumerate(self.battles, 1):
            self.battle(t, i)

    def say(self, t, text):
        self.log.append((t, "[COOP] " + text))

    def party(self, t, party, battle=0, dead=0, gold=500, men=20):
        self.say(t, f"TEST TRUPA: parti=#{party} id=#{battle} olu={dead} yarali=0 esya=3 altin={gold} toplam={men} birlik= 1072:1/0 36:{men - 1}/0")

    def save(self, t, ms=140):
        self.say(t, "IZ-KAYIT giris no=1 kaynak=1 (1 otomatik, 2 oturum) tick=0 ipc=0")
        self.say(t, f"KAYIT: dunya kaydedildi (kampanya saati=17h, sure={ms}ms, boyut=-1 bayt) parti=453->453 bekleme=0ms")

    def battle(self, t, n):
        self.say(t, f"SAVAS_BASLADI: id=#{n} slot=1 port=7243 oyuncu=P2 vs Looters (toplam parti=2)")
        self.say(t + 5, f"SAVAS_HAZIR: id=#{n} slot=1 hazirlik=4886ms zaman_asimi=0 -> oyuncu baglaniyor")
        for i in (2, 3):
            self.say(t + 5, f"AYRILDI: player_no={i}, parti=#{238 + i}, oturum suresi=105sn (savas sunucusuna gecti)")
            self.party(t + 70, 238 + i, n)
            self.events.append((t + 80, "BATTLE", f"{n} {238 + i} 1 2 60 50 4 3"))
        self.say(t + 70, f"SAVAS_BITTI: id=#{n} slot=1 kazanan taraf=0 yenilen dusman=15")
        for i in (2, 3):
            self.say(t + 74, f"KATILDI: player_no={i}, wse2=1158, ping=0ms, yeni=0")

    def drop(self, text, start=0, end=10 ** 9):
        self.log = [(t, s) for t, s in self.log if not (text in s and start <= t < end)]

    def write(self, folder):
        world = os.path.join(folder, "world1")
        os.makedirs(world)
        with open(os.path.join(folder, "events.tsv"), "w") as f:
            f.writelines(f"{T0 + t}\t{k}\t{v}\n" for t, k, v in sorted(self.events, key=lambda e: e[0]))
        with open(os.path.join(folder, "samples.tsv"), "w") as f:
            f.writelines(f"{T0 + t}\t{n}\t{p}\t{r}\t{s}\n" for t, n, p, r, s in self.samples)
        with open(os.path.join(world, "campaign.log"), "w") as f:
            f.writelines(f"{time.strftime('%H:%M:%S', time.localtime(T0 + t))} - {real(s)}\r\n" for t, s in sorted(self.log, key=lambda e: e[0]))
        for name, text in self.extra.items():
            with open(os.path.join(world, name), "w") as f:
                f.write(text)


class SoakReportTest(unittest.TestCase):
    def report(self, session):
        with tempfile.TemporaryDirectory() as folder:
            session.write(folder)
            r = subprocess.run([sys.executable, os.path.join(HERE, "soak_report.py"), folder], capture_output=True, text=True)
        self.assertEqual("", r.stderr)
        return r.returncode, r.stdout

    def fails(self, session, reason):
        code, out = self.report(session)
        self.assertEqual(1, code, out)
        self.assertIn("RESULT: FAIL", out)
        reasons = [line for line in out.splitlines() if line.startswith("FAULT: ")]
        self.assertEqual(1, len(reasons), out)
        self.assertIn(reason, reasons[0])

    def test_good_session_passes_and_shows_its_numbers(self):
        code, out = self.report(Session())
        self.assertEqual(0, code, out)
        self.assertIn("RESULT: PASS", out)
        self.assertIn("125 min", out)
        self.assertIn("12 battles", out)
        self.assertIn("party 241: 12 dead, 24 wounded, 720 denars, 36 of 48 things taken", out)
        self.assertRegex(out, r"client1 +977 +984 +984")  # MB: first, highest, last

    # --- processes
    def test_process_gone_from_the_samples(self):
        s = Session()
        s.samples = [(t, n, "-" if n == "battle1" and t > 3000 else p, r, w) for t, n, p, r, w in s.samples]
        self.fails(s, "battle1 fell")

    def test_process_replaced_by_another(self):
        s = Session()
        s.samples = [(t, n, 99 if n == "client2" and t > 3000 else p, r, w) for t, n, p, r, w in s.samples]
        self.fails(s, "client2 fell")

    def test_crash_file(self):
        s = Session()
        s.extra["coop_campaign_server_26.12.2026_08.38.36_crash.txt"] = "08:38:36 - Dumping call stack...\n"
        self.fails(s, "crash")

    def test_program_ended_in_its_output(self):
        s = Session()
        s.extra["battle0.out"] = "fsync: up and running.\nEXIT 5\n"
        self.fails(s, "battle0.out: EXIT 5")

    def test_samples_that_stop_early(self):
        s = Session()
        s.samples = [x for x in s.samples if x[0] < 3000 or x[1] != "tick"]
        self.fails(s, "tick not watched")

    # --- results
    def test_result_applied_to_the_party_twice(self):
        s = Session()
        s.party(s.battles[2] + 71, 240, 3)
        self.fails(s, "battle 3 of world 1 applied 2 times to party 240")

    def test_battle_closed_twice(self):
        s = Session()
        s.say(s.battles[2] + 72, "SAVAS_BITTI: id=#3 slot=1 kazanan taraf=0 yenilen dusman=15")
        self.fails(s, "battle 3 of world 1 closed 2 times")

    def test_losses_taken_again_without_a_second_line(self):
        s = Session()
        t = s.battles[2]
        s.drop("parti=#240 id=#0 ", t - 16)
        s.drop("parti=#240 id=#3 ")
        s.party(t, 240, 0, gold=500, men=20)
        s.party(t + 70, 240, 3, dead=2, gold=600, men=18)
        s.party(t + 80, 240, 0, gold=600, men=16)
        self.fails(s, "battle 3 of world 1: party 240 changed again")

    def test_battle_that_counted_for_one_player_only(self):
        s = Session()
        s.drop("parti=#241 id=#3 ")
        self.fails(s, "battle 3 of world 1 has no result for party 241")

    def test_player_who_left_early_has_his_own_line(self):
        s = Session()
        s.drop("parti=#241 id=#3 ")
        s.say(s.battles[2] + 40, "SAVASTAN_AYRILDI: id=#3 parti=#241 olu=1 yarali=0, parti haritada serbest")
        self.assertEqual(0, self.report(s)[0])

    def test_result_that_does_not_fit_the_battle_server(self):
        s = Session()
        s.events.append((3000, "BAD_RESULT", "battle 3, client 2: expected men {7: 9}, got {7: 8}"))
        self.fails(s, "battle 3, client 2: expected men")

    def test_lower_gold_is_told_but_may_be_wages(self):
        s = Session()
        s.events.append((3000, "GOLD_LOWER", "battle 3, client 2: gold 100 + 60 is not 120"))
        code, out = self.report(s)
        self.assertEqual(0, code, out)
        self.assertIn("gold 100 + 60 is not 120", out)

    # --- pauses
    def test_pause_over_a_second(self):
        s = Session()
        s.say(3000, "DURAKLAMA: sure=1001ms kayit=0 kampanya_saati=50 toplam=3")
        self.fails(s, "pause of 1001 ms")

    def test_shorter_pause_and_long_save_are_allowed(self):
        s = Session()
        s.say(3000, "DURAKLAMA: sure=1000ms kayit=0 kampanya_saati=50 toplam=3")
        s.save(3500, 2400)
        s.say(3500, "DURAKLAMA: sure=2405ms kayit=1 kampanya_saati=50 toplam=4")
        self.assertEqual(0, self.report(s)[0])

    def test_pause_much_longer_than_its_save(self):
        s = Session()
        s.save(3500, 140)
        s.say(3500, "DURAKLAMA: sure=2405ms kayit=1 kampanya_saati=50 toplam=3")
        self.fails(s, "pause of 2265 ms")

    def test_pauses_only_counted_by_the_server_were_short(self):
        s = Session()
        s.say(3000, "DURAKLAMA: sure=200ms kayit=0 kampanya_saati=50 toplam=3")
        s.say(4000, "DURAKLAMA: sure=200ms kayit=0 kampanya_saati=60 toplam=5")
        code, out = self.report(s)
        self.assertEqual(0, code, out)
        self.assertIn("1 shorter than 1000 ms only counted", out)

    def test_pause_longer_than_a_minute(self):
        s = Session()
        s.log = [x for x in s.log if not 3010 < x[0] < 3100]
        s.say(3100, "DURAKLAMA: sure=88000ms kayit=0 kampanya_saati=50 toplam=3")
        self.fails(s, "pause of 88000 ms")

    def test_silence_without_a_pause_line(self):
        s = Session()
        s.log = [x for x in s.log if not 3010 < x[0] < 3080]
        self.fails(s, "silent")

    # --- the session itself
    def test_too_few_battles(self):
        self.fails(Session(battles=9), "9 battles")

    def test_player_lost(self):
        s = Session()
        s.say(3000, "AYRILDI: player_no=3, parti=#241, oturum suresi=122sn ")
        self.fails(s, "party 241 left")

    def test_party_that_never_moved(self):
        s = Session()
        s.log = [(t, x.replace(f"konum=({t // 60 % 5},3)", "konum=(1,3)")) for t, x in s.log]
        self.fails(s, "party 241 never moved")

    def test_unconfirmed_save(self):
        s = Session()
        s.events.append((3000, "SAVE_FAILED", ""))
        self.fails(s, "save not confirmed")

    def test_script_gave_up(self):
        s = Session()
        s.events.append((s.end, "FAIL", "no 'March' after click"))
        self.fails(s, "no 'March'")

    def test_short_session_is_never_proof(self):
        s = Session(minutes=10, battles=2)
        s.events[0] = (0, "OPTIONS", "8 2")
        s.events.append((70, "PAUSE_TEST", ""))
        s.events.append((73, "PAUSE_TEST", ""))
        s.say(72, "DURAKLAMA: sure=1510ms kayit=0 kampanya_saati=7 toplam=3")
        s.say(75, "DURAKLAMA: sure=1510ms kayit=0 kampanya_saati=7 toplam=4")
        code, out = self.report(s)
        self.assertEqual(3, code, out)
        self.assertIn("RESULT: TRIAL ONLY", out)
        self.assertNotIn("PASS", out)

    def test_both_pauses_made_on_purpose_must_be_seen(self):
        s = Session(minutes=10, battles=2)
        s.events[0] = (0, "OPTIONS", "8 2")
        s.events += [(70, "PAUSE_TEST", ""), (73, "PAUSE_TEST", "")]
        s.say(72, "DURAKLAMA: sure=1510ms kayit=0 kampanya_saati=7 toplam=3")
        self.fails(s, "made on purpose")

    def test_bad_luck_starts_the_clock_again_but_hides_no_fault(self):
        s = Session()
        # world 1 is given up at 3060, the second in which world 2 starts; what follows belongs to world 2, which is not long enough
        s.events += [(3060, "LUCK", "AMBUSHED"), (3060, "WORLD", "2"), (3100, "PLAY", "")]
        with tempfile.TemporaryDirectory() as folder:
            log = s.log
            s.log = [x for x in log if x[0] < 3000]
            s.say(2000, "DURAKLAMA: sure=5000ms kayit=0 kampanya_saati=50 toplam=3")
            s.samples = [x if x[0] < 3000 else (x[0], x[1], x[2] + 100, *x[3:]) for x in s.samples if not 3000 <= x[0] < 3100]
            s.write(folder)
            s.log = [x for x in log if x[0] >= 3060]
            os.makedirs(os.path.join(folder, "world2"))
            with open(os.path.join(folder, "world2", "campaign.log"), "w") as f:
                f.writelines(f"{time.strftime('%H:%M:%S', time.localtime(T0 + t))} - {real(x)}\n" for t, x in sorted(s.log, key=lambda e: e[0]))
            r = subprocess.run([sys.executable, os.path.join(HERE, "soak_report.py"), folder], capture_output=True, text=True)
        self.assertEqual(1, r.returncode, r.stdout + r.stderr)
        self.assertIn("pause of 5000 ms", r.stdout)
        self.assertIn("74 min", r.stdout)


if __name__ == "__main__":
    unittest.main()
