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


if __name__ == "__main__":
    unittest.main()
