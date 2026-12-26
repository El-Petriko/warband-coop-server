#!/usr/bin/env python3
"""The compiled module: no player_get_unique_id without the test identity check after it, no fixed server address."""
import os, re, unittest
from pathlib import Path

MODULE = Path(os.environ.get("COOP_TEST_DIR") or Path.home() / "Games/warband-omerf-test") / "game/Modules/CoopCampaign"
# try_begin; eq, <global>, 1; gt, <uid>, 0; str_store_player_ip, 67, <player>; str_equals, 67, <text>;
# str_store_player_username, 67, <player>, 1; str_equals, 67, <text>; assign, <uid>, 2000000002; try_end
READ = re.compile(r"(?<= )441 2 (\d+) (\d+) ")
CHECK = r"4 0 31 2 (\d+) 1 32 2 {0} 0 4230 2 67 {1} 4200 2 67 \d+ 2350 3 67 {1} 1 4200 2 67 \d+ 2133 2 {0} 2000000002 3 0 "


class Compiled(unittest.TestCase):
    def test_every_read_of_the_identity_is_checked(self):
        reads, switches = 0, set()
        for path in sorted(MODULE.glob("*.txt")):
            text = path.read_text(encoding="latin-1").replace("\n", " \n")
            for m in READ.finditer(text):
                reads += 1
                follow = re.match(CHECK.format(*m.groups()), text[m.end():])
                self.assertTrue(follow, f"{path.name}: {text[m.start():m.end() + 90]!r}")
                switches.add(follow[1])
        self.assertGreater(reads, 40)
        self.assertEqual(len(switches), 1)

    def test_address_is_not_fixed(self):
        texts = (MODULE / "quick_strings.txt").read_text(encoding="latin-1")
        self.assertIn("server_address", texts)
        self.assertNotRegex(texts, r"127\.0\.0\.1:")


if __name__ == "__main__":
    unittest.main()
