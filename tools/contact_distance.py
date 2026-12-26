#!/usr/bin/env python3
"""How near two parties on the campaign map must be to meet (docs/l10g-pauza-aggro.md), as lines for `serverPatches` in files.go.

mbParty::frameMove opens the encounter when the distance is below the sum of two radii, 0.15 each. With a player on one side
that sum is now NEAR. Towns, castles and villages (pf_is_static) and two AI parties keep 0.30. NEAR must stay well above 0.18:
the engine stops the one who rides 0.18 before the middle of the other. After changing it: run this, put the lines and the new
sum in mod/golauncher/files.go, then run tests/test_map_smoothing.py."""
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

sys.dont_write_bytecode = True
smooth = SourceFileLoader("map_smoothing", str(Path(__file__).resolve().parent / "map_smoothing.py")).load_module()

NEAR = 0.22  # map units
HOOK, BACK, CAVE, ROOM = 0x1400D8C7A, 0x1400D8C8A, 0x1402CB3A8, 88  # free space behind OWN_CAVE, up to the end of .text
OLD = "f30f108610010000f30f588710010000"
# rdi = who rides, rsi = his goal. Result in xmm0. +0x57e8 = number of the player, 1 = nobody
SOURCE = """
.intel_syntax noprefix
    movss xmm0, [rsi+0x110]
    addss xmm0, [rdi+0x110]
    test  dword ptr [rsi+0x158], 0x400
    jne   done
    cmp   dword ptr [rdi+0x57e8], 1
    jne   player
    cmp   dword ptr [rsi+0x57e8], 1
    je    done
player:
    mulss xmm0, [rip+share]
done:
    jmp   back
share: .long {share}
"""


def build(near=NEAR):
    return smooth.jump(HOOK, CAVE, 16), smooth.assemble(SOURCE.format(share=smooth.bits(near / 0.3)), CAVE, ROOM, dict(back=BACK))


if __name__ == "__main__":
    new, code = build()
    print(f'\tpatch{{{HOOK - smooth.FILE:#x}, "{OLD}", "{new.hex()}"}},')
    print(f'\tpatch{{{CAVE - smooth.FILE:#x}, "{"00" * len(code)}", "{code.hex()}"}},')
