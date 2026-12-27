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
from test_coop_phase_ab import ID_menus, ID_quests, ID_troops, op
from logic_quests import A, B, PA, PB, QuestWorld, steps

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


if __name__ == "__main__":
    unittest.main()
