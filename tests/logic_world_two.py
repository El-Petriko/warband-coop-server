"""L19: what the world does on its own to one player in a campaign of two. The compiled steps run in memory,
no game is started. Runs in the box of run_all.sh, beside test_coop_phase_ab.py."""
import os
import sys
import unittest

sys.path.append(os.path.dirname(os.path.abspath(__file__)))  # logic_quests_two lies beside this file
import test_coop_phase_ab as campaign
from module_constants import *
from module_coop_constants import *
from test_coop_phase_ab import ID_factions, ID_menus, ID_parties, ID_troops, op
from logic_quests_two import CLEAR, DEAL, ENDED, Villages


def menus():
    """Two players in the world of the shared menus (not a subclass: its tests would run again here)."""
    case = campaign.MenuBridgeTests(methodName="setUp")
    case.setUp()
    return case


class CastlePrisonerTests(unittest.TestCase):
    def test_the_new_owner_of_the_prison_decides(self):
        case = menus()
        game, party, castle = case.game, case.party(1), ID_parties.p_castle_1
        enemy, friend = ID_factions.fac_kingdom_1, ID_factions.fac_kingdom_2
        game.parties[castle, "faction"] = enemy
        case.lose(lord=castle)
        game.run("coop_party_home_faction", party)
        home = game.values[campaign.reg0]
        game.relations[enemy, home] = game.relations[home, enemy] = -40
        game.random_value = 9 # no ransom, no lucky exchange
        case.hours(1)
        self.assertEqual("captivity_castle_taken_prisoner", case.menu(1))
        case.pick(1, "continue")
        case.hours(30)
        self.assertEqual("captivity_castle_remain", case.menu(1), "an enemy holds him")
        game.parties[castle, "faction"] = friend # an NPC kingdom at peace with him takes the castle
        case.pick(1, "continue")
        case.hours(30)
        self.assertEqual("captivity_end_exchanged_with_prisoner", case.menu(1))
        case.pick(1, "continue")
        self.assertEqual(0, game.parties[party, slot_party_coop_captive])


class SavedVillageTests(unittest.TestCase):
    def test_a_village_one_player_saved_is_not_razed_by_the_defeat_of_the_other(self):
        for quest, saved in ((CLEAR, True), (CLEAR, False), (DEAL, True), (DEAL, False)):
            w = Villages(quest)
            game, razed = w.game, []
            game.stubs["village_set_state"] = game.stubs["coop_dx_village_set_state"] = lambda *a: razed.append(a)
            if saved: # the first wins while the second still fights
                game.run("coop_mnu_open", 1, ID_menus.menu_village_infestation_removed, w.village, 1)
            game.run("coop_mnu_open", 2, ID_menus.menu_village_infest_bandits_result, w.village, 1)
            w.case.pick(2, "continue")
            self.assertEqual(not saved, bool(razed), (quest, saved))
            w.hour()
            self.assertEqual([ENDED[quest] if saved else coop_quest_none] * 2, w.states(), (quest, saved))


if __name__ == "__main__":
    unittest.main()
