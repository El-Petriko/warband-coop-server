#!/usr/bin/env python3
"""The bytes that files.go puts in the client to smooth the party icons, run on this processor, without the game.
With --table: what the player would see for several values of T."""
import ctypes, itertools, math, mmap, random, struct, subprocess, sys, tempfile, unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
smooth = SourceFileLoader("map_smoothing", str(ROOT / "tools/map_smoothing.py")).load_module()
coop = SourceFileLoader("coop", str(ROOT / "launcher/coop")).load_module()

# Loads every register from `regs`, jumps to the place in frameMove and writes the registers back when the code returns.
GPR = "rax rbx rcx rdx rsi rdi rbp r8 r9 r10 r11 r12 r13 r14 r15".split()
TRAMPOLINE = ".intel_syntax noprefix\n.text\n.globl run\nrun:\n" + "\n".join(
    [f"push {r}" for r in ("rbx", "rbp", "r12", "r13", "r14", "r15")] + ["mov [rip+stack], rsp"]
    + [f"movups xmm{i}, [rip+regs+{128 + 16 * i}]" for i in range(16)] + [f"mov {r}, [rip+regs+{8 * i}]" for i, r in enumerate(GPR)]
    + [f"jmp [rip+entry]", ".globl back", "back:"]
    + [f"mov [rip+regs+{8 * i}], {r}" for i, r in enumerate(GPR)] + ["mov [rip+regs+120], rsp"]
    + [f"movups [rip+regs+{128 + 16 * i}], xmm{i}" for i in range(16)] + ["mov rsp, [rip+stack]"]
    + [f"pop {r}" for r in ("r15", "r14", "r13", "r12", "rbp", "rbx")] + ["ret"]) + f"""
.data
.balign 16
.globl regs
regs: .fill 384, 1, 0
.globl stack
stack: .quad 0
entry: .quad {smooth.HOOK:#x}
.section .note.GNU-stack,"",@progbits
"""
SCALE = 0.25


class Client:
    """Memory at the addresses of the game, with the given bytes in it."""

    def __init__(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib = Path(tmp, "run.so")
            subprocess.run(["gcc", "-shared", "-Wl,-Bsymbolic", "-x", "assembler", "-", "-o", lib], input=TRAMPOLINE, text=True, check=True)
            self.lib = ctypes.CDLL(str(lib))
        self.regs = (ctypes.c_char * 384).in_dll(self.lib, "regs")
        self.stack = ctypes.c_uint64.in_dll(self.lib, "stack")
        libc = ctypes.CDLL(None, use_errno=True)
        libc.mmap.restype = ctypes.c_void_p
        libc.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
        for page in {a & ~0xFFF for a in (smooth.HOOK, smooth.CAVE, *smooth.SYMBOLS.values())}:
            got = libc.mmap(page, 4096, mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC,
                            mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS | 0x100000, -1, 0)  # MAP_FIXED_NOREPLACE
            assert got == page, (hex(page), ctypes.get_errno())
        self.party, self.icon = ctypes.create_string_buffer(0x200), ctypes.create_string_buffer(0x200)
        back = ctypes.cast(self.lib.back, ctypes.c_void_p).value
        ctypes.memmove(smooth.BACK, b"\xff\x25\0\0\0\0" + struct.pack("<Q", back), 14)
        ctypes.memmove(smooth.SYMBOLS["one"], struct.pack("<f", 1), 4)
        self.scale(SCALE)

    def scale(self, value):
        ctypes.memmove(smooth.SYMBOLS["time_scale"], struct.pack("<f", value), 4)

    def load(self, hook, cave):
        ctypes.memmove(smooth.HOOK, hook, 7)
        ctypes.memmove(smooth.CAVE, cave.ljust(smooth.ROOM, b"\0"), smooth.ROOM)

    def frame(self, received, drawn, seconds, state=4, check=False):
        """The position drawn after one frame."""
        self.party[0xA8:0xB8], self.icon[0x90:0xA0] = struct.pack("<4f", *received), struct.pack("<4f", *drawn)
        ctypes.memmove(smooth.SYMBOLS["state"], struct.pack("<i", state), 4)
        gpr = [0x1111111111111111 * (i % 15 + 1) for i in range(15)]
        gpr[GPR.index("rdi")], gpr[GPR.index("rax")] = ctypes.addressof(self.party), ctypes.addressof(self.icon)
        xmm = [struct.pack("<4f", *(100 * i + j for j in range(4))) for i in range(16)]
        xmm[13] = struct.pack("<4f", seconds * SCALE, 7, 8, 9)
        before = struct.pack("<16Q", *gpr, 0) + b"".join(xmm)
        self.regs[:] = before
        self.lib.run()
        after = bytes(self.regs)
        if check:
            assert after[:120] == before[:120], "a general register was changed"
            assert after[120:128] == struct.pack("<Q", self.stack.value), "the stack pointer was changed"
            assert after[128 + 96:] == before[128 + 96:], "xmm6-xmm15 were changed"
        return struct.unpack("<4f", after[128 + 32:128 + 48])


def walk(client, speed, fps, seconds=6.0, stop=4.0, seed=1):
    """A party walks along x until `stop`; messages come 33 or 50 ms apart. [(time, true x, received x, drawn x)] per frame."""
    rnd, messages, t = random.Random(seed), [], 0.0
    while t < seconds:
        messages.append((t, speed * min(t, stop)))
        t += rnd.choice((2, 3)) / 60
    out, now, drawn, next_message, received = [], 0.0, (0, 0, 0, 1), 0, 0.0
    while now < seconds:
        dt = rnd.uniform(0.9, 1.1) / fps
        now += dt
        while next_message < len(messages) and messages[next_message][0] <= now:
            received = messages[next_message][1]
            next_message += 1
        drawn = client.frame((received, 0, 0, 1), drawn, dt)
        out.append((now, speed * min(now, stop), received, drawn[0]))
    return out


def seen(frames, speed, fps, stop=4.0):
    """(share of frames without movement, biggest step / even step, delay in ms after the received position, ms of sliding after the stop)"""
    moving = [f for f in frames if 1 < f[0] < stop]
    steps = [(b[3] - a[3]) * fps / speed for a, b in itertools.pairwise(moving)]
    delay = sum(f[2] - f[3] for f in moving) / len(moving) / speed * 1000
    end = next(f[0] for f in frames if f[2] >= speed * stop - 1e-4)
    rest = next(f[0] for f in frames if f[0] >= end and f[2] - f[3] < 0.02)
    return sum(s < 0.05 for s in steps) / len(steps), max(steps), delay, (rest - end) * 1000


client = Client()
CHANGES = {offset: (old, new) for offset, old, new in coop.patch_tables()[0][4]}
CAVE_AT = smooth.CAVE - smooth.FILE


class MapSmoothing(unittest.TestCase):
    def setUp(self):
        self.hook = CHANGES.get(smooth.HOOK - smooth.FILE, (0, bytes.fromhex(smooth.OLD_HOOK)))[1]
        self.cave = CHANGES.get(CAVE_AT, (0, b""))[1]
        client.scale(SCALE)
        client.load(self.hook, self.cave)

    def near(self, got, want):
        for a, b in zip(got, want, strict=True):
            self.assertAlmostEqual(a, b, places=4)

    def test_files_go_has_the_code_of_the_tool(self):
        self.assertEqual((self.hook, self.cave), smooth.build())
        size = bytearray(bytes.fromhex("05495100"))
        old, new = CHANGES[0x250]
        self.assertEqual(size[:len(old)], old)
        size[:len(new)] = new
        self.assertGreaterEqual(0x140001000 + int.from_bytes(size, "little"), smooth.CAVE + len(self.cave))

    def test_one_frame(self):
        received, drawn = (10.4, 20.8, 3.2, 1), (10, 20, 3, 1)
        k = 0.016 / smooth.T
        self.near(client.frame(received, drawn, 0.016, check=True), [d + (r - d) * k for r, d in zip(received, drawn)])
        for seconds, want in ((0, drawn), (-0.5, drawn), (smooth.T * 1.01, received), (1e30, received), (math.inf, received), (math.nan, received)):
            with self.subTest(seconds=seconds):
                self.near(client.frame(received, drawn, seconds, check=True), want)

    def test_drawn_at_once(self):
        received, drawn = (10.4, 20.8, 3.2, 1), (10, 20, 3, 1)
        for state in (0, 1, 2, 3, 5, -1):
            self.near(client.frame(received, drawn, 0.016, state, check=True), received)
        for axis in range(3):  # a teleport, along each axis
            far = list(drawn)
            far[axis] += smooth.LIMIT * 1.01
            self.near(client.frame(far, drawn, 0.016, check=True), far)
            far[axis] = drawn[axis] - smooth.LIMIT * 0.99
            self.assertNotAlmostEqual(client.frame(far, drawn, 0.016, check=True)[axis], far[axis], places=2)
        for broken in (math.nan, math.inf):  # an icon must not stay lost
            self.near(client.frame(received, (broken, 20, 3, 1), 0.016, check=True), received)
        client.scale(0)
        self.near(client.frame(received, drawn, 0, check=True), received)

    def test_walk(self):
        for speed, fps in itertools.product((0.5, 1.5, 3.8), (60, 75, 90)):
            with self.subTest(speed=speed, fps=fps):
                still, biggest, delay, slide = seen(walk(client, speed, fps), speed, fps)
                self.assertEqual(still, 0)
                self.assertLess(biggest, 1.8)
                self.assertLess(delay, 100)
                self.assertLess(slide, 400)


def table():
    original = bytes.fromhex(smooth.OLD_HOOK), b""
    print("T ms | fps | speed | frames without movement | biggest step | delay ms | slide ms")
    for t in (None, 0.05, 0.065, 0.08, 0.1, 0.12, 0.15):
        client.load(*(smooth.build(t=t) if t else original))
        for fps, speed in ((60, 1.5), (90, 1.5), (90, 3.8)):
            still, biggest, delay, slide = seen(walk(client, speed, fps), speed, fps)
            print(f"{t * 1000 if t else 0:4.0f} | {fps} | {speed} | {still:4.0%} | {biggest:4.2f} | {delay:4.0f} | {slide:4.0f}")


if __name__ == "__main__":
    table() if "--table" in sys.argv else unittest.main()
