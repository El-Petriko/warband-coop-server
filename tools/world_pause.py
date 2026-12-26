#!/usr/bin/env python3
"""The pause and the speed of the campaign server, and Space of the client (docs/l11b-pauza.md), as lines for files.go.

Server, mbGame::frameMove: it left early when stop_time had set its byte, and then no trigger ran either: the server could not
hear the Space that ends the pause. Now it goes on with the step times (byte - 1), so 1 = the world stands, 4 = three times
faster. The check in front jumps over this when the byte is 0. Triggers of interval 0 run in every case.
Server, stop_time: it made 1 of every number. Now the byte gets the number itself.
Client, mbMapWindow::frameMove: Space gave the own party the order to stay and told the server. Now it does what Ctrl+Space did:
nothing. So a click before or during the pause is still there when the world goes on.
After changing it: run this, put the lines and the new sums in mod/golauncher/files.go, then run tests/test_pause.py."""
SERVER = [
    (0x7F717, "833daa042f0004740f33db899f8c5e01004883c4385f5bc3",
     "0fb6870c040000"  # movzx eax, byte [rdi+0x40c]
     "ffc8"            # dec eax
     "f30f2ac0"        # cvtsi2ss xmm0, eax    (xmm0 gets its own value right behind)
     "f30f59c8"        # mulss xmm1, xmm0      (xmm1 is the step)
     + "90" * 7),
    (0xFE60E, "4539390f95c1", "418b09909090"),  # cmp [r9], r15d; setne cl -> mov ecx, [r9]
]
CLIENT = [(0x11D5F2, "0f85fa000000", "e9fb00000090")]  # jne -> jmp, to the same place

if __name__ == "__main__":
    for name, lines in (("serverPatches", SERVER), ("patches", CLIENT)):
        print(name)
        for offset, old, new in lines:
            print(f'\t{"patch" if name == "serverPatches" else ""}{{{offset:#x}, "{old}", "{new}"}},')
