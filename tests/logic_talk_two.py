"""L18: both players stand in the same talk and choose one after the other. The second one chose among answers drawn before
the world changed. The compiled steps run in memory, no game is started. Runs in the box of run_all.sh, which puts
test_coop_phase_ab.py (the campaign in memory) beside the module."""
import unittest

import test_coop_phase_ab as campaign
from header_common import reg0
from module_constants import *
from module_coop_constants import *
from module_coop_dialogs import _analyze
from test_coop_phase_ab import ID_parties, ID_troops

ORDERS = ((1, 2), (2, 1))
GONE = "@This is no longer possible."


class TalkWorld(object):
    def __init__(self):
        case = campaign.MenuBridgeTests(methodName="setUp")
        case.setUp()
        self.game, self.party, self.town, self.village = case.game, case.party, ID_parties.p_town_1, case.villages[0]
        self.game.active_parties.add(self.town)
        self.game.parties[self.town, slot_party_type] = spt_town

    def actor(self, player):
        return self.game.players[player][2]

    def talk(self, player, troop, state, center, context=tc_tavern_talk):
        """A free talk with somebody who leads no party, as module_coop_life.py starts it."""
        game = self.game
        game.values.update({"$g_coop_talk_troop": troop, "$g_coop_talk_ctx": context, "$g_coop_talk_center": center,
                            "$g_coop_talk_state": _analyze()["states"][state]})
        game.run("coop_dlg_map_start", player, center)

    def choose(self, player, text):
        rows = self.rows[player]
        found = [i for i, row in enumerate(rows) if text in row]
        assert found, (text, rows)
        self.game.run("coop_dlg_map_choose", player, found[0])

    def look(self, player):
        """What the last step showed to this player."""
        texts = _analyze()["dialogs"] # the rows are names of strings, the text is in the Native row
        self.__dict__.setdefault("rows", {})[player] = [
            texts[int(o.rsplit("_", 1)[1])][3] if o.startswith("str_coop_dt_") else o for o in self.game.options]
        return self.rows[player]


class MercenaryTests(unittest.TestCase):
    def test_both_hire_the_same_men_only_the_first_gets_them(self):
        men = ID_troops.trp_mercenary_swordsman
        for first, second in ORDERS:
            w = TalkWorld()
            game = w.game
            game.parties[w.town, slot_center_mercenary_troop_type] = men
            game.parties[w.town, slot_center_mercenary_troop_amount] = 4
            for player in (1, 2):
                game.gold[w.actor(player)] = 100000
                game.members[w.party(player)] = [(w.actor(player), 1)]
                w.talk(player, men, "start", w.town)
                self.assertTrue(any("I will hire all" in row for row in w.look(player)), w.look(player))
            w.choose(first, "I will hire all")
            paid = 100000 - game.gold[w.actor(first)]
            self.assertGreater(paid, 0)
            w.choose(second, "I will hire all")
            hired = [sum(n for t, n in game.members[w.party(p)] if t == men) for p in (first, second)]
            self.assertEqual(([4, 0], 100000, 0), (hired, game.gold[w.actor(second)],
                                                  game.parties[w.town, slot_center_mercenary_troop_amount]))
            self.assertEqual([GONE], game.notes)
            # the answers are drawn again as things are now, and the talk can still be ended
            self.assertFalse(any("hire" in row for row in w.look(second)), w.look(second))
            w.choose(second, "don't need any other men")
            self.assertEqual(0, game.troops[w.actor(second), slot_troop_coop_dlg_active])


class LostWordsTests(unittest.TestCase):
    def test_the_commander_answers_and_the_window_stays_for_it(self): # bug 5
        w = TalkWorld()
        game, castle = w.game, ID_parties.p_castle_1
        game.active_parties.add(castle)
        game.stubs["coop_siege_strengths"] = lambda: game.values.update({"$g_enemy_strength": 500, "$g_ally_strength": 10})
        w.talk(1, ID_troops.trp_swadian_footman, "start", castle, tc_castle_commander)
        w.look(1)
        del game.sent[:]
        w.choose(1, "Surrender!")
        self.assertEqual(0, game.troops[w.actor(1), slot_troop_coop_dlg_active])
        self.assertNotIn(coop_ev_s2c_map_dlg_close, [event for _, event, _ in game.sent])

    def test_a_lord_put_in_a_hall_can_be_spoken_with(self): # bugs 9, 56
        w = TalkWorld()
        game, lord, town = w.game, ID_troops.trp_knight_1_1, w.town
        game.troops[lord, slot_troop_cur_center] = 0
        game.troops[lord, slot_troop_leaded_party] = -1
        game.troops[lord, slot_troop_prisoner_of_party] = -1
        here = lambda: bool(game.run("cf_coop_scene_speaker", lord, town, coop_scene_castle))
        self.assertFalse(here())
        game.dictionaries[7] = {"@npc_n": 1, "@npc_0_t": lord}
        game.run("coop_hall_mark", 7, town)
        self.assertTrue(here())

    def test_a_beaten_lord_is_met_by_a_man_just_back_from_the_battle(self): # bug 65
        w = TalkWorld()
        game, party, guard = w.game, w.party(1), 950
        game.active_parties.add(guard)
        game.parties[party, slot_party_coop_fresh] = 1
        game.parties[guard, slot_party_coop_beaten_party] = 1
        self.assertTrue(game.run("cf_coop_may_meet", party, guard))


class TruceTests(unittest.TestCase):
    def test_the_peace_is_made_only_by_accepting_and_once(self):
        for answer, made in (("On second thought", 0), ("I accept", 1)):
            w = TalkWorld()
            game, lord, peace = w.game, ID_troops.trp_knight_1_1, []
            game.heroes.add(lord)
            # he leads his kingdom and the player holds a place, so he offers a truce
            fac = campaign.ID_factions.fac_kingdom_1
            game.troops[lord, "faction"] = fac
            game.factions[fac, slot_faction_leader] = lord
            game.parties[w.party(1), "faction"] = game.parties[w.village, "faction"] = campaign.ID_factions.fac_coop_kingdom_1
            base = game.extra_op
            def extra(code, args, get, put):
                if code == campaign.op.faction_slot_ge: # does not stop the script when it holds
                    return game.factions[get(args[0]), get(args[1])] >= get(args[2])
                if code == campaign.op.encountered_party_is_attacker:
                    return False
                return base(code, args, get, put)
            game.extra_op = extra
            game.stubs["coop_dx_diplomacy_start_peace_between_kingdoms"] = lambda *a: peace.append(a)
            game.stubs["coop_dx_npc_decision_checklist_peace_or_war"] = lambda *a: game.values.__setitem__(reg0, 1)
            game.troops[w.actor(1), slot_troop_coop_rtr] = 50 # below 10 no king makes peace with him
            w.talk(1, lord, "lord_ask_pardon", w.town)
            w.look(1)
            self.assertEqual([], peace, "made while the answers were drawn")
            w.choose(1, answer)
            self.assertEqual(made, len(peace), answer)


class CattleTests(unittest.TestCase):
    """Another answer about something both see: no cattle can be bought in a village that was looted meanwhile."""

    def test_the_village_was_looted_while_he_read_the_answers(self):
        for looted in (False, True):
            w = TalkWorld()
            game = w.game
            elder = ID_troops.trp_village_1_elder
            game.parties[w.village, slot_town_elder] = elder
            game.parties[w.village, slot_village_state] = svs_normal
            for player in (1, 2):
                w.talk(player, elder, "village_elder_trade_begin", w.village, tc_town_talk)
                w.look(player)
            if looted:
                game.parties[w.village, slot_village_state] = svs_looted
            w.choose(2, "buy some cattle")
            self.assertEqual(looted, GONE in game.notes, game.notes)
            # a refused answer draws the same answers again, without the cattle
            self.assertEqual(looted, any("food and supplies" in row for row in w.look(2)), w.look(2))
            self.assertFalse(looted and any("cattle" in row for row in w.look(2)), w.look(2))


if __name__ == "__main__":
    unittest.main()
