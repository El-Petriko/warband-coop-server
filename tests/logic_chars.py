"""Several characters of one player in the same world (menu of the launcher). Same box as logic_quests.py, no game is started."""
import os
import sys
import unittest

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from header_common import reg0, reg1, reg3, reg8
from module_constants import slot_town_lord
from ID_parties import p_town_1 as TOWN
from module_coop_constants import *
from test_coop_phase_ab import op
from logic_quests import A, PA, PB, QuestWorld

PC, UID = PB + 1, 101


class CharWorld(QuestWorld):
    def __init__(self):
        QuestWorld.__init__(self)
        self.log, self.lines, self.fiefs = [], [], []
        for party in (PA, PB): self.parties[party, slot_party_coop_char_created] = 1

    def run(self, name, *params):
        if name == "coop_server_log":
            self.log.append(self.values.get(reg0))
            self.fiefs.append(self.values.get(reg8))
            self.lines.append((self.values.get(reg1), self.values.get(reg3)))
            return True
        return QuestWorld.run(self, name, *params)

    def extra_op(self, code, args, get, put):
        """Player 1 is the host, player 2 the friend; coop_server_log keeps reg0 only, so the lines are kept here."""
        if code == op.player_is_active: return True
        if code == op.player_get_unique_id: put(args[0], 100 + get(args[1]))
        elif code == op.player_get_ping: put(args[0], 40)
        elif code == op.str_store_player_ip: self.strings[args[0]] = "127.0.0.1" if get(args[1]) == 1 else "10.0.0.2"
        elif code == op.str_store_player_username: self.strings[args[0]] = "P%d" % get(args[1])
        elif code == op.str_store_party_name: self.strings[args[0]] = "Place"
        elif code == op.str_store_faction_name: self.strings[args[0]] = "Realm"
        elif code == op.store_distance_to_party_from_party: put(args[0], abs(get(args[1]) - TOWN - 7))
        elif code == op.str_clear: self.strings[args[0]] = ""
        else: return QuestWorld.extra_op(self, code, args, get, put)
        return True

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

    def test_the_list_counts_fiefs(self):
        g = self.g
        for center in (TOWN + 1, TOWN + 3): g.parties[center, slot_town_lord] = A
        g.run("coop_char_list")
        self.assertEqual(2, g.log[-1], "two characters")
        self.assertEqual([2, 0], g.fiefs[:2])

    def test_who_is_playing(self):
        g = self.g
        g.players = {1: [101] * 8, 2: [102] * 8}
        g.parties[PB, slot_party_coop_battle] = 1
        g.run("coop_who")
        self.assertEqual([(101, 1), (102, 0)], g.lines[:2], "the number of the player and whether he is the host")
        self.assertEqual((2, 1), (g.log[-1], g.lines[-1][0]), "players on the map, characters in a battle")

    def test_an_empty_place_is_refused(self):
        self.assertEqual(1, self.g.use(PC, 1))
        self.assertEqual(1, self.g.use(PA + coop_max_players, 1))


if __name__ == "__main__":
    unittest.main()
