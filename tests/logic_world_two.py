"""L19: what the world does on its own to one player in a campaign of two. The compiled steps run in memory,
no game is started. Runs in the box of run_all.sh, beside test_coop_phase_ab.py."""
import unittest

import test_coop_phase_ab as campaign
from module_constants import *
from module_coop_constants import *
from test_coop_phase_ab import ID_factions, ID_parties, ID_troops, op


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


if __name__ == "__main__":
    unittest.main()
