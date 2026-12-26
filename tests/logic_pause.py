"""L11b: Space on the map stops the world. The compiled steps of the scripts run in memory, no game is started.
Runs in the box of run_all.sh, which puts test_coop_phase_ab.py (the campaign in memory) beside the module."""
import unittest

from module_coop_constants import *
from header_triggers import key_left_control, key_right_control, key_space, key_u
from module_triggers import triggers
from test_coop_phase_ab import ID_parties, ID_troops, SCRIPTS, WarHost, header_parties, op, parse_block

HOLD, TRAVEL = header_parties.ai_bhvr_hold, header_parties.ai_bhvr_travel_to_point
TOWN = ID_parties.p_town_1
QUIET = ("coop_server_stall_look", "coop_server_ipc_poll_tick", "coop_server_telemetry_tick", "coop_server_entry_poll",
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

    def space(self, player):
        self.message = iter((10, 0))
        self.run("coop_server_camp_action", player)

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


class ServerTests(unittest.TestCase):
    def test_alone_he_stops_the_world_and_a_second_space_lets_it_go(self):
        world = World(1)
        self.assertEqual(0, world.turn())
        world.space(1)
        self.assertEqual(HOLD, world.order[world.party(1)])
        self.assertEqual([1, 1], [world.turn(), world.turn()])
        self.assertEqual([], world.told(9)) # nobody has to wait for him
        world.space(1)
        self.assertEqual(0, world.turn())
        # each change once, with the hour of the server
        self.assertEqual([(1, [state, 137, 42000]) for state in (0, 1, 0)], world.told(8))

    def test_one_of_two_is_not_enough_and_the_others_hear_of_it_once(self):
        world = World(2)
        world.space(1)
        self.assertEqual([0, 0], [world.turn(), world.turn()])
        self.assertEqual([(1, ["Player1"]), (2, ["Player1"])], world.told(9))
        world.space(2)
        self.assertEqual(1, world.turn())
        self.assertEqual(2, len(world.told(9)))
        world.space(2)
        self.assertEqual(0, world.turn())

    def test_a_click_takes_the_request_back(self):
        world = World(2)
        world.space(1); world.space(2)
        self.assertEqual(1, world.turn())
        world.order[world.party(2)] = TRAVEL
        self.assertEqual(0, world.turn())
        world.order[world.party(2)] = HOLD # he arrived: no old request comes back
        self.assertEqual(0, world.turn())
        self.assertEqual(2, world.player_slots[1, slot_player_coop_pause]) # the other one still asks

    def test_who_leaves_does_not_hold_the_world(self):
        world = World(2)
        world.space(1)
        self.assertEqual(0, world.turn())
        gone = world.players.pop(2) # the one who did not ask
        self.assertEqual(1, world.turn())
        world.players[2] = gone
        world.players.pop(1) # the one who asked
        self.assertEqual(0, world.turn())
        world.players.clear()
        self.assertEqual(0, world.turn())

    def test_the_last_one_leaves_during_the_pause(self):
        world = World(1)
        world.space(1)
        self.assertEqual(1, world.turn())
        world.players.clear()
        self.assertEqual(0, world.turn())

    def test_both_places_that_begin_and_end_a_visit_forget_the_request(self):
        for name in ("coop_server_player_left",):
            text = repr(SCRIPTS[name])
            for slot in (slot_player_coop_pause, slot_player_coop_pause_told):
                self.assertIn(repr((op.player_set_slot, ":player_no", slot, 0)), text)
        joins = [name for name, ops in SCRIPTS.items() if repr((op.player_set_slot, ":player_no", slot_player_coop_rest_told, 0)) in repr(ops)]
        self.assertEqual(1, len(joins))
        for slot in (slot_player_coop_pause, slot_player_coop_pause_told):
            self.assertIn(repr((op.player_set_slot, ":player_no", slot, 0)), repr(SCRIPTS[joins[0]]))

    def test_who_is_not_on_the_map_does_not_count(self):
        party = lambda slot, value: lambda world: world.parties.__setitem__((world.party(2), slot), value)
        player = lambda slot, value: lambda world: world.player_slots.__setitem__((2, slot), value)
        for busy in (party(slot_party_coop_battle, 1), party(slot_party_coop_captive, 1), party(slot_party_coop_mnu_rest_on, 1),
                     party(slot_party_coop_mnu_active, 1), party(slot_party_coop_char_created, 0), party(slot_party_coop_in_post_btl, 1),
                     player(slot_player_coop_center, TOWN + 1), player(slot_player_coop_table, 1), player(slot_player_coop_state, 0)):
            world = World(2)
            world.space(1)
            self.assertEqual(0, world.turn())
            busy(world)
            self.assertEqual(1, world.turn())
            world.space(2) # and he cannot ask
            self.assertEqual(0, world.player_slots[2, slot_player_coop_pause])

    def test_who_goes_into_a_battle_during_the_pause_loses_his_request(self):
        world = World(2)
        world.space(1); world.space(2)
        self.assertEqual(1, world.turn())
        world.parties[world.party(2), slot_party_coop_battle] = 1
        self.assertEqual(1, world.turn())
        world.parties[world.party(2), slot_party_coop_battle] = 0 # he is back and has not asked again
        self.assertEqual(0, world.turn())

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


class ClientTests(unittest.TestCase):
    def client(self, **values):
        client = WarHost({})
        client.is_server, client.presentation, client.keys, client.free = False, None, {key_space}, True
        client.values["$g_coop_boot_guard_done"] = 1
        client.values.update(("$" + name, value) for name, value in values.items())
        def early(code, args, get, put):
            if code in (op.key_clicked, op.key_is_down): return args[0] in client.keys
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
        self.assertEqual([[10, 0]], self.frame(client))
        client.keys = set()
        self.assertEqual([], self.frame(client))
        client.keys = {key_left_control, key_u} # the recovery is as before
        self.assertEqual([[6, 999]], self.frame(client))

    def test_space_elsewhere_or_with_control_does_not_ask(self):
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
            self.assertEqual([], self.frame(client))

    def test_space_that_ends_a_rest_is_not_a_pause_too(self):
        client, picks = self.client(g_coop_resting=1), []
        client.stubs["coop_client_nm_send"] = picks.append
        self.assertEqual([], self.frame(client))
        self.assertEqual(([coop_menu_pick_wake], 0), (picks, client.values["$g_coop_resting"]))


class ClockTests(unittest.TestCase):
    def client(self, clock):
        client = WarHost({})
        client.is_server, client.clock, client.texts, client.asked = False, clock, [], 0
        def early(code, args, get, put):
            if code == op.get_campaign_time: put(args[0], client.clock)
            elif code == op.set_campaign_time: client.clock = get(args[0])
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
        seen = []
        for _ in range(count):
            client.clock += 277 # what the engine adds in a frame
            client.run("coop_clock_ease")
            seen.append(client.clock)
        return seen

    def test_the_clock_stands_during_the_pause_and_goes_on_without_a_leap(self):
        stop = 137 * 100000 + 42000
        client = self.client(stop + 900) # a little ahead
        client.values["$g_coop_clock_off"] = 700 # a difference was just being made up for
        self.hear(client, 8, 1, 137, 42000)
        for second in range(5):
            self.assertEqual({stop}, set(self.frames(client, 90)))
            self.hear(client, 6, 137, 42000)
        self.assertEqual(5, client.asked) # the party is still asked for once a second
        self.hear(client, 8, 0, 137, 42000)
        self.assertEqual([stop + 277 * n for n in range(1, 91)], self.frames(client, 90))
        self.hear(client, 6, 137, 42000 + 90 * 277)
        self.assertEqual(stop + 100 * 277, self.frames(client, 10)[-1])
        self.assertEqual(["str_coop_l11_pause_on", "str_coop_l11_pause_off"], client.texts)

    def test_who_comes_in_gets_the_hour_and_reads_only_that_it_stands(self):
        for state, texts in ((0, []), (1, ["str_coop_l11_pause_on"])):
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


if __name__ == "__main__":
    unittest.main()
