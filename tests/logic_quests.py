"""L14: quests and kingdoms for two players. The compiled steps run in memory, no game is started. See logic_pause.py for the box."""
import unittest

from module_coop_constants import *
from module_constants import *
from module_coop_life import event_blocks, life_blocks
from module_simple_triggers import simple_triggers
from test_coop_phase_ab import (DialogueCampaign, ID_factions, ID_menus, ID_parties, ID_quests, ID_troops, op, parse_block)
import test_coop_phase_ab as campaign

A, B = ID_troops.trp_coop_player_00, ID_troops.trp_coop_player_00 + 1
PA, PB = ID_parties.p_coop_player_00, ID_parties.p_coop_player_00 + 1
HERD, OTHER, VILLAGE = 900, 901, ID_parties.p_village_1


def steps(block):
    return [tuple(o) if isinstance(o, (tuple, list)) else (o,) for o in block]


class QuestWorld(DialogueCampaign):
    """Two players. The quest of the first one is the one in the engine, that of the second one lies in his record."""
    def __init__(self):
        DialogueCampaign.__init__(self)
        self.removed, self.notes = [], []
        for k in range(2):
            self.parties[PA + k, slot_party_coop_owner_uid] = 101 + k
            self.troops[A + k, "type"] = 0
        self.active_parties |= {PA, PB, HERD, OTHER}

    def run(self, name, *params):
        if name == "coop_note_push":
            self.notes.append(params)
            return True
        if name in ("coop_mnu_send_notes", "coop_dlg_quest_event"): return True
        return DialogueCampaign.run(self, name, *params)

    def extra_op(self, code, args, get, put):
        if code == op.remove_party:
            self.removed.append(get(args[0])); self.active_parties.discard(get(args[0]))
        elif code == op.party_is_active: return get(args[0]) in self.active_parties
        elif code in (op.check_quest_succeeded, op.check_quest_failed, op.check_quest_concluded):
            want = {op.check_quest_succeeded: ("succeeded",), op.check_quest_failed: ("failed",), op.check_quest_concluded: ("succeeded", "failed", "concluded")}[code]
            return self.quest_states.get(get(args[0])) in want
        elif code == op.party_count_companions_of_type:
            put(args[0], sum(n for troop, n in self.members.get(get(args[1]), []) if troop == get(args[2])))
        elif code == op.str_store_party_name_link: pass
        elif code == op.fail_quest: self.quest_states[get(args[0])] = "failed"
        else: return DialogueCampaign.extra_op(self, code, args, get, put)
        return True

    def early_op(self, code, args, get, put):
        if code in (op.check_quest_succeeded, op.check_quest_failed, op.check_quest_concluded, op.fail_quest, op.party_is_active):
            return self.extra_op(code, args, get, put)

    def as_player(self, who, work):
        """work() in the talk context of this player, as a step of a dialog does it."""
        self.troops[who, slot_troop_coop_dlg_pparty] = PA + who - A
        self.run("coop_ctx_load", who)
        self.run("coop_dlg_ctx_enter", who, 1)
        try: return work()
        finally:
            self.run("coop_dlg_ctx_leave", who)
            self.run("coop_ctx_save_and_diff", who, -1)

    def give(self, who, quest, **slots):
        def work():
            for name, value in slots.items():
                self.run("coop_quest_locate", quest, globals()["slot_quest_" + name])
                self.quests[quest, self.values["$g_coop_q_slot"]] = value
            assert self.run("cf_coop_quest_op", quest, 1)
        self.as_player(who, work)

    def state(self, who, quest):
        self.run("coop_quest_state", quest, who)
        return self.values["$g_coop_q_state"]

    def field(self, who, quest, name):
        def work():
            self.run("coop_quest_locate", quest, globals()["slot_quest_" + name])
            return self.quests[quest, self.values["$g_coop_q_slot"]]
        return self.as_player(who, work)

    def life(self, who, *marks):
        """The own step of this player that holds all these lines."""
        found = [k for k, (_, block) in enumerate(life_blocks()) if all(m in steps(block) for m in marks)]
        assert len(found) == 1, (found, marks)
        self.as_player(who, lambda: self.run("cf_coop_life_%d" % found[0]))


def trigger(*marks):
    found = [t for t in simple_triggers if all(m in steps(t[1]) for m in marks)]
    assert len(found) == 1, (len(found), marks)
    return parse_block(found[0][1])[0]


class SameQuestTests(unittest.TestCase):
    """R2, R3: what the second holder of a quest could not do."""
    def setUp(self):
        self.game = QuestWorld()

    def test_each_drives_his_own_herd(self):
        g, q = self.game, ID_quests.qst_move_cattle_herd
        mark = (op.check_quest_active, "qst_move_cattle_herd"), (op.lt, ":dist", 3)
        for herd in (HERD, OTHER): g.parties[herd, slot_party_type] = spt_cattle_herd
        g.give(A, q, target_party=HERD, target_center=VILLAGE); g.give(B, q, target_party=OTHER, target_center=VILLAGE)
        g.distances[HERD, VILLAGE], g.distances[OTHER, VILLAGE] = 9, 2
        for who in (A, B): g.life(who, *mark)
        self.assertEqual((coop_quest_active, coop_quest_succeeded, [OTHER]), (g.state(A, q), g.state(B, q), g.removed))
        g.distances[HERD, VILLAGE] = 2
        g.life(A, *mark)
        self.assertEqual(coop_quest_succeeded, g.state(A, q))

    def test_a_lost_herd_fails_its_driver_only(self):
        g, q = self.game, ID_quests.qst_move_cattle_herd
        g.stubs = {}
        for herd in (HERD, OTHER): g.parties[herd, slot_party_type] = spt_cattle_herd
        g.give(A, q, target_party=HERD); g.give(B, q, target_party=OTHER)
        g.active_parties.discard(OTHER)
        for who in (A, B): g.life(who, (op.check_quest_active, "qst_move_cattle_herd"), (op.assign, ":lost", 1))
        self.assertEqual((coop_quest_active, coop_quest_failed), (g.state(A, q), g.state(B, q)))

    def test_cattle_for_a_village_never_come_from_the_herd_of_a_friend(self):
        g, q = self.game, ID_quests.qst_deliver_cattle
        for herd in (HERD, OTHER):
            g.parties[herd, slot_party_type] = spt_cattle_herd
            g.members[herd] = [(ID_troops.trp_cattle, 5)]
            g.distances[herd, VILLAGE] = 1
        g.give(A, ID_quests.qst_move_cattle_herd, target_party=HERD)
        for who in (A, B): g.give(who, q, target_center=VILLAGE, target_amount=5)
        g.life(B, (op.check_quest_active, "qst_deliver_cattle"), (op.check_quest_active, "qst_deliver_cattle_to_army"))
        self.assertEqual(([OTHER], coop_quest_succeeded, coop_quest_active), (g.removed, g.state(B, q), g.state(A, q)))

    def test_the_world_does_not_do_it_a_second_time(self):
        for marks in (((op.check_quest_active, "qst_move_cattle_herd"), (op.lt, ":dist", 3)),
                      ((op.check_quest_active, "qst_deliver_cattle"), (op.check_quest_active, "qst_deliver_cattle_to_army"))):
            self.assertFalse(self.game.execute(trigger(*marks), {}, ()))

    def test_everybody_who_was_sent_to_a_lair_has_done_it(self):
        g, q = self.game, ID_quests.qst_destroy_bandit_lair
        g.parties[HERD, slot_party_type], g.members[HERD] = spt_bandit_lair, []
        g.give(A, q, target_party=HERD); g.give(B, q, target_party=HERD)
        event = [name for name, _ in event_blocks()].index("lair")
        self.assertEqual(4, event) # module_coop_world.py calls it by this number
        for party in (PA, PB): g.run("coop_life_event", party, event)
        self.assertEqual([coop_quest_succeeded] * 2, [g.state(who, q) for who in (A, B)])

    def test_the_days_of_each_run_out(self):
        g, q = self.game, ID_quests.qst_deliver_message
        g.give(A, q, giver_troop=ID_troops.trp_kingdom_1_lord, expiration_days=9)
        g.give(B, q, giver_troop=ID_troops.trp_kingdom_1_lord, expiration_days=3)
        for left in (2, 1):
            g.run("coop_quest_daily")
            self.assertEqual((coop_quest_active, left), (g.state(B, q), g.field(B, q, "expiration_days")))
        g.run("coop_quest_daily")
        self.assertEqual((coop_quest_active, coop_quest_none), (g.state(A, q), g.state(B, q)))
        self.assertEqual(9, g.field(A, q, "expiration_days")) # Native counts the one in the engine
        self.assertEqual((B, PB), g.penalty[1:]) # and it is he whom the lord blames

    def test_a_war_that_came_by_itself_ends_the_provocation(self):
        g, q = self.game, ID_quests.qst_cause_provocation
        for who in (A, B):
            g.give(who, q, target_faction=ID_factions.fac_kingdom_2)
            g.troops[who, slot_troop_coop_kingdom] = ID_factions.fac_kingdom_1 + 2 * (who - A)
        g.relations[ID_factions.fac_kingdom_3, ID_factions.fac_kingdom_2] = -40
        for who in (A, B): g.life(who, (op.check_quest_active, "qst_cause_provocation"))
        self.assertEqual((coop_quest_active, coop_quest_none), (g.state(A, q), g.state(B, q)))

    def test_the_girl_says_goodbye_at_home(self):
        g, q = self.game, ID_quests.qst_kidnapped_girl
        for who in (A, B): g.give(who, q, giver_center=ID_parties.p_town_1, current_state=3)
        g.members[PB] = [(ID_troops.trp_kidnapped_girl, 1)]
        for who in (A, B): g.life(who, (op.check_quest_active, "qst_kidnapped_girl"), (op.main_party_has_troop, "trp_kidnapped_girl"))
        self.assertEqual([(PB, ID_troops.trp_kidnapped_girl + coop_note_talk, ID_parties.p_town_1, tc_entering_center_quest_talk)], g.notes)


class KingdomTests(unittest.TestCase):
    """R1: a kingdom without land and lords is gone, on the server too."""
    def setUp(self):
        campaign.RebellionTests.setUp.__func__(self) if hasattr(campaign.RebellionTests.setUp, "__func__") else campaign.RebellionTests.setUp(self)
        g = self.game
        g.active_parties |= set(range(ID_parties.p_town_1, ID_parties.p_village_1 + 5))
        for k in range(kingdoms_begin_id, kingdoms_end_id): g.factions[k, slot_faction_state] = sfs_inactive
        for k in (1, 2): g.factions[ID_factions.fac_kingdom_1 + k - 1, slot_faction_state] = sfs_active
        for party in g.active_parties:
            if party >= ID_parties.p_town_1: g.parties[party, "faction"] = ID_factions.fac_kingdom_2
        g.stubs["update_faction_notes"] = lambda *a: None
        self.told = []
        g.stubs["add_notification_menu"] = lambda *a: self.told.append(a)
        base = g.extra_op
        def extra(code, args, get, put):
            if code == op.party_set_faction: g.parties[get(args[0]), "faction"] = get(args[1]); return True
            return base(code, args, get, put)
        g.extra_op = extra

    party, faction, notes, swear, support, reign = [campaign.RebellionTests.__dict__[n] for n in ("party", "faction", "notes", "swear", "support", "reign")]

    def day(self):
        self.game.execute(trigger((op.call_script, "script_cf_coop_rebel_won", ":cur_kingdom")), {}, ())

    def test_an_empty_kingdom_falls_and_frees_its_vassal(self):
        g = self.game
        g.stubs["coop_party_home_faction"] = lambda p: None
        self.day()
        self.assertEqual((sfs_defeated, sfs_active), tuple(g.factions[ID_factions.fac_kingdom_1 + k, slot_faction_state] for k in (0, 1)))
        self.assertEqual((0, 0), (g.troops[self.b, slot_troop_coop_kingdom], g.troops[self.b, slot_troop_coop_has_homage]))
        self.assertIn((ID_menus.menu_notification_faction_defeated, self.fac, 0), self.told)
        self.day()
        self.assertEqual(1, len([t for t in self.told if t[0] == ID_menus.menu_notification_faction_defeated]))

    def test_one_village_or_one_lord_keeps_it_alive(self):
        g = self.game
        g.parties[ID_parties.p_village_1, "faction"] = self.fac
        self.day()
        self.assertEqual(sfs_active, g.factions[self.fac, slot_faction_state])
        g.parties[ID_parties.p_village_1, "faction"] = ID_factions.fac_kingdom_2
        g.active_parties.add(950); g.parties[950, "faction"], g.parties[950, slot_party_type] = self.fac, spt_kingdom_hero_party
        self.day()
        self.assertEqual(sfs_active, g.factions[self.fac, slot_faction_state])

    def test_the_rebels_win_the_throne(self):
        g, crowned = self.game, []
        self.support(); self.reign()
        g.stubs["coop_rebel_crown"] = lambda *a: crowned.append(a)
        g.parties[self.pa, slot_party_coop_player] = 2
        self.day()
        self.assertEqual([(1, self.claimant, self.fac)], crowned)
        self.assertEqual(sfs_active, g.factions[self.fac, slot_faction_state])

    def test_who_broke_his_oath_to_it_is_free(self):
        g = self.game
        g.stubs["coop_party_home_faction"] = lambda p: None
        renounced = slot_troop_coop_dlg_pg_begin + 8
        g.troops[self.a, renounced], g.troops[self.a, renounced + 1] = self.fac, 77
        self.day()
        self.assertEqual((0, 0), (g.troops[self.a, renounced], g.troops[self.a, renounced + 1]))
        self.assertIn(ID_menus.menu_notification_oath_renounced_faction_defeated + 1, [n[0] for n in self.notes(self.pa)])


kingdoms_begin_id = ID_factions.fac_player_supporters_faction
kingdoms_end_id = ID_factions.fac_kingdom_1 + 6 + coop_max_players

if __name__ == "__main__":
    unittest.main()
