#!/usr/bin/env python3
"""The bytes of the pause and the speed: tools/world_pause.py, files.go and the original program must agree. No game is started."""
import sys
import unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
pause = SourceFileLoader("world_pause", str(ROOT / "tools/world_pause.py")).load_module()
launcher = SourceFileLoader("coop_launcher", str(ROOT / "launcher/coop")).load_module()
CLIENT, (NAME, _, BEFORE, AFTER, CHANGES) = launcher.patch_tables()[:2]
FILES = [p for p in (Path.home() / "Games" / d / "game" / NAME for d in ("warband-coop", "warband-omerf-test")) if p.exists()]


class PauseBytes(unittest.TestCase):
    def test_files_go_has_the_lines_of_the_tool(self):
        for lines, changes in ((pause.SERVER, CHANGES), (pause.CLIENT, CLIENT[4])):
            wanted = [(at, bytes.fromhex(old), bytes.fromhex(new)) for at, old, new in lines]
            self.assertEqual(wanted, changes[-len(wanted):])
            for _, old, new in wanted: self.assertEqual(len(old), len(new))
        # the check in front jumps over 15 bytes, to the first instruction behind the change: the new code falls into the same place
        old = bytes.fromhex(pause.SERVER[0][1])
        self.assertEqual((0x74, len(old) - 9), (old[7], old[8]))

    def test_space_of_the_client_jumps_where_control_did(self):
        _, old, new = pause.CLIENT[0]
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        self.assertEqual((b"\x0f\x85", b"\xe9"), (old[:2], new[:1]))
        self.assertEqual(6 + int.from_bytes(old[2:], "little"), 5 + int.from_bytes(new[1:5], "little"))

    def test_the_step_of_a_turn(self):
        """The new bytes run on this processor: step times (byte - 1)."""
        import ctypes, mmap, platform
        if platform.machine() != "x86_64": self.skipTest("x86-64 only")
        code = mmap.mmap(-1, 4096, prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
        # mov xmm1 <- xmm0 ; the bytes of the patch, rdi = first argument ; xmm0 <- xmm1 ; ret
        code.write(b"\x0f\x28\xc8" + bytes.fromhex(pause.SERVER[0][2]) + b"\x0f\x28\xc1\xc3")
        run = ctypes.CFUNCTYPE(ctypes.c_float, ctypes.c_char_p, ctypes.c_float)(ctypes.addressof(ctypes.c_char.from_buffer(code)))
        game = lambda number: b"\1" * 0x40C + bytes([number]) + b"\xff" * 8
        self.assertEqual([0, 1, 3], [run(game(number), 0.5) / 0.5 for number in (1, 2, 4)])

    def test_changes_do_not_overlap(self):
        spans = sorted((at, at + len(old)) for at, old, _ in CHANGES)
        for (_, end), (start, _) in zip(spans, spans[1:]):
            self.assertLessEqual(end, start)

    @unittest.skipUnless(FILES, "the original programs are not on this computer")
    def test_from_the_originals_to_the_sums(self):
        for name, _, before, after, changes in launcher.patch_tables()[:2]:
            data = (FILES[0].parent / name).read_bytes()
            self.assertEqual(after, launcher.sha256(launcher.patched(data, name, before, after, changes)))


if __name__ == "__main__":
    unittest.main()
