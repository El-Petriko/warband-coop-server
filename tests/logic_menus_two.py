"""L17: both players choose in the same shared menu at once. The server takes the choices as they arrive. The compiled
steps of the scripts run in memory, no game is started. Runs in the box of run_all.sh, which puts test_coop_phase_ab.py
(the campaign in memory) beside the module. Its classes are used through `campaign.`, so that their tests do not run here."""
import unittest

import header_common
import test_coop_phase_ab as campaign
from header_common import reg0
from module_constants import *
from module_coop_constants import *
from test_coop_phase_ab import ID_factions, ID_menus, ID_troops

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


class LeaveLastTests(unittest.TestCase):
    def test_leave_is_the_last_line_of_a_town(self):
        """L27: "Enter the prison", "Show reports" and "Visit your brewery" stood under "Leave..."."""
        w = world(campaign.MenuBridgeTests)
        game, town = w.game, campaign.ID_parties.p_town_1
        game.active_parties.add(town)
        game.parties[town, slot_party_type] = 3
        game.parties[town, slot_town_lord] = game.players[1][2]
        game.parties[town, slot_center_is_besieged_by] = -1
        game.parties[town, "faction"] = ID_factions.fac_kingdom_2
        game.members[town] = [(ID_troops.trp_swadian_recruit, 50)]
        game.stubs["coop_dx_get_kingdom_lady_social_determinants"] = lambda *a: None
        game.run("coop_server_center_enter", 1, town)
        self.assertEqual("town", w.menu(1))
        self.assertIn("center_reports", w.ids(1))
        self.assertEqual("town_leave", w.ids(1)[-1])


class CastleMeetingTests(unittest.TestCase):
    def test_a_lord_inside_comes_to_the_gate_and_talks(self):
        """L27: "Request a meeting with someone." closed the menu, so no letter could be handed over."""
        w = world(campaign.MenuBridgeTests)
        game, castle, lord = w.game, campaign.ID_parties.p_castle_1, ID_troops.trp_knight_1_1
        game.active_parties |= {castle, 950}
        game.parties[castle, slot_party_type] = 2
        game.parties[castle, slot_town_lord] = game.parties[castle, slot_center_is_besieged_by] = -1
        game.parties[castle, "faction"] = ID_factions.fac_kingdom_2
        game.members[castle] = [(ID_troops.trp_swadian_recruit, 50)]
        game.heroes.add(lord)
        game.members[950] = [(lord, 1)]
        game.attached[950] = castle
        game.troops[lord, slot_troop_occupation] = slto_kingdom_hero
        opened = []
        game.stubs["coop_talk_open"] = lambda *a: opened.append(a)
        game.run("coop_server_center_enter", 1, castle)
        w.pick(1, "approach_gates")
        w.pick(1, "request_meeting_commander")
        self.assertEqual("coop_gate_meet", w.menu(1))
        self.assertEqual(["guard_meet_0", "forget_it"], w.ids(1))
        w.pick(1, "guard_meet_0")
        self.assertEqual([lord], [row[1] for row in opened])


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
        w.game.message = iter([w.town, 1, ID_troops.trp_swadian_recruit, take, count, 0, 0])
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


    def test_a_captive_friend_of_those_cells_goes_free_without_a_throw_of_the_dice(self):
        w = world(campaign.RealmTests)
        game, op = w.game, campaign.op
        base = game.extra_op
        def extra(code, args, get, put):
            if code != op.party_get_num_prisoner_stacks: return base(code, args, get, put)
            put(args[0], 0)
            return True
        game.extra_op = extra
        friend = w.party(2)
        game.parties[friend, slot_party_coop_captive] = w.castle + 1
        game.parties[friend, slot_party_coop_mnu_rest_on] = 1
        game.run("coop_break_free", w.party(1), w.castle)
        free = ID_menus.menu_captivity_end_exchanged_with_prisoner + 1
        self.assertEqual(1, game.values[reg0])
        self.assertEqual([free, free, 0], [game.parties[friend, s] for s in (slot_party_coop_mnu_pending, slot_party_coop_captive_menu, slot_party_coop_mnu_rest_on)])
        self.assertEqual(1, game.parties[friend, slot_party_coop_captive]) # still in the menu of freedom, but not of those cells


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


class SharedSiegeTests(unittest.TestCase):
    """Both camp before the same castle: the siege stands as long as one of them is there."""

    def camp(self, owner=1):
        w = world(campaign.ConquestTests)
        game, friend = w.game, 3 - owner
        for player in (1, 2):
            game.run("coop_server_make_hostile", w.party(player), w.enemy)
            game.run("coop_server_center_enter", player, w.castle)
        for player in (owner, friend):
            w.pick(player, "castle_start_siege")
            self.assertEqual("castle_besiege", w.menu(player))
        self.assertEqual(w.party(owner), self.owner(w))
        return w, owner, friend

    def owner(self, w):
        return w.game.parties[w.castle, slot_center_is_besieged_by]

    def state(self, w):
        return w.game.parties[w.castle, slot_village_state]

    def test_one_gives_up_the_other_keeps_the_siege(self):
        for owner in (1, 2):
            w, owner, friend = self.camp(owner)
            w.pick(owner, "lift_siege")
            self.assertEqual((w.party(friend), svs_under_siege), (self.owner(w), self.state(w)))
            w.pick(friend, "lift_siege")
            self.assertEqual((-1, svs_normal), (self.owner(w), self.state(w)))

    def test_the_friend_gives_up_the_owner_keeps_the_siege(self):
        w, owner, friend = self.camp()
        w.pick(friend, "lift_siege")
        self.assertEqual((w.party(owner), svs_under_siege), (self.owner(w), self.state(w)))

    def test_the_owner_rides_away(self):
        w, owner, friend = self.camp()
        w.game.distances[w.party(owner), w.castle] = 9
        w.game.run("coop_mnu_siege_leave", w.party(owner))
        self.assertEqual((w.party(friend), svs_under_siege), (self.owner(w), self.state(w)))
        w.game.distances[w.party(friend), w.castle] = 9
        w.game.run("coop_mnu_siege_leave", w.party(friend))
        self.assertEqual((-1, svs_normal), (self.owner(w), self.state(w)))

    def test_the_owner_loses_his_connection(self):
        w, owner, friend = self.camp()
        w.game.active_parties.discard(w.party(owner)) # disable_party
        w.game.run("coop_siege_step", w.castle, 5)
        self.assertEqual((w.party(friend), svs_under_siege), (self.owner(w), self.state(w)))
        w.game.active_parties.discard(w.party(friend))
        w.game.run("coop_siege_step", w.castle, 6)
        self.assertEqual((-1, svs_normal), (self.owner(w), self.state(w)))

    def test_nobody_inherits_a_siege_who_does_not_camp_there(self):
        def passes_by(w, party): w.game.parties[party, coop_menu_glob_slot("$g_player_besiege_town")] = -1
        def far(w, party): w.game.distances[party, w.castle] = 9
        def captive(w, party): w.game.parties[party, slot_party_coop_captive] = 1
        def at_peace(w, party):
            fac = w.game.parties[party, "faction"]
            w.game.relations[fac, w.enemy] = w.game.relations[w.enemy, fac] = 0
        for change in (passes_by, far, captive, at_peace):
            w, owner, friend = self.camp()
            change(w, w.party(friend))
            w.pick(owner, "lift_siege")
            self.assertEqual((-1, svs_normal), (self.owner(w), self.state(w)), change.__name__)

    def test_an_old_menu_does_not_lift_the_siege_of_a_lord(self):
        w, owner, friend = self.camp()
        w.game.active_parties.add(960)
        w.game.parties[w.castle, slot_center_is_besieged_by] = 960
        w.pick(owner, "lift_siege")
        self.assertEqual((960, svs_under_siege), (self.owner(w), self.state(w)))

    def test_the_storm_of_one_fails_the_other_still_camps(self):
        for loser in (1, 2):
            w, owner, friend = self.camp()
            game, meta = w.game, 5000
            game.active_parties.add(meta)
            game.parties[meta, slot_battle_meta_lead_1] = w.castle
            game.parties[w.party(loser), slot_party_coop_captive] = w.castle + 1
            game.run("coop_def_settle", 0, 0, 1, meta)
            self.assertEqual((w.party(3 - loser), svs_under_siege), (self.owner(w), self.state(w)))
            game.parties[w.party(3 - loser), slot_party_coop_captive] = w.castle + 1
            game.run("coop_def_settle", 0, 0, 1, meta)
            self.assertEqual((-1, svs_normal), (self.owner(w), self.state(w)))

    def test_a_storm_lost_takes_them_prisoner_and_lifts_the_siege(self):
        w, owner, friend = self.camp()
        game, meta = w.game, 5000
        game.active_parties.update((meta, w.castle))
        game.parties[meta, slot_battle_meta_lead_1] = w.castle
        for player in (1, 2): # as the result of the battle does it, before the sieges are looked at
            game.run("coop_mnu_defeated", w.party(player), meta, 1, coop_outcome_defeat)
            self.assertEqual(w.castle + 1, game.parties[w.party(player), slot_party_coop_captive])
        game.run("coop_def_settle", 0, 0, 1, meta)
        self.assertEqual((-1, svs_normal), (self.owner(w), self.state(w)))

    def test_the_second_comes_later_and_joins_the_siege(self):
        for first in (1, 2):
            second = 3 - first
            w = world(campaign.ConquestTests)
            game = w.game
            for player in (1, 2):
                game.run("coop_server_make_hostile", w.party(player), w.enemy)
            for player in (first, second):
                game.run("coop_server_center_enter", player, w.castle)
                self.assertIn("castle_start_siege", w.ids(player), (first, player))
                w.pick(player, "castle_start_siege")
                self.assertEqual("castle_besiege", w.menu(player))
                self.assertEqual(w.party(first), self.owner(w))
            w.pick(first, "lift_siege")
            self.assertEqual((w.party(second), svs_under_siege), (self.owner(w), self.state(w)))

    def test_nobody_joins_the_siege_of_a_lord(self):
        w = world(campaign.ConquestTests)
        game = w.game
        game.run("coop_server_make_hostile", w.party(1), w.enemy)
        game.active_parties.add(960)
        game.parties[w.castle, slot_center_is_besieged_by] = 960
        game.run("coop_server_center_enter", 1, w.castle)
        self.assertNotIn("castle_start_siege", w.ids(1))

    def peace(self, w, player):
        for name in ("exchange_prisoners_between_factions", "set_player_relation_with_faction",
                     "event_kingdom_make_peace_with_kingdom"):
            w.game.stubs[name] = lambda *a: None
        w.game.run("diplomacy_start_peace_between_kingdoms", w.faction(player), w.enemy, 0)

    def test_the_peace_of_the_owner_leaves_the_siege_to_the_friend_at_war(self):
        for own_kingdom in (False, True): # the second also goes through the block for $g_player_besiege_town
            w, owner, friend = self.camp()
            if own_kingdom:
                w.game.values["$players_kingdom"] = w.faction(owner)
                w.game.values["$g_player_besiege_town"] = w.castle
            self.peace(w, owner)
            self.assertEqual((w.party(friend), svs_under_siege), (self.owner(w), self.state(w)), own_kingdom)
            self.peace(w, friend)
            self.assertEqual((-1, svs_normal), (self.owner(w), self.state(w)), own_kingdom)

    def test_the_daily_pass_leaves_the_siege_to_the_friend(self):
        w, owner, friend = self.camp()
        game = w.game
        for center in range(getattr(campaign.ID_parties, walled_centers_begin), getattr(campaign.ID_parties, walled_centers_end)):
            if center != w.castle:
                game.parties[center, slot_center_is_besieged_by] = -1
        game.stubs["change_center_prosperity"] = game.stubs["party_wound_all_members"] = lambda *a: None
        game.stubs["center_get_food_store_limit"] = lambda *a: game.values.__setitem__(reg0, 1000)
        game.active_parties.discard(w.party(owner)) # he lost his connection less than an hour ago
        game.run("process_sieges")
        self.assertEqual((w.party(friend), svs_under_siege), (self.owner(w), self.state(w)))
        game.active_parties.discard(w.party(friend))
        game.run("process_sieges")
        self.assertEqual((-1, svs_normal), (self.owner(w), self.state(w)))


class RecheckTests(unittest.TestCase):
    """The server asks the condition of an option again when it is chosen."""

    def test_an_option_that_is_gone_is_refused_and_the_menu_drawn_anew(self):
        w = world(campaign.MenuBridgeTests)
        game, village = w.game, w.villages[0]
        for fac in range(60):
            game.relations[fac, ID_factions.fac_kingdom_1] = game.relations[ID_factions.fac_kingdom_1, fac] = -40
        game.run("coop_server_center_enter", 2, village)
        w.pick(2, "village_hostile_action")
        self.assertIn("village_loot", w.ids(2))
        game.parties[village, slot_village_state] = svs_being_raided
        game.notices[:] = []
        w.pick(2, "village_loot")
        self.assertEqual("village_hostile_action", w.menu(2))
        self.assertNotIn("village_loot", w.ids(2))
        self.assertEqual([2], [row[0] for row in game.notices])


class SharedRaidTests(unittest.TestCase):
    """Both stand in the same hostile village."""

    def both(self, menu):
        w = world(campaign.MenuBridgeTests)
        game, village = w.game, w.villages[0]
        for fac in range(60):
            game.relations[fac, ID_factions.fac_kingdom_1] = game.relations[ID_factions.fac_kingdom_1, fac] = -40
        for player in (1, 2):
            game.run("coop_mnu_open", player, getattr(ID_menus, "menu_" + menu), village, 1)
            self.assertEqual(menu, w.menu(player))
        return w, village

    def raid(self, w, village):
        return (w.game.parties[village, slot_village_state], w.game.parties[village, slot_village_raided_by],
                [w.game.parties[w.party(p), slot_party_coop_mnu_raid] for p in (1, 2)])

    def test_the_second_plunderer_is_refused(self):
        for first, second in ORDERS:
            w, village = self.both("village_loot_no_resist")
            w.pick(first, "village_loot")
            before = self.raid(w, village)
            self.assertEqual((svs_being_raided, w.party(first)), before[:2])
            w.game.notices[:] = []
            w.pick(second, "village_loot")
            self.assertEqual(before, self.raid(w, village))
            self.assertIn(second, [row[0] for row in w.game.notices])
            self.assertEqual("village", w.menu(second))

    def test_nobody_charges_the_villagers_while_the_friend_plunders(self):
        w, village = self.both("village_start_attack")
        w.game.parties[village, slot_village_state] = svs_being_raided
        w.game.parties[village, slot_village_raided_by] = w.party(1)
        w.pick(2, "village_raid_attack")
        self.assertEqual([], w.game.battles)
        self.assertEqual(["village_raid_leave"], w.ids(2))

    def test_an_old_question_does_not_touch_a_raid_that_is_over(self):
        for answer in ("disembark_yes", "disembark_no"):
            for state, raider in ((svs_looted, 1), (svs_being_raided, 2)):
                w, village = self.both("village_loot_continue")
                game = w.game
                game.parties[w.party(1), coop_menu_glob_slot("$g_player_raiding_village")] = village
                game.parties[village, slot_village_state] = svs_being_raided
                game.parties[village, slot_village_raided_by] = w.party(1)
                game.run("coop_mnu_open", 1, ID_menus.menu_village_loot_continue, village, 0)
                game.parties[village, slot_village_state], game.parties[village, slot_village_raided_by] = state, w.party(raider)
                w.pick(1, answer)
                self.assertEqual((state, w.party(raider)), self.raid(w, village)[:2], answer)


class OldQuestionTests(unittest.TestCase):
    """The menu stays open on the screen while the clock or somebody else decides."""

    def fief(self):
        from module_constants import slot_faction_leader, sfs_active
        w = world(campaign.RealmTests)
        g, fac = w.game, w.faction(1)
        g.factions[fac, slot_faction_state], g.factions[fac, slot_faction_leader] = sfs_active, w.a
        g.factions[fac, slot_faction_coop_owner_troop] = w.a
        w.swear(w.b, w.pb, fac)
        w.take(w.pb)
        g.run("coop_note_open", 1, w.pa)
        self.assertEqual("coop_fief_ask", w.menu(1))
        return w

    def test_the_fief_was_given_when_the_time_ran_out(self):
        for answer in ("give", "keep", "later"):
            w = self.fief()
            w.game.hours += 73
            w.game.run("coop_claim_tick")
            self.assertEqual(w.a, w.game.parties[w.castle, slot_town_lord])
            w.game.parties[w.castle, slot_town_lord] = 77 # he has given it to somebody since
            notes = w.notes(w.pb)
            w.pick(1, answer)
            self.assertEqual((77, notes), (w.game.parties[w.castle, slot_town_lord], w.notes(w.pb)), answer)
            self.assertIsNone(w.menu(1))

    def test_a_ransom_is_paid_only_for_a_prisoner_who_is_still_there(self):
        lord = ID_troops.trp_knight_1_1
        for there in (True, False):
            w = world(campaign.RealmTests)
            game, op = w.game, campaign.op
            game.heroes.add(lord)
            base = game.extra_op
            def extra(code, args, get, put):
                if code == op.party_remove_prisoners: game.prisoners[get(args[0])] = []
                elif code == op.party_count_prisoners_of_type: put(args[0], sum(n for t, n in game.prisoners[get(args[1])] if t == get(args[2])))
                else: return base(code, args, get, put)
                return True
            game.extra_op = extra
            game.stubs["calculate_ransom_amount_for_troop"] = lambda *a: game.values.__setitem__(reg0, 500)
            game.stubs["remove_troop_from_prison"] = lambda *a: None
            game.prisoners[w.pa] = [(lord, 1)]
            game.run("coop_mnu_pend_ransom", w.pa, lord, w.pa)
            game.run("coop_mnu_open", 1, ID_menus.menu_enemy_offer_ransom_for_prisoner, 0, 0)
            if not there: game.prisoners[w.pa] = []
            before = game.gold[w.a]
            w.pick(1, "ransom_accept")
            self.assertEqual(there, game.gold[w.a] > before)


if __name__ == "__main__":
    unittest.main()
