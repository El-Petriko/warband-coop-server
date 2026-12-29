#!/usr/bin/env python3
"""L11a: a battle takes over the scene server that already loads its scene, and the loading screen on the map opens and closes with it.
The scripts run in the simulator of mod/tools/test_coop_phase_ab.py, with the ID files of the last finished build."""
import os, shutil, sqlite3, subprocess, sys, tempfile, time, unittest
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = Path(os.environ.get("COOP_TEST_DIR") or Path.home() / "Games/warband-omerf-test") / "build/module_system"
sys.path.insert(0, str(ROOT / "mod/tools"))
import test_coop_ipc as base
base.LUA_DLL = next((p for d in ("/usr/lib", *Path("/usr/lib").glob("*-linux-gnu"))
                     for p in (Path(d) / "liblua5.1.so", Path(d) / "liblua5.1.so.0") if p.exists()), Path("/usr/lib/liblua5.1.so"))
FIELD, WANTED = 7, 9


class TakeOver(unittest.TestCase):
    runtime = base.IPCTests.runtime

    def setUp(self):
        base.IPCTests.setUp(self)
        self.campaign = self.runtime()
        self.ask("campaign_init()")
        self.workers = [self.runtime() for _ in range(4)]
        for slot, worker in enumerate(self.workers):
            worker.evaluate("return ipc.battle_init(%d)" % slot)
            worker.evaluate("return ipc.battle_idle(%d)" % FIELD)
        self.assertEqual(3, self.ask("campaign_warm(%d,%d)" % (WANTED, FIELD)))
        self.later(5)  # asked long enough ago to be worth waiting for

    def later(self, seconds):
        self.campaign.evaluate("local real = os.time; os.time = function() return real() + %d end" % seconds)

    def ask(self, call):
        return self.campaign.evaluate("return ipc." + call)[0]

    def work(self, slot, call):
        return self.workers[slot].evaluate("return ipc." + call)

    def find(self, scene=WANTED):
        return self.ask("campaign_find_free(%d,%d)" % (scene, FIELD))

    def sql(self, text, *values):
        with closing(sqlite3.connect(self.path, isolation_level=None)) as db:
            return db.execute(text, values).fetchall()

    def start(self, slot, bid):
        generation = self.ask("campaign_reserve(%d,%d,1)" % (slot, bid))
        self.assertGreater(generation, 0)
        self.assertEqual(1, self.ask("campaign_send_start(%d,%d,%d)" % (slot, bid, generation)))
        return generation

    def test_scene_server_says_it_is_alive_and_when_it_loads(self):
        worker = self.workers[3]
        worker.evaluate("""signs = {}; local open = io.open; io.open = function(path, mode)
          if not path:find("coop_alive_3", 1, true) then return open(path, mode) end
          return {write = function(_, a, b) signs[#signs + 1] = b end, close = function() end} end""")
        self.assertEqual(15, self.work(3, "battle_poll()")[0])  # told to load a scene
        self.assertEqual((" 1",), worker.evaluate("return signs[#signs]"))
        worker.evaluate("local real = os.time; os.time = function() return real() + 5 end")
        self.work(3, "battle_poll()")
        self.assertEqual((" 0",), worker.evaluate("return signs[#signs]"))

    def test_result_waits_when_the_database_cannot_be_read(self):
        generation = self.start(1, 70)
        self.work(1, "battle_poll()")
        self.assertEqual((1,), self.work(1, "battle_send_ready(70,%d)" % generation))
        ready = self.campaign.evaluate("return ipc.campaign_poll()")
        self.assertEqual(1, self.ask("campaign_ack(%d,1,70,%d)" % (ready[5], generation)))
        self.assertEqual((1,), self.work(1, "battle_send_end(70,1,%d)" % generation))
        self.campaign.evaluate("""logged = {}; print = function(text) logged[#logged + 1] = text end
          real = ipc.db.prepare
          ipc.db.prepare = function(db, sql) if sql:find("FROM slots WHERE slot=", 1, true) then return nil end return real(db, sql) end""")
        self.assertEqual(0, self.campaign.evaluate("return ipc.campaign_poll()")[0])
        self.assertEqual(("yes",), self.campaign.evaluate("return tostring(logged[1]):find('read failed') and 'yes' or 'no'"))
        self.campaign.evaluate("ipc.db.prepare = real")
        end = self.campaign.evaluate("return ipc.campaign_poll()")
        self.assertEqual((3, 1, 70, 1), end[:4])
        self.assertEqual(1, self.ask("campaign_ack(%d,1,70,%d)" % (end[5], generation)))
        self.assertEqual(0, self.ask("campaign_ack(%d,1,70,%d)" % (end[5], generation)))  # settled once
        self.assertEqual(0, self.campaign.evaluate("return ipc.campaign_poll()")[0])

    def test_battle_takes_the_server_that_loads_its_scene(self):
        self.assertEqual(3, self.find())
        self.assertEqual((15, WANTED), self.work(3, "battle_poll()")[:2])  # it began before the answer in the talk
        generation = self.start(3, 50)
        for _ in range(3):  # START in the middle of the change of mission would start the mission twice
            self.assertEqual(0, self.work(3, "battle_poll()")[0])
        self.assertEqual((0,), self.work(3, "battle_idle(%d)" % WANTED))  # the scene stands, the battle keeps the server
        self.assertEqual((1, 50), self.work(3, "battle_poll()")[:2])
        self.assertEqual((1,), self.work(3, "battle_send_ready(50,%d)" % generation))
        self.assertEqual(1, self.ask("campaign_is_ready(3,50,%d)" % generation))

    def test_server_that_has_only_just_begun_to_load_goes_last(self):
        self.later(-5)  # asked just now: a direct start is quicker than waiting for it
        self.assertIn(self.find(), (1, 2))
        for slot in (0, 1, 2):
            self.assertGreater(self.ask("campaign_reserve(%d,%d,1)" % (slot, 60 + slot)), 0)
        self.assertEqual(3, self.find())  # nobody else is free

    def test_order_survives_when_both_commands_wait(self):
        self.start(3, 50)
        self.assertEqual((15, WANTED), self.work(3, "battle_poll()")[:2])
        self.assertEqual(0, self.work(3, "battle_poll()")[0])
        self.work(3, "battle_idle(%d)" % WANTED)
        self.assertEqual((1, 50), self.work(3, "battle_poll()")[:2])

    def test_loading_ends_between_the_search_and_the_start(self):
        self.assertEqual(3, self.find())
        self.work(3, "battle_poll()")
        generation = self.ask("campaign_reserve(3,50,1)")
        self.assertGreater(generation, 0)
        self.work(3, "battle_idle(%d)" % WANTED)  # here
        self.assertEqual(1, self.ask("campaign_send_start(3,50,%d)" % generation))
        self.assertEqual((1, 50), self.work(3, "battle_poll()")[:2])

    def test_two_battles_never_share_a_server(self):
        self.assertEqual(3, self.find())
        self.assertGreater(self.ask("campaign_reserve(3,50,1)"), 0)
        self.assertEqual(0, self.ask("campaign_reserve(3,51,1)"))
        second = self.find()
        self.assertIn(second, (1, 2))
        self.assertGreater(self.ask("campaign_reserve(%d,51,1)" % second), 0)

    def test_loading_server_is_only_for_its_scene_and_spares_remain(self):
        self.assertEqual(1, self.find(33))
        self.assertEqual(2, self.ask("campaign_warm(33,%d)" % FIELD))
        self.assertGreaterEqual(self.ask("campaign_warm(34,%d)" % FIELD), 0)
        self.assertEqual(-1, self.ask("campaign_warm(35,%d)" % FIELD))  # one idle server must stay
        self.start(3, 50)
        self.assertEqual([(1,)], self.sql("SELECT COUNT(*) FROM slots WHERE state=0 AND idle=1"))

    def test_ready_server_goes_before_the_loading_one(self):
        self.sql("UPDATE slotscene SET scene=? WHERE slot=1", WANTED)
        self.assertEqual(1, self.find())

    def test_silent_server_is_not_taken(self):
        self.sql("UPDATE slots SET heartbeat=? WHERE slot=3", int(time.time()) - 12)
        self.assertEqual(1, self.find())

    def test_server_that_started_again_is_not_taken(self):
        self.runtime().evaluate("return ipc.battle_init(3)")
        self.assertEqual(1, self.find())

    def test_server_dies_after_it_was_taken(self):
        self.work(3, "battle_poll()")
        generation = self.start(3, 50)
        self.runtime().evaluate("return ipc.battle_init(3)")  # the launcher starts it again
        event = self.campaign.evaluate("return ipc.campaign_poll()")
        self.assertEqual((4, 3, 50, 0, generation), event[:5])  # CRASH: the campaign gives the battle up
        self.assertEqual(1, self.ask("campaign_ack(%d,3,50,%d)" % (event[5], generation)))
        self.assertEqual(1, self.find())

    def test_cancelled_battle_gives_the_server_back(self):
        self.work(3, "battle_poll()")
        generation = self.start(3, 50)
        self.assertEqual(1, self.ask("campaign_cancel(3,50,%d)" % generation))
        event = self.campaign.evaluate("return ipc.campaign_poll()")
        self.assertEqual(1, self.ask("campaign_ack(%d,3,50,%d)" % (event[5], generation)))
        self.assertEqual((1,), self.work(3, "battle_idle(%d)" % WANTED))
        self.assertEqual(0, self.work(3, "battle_poll()")[0])  # the old START is dropped
        self.assertEqual(3, self.find())
        self.start(3, 51)
        self.assertEqual((1, 51), self.work(3, "battle_poll()")[:2])


LOGIC = r'''
import sys, unittest
import test_coop_phase_ab as sim
import module_coop_presentations as pres
import header_triggers
from test_coop_phase_ab import op, SCRIPTS, ID_parties, reg0
from module_coop_constants import *

LOADING, BID = "prsnt_coop_loading", 50


class Screen(unittest.TestCase):
    def setUp(self):
        self.world = world = sim.WarHost({})
        self.me, self.meta = ID_parties.p_coop_player_00, ID_parties.p_coop_player_00 + 2
        world.active_parties |= {self.me, self.meta}
        world.stubs["coop_server_log"] = lambda: None
        self.keys, self.closed, self.menus, self.told = set(), [], [], []
        base = world.extra_op
        def extra(code, args, get, put):
            if code == op.presentation_set_duration:
                self.closed.append(1); world.presentation = None
            elif code == op.key_clicked:
                return args[0] in self.keys
            elif code == op.jump_to_menu:
                self.menus.append(args[0])
            elif code == op.overlay_set_size:
                self.bar.append(self.width)
            elif code in (op.overlay_set_text, op.set_fixed_point_multiplier, op.position_set_x, op.position_set_y):
                pass
            else:
                return base(code, args, get, put)
            return True
        world.extra_op = extra
        self.bar, self.width = [], None
        def early(code, args, get, put):
            if code == op.display_message:
                self.told.append(args[0])
            elif code == op.position_set_x:
                self.width = get(args[1])
        world.early_op = early
        entry = [p for p in pres.coop_presentations if p[0] == "coop_loading"][0]
        SCRIPTS["test_loading_run"] = [t[1] for t in entry[3] if t[0] == header_triggers.ti_on_presentation_run][0]
        self.addCleanup(SCRIPTS.pop, "test_loading_run")
        world.values.update({"$g_coop_my_party": self.me, "$g_coop_load_t0": 1000})
        world.now = 1000

    def wait(self, slot=2, mode=0):
        self.world.player_slots[1, slot_player_coop_wait_slot] = slot + 1
        self.world.parties[self.meta, slot_battle_meta_active] = 1
        self.world.parties[self.meta, slot_battle_meta_id] = BID
        self.world.parties[self.meta, slot_battle_meta_mode] = mode

    def tick(self):
        """One round of the server, then the message arrives at the client. OUTPUT: what was sent"""
        del self.world.sent[:]
        self.world.is_server = True
        self.world.run("coop_mnu_tick", 1)
        sent = [p for who, event, p in self.world.sent if event == coop_ev_s2c_native_menu]
        self.world.is_server = False
        for packet in sent:
            self.world.message = iter([value[0] if isinstance(value, tuple) else value for value in packet][1:])
            self.world.run("coop_client_nm_recv")
        return len(sent)

    def frame(self, now):
        self.world.now = now
        self.world.run("test_loading_run")

    def test_screen_opens_only_when_a_battle_is_prepared(self):
        self.assertEqual((0, None), (self.tick(), self.world.presentation))
        self.wait()
        self.assertEqual((1, LOADING), (self.tick(), self.world.presentation))
        self.assertEqual([], self.menus)

    def test_screen_stays_until_the_client_leaves(self):
        self.wait(); self.tick()
        self.frame(16500)  # the server gives up after coop_battle_ready_timeout_ms = 15000
        self.assertEqual(LOADING, self.world.presentation)
        self.world.values["$g_coop_load_close"] = 1  # a notice of somebody else
        self.frame(16600)
        self.assertIsNone(self.world.presentation)
        self.tick()
        self.assertEqual(LOADING, self.world.presentation)
        self.world.player_slots[1, slot_player_coop_wait_slot] = 0  # READY: "connect" has been sent
        self.world.values["$g_coop_load_close"] = 1
        self.frame(16700)
        self.assertEqual((0, None), (self.tick(), self.world.presentation))

    def test_menu_makes_room_for_the_map(self):
        self.world.values["$g_coop_nm_active"] = 1
        self.wait(); self.tick()
        self.assertEqual((["mnu_auto_return"], 1), (self.menus, self.world.values["$g_coop_nm_active"]))
        self.tick()
        self.assertEqual(1, len(self.menus))

    def test_abort_tells_the_player_and_stops_the_screen(self):
        self.world.players[1] = self.me
        self.wait(); self.tick()
        self.world.is_server = True
        del self.world.sent[:]
        for name in ("coop_link_log", "coop_server_release_party"):
            self.world.stubs[name] = lambda *a: None
        self.world.run("coop_server_battle_abort", 2)
        self.assertIn(coop_ev_s2c_notice, [event for _, event, _ in self.world.sent])  # it sets $g_coop_load_close
        self.world.values["$g_coop_load_close"] = 1
        self.frame(2000)
        self.assertEqual((0, None), (self.tick(), self.world.presentation))

    def test_silent_server_does_not_hold_the_player(self):
        self.wait(); self.tick()
        self.frame(21000)
        self.assertEqual((None, 1), (self.world.presentation, len(self.told)))
        self.tick()
        self.assertIsNone(self.world.presentation)

    def test_escape_closes_it_for_this_battle_only(self):
        self.wait(); self.tick()
        self.keys.add(header_triggers.key_escape)
        self.frame(1100)
        self.keys.clear()
        self.tick()
        self.assertEqual((None, []), (self.world.presentation, self.told))
        self.world.parties[self.meta, slot_battle_meta_id] = BID + 1
        self.tick()
        self.assertEqual(LOADING, self.world.presentation)

    def fill(self, last_ms):
        """The width of the bar from the first moment to the last one, in thousandths of the full bar"""
        del self.bar[:]
        times = range(0, last_ms + 1, 100)
        for ms in times:
            self.frame(1000 + ms)
        self.assertEqual(len(times), len(self.bar))
        self.assertEqual(sorted(self.bar), self.bar)
        return self.bar[0] * 1000.0 / 40400, self.bar[-1] * 1000.0 / 40400

    def test_bar_before_the_trip(self):
        self.wait(); self.tick()
        self.world.values["$g_coop_load_arriving"] = 0
        first, last = self.fill(19900)
        self.assertAlmostEqual(coop_bar_before, first, delta=1)
        self.assertTrue(400 < last <= coop_bar_before + coop_bar_before_room, last)

    def test_bar_after_the_trip(self):
        self.world.values.update({"$g_coop_load_arriving": 1, "$g_coop_my_party": 0})  # back on the map, not welcomed yet
        first, last = self.fill(59900)
        self.assertAlmostEqual(coop_bar_after, first, delta=1)
        self.assertTrue(990 < last <= 1000, last)


unittest.main()
'''


class LoadingScreen(unittest.TestCase):
    def test_scripts(self):
        with tempfile.TemporaryDirectory() as folder:
            mod = Path(folder) / "mod"
            shutil.copytree(ROOT / "mod/module_system", mod / "module_system")
            (mod / "tools").mkdir()
            shutil.copy(ROOT / "mod/tools/test_coop_phase_ab.py", mod / "module_system")
            for path in BUILD.glob("ID_*.py"):
                shutil.copy(path, mod / "module_system")
            logic = mod / "tools/logic.py"
            logic.write_text(LOGIC)
            run = subprocess.run([sys.executable, "-B", str(ROOT / "launcher/py2run.py"), str(mod / "module_system"), str(logic)],
                                 capture_output=True, text=True, timeout=200)
            self.assertEqual(0, run.returncode, run.stderr[-6000:])
            self.assertIn("Ran 8 tests", run.stderr)


if __name__ == "__main__":
    unittest.main()
