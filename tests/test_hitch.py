#!/usr/bin/env python3
"""The combat stutter log of lua/main.lua: what is written, when, and that a quiet fight still leaves a summary."""
import re, subprocess, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "mod/module_files/lua/main.lua"
# The clock starts 0.4 s into a second; io.open keeps the text and counts how often a file is opened.
HEAD = """
local real_print, real_date = print, os.date
print = function() end
now, opened, out = 5000, 0, {}
os.time = function() return 1800000000 + math.floor((now - 5000 + 400) / 1000) end
os.date = function(f, t) return real_date("!" .. f, t or os.time()) end
io.open = function(path, mode)
  if mode == "rb" then return nil end
  opened = opened + 1
  return {write = function(_, s) out[#out + 1] = s; return true end, close = function() end}
end
dofile(arg[1])
PACE = "[COOP-PACE] mission ms=1 app ms=2 walking=3 mean=4 top=5"
LINK = "[COOP-LINK] stage=115 conn=3 slot=-1 bid=0 gen=0 kind=0 t ms=9 code=0"
-- a man at 500 cm/s, 16 ms per frame; pull = cm he is moved besides, per frame
x = 0
function walk(frames, pull, ms)
  for _ = 1, frames do
    now = now + (ms or 16); x = x + 500 * (ms or 16) / 1000 + (pull or 0)
    coop_hitch_frame(now, 7, math.floor(x), 0, 0, 500) -- the axes of the speed do not matter
  end
end
function tick(ms, poll) now = now + ms; coop_hitch_tick(now, now + (poll or 0)) end
"""


def lua(body):
    done = subprocess.run(["lua5.1", "-", str(MAIN)], input=HEAD + body + "\nreal_print(opened)\nio.stdout:write(table.concat(out))",
                          capture_output=True, text=True, timeout=20)
    assert done.returncode == 0, done.stderr
    opened, _, text = done.stdout.partition("\n")
    return int(opened), [line for line in text.splitlines() if "[COOP-HITCH]" in line]


class Hitch(unittest.TestCase):
    def test_an_order_key_is_written_at_once_and_leaves_the_stutter_measure_alone(self):
        body = """walk(100); assert(coop_metric_write(-1, "[COOP-KEY] t ms=9 key=1 down=0 order=-1 menu=1 classes=511 ctrl=0 window=0") == 1)
                  assert(#out == 1 and out[1]:find("t_ms=9 key=1", 1, true)); walk(100); coop_metric_write(-1, LINK)"""
        _, rows = lua(body)
        self.assertEqual(1, len(rows))
        self.assertRegex(rows[0], r"kind=sum n=(199|200) ")

    def test_the_lines_of_a_blow_are_written(self):
        swing = "[COOP-SWING] ms=9 agent=1 faza=2 stare=3 inamic=-1 cm=-1 lateral=-20 inainte=0 lovit=0"
        hit = "[COOP-HIT] ms=9 atacator=1 victima=0 damage=17"
        body = f"""walk(100); assert(coop_metric_write(-1, "{swing}") == 1); assert(coop_metric_write(1, "{hit}") == 1)
                   assert(#out == 2 and out[1]:find("COOP-SWING", 1, true) and out[2]:find("COOP-HIT", 1, true)); walk(100); coop_metric_write(-1, LINK)"""
        _, rows = lua(body)
        self.assertEqual(1, len(rows))

    def test_client_quiet_fight_leaves_only_the_summary(self):
        opened, rows = lua("walk(600); assert(opened == 0); assert(coop_metric_write(-1, LINK) == 1)")
        self.assertEqual(opened, 1)
        self.assertEqual(len(rows), 1, rows)
        self.assertRegex(rows[0], r"kind=sum n=599 max=16 poll=0 shift=-?\d lost=0$")

    def test_client_long_frame_has_its_time(self):
        _, rows = lua("walk(100); walk(1, 0, 60); walk(100); coop_metric_write(-1, LINK)")
        frames = [r for r in rows if "kind=frame" in r]
        self.assertEqual(len(frames), 1, rows)
        self.assertIn("app_ms=6660 kind=frame ms=60", frames[0])
        # 1660 ms after 08:00:00.400, at most one frame off
        ms = int(re.match(r"\[2027-01-15 08:00:02\.(\d{3})\]", frames[0])[1])
        self.assertTrue(44 <= ms <= 60, frames[0])
        self.assertFalse([r for r in rows if "kind=shift" in r], rows)

    def test_client_correction_spread_over_frames(self):
        for pull in (4, -4):
            _, rows = lua(f"walk(100); walk(15, {pull}); walk(100); coop_metric_write(-1, LINK)")
            shifts = [int(re.search(r"cm=(-?\d+)", r)[1]) for r in rows if "kind=shift" in r]
            self.assertTrue(shifts and all(s * pull > 0 for s in shifts), rows)
            self.assertFalse([r for r in rows if "kind=frame" in r], rows)

    def test_client_new_body_or_none_is_no_shift(self):
        _, rows = lua("walk(50); now = now + 16; coop_hitch_frame(now, -1, 0, 0, 0, 0); x = 90000; walk(50); "
                      "now = now + 16; coop_hitch_frame(now, 8, 5, 5, 0, 0); coop_metric_write(-1, LINK)")
        self.assertEqual(len(rows), 1, rows)

    def test_server_tick_and_queue(self):
        opened, rows = lua("for i = 1, 50 do tick(10) end; tick(10, 45); tick(55); tick(10); tick(70); "
                           "assert(coop_metric_write(2, PACE) == 1); tick(48); coop_metric_write(2, PACE)")
        self.assertEqual(opened, 2)
        ticks = [re.search(r"kind=.*", r)[0] for r in rows]
        self.assertEqual(ticks, ["kind=tick ms=55 poll=45", "kind=tick ms=70 poll=0", "kind=sum n=53 max=70 poll=45 shift=0 lost=0",
                                 "kind=tick ms=48 poll=0", "kind=sum n=1 max=48 poll=0 shift=0 lost=0"])

    def test_time_between_battles_is_no_tick(self):
        _, rows = lua("tick(10); tick(10); coop_metric_write(2, LINK); tick(60000); tick(10); coop_metric_write(2, LINK)")
        self.assertFalse([r for r in rows if "kind=tick" in r], rows)

    def test_memory_is_bounded(self):
        _, rows = lua("for i = 1, 501 do tick(50) end; coop_metric_write(2, PACE); coop_metric_write(2, PACE)")
        self.assertEqual(len(rows), 201)
        self.assertIn("lost=300", rows[-1])

    def test_the_mission_calls_both(self):
        text = (ROOT / "mod/module_system/module_coop_mission_templates.py").read_text(encoding="utf-8")
        for call in ('"@coop_hitch_tick", 2)', '"@coop_hitch_frame", 6)'):
            self.assertEqual(text.count(call), 1)


if __name__ == "__main__":
    unittest.main()
