#!/usr/bin/env python3
"""The bytes of the pause, the speed and the way out: tools/world_pause.py, files.go and the original program must agree. No game is started."""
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

    def engine(self, at, rdi=0):
        """Runs client bytes at their own place in an empty image. Returns (image, run): run(seconds) = which of `ends` was reached."""
        import ctypes, mmap, platform
        if platform.machine() != "x86_64": self.skipTest("x86-64 only")
        image = mmap.mmap(-1, 0x700000, prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
        here = ctypes.addressof(ctypes.c_char.from_buffer(image))
        new = next(bytes.fromhex(new) for place, _, new in pause.CLIENT if place == at)
        image[at + 0xC00:at + 0xC00 + len(new)] = new
        def run(ends, seconds=0.0):
            for number, end in enumerate(ends): image[end:end + 7] = b"\xb8" + number.to_bytes(4, "little") + b"\x5b\xc3" # eax = number; pop rbx; ret
            # push rbx; xor ebx, ebx; movaps xmm6, xmm0; jmp to the bytes
            image[0:11] = b"\x53\x31\xdb\x0f\x28\xf0\xe9" + (at + 0xC00 - 11).to_bytes(4, "little")
            return ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_float)(here)(here + rdi, seconds)
        return image, here, run

    def test_the_clock_of_the_client_stands_and_its_triggers_run(self):
        import struct
        GAME, STATE, FACTOR = 0x6A0000, 0x680C08, 0x630920
        TURN, USUAL, LEAVE = 0xDCBB9, 0xDC975, 0xDD00C
        image, _, run = self.engine(0xDBD37, GAME)
        for state, stopped, end, step in ((4, 0, 0, 0.125), (4, 1, 0, 0.0), (0, 1, 2, 0.0), (0, 0, 1, 0.0)): # 4 = client of a server
            image[STATE:STATE + 4] = struct.pack("<i", state)
            image[FACTOR:FACTOR + 4] = struct.pack("<f", 0.25)
            image[GAME + 0x434] = stopped
            image[GAME + 0x15EBC:GAME + 0x15EC0] = struct.pack("<f", 9)
            self.assertEqual(end, run((TURN, USUAL, LEAVE), 0.5), (state, stopped))
            self.assertEqual(step, struct.unpack("<f", image[GAME + 0x15EBC:GAME + 0x15EC0])[0])

    def test_quit_asks_the_engine_to_close(self):
        import struct
        image, here, run = self.engine(0xbe050)
        image[0x637f90:0x637f90 + 8] = struct.pack("<Q", here + 0x6F0000)
        self.assertEqual(0, run((0xBEE96,)))
        self.assertEqual(1, image[0x6F0000])

    def test_changes_do_not_overlap(self):
        spans = sorted((at, at + len(old)) for at, old, _ in CHANGES)
        for (_, end), (start, _) in zip(spans, spans[1:]):
            self.assertLessEqual(end, start)

    @unittest.skipUnless(FILES, "the original programs are not on this computer")
    def test_from_the_originals_to_the_sums(self):
        for name, _, before, after, changes in launcher.patch_tables()[:2]:
            data = (FILES[0].parent / name).read_bytes()
            self.assertEqual(after, launcher.sha256(launcher.patched(data, name, before, after, changes)))


class Names(unittest.TestCase):
    def test_no_constant_has_two_values(self):
        """slot_player_coop_go_ms was 299 and 7635: the last one won, and two features wrote over each other."""
        import re
        seen = {}
        for path in sorted((ROOT / "mod/module_system").glob("module_coop_*.py")):
            for name, value in re.findall(r"^((?:slot|coop)_\w+)[ \t]*=[ \t]*([^#\n]+)", path.read_text(encoding="utf-8"), re.M):
                if name.endswith("scripts") or value.strip()[0] in "[({": continue
                self.assertEqual(value.strip(), seen.setdefault(name, value.strip()), (path.name, name))
        self.assertGreater(len(seen), 1000)

    def test_no_script_has_two_bodies(self):
        """The compiler keeps both and calls one of them."""
        import re
        seen = {}
        for path in sorted((ROOT / "mod/module_system").glob("module_coop_*.py")):
            for name in re.findall(r'^ {2,8}\("((?:cf_)?coop_\w+)", ?\[', path.read_text(encoding="utf-8"), re.M):
                self.assertNotIn(name, seen, (path.name, seen.get(name)))
                seen[name] = path.name
        self.assertGreater(len(seen), 1000)


if __name__ == "__main__":
    unittest.main()
