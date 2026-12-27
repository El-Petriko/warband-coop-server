"""L14: kingdoms for two players. The compiled steps run in memory, no game is started. See logic_pause.py for the box."""
import unittest

from header_common import reg0
from header_operations import is_between, call_script, this_or_next
from module_coop_constants import *
from module_constants import *
from module_simple_triggers import simple_triggers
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

    def test_a_second_crowning_changes_nothing_on_the_throne(self):
        g = self.game
        g.factions[self.fac, slot_faction_leader] = self.claimant
        g.factions[self.fac, slot_faction_marshall] = self.b
        self.crown()
        self.assertEqual([], self.released)
        self.assertNotEqual("fac_commoners", g.troops.get((self.claimant, slot_troop_change_to_faction)))
        self.assertFalse(g.troops.get((self.claimant, slot_troop_change_to_faction)))
        self.assertEqual(self.b, g.factions[self.fac, slot_faction_marshall])


class World(campaign.DialogueCampaign):
    def run(self, name, *params):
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


ID_factions_kingdom_2 = campaign.ID_factions.fac_kingdom_2

if __name__ == "__main__":
    unittest.main()
