"""L19: a quest of one player must not stay hanging or spoil the game of the other. The compiled steps run in memory,
no game is started. Runs in the box of run_all.sh, beside test_coop_phase_ab.py and logic_quests.py."""
import os
import sys
import unittest

sys.path.append(os.path.dirname(os.path.abspath(__file__)))  # logic_quests lies beside this file
import test_coop_phase_ab as campaign
from module_constants import *
from module_coop_constants import *
from module_coop_life import life_blocks
from header_common import reg0
from test_coop_phase_ab import ID_menus, ID_parties, ID_quests, ID_troops, op
from logic_quests import A, B, PA, PB, QuestWorld, steps, trigger

CLEAR, DEAL = ID_quests.qst_eliminate_bandits_infesting_village, ID_quests.qst_deal_with_bandits_at_lords_village
ENDED = {CLEAR: coop_quest_none, DEAL: coop_quest_succeeded}
own = QuestWorld.__dict__


class Villages(object):
    """Two players with the same village quest, in the world of the shared menus."""
    def __init__(self, quest):
        case = campaign.MenuBridgeTests(methodName="setUp")
        case.setUp()
        self.case, self.game, self.quest, self.village = case, case.game, quest, case.villages[0]
        self.game.as_player = own["as_player"].__get__(self.game)
        self.game.parties[self.village, slot_village_infested_by_bandits] = ID_troops.trp_looter
        for who in (A, B):
            own["give"](self.game, who, quest, target_center=self.village, giver_troop=ID_troops.trp_village_1_elder)

    def states(self):
        return [own["state"](self.game, who, self.quest) for who in (A, B)]

    def relation(self):
        return self.game.parties[self.village, slot_center_player_relation]

    def hour(self):
        """The own step of each player that looks at this quest."""
        name = "qst_" + [n for n in dir(ID_quests) if getattr(ID_quests, n) == self.quest][0][4:]
        mark = (op.check_quest_active, name)
        for k, (_, block) in enumerate(life_blocks()):
            if mark in steps(block):
                for who in (A, B):
                    own["as_player"](self.game, who, lambda: self.game.run("cf_coop_life_%d" % k))


class FreedVillageTests(unittest.TestCase):
    def test_the_quest_of_the_one_who_did_not_fight_ends_too(self):
        for quest in (CLEAR, DEAL):
            for fighter in (1, 2):
                w = Villages(quest)
                w.game.run("coop_mnu_open", fighter, ID_menus.menu_village_infestation_removed, w.village, 1)
                paid = w.relation()
                w.hour()
                w.hour()
                self.assertEqual([ENDED[quest]] * 2, w.states(), (quest, fighter))
                self.assertEqual(paid, w.relation(), "the village thanks once, the one who fought")

    def test_a_razed_village_fails_both(self):
        for quest in (CLEAR, DEAL):
            for fighter in (1, 2):
                w = Villages(quest)
                game = w.game
                game.stubs["village_set_state"] = game.stubs["coop_dx_village_set_state"] = lambda *a: None
                game.run("coop_mnu_open", fighter, ID_menus.menu_village_infest_bandits_result, w.village, 1)
                w.case.pick(fighter, "continue")
                paid = w.relation()
                w.hour()
                self.assertEqual([coop_quest_none] * 2, w.states(), (quest, fighter))
                self.assertEqual(paid, w.relation())


class NightBanditTests(unittest.TestCase):
    def test_the_bandits_of_the_second_holder_stay(self):
        q, town = ID_quests.qst_deal_with_night_bandits, ID_parties.p_town_1
        for state, there in ((coop_quest_active, True), (coop_quest_succeeded, False), (coop_quest_none, False)):
            g = QuestWorld()
            g.parties[town, slot_party_type] = spt_town
            g.give(A, q, target_center=ID_parties.p_town_2) # the first holder has another town
            if state != coop_quest_none:
                g.give(B, q, target_center=town)
            if state == coop_quest_succeeded:
                g.as_player(B, lambda: g.run("cf_coop_quest_op", q, 2))
            g.random_value = 10 ** 6 # never by chance
            g.execute(trigger((op.party_get_slot, ":has_bandits", ":center_no", slot_center_has_bandits)), {}, ())
            self.assertEqual(there, g.parties.get((town, slot_center_has_bandits), 0) > 0, state)


class WorldAsksEveryHolderTests(unittest.TestCase):
    def test_the_farmer_waits_for_the_player_without_the_quest(self):
        farmer, town = ID_troops.trp_farmer_from_bandit_village, ID_parties.p_town_1
        for holders, there in (((A,), True), ((B,), True), ((A, B), False)):
            g = QuestWorld()
            g.parties[ID_parties.p_village_1, slot_village_bound_center] = town
            g.parties[ID_parties.p_village_1, slot_village_infested_by_bandits] = ID_troops.trp_looter
            for who in holders:
                g.give(who, CLEAR, target_center=ID_parties.p_village_1)
            self.assertEqual(there, bool(g.run("cf_coop_scene_speaker", farmer, town, coop_scene_tavern)), holders)

    def test_the_lord_of_the_second_peace_does_not_escape(self):
        lord, q = ID_troops.trp_knight_1_1, ID_quests.qst_persuade_lords_to_make_peace
        for who in (None, A, B):
            g = QuestWorld()
            if who == B: # the first holder is in the engine, he has other lords
                g.give(A, q, target_troop=ID_troops.trp_knight_3_1, object_troop=ID_troops.trp_knight_4_1)
            if who is not None:
                g.give(who, q, target_troop=lord, object_troop=ID_troops.trp_knight_2_1)
            g.random_value = None # he gets away if he may
            self.assertEqual(who is None, bool(g.run("cf_check_hero_can_escape_from_player", lord)), who)




if __name__ == "__main__":
    unittest.main()
