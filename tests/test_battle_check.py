#!/usr/bin/env python3
"""battle_check.py on made up files: what fits passes, every single wrong number is noticed."""
import tempfile, unittest
from pathlib import Path
from battle_check import check

UID = {"240": "11", "241": "2000000002"}


def line(party, bid, dead, wounded, things, gold, men):
    return f"[COOP] TEST TRUPA: parti=#{party} id=#{bid} olu={dead} yarali={wounded} esya={things} altin={gold} toplam=9 birlik= 900:1/0 {men}"


class BattleCheck(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.dir = Path(tmp.name)
        # row 0 = first player, row 1 = looters, row 2 = second player until he crashed, row 3 = the same after he rode back
        res = {"battle id": 5, "winner": 0, "num parties": 4, "p1 id": 655, "p1 n": 1}
        parts = {"battle id": 5}
        for row, party, dead, wnd, wd in ((0, "240", 1, 2, 0), (2, "241", 9, 9, 2), (3, "241", 3, 0, 0)):
            res |= {f"p{row} id": party, f"p{row} n": 1, f"p{row} wd": wd, f"p{row} s0 t": 7, f"p{row} s0 dead": dead, f"p{row} s0 wnd": wnd}
            parts |= {f"p{row} id": party, f"p{row} uid": UID[party]}
        self.write("coop battle 0.ini", parts)
        self.write("coop battle 0 g3 res.ini", res)
        self.write("coop battle 0 g3 w2.ini", {"battle id": 5, "p2 id": 241, "p2 n": 1, "p2 s0 t": 7, "p2 s0 dead": 2, "p2 s0 wnd": 1})
        self.write("coop pb 11.ini", {"bid": 5, "gold": 60, "pct": 70, "lt n": 4})
        self.write("coop pb 2000000002.ini", {"bid": 5, "gold": 20, "pct": 30, "lt n": 2})
        self.out = "[COOP] SAVASTAN AYRILDI: id=#5 parti=#241 olu=2 yarali=1, parti haritada serbest"

    def write(self, name, values): (self.dir / name).write_text("".join(f"{k}={v}\n" for k, v in values.items()))
    def one(self, gold=160, men="7:9/2", dead=1): return check(self.dir, "5", "240", line(240, 0, 0, 0, 3, 100, "7:10/0"), line(240, 0, 0, 0, 3, gold, men), line(240, 5, dead, 2, 3, gold, men), "")
    def two(self, men="7:5/0", out=None, gold=70, final=3):
        return check(self.dir, "5", "241", line(241, 0, 0, 0, 3, 50, "7:10/0"), line(241, 0, 0, 0, 3, gold, men), line(241, 5, final, 0, 3, gold, men), self.out if out is None else out)

    def test_what_fits(self):
        self.assertEqual((1, 2, 60, 70, 4), self.one())
        self.assertEqual((5, 1, 20, 30, 2), self.two())

    def test_every_wrong_number(self):
        for wrong in (lambda: self.one(gold=220), lambda: self.one(gold=120), lambda: self.one(men="7:8/2"), lambda: self.one(dead=2), lambda: self.two(men="7:3/0"),
                      lambda: self.two(men="7:7/0"), lambda: self.two(out=""), lambda: self.two(out=self.out.replace("olu=2", "olu=4")), lambda: self.two(final=5)):
            with self.assertRaises(ValueError): wrong()

    def test_left_and_never_came_back(self):
        text = (self.dir / "coop battle 0 g3 res.ini").read_text().replace("num parties=4", "num parties=3")
        (self.dir / "coop battle 0 g3 res.ini").write_text(text)
        done = check(self.dir, "5", "241", line(241, 0, 0, 0, 3, 50, "7:10/0"), line(241, 0, 0, 0, 3, 50, "7:8/1"), "", self.out)
        self.assertEqual((2, 1, 0, 0, 0), done)
        with self.assertRaises(ValueError): check(self.dir, "5", "241", line(241, 0, 0, 0, 3, 50, "7:10/0"), line(241, 0, 0, 0, 3, 70, "7:8/1"), "", self.out)

    def test_spoils_of_an_older_battle(self):
        self.write("coop pb 11.ini", {"bid": 4, "gold": 60, "pct": 70, "lt n": 4})
        with self.assertRaises(ValueError): self.one()


if __name__ == "__main__":
    unittest.main()
