#!/usr/bin/env python3
"""The code that smooths the party icons on the campaign map (docs/l10a-mersul.md), as lines for `patches` in files.go.

The server sends positions at most 30 times a second and the client draws them raw. This moves the drawn icon a part of
the way to the received position in every frame. Only the drawing changes. After changing T or LIMIT: run this, put the
two lines and the new sum in mod/golauncher/files.go, then run tests/test_map_smoothing.py."""
import struct, subprocess, tempfile
from pathlib import Path

T = 0.1       # seconds: how far behind the received position the icon is drawn
LIMIT = 2.0   # map units: a longer jump is a teleport and is drawn at once

HOOK, BACK, CAVE = 0x1401C3CCF, 0x1401C3CD6, 0x140515942   # mbParty::frameMove; free space at the end of .text
ROOM = 190
OLD_HOOK = "0f1097a8000000"                                # movups xmm2, [rdi+0xa8]
SYMBOLS = dict(back=BACK, state=0x140680C08, time_scale=0x140630920, one=0x14058D164)
FILE = 0x140000C00                                         # address - FILE = offset in the file, for .text

# rdi = party, rax = drawn object, xmm13 = frame time * time_scale. Result in xmm2. Uses only xmm0-xmm5 and flags.
SOURCE = """
.intel_syntax noprefix
    movups xmm2, [rdi+0xa8]             # received position
    cmp dword ptr [rip+state], 4        # 4 = client of a server
    jne done
    movups xmm3, [rax+0x90]             # position drawn in the last frame
    movaps xmm4, xmm2
    subps  xmm4, xmm3                   # d = received - drawn
    movaps xmm0, xmm4
    mulps  xmm0, xmm0
    movhlps xmm1, xmm0
    movaps xmm5, xmm0
    shufps xmm5, xmm5, 0x55
    addss  xmm0, xmm5
    addss  xmm0, xmm1                   # x*x + y*y + z*z
    movss  xmm1, [rip+limit]
    comiss xmm1, xmm0
    jbe done                            # too far, or not a number
    movss  xmm0, [rip+t]
    mulss  xmm0, [rip+time_scale]
    movaps xmm1, xmm13
    divss  xmm1, xmm0                   # k = frame time / T
    movss  xmm0, [rip+one]
    comiss xmm0, xmm1
    jbe done                            # k >= 1, or not a number
    xorps  xmm0, xmm0
    maxss  xmm1, xmm0
    shufps xmm1, xmm1, 0
    mulps  xmm4, xmm1
    addps  xmm3, xmm4
    movaps xmm2, xmm3                   # drawn + d * k
done:
    jmp back
t:     .float {t}
limit: .float {limit}
"""


def build(t=T, limit=LIMIT):
    """(7 bytes for HOOK, bytes for CAVE)"""
    with tempfile.TemporaryDirectory() as tmp:
        obj, out = Path(tmp, "a.o"), Path(tmp, "a.bin")
        subprocess.run(["as", "--64", "-mx86-used-note=no", "-o", obj, "-"], input=SOURCE.format(t=t, limit=limit * limit), text=True, check=True)
        subprocess.run(["ld", "-e", "0", f"-Ttext={CAVE:#x}", "--oformat", "binary", "-o", out, obj,
                        *(f"--defsym={k}={v:#x}" for k, v in SYMBOLS.items())], check=True)
        code = out.read_bytes()
    assert len(code) <= ROOM, len(code)
    return b"\xe9" + struct.pack("<i", CAVE - HOOK - 5) + b"\x90\x90", code


if __name__ == "__main__":
    hook, code = build()
    print(f'\t{{{HOOK - FILE:#x}, "{OLD_HOOK}", "{hook.hex()}"}},')
    print(f'\t{{{CAVE - FILE:#x}, "{"00" * len(code)}", "{code.hex()}"}},')
