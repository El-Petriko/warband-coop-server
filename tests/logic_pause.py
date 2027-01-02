"""L11b: Space on the map stops the world. The compiled steps of the scripts run in memory, no game is started.
Runs in the box of run_all.sh, which puts test_coop_phase_ab.py (the campaign in memory) beside the module."""
import re
import unittest

import header_common
import ID_meshes
import ID_strings
import header_triggers
from module_coop_constants import *
from header_triggers import key_d, key_left_control, key_left_mouse_button, key_right_control, key_space, key_u
from module_constants import slot_center_is_besieged_by
from module_coop_v49 import coop_time_presentations, coop_v49_strings
from module_triggers import triggers
from test_coop_phase_ab import ID_parties, ID_troops, SCRIPTS, WarHost, header_parties, op, parse_block

HOLD, TRAVEL = header_parties.ai_bhvr_hold, header_parties.ai_bhvr_travel_to_point
TOWN = ID_parties.p_town_1
QUIET = ("coop_server_stall_look", "coop_server_ipc_poll_tick", "coop_server_telemetry_tick", "coop_server_entry_poll", "coop_server_v20_1_tick",
         "coop_server_enforce_party_locks", "coop_map_bump", "coop_foe_watch", "coop_trace_lock_reasons", "coop_trace_tick_end",
         "coop_server_log")


class World(WarHost):
    """The campaign server with players 1, 2, ... who all stand on the map."""
    def __init__(self, count):
        WarHost.__init__(self, {})
        self.order, self.stopped, self.clock, self.hunts, self.polls = {}, None, 137 * 100000 + 42000, 0, 0
        self.values.update({"$g_coop_world_activated": 1, "$g_coop_native_menus": 1})
        for name in QUIET: self.stubs[name] = lambda *a: None
        self.stubs["coop_def_hunt_tick"] = lambda: setattr(self, "hunts", self.hunts + 1)
        self.stubs["coop_server_center_poll_tick"] = lambda: setattr(self, "polls", self.polls + 1)
        base = self.extra_op
        def extra(code, args, get, put):
            if code == op.stop_time: self.stopped = get(args[0])
            elif code == op.get_campaign_time: put(args[0], self.clock)
            elif code == op.get_party_ai_behavior: put(args[0], self.order.get(get(args[1]), HOLD))
            elif code == op.party_set_ai_behavior: self.order[get(args[0])] = get(args[1])
            else: return base(code, args, get, put)
            return True
        self.extra_op = extra
        self.early_op = lambda code, args, get, put: extra(code, args, get, put) if code in (
            op.stop_time, op.get_campaign_time, op.get_party_ai_behavior, op.party_set_ai_behavior) else None
        self.party_names = {}
        for player in range(1, count + 1): self.join(player)

    def party(self, player):
        return ID_parties.p_coop_player_00 + player - 1

    def join(self, player):
        party = self.party(player)
        self.players[player] = (1000 + player, party, ID_troops.trp_coop_player_00 + player - 1)
        self.active_parties.add(party)
        self.party_names[party] = "Player%d" % player
        self.order[party] = TRAVEL
        self.player_slots[player, slot_player_coop_state] = coop_state_hello_ok
        self.parties[party, slot_party_coop_owner_uid] = 1000 + player
        self.parties[party, slot_party_coop_player] = player + 1
        self.parties[party, slot_party_coop_char_created] = 1
        self.ride(player)

    def ride(self, player, rides=1):
        self.parties[self.party(player), slot_party_coop_rides] = rides

    def space(self, player, what=None):
        """What his client asks for: 1 = go on, 2 = stop, by the state it was told last."""
        if what is None: what = 1 if self.values.get("$g_coop_paused", 0) in (coop_time_stands, coop_time_paused) else 2
        self.message = iter((10, what))
        self.run("coop_server_camp_action", player)

    def hurry(self, player, wish=1):
        """Ctrl: 1 = he agrees to ten times the speed, 0 = he takes it back."""
        self.message = iter((11, wish))
        self.run("coop_server_camp_action", player)

    def click(self, player):
        self.message = iter((12, 0))
        self.run("coop_server_camp_action", player)

    def window(self, player, is_open):
        self.message = iter((12, 1 + is_open))
        self.run("coop_server_camp_action", player)

    def seconds(self, count):
        """The speeds the world had meanwhile."""
        return [self.turn() for _ in range(count * 40)]

    def turn(self):
        self.now += 25
        self.run("coop_server_realtime_tick")
        return self.stopped

    def told(self, kind):
        """[(player, values behind the kind)] of the messages of this kind."""
        found = []
        for who, event, packet in self.sent:
            values = [value[0] if isinstance(value, tuple) else value for value in packet]
            if event == coop_ev_s2c_chat and values[1] == kind: found.append((who, values[2:]))
        return found


class StandTests(unittest.TestCase):
    """L13: the time of Native. Nobody has to press a key for the world to stand."""
    FAST = 1 + coop_fast_times

    def world(self, count=1):
        """Everybody stands, and the second after the last step is over."""
        world = World(count)
        for player in range(1, count + 1): world.ride(player, 0)
        world.seconds(2)
        return world

    def test_the_world_stands_when_he_arrives_and_goes_on_with_a_click(self):
        world = World(1)
        self.assertEqual({0}, set(world.seconds(2)))
        world.ride(1, 0)
        seen = world.seconds(2)
        self.assertEqual([0] * 39 + [1] * 41, seen) # a second in which he meets whom he rode to
        self.assertEqual([[0, 137, 42000], [3, 137, 42000]], [values for _, values in world.told(8)])
        world.click(1)
        self.assertEqual(0, world.turn())
        world.ride(1)
        self.assertEqual({0}, set(world.seconds(3)))
        world.ride(1, 0)
        self.assertEqual(1, world.seconds(2)[-1])

    def test_the_call_to_a_battle_does_not_touch_the_second_after_a_click(self):
        """Both had the name slot_player_coop_go_ms, and the poll that looks after the call set it to 0 four times a second."""
        world = self.world()
        world.stubs["coop_server_center_poll_tick"] = lambda: None
        world.click(1)
        seen = []
        for _ in range(60):
            world.run("coop_go_tick", 1, world.party(1))
            seen.append(world.turn())
        self.assertEqual([0] * 39 + [1] * 21, seen)

    def test_a_click_that_leads_nowhere_ends_by_itself(self):
        world = self.world()
        world.click(1)
        self.assertEqual((0, 1), (world.turn(), world.seconds(2)[-1]))

    def test_standing_space_lets_the_time_pass_until_the_next_one_or_a_ride(self):
        world = self.world()
        world.space(1)
        self.assertEqual({0}, set(world.seconds(5)))
        self.assertEqual([], world.told(9)) # he asks nobody
        world.space(1)
        self.assertEqual(1, world.turn())
        world.space(1); world.turn()
        world.ride(1); world.turn(); world.ride(1, 0)
        self.assertEqual(1, world.seconds(2)[-1])

    def test_ctrl_makes_waiting_faster_but_does_not_begin_it(self):
        world = self.world()
        world.hurry(1)
        self.assertEqual(1, world.turn())
        world.space(1)
        self.assertEqual(0, world.turn()) # the Ctrl of before is forgotten
        world.hurry(1)
        self.assertEqual(self.FAST, world.turn())
        world.hurry(1, 0)
        self.assertEqual(0, world.turn())
        world.space(1)
        self.assertEqual(1, world.turn())

    def test_one_who_rides_is_enough_for_two(self):
        world = self.world(2)
        self.assertEqual(1, world.turn())
        world.ride(2)
        self.assertEqual({0}, set(world.seconds(3)))
        world.space(1) # he only stands, and stops it all the same
        self.assertEqual(1, world.turn())
        self.assertEqual([(2, ["Player1"])], world.told(9))

    def test_windows_stop_it_only_when_nobody_rides(self):
        for slot in (slot_party_coop_mnu_active, slot_party_coop_in_post_btl, slot_party_coop_battle):
            world = World(1)
            world.parties[world.party(1), slot] = 1
            self.assertEqual(1, world.turn(), slot)
            world.join(2)
            self.assertEqual(0, world.turn(), slot)
            world.parties[world.party(1), slot] = 0
            world.ride(1, 0); world.ride(2, 0) # the friend stops: a second for whom he rode to
            self.assertEqual((0, 1), (world.turn(), world.seconds(2)[-1]), slot)

    def test_rest_and_captivity_let_it_run_and_fast_if_all_of_them_do(self):
        for slot in (slot_party_coop_mnu_rest_on, slot_party_coop_captive):
            world = self.world(2)
            world.ride(2); world.turn()
            world.parties[world.party(1), slot] = 1
            self.assertEqual(0, world.turn()) # his friend rides and has not agreed
            world.parties[world.party(2), slot_party_coop_mnu_rest_on] = 1
            self.assertEqual(1 + coop_rest_times, world.turn())
            self.assertEqual(4, world.told(8)[-1][1][0])
            world.parties[world.party(1), slot_party_coop_mnu_active] = 1 # something happened
            self.assertEqual(0, world.turn())
            world.parties[world.party(2), slot_party_coop_mnu_active] = 1
            self.assertEqual(1, world.turn())

    def test_the_menus_and_what_was_left_open_live_while_it_stands(self):
        world, ticks = self.world(), []
        world.stubs["coop_server_v20_1_tick"] = lambda: ticks.append(world.now)
        world.polls = 0
        world.seconds(9)
        self.assertEqual(360, world.polls)
        self.assertIn(len(ticks), (4, 5))


class ServerTests(unittest.TestCase):
    def test_alone_he_stops_the_world_and_a_second_space_lets_it_go(self):
        world = World(1)
        self.assertEqual(0, world.turn())
        world.space(1)
        self.assertEqual(TRAVEL, world.order[world.party(1)]) # he rides on afterwards
        self.assertEqual([1, 1], [world.turn(), world.turn()])
        self.assertEqual([], world.told(9)) # nobody has to wait for him
        world.space(1)
        self.assertEqual(0, world.turn())
        # each change once, with the hour of the server
        self.assertEqual([(1, [state, 137, 42000]) for state in (0, 1, 0)], world.told(8))

    def test_space_of_either_stops_the_world_for_both_and_space_of_either_lets_it_go(self):
        for stops in (1, 2):
            for goes in (1, 2):
                world = World(2)
                world.turn()
                world.space(stops)
                self.assertEqual({1}, set(world.seconds(3)))
                self.assertEqual([(3 - stops, ["Player%d" % stops])], world.told(9)) # the other one hears once who it was
                world.space(goes)
                self.assertEqual({0}, set(world.seconds(3)))

    def test_two_who_press_space_at_once_want_the_same(self):
        world = World(2)
        world.turn()
        world.space(1, 2); world.space(2, 2)
        self.assertEqual({1}, set(world.seconds(3)))
        self.assertEqual(1, len(world.told(9)))
        world.space(1, 1); world.space(2, 1)
        self.assertEqual({0}, set(world.seconds(3)))
        world.ride(1, 0); world.ride(2, 0) # nobody was left waiting
        self.assertEqual(1, world.seconds(2)[-1])

    def test_a_click_of_anybody_ends_the_pause(self):
        for count, who in ((1, 1), (2, 1), (2, 2)):
            world = World(count)
            world.turn(); world.space(1)
            world.order[world.party(who)] = HOLD # an order alone does nothing, his client tells of the click
            self.assertEqual(1, world.turn())
            world.click(who)
            self.assertEqual({0}, set(world.seconds(3)))

    def test_the_pause_ends_no_ride_behind_a_friend(self):
        world = World(2)
        world.parties[world.party(1), slot_party_coop_follow] = world.party(2) + 1
        world.space(1); world.turn(); world.space(1); world.turn()
        self.assertEqual(world.party(2) + 1, world.parties[world.party(1), slot_party_coop_follow])

    FAST = 1 + coop_fast_times

    def test_alone_ctrl_is_enough_and_a_second_one_takes_it_back(self):
        world = World(1)
        world.hurry(1)
        self.assertEqual({self.FAST}, set(world.seconds(5))) # he does not hold it
        world.hurry(1, 0)
        self.assertEqual([0, 0], [world.turn(), world.turn()])
        self.assertEqual([[0, 137, 42000], [2, 137, 42000], [0, 137, 42000]][-2:], [values for _, values in world.told(8)][-2:])

    def test_space_stops_the_fast_world(self):
        world = World(1)
        world.hurry(1); world.turn()
        world.space(1)
        self.assertEqual(1, world.turn())
        world.hurry(1) # a pause is a pause
        self.assertEqual(1, world.turn())
        world.space(1)
        self.assertEqual(0, world.turn()) # and after it nobody has agreed

    def test_ctrl_of_who_stands_does_not_hurry_his_friend(self):
        world = World(2)
        world.ride(1, 0); world.seconds(2)
        world.hurry(1)
        self.assertEqual(0, world.turn())
        world.hurry(2)
        self.assertEqual(self.FAST, world.turn())

    def test_who_only_stands_does_not_hold_the_speed_back(self):
        world = World(2)
        world.ride(2, 0); world.seconds(2)
        world.hurry(1)
        self.assertEqual(self.FAST, world.turn())

    def test_the_pause_of_who_leaves_waits_for_the_other_one(self):
        """He goes into a battle, a menu or away: the one who is left on the map ends it. With nobody on the map it is over."""
        gone = lambda world: world.players.pop(1)
        party = lambda slot: lambda world: world.parties.__setitem__((world.party(1), slot), 1)
        for leaves in (gone, party(slot_party_coop_battle), party(slot_party_coop_mnu_active), lambda world: world.window(1, 1)):
            world = World(2)
            world.turn(); world.space(1); world.turn()
            leaves(world)
            self.assertEqual({1}, set(world.seconds(2)))
            world.space(2)
            self.assertEqual({0}, set(world.seconds(2)))
            world.space(2); world.turn()
            world.parties[world.party(2), slot_party_coop_mnu_rest_on] = 1 # nobody is on the map any more
            self.assertNotEqual(1, world.turn())

    def test_one_fights_and_the_world_goes_on_for_the_other(self):
        world = World(2)
        world.parties[world.party(2), slot_party_coop_battle] = 1
        world.hurry(1)
        self.assertEqual({0}, set(world.seconds(1)))
        world.space(1)
        self.assertEqual(1, world.turn())
        world.click(1)
        self.assertEqual(0, world.turn())
        world.ride(1, 0)
        self.assertEqual(1, world.seconds(2)[-1])

    def test_the_windows_c_p_and_i_are_a_menu(self):
        world = World(1)
        world.turn(); world.window(1, 1)
        self.assertEqual({1}, set(world.seconds(2)))
        world.window(1, 0)
        self.assertEqual({1}, set(world.seconds(2))) # as after any window
        world.click(1)
        self.assertEqual(0, world.turn())
        world.window(1, 1); world.turn()
        world.click(1) # the word that it closed was lost: only the open map sends a click
        self.assertEqual(0, world.turn())
        world.join(2); world.window(1, 1) # his friend rides on
        self.assertEqual({0}, set(world.seconds(2)))

    def test_who_has_a_menu_or_a_window_open_is_no_prey(self):
        def prey(world):
            world.stubs["cf_coop_player_can_manage"] = lambda *a: True
            return bool(world.run("cf_coop_def_prey", 1))
        def world():
            world = World(1)
            world.now = 100000
            return world
        self.assertTrue(prey(world()))
        busy = world(); busy.window(1, 1)
        self.assertFalse(prey(busy))
        busy.window(1, 0)
        self.assertTrue(prey(busy))
        for place in (0, TOWN + 1): # also in front of the town he besieges
            busy = world()
            busy.player_slots[1, slot_player_coop_center] = place
            busy.parties[TOWN, slot_center_is_besieged_by] = busy.party(1)
            busy.parties[busy.party(1), slot_party_coop_mnu_active] = 1
            self.assertFalse(prey(busy), place)
        for opened in (0, 1): # whoever hunts him already and touches him opens no meeting
            busy = world(); busy.window(1, opened)
            busy.stubs["coop_rides_at"] = lambda *a: busy.values.__setitem__(header_common.reg0, 0)
            self.assertEqual(not opened, bool(busy.run("cf_coop_may_meet", busy.party(1), 900)))

    def test_the_last_one_leaves_during_the_pause(self):
        world = World(1)
        world.space(1)
        self.assertEqual(1, world.turn())
        world.players.clear()
        self.assertEqual(0, world.turn())

    def test_both_places_that_begin_and_end_a_visit_forget_the_request(self):
        for name in ("coop_server_player_left",):
            text = repr(SCRIPTS[name])
            for slot in (slot_player_coop_window, slot_player_coop_fast, slot_player_coop_pause_told):
                self.assertIn(repr((op.player_set_slot, ":player_no", slot, 0)), text)
        joins = [name for name, ops in SCRIPTS.items() if repr((op.player_set_slot, ":player_no", slot_player_coop_rest_told, 0)) in repr(ops)]
        self.assertEqual(1, len(joins))
        for slot in (slot_player_coop_window, slot_player_coop_fast, slot_player_coop_pause_told):
            self.assertIn(repr((op.player_set_slot, ":player_no", slot, 0)), repr(SCRIPTS[joins[0]]))

    def test_who_is_not_on_the_map_does_not_count(self):
        party = lambda slot, value: lambda world: world.parties.__setitem__((world.party(2), slot), value)
        player = lambda slot, value: lambda world: world.player_slots.__setitem__((2, slot), value)
        for busy in (party(slot_party_coop_battle, 1),
                     party(slot_party_coop_mnu_active, 1), party(slot_party_coop_char_created, 0), party(slot_party_coop_in_post_btl, 1),
                     player(slot_player_coop_center, TOWN + 1), player(slot_player_coop_table, 1), player(slot_player_coop_state, 0)):
            world = World(2)
            busy(world)
            world.turn(); world.space(2) # he cannot stop it
            self.assertEqual(0, world.turn())
            world.space(1); world.turn(); world.space(2) # nor let it go
            self.assertEqual(1, world.turn())

    def test_who_comes_later_hears_how_it_stands(self):
        world = World(1)
        world.space(1)
        world.turn()
        world.join(2)
        world.parties[world.party(2), slot_party_coop_mnu_active] = 1
        world.turn()
        self.assertEqual([(2, [1, 137, 42000])], [m for m in world.told(8) if m[0] == 2])

    def test_no_hunter_catches_anybody_during_the_pause(self):
        world = World(1)
        world.turn()
        self.assertEqual(1, world.hunts)
        world.space(1)
        world.turn() # the turn in which it begins
        before = world.hunts
        for _ in range(100): world.turn()
        self.assertEqual(before, world.hunts)
        world.space(1)
        world.turn(); world.turn()
        self.assertEqual(before + 1, world.hunts)

    def test_the_menu_of_a_friend_in_town_lives_during_the_pause(self):
        world = World(2)
        world.parties[world.party(2), slot_party_coop_mnu_active] = 1
        world.player_slots[2, slot_player_coop_center] = TOWN + 1
        world.turn()
        self.assertEqual(0, world.polls) # the trigger of the campaign does it while time runs
        # the real poll from here on, only what it calls is quiet
        del world.stubs["coop_server_center_poll_tick"]
        menus = []
        world.stubs["coop_mnu_tick"] = lambda player: menus.append((player, world.now))
        for name in ("coop_server_party_hash", "coop_server_send_party_sync", "coop_life_tick", "coop_table_tick", "coop_def_tick",
                     "coop_world_tick", "coop_release_tick", "coop_tn_lists"):
            world.stubs[name] = lambda *a: None
        world.space(1)
        for _ in range(80): self.assertEqual(1, world.turn()) # two seconds
        times = [now for player, now in menus if player == 2]
        self.assertGreaterEqual(len(times), 7)
        self.assertGreaterEqual(min(b - a for a, b in zip(times, times[1:])), 250)
        polls = [who for who, event, _ in world.sent if event == coop_ev_s2c_center_poll]
        self.assertIn(2, polls)


class Rule:
    """The rule El-Petriko approved on 29.12.2026 (jurnal/2026-12-29-timpul-in-joc.md), a copy of regula.js. Players: [state, agrees]."""
    MAP, AUTO, AWAY = ("rides", "waits", "stands"), ("rests", "captive"), ("off", "loading")

    def __init__(self, states):
        self.players, self.pause, self.fast = [[state, False] for state in states], -1, False

    def goes(self, p): return p[0] in ("rides", "waits") or p[0] in self.AUTO
    def yes(self, p): return p[1] or p[0] in self.AUTO

    def look(self):
        """(speed, why it is not faster, everybody who votes agrees)."""
        P = self.players
        votes = [p for p in P if self.goes(p) or p[0] == "stands" and p[1]]
        ready = bool(votes) and all(map(self.yes, votes))
        if self.pause >= 0: return 0, "pause", ready
        if not any(map(self.goes, P)): return 0, "idle", ready
        for why in ("fight", "window"):
            if any(p[0] == why for p in P): return 1, why, ready
        fast = R if all(p[0] in self.AUTO for p in P if p[0] not in self.AWAY) else F
        return fast if self.fast and ready else 1, "", ready

    def step(self, act, i, want=None):
        speed, why, ready = self.look()
        p = self.players[i]
        if act == "state": p[0] = want
        elif p[0] not in self.MAP: return
        elif act == "click": p[0], self.pause = "rides", -1
        elif act == "space":
            if (want or ("stop" if speed else "go")) == "stop":
                if speed: self.pause = i
            elif self.pause >= 0:
                self.pause = -1
                if not any(map(self.goes, self.players)): p[0] = "waits"
            elif why == "idle": p[0] = "waits"
        elif act == "ctrl":
            if not speed or why: return
            p[1] = not (p[1] and not (ready and speed == 1)) if want is None else want
        for q in self.players:
            if q[0] not in self.MAP: q[1] = False
        if not any(q[0] in self.MAP for q in self.players): self.pause = -1
        speed, why, ready = self.look()
        here = [q for q in self.players if q[0] not in self.AWAY]
        if ready and (here and all(q[0] in self.AUTO for q in here) or act == "ctrl" and p[1] or act == "state" and p[0] in self.AUTO): self.fast = True
        if not ready or why: self.fast = False
        if not speed or why:
            for q in self.players: q[1] = False


R2 = ("rides", "rides")
F, R = coop_fast_times, coop_rest_times
SCENES = [ # name, who does what at the start, [(act, player, want), ...] : the 16 of test-regula.js
    ("alone", ("rides",), [("ctrl", 0), ("ctrl", 0)], (1, F, 1)),
    ("he asks, his friend agrees", R2, [("ctrl", 0), ("ctrl", 1), ("ctrl", 1), ("ctrl", 1)], (1, 1, F, 1, F)),
    ("his friend asks", R2, [("ctrl", 1), ("ctrl", 0)], (1, 1, F)),
    ("a pause of the fast world", R2, [("ctrl", 0), ("ctrl", 1), ("space", 1), ("ctrl", 0), ("space", 0)], (1, 1, F, 0, 0, 1)),
    ("Space at once", R2, [("space", 0, "stop"), ("space", 1, "stop"), ("space", 0, "go"), ("space", 1, "go")], (1, 0, 0, 1, 1)),
    ("his friend fights", R2, [("ctrl", 0), ("ctrl", 1), ("state", 1, "fight"), ("ctrl", 0), ("state", 1, "stands"), ("ctrl", 0), ("click", 1), ("ctrl", 1)],
     (1, 1, F, 1, 1, 1, F, 1, F)),
    ("his friend opens a window", R2, [("ctrl", 0), ("ctrl", 1), ("state", 1, "window"), ("state", 1, "rides"), ("ctrl", 1), ("ctrl", 0)], (1, 1, F, 1, 1, 1, F)),
    ("they arrive", R2, [("ctrl", 0), ("ctrl", 1), ("state", 1, "stands"), ("state", 0, "stands"), ("ctrl", 0), ("click", 0)], (1, 1, F, F, 0, 0, 1)),
    ("he waits", ("stands", "stands"), [("space", 0), ("ctrl", 0), ("space", 0)], (0, 1, F, 0)),
    ("his friend rests", R2, [("state", 1, "rests"), ("ctrl", 0), ("state", 1, "window")], (1, 1, F, 1)),
    ("both rest", R2, [("state", 1, "rests"), ("state", 0, "rests"), ("state", 1, "window"), ("state", 0, "stands")], (1, 1, R, 1, 0)),
    ("he fights himself", R2, [("state", 0, "fight"), ("space", 1), ("state", 0, "stands"), ("space", 0)], (1, 1, 0, 0, 1)),
    ("a pause, then he leaves", R2, [("space", 1), ("state", 1, "off"), ("space", 0)], (1, 0, 0, 1)),
    ("he leaves when asked", R2, [("ctrl", 0), ("state", 1, "off"), ("ctrl", 0)], (1, 1, 1, F)),
    ("a third one comes", ("rides", "rides", "off"), [("ctrl", 0), ("ctrl", 1), ("state", 2, "loading"), ("state", 2, "stands"), ("click", 2), ("ctrl", 2)],
     (1, 1, F, F, F, 1, F)),
    ("four", ("rides", "rides", "rests", "rides"), [("ctrl", 3), ("ctrl", 1), ("ctrl", 0), ("state", 3, "fight")], (1, 1, 1, F, 1)),
]


class RuleTests(unittest.TestCase):
    """The button of time: the campaign server does what the approved rule says, for one to six players."""
    SPEEDS = {0: 1, 1: 0, 1 + coop_fast_times: coop_fast_times, 1 + coop_rest_times: coop_rest_times} # what stop_time gets: the speed

    def world(self, states):
        world = World(len(states))
        world.at_battle = set()
        world.stubs["cf_coop_peer_scene_session"] = lambda party, asked: party in world.at_battle
        for i, state in enumerate(states): self.put(world, i, state)
        self.settle(world)
        return world

    def put(self, world, i, state):
        """Player i does this now. A battle or a visit runs elsewhere: there he is not among the players of the map."""
        player, party = i + 1, world.party(i + 1)
        world.at_battle.discard(party)
        for slot in (slot_party_coop_battle, slot_party_coop_mnu_active, slot_party_coop_mnu_rest_on, slot_party_coop_captive): world.parties[party, slot] = 0
        if player not in world.players:
            for key in [k for k in world.player_slots if k[0] == player]: del world.player_slots[key]
            world.join(player)
        world.player_slots[player, slot_player_coop_state] = coop_state_joined if state == "loading" else coop_state_hello_ok
        world.ride(player, 0)
        world.player_slots[player, slot_player_coop_wait] = 0
        if state == "rests": world.parties[party, slot_party_coop_mnu_rest_on] = 1
        elif state == "captive": world.parties[party, slot_party_coop_captive] = 1
        elif state == "window": world.parties[party, slot_party_coop_mnu_active] = 1
        elif state in ("fight", "off"):
            if state == "fight":
                world.parties[party, slot_party_coop_battle] = 1
                world.turn(); world.at_battle.add(party)
            del world.players[player]
            world.parties[party, slot_party_coop_player] = 0
        elif state in ("rides", "stands"):
            world.turn(); world.turn() # the first turn back on the map is no ride
            if state == "rides": world.ride(player)

    def settle(self, world):
        """The second after a ride is over."""
        world.now += coop_go_ms + 1; world.turn(); world.turn()
        return self.SPEEDS[world.stopped]

    def act(self, world, rule, act, i, want=None):
        if act == "state": self.put(world, i, want)
        elif i + 1 not in world.players: pass
        elif act == "click":
            world.click(i + 1)
            if rule.players[i][0] in rule.MAP: world.ride(i + 1)
        elif act == "space": world.space(i + 1, {None: None, "go": 1, "stop": 2}[want])
        elif act == "ctrl":
            speed, _, ready = rule.look()
            mine = rule.players[i][1]
            world.hurry(i + 1, int(not (mine and not (ready and speed == 1)) if want is None else want))

    def test_the_sixteen_scenes(self):
        for name, states, steps, speeds in SCENES:
            rule, world = Rule(states), self.world(states)
            seen, wanted = [self.settle(world)], [rule.look()[0]]
            for step in steps:
                self.act(world, rule, *step); rule.step(*step)
                seen.append(self.settle(world)); wanted.append(rule.look()[0])
            self.assertEqual(list(speeds), wanted, name) # the copy of the rule is the approved one
            self.assertEqual(list(speeds), seen, name)

    def test_whatever_they_do_it_is_the_rule(self):
        import random
        dice = random.Random(29122026)
        states = ("rides", "stands", "rests", "captive", "window", "fight", "loading", "off")
        for game in range(250):
            start = [dice.choice(states[:2]) for _ in range(1 + game % 6)]
            rule, world, done = Rule(start), self.world(start), [start]
            for _ in range(20):
                i, chance = dice.randrange(len(start)), dice.random()
                step = ("ctrl", i) if chance < .35 else ("space", i) if chance < .55 else ("click", i) if chance < .7 else ("state", i, dice.choice(states))
                before = rule.look()[0]
                self.act(world, rule, *step); rule.step(*step); done.append(step)
                speed, P = rule.look()[0], rule.players
                if not any(p[0] not in rule.AWAY + ("fight",) for p in P) and not any(p[0] == "loading" for p in P): # nobody is connected to the map
                    self.settle(world); continue
                self.assertEqual(speed, self.settle(world), done)
                self.assertEqual([p[1] for p in P], [n + 1 in world.players and world.player_slots.get((n + 1, slot_player_coop_fast), 0) == 1 for n in range(len(P))], done)
                gesture = step[0] == "ctrl" or step[0] == "state" and step[2] in rule.AUTO or all(p[0] in rule.AUTO + rule.AWAY for p in P)
                if speed > 1:
                    self.assertTrue(all(rule.yes(p) for p in P if rule.goes(p)) and not any(p[0] in ("fight", "window") for p in P), done)
                    self.assertTrue(before > 1 or gesture, done) # never by itself
                if step[0] == "space" and P[i][0] in rule.MAP: self.assertNotEqual(before > 0, speed > 0, done)

    def test_who_left_the_game_in_the_middle_of_a_battle_does_not_count(self):
        world = self.world(("rides", "fight"))
        world.hurry(1)
        self.assertEqual(1, self.settle(world)) # refused
        world.at_battle.clear() # the server of the battle has not seen him for a while
        world.seconds(5)
        world.hurry(1)
        self.assertEqual(coop_fast_times, self.settle(world))

    def test_on_the_way_to_a_battle_he_is_busy_already(self):
        world = self.world(("rides", "rides"))
        party = world.party(2)
        world.parties[party, slot_party_coop_battle] = 1; world.turn()
        del world.players[2]; world.parties[party, slot_party_coop_player] = 0
        world.seconds(20); world.hurry(1)
        self.assertEqual(1, self.settle(world)) # his computer still loads the battle
        world.now += coop_entry_timeout_ms; world.seconds(2); world.hurry(1)
        self.assertEqual(coop_fast_times, self.settle(world)) # he never arrived there

    def test_the_clients_hear_what_everybody_does(self):
        world = self.world(("rides", "stands", "rests"))
        del world.sent[:]; world.seconds(2)
        self.assertEqual([], world.told(10)) # only when something changes
        world.hurry(1); world.turn()
        heard = world.told(10)
        self.assertEqual([1, 2, 3], [player for player, _ in heard])
        rows = heard[0][1][3:]
        self.assertEqual((coop_max_players, [coop_ts_rides * 2 + 1, coop_ts_stands * 2, coop_ts_rests * 2]), (len(rows), rows[:3]))
        del world.sent[:]; world.space(2); world.turn()
        self.assertEqual([coop_time_paused, 1], world.told(10)[0][1][:2]) # who it was


class EngineTests(unittest.TestCase):
    """L17: the turn of the server has two sources, the engine (60 a second, each moves the parties once) and the "wtick" of the launcher
    (20 a second, moves nothing). The real coop_meet_watch looks whether he rides."""
    FAST = 1 + coop_fast_times

    def world(self):
        world = World(1)
        world.now, world.place, world.riding, world.frames = 100000, 5000, True, 0
        base = world.extra_op
        def extra(code, args, get, put):
            if code == op.party_get_position: return True
            if code == op.position_get_x: put(args[0], world.place)
            elif code == op.position_get_y: put(args[0], 5000)
            else: return base(code, args, get, put)
            return True
        world.extra_op = extra
        world.stubs["coop_server_enforce_party_locks"] = lambda: world.run("coop_meet_watch", 1, world.party(1))
        world.stubs["coop_trace_tick_end"] = lambda *a: world.values.__setitem__("$g_coop_tr_src", 0) # as the real one
        world.strings[header_common.s0] = "wtick"
        return world

    def frames(self, world, count):
        """The speed of each frame in which the engine moves the parties."""
        seen = []
        for _ in range(count):
            world.frames += 1; world.now += 17
            if world.frames % 3 == 0: world.run("coop_console_command", 0, 1)
            world.run("coop_server_realtime_tick")
            seen.append(world.stopped)
            if world.riding and world.stopped != 1: world.place += 25
        return seen

    def test_the_fast_world_does_not_flicker(self):
        world = self.world()
        self.frames(world, 10); world.hurry(1); del world.sent[:]
        self.assertEqual([self.FAST] * 60, self.frames(world, 60))
        self.assertEqual(1, len(world.told(8))) # his client hears of it once
        world.hurry(1, 0)
        self.assertEqual([0] * 60, self.frames(world, 60))

    def test_space_in_mid_ride_always_pauses(self):
        for before in range(10, 16):
            world = self.world()
            self.frames(world, before); world.space(1)
            self.assertEqual([1] * 10, self.frames(world, 10), before)
            world.space(1)
            self.assertEqual([0] * 10, self.frames(world, 10), before)

    def test_who_comes_out_of_a_town_does_not_set_the_world_going(self):
        """L24: he is put before the gate after coop_meet_watch has looked. The next turn took that for a ride: the world ran for a second."""
        for frame in range(3): # whichever turn it is, of the engine or of the wtick
            world = self.world()
            world.riding, world.leaves = False, False
            def locks():
                world.run("coop_meet_watch", 1, world.party(1))
                if world.leaves: world.place, world.leaves = 9000, False
            world.stubs["coop_server_enforce_party_locks"] = locks
            world.player_slots[1, slot_player_coop_center] = TOWN + 1
            self.frames(world, 120 + frame)
            world.player_slots[1, slot_player_coop_center] = 0; world.leaves = True
            self.assertEqual([1] * 120, self.frames(world, 120), frame)
            world.click(1); world.riding = True # and the click after that works as ever
            self.assertEqual([0] * 60, self.frames(world, 60))
            world.riding = False # he arrives: the second in which he meets whom he rode to stays
            seen = self.frames(world, 120)
            self.assertTrue(50 <= seen.count(0) <= 65 and seen[-1] == 1, seen)

    def test_the_world_waits_for_who_loads_the_map(self):
        """L17: from a battle back to the map. He is there while he still loads, and nothing moves before he does something."""
        world = self.world()
        party = world.party(1)
        self.frames(world, 5); world.riding = False
        world.parties[party, slot_party_coop_battle] = 1; self.frames(world, 5)
        world.player_slots[1, slot_player_coop_state] = coop_state_joined
        world.parties[party, slot_party_coop_battle] = 0
        world.place = 9000 # put back on the map
        self.assertEqual([1] * 60, self.frames(world, 60)) # loads
        world.player_slots[1, slot_player_coop_state] = coop_state_hello_ok
        self.assertEqual([1] * 120, self.frames(world, 120)) # looks around
        world.click(1); world.riding = True
        self.assertEqual([0] * 60, self.frames(world, 60))

    def test_no_second_after_a_window(self):
        """L17: "Return to the map" let the world run for a second, and a village menu opened by itself."""
        for slot in (slot_party_coop_in_post_btl, slot_party_coop_mnu_active):
            for at in range(3): # whichever turn comes first
                world = self.world()
                world.parties[world.party(1), slot] = 1
                self.assertEqual({1}, set(self.frames(world, 60 + at)[1:]))
                world.riding = False
                world.parties[world.party(1), slot] = 0
                world.place += 200 # a gate or the end of captivity puts him beside the place: that is no ride
                self.assertEqual([1] * 90, self.frames(world, 90))

    def test_who_loads_does_not_hold_his_friend(self):
        world = World(2)
        world.player_slots[2, slot_player_coop_state] = coop_state_joined
        self.assertEqual({0}, set(world.seconds(3)))
        world.hurry(1)
        self.assertEqual(self.FAST, world.turn())
        world.hurry(1, 0)
        world.ride(1, 0); world.ride(2, 0)
        self.assertEqual(1, world.seconds(2)[-1])
        world.parties[world.party(1), slot_party_coop_mnu_rest_on] = 1
        self.assertEqual(1 + coop_rest_times, world.turn())

    def test_nobody_touches_him_before_he_does_something(self):
        def arrived():
            world = World(2) # the friend rides, so the world goes on
            world.parties[world.party(1), slot_party_coop_fresh] = 1
            world.ride(1, 0); world.turn(); world.turn()
            return world
        fresh = lambda world: world.parties[world.party(1), slot_party_coop_fresh]
        world = arrived(); world.seconds(30)
        self.assertEqual((0, 1), (world.stopped, fresh(world)))
        for act in (lambda w: w.click(1), lambda w: w.space(1), lambda w: w.ride(1),
                    lambda w: w.parties.__setitem__((w.party(1), slot_party_coop_mnu_rest_on), 1)):
            world = arrived(); act(world); world.turn()
            self.assertEqual(0, fresh(world))
        for name in ("cf_coop_def_prey", "cf_coop_may_meet"): # who sees and hunts him, and what opens when they touch
            self.assertIn("%d" % slot_party_coop_fresh, repr(SCRIPTS[name]))
        joins = [name for name, ops in SCRIPTS.items() if repr((op.party_set_slot, ":party", slot_party_coop_fresh, 1)) in repr(ops)]
        self.assertEqual(1, len(joins))

    def test_who_has_arrived_stands(self):
        world = self.world()
        self.frames(world, 10); world.riding = False
        self.frames(world, 2)
        self.assertEqual(0, world.parties[world.party(1), slot_party_coop_rides])
        self.assertEqual(1, self.frames(world, 90)[-1])


class ClientTests(unittest.TestCase):
    def client(self, **values):
        client = WarHost({})
        client.is_server, client.presentation, client.keys, client.free = False, None, {key_space}, True
        client.values["$g_coop_boot_guard_done"] = 1
        client.values.update(("$" + name, value) for name, value in values.items())
        def early(code, args, get, put):
            if code in (op.key_clicked, op.key_is_down): return get(args[0]) in client.keys
            if code == op.map_free: return client.free
        client.early_op = early
        return client

    def frame(self, client):
        """What the frame of the map sends: the condition of the trigger first, as in the engine."""
        trigger, = [t for t in triggers if (op.call_script, "script_coop_client_rest_frame") in t[4]]
        del client.sent[:]
        if client.execute(parse_block(trigger[3])[0], {}, []): client.execute(parse_block(trigger[4])[0], {}, [])
        return [[value for value, _ in packet][1:] for event, packet in client.sent if event == coop_ev_c2s_camp_action]

    def test_space_on_the_map_asks(self):
        client = self.client()
        for state, wish in ((coop_time_runs, 2), (coop_time_fast, 2), (coop_time_paused, 1), (coop_time_stands, 1)):
            client.values["$g_coop_paused"] = state
            self.assertEqual([[10, wish]], self.frame(client))
        client.keys = {key_left_mouse_button}
        self.assertEqual([[12, 0]], self.frame(client)) # a click counts only where the world stands
        client.values["$g_coop_paused"] = coop_time_runs
        self.assertEqual([], self.frame(client))
        client.keys = set()
        self.assertEqual([], self.frame(client))
        client.keys = {key_left_control, key_u} # the recovery is as before
        self.assertEqual([[6, 999]], self.frame(client))

    def test_space_elsewhere_does_not_ask(self):
        for busy in ({"g_coop_boot_guard_done": 0}, {"g_coop_nm_active": 1}, {"nr_window": 1}, {"g_coop_in_center": 1}):
            client = self.client(**busy)
            client.stubs["coop_client_map_boot_tick"] = lambda: None
            self.assertEqual([], self.frame(client), busy)
        for window in ("dialog", "loading", "battle_join", "chat"):
            client = self.client()
            client.presentation = "prsnt_coop_" + window
            self.assertEqual([], self.frame(client), window)
        client = self.client()
        client.free = False
        self.assertEqual([], self.frame(client))
        for control in (key_left_control, key_right_control): # L11f
            client = self.client()
            client.keys = {key_space, control}
            self.assertEqual([[10, 2]], self.frame(client))

    def ctrl(self, client, with_it=(), key=key_left_control, wait=25):
        """Ctrl down, something else with it, Ctrl up. What was sent meanwhile."""
        sent = []
        for keys in ({key}, {key} | set(with_it), {key}, set()):
            client.keys = keys
            sent += self.frame(client)
            client.now += wait
        return sent

    def test_ctrl_counts_when_it_is_let_go(self):
        for control in (key_left_control, key_right_control):
            client = self.client(g_coop_tm_speed=1)
            client.now, client.keys = 5000, {control}
            for _ in range(200):
                self.assertEqual([], self.frame(client)); client.now += 25
            client.keys = set()
            self.assertEqual([[11, 1]], self.frame(client))
            self.assertEqual([], self.frame(client))

    def test_ctrl_with_something_else_is_no_wish_for_speed(self):
        for key, orders in ((key_d, []), (key_u, [[6, 999]]), (key_space, [[10, 2]]), (key_left_mouse_button, [])):
            client = self.client(g_coop_tm_speed=1)
            client.now = 5000
            self.assertEqual(orders, self.ctrl(client, [key]), key)
            self.assertEqual([[11, 1]], self.ctrl(client)) # the next one counts again

    def test_ctrl_of_another_window_is_no_wish_for_speed(self):
        client = self.client(g_coop_tm_speed=1)
        client.now, client.keys = 5000, {key_left_control}
        self.frame(client)
        client.values["$nr_window"] = 1; client.now += 25; self.frame(client)
        client.values["$nr_window"] = 0; client.now += 25; client.keys = set()
        self.assertEqual([], self.frame(client))
        client.keys = {key_left_control}; self.frame(client)
        client.now += 5000; client.keys = set() # the engine showed something on top: the map had no frame
        self.assertEqual([], self.frame(client))
        client.free = False
        self.assertEqual([], self.ctrl(client))

    def hears(self, client, paused, rows, by=coop_time_nobody):
        """The message of the server. Returns what stands above the button now, and in a moment."""
        client.message = iter([paused, by, coop_max_players] + list(rows) + [0] * (coop_max_players - len(rows)))
        client.run("coop_time_recv")
        return self.reads(client)

    def reads(self, client):
        """The line above the button: at once, and when what has just happened is old."""
        lines = [self.look(client)["line"]]
        client.now += coop_time_flash_ms
        lines.append(self.look(client)["line"])
        return [line for n, line in enumerate(lines) if line and line not in lines[:n]]

    def trigger(self, client, kind, *args):
        """A trigger of the presentation on the map. Returns nothing; client.overlays = what the engine would draw."""
        (_, _, _, blocks), = coop_time_presentations
        body, = [ops for when, ops in blocks if when == kind]
        client.trigger_args = args
        client.inside = True
        client.execute(parse_block(body)[0], {}, [])
        client.inside = False
        self.assertEqual(client.unit, 100) # the rest of the module goes on with its own

    def look(self, client):
        """One frame. Returns what he sees: label, dark, line, ticks (from the left), list (from the top)."""
        if not client.overlays: self.trigger(client, header_triggers.ti_on_presentation_load)
        self.trigger(client, header_triggers.ti_on_presentation_run)
        seen = [o for o in client.overlays if o["display"]]
        value = lambda name: client.overlays[client.values["$g_coop_tm_o_" + name]]
        shown = lambda name, what: value(name)[what] if value(name)["display"] else None
        ticks = sorted((o["at"][0], o["mesh"] == ID_meshes.mesh_checkbox_on) for o in seen if o.get("mesh") in (ID_meshes.mesh_checkbox_on, ID_meshes.mesh_checkbox_off))
        first = client.values["$g_coop_tm_o_list"]
        rows = [o for o in client.overlays[first:first + coop_max_players] if o["display"]]
        return dict(label=shown("label", "text"), dark=value("dark")["display"], line=shown("line", "text"), ticks=[on for _, on in ticks],
                    list=[o["text"] for o in sorted(rows, key=lambda o: -o["at"][1])], seen=len(seen), button=value("button"))

    def reader(self):
        client = self.client(g_coop_my_party=ID_parties.p_coop_player_00)
        client.party_names = {ID_parties.p_coop_player_00 + i: "Player%d" % (i + 1) for i in range(coop_max_players)}
        client.overlays, client.inside, client.unit, client.now, before = [], False, 100, 5000, client.early_op
        client.keys = set()
        names = {number: name for name, number in vars(ID_strings).items() if name.startswith("str_coop_tm_")}
        words = {"str_" + name: text for name, text in coop_v49_strings}
        def text(number):
            """The text with its {}: {s55}, {reg12}, {reg11?a:b}."""
            regs = client.values
            out = re.sub(r"\{reg(\d+)\?([^:}]*):([^}]*)\}", lambda m: m[2] if regs[header_common.reg0 + int(m[1])] else m[3], words[names[number]])
            out = re.sub(r"\{reg(\d+)\}", lambda m: str(regs[header_common.reg0 + int(m[1])]), out)
            return re.sub(r"\{s(\d+)\}", lambda m: client.strings[header_common.s0 + int(m[1])], out)
        def early(code, args, get, put):
            if code == op.str_store_string and not str(args[1]).startswith("@") and get(args[1]) in names: client.strings[args[0]] = text(get(args[1])); return True
            if code == op.str_clear: client.strings[args[0]] = ""; return True
            if code == op.set_fixed_point_multiplier: client.unit = get(args[0]); return True
            if code == op.convert_to_fixed_point: put(args[0], get(args[0]) * client.unit); return True
            if code in (op.store_trigger_param_1, op.store_trigger_param_2): put(args[0], client.trigger_args[code - op.store_trigger_param_1]); return True
            if code in (op.position_set_x, op.position_set_y): client.place[code == op.position_set_y] = get(args[1]); return True
            if code in (op.create_image_button_overlay, op.create_mesh_overlay, op.create_text_overlay):
                self.assertTrue(client.inside)
                client.overlays.append(dict(display=1, **{"text" if code == op.create_text_overlay else "mesh": "" if code == op.create_text_overlay else get(args[1])}))
                put(args[0], len(client.overlays) - 1); return True
            fields = {op.overlay_set_display: "display", op.overlay_set_color: "colour", op.overlay_set_alpha: "alpha", op.overlay_set_position: "at",
                      op.overlay_set_size: "size", op.overlay_set_text: "text"}
            if code in fields:
                self.assertTrue(client.inside, "an overlay operation outside of the presentation: a crash in the game")
                what = client.strings.get(args[1]) if code == op.overlay_set_text and args[1] in client.strings else None
                if code == op.overlay_set_text and what is None: what = text(get(args[1]))
                if fields[code] in ("at", "size"): self.assertEqual(1000, client.unit); what = tuple(client.place)
                client.overlays[get(args[0])][fields[code]] = get(args[1]) if what is None else what
                return True
            return before(code, args, get, put)
        client.early_op, client.place = early, [0, 0]
        return client

    def test_he_reads_who_asks_and_why_it_is_slow(self):
        ride, fight, rest, stand = (n * 2 for n in (coop_ts_rides, coop_ts_fight, coop_ts_rests, coop_ts_stands))
        client = self.reader()
        self.assertEqual([], self.hears(client, coop_time_runs, [ride, ride]))
        self.assertEqual(["Player2 wants 3x (Ctrl)"], self.hears(client, coop_time_runs, [ride, ride + 1]))
        self.assertEqual(["3x: everyone agrees"], self.hears(client, coop_time_fast, [ride + 1, ride + 1]))
        self.assertEqual(["1x: Player2 took back 3x", "3x: 1 of 2 agree"], self.hears(client, coop_time_runs, [ride + 1, ride]))
        self.assertEqual(["3x: everyone agrees"], self.hears(client, coop_time_fast, [ride + 1, ride + 1]))
        self.assertEqual(["1x: Player2 is in battle"], self.hears(client, coop_time_runs, [ride, fight]))
        self.assertEqual([], self.ctrl(client)) # refused here already
        self.assertEqual(["No 3x: Player2 is in battle"], self.reads(client))
        self.assertEqual([], self.hears(client, coop_time_fast, [ride + 1, stand])) # alone: the button says it
        self.assertEqual([[11, 0]], self.ctrl(client))
        self.assertEqual([], self.hears(client, coop_time_runs, [ride, stand]))
        self.assertEqual([[11, 1]], self.ctrl(client))
        self.assertEqual(["Paused by Player2"], self.hears(client, coop_time_paused, [ride, ride], 1))
        self.assertEqual([], self.ctrl(client))
        self.assertEqual(["Paused: press Space first", "Paused by Player2"], self.reads(client))
        self.assertEqual(["Player2 ended the pause"], self.hears(client, coop_time_runs, [ride, ride], 1))
        self.assertEqual(["10x: everyone is resting"], self.hears(client, coop_time_rests, [rest, rest]))
        self.assertEqual(["Nobody is moving"], self.hears(client, coop_time_stands, [stand, stand]))

    def test_the_button_shows_what_goes_on(self):
        ride, window, stand = (n * 2 for n in (coop_ts_rides, coop_ts_window, coop_ts_stands))
        client = self.reader()
        self.assertEqual(0, self.look(client)["seen"]) # nothing before the first message
        self.hears(client, coop_time_runs, [ride, ride])
        see = lambda: {k: v for k, v in self.look(client).items() if k in ("label", "dark", "ticks")}
        self.assertEqual(dict(label="1x", dark=0, ticks=[]), see())
        self.hears(client, coop_time_runs, [ride + 1, ride, stand])
        self.assertEqual(dict(label="1x", dark=0, ticks=[True, False]), see()) # who stands has no vote
        self.hears(client, coop_time_fast, [ride + 1, ride + 1, stand])
        self.assertEqual(dict(label="3x", dark=0, ticks=[True, True]), see())
        self.hears(client, coop_time_paused, [ride, ride, stand], 0)
        self.assertEqual(dict(label="Paused", dark=1, ticks=[]), see())
        # the mouse on it: the list, and no line
        button = client.values["$g_coop_tm_o_button"]
        self.hears(client, coop_time_runs, [ride + 1, window, 0]) # the third one has left
        self.trigger(client, header_triggers.ti_on_presentation_mouse_enter_leave, button, 0)
        look = self.look(client)
        self.assertEqual((["Player1: riding, 3x", "Player2: in a menu", "Player3: offline"], None), (look["list"], look["line"]))
        self.trigger(client, header_triggers.ti_on_presentation_mouse_enter_leave, button, 1)
        self.assertEqual([], self.look(client)["list"])
        # not on the open map: nothing at all, and the mouse is forgotten
        self.trigger(client, header_triggers.ti_on_presentation_mouse_enter_leave, button, 0)
        for name in "g_coop_resting", "g_coop_nm_active", "nr_window", "g_coop_in_center":
            client.values["$" + name] = 1
            self.assertEqual((0, 0), (self.look(client)["seen"], client.values["$g_coop_tm_hover"]), name)
            client.values["$" + name] = 0
            self.assertEqual("1x", self.look(client)["label"])

    def test_a_click_on_the_button_is_space_and_nothing_else(self):
        client = self.reader()
        self.hears(client, coop_time_runs, [coop_ts_rides * 2])
        button = client.values["$g_coop_tm_o_button"]
        orders = lambda: [[value for value, _ in packet][1:] for event, packet in client.sent if event == coop_ev_c2s_camp_action]
        for state, wish in ((coop_time_runs, 2), (coop_time_fast, 2), (coop_time_paused, 1), (coop_time_stands, 1)):
            client.values["$g_coop_paused"] = state
            self.trigger(client, header_triggers.ti_on_presentation_mouse_enter_leave, button, 0)
            client.keys = {key_left_mouse_button}
            self.assertEqual([], self.frame(client)) # not a click on the map as well
            client.keys = set()
            del client.sent[:]
            self.trigger(client, header_triggers.ti_on_presentation_event_state_change, button)
            self.assertEqual([[10, wish]], orders())
            self.trigger(client, header_triggers.ti_on_presentation_mouse_enter_leave, button, 1)
        client.keys = {key_left_mouse_button}
        self.assertEqual([[12, 0]], self.frame(client)) # beside it: as before

    def test_every_movement_ends_where_it_began(self):
        client = self.reader()
        self.hears(client, coop_time_runs, [coop_ts_rides * 2])
        still = lambda: {k: self.look(client)["button"][k] for k in ("at", "size")}
        home = still()
        for kind in 1, 2, 3, 4:
            client.run("coop_time_move", kind)
            moved = []
            for _ in range(30): moved.append(still()); client.now += 16
            self.assertTrue(any(m != home for m in moved), kind)
            self.assertEqual(home, moved[-1], kind)
            self.assertLess(max(abs(m["at"][0] - home["at"][0]) for m in moved), 10)

    def test_what_the_server_says_is_what_the_client_reads(self):
        world = World(3)
        world.turn(); world.hurry(2); world.turn()
        client = self.reader()
        _, values = world.told(10)[-1]
        client.message = iter(values)
        client.run("coop_time_recv")
        self.assertRaises(StopIteration, next, client.message)
        self.assertEqual((3, 1, 1), tuple(client.values["$g_coop_tm_" + name] for name in ("votes", "yes", "asks")))

    def test_a_window_is_told_when_it_opens_and_when_the_map_is_back(self):
        client = self.client(g_coop_map_frames=0)
        client.stubs["nr_capture_cheat"] = client.stubs["coop_client_party_watch"] = lambda *a: None
        client.local_player, client.players[1] = 1, (1001, ID_parties.p_coop_player_00, ID_troops.trp_coop_player_00)
        client.values["$nr_window"] = 1
        def told():
            return [[value for value, _ in packet][1:] for event, packet in client.sent if event == coop_ev_c2s_camp_action]
        for _ in range(5): client.run("coop_client_map_top")
        self.assertEqual([[12, 1]], told())
        self.assertEqual(1, [name for name, ops in SCRIPTS.items() if repr((op.call_script, "script_coop_client_window_say", 1)) in repr(ops)].count("wse_window_opened"))


    def test_space_that_ends_a_rest_is_not_a_pause_too(self):
        client, picks = self.client(g_coop_resting=1), []
        client.stubs["coop_client_nm_send"] = picks.append
        self.assertEqual([], self.frame(client))
        self.assertEqual(([coop_menu_pick_wake], 0), (picks, client.values["$g_coop_resting"]))


class ClockTests(unittest.TestCase):
    def client(self, clock):
        client = WarHost({})
        client.is_server, client.clock, client.texts, client.asked, client.stopped = False, clock, [], 0, 0
        def early(code, args, get, put):
            if code == op.get_campaign_time: put(args[0], client.clock)
            elif code == op.set_campaign_time: client.clock = get(args[0])
            elif code == op.stop_time: client.stopped = get(args[0])
            elif code == op.display_message: client.texts.append(args[0])
            else: return None
            return True
        client.early_op = early
        client.stubs["coop_link_client_log"] = lambda *a: None
        client.stubs["coop_client_party_ask"] = lambda: setattr(client, "asked", client.asked + 1)
        return client

    def hear(self, client, *values):
        """What follows the kind goes to the script that coop_ev_s2c_chat picks for it."""
        client.message = iter(values[1:])
        client.run({6: "coop_clock_recv", 8: "coop_pause_recv"}[values[0]])

    def frames(self, client, count):
        """The engine: it adds the time of a frame unless stop_time was called, and runs a trigger of interval 0 only when the clock is not
        behind its last run (mbTriggerManager::execute). client.heard = the frames in which the map could read a key."""
        seen = []
        for _ in range(count):
            client.clock += 0 if client.stopped else 277
            if client.clock >= getattr(client, "ran_at", 0):
                client.ran_at, client.heard = client.clock, getattr(client, "heard", 0) + 1
                client.run("coop_clock_ease")
            seen.append(client.clock)
        return seen

    def test_the_clock_stands_during_the_pause_and_goes_on_without_a_leap(self):
        stop = 137 * 100000 + 42000
        client = self.client(stop + 900) # a little ahead
        client.values["$g_coop_clock_off"] = 700 # a difference was just being made up for
        self.hear(client, 8, 1, 137, 42000)
        here = self.frames(client, 2)[-1] # it stands where it is: never back
        self.assertLessEqual(stop + 900, here)
        for second in range(5):
            self.assertEqual({here}, set(self.frames(client, 90)))
            self.hear(client, 6, 137, 42000)
        self.assertEqual(5, client.asked) # the party is still asked for once a second
        self.hear(client, 8, 0, 137, 42000)
        seen = self.frames(client, 90)
        self.assertGreater(min(b - a for a, b in zip(seen, seen[1:])), 0)
        self.assertAlmostEqual(stop + 90 * 277, seen[-1], delta=277) # the engine needs one frame to go on
        self.assertEqual(["str_coop_l11_pause_on", "str_coop_l11_pause_off"], client.texts)

    def test_the_map_hears_every_key_however_long_the_world_stands(self):
        """27.12.2026: after a minute 2 of 100 frames read the keys, so neither Space nor a click ended the pause."""
        for state in (coop_time_paused, coop_time_stands):
            for ahead in (0, 900, 24000, -5000):
                client = self.client(137 * 100000 + 42000 + ahead)
                self.frames(client, 10)
                self.hear(client, 8, state, 137, 42000)
                client.heard = 0
                for second in range(60):
                    self.frames(client, 90)
                    self.hear(client, 6, 137, 42000)
                self.assertEqual(60 * 90, client.heard)
                client.stopped = 0 # a scene in between: mbTacticalWindow::reset
                self.frames(client, 90)
                self.assertEqual((61 * 90, 1), (client.heard, client.stopped))

    def test_the_log_tells_where_the_client_got_ahead(self):
        client = self.client(137 * 100000)
        lines = []
        client.stubs["coop_link_client_log"] = lambda stage, code: lines.append((stage, code)) if stage >= 153 else None
        self.hear(client, 8, coop_time_stands, 137, 0)
        self.frames(client, 90)
        self.hear(client, 6, 137, 0)
        self.assertEqual([], lines)
        client.clock += 40000 # counted where no frame of the map saw it
        self.hear(client, 6, 137, 0)
        self.assertEqual([(153, 40277), (154, 0), (155, coop_time_stands)], lines)
        self.frames(client, 90)
        self.hear(client, 6, 137, 0)
        self.assertEqual(3, len(lines)) # once for each time it grows

    def test_the_clock_runs_with_the_fast_world(self):
        start = 137 * 100000
        client = self.client(start + 500)
        self.hear(client, 8, 2, 137, 0)
        k = 277 * coop_fast_times
        self.assertAlmostEqual(start + k * 90, self.frames(client, 90)[-1], delta=1)
        self.hear(client, 6, 137 + (90 * k + 2000) // 100000, (90 * k + 2000) % 100000) # the server is a little ahead
        seen = self.frames(client, 60)
        self.assertEqual(start + 150 * k + 2000, seen[-1])
        self.assertLessEqual(max(b - a for a, b in zip(seen, seen[1:])), k + coop_clock_step)
        self.hear(client, 6, 142, 0) # a leap is not taken three times
        self.assertEqual(142 * 100000 + k, self.frames(client, 1)[0])
        self.hear(client, 8, 0, 142, 5000)
        self.assertEqual(14205000 + 277, self.frames(client, 1)[0])
        self.assertEqual([], client.texts)

    def test_who_comes_in_gets_the_hour_and_reads_only_that_it_stands(self):
        for state, texts in ((0, []), (1, ["str_coop_l11_pause_on"]), (2, [])):
            client = self.client(0)
            self.hear(client, 8, state, 137, 42000)
            self.assertEqual((13742000, texts), (client.clock, client.texts))

    def test_what_the_server_sends_is_what_the_client_reads(self):
        world = World(1)
        world.space(1)
        world.turn()
        client = self.client(0)
        self.hear(client, 8, *world.told(8)[-1][1])
        self.assertEqual((world.clock, 1), (client.clock, client.values["$g_coop_paused"]))


class SaveTests(unittest.TestCase):
    """L10h O1: a save waits until everybody stands. The order (get_party_ai_behavior) never shows the click of a player."""
    def quiet(self, world):
        world.run("coop_save_quiet")
        return world.values[header_common.reg0]

    def test_who_rides_holds_the_save_and_who_stands_does_not(self):
        world = World(2)
        for order in (HOLD, TRAVEL): # neither the order nor an old click counts
            world.order[world.party(1)] = order
            for rides, quiet in (((0, 0), 1), ((1, 0), 0), ((0, 1), 0)):
                for player in (1, 2): world.parties[world.party(player), slot_party_coop_rides] = rides[player - 1]
                self.assertEqual(quiet, self.quiet(world), (order, rides))
        world.parties[world.party(2), slot_party_coop_battle] = 1 # in a battle his party does not ride, the other one stands on the map
        self.assertEqual(1, self.quiet(world))

    BUSY = {"town": lambda w, p: w.player_slots.__setitem__((p, slot_player_coop_center), TOWN + 1),
            "menu": lambda w, p: w.parties.__setitem__((w.party(p), slot_party_coop_mnu_active), 5),
            "talk": lambda w, p: w.parties.__setitem__((w.party(p), slot_party_coop_interact_with), 900),
            "battle": lambda w, p: w.parties.__setitem__((w.party(p), slot_party_coop_battle), 1),
            "loads": lambda w, p: w.player_slots.__setitem__((p, slot_player_coop_state), coop_state_joined),
            "rest": lambda w, p: w.parties.__setitem__((w.party(p), slot_party_coop_mnu_rest_on), 1),
            "captive": lambda w, p: w.parties.__setitem__((w.party(p), slot_party_coop_captive), 900)}

    def test_everybody_has_to_be_busy(self):
        for name, busy in self.BUSY.items():
            world = World(2) # an old mark of a ride stays while he is inside
            busy(world, 1)
            self.assertEqual(0, self.quiet(world), name) # the other one rides
            world.ride(2, 0)
            self.assertEqual(1, self.quiet(world), name) # stands
            for other in self.BUSY.values():
                world = World(2); busy(world, 1); other(world, 2)
                self.assertEqual(2, self.quiet(world), name)

    def test_a_window_does_not_stop_his_party(self):
        world = World(2)
        self.BUSY["town"](world, 2)
        world.window(1, 1)
        world.ride(1)
        self.assertEqual(0, self.quiet(world)) # C is open, but the world goes on and he rides
        world.values["$g_coop_paused"] = coop_time_stands
        self.assertEqual(2, self.quiet(world))

    def test_a_pause_counts_as_standing(self):
        world = World(1)
        self.assertEqual(0, self.quiet(world))
        world.values["$g_coop_paused"] = coop_time_paused
        self.assertEqual(1, self.quiet(world))

    def may(self, world, wait, since=None):
        world.now = 5000000
        world.values.update({"$g_coop_autosave_due": world.now - wait, "$g_coop_save_last_ms": world.now - (wait if since is None else since)})
        world.run("coop_save_may")
        return world.values[header_common.reg0]

    def test_how_long_a_save_waits(self):
        limits = {"busy": 60000, "stands": 180000, "rides": 600000}
        for state, limit in limits.items():
            world = World(1); world.ride(1, state == "rides")
            if state == "busy": self.BUSY["menu"](world, 1)
            self.assertEqual([0, 1], [self.may(world, limit - 1), self.may(world, limit)], state)
            self.assertEqual(0, self.may(world, 900000, since=59000), state) # never twice in a minute
            world.values["$g_coop_save_now"] = 1 # coop stop, or the last one leaves
            self.assertEqual(1, self.may(world, 1, since=1), state)

    def result(self, world, scene=2):
        meta = ID_parties.p_coop_player_00 + scene
        world.parties[meta, slot_battle_meta_active] = 0
        world.parties[meta, slot_battle_meta_peer_pending] = 1

    def test_a_result_forces_a_save_only_where_no_server_is_free(self):
        world = World(1)
        world.lua_results["coop_ipc_campaign_find_free"] = -1
        self.assertEqual(0, self.may(world, 70000)) # no result waits
        self.result(world)
        self.assertEqual(1, self.may(world, 1, since=coop_save_full_ms)) # in mid ride, and before the minute is over
        self.assertEqual(0, self.may(world, 1, since=coop_save_full_ms - 1)) # a save that failed is not tried in every turn
        world.lua_results["coop_ipc_campaign_find_free"] = 3
        self.assertEqual(0, self.may(world, 70000)) # he rides on, another server takes the next battle

    def test_the_world_wants_a_save_every_five_minutes_of_real_time(self):
        world = World(1); world.ride(1, 0); world.now = 1000000
        world.values.update({"$g_coop_save_last_ms": world.now, "$g_coop_autosave_due": 0})
        world.now += coop_autosave_every_ms - 1000
        world.turn()
        self.assertEqual(0, world.values["$g_coop_autosave_due"])
        world.now += 1000
        world.turn()
        self.assertEqual(world.now, world.values["$g_coop_autosave_due"])

    def test_the_launcher_only_asks(self):
        world = World(1); world.now = 1000000
        world.values.update({"$g_coop_save_last_ms": world.now - 300000, "$g_coop_autosave_due": 0, "$g_coop_ipc_save_slot": 0})
        logs, saves = [], []
        world.stubs["coop_server_log"] = lambda: logs.append(world.strings[header_common.s60])
        def run():
            saves.append(world.now); world.values[header_common.reg0] = 1
        world.stubs["coop_server_autosave_run"] = run
        def ask(text):
            world.strings[header_common.s0] = text
            world.run("coop_console_command", 0, 1)
            return logs[-1]
        self.assertIn("KAYIT_ODA: asked", ask("wask")) # he rides
        self.assertEqual((0, 1000000), (len(saves), world.values["$g_coop_autosave_due"]))
        self.BUSY["menu"](world, 1)
        self.assertIn("KAYIT_ODA: verified slot=0", ask("wask"))
        world.ride(1); world.parties[world.party(1), slot_party_coop_mnu_active] = 0
        self.assertIn("KAYIT_ODA: verified slot=0", ask("wsave")) # coop stop does not wait
        self.assertEqual(2, len(saves))

    def test_short_pauses_go_into_the_summary(self):
        world = World(1)
        del world.stubs["coop_server_stall_look"]
        world.now = 100000
        for gap, saved in ((0, 0), (25, 0), (39, 0), (40, 0), (149, 0), (170, 1)):
            if saved: world.values["$g_coop_save_last_ms"] = world.now
            world.now += gap
            world.run("coop_server_stall_look")
        self.assertEqual((2, 149), (world.values["$g_coop_gaps"], world.values["$g_coop_gap_max"]))


class WindowCloseTests(unittest.TestCase):
    """Every script that closes C, P or I tells the server; one that goes on with the window does not."""
    def setUp(self):
        from header_common import window_character, window_inventory, window_party
        self.character, self.inventory, self.roster = window_character, window_inventory, window_party
        self.client = client = WarHost({})
        client.is_server, client.local_player = False, 1
        client.players[1] = (1001, ID_parties.p_coop_player_00, ID_troops.trp_coop_player_00)
        client.stubs["nr_capture_cheat"] = lambda *a: None

    def says(self):
        """1 = closed, 2 = opened: what the server was told."""
        found = [[value for value, _ in packet][2] for event, packet in self.client.sent
                 if event == coop_ev_c2s_camp_action and packet[1][0] == 12]
        del self.client.sent[:]
        return found

    def test_the_close_reaches_the_server_once(self):
        world = World(1)
        world.window(1, 1)
        self.client.values["$nr_window"] = self.inventory
        self.client.run("nr_personal_finish")
        self.client.run("nr_personal_finish") # nothing is open any more
        self.assertEqual([1], self.says())
        world.window(1, 0)
        self.assertEqual(0, world.player_slots[1, slot_player_coop_window])

    def test_the_map_on_top_says_it_once(self):
        client = self.client
        client.values["$nr_window"] = self.character
        for frame in range(6): client.run("coop_client_map_top")
        self.assertEqual([1], self.says())

    def test_a_window_that_goes_on_stays_open(self):
        client = self.client
        client.values["$nr_window"] = self.character
        client.attributes[ID_troops.trp_coop_player_00, 0] = 8 # other than the snapshot: it is sent and taken again
        client.run("coop_client_window_tick")
        self.assertEqual(self.character, client.values["$nr_window"])
        self.assertEqual([], self.says())
        client.run("nr_personal_finish")
        self.assertEqual([1], self.says()) # the next close is told again

if __name__ == "__main__":
    unittest.main()
