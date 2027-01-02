"""The loot is the window of the game: the server offers the rows not taken, and what no longer lies there is his, once. The compiled
steps of the scripts run in memory, no game is started. Runs in the box of run_all.sh, which puts test_coop_phase_ab.py beside the module."""
import unittest

import header_common
from header_common import reg0, s0
from header_items import ek_body, ek_food, ek_item_0, itp_type_body_armor, itp_type_goods, itp_type_one_handed_wpn
from module_coop_constants import *
import ID_parties, ID_troops
import test_coop_phase_ab as campaign
from test_coop_phase_ab import op

BID, GENERATION = 42, 7
MERCHANT = ID_troops.trp_temp_troop
ROWS = ((5, 0, 0), (6, 3, 0), (7, 0, 30)) # item, modifier, amount
OWN = (9, 0, 0)


class LootTests(unittest.TestCase):
    def setUp(self):
        self.files = {"@coop_pb_11": {"@bid": BID, "@generation": GENERATION, "@lt_n": len(ROWS)}}
        for row, (item, modifier, amount) in enumerate(ROWS):
            self.files["@coop_pb_11"].update({"@lt_%d_id" % row: item, "@lt_%d_md" % row: modifier, "@lt_%d_am" % row: amount})
        self.server = server = campaign.WarHost(self.files)
        self.party, self.actor = ID_parties.p_coop_player_00, ID_troops.trp_coop_player_00
        server.now, server.item_amount_limits[7] = 100000, 30
        server.players[5] = (11, self.party, self.actor)
        server.player_slots[5, slot_player_coop_state] = coop_state_hello_ok
        server.active_parties.add(self.party)
        for key, value in ((slot_party_coop_owner_uid, 11), (slot_party_coop_player, 6), (slot_party_coop_char_created, 1),
                           (slot_party_coop_post_btl_ready, 1), (slot_party_coop_reward_bid, BID),
                           (slot_party_coop_reward_generation, GENERATION)):
            server.parties[self.party, key] = value
        self.client = client = campaign.WarHost({})
        client.is_server = False
        client.values.update({"$g_coop_inv_known": 1, "$g_coop_pb_open": 1, "$g_coop_reward_bid": BID, "$g_coop_reward_generation": GENERATION})
        for world in (server, client):
            for troop in (self.actor, MERCHANT):
                world.inventories[troop] = [[-1, 0, 0] for _ in range(20)]
        server.inventories[self.actor][ek_food + 1] = list(OWN)
        self.offers = []
        def offer(player, troop):
            if troop == MERCHANT: self.offers.append([tuple(x) for x in server.inventories[troop] if x[0] > 0])
        server.stubs["coop_server_send_inventory"] = offer
        server.stubs["coop_server_send_party_sync"] = lambda player: None
        self.notices = []
        server.stubs["coop_server_notice"] = lambda player: self.notices.append(server.strings[header_common.s61])
        server.stubs["coop_server_log"] = lambda: server.logs.append(server.strings[header_common.s60])
        def checkpoint():
            server.values[reg0] = 1
        server.stubs["coop_server_session_checkpoint"] = checkpoint

    def ask(self, *left, **kw):
        """The message of the client: the window is asked for, or it closed with these left in it."""
        client, server = self.client, self.server
        client.inventories[MERCHANT] = [list(x) for x in left] + [[-1, 0, 0]] * (20 - len(left))
        client.run("coop_client_loot_closed" if "result" in kw else "coop_client_open_loot")
        values = [value for value, _ in client.sent[-1][1]]
        server.message = iter(values[1:]) # the dispatcher has taken the first
        server.now += coop_market_save_interval_ms
        server.run("coop_server_recv_post_battle_loot", 5)

    def bag(self):
        return sorted(tuple(x) for x in self.server.inventories[self.actor] if x[0] > 0)

    def open(self):
        client = self.client
        client.values.update({"$g_coop_loot_bid": BID, "$g_coop_loot_generation": GENERATION})
        self.ask()

    def test_the_server_offers_every_row_once(self):
        self.open()
        self.assertEqual([list(ROWS)], self.offers)
        self.assertEqual([OWN], self.bag()) # looking takes nothing

    def test_what_is_gone_from_the_merchant_is_taken_and_cannot_be_taken_again(self):
        self.open()
        self.ask(ROWS[1], result=1)
        self.assertEqual(sorted((OWN, ROWS[0], ROWS[2])), self.bag())
        self.assertIn("rows_offered=", self.server.logs[-1])
        self.ask(result=1) # says now that he took all: only the row that is left
        self.assertEqual(sorted((OWN,) + ROWS), self.bag())
        self.ask(result=1)
        self.assertEqual(sorted((OWN,) + ROWS), self.bag())
        self.open()
        self.assertEqual(1, len(self.offers)) # nothing to offer any more

    def test_what_is_not_of_the_reward_gives_nothing(self):
        self.open()
        self.ask((555, 0, 0), ROWS[0], ROWS[1], ROWS[2], result=1) # his own thing thrown in, or an invented one
        self.assertEqual([OWN], self.bag())
        self.assertIn("/taken=", self.server.logs[-1])

    def test_an_old_window_takes_nothing_of_a_newer_battle(self):
        self.client.values.update({"$g_coop_loot_bid": BID - 1, "$g_coop_loot_generation": GENERATION})
        self.ask(result=1)
        self.assertEqual([OWN], self.bag())

    def test_no_answer_and_the_spoils_wait(self):
        self.open()
        self.open() # he fell off and asks again
        self.assertEqual([list(ROWS), list(ROWS)], self.offers)
        self.assertEqual([OWN], self.bag())

    def test_a_full_bag_leaves_the_row_for_later(self):
        bag = self.server.inventories[self.actor]
        for slot in range(ek_food + 1, len(bag) - 1): bag[slot] = list(OWN)
        self.open()
        self.ask(result=1)
        self.assertEqual(1, sum(x[0] != OWN[0] for x in self.bag()))
        self.open()
        self.assertEqual([list(ROWS[1:])], self.offers[1:])

    def fill_bag(self):
        bag = self.server.inventories[self.actor]
        for slot in range(ek_food + 1, len(bag)): bag[slot] = list(OWN)
        return bag

    def tell(self, script, *values):
        self.server.message = iter(values)
        self.server.run(script, 5)

    def discard(self, *things):
        self.tell("coop_server_discard", 0, len(things), *[x for thing in things for x in thing])

    def arrange(self, *rows):
        self.tell("coop_server_trade", 0, 0, 0, len(rows), *[x for row in rows for x in row])

    def test_the_menu_after_the_battle_is_open_and_he_makes_room_takes_and_wears(self):
        server = self.server
        server.parties[self.party, slot_party_coop_in_post_btl] = 1
        server.item_types.update({ROWS[0][0]: itp_type_one_handed_wpn, OWN[0]: itp_type_goods})
        bag = self.fill_bag()
        bag[ek_item_0] = [4, 0, 0] # no free place for the sword but the one he makes
        for slot in range(ek_item_0 + 1, ek_item_0 + 4): bag[slot] = [4, 0, 0]
        self.open()
        self.discard(OWN)
        self.ask(ROWS[1], ROWS[2], result=1)
        self.assertIn(ROWS[0], self.bag())
        at = bag.index(list(ROWS[0]))
        server.item_types[4] = itp_type_one_handed_wpn
        self.arrange((ek_item_0, ROWS[0][0], 0, 0), (at, 4, 0, 0))
        self.assertEqual([list(ROWS[0]), [4, 0, 0]], [bag[ek_item_0], bag[at]])
        self.assertEqual([], self.notices)

    def test_in_battle_and_in_captivity_nothing_is_arranged_or_thrown_away(self):
        server = self.server
        server.parties[self.party, slot_party_coop_in_post_btl] = 1
        for slot in (slot_party_coop_battle, slot_party_coop_captive, slot_party_coop_raid_center):
            server.parties[self.party, slot] = 1
            before = [list(x) for x in server.inventories[self.actor]]
            self.discard(OWN)
            self.arrange((ek_food + 3,) + OWN)
            self.assertEqual(before, server.inventories[self.actor])
            server.parties[self.party, slot] = 0
        self.arrange((ek_food + 3,) + OWN)
        self.assertEqual(list(OWN), server.inventories[self.actor][ek_food + 3])

    def test_a_full_bag_and_the_thing_goes_where_it_can_be_worn(self):
        self.server.item_types.update({ROWS[0][0]: itp_type_body_armor, ROWS[1][0]: itp_type_body_armor, ROWS[2][0]: 0})
        bag = self.fill_bag()
        self.open()
        self.ask(ROWS[2], result=1)
        self.assertEqual(list(ROWS[0]), bag[ek_body])
        self.assertNotIn(ROWS[1], self.bag()) # one armour is worn, there is no place for the other
        self.assertTrue([x for x in self.notices if "no room" in x], self.notices)
        self.assertIn("/left=", self.server.logs[-1])
        self.assertEqual((1, 1, 1), tuple(self.server.values[k] for k in (header_common.reg3, header_common.reg6, header_common.reg7)))
        self.assertEqual(coop_market_loot_left, self.left_message())
        self.open()
        self.assertEqual([list(ROWS[1:])], self.offers[1:])

    def left_message(self):
        """The server says that something he took still lies there: the last value of the message."""
        sent = [packet for _, event, packet in self.server.sent if event == coop_ev_s2c_market_result]
        return coop_market_loot_left if sent and sent[-1][-1][0] == coop_market_loot_left else None

    def test_all_that_fits_and_no_word_of_it(self):
        self.open()
        self.ask(result=1)
        self.assertIsNone(self.left_message())
        self.assertEqual([], self.notices)

    # ---- the pile of a Native menu: a plundered village, an elder's stock
    def pile(self, source=MERCHANT):
        server = self.server
        server.inventories.setdefault(source, [[-1, 0, 0] for _ in range(20)])
        for at, row in enumerate(ROWS): server.inventories[source][ek_food + 1 + at] = list(row)
        server.run("coop_server_pile_store", self.party, source)
        self.assertEqual([], [x for x in server.inventories[source] if x[0] > 0])
        self.client.values.update({"$g_coop_loot_menu": 1, "$g_coop_loot_serial": server.parties[self.party, slot_party_coop_pile_serial]})

    def test_a_menu_pile_is_taken_in_part_once(self):
        self.pile()
        self.ask()
        self.assertEqual([list(ROWS)], self.offers)
        self.ask(ROWS[1], result=1)
        self.assertEqual(sorted((OWN, ROWS[0], ROWS[2])), self.bag())
        self.ask(result=1) # the same window again, now saying he took all
        self.ask()
        self.assertEqual(sorted((OWN, ROWS[0], ROWS[2])), self.bag())
        self.assertEqual(1, len(self.offers)) # what he left is gone

    def test_a_menu_pile_waits_for_room(self):
        bag = self.server.inventories[self.actor]
        for slot in range(ek_food + 1, len(bag) - 1): bag[slot] = list(OWN)
        self.pile()
        self.ask()
        self.ask(result=1)
        self.assertEqual(1, sum(x[0] != OWN[0] for x in self.bag()))
        self.assertTrue([x for x in self.notices if "no room" in x], self.notices)
        for slot in range(ek_food + 1, len(bag)): bag[slot] = [-1, 0, 0]
        self.ask()
        self.assertEqual([list(ROWS[1:])], self.offers[1:])
        self.ask(result=1)
        self.ask(result=1)
        self.assertEqual(sorted(ROWS[1:]), self.bag())

    def test_the_elder_keeps_what_was_left_and_an_old_window_takes_nothing(self):
        elder = ID_troops.trp_temp_troop + 1
        self.pile(elder)
        self.client.values["$g_coop_loot_serial"] += 1
        self.ask(result=1)
        self.assertEqual([OWN], self.bag())
        self.client.values["$g_coop_loot_serial"] -= 1
        self.ask()
        self.ask(ROWS[0], ROWS[1], result=1)
        self.assertEqual(sorted((OWN, ROWS[2])), self.bag())
        self.assertEqual(sorted(ROWS[:2]), sorted(tuple(x) for x in self.server.inventories[elder] if x[0] > 0))

    def test_the_window_of_a_menu_is_asked_for_by_the_server(self):
        opened = []
        self.client.stubs["coop_client_open_loot"] = lambda: opened.append(1)
        self.client.message = iter((3, coop_market_loot_menu))
        self.client.run("coop_client_market_result")
        self.assertEqual(([1], 1, 3), (opened, self.client.values["$g_coop_loot_menu"], self.client.values["$g_coop_loot_serial"]))

    def test_the_menu_offers_the_loot_again_when_some_is_left(self):
        client, jumps = self.client, []
        def extra(code, args, get, put):
            if code != op.jump_to_menu: return None
            jumps.append(get(args[0]))
            return True
        client.early_op = extra
        for open_menu in (0, 1):
            client.values.update({"$g_coop_pb_open": open_menu, "$g_coop_pb_has_loot": 0})
            client.message = iter((0, coop_market_loot_left))
            client.run("coop_client_market_result")
            self.assertEqual((open_menu, open_menu), (client.values["$g_coop_pb_has_loot"], len(jumps)))

    def test_the_window_closes_and_room_is_made_before_the_taking(self):
        client = self.client
        order, opened = [], []
        def extra(code, args, get, put):
            if code == op.change_screen_loot: opened.append(get(args[0]))
            else: return None
            return True
        client.early_op, client.local_player = extra, 0
        client.run("coop_client_open_loot")
        client.run("coop_client_loot_stock", self.actor) # his own bag: nothing opens
        client.run("coop_client_loot_stock", MERCHANT)
        client.run("coop_client_loot_stock", MERCHANT)
        self.assertEqual([MERCHANT], opened)
        client.players[0] = (11, self.party, self.actor)
        client.values.update({"$g_coop_loot_state": 3, "$nr_window": 7, "$nr_owner": self.actor})
        for name in ("coop_client_send_discards", "coop_client_loot_closed", "coop_client_send_trade"):
            client.stubs[name] = lambda *a, n=name: order.append(n)
        client.stubs["coop_client_inv_sig"] = lambda troop: client.values.update({reg0: 1})
        client.run("coop_client_send_post_battle_loot")
        self.assertEqual(["coop_client_send_discards", "coop_client_loot_closed", "coop_client_send_trade"], order)

    def back_on_the_map(self):
        """The client as the welcome after a battle leaves it, then the menu of the victory. Returns the windows opened."""
        client, opened = self.client, []
        def extra(code, args, get, put):
            if code != op.change_screen_loot: return None
            opened.append(get(args[0]))
            return True
        client.early_op, client.local_player = extra, 0
        client.players[0] = (11, self.party, self.actor)
        client.stubs["coop_client_send_discards"] = client.stubs["coop_client_send_trade"] = lambda *a: None
        client.stubs["coop_client_inv_sig"] = lambda troop: client.values.update({reg0: 1})
        client.values.update({"$g_coop_inv_known": 0, "$nr_window": 0, "$nr_merchant": 0, "$g_coop_pb_open": 1})
        return opened

    def things_arrive(self, troop):
        client = self.client
        client.message = iter((troop, 0, 0))
        client.run("coop_client_recv_inventory")
        client.run("coop_client_loot_stock", client.values["$g_coop_recv_troop"])

    def test_claim_before_the_own_things_are_known_asks_for_them_and_opens(self):
        client, opened = self.client, self.back_on_the_map()
        asked = []
        client.stubs["coop_client_trade_why"] = lambda shop: asked.append(shop)
        client.run("coop_client_battle_claim", 1)
        self.assertEqual(1, len(asked))
        self.things_arrive(self.actor)
        self.assertEqual(coop_loot_open, client.sent[-1][1][1][0])
        self.things_arrive(MERCHANT)
        self.assertEqual([MERCHANT], opened)
        sent = len(client.sent)
        self.things_arrive(self.actor) # later things of his open nothing
        self.assertEqual(sent, len(client.sent))

    def test_the_second_battle_opens_with_what_the_first_left(self):
        client, opened = self.client, self.back_on_the_map()
        for battle in (1, 2):
            client.values.update({"$g_coop_inv_known": 0, "$nr_window": 0}) # the welcome on the way back
            client.early_op = lambda code, args, get, put: (opened.append(get(args[0])), True)[1] if code == op.change_screen_loot else None
            self.things_arrive(self.actor)
            client.run("coop_client_battle_claim", 1)
            self.things_arrive(MERCHANT)
            self.assertEqual([MERCHANT] * battle, opened)
        # an inventory window left standing in the client does not silence the button
        client.values.update({"$nr_window": 7, "$nr_owner": self.actor, "$g_coop_loot_state": 3})
        sent = len(client.sent)
        client.run("coop_client_battle_claim", 1)
        self.assertEqual(coop_loot_open, client.sent[-1][1][1][0])
        self.assertEqual(sent + 3, len(client.sent)) # what was left and the close are reported, then the window is asked again

    def test_a_refused_claim_is_written_down(self):
        for slot, value in ((slot_party_coop_battle, 1), (slot_party_coop_post_btl_ready, 0), (slot_party_coop_reward_bid, BID + 1)):
            self.setUp()
            self.server.parties[self.party, slot] = value
            self.open()
            self.assertEqual([], self.offers)
            self.assertIn("LOOT-REFUSED", self.server.logs[-1] if self.server.logs else "")


if __name__ == "__main__":
    unittest.main()
