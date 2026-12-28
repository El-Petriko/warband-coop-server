"""Several characters of one player in the same world (menu of the launcher). Same box as logic_quests.py, no game is started."""
import os
import sys
import unittest

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import re
from header_common import reg0, reg1, reg3, reg8, s0, s40
from module_constants import *
from ID_parties import p_town_1 as TOWN
from ID_factions import fac_kingdom_1 as REALM, fac_coop_kingdom_1 as OWN
from ID_troops import trp_npc1 as FRIEND, trp_npc2 as OTHERS_FRIEND, trp_knight_1_1 as LORD, trp_town_1_master_craftsman as MASTER
from ID_quests import qst_deliver_message as QUEST
from module_coop_constants import *
from test_coop_phase_ab import op
from logic_quests import A, B, PA, PB, QuestWorld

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

    def early_op(self, code, args, get, put):
        if code == op.str_store_string and str(args[1]).startswith("@"):
            self.strings[args[0]] = re.sub(r"\{(reg|s)(\d+)\}", lambda m: str(get(reg0 + int(m[2]))) if m[1] == "reg"
                                           else self.strings.get(s0 + int(m[2]), ""), args[1][1:])
            return True
        return QuestWorld.early_op(self, code, args, get, put)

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
        elif code == op.str_starts_with: return self.strings[args[0]].startswith(args[1].lstrip("@"))
        elif code == op.str_split:
            words = self.strings[args[2]].split()
            for k, word in enumerate(words): self.strings[args[1] + k] = word
            put(args[0], len(words))
        elif code == op.party_clear:
            self.members[get(args[0])] = []; self.prisoners[get(args[0])] = []
        elif code == op.party_add_members: self.members.setdefault(get(args[0]), []).append((get(args[1]), get(args[2])))
        elif code == op.party_remove_members:
            party, troop = get(args[0]), get(args[1])
            self.members[party] = [row for row in self.members.get(party, []) if row[0] != troop]
        elif code == op.party_count_members_of_type:
            put(args[0], sum(row[1] for row in self.members.get(get(args[1]), []) if row[0] == get(args[2])))
        elif code == op.troop_get_inventory_capacity: put(args[0], 16)
        elif code == op.troop_set_inventory_slot: self.inventories[get(args[0]), get(args[1])] = get(args[2])
        elif code in (op.troop_set_name, op.party_set_name): self.strings[code, get(args[0])] = self.strings.get(args[1], "")
        elif code == op.cancel_quest: self.active_quests.discard(get(args[0]))
        elif code in (op.troop_set_plural_name, op.troop_set_proficiency, op.troop_set_health, op.troop_set_note_available,
                      op.add_troop_note_from_sreg, op.add_quest_note_from_sreg, op.troop_set_faction, op.party_set_faction,
                      op.party_set_banner_icon, op.disable_party, op.faction_set_name, op.set_relation): pass
        else: return QuestWorld.extra_op(self, code, args, get, put)
        return True

    def console(self, text):
        self.values["$g_coop_world_activated"] = 1
        self.strings[s0] = text
        self.run("coop_console_command", 0, 0)

    def owner(self, party): return self.parties.get((party, slot_party_coop_owner_uid), 0)

    def use(self, party, use):
        self.run("coop_char_use", party - PA, use)
        return self.log[-1]


class CharTests(unittest.TestCase):
    def lived_in(self):
        """A has lived: gold, companion, fief, lord prisoner, marriage, quest, shop."""
        g = self.g
        g.parties[PA, slot_party_coop_gold_given] = 1
        g.parties[PA, slot_party_coop_vassal_fac] = REALM
        g.gold[A] = 5000
        g.inventories[A, 1] = 77
        g.troops[A, slot_troop_coop_renown] = 300
        g.troops[LORD, A] = 40
        g.troops[LORD, slot_troop_prisoner_of_party] = PA
        g.troops[LORD, slot_troop_spouse] = A
        for troop, party, uid in ((FRIEND, PA, UID), (OTHERS_FRIEND, PB, 102)):
            g.troops[troop, slot_troop_coop_owner_uid] = uid
            g.troops[troop, slot_troop_occupation] = slto_player_companion
            g.members[party] = [(troop, 1)]
        g.parties[TOWN, slot_town_lord] = A
        g.parties[TOWN, "faction"] = REALM
        g.factions[REALM, slot_faction_state] = sfs_active
        g.parties[TOWN, slot_center_coop_ent_begin] = 3
        g.parties[TOWN, slot_party_coop_personal_relation] = 9
        g.parties[TOWN, slot_party_coop_personal_relation + 1] = 8
        g.troops[MASTER, slot_troop_coop_works_begin] = 5
        g.active_quests.add(QUEST)
        g.quests[QUEST, slot_quest_coop_owner] = A
        g.parties[PB, slot_party_coop_captive] = PA + 1
        g.parties[PA, slot_battle_meta_id] = 12

    def test_delete_leaves_a_free_place(self):
        self.lived_in()
        g = self.g
        g.run("coop_char_delete", 0)
        self.assertEqual(0, g.log[-1])
        for slot in (slot_party_coop_owner_uid, slot_party_coop_char_created, slot_party_coop_gold_given, slot_party_coop_vassal_fac):
            self.assertEqual(0, g.parties[PA, slot], slot)
        self.assertEqual(12, g.parties[PA, slot_battle_meta_id], "the record of the battle server stays")
        self.assertEqual((0, 0, 0, 0), (g.gold[A], g.inventories[A, 1], g.troops[A, slot_troop_coop_renown], g.troops[LORD, A]))
        self.assertEqual((-1, -1), (g.troops[LORD, slot_troop_spouse], g.troops[LORD, slot_troop_prisoner_of_party]))
        self.assertEqual((stl_unassigned, 0, 0, 8), (g.parties[TOWN, slot_town_lord], g.parties[TOWN, slot_center_coop_ent_begin],
                         g.parties[TOWN, slot_party_coop_personal_relation], g.parties[TOWN, slot_party_coop_personal_relation + 1]))
        self.assertEqual((0, 0), (g.troops[FRIEND, slot_troop_coop_owner_uid], g.troops[FRIEND, slot_troop_occupation]))
        self.assertEqual(102, g.troops[OTHERS_FRIEND, slot_troop_coop_owner_uid])
        self.assertEqual(0, g.troops[MASTER, slot_troop_coop_works_begin])
        self.assertNotIn(QUEST, g.active_quests)
        self.assertEqual(0, g.parties[PB, slot_party_coop_captive])
        self.assertEqual([(A, 1)], g.members[PA])
        self.assertEqual(102, g.owner(PB))

    def test_refused_to_delete(self):
        def kingdom(g):
            g.troops[A, slot_troop_coop_own_kingdom_fac] = OWN
            g.factions[OWN, slot_faction_coop_owner_troop] = A
            g.factions[OWN, slot_faction_state] = sfs_active
        for problem, spoil in ((2, lambda g: g.parties.update({(PA, slot_party_coop_player): 1})),
                               (2, lambda g: g.parties.update({(PA, slot_party_coop_battle): 1})),
                               (3, kingdom),
                               (4, lambda g: g.factions.update({(REALM, slot_faction_state): sfs_inactive})),
                               (5, lambda g: g.parties.update({(PA, slot_party_coop_siege_center): TOWN}))):
            self.setUp(); self.lived_in()
            spoil(self.g)
            self.g.run("coop_char_delete", 0)
            self.assertEqual(problem, self.g.log[-1])
            self.assertEqual((UID, 5000), (self.g.owner(PA), self.g.gold[A]))
        self.g.run("coop_char_delete", PC - PA)
        self.assertEqual(1, self.g.log[-1])

    def test_rename_from_the_console(self):
        g = self.g
        g.console("wname0 Ion cel Mare")
        self.assertEqual("Ion cel Mare", g.strings[op.troop_set_name, A])
        self.assertEqual("Ion cel Mare", g.strings[op.party_set_name, PA])
        g.parties[PA, slot_party_coop_player] = 1
        g.console("wname0 Altul")
        self.assertEqual("Ion cel Mare", g.strings[op.troop_set_name, A])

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
