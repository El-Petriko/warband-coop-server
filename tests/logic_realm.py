"""L14: kingdoms for two players. The compiled steps run in memory, no game is started. See logic_pause.py for the box."""
import unittest

import header_common
from header_common import reg0
from header_operations import is_between, call_script, this_or_next
from module_coop_constants import *
from module_constants import *
from module_simple_triggers import simple_triggers
from test_coop_phase_ab import ID_parties as _P
centers_begin_id, centers_end_id = _P.p_town_1, _P.p_village_1
from test_coop_phase_ab import ID_troops, ID_parties, op
import test_coop_phase_ab as campaign


class CrownTests(unittest.TestCase):
    """The claimant sits on the throne: who served the usurper, and the second player who fought for him."""
    party, faction, notes, swear, bond, support, reign = [
        getattr(campaign.RebellionTests, n) if n in ("support", "reign") else campaign.MarshalTests.__dict__[n]
        for n in ("party", "faction", "notes", "swear", "bond", "support", "reign")]

    def setUp(self):
        campaign.RebellionTests.__dict__["setUp"](self)
        g = self.game
        self.b, self.pb = ID_troops.trp_coop_player_00 + 1, ID_parties.p_coop_player_00 + 1
        g.parties[self.pb, slot_party_coop_owner_uid] = 12
        self.released = []
        g.stubs["coop_ctx_load"] = lambda a: g.values.__setitem__(reg0, 1)
        for name in ("coop_dlg_ctx_enter", "coop_dlg_ctx_leave", "coop_ctx_save_and_diff", "coop_dx_player_join_faction",
                     "coop_realm_joined", "coop_note_push", "coop_server_notice"):
            g.stubs[name] = lambda *a: None
        g.stubs["appoint_faction_marshall"] = lambda f, t: g.factions.__setitem__((f, slot_faction_marshall), t)
        g.stubs["coop_oaths_end"] = lambda f: self.released.append(f)
        self.support(); self.reign()

    def crown(self):
        self.assertTrue(self.game.run("cf_coop_rebel_won", self.fac))

    def test_the_servants_of_the_usurper_are_free(self):
        self.crown()
        self.assertEqual([self.fac], self.released)
        self.assertEqual(self.claimant, self.game.factions[self.fac, slot_faction_leader])

    def test_the_war_of_the_other_supporter_is_over_too(self):
        g, slot, told = self.game, coop_menu_glob_slot("$supported_pretender"), []
        g.parties[self.pb, slot] = self.claimant
        g.stubs["coop_note_push"] = lambda party, *a: told.append(party)
        self.crown()
        self.assertEqual(0, g.parties[self.pb, slot])
        self.assertIn(self.pb, told)

    def test_a_second_crowning_changes_nothing_on_the_throne(self):
        g = self.game
        g.factions[self.fac, slot_faction_leader] = self.claimant
        g.factions[self.fac, slot_faction_marshall] = self.b
        self.crown()
        self.assertEqual([], self.released)
        self.assertNotEqual("fac_commoners", g.troops.get((self.claimant, slot_troop_change_to_faction)))
        self.assertFalse(g.troops.get((self.claimant, slot_troop_change_to_faction)))
        self.assertEqual(self.b, g.factions[self.fac, slot_faction_marshall])


class IdleKingdomTests(unittest.TestCase):
    def test_a_kingdom_nobody_holds_does_not_exist(self):
        """L27: Reports and Notes listed "Player Kingdom 2" to 16 and named the player the ruler of one."""
        w = campaign.MarshalTests(methodName="setUp"); w.setUp()
        g, kingdoms = w.game, campaign.ID_factions
        own, idle = kingdoms.fac_coop_kingdom_1, kingdoms.fac_coop_kingdom_5
        g.factions[own, slot_faction_coop_owner_troop], g.factions[own, slot_faction_leader] = w.a, w.a
        g.factions[own, slot_faction_state] = sfs_active
        g.run("coop_server_fix_factions")
        self.assertEqual((sfs_active, w.a), (g.factions[own, slot_faction_state], g.factions[own, slot_faction_leader]))
        self.assertEqual((sfs_inactive, -1), (g.factions[idle, slot_faction_state], g.factions[idle, slot_faction_leader]))


class MinisterTests(unittest.TestCase):
    def offered(self, **slots):
        """L27: what the minister offers when the player himself holds the place and is the marshal."""
        w = campaign.DialogueTests(methodName="setUp"); w.setUp()
        g, fac = w.game, campaign.ID_factions.fac_coop_kingdom_1
        w.select(0)
        g.values["$g_player_minister"] = ID_troops.trp_temporary_minister
        g.values["$players_kingdom"] = g.values["$g_coop_cur_player_fac"] = fac
        g.factions[fac, slot_faction_marshall] = w.actor
        for center in range(centers_begin_id, centers_end_id):
            g.parties[center, "faction"], g.parties[center, slot_town_lord] = fac, w.actor
        states = [option[2] for option in w.talk(ID_troops.trp_temporary_minister, "minister_talk")]
        return g, states

    def test_his_own_places_are_not_offered_and_the_marshal_is_myself(self):
        g, states = self.offered()
        self.assertNotIn("minister_grant_self_fief", states)
        self.assertIn("minister_change_marshal", states)
        self.assertEqual("str_myself", g.strings[header_common.s4])


class SpouseNoteTests(unittest.TestCase):
    def test_the_note_of_a_player_names_the_spouse(self):
        """L27: after the wedding the note of the player said nothing about it. Native writes it for troop 0."""
        g, actor = campaign.DialogueCampaign(), ID_troops.trp_coop_player_00 + 1
        g.troops[actor, slot_troop_spouse] = ID_troops.trp_npc1
        block = campaign.SCRIPTS["game_get_troop_note"]
        k = next(n for n, o in enumerate(block) if isinstance(o, tuple) and o[1:2] == (":coop_end",))
        k = next(n for n, o in enumerate(block) if isinstance(o, tuple) and len(o) > 1 and o[1] == ":coop_end")
        end = next(n for n in range(k + 1, len(block)) if block[n] in (op.try_end, (op.try_end,)))
        g.execute(campaign.parse_block(block[k:end + 1])[0], {":troop_no": actor}, ())
        self.assertEqual("str_coop_profile_spouse", g.strings[header_common.s49])


class World(campaign.DialogueCampaign):
    stubs = {}

    def run(self, name, *params):
        if name in self.stubs:
            self.stubs[name](*params)
            return True
        if name == "coop_server_notice":
            self.told.append(params[0])
            return True
        return campaign.DialogueCampaign.run(self, name, *params)

    def extra_op(self, code, args, get, put):
        if code != op.str_store_faction_name:
            return campaign.DialogueCampaign.extra_op(self, code, args, get, put)
        return True


class LordTests(unittest.TestCase):
    """The lords of a player's kingdom."""
    def test_the_king_hears_that_a_lord_left(self):
        g = World()
        fac, king = campaign.ID_factions.fac_coop_kingdom_1, ID_troops.trp_coop_player_00
        g.factions[fac, slot_faction_coop_owner_troop] = king
        g.parties[ID_parties.p_coop_player_00, slot_party_coop_player] = 2
        g.told = []
        g.players[1] = (102, king)
        g.run("coop_lord_left", ID_troops.trp_knight_1_1, fac, ID_factions_kingdom_2)
        g.run("coop_lord_left", ID_troops.trp_knight_1_1, ID_factions_kingdom_2, fac)
        self.assertEqual([1], g.told)

    def test_a_player_kingdom_without_walls_keeps_its_lords(self):
        text = [repr(tuple(o)) for t in simple_triggers for o in t[1] if isinstance(o, (tuple, list))]
        self.assertIn(repr((this_or_next | is_between, ":faction", coop_kingdoms_begin, coop_kingdoms_end)), text)
        self.assertIn(repr((call_script, "script_coop_lord_left", ":troop_no", ":faction", ":new_faction")), text)


class OathTests(unittest.TestCase):
    """The oath and the contract of the Native talk."""
    def setUp(self):
        g = self.game = World()
        g.told = []
        self.party, self.troop = ID_parties.p_coop_player_00, ID_troops.trp_coop_player_00
        self.fac = ID_factions_kingdom_2
        g.parties[self.party, slot_party_coop_player] = 2
        g.parties[self.party, slot_party_coop_owner_uid] = 7
        g.parties[self.party, slot_party_coop_char_created] = 1
        g.troops[self.troop, slot_troop_coop_kingdom] = self.fac

    def test_the_party_knows_the_oath_and_its_end(self):
        g = self.game
        g.active_parties = {self.party}
        g.stubs = {"coop_party_home_faction": lambda *a: None}
        for homage, sworn in ((1, self.fac), (0, 0)):
            g.troops[self.troop, slot_troop_coop_has_homage] = homage
            g.values["$g_coop_fief_ms"] = -10000
            g.run("coop_server_faction_tick")
            self.assertEqual(sworn, g.parties.get((self.party, slot_party_coop_vassal_fac), 0))

    def test_an_npc_king_pays_his_mercenary_once_a_week(self):
        g = self.game
        g.factions[self.fac, slot_faction_state] = sfs_active
        g.stubs = dict(g.stubs)
        g.gold[self.troop] = 100
        g.stubs["coop_mercenary_rates"] = lambda *a: g.values.update({header_common.reg1: 60})
        g.stubs["coop_server_send_party_sync"] = lambda *a: None
        g.run("coop_server_mercenary_pay", self.party, self.troop)
        g.run("coop_server_mercenary_pay", self.party, self.troop)
        self.assertEqual(160, g.gold[self.troop])


ID_factions_kingdom_2 = campaign.ID_factions.fac_kingdom_2

if __name__ == "__main__":
    unittest.main()
