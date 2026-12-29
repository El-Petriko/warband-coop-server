#!/usr/bin/env python3
"""The button of the time on the campaign map (docs/l17-timp.md), as lines for `patches` in files.go.

A presentation of the module closes the map window, so nothing of the module could be drawn over the living map. Now the map window
has a presentation of its own: the LAST one of the module, prsnt_coop_time. It is opened behind the panel's own widgets, so it lies
over them, and gets its turn in every frame of the map, in the pause too. Only as the client of a server (state 4).
The container is ours (0x48 bytes, zero at start, in the unused end of the last page of .data). g_presentationContainer points to it
only while its triggers run: outside of them an overlay operation of the module meets a null pointer, as before. The widgets belong
to the map window and die with it, so the pointer to them is dropped before every start.
After a change: run this, put the lines and the new sum in mod/golauncher/files.go, then run tests/test_map_button.py."""
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

sys.dont_write_bytecode = True
smooth = SourceFileLoader("map_smoothing", str(Path(__file__).with_name("map_smoothing.py"))).load_module()

# Behind the code of tools/one_screen.py, in the same dead part of mbLoadingWindow::open.
CAVE, CAVE_END = 0x140116600, 0x140116B66
OPEN, FRAME = 0x14011C776, 0x14011E05A      # mbMapWindow::open: call updateLegend / mbMapWindow::frameMove: call updateCamera
SYMBOLS = dict(legend=0x14011FA80, camera=0x14011F100, start=0x140210100, frame=0x14020F810, game_mode=0x140680C08,
               count=0x1406CDBB0, current=0x1406381B8, box=0x140750DC0)

SOURCE = """
.intel_syntax noprefix
# rcx = the map window, [rcx+0x68] = its widget
    push rbx
    sub  rsp, 0x20
    mov  rbx, rcx
    call legend
    lea  rcx, [rip+box]
    mov  qword ptr [rcx+0x38], 0        # the widgets of the last map window are gone
    cmp  dword ptr [rip+game_mode], 4
    jne  1f
    mov  r8d, [rip+count]
    dec  r8d
    mov  rdx, [rbx+0x68]
    xor  r9d, r9d
    call start
    mov  qword ptr [rip+current], 0
1:  add  rsp, 0x20
    pop  rbx
    ret
on_frame:
    sub  rsp, 0x28
    call camera
    cmp  dword ptr [rip+game_mode], 4
    jne  2f
    lea  rcx, [rip+box]
    cmp  qword ptr [rcx+0x38], 0
    je   2f
    mov  [rip+current], rcx
    call frame
    mov  qword ptr [rip+current], 0
2:  add  rsp, 0x28
    ret
.balign 4
.long on_frame - 0x140116600
"""


def build():
    """[(address, bytes)] for the client"""
    code = smooth.assemble(SOURCE, CAVE, CAVE_END - CAVE, SYMBOLS)
    frame = CAVE + int.from_bytes(code[-4:], "little")
    call = lambda hook, target: b"\xe8" + smooth.jump(hook, target, 5)[1:]
    return [(OPEN, call(OPEN, CAVE)), (FRAME, call(FRAME, frame)), (CAVE, code[:-4])]


if __name__ == "__main__":  # argument: the original mb_warband_wse2_x64.exe
    original = Path(sys.argv[1]).read_bytes()
    for address, new in build():
        at = address - smooth.FILE
        print(f'\t{{{at:#x}, "{original[at:at + len(new)].hex()}", "{new.hex()}"}},')
