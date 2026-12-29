#!/usr/bin/env python3
"""The presentation of the map window: tools/map_button.py, files.go and the original program must agree. No game is started."""
import ctypes
import mmap
import platform
import re
import struct
import sys
import unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
button = SourceFileLoader("map_button", str(ROOT / "tools/map_button.py")).load_module()
launcher = SourceFileLoader("coop_launcher", str(ROOT / "launcher/coop")).load_module()
NAME, _, BEFORE, AFTER, CHANGES = launcher.patch_tables()[0]
BASE, LOG, PLACE = 0x140000000, 0x600000, 0x5F0000
S = {name: address - BASE for name, address in button.SYMBOLS.items()}


class MapButton(unittest.TestCase):
    def test_files_go_has_the_lines_of_the_tool(self):
        changes = {at: new for at, _, new in CHANGES}
        for address, new in button.build():
            self.assertEqual(new, changes.get(address - button.smooth.FILE), hex(address))

    def test_changes_do_not_overlap(self):
        spans = sorted((at, at + len(old)) for at, old, _ in CHANGES)
        for (_, end), (start, _) in zip(spans, spans[1:]): self.assertLessEqual(end, start, hex(start))

    def test_from_the_original_to_the_sum(self):
        original = Path.home() / "Games/warband-coop/game" / NAME
        if not original.exists(): self.skipTest("no original client on this computer")
        self.assertEqual(AFTER, launcher.sha256(launcher.patched(original.read_bytes(), NAME, BEFORE, AFTER, CHANGES)))

    def play(self, *steps, mode=4, old_root=0):
        """Runs the new code with stand-ins for the engine. Returns the calls: (name, rcx, rdx, r8, container of the module)."""
        if platform.machine() != "x86_64": self.skipTest("x86-64 only")
        image = mmap.mmap(-1, 0x800000, prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
        here = ctypes.addressof(ctypes.c_char.from_buffer(image))
        put = lambda at, form, value: image.__setitem__(slice(at, at + struct.calcsize(form)), struct.pack(form, value))
        lines = button.build()
        for address, new in lines: image[address - BASE:address - BASE + len(new)] = new
        names = "legend", "camera", "start", "frame"
        for number, name in enumerate(names):
            source = f""".intel_syntax noprefix
                mov rax, [rip+log]
                mov qword ptr [rax], {number}
                mov [rax+8], rcx
                mov [rax+16], rdx
                mov [rax+24], r8
                mov r11, [rip+current]
                mov [rax+32], r11
                mov r11, [rip+root]
                mov [rax+40], r11
                add rax, 48
                mov [rip+log], rax
                {"mov qword ptr [rcx+0x38], 7; mov [rip+current], rcx" if name == "start" else ""}
                mov ecx, 1; mov edx, 2; mov r8d, 3; mov r9d, 4
                ret
            """
            code = button.smooth.assemble(source, BASE + S[name], 256, dict(log=BASE + LOG, current=button.SYMBOLS["current"], root=button.SYMBOLS["box"] + 0x38))
            image[S[name]:S[name] + len(code)] = code
        put(LOG, "<Q", here + LOG + 64); put(S["game_mode"], "<i", mode); put(S["count"], "<i", 40)
        put(S["box"] + 0x38, "<Q", old_root); put(PLACE + 0x68, "<Q", 0x1234)
        for step in steps:
            hook = dict(open=button.OPEN, frame=button.FRAME)[step] - BASE
            # mov rcx, rdi; jump to the call of the engine, behind which a ret stands
            image[0:8] = b"\x48\x89\xf9\xe9" + struct.pack("<i", hook - 8)
            image[hook + 5] = 0xC3
            ctypes.CFUNCTYPE(None, ctypes.c_void_p)(here)(here + PLACE)
            self.assertEqual(0, struct.unpack_from("<Q", image, S["current"])[0])        # the module never keeps the container
        end = struct.unpack_from("<Q", image, LOG)[0] - here
        rows = [struct.unpack_from("<6Q", image, at) for at in range(LOG + 64, end, 48)]
        near = lambda value: value - here if here <= value < here + 0x800000 else value
        return [(names[r[0]], *map(near, r[1:])) for r in rows]

    def test_the_last_presentation_opens_and_gets_its_turns(self):
        rows = self.play("open", "frame", "frame", old_root=99)
        self.assertEqual(["legend", "start", "camera", "frame", "camera", "frame"], [r[0] for r in rows])
        self.assertEqual((PLACE, S["box"], 0x1234, 39, 0, 0), (rows[0][1], *rows[1][1:]))     # the old widgets are forgotten first
        self.assertEqual((PLACE, S["box"], S["box"]), (rows[2][1], rows[3][1], rows[3][4]))
        self.assertEqual(0, rows[4][4])

    def test_nothing_new_outside_of_a_server(self):
        self.assertEqual(["legend", "camera"], [r[0] for r in self.play("open", "frame", mode=0, old_root=99)])

    def test_the_button_is_the_last_presentation_of_the_module(self):
        """The engine opens the last one, whatever it is."""
        text = (ROOT / "mod/module_system/module_presentations.py").read_text(encoding="utf-8")
        self.assertEqual("coop_time_presentations", re.findall(r"^presentations \+= (\w+)", text, re.M)[-1])
        self.assertNotRegex(text[text.rindex("presentations += "):], r"\n.*\S")
        own = (ROOT / "mod/module_system/module_coop_v49.py").read_text(encoding="utf-8")
        own = own[own.index("coop_time_presentations = ["):]
        self.assertEqual(1, len(re.findall(r'^  \("(coop_\w+)", prsntf', own, re.M)))
        for word in "presentation_set_duration", "start_presentation", "is_presentation_active":        # they need mbPresentationWindow
            self.assertNotIn(word, own)


if __name__ == "__main__":
    unittest.main()
