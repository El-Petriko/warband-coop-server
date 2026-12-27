"""L17: both players choose in the same shared menu at once. The server takes the choices as they arrive. The compiled
steps of the scripts run in memory, no game is started. Runs in the box of run_all.sh, which puts test_coop_phase_ab.py
(the campaign in memory) beside the module. Its classes are used through `campaign.`, so that their tests do not run here."""
import unittest

import header_common
import test_coop_phase_ab as campaign
from header_common import reg0
from module_constants import *
from module_coop_constants import *
from test_coop_phase_ab import ID_troops

ORDERS = ((1, 2), (2, 1))


def world(cls):
    case = cls(methodName="setUp")
    case.setUp()
    return case


class VolunteerTests(unittest.TestCase):
    def test_both_hire_at_once_each_gets_his_own_share_once(self):
        recruit = ID_troops.trp_swadian_recruit
        for order in ORDERS:
            w = world(campaign.MenuBridgeTests)
            game, village = w.game, w.villages[0]
            game.parties[village, slot_center_volunteer_troop_type] = recruit
            game.parties[village, slot_center_volunteer_troop_amount] = 3
            for player in (1, 2):
                game.members[w.party(player)] = [(game.players[player][2], 1)]
                game.run("coop_server_center_enter", player, village)
                w.pick(player, "recruit_volunteers")
            stale = dict((p, (game.parties[w.party(p), slot_party_coop_mnu_serial], w.ids(p).index("recruit_them"))) for p in (1, 2))
            for player in order:
                w.pick(player, "recruit_them")
            for player in order: # the same packet once more
                game.message = iter(stale[player])
                game.run("coop_server_menu_pick", player)
            for player in (1, 2):
                actor = game.players[player][2]
                self.assertEqual([(actor, 1), (recruit, 3)], game.members[w.party(player)], order)
                self.assertEqual(970, game.gold[actor], order)


class MarketTests(unittest.TestCase):
    def test_both_buy_the_same_stack_one_gets_it_and_the_other_hears_why(self):
        for first, second in ORDERS:
            w = world(campaign.NativeMarketTests)
            game = w.game
            w.bind(2, w.party + 1, w.actor + 1)
            game.inventories[w.actor + 1] = w.empty_pack()
            game.gold[w.actor + 1] = 200
            boards = dict((p, w.board(player=p)) for p in (1, 2))
            rows = dict((p, w.board_row(boards[p], coop_market_buy)) for p in (1, 2))
            self.assertEqual(coop_market_saved, w.basket(boards[first], [rows[first]], player=first))
            gold = dict(game.gold)
            game.now += coop_market_save_interval_ms
            game.sent[:] = []
            self.assertEqual(coop_market_unavailable, w.basket(boards[second], [rows[second]], player=second))
            self.assertEqual([second], [player for player, _, packet in game.sent if "The trade was undone" in str(packet)])
            self.assertEqual(gold, dict(game.gold))
            stacks = lambda troop: [row for row in game.inventories[troop][10:] if row[0] > 0]
            self.assertEqual([[w.item, 0, 50]], stacks(w.actor + first - 1))
            self.assertEqual([], stacks(w.actor + second - 1))
            self.assertEqual([], stacks(w.merchant))


class GarrisonTests(unittest.TestCase):
    """Only the lord of a place opens its garrison and its cells, so the two meet there only when the place changes hands."""

    def place(self):
        w = world(campaign.DefenceTests)
        game, town = w.game, w.town
        game.parties[town, slot_town_lord] = game.players[1][2]
        for player in (1, 2):
            game.player_slots[player, slot_player_coop_center] = town + 1
            game.player_slots[player, 7000] = town
            game.members[w.party(player)] = [(game.players[player][2], 1), (ID_troops.trp_swadian_recruit, 20)]
        game.members[town] = []
        game.stubs["coop_native_party_limit"] = lambda troop: game.values.__setitem__(reg0, 60)
        game.stubs["game_get_upgrade_xp"] = lambda troop: game.values.__setitem__(reg0, 100)
        return w

    def move(self, w, player, take, count):
        w.game.message = iter([w.town, 1, ID_troops.trp_swadian_recruit, take, count, 0])
        w.game.run("coop_server_garrison_sync", player)

    def men(self, w):
        return [sum(n for t, n in w.game.members[who] if t == ID_troops.trp_swadian_recruit)
                for who in (w.party(1), w.party(2), w.town)]

    def test_the_other_one_is_refused_in_either_order(self):
        for order in ORDERS:
            w = self.place()
            for player in order:
                self.move(w, player, 0, 5)
            self.assertEqual([15, 20, 5], self.men(w), order)

    def test_the_old_lord_loses_nothing_and_gives_nothing_after_the_place_changed_hands(self):
        w = self.place()
        self.move(w, 1, 0, 5)
        w.game.parties[w.town, slot_town_lord] = w.game.players[2][2]
        w.game.texts[:] = []
        self.move(w, 1, 1, 5)
        self.assertEqual([15, 20, 5], self.men(w))
        self.assertIn(1, [player for player, _ in w.game.texts])
        self.move(w, 2, 1, 5)
        self.assertEqual([15, 25, 0], self.men(w))


class PrisonBreakTests(unittest.TestCase):
    def test_both_open_the_same_cells_nobody_is_freed_twice(self):
        looter, lord = ID_troops.trp_looter, ID_troops.trp_knight_1_1
        for order in ORDERS:
            w = world(campaign.RealmTests)
            game, op = w.game, campaign.op
            game.heroes.add(lord)
            game.prisoners[w.castle] = [(lord, 1), (looter, 6)]
            base = game.extra_op
            def extra(code, args, get, put):
                if code == op.party_get_num_prisoner_stacks: put(args[0], len(game.prisoners[get(args[1])]))
                elif code == op.party_prisoner_stack_get_troop_id: put(args[0], game.prisoners[get(args[1])][get(args[2])][0])
                elif code == op.party_remove_prisoners:
                    game.prisoners[get(args[0])] = [r for r in game.prisoners[get(args[0])] if r[0] != get(args[1])]
                else: return base(code, args, get, put)
                return True
            game.extra_op = extra
            freed = []
            for player in order:
                game.run("coop_break_free", w.party(player), w.castle)
                freed.append(game.values[reg0])
            self.assertEqual([1, 0], freed, order)
            self.assertEqual([(looter, 6)], game.prisoners[w.castle], order)


class EncounterTests(unittest.TestCase):
    """Both have the menu of the same hostile lord in front of them."""

    def meet(self):
        w = world(campaign.DefenceTests)
        game = w.game
        for player in (1, 2):
            game.run("coop_server_make_hostile", w.party(player), w.enemy)
        battles, joined = w.real_battles(), []
        def reinforce(slot, party, side, player):
            joined.append((party, side, player))
            game.values[reg0] = 1
        game.stubs["coop_server_battle_reinforce"] = reinforce # the scene server is not there
        for player in (1, 2):
            game.run("coop_mnu_open_enemy", player, w.lord)
            self.assertEqual("simple_encounter", w.menu(player))
        return w, battles, joined

    def test_both_attack_the_second_steps_into_the_battle_of_the_first(self):
        for first, second in ORDERS:
            w, battles, joined = self.meet()
            w.pick(first, "encounter_attack")
            w.pick(second, "encounter_attack")
            self.assertEqual(1, len(battles))
            self.assertIn((w.party(first), 0), w.roster(battles[0]))
            self.assertEqual([(w.party(second), 0, second)], joined)
            self.assertEqual((None, None), (w.menu(1), w.menu(2)))

    def test_one_attacks_and_the_other_leaves_only_with_his_own_party(self):
        for attacker, leaver in ORDERS:
            for leaves_first in (False, True):
                w, battles, joined = self.meet()
                turns = [(attacker, "encounter_attack"), (leaver, "encounter_leave")]
                for player, option in turns[::-1] if leaves_first else turns:
                    w.pick(player, option)
                self.assertEqual(1, len(battles))
                self.assertIn(w.party(attacker), [party for party, _ in w.roster(battles[0])])
                self.assertNotIn(w.party(leaver), [party for party, _ in w.roster(battles[0])])
                self.assertEqual([], joined)
                self.assertEqual(0, w.game.parties[w.party(leaver), slot_party_coop_battle])
                self.assertIsNone(w.menu(leaver))


class PeerTradeTests(unittest.TestCase):
    """Each of the two offers something at the same moment and each accepts."""

    def test_both_offers_and_both_answers_nothing_is_doubled_or_lost(self):
        for first, second in ORDERS:
            w = world(campaign.NativeMarketTests)
            game, mine, his = w.game, w.actor, w.actor + 1
            w.bind(2, w.party + 1, his)
            for player in (1, 2):
                game.player_slots[player, slot_player_coop_center] = 0
            game.inventories[his] = w.empty_pack()
            game.gold[his] = 100
            game.inventories[mine][10] = [w.item, 0, 50]
            # 1 sells his grain for 40, 2 gives 30 away
            w.peer_action(1, coop_trade_offer, w.party + 1, 10, w.item, 50, 40 + coop_trade_balance_limit)
            w.peer_action(2, coop_trade_offer, w.party, coop_trade_no_item, 0, 0, coop_trade_balance_limit - 30)
            nonce = dict((p, game.player_slots[p, slot_player_coop_trade_nonce]) for p in (1, 2))
            for player in (first, second, first, second): # each answer twice
                w.peer_action(player, coop_trade_accept, nonce[player])
                game.now += coop_market_save_interval_ms
            self.assertEqual((270, 30), (game.gold[mine], game.gold[his]), (first, second))
            self.assertEqual(-1, game.inventories[mine][10][0])
            self.assertEqual([[w.item, 0, 50]], [row for row in game.inventories[his][10:] if row[0] > 0])


if __name__ == "__main__":
    unittest.main()
