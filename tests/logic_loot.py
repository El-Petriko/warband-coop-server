"""The loot is the window of the game: the server offers the rows not taken, and what no longer lies there is his, once. The compiled
steps of the scripts run in memory, no game is started. Runs in the box of run_all.sh, which puts test_coop_phase_ab.py beside the module."""
import unittest

import header_common
from header_common import reg0, s0
from header_items import ek_food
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
        client.values.update({"$g_coop_inv_known": 1, "$g_coop_reward_bid": BID, "$g_coop_reward_generation": GENERATION})
        for world in (server, client):
            for troop in (self.actor, MERCHANT):
                world.inventories[troop] = [[-1, 0, 0] for _ in range(20)]
        server.inventories[self.actor][ek_food + 1] = list(OWN)
        self.offers = []
        def offer(player, troop):
            if troop == MERCHANT: self.offers.append([tuple(x) for x in server.inventories[troop] if x[0] > 0])
        server.stubs["coop_server_send_inventory"] = offer
        server.stubs["coop_server_send_party_sync"] = lambda player: None
        server.stubs["coop_server_notice"] = lambda player: None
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


if __name__ == "__main__":
    unittest.main()
