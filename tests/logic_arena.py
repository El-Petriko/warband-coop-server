"""L14: the free melee of the arena master works in coop as in Native. In memory, no game."""
import unittest

from module_constants import *
from module_coop_constants import *
from module_dialogs import dialogs
from test_coop_phase_ab import ArenaWorld, ID_parties, ID_troops, WarHost, op

TOWN, PARTY, PT = ID_parties.p_town_1, ID_parties.p_coop_player_00 + 1, ID_troops.trp_coop_player_00 + 1
ROWS = [d for d in dialogs if d[1] != "coop_talk"]


class TalkTests(unittest.TestCase):
    def world(self):
        g = WarHost({})
        g.players[1] = (11, PARTY, PT)
        g.active_parties |= set((PARTY, TOWN))
        g.parties[PARTY, slot_party_coop_player] = 2
        g.parties[TOWN, slot_town_arena] = 77
        g.values.update({"$g_coop_dlg_pp": PARTY, "$g_coop_dlg_pt": PT, "$current_town": TOWN, "$g_coop_arm_next": 0,
                         "$g_coop_arm_launch": 0, "$g_talk_troop": ID_troops.trp_town_1_arena_master,
                         "$g_coop_dlg_troop": ID_troops.trp_town_1_arena_master})
        self.gold, self.entered = [], []
        g.stubs["coop_dx_troop_add_gold"] = lambda troop, gold: self.gold.append((troop, gold))
        g.stubs["coop_server_enter_scene_do"] = lambda p, town, kind: self.entered.append((p, town, kind, g.values["$g_coop_arm_launch"]))
        base = g.extra_op
        def extra(code, args, get, put):
            if code == op.add_xp_to_troop: return True
            if code == op.store_random_in_range: put(args[0], get(args[1]))
            else: return base(code, args, get, put)
            return True
        g.extra_op = extra
        return g

    def click(self, g):
        i = [i for i, d in enumerate(ROWS) if d[3] == "Good. That's what I am going to do."
             and any(isinstance(o, (list, tuple)) and o[0] == op.set_jump_mission for o in d[5])][0]
        g.run("coop_dk_%d" % i)

    def results(self):
        return [i for i, d in enumerate(ROWS) if d[1] == "arena_master_fight_result"]

    def test_the_line_takes_him_to_the_sand(self):
        g = self.world()
        self.click(g)
        self.assertEqual([(1, TOWN, coop_scene_arena, 1)], self.entered)
        self.assertEqual(0, g.values["$g_coop_arm_launch"])
        self.assertEqual(-1, g.parties[PARTY, slot_party_coop_arm_res])

    def test_every_tier_is_paid_once_and_nothing_else_is_touched(self):
        for kills, won, prize in ((0, 0, 0), (2, 0, 0), (3, 0, arena_tier1_prize), (6, 0, arena_tier2_prize),
                                  (10, 0, arena_tier3_prize), (20, 0, arena_tier4_prize), (39, 1, arena_grand_prize)):
            g = self.world()
            self.click(g)
            army = dict(g.parties)
            report = (PARTY, PT, 11, coop_center_act_melee, TOWN, 1 + 2 * kills + won)
            g.run("coop_server_center_do", *report)
            g.run("coop_server_center_do", PARTY, PT, 11, coop_center_act_melee, TOWN, 1999) # a second report changes nothing
            army[PARTY, slot_party_coop_arm_res] = 1 + 2 * kills + won
            self.assertEqual(army, dict((k, v) for k, v in g.parties.items() if k in army or v))
            self.assertEqual([], self.gold) # the arena master pays, not the report
            g.run("coop_arm_talk", PARTY)
            greet = [i for i, d in enumerate(ROWS) if d[4] == "arena_master_fight_result"][0]
            self.assertTrue(g.run("coop_dc_%d" % greet))
            said = [i for i in self.results() if g.run("coop_dc_%d" % i)][0]
            g.run("coop_dk_%d" % said)
            self.assertEqual([(PT, prize)] if prize else [], self.gold, (kills, won))
            g.run("coop_arm_talk", PARTY) # the next talk: the greeting about the fight is gone
            self.assertFalse(g.run("coop_dc_%d" % greet))
            self.assertEqual(0, g.parties[PARTY, slot_party_coop_arm_res])


class SandTests(unittest.TestCase):
    def arena(self, players):
        d = dict(("@pl_%d_am" % uid, 1) for uid in players.values())
        g = ArenaWorld(d, players)
        g.values.update({"$g_coop_ar_state": 0, "$g_coop_tn_run": 0, "$g_coop_arm_at": 0, "$g_coop_ar_spawned": 0, "$g_coop_ar_t0": 0})
        g.now = 100000
        return g, d

    def agent(self, g, p):
        return [a for a, r in g.agents.items() if r.get("player") == p and r["alive"]][0]

    def npcs(self, g):
        return [a for a, r in g.agents.items() if r["alive"] and r.get(slot_agent_coop_arena)]

    def paid(self, g):
        return g.told(coop_center_act_melee)

    def test_forty_come_one_after_another_and_the_last_man_wins(self):
        g, d = self.arena({1: 11})
        g.second()
        self.assertEqual(coop_ar_state_melee, g.values["$g_coop_ar_state"])
        self.assertEqual(0, d["@pl_11_am"])
        self.assertEqual(coop_melee_live - 1, len(self.npcs(g)))
        teams = [g.agents[a]["team"] for a in g.men()]
        self.assertEqual(len(teams), len(set(teams))) # every man for himself
        beaten = 0
        for _ in range(400):
            if g.values["$g_coop_ar_state"] == 0: break
            for a in self.npcs(g):
                g.fell(a, self.agent(g, 1))
                beaten += 1
            g.second(15000)
        self.assertEqual(coop_melee_total, beaten)
        self.assertEqual([(11, 1 + 2 * coop_melee_total + 1)], self.paid(g))

    def test_who_falls_is_reported_once_with_his_count(self):
        g, d = self.arena({1: 11})
        g.second()
        for a in self.npcs(g)[:3]:
            g.fell(a, self.agent(g, 1))
        g.second(5000)
        g.fell(self.agent(g, 1), self.npcs(g)[0])
        for _ in range(3): g.second()
        self.assertEqual([(11, 7)], self.paid(g))
        self.assertEqual(0, g.values["$g_coop_ar_state"])
        self.assertEqual([], self.npcs(g))

    def test_a_friend_from_the_same_master_joins_the_same_fight(self):
        g, d = self.arena({1: 11, 2: 12})
        d["@pl_12_am"] = 0
        g.second()
        d["@pl_12_am"] = 2
        g.second()
        self.assertEqual([1, 1], [g.player_slots[p, slot_player_coop_arm] for p in (1, 2)])
        self.assertNotEqual(g.player_slots[1, slot_player_coop_ar_team], g.player_slots[2, slot_player_coop_ar_team])
        g.second(5000)
        g.fell(self.agent(g, 1), self.agent(g, 2))
        g.second()
        self.assertEqual([(11, 1)], self.paid(g))
        self.assertEqual(coop_ar_state_melee, g.values["$g_coop_ar_state"]) # the other fights on


if __name__ == "__main__":
    unittest.main()
