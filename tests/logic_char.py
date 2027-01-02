"""A new character gets the free points of a new game and his window once. The compiled steps of the scripts run in memory, no game
is started. Runs in the box of run_all.sh, which puts test_coop_phase_ab.py beside the module."""
import unittest

import header_common
from header_common import reg0
from header_troops import ca_intelligence, ca_strength
from module_coop_constants import *
from module_constants import *
import ID_parties, ID_troops, ID_skills
import test_coop_phase_ab as campaign
from test_coop_phase_ab import op

START = (coop_start_attribute_points, coop_start_skill_points, coop_start_proficiency_points)
GET = (op.troop_get_attribute_points, op.troop_get_skill_points, op.troop_get_proficiency_points)


class CharTests(unittest.TestCase):
    def setUp(self):
        self.game = game = campaign.WarHost({})
        self.party, self.troop, self.opened = ID_parties.p_coop_player_00, ID_troops.trp_coop_player_00, []
        game.players[5] = (11, self.party, self.troop)
        game.player_slots[5, slot_player_coop_state] = coop_state_hello_ok
        game.active_parties.add(self.party)
        for name in ("coop_profile_save_history", "coop_player_named", "coop_server_send_party_sync", "coop_server_send_inventory",
                     "coop_server_send_char_sync", "coop_server_send_world_fiefs", "coop_server_notice", "change_player_honor"):
            game.stubs[name] = lambda *a: None
        game.stubs["coop_server_log"] = lambda: game.logs.append(game.strings[header_common.s60])

        def extra(code, args, get, put):
            if code == op.change_screen_view_character: self.opened.append(1)
            elif code == op.map_free: return True
            elif code == op.str_is_empty: return not game.strings.get(args[0])
            elif code == op.str_length: put(args[0], len(game.strings[args[1]]))
            elif code == op.multiplayer_cur_message_get_string: game.strings[args[0]] = next(game.message)
            elif code in (op.troop_add_item, op.troop_equip_items, op.troop_set_name, op.troop_set_plural_name, op.party_set_name,
                          op.troop_set_face_keys, op.troop_set_note_available, op.troop_add_gold, op.troop_remove_gold): pass
            else: return None
            return True
        game.early_op = extra

    def create(self):
        # what the engine left on a troop that is not the player of a new game
        game = self.game
        game.attributes[self.troop, ca_intelligence] = 7
        game.skills[self.troop, ID_skills.skl_surgery] = 3
        game.message = iter([0, cb_noble, cb2_page, cb3_squire, cb4_revenge, ID_parties.p_town_6, "Ana", ""])
        game.run("coop_server_char_create", 5)

    def points(self):
        return tuple(self.game.points[self.troop, code] for code in GET)

    def test_a_new_character_has_the_attributes_of_trp_player_and_the_free_points_of_a_new_game(self):
        self.create()
        self.assertEqual(START, self.points())
        self.assertEqual((4, 4, 10), START)
        # the background raises from 4, not from what was there
        self.assertLess(self.game.attributes[self.troop, ca_intelligence], 7)
        self.assertEqual(0, self.game.skills[self.troop, ID_skills.skl_surgery])
        self.assertIn("@[COOP] COOP-CHAR points=4/4/10", self.game.logs)

    def test_the_server_spends_the_given_points_and_not_one_more(self):
        self.create()
        game = self.game
        for bought in range(coop_start_attribute_points + 1):
            now = game.attributes[self.troop, ca_strength]
            game.run("cf_coop_spend_progress_point", self.troop, coop_progress_attribute, ca_strength, now)
            self.assertEqual(bought < coop_start_attribute_points, game.attributes[self.troop, ca_strength] == now + 1)

    def test_a_second_creation_changes_nothing(self):
        self.create()
        self.game.points[self.troop, op.troop_get_attribute_points] = 1
        self.create()
        self.assertEqual(1, self.points()[0])

    def test_the_window_opens_once_after_the_points_arrive(self):
        game = self.game
        game.is_server = False
        game.values.update({"$g_coop_new_sheet": 1, "$g_coop_inv_known": 1})
        game.run("coop_client_new_sheet_tick")
        game.stubs["coop_link_client_log"] = lambda *a: None
        self.assertEqual([], self.opened) # the server has not answered yet
        game.values["$g_coop_new_sheet"] = 2
        game.run("coop_client_new_sheet_tick")
        game.run("coop_client_new_sheet_tick")
        self.assertEqual([1], self.opened)


if __name__ == "__main__":
    unittest.main()
