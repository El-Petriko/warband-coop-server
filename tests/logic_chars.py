"""Several characters of one player in the same world (menu of the launcher). Same box as logic_quests.py, no game is started."""
import os
import sys
import unittest

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from header_common import reg0
from module_coop_constants import *
from test_coop_phase_ab import op
from logic_quests import PA, PB, QuestWorld

PC, UID = PB + 1, 101


class CharWorld(QuestWorld):
    def __init__(self):
        QuestWorld.__init__(self)
        self.log = []
        for party in (PA, PB): self.parties[party, slot_party_coop_char_created] = 1

    def run(self, name, *params):
        if name == "coop_server_log":
            self.log.append(self.values.get(reg0))
            return True
        return QuestWorld.run(self, name, *params)

    def owner(self, party): return self.parties.get((party, slot_party_coop_owner_uid), 0)

    def use(self, party, use):
        self.run("coop_char_use", party - PA, use)
        return self.log[-1]


class CharTests(unittest.TestCase):
    def setUp(self):
        self.g = CharWorld()

    def second(self):
        """A stands aside, his player made another one in the third place."""
        self.assertEqual(0, self.g.use(PA, 0))
        self.g.parties[PC, slot_party_coop_owner_uid] = UID
        self.g.parties[PC, slot_party_coop_char_created] = 1

    def test_aside_and_back(self):
        g = self.g
        self.second()
        self.assertEqual(UID + coop_uid_parked, g.owner(PA))
        self.assertEqual(102, g.owner(PB), "the other player keeps his own")
        self.assertEqual(0, g.use(PA, 1))
        self.assertEqual((UID, UID + coop_uid_parked), (g.owner(PA), g.owner(PC)))
        self.assertEqual(0, g.use(PC, 1))
        self.assertEqual((UID + coop_uid_parked, UID), (g.owner(PA), g.owner(PC)))

    def test_not_while_he_plays_or_fights(self):
        for slot in (slot_party_coop_player, slot_party_coop_battle):
            self.setUp(); self.second()
            self.g.parties[PC, slot] = 1
            self.assertEqual(2, self.g.use(PA, 1))
            self.assertEqual(2, self.g.use(PC, 0))
            self.assertEqual((UID + coop_uid_parked, UID), (self.g.owner(PA), self.g.owner(PC)))

    def test_a_character_never_finished_gives_its_place_back(self):
        g = self.g
        self.second()
        g.parties[PC, slot_party_coop_char_created] = 0
        g.parties[PC, slot_party_coop_gold_given] = 1
        self.assertEqual(0, g.use(PA, 1))
        self.assertEqual((UID, 0, 0), (g.owner(PA), g.owner(PC), g.parties[PC, slot_party_coop_gold_given]))

    def test_an_empty_place_is_refused(self):
        self.assertEqual(1, self.g.use(PC, 1))
        self.assertEqual(1, self.g.use(PA + coop_max_players, 1))


if __name__ == "__main__":
    unittest.main()
