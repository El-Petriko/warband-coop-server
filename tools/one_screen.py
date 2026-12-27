#!/usr/bin/env python3
"""One loading picture from the click on the map to the battle and back (docs/l11c-ecran.md), as lines for `patches` in files.go.

The engine shows two windows of its own between our two loading screens: the server list (it does the connecting) and
mbLoadingWindow. Now the server list lies under a cover while it connects by itself, and the cover is mbLoadingWindow's own
picture; both have the bar of prsnt_coop_loading, in the same place. And with a connection asked for, a window that closes goes
straight to the connecting: only the map did that, so the map was seen for some frames (docs/l16-probleme.md). After a change: run this, put the lines and the new
sum in mod/golauncher/files.go, then run tests/test_one_screen.py."""
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

sys.dont_write_bytecode = True
smooth = SourceFileLoader("map_smoothing", str(Path(__file__).with_name("map_smoothing.py"))).load_module()

# Parts of the bar, in thousandths. prsnt_coop_loading has 20-500 before the trip and 930-1000 after it (module_coop_constants.py).
CONNECT, CONNECT_ROOM, LOAD, LOAD_STEP = 510, 150, 680, 35     # engine steps 0-7: 680-925
QUIET_MS, LONGEST_MS = 700, 15000   # the list comes back so long after the last sign of connecting / after the start

# The random hints and the dark strip of mbLoadingWindow::open are not drawn any more; the new code lies in their place.
CAVE, CAVE_END = 0x140116180, 0x140116B66
HOOKS = dict(clear=0x140115F4A, step=0x140116E1D, frame=0x14015C9F0, open=0x14015C9C9, window=0x1400F50A0)
SYMBOLS = dict(
    open_back=CAVE_END, clear=0x140345D10, do_step=0x140117020, frame_back=0x14015C9F5, list_back=0x14015C9D1,
    loading_open=0x140115F10, try_get_mesh=0x14030DA00, get_copy=0x1402D08C0, unique=0x1402D04C0, fit=0x1402D6260,
    color=0x1402D7D00, get_text=0x1402A35F0, remove_popup=0x140348990, time=0x140516A18, resources=0x14063CBD0,
    default_mesh=0x14063CC08, windows=0x140661630, white=0x14056CB50, connecting=0x14056E340, loading=0x1406B3870,
    pending=0x140680CF5, net_state=0x14070B534,
    window_back=0x1400F50A5, game_mode=0x140680C08, again=0x140680CF6, asked=0x140680CF7, thread_runs=0x14070B4FD, thread=0x14070B540,
    exit_code=0x1405164E8, sleep=0x1405163E0, engine_loading=0x1406B3858,
    # the unused end of the last page of .data, zero at start
    building=0x140750D80, phase=0x140750D84, first=0x140750D88, last=0x140750D8C)

SOURCE = f"""
.intel_syntax noprefix
# In mbLoadingWindow::open: r15 = the window, [r15+0x68] = popup, +0x70 = text of the stage, +0x80 = logo.
    mov  rcx, [r15+0x80]
    mov  rax, [rcx]
    call [rax+0x1b8]                    # hide the logo
    lea  rdx, [rsp+0x40]                # rglString: hash, text, room, length
    and  dword ptr [rdx], 0
    lea  rax, [rip+white]
    mov  [rdx+8], rax
    movabs rax, 0x0000000b00000030
    mov  [rdx+0x10], rax
    lea  rcx, [rip+resources]
    call try_get_mesh
    test rax, rax
    jnz  1f
    mov  rax, [rip+default_mesh]
    mov  rax, [rax]
1:  mov  r14, rax
    lea  r12, [rip+bars]
    mov  ebx, 1                         # 0 is the picture
2:  mov  rcx, r14
    call get_copy
    mov  rdi, rax
    mov  rcx, rax
    call unique
    mov  rcx, [r15+0x68]
    mov  rax, [rcx]
    mov  r8, rdi
    mov  edx, ebx
    call [rax+0x130]                    # setMesh
    mov  rcx, rdi
    mov  rdx, r12
    lea  r8, [r12+8]
    call fit
    mov  rcx, rdi
    mov  edx, [r12+16]
    call color
    add  r12, 20
    inc  ebx
    cmp  ebx, 4
    jne  2b
    mov  [r15+0x78], rdi                # was the text of the hint, now the moving part of the bar
    mov  rcx, [r15+0x70]
    mov  rax, [rcx]
    mov  edx, 0x10010                   # centred, with outline
    call [rax+0x110]
    mov  rcx, [r15+0x70]
    mov  rax, [rcx]
    lea  rdx, [rip+size]
    call [rax+0x100]
    mov  rcx, [r15+0x70]
    mov  rax, [rcx]
    lea  rdx, [rip+place]
    call [rax+0x1f0]
    mov  rcx, [r15+0x70]
    mov  rax, [rcx]
    mov  edx, 0xffd4b56a
    call [rax+0x180]
    jmp  open_back

# mbLoadingWindow::open must not wipe the server list when it only draws the cover.
.globl on_clear
on_clear:
    cmp  dword ptr [rip+building], 0
    jne  3f
    jmp  clear
3:  ret

# Instead of doStep, in mbLoadingWindow::frameMove.
.globl on_step
on_step:
    push rbx
    push rdi
    sub  rsp, 0x28
    mov  rdi, rcx
    call do_step
    movzx ebx, al
    imul edx, [rdi+0x88], {LOAD_STEP}
    add  edx, {LOAD}
    mov  rcx, rdi
    call bar
    mov  eax, ebx
    add  rsp, 0x28
    pop  rdi
    pop  rbx
    ret

# rcx = loading window, edx = thousandths
bar:
    sub  rsp, 0x38
    mov  rcx, [rcx+0x78]
    cvtsi2ss xmm0, edx
    mulss xmm0, [rip+unit]
    lea  rdx, [rip+fill]
    addss xmm0, [rdx]
    movss [rsp+0x20], xmm0
    mov  eax, [rdx+12]
    mov  [rsp+0x24], eax
    lea  r8, [rsp+0x20]
    call fit
    add  rsp, 0x38
    ret

# Start of mbMultiplayerClientWindow::frameMove
.globl on_frame
on_frame:
    mov  [rsp+8], rcx
    movss [rsp+0x10], xmm1
    sub  rsp, 0x28
    call cover
    add  rsp, 0x28
    movss xmm1, [rsp+0x10]
    mov  rcx, [rsp+8]
    jmp  frame_back

# End of mbMultiplayerClientWindow::open
.globl on_open
on_open:
    and  dword ptr [rip+phase], 0
    call cover
    lea  r11, [rsp+0x158]
    jmp  list_back

# phase: 0 = the list is seen, 1 = covered, 2 = covered for too long, the list is seen until the connecting ends
cover:
    push rbx
    push rsi
    sub  rsp, 0x68
    call [rip+time]
    mov  esi, eax                       # now
    mov  rbx, [rip+loading]
    cmp  byte ptr [rip+pending], 0
    jne  4f
    mov  eax, [rip+net_state]           # 0 = nothing, 3-5 = the list is being filled, all others = connecting
    test eax, eax
    jz   7f
    sub  eax, 3
    cmp  eax, 2
    ja   4f
7:
    cmp  dword ptr [rip+phase], 2
    jne  5f
    and  dword ptr [rip+phase], 0
    jmp  9f
4:  mov  [rip+last], esi
    cmp  dword ptr [rip+phase], 0
    jne  5f
    mov  [rip+first], esi
    inc  dword ptr [rip+phase]
    inc  dword ptr [rip+building]
    mov  rcx, rbx
    call loading_open
    and  dword ptr [rip+building], 0
    lea  rcx, [rsp+0x40]                # the text: "Connecting to server"
    and  dword ptr [rcx], 0
    lea  rax, [rip+connecting]
    mov  [rcx+8], rax
    movabs rax, 0x0000001700000030
    mov  [rcx+0x10], rax
    mov  rdx, rcx
    call get_text
    mov  r8, rax
    lea  rdx, [rsp+0x30]
    mov  rcx, [rbx+0x70]
    mov  rax, [rcx]
    call [rax+0x198]
5:  cmp  dword ptr [rip+phase], 1
    jne  9f
    mov  eax, esi
    sub  eax, [rip+last]
    cmp  eax, {QUIET_MS}
    ja   6f
    mov  ecx, esi
    sub  ecx, [rip+first]
    cmp  ecx, {LONGEST_MS}
    ja   6f
    imul eax, ecx, {CONNECT_ROOM}       # moves fast at first, never reaches the next part
    add  ecx, 1000
    cdq
    idiv ecx
    lea  edx, [rax+{CONNECT}]
    mov  rcx, rbx
    call bar
    jmp  9f
6:  inc  dword ptr [rip+phase]
    mov  rdx, [rbx+0x68]
    lea  rcx, [rip+windows]
    call remove_popup
9:  add  rsp, 0x68
    pop  rsi
    pop  rbx
    ret

# Start of mbGameScreen::setWindow, edx = the window to open. The same steps as at the start of mbMapWindow::frameMove, but before the
# map (6), a talk (12), a menu (18) or a presentation (22) is opened. Connecting makes a new mbGame, so nothing of these is missed.
# These windows are only opened from the frame of another window, never with the lock of the network taken.
.globl on_window
on_window:
    cmp  dword ptr [rip+game_mode], 4
    jne  3f
    cmp  byte ptr [rip+asked], 0
    je   3f
    mov  eax, 0x441040
    bt   eax, edx
    jnc  3f
    sub  rsp, 0x38
    mov  byte ptr [rip+thread_runs], 0
1:  mov  rcx, [rip+thread]              # the old connection ends first
    test rcx, rcx
    jz   2f
    lea  rdx, [rsp+0x20]
    call [rip+exit_code]
    test eax, eax
    jz   2f
    cmp  dword ptr [rsp+0x20], 0x103
    jne  2f
    mov  ecx, 1
    call [rip+sleep]
    jmp  1b
2:  mov  byte ptr [rip+asked], 0
    mov  rax, [rip+engine_loading]
    xor  ecx, ecx
    mov  [rax+0x188], ecx
    cmp  [rip+again], cl
    setne cl
    lea  ecx, [rcx*2+4]
    mov  [rax+8], ecx
    add  rsp, 0x38
    mov  edx, 3
3:  mov  [rsp+8], rbx
    jmp  window_back

.balign 4
size:  .float 0.021, 0.021
place: .float 0, 0.038
unit:  .float 0.000808
bars:  .float 0.090, 0.078, 0.910, 0.106
       .long 0xf01a1510
       .float 0.096, 0.082, 0.904, 0.102
       .long 0xff0b0806
fill:  .float 0.096, 0.082, 0.112, 0.102
       .long 0xff921a12
"""
ENTRIES = "on_clear", "on_step", "on_frame", "on_open", "on_window"


def build():
    """[(address, bytes)] for the client"""
    # the addresses of the entries come from the code itself: they are printed at its end, then cut off
    tail = "\n.balign 4\n" + "\n".join(f".long {name} - {CAVE:#x}" for name in ENTRIES) + "\n"
    code = smooth.assemble(SOURCE + tail, CAVE, CAVE_END - CAVE + 4 * len(ENTRIES), SYMBOLS)
    at = [CAVE + int.from_bytes(code[i:i + 4], "little") for i in range(len(code) - 4 * len(ENTRIES), len(code), 4)]
    code = code[:-4 * len(ENTRIES)]
    assert len(code) <= CAVE_END - CAVE
    clear, step, frame, opened, window = at
    call = lambda hook, target: b"\xe8" + smooth.jump(hook, target, 5)[1:]
    return [(HOOKS["clear"], call(HOOKS["clear"], clear)), (CAVE, code), (HOOKS["step"], call(HOOKS["step"], step)),
            (HOOKS["open"], smooth.jump(HOOKS["open"], opened, 8)), (HOOKS["frame"], smooth.jump(HOOKS["frame"], frame, 5)),
            (HOOKS["window"], smooth.jump(HOOKS["window"], window, 5))]


if __name__ == "__main__":  # argument: the original mb_warband_wse2_x64.exe
    original = Path(sys.argv[1]).read_bytes()
    for address, new in build():
        at = address - smooth.FILE
        print(f'\t{{{at:#x}, "{original[at:at + len(new)].hex()}", "{new.hex()}"}},')
