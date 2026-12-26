#!/usr/bin/env python3
"""The bytes of the pause of the campaign server: tools/world_pause.py, files.go and the original program must agree. No game is started."""
import sys
import unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
pause = SourceFileLoader("world_pause", str(ROOT / "tools/world_pause.py")).load_module()
launcher = SourceFileLoader("coop_launcher", str(ROOT / "launcher/coop")).load_module()
NAME, _, BEFORE, AFTER, CHANGES = launcher.patch_tables()[1]
FILES = [p for p in (Path.home() / "Games" / d / "game" / NAME for d in ("warband-coop", "warband-omerf-test")) if p.exists()]


class PauseBytes(unittest.TestCase):
    def test_files_go_has_the_line_of_the_tool(self):
        old, new = bytes.fromhex(pause.OLD), bytes.fromhex(pause.NEW)
        self.assertEqual(len(old), len(new))
        self.assertEqual((pause.OFFSET, old, new), CHANGES[-1])
        # the check in front jumps over 15 bytes, to the first instruction behind the change: the new code falls into the same place
        self.assertEqual((0x74, len(old) - 9), (old[7], old[8]))
        self.assertEqual(b"\x0f\x57\xc9" + b"\x90" * 21, new)

    def test_changes_do_not_overlap(self):
        spans = sorted((at, at + len(old)) for at, old, _ in CHANGES)
        for (_, end), (start, _) in zip(spans, spans[1:]):
            self.assertLessEqual(end, start)

    @unittest.skipUnless(FILES, "the original server is not on this computer")
    def test_from_the_original_to_the_sum(self):
        data = FILES[0].read_bytes()
        self.assertEqual(1, data.count(bytes.fromhex(pause.OLD)))
        self.assertEqual(AFTER, launcher.sha256(launcher.patched(data, NAME, BEFORE, AFTER, CHANGES)))


if __name__ == "__main__":
    unittest.main()
