#!/usr/bin/env python3
"""L11c: one loading picture. Runs the bytes that files.go puts in the client on this processor, with stand-ins for the
functions of the engine, and follows the bar through the whole trip. Nothing here starts the game."""
import os, re, subprocess, sys, tempfile, unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
screen = SourceFileLoader("one_screen", str(ROOT / "tools/one_screen.py")).load_module()
coop = SourceFileLoader("coop", str(ROOT / "launcher/coop")).load_module()
GAME = Path(os.environ.get("COOP_GAME") or Path.home() / "Games/warband-coop/game")
S = screen.SYMBOLS

HARNESS = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#define MS __attribute__((ms_abi, noinline))
#define U32(a) (*(volatile uint32_t *)(uintptr_t)(a))
#define U8(a) (*(volatile uint8_t *)(uintptr_t)(a))
#define AT(a, f) do { uint8_t *p = (uint8_t *)(uintptr_t)(a); memcpy(p, "\xff\x25\0\0\0\0", 6); *(uint64_t *)(p + 6) = (uint64_t)(f); } while (0)
#define ALIGNED if ((uintptr_t)__builtin_frame_address(0) & 15) { puts("stack not aligned"); exit(2); }
static uint32_t now; static int covers, clears, removed, steps; static float width, before[4]; static char text[64];
static uint64_t vtable[128], widget[128], logo[128], popup[128], meshes[8], window[64]; static int hidden, set[4], colors;
MS void loading_open(void *); void open_back(void); void returns(void); void cleared(void);
static MS uint32_t t_time(void) { ALIGNED return now; }
static MS void t_clear(void *m) { ALIGNED clears++; }
static MS uint8_t t_step(void *w) { ALIGNED if (++steps == 8) return 1; ++*(uint32_t *)((char *)w + 0x88); return 0; }
static MS void *t_mesh(void *m, void *name) { ALIGNED if (strcmp(*(char **)((char *)name + 8), "white_plane") || *(int *)((char *)name + 0x14) != 11) exit(3); return meshes; }
static MS void *t_copy(void *m) { ALIGNED static int n; return meshes + 1 + n++ % 3; }
static MS void t_unique(void *m) { ALIGNED }
static MS void t_fit(void *m, float *lo, float *hi) { ALIGNED if (m == meshes + 3) { width = hi[0]; memcpy(before, lo, 8); memcpy(before + 2, hi, 8); } }
static MS void t_color(void *m, uint32_t c) { ALIGNED colors++; }
static MS void *t_text(void *name) { ALIGNED strcpy(text, *(char **)((char *)name + 8)); if (*(int *)((char *)name + 0x14) != (int)strlen(text)) exit(4); return name; }
static MS void t_remove(void *m, void *p) { ALIGNED if (p != popup) exit(5); removed++; }
static int waits, opened; static uint8_t loader[0x190];
static MS int t_exit(void *t, uint32_t *code) { ALIGNED if (t != (void *)7 || U8(THREAD_RUNS) || !U8(ASKED)) exit(7); *code = waits ? 0x103 : 0; return 1; }
static MS void t_sleep(uint32_t ms) { ALIGNED if (ms != 1) exit(8); waits--; }
static MS void t_window(void *g, int id) { ALIGNED opened = id; }
static MS void w_hide(void *w) { ALIGNED if (w == logo) hidden++; }
static MS void w_set(void *w, int i, void *m) { ALIGNED if (w == popup) set[i] = 1; }
static MS void w_any(void *w, void *a, void *b) { ALIGNED }
/* the frame of mbLoadingWindow::open: callee saved registers, r15 = this, 0x1b0 bytes */
__asm__(".intel_syntax noprefix\n.globl loading_open\nloading_open:\n push rbp\n push rsi\n push rdi\n push r12\n push r13\n push r14\n push r15\n push rbx\n sub rsp, 0x1b8\n"
        " mov r15, rcx\n mov rax, 0x140115f4a\n jmp rax\n.globl cleared\ncleared:\n mov rax, 0x140116180\n jmp rax\n"
        ".globl open_back\nopen_back:\n mov dword ptr [r15+0x88], 0\n add rsp, 0x1b8\n pop rbx\n pop r15\n pop r14\n pop r13\n pop r12\n pop rdi\n pop rsi\n pop rbp\n ret\n"
        ".globl returns\nreturns:\n ret\n.globl list_back\nlist_back:\n lea r10, [rsp+0x158]\n cmp r10, r11\n jne 1f\n add rsp, 0x158\n ret\n1: ud2\n"
        ".globl list_open\nlist_open:\n sub rsp, 0x158\n mov rax, 0x14015c9c9\n jmp rax\n"
        ".globl step_in\nstep_in:\n sub rsp, 0x28\n mov rax, 0x140116e1d\n jmp rax\n.globl step_out\nstep_out:\n add rsp, 0x28\n ret\n.att_syntax\n");
void list_back(void); MS void list_open(void); MS uint8_t step_in(void *); void step_out(void);
static void page(uint64_t a) {
  a &= ~0xfffull; void *p = mmap((void *)a, 0x2000, 7, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0); if (p != (void *)a) exit(6); }
int main(int c, char **v) {
  uint64_t a; FILE *f; char line[8000]; setvbuf(stdout, 0, _IONBF, 0);
  static const uint64_t pages[] = {PAGES}; for (unsigned i = 0; i < sizeof pages / 8; i++) page(pages[i]);
  f = fopen(v[1], "r");
  while (fscanf(f, "%lx %7999s", &a, line) == 2) for (int i = 0; line[i]; i += 2) { unsigned b; sscanf(line + i, "%2x", &b); U8(a + i / 2) = b; }
  /* what follows the two call sites */
  AT(0x140115f4f, cleared); AT(0x140116e22, step_out);
  AT(OPEN_BACK, open_back); AT(FRAME_BACK, returns); AT(LIST_BACK, list_back); AT(LOADING_OPEN, loading_open); AT(CLEAR, t_clear);
  AT(DO_STEP, t_step); AT(TRY_GET_MESH, t_mesh); AT(GET_COPY, t_copy); AT(UNIQUE, t_unique); AT(FIT, t_fit); AT(COLOR, t_color);
  AT(GET_TEXT, t_text); AT(REMOVE_POPUP, t_remove); *(uint64_t *)TIME = (uint64_t)t_time; *(uint64_t *)LOADING = (uint64_t)window;
  AT(WINDOW_BACK, t_window); *(uint64_t *)EXIT_CODE = (uint64_t)t_exit; *(uint64_t *)SLEEP = (uint64_t)t_sleep;
  *(uint64_t *)ENGINE_LOADING = (uint64_t)loader;
  strcpy((char *)WHITE, "white_plane"); strcpy((char *)CONNECTING, "ui_connecting_to_server");
  for (int i = 0; i < 128; i++) vtable[i] = (uint64_t)w_any;
  vtable[0x1b8 / 8] = (uint64_t)w_hide; vtable[0x130 / 8] = (uint64_t)w_set;
  widget[0] = logo[0] = popup[0] = (uint64_t)vtable;
  window[0x68 / 8] = (uint64_t)popup; window[0x70 / 8] = (uint64_t)widget; window[0x80 / 8] = (uint64_t)logo;
  void (__attribute__((ms_abi)) *frame)(void *, float) = (void *)0x14015c9f0;
  /* commands: o time pending state = open the list; f ... = its frame; L = the real loading window; s = its frame */
  char k; unsigned t, p, s;
  while (scanf(" %c %u %u %u", &k, &t, &p, &s) == 4) {
    if (k == 'w') {  /* w window mode asked(1)+again(2) = a window is opened */
      U32(GAME_MODE) = p; U8(ASKED) = s & 1; U8(AGAIN) = s >> 1; U8(THREAD_RUNS) = 1; *(uint64_t *)THREAD = t == 22 ? 0 : 7; waits = 3; opened = 0;
      memset(loader, 9, sizeof loader); ((void (__attribute__((ms_abi)) *)(void *, int))0x1400f50a0)(0, t);
      printf("%d %d %d %d 0 %d 0 0000 -\n", opened, *(int *)(loader + 8), *(int *)(loader + 0x188), waits, U8(ASKED)); continue; }
    now = t; U8(PENDING) = p; U32(NET_STATE) = s; int r = 0;
    if (k == 'o') list_open(); else if (k == 'f') frame(window, 1); else if (k == 'L') loading_open(window); else r = step_in(window);
    printf("%u %d %d %d %.4f %d %d %d%d%d%d %s\n", U32(PHASE), clears, removed, colors / 3, width, r, hidden, set[0], set[1], set[2], set[3], text);
  }
}
"""


def thousandths(width):
    return round((width - 0.096) / 0.808 * 1000)


class OneScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        folder = Path(cls.tmp.name)
        places = {a & ~0xFFF for a in S.values()} | {a & ~0xFFF for a in screen.HOOKS.values()}
        source = HARNESS.replace("PAGES}", ",".join(hex(p) for p in sorted(places)) + "}")
        (folder / "h.c").write_text("".join(f"#define {k.upper()} {v:#x}ull\n" for k, v in S.items()) + source)
        (folder / "code").write_text("".join(f"{a:x} {b.hex()}\n" for a, b in screen.build()))
        subprocess.run(["gcc", "-O1", "-w", "-fno-omit-frame-pointer", "-no-pie", "-o", folder / "h", folder / "h.c"], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def play(self, *steps):
        """[(phase, clears, removed, covers built, bar, result, logos hidden, meshes set, text)]"""
        text = "\n".join(" ".join(map(str, s)) for s in steps)
        run = subprocess.run([self.tmp.name + "/h", self.tmp.name + "/code"], input=text, capture_output=True, text=True)
        self.assertEqual(0, run.returncode, run.stdout[-300:])
        rows = [line.split() for line in run.stdout.splitlines()]
        self.assertEqual(len(steps), len(rows))
        return [(*map(int, r[:4]), thousandths(float(r[4])), int(r[5]), int(r[6]), r[7], (r + [""])[8]) for r in rows]

    def test_covered_from_the_first_frame_until_the_engine_loads(self):
        rows = self.play(("o", 1000, 1, 0), ("f", 1016, 1, 5), ("f", 1500, 1, 5), ("f", 1516, 0, 0), ("f", 1600, 0, 1), ("f", 2500, 0, 2),
                         ("f", 3000, 0, 7), ("f", 3500, 0, 8), ("L", 3516, 0, 8), *[("s", 3600 + i, 0, 8) for i in range(8)])
        self.assertEqual([1] * 8, [r[0] for r in rows[:8]])
        self.assertEqual({0}, {r[2] for r in rows})                         # the cover is never taken away
        self.assertEqual([0] * 8 + [1], [r[1] for r in rows[:9]])           # only the real window wipes what was there
        self.assertEqual(("0111", "ui_connecting_to_server"), rows[0][7:])
        self.assertEqual(2, rows[-1][6])                                    # no logo, on the cover and on the real window
        self.assertEqual([0] * 7 + [1], [r[5] for r in rows[9:]])           # the answer of doStep comes through
        bar = [r[4] for r in rows[:8]] + [r[4] for r in rows[9:]]
        self.assertEqual(sorted(bar), bar)
        self.assertTrue(500 < bar[0] < bar[7] < screen.LOAD < bar[-1] < 930, bar)

    def test_the_list_comes_back_when_connecting_fails(self):
        rows = self.play(("o", 0, 1, 0), ("f", 900, 0, 7), ("f", 1500, 0, 0), ("f", 1601, 0, 0), ("f", 1700, 0, 0), ("f", 1800, 0, 4), ("f", 1900, 1, 0))
        self.assertEqual([1, 1, 1, 2, 0, 0, 1], [r[0] for r in rows])       # and a second try is covered again
        self.assertEqual([0, 0, 0, 1, 1, 1, 1], [r[2] for r in rows])

    def test_the_list_comes_back_when_nobody_answers(self):
        rows = self.play(("o", 5, 1, 0), *[("f", 5 + t, 1, 5) for t in range(500, 17000, 500)])
        self.assertEqual(1, rows[-1][2])
        self.assertEqual(15500, 500 * [r[2] for r in rows].index(1))
        self.assertEqual(1, rows[-1][3])                                    # not covered again while it still waits

    def test_the_list_opened_by_hand_is_not_covered(self):
        rows = self.play(("o", 0, 0, 0), *[("f", 100 * i, 0, state) for i, state in enumerate((3, 4, 5, 5, 0), 1)])
        self.assertEqual({(0, 0)}, {(r[0], r[3]) for r in rows})

    def test_clock_that_starts_again(self):
        rows = self.play(("o", 2**32 - 500, 1, 0), ("f", 400, 1, 5), ("f", 900, 0, 7))
        self.assertEqual([1, 1, 1], [r[0] for r in rows])

    def test_a_window_that_closes_goes_straight_to_the_connecting(self):
        untouched = 0x09090909
        go = lambda *step: (lambda r: (*r[:4], r[5]))(self.play(("w", *step))[0])
        for window in 6, 12, 18:                                            # the map, a talk, a menu: never opened, never drawn
            self.assertEqual((3, 4, 0, 0, 0), go(window, 4, 1))             # after the thread of the old connection has ended
        self.assertEqual((3, 6, 0, 0, 0), go(6, 4, 3))                      # back from the battle
        self.assertEqual((3, 4, 0, 3, 0), go(22, 4, 1))                     # no thread to wait for
        for window, mode, asked in (6, 4, 0), (22, 4, 0), (6, 1, 1), (3, 4, 1), (7, 4, 1), (10, 4, 1), (11, 4, 1), (26, 4, 1), (37, 4, 1):
            self.assertEqual((window, untouched, untouched, 3, asked), go(window, mode, asked))

    def test_files_go_has_these_bytes(self):
        changes = {offset: new for offset, _, new in coop.patch_tables()[0][4]}
        for address, new in screen.build():
            self.assertEqual(new, changes.get(address - screen.smooth.FILE), hex(address))

    def test_all_patches_on_the_original(self):
        name, _, before, after, changes = coop.patch_tables()[0]
        if not (GAME / name).exists():
            self.skipTest("no original client on this computer")
        data = (GAME / name).read_bytes()
        self.assertEqual(after, coop.sha256(coop.patched(data, name, before, after, changes)))


class Bar(unittest.TestCase):
    """The parts of the bar in the module follow one another and those of the engine."""

    def test_parts_never_go_back(self):
        text = (ROOT / "mod/module_system/module_coop_constants.py").read_text()
        c = {k: int(v) for k, v in re.findall(r"^(coop_bar_\w+)\s*=\s*(\d+)", text, re.M)}
        bar = lambda start, room, half, ms: start + room * ms // (ms + half)     # as in prsnt_coop_loading
        trip = [bar(c["coop_bar_before"], c["coop_bar_before_room"], c["coop_bar_before_half_ms"], ms) for ms in range(0, 20001, 50)]
        trip += [screen.CONNECT + screen.CONNECT_ROOM * ms // (ms + 1000) for ms in range(0, 15001, 50)]
        trip += [screen.LOAD + screen.LOAD_STEP * i for i in range(8)]
        trip += [bar(c["coop_bar_after"], c["coop_bar_after_room"], c["coop_bar_after_half_ms"], ms) for ms in range(0, 60001, 50)]
        self.assertEqual(sorted(trip), trip)
        self.assertTrue(0 < trip[0] and trip[-1] <= 1000)


if __name__ == "__main__":
    unittest.main()
