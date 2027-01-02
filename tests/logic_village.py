"""The village as in Native: the fugitive, the horse of a visitor, the gold counter, and the two measuring logs.
The compiled steps run in memory, no game is started. See logic_pause.py for the box."""
import io
import os
import unittest

from header_dialogs import plyr
from module_coop_constants import *
from module_coop_dialogs import _analyze, _cache
from module_dialogs import dialogs
from module_constants import *
from header_parties import ai_bhvr_travel_to_party
import header_common
import header_items
import ID_meshes, ID_scene_props
import header_triggers
import test_coop_phase_ab as campaign
from test_coop_phase_ab import (ArenaWorld, MenuBridgeTests, V44Tests, WarHost, ID_items, ID_parties, ID_quests, ID_skills, ID_troops, op)

VILLAGE = ID_parties.p_village_1
reg0 = header_common.reg0


class VillageWarmTests(unittest.TestCase):
    def warmed(self, center, party_type, relation=0):
        g = V44Tests("test_the_quick_wedding_of_a_test_world").world()
        asked = []
        g.stubs["coop_warm_scene"] = lambda scene: asked.append(scene)
        g.stubs["coop_server_log"] = lambda *a: None
        g.active_parties.add(center)
        g.parties[center, slot_party_type] = party_type
        g.parties[center, slot_castle_exterior] = 11 # the same slot as slot_town_center
        g.parties[ID_parties.p_coop_player_00 + 1, slot_party_coop_mnu_target] = center
        g.parties[center, "faction"], g.parties[ID_parties.p_coop_player_00 + 1, "faction"] = 7, 8
        g.relations[7, 8] = relation
        g.run("coop_mnu_send", 1)
        return asked

    def test_the_menu_of_a_village_or_castle_warms_its_scene(self):
        self.assertEqual([11], self.warmed(VILLAGE, spt_village))
        self.assertEqual([11], self.warmed(ID_parties.p_castle_1, spt_castle))

    def test_a_town_warms_its_streets_and_a_closed_place_nothing(self):
        self.assertEqual([11], self.warmed(ID_parties.p_town_1, spt_town, -10))
        self.assertEqual([0], self.warmed(VILLAGE, spt_village, -10))
        self.assertEqual([0], self.warmed(ID_parties.p_castle_1, spt_castle, -10))


class RideWarmTests(unittest.TestCase):
    def test_a_click_on_a_place_warms_it_once_and_again_near_it(self):
        g = V44Tests("test_the_quick_wedding_of_a_test_world").world()
        asked, pp = [], ID_parties.p_coop_player_00 + 1
        g.stubs["coop_warm_scene"] = lambda scene: asked.append(scene)
        for center, scene in ((VILLAGE, 11), (ID_parties.p_village_2, 12)):
            g.active_parties.add(center)
            g.parties[center, slot_castle_exterior] = scene
        g.aim, g.behavior = {pp: VILLAGE}, {pp: ai_bhvr_travel_to_party}
        def turn(distance, goal=VILLAGE):
            g.aim[pp] = goal
            g.distances[pp, goal] = distance
            g.run("coop_warm_ride", 1, pp)
        turn(1, 0) # no click: riding past loads nothing
        turn(30); turn(20)
        self.assertEqual([11], asked)
        turn(3); turn(1)
        self.assertEqual([11, 11], asked)
        turn(30, ID_parties.p_village_2)
        self.assertEqual([11, 11, 12], asked)
        g.parties[pp, slot_party_coop_mnu_active] = 5
        turn(1)
        self.assertEqual([11, 11, 12], asked)


class FugitiveTests(unittest.TestCase):
    def enter(self, night):
        g = V44Tests("test_the_quick_wedding_of_a_test_world").world()
        g.parties[ID_parties.p_coop_player_00 + 1, slot_party_coop_char_created] = 1
        g.player_slots[1, slot_player_coop_state] = coop_state_hello_ok
        g.distances[ID_parties.p_coop_player_00 + 1, VILLAGE] = 1
        g.active_parties.add(VILLAGE)
        g.parties[VILLAGE, slot_party_type] = spt_village
        g.parties[VILLAGE, slot_castle_exterior] = 1 # its scene
        for name in ("cf_coop_player_can_manage", "cf_coop_player_owns_party"):
            g.stubs[name] = lambda player, *a: g.values.__setitem__(reg0, ID_troops.trp_coop_player_00 + player)
        for name in ("coop_server_fix_stale_battle", "coop_server_dict_add_look", "coop_tn_dict", "nr_battle_marker", "coop_go_sent", "coop_server_log", "coop_link_log"):
            g.stubs[name] = lambda *a: None
        g.stubs["coop_night_trap"] = g.stubs["coop_feast_door"] = lambda *a: g.values.__setitem__(reg0, 0)
        g.stubs["cf_coop_server_session_ready"] = g.stubs["cf_coop_fugitive_here"] = lambda *a: True
        g.lua_results["coop_ipc_campaign_find_free"] = 3
        g.values["$g_coop_next_battle_id"] = 40
        g.skills[ID_troops.trp_coop_player_01, ID_skills.skl_riding] = 3
        base = g.extra_op
        g.extra_op = lambda code, args, get, put: night if code == op.is_currently_night else base(code, args, get, put)
        published = []
        def publish(slot, bid, d, ms):
            published.append(dict(g.dictionaries[d])); g.values[reg0] = 1
        g.stubs["coop_server_publish_session"] = publish
        g.run("coop_server_enter_scene_do", 1, VILLAGE, coop_scene_village)
        d, = published
        self.published = d
        return [d["@npc_%d_ep" % k] for k in range(d["@npc_n"]) if d["@npc_%d_t" % k] == ID_troops.trp_fugitive]

    def test_the_fugitive_stands_where_native_puts_him_and_only_by_day(self):
        self.assertEqual([45], self.enter(False))
        self.assertEqual([], self.enter(True))

    def test_the_scene_is_told_how_well_he_rides(self):
        self.enter(False) # the engine gives no horse to a troop without the skill for it
        self.assertEqual([3], [v for k, v in self.published.items() if k.startswith("@h1_") and k.endswith("_sk%d" % ID_skills.skl_riding)])

    def test_killing_him_in_the_village_costs_two_points_there(self):
        for outcome, cost in ((coop_outcome_victory, -2), (coop_outcome_defeat, 0)):
            h = MenuBridgeTests("test_the_fugitive_is_fought_in_the_village")
            h.setUp()
            game, party, village, quest = h.game, h.party(1), h.villages[0], ID_quests.qst_hunt_down_fugitive
            game.quests[quest, slot_quest_coop_owner] = game.players[1][2]
            game.quests[quest, slot_quest_target_center] = village
            game.active_quests.add(quest)
            game.__dict__.setdefault("quest_states", {})[quest] = ""
            mine, other = [(village, slot_party_coop_personal_relation + p) for p in (party - ID_parties.p_coop_player_00, 2)]
            game.parties[mine] = game.parties[other] = 10
            game.parties[party, slot_party_coop_manhunt] = village + 1
            res = coop_manhunt_won if outcome == coop_outcome_victory else coop_manhunt_fallen
            game.run("coop_manhunt_result", party, village, res)
            game.run("coop_manhunt_result", party, village, res) # only once
            game.parties[party, slot_party_coop_mnu_active] = 0
            game.run("coop_mnu_tick", 1)
            if outcome == coop_outcome_victory: # no menu with nothing to choose, the server lets him go at once
                self.assertEqual(0, game.parties[party, slot_party_coop_mnu_active])
                self.assertEqual("succeeded", game.quest_states[quest])
            else:
                self.assertEqual("coop_manhunt_end", h.menu(1))
            self.assertEqual((10 + cost, 10), (game.parties[mine], game.parties[other]), outcome)


class FightInTheVillageTests(unittest.TestCase):
    """Player 1 hunts, player 2 watches. Agent 10 is the fugitive, 11 and 12 the players, 13 a villager, 21 a horse."""

    def world(self):
        g = ArenaWorld({}, {1: 71, 2: 72})
        g.values["$g_coop_ar_state"], g.values["$g_coop_manhunt"] = 0, 0
        g.agents.update({10: {"troop": ID_troops.trp_fugitive, "alive": True, "team": 0},
                         11: {"troop": ID_troops.trp_coop_player_01, "alive": True, "team": 0, "player": 1, "horse": 21},
                         12: {"troop": ID_troops.trp_coop_player_00 + 2, "alive": True, "team": 0, "player": 2},
                         13: {"troop": ID_troops.trp_farmer, "alive": True, "team": 0},
                         21: {"alive": True, "beast": 1, "team": 0}})
        for name in ("coop_swing_hit", "coop_btl_blow", "coop_btl_practice", "coop_btl_tell_blow", "coop_btl_send_home"):
            g.stubs[name] = lambda *a: None
        g.sent, g.params, g.relations = [], (), {}
        pushed, base = [], g.extra_op
        def extra(code, args, get, put):
            if code == op.lua_push_int: pushed.append(get(args[0]))
            elif code == op.lua_set_top: del pushed[:]
            elif code == op.lua_call: g.sent.append(list(pushed))
            elif code in (op.agent_set_is_alarmed, op.agent_ai_set_aggressiveness): pass
            elif code == op.team_set_relation: g.relations[get(args[0]), get(args[1])] = get(args[2])
            elif code in (op.store_trigger_param_1, op.store_trigger_param_2, op.store_trigger_param_3):
                put(args[0], g.params[(op.store_trigger_param_1, op.store_trigger_param_2, op.store_trigger_param_3).index(code)])
            elif code == op.store_trigger_param: put(args[0], 0)
            else: return base(code, args, get, put)
            return True
        g.extra_op = extra
        return g

    def blow(self, g, hurt, by):
        """The damage the engine is told to take instead, None = as dealt."""
        from module_coop_mission_templates import coop_mission_templates
        body = [row[4] for row in coop_mission_templates[0][5] if row[0] == header_triggers.ti_on_agent_hit][0]
        g.params, g.trigger_result = (hurt, by, 30), None
        g.values[header_common.reg0] = 0
        g.execute(campaign.parse_block(body)[0], {}, ())
        return g.trigger_result

    def test_the_fugitive_is_an_enemy_while_the_fight_lasts(self):
        g = self.world() # in a scene every team is a friend of every team
        g.dictionaries[7]["@center"] = VILLAGE
        g.run("coop_btl_manhunt_start", 71)
        self.assertEqual({(0, 1): -1, (1, 0): -1}, g.relations)
        g.run("coop_btl_manhunt_left", 1)
        self.assertEqual({(0, 1): 1, (1, 0): 1}, g.relations)

    def test_only_the_pair_can_hurt_each_other(self):
        g = self.world()
        self.assertEqual(0, self.blow(g, 10, 11))
        g.run("coop_btl_manhunt_start", 71)
        self.assertEqual(1, g.agents[10]["team"])
        for hurt, by in ((10, 11), (11, 10), (21, 10)):
            self.assertNotEqual(0, self.blow(g, hurt, by), (hurt, by))
        for hurt, by in ((13, 11), (13, 10), (10, 12), (12, 10), (12, 11), (10, 13)):
            self.assertEqual(0, self.blow(g, hurt, by), (hurt, by))
        g.values["$g_coop_manhunt"] = 0 # another scene
        self.assertEqual(0, self.blow(g, 10, 11))

    def test_the_end_is_told_once(self):
        for end, what in ((coop_manhunt_won, ("coop_btl_manhunt_down", 10)), (coop_manhunt_fallen, ("coop_btl_manhunt_down", 11)),
                          (coop_manhunt_left, ("coop_btl_manhunt_left", 1))):
            g = self.world()
            g.dictionaries[7]["@center"] = VILLAGE
            g.run("coop_btl_manhunt_left", 1) # before the fight nothing happens
            self.assertEqual([], g.sent)
            g.run("coop_btl_manhunt_start", 71)
            g.run("coop_btl_manhunt_down", 12)
            g.run("coop_btl_manhunt_left", 2)
            self.assertEqual([], g.sent)
            g.run(*what)
            g.run(*what)
            self.assertEqual([[71, coop_center_act_manhunt_end * 65536 + end, VILLAGE]], g.sent)

    def test_only_the_hunter_gets_the_lines_of_the_fight(self):
        g = V44Tests("test_the_quick_wedding_of_a_test_world").world()
        g.stubs["coop_life_center"] = lambda party, *a: g.values.__setitem__(reg0, VILLAGE if party == 1 else 0)
        g.values["$g_encountered_party"] = VILLAGE
        g.values["$g_coop_dlg_pp"] = 1
        self.assertTrue(g.run("cf_coop_manhunt_mine"))
        g.values["$g_coop_dlg_pp"] = 2
        self.assertFalse(g.run("cf_coop_manhunt_mine"))

    def test_the_menu_of_the_village_has_no_such_option(self):
        from module_coop_menus import __file__ as source
        with io.open(source.replace(".pyc", ".py"), encoding="utf-8") as f:
            self.assertNotIn("Fight the murderer", f.read())


class FugitiveTalkTests(unittest.TestCase):
    def test_the_reply_of_the_player_calls_the_fight(self):
        # from the compiled talk: a row left out of it closes the window and nothing runs
        states = _analyze()["states"]
        reply = [i for i, d in enumerate(dialogs) if d[0] == ID_troops.trp_fugitive | plyr and d[4] == "fugitive_fight_start"][0]
        g = V44Tests("test_the_quick_wedding_of_a_test_world").world()
        pt, uid, party = ID_troops.trp_coop_player_01, 71, ID_parties.p_coop_player_00 + 1
        def find(*a):
            g.values.update({reg0: party, header_common.reg1: pt, header_common.reg2: 5})
        def load(*a):
            g.values.update({reg0: 1, "$g_coop_dlg_pp": party, "$g_coop_dlg_pt": pt, "$g_talk_troop": ID_troops.trp_fugitive,
                             "$g_encountered_party": VILLAGE})
        g.stubs["coop_dlg_find_player"], g.stubs["coop_ctx_load"] = find, load
        for name in ("coop_dlg_ctx_enter", "coop_dlg_ctx_leave", "coop_dlg_regs_resume", "coop_dlg_lua_clear", "coop_ctx_save_and_diff",
                     "coop_server_log"):
            g.stubs[name] = lambda *a: None
        g.stubs["cf_coop_scene_speaker"] = g.stubs["cf_coop_offer_current"] = lambda *a: True
        meta = ID_parties.p_coop_player_00 + 3
        g.parties[meta, slot_battle_meta_center] = VILLAGE
        g.parties[party, slot_party_coop_battle] = 4
        g.parties[party, slot_party_coop_owner_uid] = uid
        for slot, value in ((slot_troop_coop_dlg_active, 1), (slot_troop_coop_dlg_battle_id, 5), (slot_troop_coop_dlg_center, VILLAGE),
                            (slot_troop_coop_dlg_troop, ID_troops.trp_fugitive), (slot_troop_coop_dlg_nopts, 1),
                            (slot_troop_coop_dlg_opt_e_begin, reply), (slot_troop_coop_dlg_opt_n_begin, states["fugitive_fight_start"])):
            g.troops[pt, slot] = value
        base = g.extra_op
        g.extra_op = lambda code, args, get, put: True if code == op.lua_push_str else base(code, args, get, put)
        for k, name in enumerate(_cache["scratch"]): # coop_dlg_take reads the talk back from the slots of the player
            g.troops[pt, slot_troop_coop_dlg_scratch_begin + k] = {"$g_talk_troop": ID_troops.trp_fugitive}.get(name, 0)
        g.run("coop_dlg_server_choose", 3, uid, 0)
        self.assertEqual(VILLAGE + 1, g.parties[party, slot_party_coop_manhunt])
        self.assertIn(("coop_ipc_campaign_send_social_res", 3, uid, coop_center_act_manhunt * 10 + 1, 0), g.lua_calls)


class VisitorHorseTests(unittest.TestCase):
    HORSE = ID_items.itm_saddle_horse

    def born(self, kind, player=1, center=-1, field=0):
        """One player arrives at a visit. Returns the world, the kit given to the engine and what was moved."""
        g = ArenaWorld({}, {player: 70 + player})
        g.values["$g_coop_ar_state"] = 0
        d = g.dictionaries[7]
        d["@center"] = center
        if field: g.values["$g_coop_btl_mode"], g.values["$g_coop_btl_field"] = 0, field
        d["@skind"], d["@pl_%d_eq8" % (70 + player)], d["@pl_%d_side" % (70 + player)] = kind, self.HORSE, 0
        d["@pl_%d_name" % (70 + player)] = d["@pl_%d_face" % (70 + player)] = "-" # no look of his own
        g.player_slots[player, slot_player_coop_btl_spawned] = 0
        g.player_slots[player, slot_player_coop_btl_troop] = ID_troops.trp_coop_player_00 + player
        for name in ("coop_btl_bag_place", "coop_btl_sync_troop", "coop_server_log", "coop_link_log"):
            g.stubs[name] = lambda *a: None
        moved, base = [], g.extra_op
        def extra(code, args, get, put):
            if code == op.player_spawn_new_agent:
                g.entry = get(args[1])
                horse = 200 if g.kit.get(player, {}).get(8) else -1
                g.agents[100] = {"troop": ID_troops.trp_coop_player_00 + player, "alive": True, "player": player, "team": 0, "horse": horse}
                if horse > 0: g.agents[horse] = {"alive": True, "beast": 1, "team": 0}
            elif code == op.player_get_agent_id: put(args[0], 100 if 100 in g.agents else -1)
            elif code == op.agent_set_position: moved.append(get(args[0]))
            elif code in (op.position_move_x, op.position_move_y, op.position_set_z_to_ground_level, op.player_set_team_no, op.player_set_troop_id): pass
            elif code == op.remove_agent: g.agents.pop(get(args[0]))
            else: return base(code, args, get, put)
            return True
        g.extra_op = extra
        g.run("coop_btl_spawn_player", player)
        self.assertIn(100, g.agents)
        return g, g.kit.get(player, {}), moved

    def test_a_village_visitor_brings_his_horse(self):
        self.assertEqual(self.HORSE, self.born(coop_scene_village)[1].get(8))
        for kind in (coop_scene_tavern, coop_scene_castle):
            self.assertIsNone(self.born(kind, center=ID_parties.p_town_6)[1].get(8), kind)

    def test_the_streets_of_a_town_are_ridden_on_every_visit(self):
        self.assertEqual(self.HORSE, self.born(coop_scene_town, center=ID_parties.p_town_6)[1].get(8))
        self.assertIsNone(self.born(coop_scene_town, center=ID_parties.p_castle_1)[1].get(8))

    def test_every_fight_under_the_sky_is_ridden(self):
        for field in (coop_field_village, coop_field_lair, coop_field_street):
            self.assertEqual(self.HORSE, self.born(coop_scene_village, field=field)[1].get(8), field)
        for field in (coop_field_duel, coop_field_tavern):
            self.assertIsNone(self.born(coop_scene_village, field=field)[1].get(8), field)

    def test_the_ambush_in_the_streets_is_on_foot(self):
        g = WarHost({})
        d = g.dictionaries[9] = {}
        d["@pl_71_eq8"] = self.HORSE
        g.run("coop_kit_pack", 9, 71, coop_kit_none, 0, 1) # alone, as every fight of one man that a menu starts
        self.assertEqual(-1, d["@pl_71_eq8"])

    def test_a_town_walk_begins_inside_the_walls(self):
        # entry 1 of a town centre lies outside the walls: the rider starts at entry 0
        g = self.born(coop_scene_town, center=ID_parties.p_town_6)[0]
        self.assertEqual(0, g.entry)

    def test_who_sneaked_in_wears_the_pilgrim_things(self):
        town, party = ID_parties.p_town_6, ID_parties.p_coop_player_00 + 1
        for sneaked, body, horse in ((1, ID_items.itm_pilgrim_disguise, -1), (0, None, None)):
            g = WarHost({})
            g.stubs["coop_hero_pack"] = lambda *a: None
            g.dictionaries[9] = {}
            g.parties[party, coop_menu_glob_slot("$sneaked_into_town")] = sneaked
            g.run("coop_visit_pack", 9, 71, party, town, coop_scene_town, ID_troops.trp_coop_player_01)
            self.assertEqual(body, g.dictionaries[9].get("@pl_71_eq%d" % header_items.ek_body))
            self.assertEqual(horse, g.dictionaries[9].get("@pl_71_eq8"))

    def test_a_visit_takes_the_arms_of_the_player_and_the_flags_of_the_lord(self):
        town, party = ID_parties.p_town_6, ID_parties.p_coop_player_00 + 1
        g = WarHost({})
        g.stubs["coop_hero_pack"] = lambda *a: None
        g.dictionaries[9] = {}
        g.parties[party, slot_party_coop_banner_prop] = ID_scene_props.spr_banner_a + 7
        g.parties[town, slot_town_lord] = ID_troops.trp_kingdom_4_lord
        g.troops[ID_troops.trp_kingdom_4_lord, slot_troop_banner_scene_prop] = ID_scene_props.spr_banner_a + 3
        g.run("coop_visit_pack", 9, 71, party, town, coop_scene_town, ID_troops.trp_coop_player_01)
        self.assertEqual(ID_meshes.mesh_arms_a01 + 7, g.dictionaries[9]["@pl_71_banner"])
        self.assertEqual(ID_scene_props.spr_banner_a + 3, g.dictionaries[9]["@flag"])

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


class WalkerPaceTests(unittest.TestCase):
    def test_a_client_predicts_a_townsman_at_a_walk_and_nobody_else_is_slowed(self):
        # A client is not told the speed limit of the AI: only the speed modifier reaches it.
        g = ArenaWorld({}, {})
        g.values["$g_coop_btl_mode"] = 1
        g.agents = {1: {"alive": True, slot_agent_coop_walker: 3}, 2: {"alive": True, slot_agent_coop_walker: 0}}
        paced, base = {}, g.extra_op

        def extra(code, args, get, put):
            if code != op.agent_set_speed_modifier:
                return base(code, args, get, put)
            paced[get(args[0])] = get(args[1])
            return True

        g.extra_op = extra
        g.run("coop_btl_walker_pace")
        self.assertEqual([1], list(paced))
        self.assertTrue(0 < paced[1] <= 50) # half of a run is under the 2.32 m/s where the engine starts to run


class ProbeTests(unittest.TestCase):
    def test_a_key_is_timed_once_when_the_new_state_arrives(self):
        g = ArenaWorld({}, {})
        lines = []
        g.stubs["coop_metric_write"] = lambda: lines.append(g.strings[header_common.s59])
        g.now = 1000
        g.values["$g_coop_paused"], g.values["$g_coop_key_rows"] = coop_time_runs, 0
        g.run("coop_key_mark", 1)
        g.run("coop_key_seen")
        g.now, g.values["$g_coop_paused"] = 1120, coop_time_paused
        g.run("coop_key_seen")
        g.run("coop_key_seen")
        self.assertEqual(1, len(lines))
        self.assertEqual((1, 120), (g.values["$g_coop_key_rows"], g.values[header_common.reg1]))
        g.run("coop_key_mark", 2) # no answer: the press is forgotten
        g.now += 6000
        g.values["$g_coop_paused"] = coop_time_fast
        g.run("coop_key_seen")
        self.assertEqual(1, len(lines))


if __name__ == "__main__":
    unittest.main()
