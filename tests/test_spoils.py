#!/usr/bin/env python3
"""tools/spoils.sh with a fake client: the way out is found for every combination of loot and prisoners seen in the menu."""
import pathlib, subprocess, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
FAKE = r'''#!/bin/bash
# lines of the menu stand 43-45 apart, from 513; the map appears only after a click on the last one
case $1 in
  where) if [ -e map ]; then [[ March =~ $2 ]] && echo "100 750 March"; exit 0; fi
    [[ contribution =~ $2 ]] && echo "300 115 contribution:"
    i=0; for y in $LINES_Y; do [ $((++i)) -gt 1 ] && [[ Claim =~ $2 ]] && echo "151 $y Claim"; done; exit 0;;
  click) echo "$3" >>clicks; d=$(($3-OUT_Y)); [ ${d#-} -le 15 ] && touch map; exit 0;;
esac
'''


class SpoilsTests(unittest.TestCase):
    def leave(self, lines, out, first=""):
        with tempfile.TemporaryDirectory() as folder:
            fake = pathlib.Path(folder, "tools/client-test.sh")
            fake.parent.mkdir()
            fake.write_text(FAKE)
            fake.chmod(0o755)
            code = subprocess.run(["bash", "-c", f". {ROOT}/tools/spoils.sh; leave 1 {first}"], cwd=folder, timeout=60,
                                  env={"PATH": "/usr/bin", "LINES_Y": lines, "OUT_Y": str(out)}).returncode
            return code, pathlib.Path(folder, "clicks").read_text().split()

    def test_nothing_to_claim(self):
        self.assertEqual(self.leave("", 513), (0, ["513"]))

    def test_loot_or_prisoners(self):
        self.assertEqual(self.leave("512 553", 598), (0, ["598"]))

    def test_loot_and_prisoners(self):
        self.assertEqual(self.leave("512 553 594", 639), (0, ["639"]))

    def test_wrong_first_place_is_corrected(self):
        self.assertEqual(self.leave("", 513, 643), (0, ["643", "513"]))

    def test_wages_are_taken_out_of_the_gold(self):
        line = "12:09:45 - [COOP] TEST TRUPA: parti=#{} id=#0 olu=0 yarali=0 esya=2 altin={} toplam=10 birlik= 1072:1/0 35:9/0"
        pay = "12:09:58 - [COOP] MAAS: parti=#{} altin degisimi={}"
        with tempfile.TemporaryDirectory() as folder:   # the numbers of the run of 2026-12-26 that stopped at the wages
            log = pathlib.Path(folder, "log")
            log.write_text("\n".join([line.format(240, 336), line.format(241, 305), pay.format(240, -9), pay.format(241, -40),
                                      line.format(240, 327), line.format(241, 265)]) + "\n")
            run = lambda command: subprocess.check_output(["bash", "-c", f". {ROOT}/tools/spoils.sh; {command}"], text=True).splitlines()
            self.assertEqual([x for x in run(f"unpaid {log}") if "TRUPA" in x], [line.format(240, 336), line.format(241, 305)] * 2)
            self.assertEqual(run(f"paid {log} 240 '{line.format(240, 336)}'"), ["-9"])
            self.assertEqual(run(f"paid {log} 241 '{line.format(241, 265)}'"), ["0"])


if __name__ == "__main__":
    unittest.main()
