"""The village as in Native: the fugitive, the horse of a visitor, the gold counter, and the two measuring logs.
The compiled steps run in memory, no game is started. See logic_pause.py for the box."""
import io
import os
import unittest

from module_coop_constants import *
from module_constants import *
import header_common
import test_coop_phase_ab as campaign
from test_coop_phase_ab import (ArenaWorld, MenuBridgeTests, V44Tests, ID_items, ID_parties, ID_quests, ID_scripts, ID_troops, op)

VILLAGE = ID_parties.p_village_1
reg0 = header_common.reg0


class FugitiveTests(unittest.TestCase):
    def enter(self, night):
        g = V44Tests("test_the_quick_wedding_of_a_test_world").world()
        g.parties[ID_parties.p_coop_player_00 + 1, slot_party_coop_char_created] = 1
        g.player_slots[1, slot_player_coop_state] = coop_state_hello_ok
        g.distances[ID_parties.p_coop_player_00 + 1, VILLAGE] = 1
        for name in ("cf_coop_player_can_manage", "cf_coop_player_owns_party"):
            g.stubs[name] = lambda player, *a: g.values.__setitem__(reg0, ID_troops.trp_coop_player_00 + player)
        for name in ("coop_server_fix_stale_battle", "coop_server_dict_add_look", "coop_tn_dict", "nr_battle_marker", "coop_go_sent", "coop_server_log", "coop_link_log"):
            g.stubs[name] = lambda *a: None
        g.stubs["coop_night_trap"] = g.stubs["coop_feast_door"] = lambda *a: g.values.__setitem__(reg0, 0)
        g.stubs["cf_coop_server_session_ready"] = g.stubs["cf_coop_fugitive_here"] = lambda *a: True
        g.lua_results["coop_ipc_campaign_find_free"] = 3
        g.values["$g_coop_next_battle_id"] = 40
        base = g.extra_op
        g.extra_op = lambda code, args, get, put: night if code == op.is_currently_night else base(code, args, get, put)
        published = []
        def publish(slot, bid, d, ms):
            published.append(dict(g.dictionaries[d])); g.values[reg0] = 1
        g.stubs["coop_server_publish_session"] = publish
        g.run("coop_server_enter_scene_do", 1, VILLAGE, coop_scene_village)
        d, = published
        return [d["@npc_%d_ep" % k] for k in range(d["@npc_n"]) if d["@npc_%d_t" % k] == ID_troops.trp_fugitive]

    def test_the_fugitive_stands_where_native_puts_him_and_only_by_day(self):
        self.assertEqual([45], self.enter(False))
        self.assertEqual([], self.enter(True))

    def test_killing_him_in_the_village_costs_two_points_there(self):
        for outcome, cost in ((coop_outcome_victory, -2), (coop_outcome_defeat, 0)):
            h = MenuBridgeTests("test_the_fugitive_is_fought_from_the_menu_of_the_village")
            h.setUp()
            game, party, village, quest = h.game, h.party(1), h.villages[0], ID_quests.qst_hunt_down_fugitive
            game.quests[quest, slot_quest_coop_owner] = game.players[1][2]
            game.quests[quest, slot_quest_target_center] = village
            game.active_quests.add(quest)
            game.__dict__.setdefault("quest_states", {})[quest] = ""
            mine, other = [(village, slot_party_coop_personal_relation + p) for p in (party - ID_parties.p_coop_player_00, 2)]
            game.parties[mine] = game.parties[other] = 10
            game.parties[party, slot_party_coop_manhunt] = village + 1
            h.visit(1)
            game.run("coop_def_act", 1, coop_menu_act_manhunt)
            h.left(1)
            game.parties[party, slot_party_coop_mnu_active] = 0
            game.battle_end(1, outcome)
            game.run("coop_mnu_tick", 1)
            self.assertEqual("coop_manhunt_end", h.menu(1))
            self.assertEqual((10 + cost, 10), (game.parties[mine], game.parties[other]), outcome)


class VisitorHorseTests(unittest.TestCase):
    HORSE = ID_items.itm_saddle_horse

    def born(self, kind, player=1):
        """One player arrives at a visit. Returns the world, the kit given to the engine and what was moved."""
        g = ArenaWorld({}, {player: 70 + player})
        g.values["$g_coop_ar_state"] = 0
        d = g.dictionaries[7]
        d["@skind"], d["@pl_%d_eq8" % (70 + player)] = kind, self.HORSE
        g.player_slots[player, slot_player_coop_btl_spawned] = 0
        g.player_slots[player, slot_player_coop_btl_troop] = ID_troops.trp_coop_player_00 + player
        for name in ("coop_btl_bag_place", "coop_btl_sync_troop", "coop_server_log", "coop_link_log"):
            g.stubs[name] = lambda *a: None
        moved, base = [], g.extra_op
        def extra(code, args, get, put):
            if code == op.player_spawn_new_agent:
                horse = 200 if g.kit.get(player, {}).get(8) else -1
                g.agents[100] = {"troop": ID_troops.trp_coop_player_00 + player, "alive": True, "player": player, "team": 0, "horse": horse}
                if horse > 0: g.agents[horse] = {"alive": True, "beast": 1, "team": 0}
            elif code == op.player_get_agent_id: put(args[0], 100 if 100 in g.agents else -1)
            elif code == op.agent_set_position: moved.append(get(args[0]))
            elif code in (op.position_move_x, op.position_move_y, op.position_set_z_to_ground_level): pass
            elif code == op.remove_agent: g.agents.pop(get(args[0]))
            else: return base(code, args, get, put)
            return True
        g.extra_op = extra
        g.run("coop_btl_spawn_player", player)
        self.assertIn(100, g.agents)
        return g, g.kit.get(player, {}), moved

    def test_a_village_visitor_brings_his_horse(self):
        self.assertEqual(self.HORSE, self.born(coop_scene_village)[1].get(8))
        for kind in (coop_scene_tavern, coop_scene_castle, coop_scene_town):
            self.assertIsNone(self.born(kind)[1].get(8), kind)

    def test_the_second_rider_is_moved_with_his_horse(self):
        self.assertEqual([200], self.born(coop_scene_village, 1)[2])

    def test_the_horse_leaves_with_him(self):
        g = self.born(coop_scene_village)[0]
        g.agents[100]["items"] = [-1] * 4
        g.run("coop_btl_visitor_strip", 1)
        self.assertNotIn(200, g.agents)


class GoldCounterTests(unittest.TestCase):
    def test_the_engine_shows_no_gold_counter(self):
        folder = os.path.dirname(os.path.dirname(os.path.abspath(header_common.__file__)))
        with io.open(os.path.join(folder, "module_files", "module.ini"), encoding="utf-8", errors="replace") as ini:
            self.assertIn("show_multiplayer_gold = 0", ini.read().splitlines())


class ProbeTests(unittest.TestCase):
    def test_a_key_is_timed_once_when_the_new_state_arrives(self):
        g = ArenaWorld({}, {})
        lines, now = [], [1000]
        g.stubs["coop_metric_write"] = lambda: lines.append(g.strings[header_common.s59])
        base = g.extra_op
        def extra(code, args, get, put):
            if code == op.store_application_time: put(args[0], now[0]); return True
            return base(code, args, get, put)
        g.extra_op = extra
        g.values["$g_coop_paused"], g.values["$g_coop_key_rows"] = coop_time_runs, 0
        g.run("coop_key_mark", 1)
        g.run("coop_key_seen")
        now[0], g.values["$g_coop_paused"] = 1120, coop_time_paused
        g.run("coop_key_seen")
        g.run("coop_key_seen")
        self.assertEqual(1, len(lines))
        self.assertEqual((1, 120), (g.values["$g_coop_key_rows"], g.values[header_common.reg1]))
        g.run("coop_key_mark", 2) # no answer: the press is forgotten
        now[0] += 6000
        g.values["$g_coop_paused"] = coop_time_fast
        g.run("coop_key_seen")
        self.assertEqual(1, len(lines))


if __name__ == "__main__":
    unittest.main()
