#!/usr/bin/env python3
"""The code that smooths the party icons on the campaign map (docs/l10a-mersul.md) and makes the player's own party answer
faster to a click (docs/l10e-directia.md), as lines for `patches` and `serverPatches` in files.go.

The server sends positions at most 30 times a second and the client draws them raw. This moves the drawn icon a part of
the way to the received position in every frame. Only the drawing changes. After changing T, T_OWN or LIMIT: run this, put
the lines and the new sums in mod/golauncher/files.go, then run tests/test_map_smoothing.py."""
import struct, subprocess, tempfile
from pathlib import Path

T = 0.1       # seconds: how far behind the received position the icon is drawn
T_OWN = 0.06  # the same, for the party of the player at this computer: the server puts it in every packet
LIMIT = 6.0   # map units: a longer jump is a teleport and is drawn at once. With Ctrl+Space (x10) the icon is up to 5 behind

HOOK, BACK, CAVE = 0x1401C3CCF, 0x1401C3CD6, 0x140515942   # mbParty::frameMove; free space at the end of .text
ROOM = 162
OLD_HOOK = "0f1097a8000000"                                # movups xmm2, [rdi+0xa8]
SYMBOLS = dict(back=BACK, state=0x140680C08, time_scale=0x140630920, one=0x14058D164, game=0x1406381A0)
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
    push   rax
    mov    rax, [rip+game]
    mov    eax, [rax+0x418]             # number of the player's own party
    cmp    eax, [rdi+0xc]
    mov    eax, {t}
    jne    other
    mov    eax, {t_own}
other:
    movd   xmm0, eax
    pop    rax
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
limit: .float {limit}
"""


# A click waited up to 1/30 s for the next packet of the client. Now the order sets "time of the last packet" to 0, so it
# leaves in the same frame. The place is the start of mbnetNetworkManager::fillPartyControlServerEvent, called only for
# orders on the map; rbp is free there: it is saved, and set again right after `back`.
CLICK_HOOK, CLICK_BACK, CLICK_CAVE = 0x14019A1A0, 0x14019A1A5, 0x140515942 + 162
CLICK_ROOM = 0x140515A00 - CLICK_CAVE
OLD_CLICK = "488bc45557"                                   # mov rax, rsp; push rbp; push rdi
CLICK_SYMBOLS = dict(back=CLICK_BACK, players=0x140677378)
CLICK = """
.intel_syntax noprefix
    mov  rax, rsp
    push rbp
    push rdi
    mov  rbp, [rip+players]
    and  dword ptr [rbp+0x3c4], 0       # high half of the double: what is left is as good as 0
    jmp  back
"""

# Space, Ctrl and a click in the pause are messages of the module, not orders: they waited the same way. The place is the
# call that hands such a message to the server player (operation 3402 in mbStatement::executeWSE), on the map and in a
# scene. rcx = the server player, the one whose time counts. The code lies in the padding after mbnetPlayer::fillPacket.
KEY_HOOK, KEY_SEND, KEY_CAVE = 0x1401F0517, 0x1401BE600, 0x1401BEAD3   # KEY_SEND = mbnetPlayer::sendEvent
KEY_ROOM = 13
OLD_KEY = "e8e4e0fcff"                                     # call sendEvent
KEY = """
.intel_syntax noprefix
    and  dword ptr [rcx+0x3c4], 0
    jmp  send
"""

# Server, mbnetPlayer::getPartyReplicationPriority: a packet has room for ~190 positions and there are ~615 parties, so a
# party waited for its turn. The player's own party now goes first. rbx = mbnetPlayer, edi = number of the party.
OWN_HOOK, OWN_BACK, OWN_CAVE = 0x1400D5B05, 0x1400D5B1C, 0x1402CB380
OWN_ROOM = 128
OLD_OWN = "f30f1005636022" "00488b742430c783ec0300000000803f"
OWN = """
.intel_syntax noprefix
    mov  eax, 0x3f800000                # 1.0
    cmp  edi, [rbx+0x404]
    jne  other
    mov  eax, 0x4e6e6b28                # 1e9: above any other entry
other:
    movd xmm0, eax
    mov  [rbx+0x3ec], eax
    mov  rsi, [rsp+0x30]
    jmp  back
"""


def assemble(source, address, room, symbols):
    with tempfile.TemporaryDirectory() as tmp:
        obj, out = Path(tmp, "a.o"), Path(tmp, "a.bin")
        subprocess.run(["as", "--64", "-mx86-used-note=no", "-o", obj, "-"], input=source, text=True, check=True)
        subprocess.run(["ld", "-e", "0", f"-Ttext={address:#x}", "--oformat", "binary", "-o", out, obj,
                        *(f"--defsym={k}={v:#x}" for k, v in symbols.items())], check=True)
        code = out.read_bytes()
    assert len(code) <= room, (len(code), room)
    return code


def jump(hook, cave, size):
    return b"\xe9" + struct.pack("<i", cave - hook - 5) + b"\x90" * (size - 5)


def bits(number):
    return struct.unpack("<I", struct.pack("<f", number))[0]


def build(t=T, limit=LIMIT, t_own=T_OWN):
    """(7 bytes for HOOK, bytes for CAVE)"""
    return jump(HOOK, CAVE, 7), assemble(SOURCE.format(t=bits(t), limit=limit * limit, t_own=bits(t_own)), CAVE, ROOM, SYMBOLS)


def build_click():
    return jump(CLICK_HOOK, CLICK_CAVE, 5), assemble(CLICK, CLICK_CAVE, CLICK_ROOM, CLICK_SYMBOLS)


def build_key():
    return b"\xe8" + jump(KEY_HOOK, KEY_CAVE, 5)[1:], assemble(KEY, KEY_CAVE, KEY_ROOM, dict(send=KEY_SEND))


def build_own():
    return jump(OWN_HOOK, OWN_CAVE, 23), assemble(OWN, OWN_CAVE, OWN_ROOM, dict(back=OWN_BACK))


if __name__ == "__main__":
    for name, hook, cave, old, (new, code), free in (("patches", HOOK, CAVE, OLD_HOOK, build(), "00"),
                                                     ("patches", CLICK_HOOK, CLICK_CAVE, OLD_CLICK, build_click(), "00"),
                                                     ("patches", KEY_HOOK, KEY_CAVE, OLD_KEY, build_key(), "cc"),
                                                     ("serverPatches", OWN_HOOK, OWN_CAVE, OLD_OWN, build_own(), "00")):
        print(f'{name}:\n\t{{{hook - FILE:#x}, "{old}", "{new.hex()}"}},')
        print(f'\t{{{cave - FILE:#x}, "{free * len(code)}", "{code.hex()}"}},')
