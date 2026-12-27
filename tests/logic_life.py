"""L14: the personal life of two players. Same box and world as logic_quests.py, no game is started."""
import os
import sys
import unittest

sys.path.append(os.path.dirname(os.path.abspath(__file__)))  # logic_quests lies beside this file
from module_coop_constants import *
from module_constants import *
from module_coop_life import life_blocks
from module_scripts import scripts
from test_coop_phase_ab import ID_quests, ID_troops, op, parse_block
from logic_quests import A, B, PA, PB, VILLAGE, QuestWorld, steps

MAN = ID_troops.trp_swadian_knight
LORD = ID_troops.trp_kingdom_1_lord
Q = ID_quests.qst_incriminate_loyal_commander


class LifeWorld(QuestWorld):
    def __init__(self):
        QuestWorld.__init__(self)
        self.near = 5

    def early_op(self, code, args, get, put):
        if code == op.store_distance_to_party_from_party:
            return self.extra_op(code, args, get, put)
        return QuestWorld.early_op(self, code, args, get, put)

    def extra_op(self, code, args, get, put):
        if code == op.store_distance_to_party_from_party:
            put(args[0], self.near)
            return True
        return QuestWorld.extra_op(self, code, args, get, put)


class MessengerTests(unittest.TestCase):
    def setUp(self):
        self.game = LifeWorld()
        for who, party in ((A, PA), (B, PB)):
            self.game.members[party] = [(MAN, 3)]
            self.game.give(who, Q, target_center=VILLAGE, target_amount=MAN, current_state=0)
        del self.game.notes[:]

    def speak(self, who):
        self.game.life(who, (op.quest_get_slot, ":man", "qst_incriminate_loyal_commander", slot_quest_target_amount))

    def test_each_messenger_speaks_once_near_the_town(self):
        for who, party in ((A, PA), (B, PB)):
            del self.game.notes[:]
            self.speak(who)
            self.speak(who)
            self.assertEqual([tuple(n) for n in self.game.notes], [(party, coop_note_talk + MAN, 0, -1)])

    def test_he_speaks_again_after_the_player_left(self):
        self.speak(B)
        self.game.near = 20
        self.speak(B)
        self.game.near = 5
        self.speak(B)
        self.assertEqual(len(self.game.notes), 2)

    def test_the_quest_remembers_the_man(self):
        start = steps(dict((s[0], s[1]) for s in scripts)["start_quest"])
        self.assertIn((op.quest_set_slot, ":quest_no", slot_quest_target_amount, "$incriminate_quest_sacrificed_troop"), start)


class PrisonerTests(unittest.TestCase):
    def test_the_errand_waits_for_the_talk_of_the_freed_man(self):
        q = "qst_rescue_prisoner"
        mark = (op.quest_get_slot, ":who", q, slot_quest_target_troop)
        for who, party in ((A, PA), (B, PB)):
            game = LifeWorld()
            game.give(who, ID_quests.qst_rescue_prisoner, target_troop=LORD)
            game.troops[LORD, slot_troop_prisoner_of_party] = -1
            game.parties[party, slot_party_coop_note_begin + 3] = coop_note_talk + LORD
            game.life(who, mark)
            self.assertEqual(game.state(who, ID_quests.qst_rescue_prisoner), coop_quest_active)
            game.parties[party, slot_party_coop_note_begin + 3] = 0
            game.life(who, mark)
            self.assertNotEqual(game.state(who, ID_quests.qst_rescue_prisoner), coop_quest_active)


class MarriageTests(unittest.TestCase):
    def test_a_new_character_is_unmarried_as_in_native(self):
        mark = (op.troop_set_slot, "trp_player", slot_troop_spouse, -1)
        game = LifeWorld()
        game.troops[B, slot_troop_spouse] = LORD
        for who in (A, B):
            game.troops.setdefault((who, slot_troop_betrothed), 0)
            game.troops.setdefault((who, slot_troop_spouse), 0)
            game.life(who, mark)
        self.assertEqual((game.troops[A, slot_troop_spouse], game.troops[A, slot_troop_betrothed]), (-1, -1))
        self.assertEqual(game.troops[B, slot_troop_spouse], LORD)


class PoemTests(unittest.TestCase):
    def test_a_poem_is_remembered_for_the_one_who_said_it(self):
        import module_coop_dialogs as bridge, module_constants as native, header_operations as ops
        for slot in ("heroic", "allegoric", "comic", "mystic", "tragic"):
            slot = getattr(native, "slot_lady_courtship_%s_recited" % slot)
            out = bridge._transform_block([(ops.troop_slot_eq, "$g_talk_troop", slot, 0)], set(), False, 62)
            self.assertNotEqual(slot, out[-1][2])


if __name__ == "__main__":
    unittest.main()
