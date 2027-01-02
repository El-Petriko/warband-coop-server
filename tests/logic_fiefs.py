"""L14: fiefs of a lord who is a coop player work as those of the one player of Native. In memory, no game."""
import unittest

from module_coop_constants import *
from module_constants import *
from module_coop_v41 import coop_v41_server_menus
from module_coop_menus import _own_menus, _patched
from module_simple_triggers import simple_triggers
from test_coop_phase_ab import ID_factions, ID_menus, ID_parties, ID_troops, op, parse_block
import test_coop_phase_ab as campaign

PLAYERS = (ID_troops.trp_coop_player_00, ID_troops.trp_coop_player_00 + 1)
AI = ID_troops.trp_knight_1_1


def steps(block):
    return [tuple(o) if isinstance(o, (tuple, list)) else (o,) for o in block]


def trigger(mark):
    found = [t for t in simple_triggers if mark in steps(t[1])]
    assert len(found) == 1, (len(found), mark)
    return found[0][1]


class World(unittest.TestCase):
    """Two players, the helpers of the fief tests of the campaign."""
    setUp = campaign.RealmTests.setUp
    party, faction = campaign.RealmTests.party, campaign.RealmTests.faction
    notes, swear, take, pick = (campaign.RealmTests.notes, campaign.RealmTests.swear,
                                campaign.RealmTests.take, campaign.RealmTests.pick)

    def menu(self, player):
        active = self.game.parties[self.party(player), slot_party_coop_mnu_active]
        names = dict((v, k[5:]) for k, v in vars(ID_menus).items() if k.startswith("menu_"))
        names.update((1000 + i, m[0]) for i, m in enumerate(_own_menus()))
        return names[active - 1] if active else None

    def ids(self, player):
        from module_game_menus import coop_native_menus
        party, out = self.party(player), []
        for k in range(self.game.parties[party, slot_party_coop_mnu_nopts]):
            e = self.game.parties[party, slot_party_coop_mnu_opt_e + k]
            m = e // campaign.MENU_ROW
            rows = (_own_menus()[m - 1000] if m >= 1000 else _patched(coop_native_menus[m]))[5] if e >= 0 else []
            out.append(rows[e % campaign.MENU_ROW][0] if e >= 0 and e % campaign.MENU_ROW < len(rows) else "-")
        return out


class LordTests(World):
    """R5: Native leaves the places of its player alone."""
    def places(self):
        g = self.game
        first = ID_parties.p_town_1
        for place, lord in zip((first, first + 1, first + 2), PLAYERS + (AI,)):
            g.parties[place, slot_town_lord] = lord
        return first, first + 1, first + 2

    def test_nobody_leaves_the_dungeon_of_a_player_behind_his_back(self):
        g = self.game
        places = self.places()
        prisoner = ID_troops.trp_knight_2_1
        g.heroes.add(prisoner)
        g.troops[prisoner, slot_troop_occupation] = slto_kingdom_hero
        for place in places: g.prisoners[place] = [(prisoner, 1)]
        g.random = lambda low, high: low
        g.stubs["calculate_ransom_amount_for_troop"] = lambda troop: g.values.__setitem__(("reg", 0), 100)
        freed = []
        g.stubs["remove_troop_from_prison"] = lambda troop: freed.append(troop)
        mark = (op.call_script, "script_calculate_ransom_amount_for_troop", ":stack_troop")
        g.execute(parse_block(trigger(mark))[0], {}, ())
        self.assertEqual(1, len(freed))

    def test_native_rows_exclude_every_player(self):
        # garrison money and garrison training: both rows carry the same exclusion as the hiring of men
        for mark, lord in (((op.call_script, "script_calculate_weekly_party_wage", ":center_no"), ":coop_lord"),
                           ((op.neq, ":center_lord", "trp_player"), ":center_lord")):
            rows = steps(trigger(mark))
            self.assertIn((op.neg | op.is_between, lord, "trp_coop_player_00", ":coop_end"), rows)


class GiveTests(World):
    """R4: a king of the game gives a conquest to a lord."""
    def kingdom(self, king):
        g, fac = self.game, self.faction(1)
        self.fac = fac
        self.king, self.vassal = PLAYERS[king - 1], PLAYERS[2 - king]
        self.kp, self.vp = self.party(king), self.party(3 - king)
        g.factions[fac, slot_faction_state], g.factions[fac, slot_faction_leader] = sfs_active, self.king
        g.factions[fac, slot_faction_coop_owner_troop] = self.king
        g.troops[self.king, slot_troop_coop_kingdom] = fac
        g.parties[self.kp, "faction"] = fac
        self.swear(self.vassal, self.vp, fac)

    def lords(self, count):
        for k in range(count):
            self.game.troops[AI + k, slot_troop_occupation] = slto_kingdom_hero
            self.game.troops[AI + k, "faction"] = self.fac
            self.game.heroes.add(AI + k)

    def given(self):
        out = []
        for name in ("coop_mx_give_center_to_lord", "coop_dx_give_center_to_lord", "give_center_to_lord"):
            self.game.stubs[name] = lambda center, lord, garrison: out.append((center, lord))
        return out

    def check_gives_to_his_lord(self, king):
        self.kingdom(king); self.lords(1); given = self.given()
        g = self.game
        self.take(self.vp)
        g.run("coop_note_open", king, self.kp)
        self.assertEqual(["give", "keep", "lords", "later"], self.ids(king))
        self.pick(king, "lords")
        self.assertEqual("coop_fief_lords", self.menu(king))
        self.pick(king, "lord_0")
        self.assertEqual([(self.castle, AI)], given)
        self.assertEqual(AI, g.parties[self.castle, slot_town_lord])
        self.assertIn(self.own_menu["coop_fief_other"] + 1, [n[0] for n in self.notes(self.vp)])

    def test_first_player_gives_to_his_lord(self):
        self.check_gives_to_his_lord(1)

    def test_second_player_gives_to_his_lord(self):
        self.check_gives_to_his_lord(2)

    def test_native_thanks_once_and_the_villages_once(self):
        self.kingdom(1); self.lords(2)
        g = self.game
        village = ID_parties.p_village_2
        g.parties[village, slot_village_bound_center] = self.castle
        g.parties[village, "faction"] = self.fac
        thanks = []
        for head in ("", "coop_mx_", "coop_dx_"):
            g.stubs[head + "troop_change_relation_with_troop"] = lambda a, b, value: thanks.append((a, b, value))
            g.stubs[head + "troop_get_relation_with_troop"] = lambda *a: g.values.__setitem__(("reg", 0), 0)
            for name in ("update_troop_notes", "update_center_notes", "update_faction_notes"):
                g.stubs[head + name] = lambda *a: None
        self.take(self.kp)
        g.run("coop_note_open", 1, self.kp)
        self.pick(1, "lords")
        self.pick(1, "lord_0")
        self.assertEqual((AI, AI), (g.parties[self.castle, slot_town_lord], g.parties[village, slot_town_lord]))
        self.assertEqual([(AI, self.king, 10)], [t for t in thanks if t[0] == AI and t[1] == self.king])

    def check_takes_himself(self, king):
        self.kingdom(king); self.lords(10); given = self.given()
        g = self.game
        self.take(self.kp)
        self.assertLess(g.parties[self.castle, slot_town_lord], 0)
        g.run("coop_note_open", king, self.kp)
        self.assertEqual(["keep", "lords", "later"], self.ids(king))
        self.pick(king, "lords")
        self.assertEqual(["lord_%d" % k for k in range(8)] + ["more", "think"], self.ids(king))
        self.pick(king, "more")
        self.assertEqual(["lord_0", "lord_1", "lord_2", "first", "think"], self.ids(king))
        self.pick(king, "lord_2") # the other player
        self.assertEqual(([(self.castle, self.vassal)], self.vassal), (given, g.parties[self.castle, slot_town_lord]))
        self.assertEqual([(self.own_menu["coop_fief_got"] + 1, self.castle, 0)], self.notes(self.vp))

    def test_first_player_takes_and_chooses(self):
        self.check_takes_himself(1)

    def test_second_player_takes_and_chooses(self):
        self.check_takes_himself(2)

    def test_no_answer_leaves_it_to_the_king_who_took_it(self):
        self.kingdom(1); self.lords(1)
        g = self.game
        self.take(self.kp)
        g.hours = g.parties[self.castle, slot_center_coop_claim_h] + 72
        g.run("coop_claim_tick")
        self.assertEqual(self.king, g.parties[self.castle, slot_town_lord])
        self.assertNotIn(self.own_menu["coop_fief_other"] + 1, [n[0] for n in self.notes(self.kp)])

    def test_a_castle_the_lords_gave_away_is_told_to_who_asked(self):
        """L27: the vote of the lords gave it to one of them and nothing was said."""
        self.kingdom(1); self.lords(1)
        g = self.game
        self.take(self.vp)
        g.parties[self.castle, slot_town_lord] = AI
        g.hours = g.parties[self.castle, slot_center_coop_claim_h] + 24
        g.run("coop_claim_tick")
        self.assertIn((self.own_menu["coop_fief_other"] + 1, self.castle, 900), self.notes(self.vp))
        g.run("coop_note_open", 2, self.vp)
        self.assertEqual(["accept_decision", "leave_faction"], self.ids(2))


class BuildTests(World):
    def test_a_lord_who_is_away_is_told_later(self):
        g = self.game
        g.stubs["get_improvement_details"] = lambda project: None
        for player, lord in zip((1, 2), PLAYERS):
            party = self.party(player)
            g.parties[self.castle, slot_town_lord] = lord
            g.parties[party, slot_party_coop_player] = 0
            g.run("coop_tell_improvement", self.castle, slot_center_has_watch_tower)
            self.assertEqual([(self.own_menu["coop_built"] + 1, self.castle, slot_center_has_watch_tower)], self.notes(party))


class ReportTests(World):
    """R6: the reports of a place, for its lord."""
    def check_reads(self, player):
        g = self.game
        village = ID_parties.p_village_1 + player - 1
        g.parties[village, slot_town_lord] = PLAYERS[player - 1]
        g.parties[village, slot_center_accumulated_rents] = 700
        for name in ("center_get_food_consumption", "center_get_goods_availability", "center_get_production", "center_get_consumption"):
            g.stubs[name] = g.stubs["coop_mx_" + name] = lambda *a: None
        g.run("coop_server_center_enter", player, village)
        self.pick(player, "village_reports")
        self.assertEqual("center_reports", self.menu(player))
        self.pick(player, "to_price_and_productions")
        self.assertEqual("price_and_production", self.menu(player))
        seen = 1
        while "more_goods" in self.ids(player):
            self.pick(player, "more_goods")
            seen += 1
        self.assertEqual(len([m for m in _own_menus() if m[0].startswith("coop_prices_")]) + 1, seen)
        self.pick(player, "go_back_dot")
        self.assertEqual("village", self.menu(player))

    def test_first_player_reads_his_village(self):
        self.check_reads(1)

    def test_second_player_reads_his_village(self):
        self.check_reads(2)


if __name__ == "__main__":
    unittest.main()
