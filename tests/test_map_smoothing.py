#!/usr/bin/env python3
"""The bytes that files.go puts in the client to smooth the party icons, run on this processor, without the game.
With --table: what the player would see for several values of T, and how fast his party turns after a click."""
import ctypes, itertools, math, mmap, random, struct, subprocess, sys, tempfile, unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
smooth = SourceFileLoader("map_smoothing", str(ROOT / "tools/map_smoothing.py")).load_module()
contact = SourceFileLoader("contact_distance", str(ROOT / "tools/contact_distance.py")).load_module()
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
.globl entry
entry: .quad 0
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
        self.stack, self.entry = (ctypes.c_uint64.in_dll(self.lib, name) for name in ("stack", "entry"))
        libc = ctypes.CDLL(None, use_errno=True)
        libc.mmap.restype = ctypes.c_void_p
        libc.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
        for page in {a & ~0xFFF for a in (smooth.HOOK, smooth.CAVE, *smooth.SYMBOLS.values(), smooth.CLICK_HOOK, smooth.CLICK_SYMBOLS["players"],
                                               smooth.OWN_HOOK, smooth.OWN_CAVE, smooth.KEY_HOOK, smooth.KEY_CAVE,
                                               smooth.KEY_SEND, contact.HOOK)}:
            got = libc.mmap(page, 4096, mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC,
                            mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS | 0x100000, -1, 0)  # MAP_FIXED_NOREPLACE
            assert got == page, (hex(page), ctypes.get_errno())
        self.party, self.icon = ctypes.create_string_buffer(0x200), ctypes.create_string_buffer(0x200)
        self.game, self.player = ctypes.create_string_buffer(0x420), ctypes.create_string_buffer(0x408)
        ctypes.memmove(smooth.SYMBOLS["game"], struct.pack("<Q", ctypes.addressof(self.game)), 8)
        ctypes.memmove(smooth.CLICK_SYMBOLS["players"], struct.pack("<Q", ctypes.addressof(self.player)), 8)
        back = ctypes.cast(self.lib.back, ctypes.c_void_p).value
        for place in (smooth.BACK, smooth.CLICK_BACK, smooth.OWN_BACK, smooth.KEY_SEND, contact.BACK):
            ctypes.memmove(place, b"\xff\x25\0\0\0\0" + struct.pack("<Q", back), 14)
        ctypes.memmove(smooth.SYMBOLS["one"], struct.pack("<f", 1), 4)
        self.scale(SCALE)

    def scale(self, value):
        ctypes.memmove(smooth.SYMBOLS["time_scale"], struct.pack("<f", value), 4)

    def load(self, hook, cave):
        ctypes.memmove(smooth.HOOK, hook, 7)
        ctypes.memmove(smooth.CAVE, cave.ljust(smooth.ROOM, b"\0"), smooth.ROOM)

    def frame(self, received, drawn, seconds, state=4, check=False, own=False):
        """The position drawn after one frame."""
        self.party[0xA8:0xB8], self.icon[0x90:0xA0] = struct.pack("<4f", *received), struct.pack("<4f", *drawn)
        ctypes.memmove(smooth.SYMBOLS["state"], struct.pack("<i", state), 4)
        self.party[0xC:0x10], self.game[0x418:0x41C] = struct.pack("<i", 77), struct.pack("<i", 77 if own else 78)
        self.entry.value = smooth.HOOK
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


# How the messages about one party leave the server: turns of the server (60 a second) between them.
OLD, NEW = (2, 3), (2,)


def walk(client, speed, fps, seconds=6.0, stop=4.0, seed=1, gaps=OLD, own=False, click=None, wait=0.0):
    """A party walks along x until `stop`. [(time, received x, drawn x)] per frame. With `click`: from the first turn of the
    server after `click` + `wait` seconds it walks back."""
    rnd = random.Random(seed)
    messages, x, tick, due = [], 0.0, rnd.random() / 60, 0
    while tick < seconds:
        if tick < stop:
            x += speed / 60 * (-1 if click is not None and tick >= click + wait else 1)
        if due == 0:
            messages.append((tick, x))
            due = rnd.choice(gaps)
        due -= 1
        tick += 1 / 60
    out, now, drawn, next_message, received = [], 0.0, (0, 0, 0, 1), 0, 0.0
    while now < seconds:
        dt = rnd.uniform(0.9, 1.1) / fps
        now += dt
        drawn = client.frame((received, 0, 0, 1), drawn, dt, own=own)
        out.append((now, received, drawn[0]))
        while next_message < len(messages) and messages[next_message][0] <= now:  # read after the parties are drawn
            received = messages[next_message][1]
            next_message += 1
    return out


def turn(client, gaps, own, wait, speed=1.5, fps=90, tries=100, line=0.0):
    """The player sends his party back the way it came. (mean, max) ms from the click to the first step back, (mean, max) ms to 90%
    of the speed. `wait`: the longest time an order waits in the client. `line`: seconds to the server and back."""
    rnd, first, full = random.Random(5), [], []
    for seed in range(tries):
        click = 2 + rnd.random() / 5
        frames = walk(client, speed, fps, 4.0, 4.0, seed, gaps, own, click, rnd.random() * (1 / fps + wait) + line)
        steps = [(b[0], (b[2] - a[2]) * fps / speed) for a, b in itertools.pairwise(frames) if b[0] > click]
        first.append(next(t for t, step in steps if step < -0.05) - click)
        full.append(next(steps[i][0] for i in range(len(steps)) if sum(step for _, step in steps[i:i + 9]) <= -0.9 * 9) - click)
    return tuple(f(values) * 1000 for values in (first, full) for f in (lambda v: sum(v) / len(v), max))


def seen(frames, speed, fps, stop=4.0):
    """(share of frames without movement, biggest step / even step, delay in ms after the received position, ms of sliding after the stop)"""
    moving = [f for f in frames if 1 < f[0] < stop]
    steps = [(b[2] - a[2]) * fps / speed for a, b in itertools.pairwise(moving)]
    delay = sum(f[1] - f[2] for f in moving) / len(moving) / speed * 1000
    last = frames[-1][1]
    end = next(f[0] for f in frames if f[1] >= last - 1e-4)
    rest = next(f[0] for f in frames if f[0] >= end and f[1] - f[2] < 0.02)
    return sum(s < 0.05 for s in steps) / len(steps), max(steps), delay, (rest - end) * 1000


client = Client()
CHANGES, SERVER = ({offset: (old, new) for offset, old, new in table[4]} for table in coop.patch_tables()[:2])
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
        for changes, hook, cave, old, code in ((CHANGES, smooth.CLICK_HOOK, smooth.CLICK_CAVE, smooth.OLD_CLICK, smooth.build_click()),
                                               (SERVER, smooth.OWN_HOOK, smooth.OWN_CAVE, smooth.OLD_OWN, smooth.build_own())):
            self.assertEqual(changes.get(hook - smooth.FILE), (bytes.fromhex(old), code[0]))
            self.assertEqual(changes.get(cave - smooth.FILE), (bytes(len(code[1])), code[1]))
        hook, code = smooth.build_key()
        self.assertEqual(CHANGES.get(smooth.KEY_HOOK - smooth.FILE), (bytes.fromhex(smooth.OLD_KEY), hook))
        self.assertEqual(CHANGES.get(smooth.KEY_CAVE - smooth.FILE), (b"\xcc" * len(code), code))  # padding between two functions
        size = bytearray(bytes.fromhex("05495100"))
        old, new = CHANGES[0x250]
        self.assertEqual(size[:len(old)], old)
        size[:len(new)] = new
        self.assertGreaterEqual(0x140001000 + int.from_bytes(size, "little"), smooth.CLICK_CAVE + len(smooth.build_click()[1]))

    def test_one_frame(self):
        received, drawn = (10.4, 20.8, 3.2, 1), (10, 20, 3, 1)
        k = 0.016 / smooth.T
        self.near(client.frame(received, drawn, 0.016, check=True), [d + (r - d) * k for r, d in zip(received, drawn)])
        for seconds, want in ((0, drawn), (-0.5, drawn), (smooth.T * 1.01, received), (1e30, received), (math.inf, received), (math.nan, received)):
            with self.subTest(seconds=seconds):
                self.near(client.frame(received, drawn, seconds, check=True), want)

    def test_own_party_follows_faster(self):
        received, drawn = (10.4, 20.8, 3.2, 1), (10, 20, 3, 1)
        k = 0.016 / smooth.T_OWN
        self.near(client.frame(received, drawn, 0.016, check=True, own=True), [d + (r - d) * k for r, d in zip(received, drawn)])
        self.near(client.frame(received, drawn, smooth.T_OWN * 1.01, check=True, own=True), received)

    def put(self, changes, hook, cave):
        for place, size in ((hook, 23 if hook == smooth.OWN_HOOK else 5), (cave, 0)):
            code = changes[place - smooth.FILE][1]
            assert len(code) >= size
            ctypes.memmove(place, code, len(code))
        client.entry.value = hook

    def test_order_leaves_at_once(self):
        self.put(CHANGES, smooth.CLICK_HOOK, smooth.CLICK_CAVE)
        client.player[0x3C0:0x3C8] = struct.pack("<d", 12345.678)
        client.regs[:] = bytes(384)
        client.lib.run()
        self.assertLess(abs(struct.unpack("<d", client.player[0x3C0:0x3C8])[0]), 1e-9)
        after = struct.unpack("<16Q", bytes(client.regs)[:128])
        self.assertEqual((after[0], after[15]), (client.stack.value, client.stack.value - 16))  # rax = old rsp, two pushes

    def test_key_leaves_at_once(self):
        """The call that sends a message of the module to the server: the server player is in rcx."""
        for place, old in ((smooth.KEY_CAVE, b""), (smooth.KEY_HOOK, bytes.fromhex(smooth.OLD_KEY))):
            code = CHANGES.get(place - smooth.FILE, (0, old))[1]
            ctypes.memmove(place, code, len(code))
        client.entry.value = smooth.KEY_HOOK
        client.player[0x3C0:0x3C8] = struct.pack("<d", 12345.678)
        regs = [0x1111111111111111 * (i % 15 + 1) for i in range(15)] + [0] * 33
        regs[GPR.index("rcx")] = ctypes.addressof(client.player)
        client.regs[:] = before = struct.pack("<48Q", *regs)
        client.lib.run()
        self.assertLess(abs(struct.unpack("<d", client.player[0x3C0:0x3C8])[0]), 1e-9)
        after = bytes(client.regs)
        self.assertEqual(after[:120] + after[128:], before[:120] + before[128:])  # sendEvent gets what the game gave it
        self.assertEqual(struct.unpack("<Q", after[120:128])[0], client.stack.value - 8)  # it returns behind the call
        self.assertEqual(ctypes.c_uint64.from_address(client.stack.value - 8).value, smooth.KEY_HOOK + 5)

    def test_own_party_is_first_in_the_packet(self):
        self.put(SERVER, smooth.OWN_HOOK, smooth.OWN_CAVE)
        client.player[0x404:0x408] = struct.pack("<i", 77)
        for party, want in ((77, 1e9), (78, 1.0)):
            regs = [0] * 48
            regs[GPR.index("rbx")], regs[GPR.index("rdi")] = ctypes.addressof(client.player), party
            client.regs[:] = struct.pack("<48Q", *regs)
            client.lib.run()
            self.assertEqual(struct.unpack("<f", bytes(client.regs)[128:132])[0], want)
            self.assertEqual(struct.unpack("<f", client.player[0x3EC:0x3F0])[0], want)

    def test_how_near_two_parties_meet(self):
        self.assertEqual(SERVER.get(contact.HOOK - smooth.FILE), (bytes.fromhex(contact.OLD), contact.build()[0]))
        self.assertEqual(SERVER.get(contact.CAVE - smooth.FILE)[1], contact.build()[1])
        self.put(SERVER, contact.HOOK, contact.CAVE)
        rider, goal = ctypes.create_string_buffer(0x57F0), ctypes.create_string_buffer(0x57F0)
        # number of the player (1 = nobody), flags of the goal
        for a, b, flags, want in ((1, 1, 0, 0.30), (0, 1, 0, 0.22), (1, 2, 0, 0.22), (2, 3, 0, 0.22), (2, 1, 0x400, 0.30), (1, 1, 0x400, 0.30)):
            for party, number, bits in ((rider, a, 0), (goal, b, flags)):
                party[0x110:0x114], party[0x57E8:0x57EC], party[0x158:0x15C] = struct.pack("<f", 0.15), struct.pack("<i", number), struct.pack("<I", bits)
            regs = [0] * 48
            regs[GPR.index("rdi")], regs[GPR.index("rsi")] = ctypes.addressof(rider), ctypes.addressof(goal)
            client.regs[:] = struct.pack("<48Q", *regs)
            client.lib.run()
            self.assertAlmostEqual(struct.unpack("<f", bytes(client.regs)[128:132])[0], want, places=4)
        self.assertGreater(contact.NEAR, 0.15 * 1.2 + 0.03)  # nearer than 0.18 the engine does not let him ride

    def test_two_turns_between_packets(self):
        """The constant that the server now reads for the shortest time between packets is 0.025 s, which is in the original file."""
        old, new = SERVER[0xD484F]
        self.assertEqual([0x1400D5453 + int.from_bytes(b, "little") for b in (old, new)], [0x1402FBA30, 0x1402FBA28])

    def test_turn(self):
        first, first_max, full, full_max = turn(client, NEW, True, 0)
        self.assertLess(first, 75)
        self.assertLess(full, 180)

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
        for own, speed, fps in itertools.product((False, True), (0.5, 1.5, 3.8, 15, 38), (60, 75, 90)):  # the last two: far faster than the game goes
            with self.subTest(own=own, speed=speed, fps=fps):
                still, biggest, delay, slide = seen(walk(client, speed, fps, gaps=NEW, own=own), speed, fps)
                self.assertEqual(still, 0)
                self.assertLess(biggest, 1.6)
                self.assertLess(delay, 110)
                self.assertLess(slide, 400 if speed < 10 else 500)


def table():
    original = bytes.fromhex(smooth.OLD_HOOK), b""
    print("T ms | fps | speed | frames without movement | biggest step | delay ms | slide ms")
    for t in (None, 0.05, 0.065, 0.08, 0.1, 0.12, 0.15):
        client.load(*(smooth.build(t=t) if t else original))
        for fps, speed in ((60, 1.5), (90, 1.5), (90, 3.8)):
            still, biggest, delay, slide = seen(walk(client, speed, fps), speed, fps)
            print(f"{t * 1000 if t else 0:4.0f} | {fps} | {speed} | {still:4.0%} | {biggest:4.2f} | {delay:4.0f} | {slide:4.0f}")
    print("\nThe player sends his party the opposite way (90 fps, 1.5 units/s)")
    print("case | first step back ms, mean/max | 90% of the speed ms, mean/max | frames without movement on a straight walk | biggest step")
    for name, gaps, own, t_own, wait, line in (
            ("before, in every packet", OLD, False, 0.1, 1 / 30, 0), ("before, in every 2nd packet", (4, 5, 6), False, 0.1, 1 / 30, 0),
            ("before, in every 3rd packet", (6, 7, 8, 9), False, 0.1, 1 / 30, 0),
            ("+ order at once", OLD, False, 0.1, 0, 0), ("+ even packets", NEW, False, 0.1, 0, 0),
            *((f"+ T own {t}", NEW, True, t, 0, 0) for t in (0.05, 0.06, 0.07, 0.08)), ("a packet every turn, T own 0.05", (1,), True, 0.05, 0, 0),
            ("before, friend at 80 ms", OLD, False, 0.1, 1 / 30, 0.08), ("after, friend at 80 ms", NEW, True, smooth.T_OWN, 0, 0.08)):
        client.load(*smooth.build(t_own=t_own))
        first, first_max, full, full_max = turn(client, gaps, own, wait, line=line)
        straight = [seen(walk(client, speed, fps, gaps=gaps, own=own, seed=seed), speed, fps) for speed in (1.5, 3.8) for fps in (60, 90) for seed in range(4)]
        print(f"{name} | {first:.0f}/{first_max:.0f} | {full:.0f}/{full_max:.0f} | {max(x[0] for x in straight):.0%} | {max(x[1] for x in straight):.2f}")


if __name__ == "__main__":
    table() if "--table" in sys.argv else unittest.main()
