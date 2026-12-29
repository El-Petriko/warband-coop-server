#!/usr/bin/env python3
"""The pause and the speed of the campaign server, and Space of the client (docs/l11b-pauza.md), as lines for files.go.

Server, mbGame::frameMove: it left early when stop_time had set its byte, and then no trigger ran either: the server could not
hear the Space that ends the pause. Now it goes on with the step times (byte - 1), so 1 = the world stands, 4 = three times
faster. The check in front jumps over this when the byte is 0. Triggers of interval 0 run in every case.
Server, stop_time: it made 1 of every number. Now the byte gets the number itself.
Client, mbMapWindow::frameMove: Space gave the own party the order to stay and told the server. Now it does what Ctrl+Space did:
nothing. So a click before or during the pause is still there when the world goes on.
Client, mbGame::frameMove: as the client of a server it went on counting when stop_time had been called. The module put the clock back
in every frame, and the engine runs a trigger only when the clock has reached the hour of its last run: the map soon read no key any
more, and nothing ended the pause (27.12.2026). Now a frame has a length of 0 then, as on the server.
    mov cl, [rdi+0x434]; mov [rdi+0x15ebc], ebx (the step = 0); cmp [state], 4; jne other; test cl, cl; jne go
    movss xmm0, [fTimeMultiplier]; mulss xmm0, xmm6; movss [rdi+0x15ebc], xmm0; go: jmp to the clock and the triggers
    other: test cl, cl; jne to the end of the function; 4 nop
Client, mbEscapeWindow::frameMove: "Quit without saving" opened the list of servers. Now it sets the byte with which the engine asks itself
to close (CD3DApplication::Run sends WM_CLOSE after the frame). mbCoreGame::exit ends the network and saves the settings.
    mov rax, [g_pD3DApp]; mov byte [rax], 1; jmp to the end of the function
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
CLIENT = [
    (0x11D5F2, "0f85fa000000", "e9fb00000090"),  # jne -> jmp, to the same place
    (0xDBD37, "389f340400007414833dc2425a00047414899fbc5e0100e9b9060000833dae425a00047519f30f1005bc3f5500f30f59c6f30f1187bc5e0100e944020000",
     "8a8f34040000899fbc5e0100833dbe425a0004751d84c97514f30f1005c83f5500f30f59c6f30f1187bc5e0100e95002000084c90f859b06000090909090"),
    (0xbe050, "c605a6c8640000660f1f8400000000", "488b0539935700c60001e937020000"),
]

if __name__ == "__main__":
    for name, lines in (("serverPatches", SERVER), ("patches", CLIENT)):
        print(name)
        for offset, old, new in lines:
            print(f'\t{"patch" if name == "serverPatches" else ""}{{{offset:#x}, "{old}", "{new}"}},')
