"""The men of the reward: the server offers those not taken, takes back what still lies in the window and gives the difference. Men on top
of the offer are his own, left there. The compiled steps run in memory, no game is started. Runs in the box of run_all.sh."""
import itertools
import unittest

import header_common
from module_coop_constants import *
import ID_parties, ID_skills, ID_troops
import test_coop_phase_ab as campaign
from test_coop_phase_ab import op

BID, GENERATION = 42, 7
PRIS, MEN, OWN, HERO = ID_troops.trp_looter, ID_troops.trp_swadian_militia, ID_troops.trp_swadian_recruit, ID_troops.trp_knight_1_1
TEMP = ID_parties.p_temp_party


class World(unittest.TestCase):
    def setUp(self):
        files = {"@coop_pb_11": {"@bid": BID, "@generation": GENERATION,
                                 "@pr_n": 2, "@pr_0_t": PRIS, "@pr_0_c": 4, "@pr_1_t": HERO, "@pr_1_c": 1,
                                 "@rs_n": 2, "@rs_0_t": MEN, "@rs_0_c": 3, "@rs_1_t": HERO, "@rs_1_c": 1}}
        self.server = server = campaign.WarHost(files)
        self.party, self.actor = ID_parties.p_coop_player_00, ID_troops.trp_coop_player_00
        server.now = 100000
        server.players[5] = (11, self.party, self.actor)
        server.player_slots[5, slot_player_coop_state] = coop_state_hello_ok
        server.active_parties.add(self.party)
        for key, value in ((slot_party_coop_owner_uid, 11), (slot_party_coop_player, 6), (slot_party_coop_char_created, 1),
                           (slot_party_coop_post_btl_ready, 1), (slot_party_coop_reward_bid, BID),
                           (slot_party_coop_reward_generation, GENERATION)):
            server.parties[self.party, key] = value
        server.heroes.add(HERO)
        server.members[self.party] = [(OWN, 5)]
        server.prisoners[self.party] = []
        def add_prisoners(code, args, get, put):
            if code != op.party_add_prisoners: return None
            server.prisoners[get(args[0])].append((get(args[1]), get(args[2])))
            return True
        server.early_op = add_prisoners
        self.men_limit, self.pris_limit = 30, 10
        server.stubs["coop_native_party_limit"] = lambda troop: server.values.update({header_common.reg0: self.men_limit})
        server.stubs["coop_server_send_party_sync"] = lambda player: None
        self.notices = []
        server.stubs["coop_server_notice"] = lambda player: self.notices.append(server.strings[header_common.s61])
        server.stubs["coop_server_log"] = lambda: server.logs.append(server.strings[header_common.s60])
        server.stubs["coop_server_session_checkpoint"] = lambda: server.values.update({header_common.reg0: 1})

    def send(self, *values):
        server = self.server
        server.skills = {(self.actor, ID_skills.skl_prisoner_management): self.pris_limit // 5}
        server.message = itertools.chain(values, itertools.repeat(0)) # past the end the engine reads zeros
        server.now += coop_market_save_interval_ms
        server.run("coop_server_recv_post_battle_pris", 5)

    def ask(self, bid=BID):
        self.send(coop_spoils_open, bid, GENERATION)

    def result_values(self, pris=(), men=(), bid=BID):
        rows = lambda group: [len(group)] + [x for row in group for x in row]
        return [coop_spoils_result, bid, GENERATION] + rows(pris) + rows(men) + [coop_spoils_end]

    def close(self, pris=(), men=(), **kw):
        self.send(*self.result_values(pris, men, **kw))

    def have(self):
        total = lambda rows: {t: sum(n for u, n in rows if u == t) for t, _ in rows if sum(n for u, n in rows if u == t)}
        return total(self.server.prisoners[self.party]), total(self.server.members[self.party])

    def offered(self):
        """The rows of the last answer: ((prisoners), (rescued))."""
        values = [v for v, _ in [p for _, e, p in self.server.sent if e == coop_ev_s2c_spoils][-1]][1:]
        self.assertEqual([BID, GENERATION], values[:2])
        groups, at = [], 2
        for _ in range(2):
            n = values[at]
            groups.append([tuple(values[at + 1 + 2 * i:at + 3 + 2 * i]) for i in range(n)])
            at += 1 + 2 * n
        return tuple(groups)


class SpoilsTests(World):
    def test_take_all(self):
        self.ask()
        self.assertEqual(([(PRIS, 4)], [(MEN, 3)]), self.offered()) # no heroes
        self.assertEqual(({}, {OWN: 5}), self.have())
        self.close()
        self.assertEqual(({PRIS: 4}, {OWN: 5, MEN: 3}), self.have())
        self.assertIn("offered=7/left=0/given=7/refused=0/removed=0", self.server.logs[-1])
        self.ask()
        self.assertEqual(([], []), self.offered())

    def test_take_part_and_the_rest_waits(self):
        self.ask()
        self.close(pris=[(PRIS, 3)], men=[(MEN, 1)])
        self.assertEqual(({PRIS: 1}, {OWN: 5, MEN: 2}), self.have())
        self.ask()
        self.assertEqual(([(PRIS, 3)], [(MEN, 1)]), self.offered())

    def test_take_nothing(self):
        self.ask()
        self.close(pris=[(PRIS, 4)], men=[(MEN, 3)])
        self.assertEqual(({}, {OWN: 5}), self.have())

    def test_over_the_limit(self):
        self.men_limit, self.pris_limit = 6, 0
        self.ask()
        self.close()
        self.assertEqual(({}, {OWN: 5, MEN: 1}), self.have())
        self.assertIn("given=1/refused=6", self.server.logs[-1])
        self.assertIn("no room", self.notices[-1])

    def test_own_men_left_make_room_first(self):
        self.men_limit = 5
        self.server.prisoners[self.party] = [(PRIS, 8)]
        self.ask()
        self.close(pris=[(PRIS, 4)], men=[(OWN, 3)])
        self.assertEqual(({PRIS: 8}, {OWN: 2, MEN: 3}), self.have())

    def test_men_he_does_not_have(self):
        self.ask()
        self.close(pris=[(PRIS, 9), (OWN, 2)], men=[(MEN, 3), (OWN, 100), (999, 5)])
        self.assertEqual(({}, {}), self.have()) # his five, no more; nothing given
        self.assertIn("removed=5", self.server.logs[-1])

    def test_heroes_are_left_alone(self):
        self.server.members[self.party].append((HERO, 1))
        self.ask()
        self.close(pris=[(PRIS, 4), (HERO, 1)], men=[(MEN, 3), (HERO, 2)])
        self.assertEqual(({}, {OWN: 5, HERO: 1}), self.have())

    def test_an_answer_during_a_save_is_told_and_can_be_given_again(self):
        self.ask()
        self.server.parties[self.party, slot_party_coop_market_applied] = 1 # the save of the last change is not confirmed yet
        synced = []
        self.server.stubs["coop_server_send_party_sync"] = synced.append
        self.server.stubs["coop_market_confirm"] = lambda party: None
        self.close()
        self.assertEqual({}, self.have()[0]) # nothing was given
        self.assertEqual(1, len(self.notices)) # not in silence: "The campaign is saving. Try again in a moment."
        self.assertEqual([5], synced) # his party as the server has it
        self.server.parties[self.party, slot_party_coop_market_confirmed] = 1
        self.ask()
        self.close()
        self.assertTrue(self.have()[0])

    def test_a_repeated_answer_counts_once(self):
        self.ask()
        self.close(pris=[(PRIS, 2)], men=[(MEN, 3), (OWN, 2)])
        once = self.have()
        self.assertEqual(({PRIS: 2}, {OWN: 3}), once)
        self.close(pris=[(PRIS, 2)], men=[(MEN, 3), (OWN, 2)])
        self.close()
        self.assertEqual(once, self.have())

    def test_no_window_another_battle_or_cut_short(self):
        self.close() # never asked
        self.assertEqual(({}, {OWN: 5}), self.have())
        self.ask()
        self.close(bid=BID - 1)
        self.ask(bid=BID - 1)
        whole = self.result_values(men=[(OWN, 2)])
        for length in range(3, len(whole)):
            self.send(*whole[:length])
        self.assertEqual(({}, {OWN: 5}), self.have())
        self.send(*whole)
        self.assertEqual(({PRIS: 4}, {OWN: 3, MEN: 3}), self.have())


class WindowTests(World):
    """The client: what it asks, what the window shows and what it says when it closes. The window is played by hand."""
    def setUp(self):
        World.setUp(self)
        server = self.server
        self.client = client = campaign.WarHost({})
        client.is_server, client.local_player, client.players[5] = False, 5, server.players[5]
        client.active_parties.add(self.party)
        client.heroes.add(HERO)
        client.members[self.party], client.prisoners[self.party] = [(self.actor, 1), (OWN, 5)], []
        client.values.update({"$g_coop_pb_open": 1, "$g_coop_reward_bid": BID, "$g_coop_reward_generation": GENERATION,
                              "$g_coop_my_party": self.party, "$g_coop_inv_known": 1})
        server.members[self.party] = [(self.actor, 1), (OWN, 5)]
        self.windows, self.log = [], []
        for name in ("coop_client_mirror_to_native", "coop_client_party_request", "coop_client_send_order"):
            client.stubs[name] = lambda *args: None
        client.stubs["coop_metric_write"] = lambda: self.log.append(client.strings[header_common.s59])
        client.stubs["game_get_upgrade_xp"] = lambda troop: client.values.__setitem__(header_common.reg0, 100)
        base = client.extra_op
        def extra(code, args, get, put):
            if code == op.change_screen_exchange_members: self.windows.append(get(args[1]))
            elif code == op.party_clear: client.members[get(args[0])], client.prisoners[get(args[0])] = [], []
            elif code == op.party_add_prisoners: client.prisoners[get(args[0])].append((get(args[1]), get(args[2])))
            elif code not in (op.party_set_flags, op.party_set_name, op.display_message, op.jump_to_menu,
                              op.party_stack_set_num_upgradeable): return base(code, args, get, put)
            return True
        client.early_op = extra

    def deliver(self):
        """Everything the client has said goes to the server, and its answers come back."""
        client, server = self.client, self.server
        server.skills = {(self.actor, ID_skills.skl_prisoner_management): 2}
        while client.sent:
            event, packet = client.sent.pop(0)
            values = [v for v, _ in packet][1:]
            server.now += coop_market_save_interval_ms
            server.message = iter(values)
            told = len(server.sent)
            if event == coop_ev_c2s_post_battle_pris: server.run("coop_server_recv_post_battle_pris", 5)
            else:
                server.message = iter([v for v, _ in packet]) # this one reads the pad itself
                server.run("coop_server_on_message", 5, event)
            for _, answer, reply in server.sent[told:]:
                if answer != coop_ev_s2c_spoils: continue
                client.message = iter([v for v, _ in reply][1:])
                client.run("coop_client_recv_spoils")

    def choose(self):
        self.client.run("coop_client_spoils_drop")
        self.client.run("coop_client_spoils_ask", 1)
        self.deliver()

    def shut(self, pris=(), men=(), own=None, reported=True):
        """The player leaves these on the left, and the menu is entered again."""
        client = self.client
        client.prisoners[TEMP], client.members[TEMP] = list(pris), list(men)
        if own is not None: client.members[self.party] = [(self.actor, 1)] + own
        if reported: client.values["$g_coop_gar_wait"] = 2 # wse_window_opened
        client.run("coop_client_send_post_battle_pris")

    def results(self):
        return [p for e, p in self.client.sent if e == coop_ev_c2s_post_battle_pris and p[1][0] == coop_spoils_result]

    def test_without_his_things_the_window_comes_when_they_arrive(self):
        client, asked = self.client, []
        client.stubs["coop_client_trade_why"] = asked.append
        client.values["$g_coop_inv_known"] = 0
        self.choose()
        self.assertEqual([0], asked)
        self.assertNotEqual(1, client.values["$g_coop_gar_wait"])
        client.values["$g_coop_inv_known"] = 1
        client.run("coop_client_loot_stock", self.actor)
        self.deliver()
        self.assertEqual(1, client.values["$g_coop_gar_wait"]) # the window is open
        client.run("coop_client_loot_stock", self.actor)
        self.assertFalse(client.sent) # asked for once

    def test_the_rest_of_the_window_is_what_is_sent(self):
        self.choose()
        self.assertEqual(([(PRIS, 4)], [(MEN, 3)]), (self.client.prisoners[TEMP], self.client.members[TEMP]))
        self.assertEqual([1], self.windows)
        self.shut(pris=[(PRIS, 3)], men=[(MEN, 1)], own=[(OWN, 5), (MEN, 2)])
        self.assertEqual([0, coop_spoils_result, BID, GENERATION, 1, PRIS, 3, 1, MEN, 1, coop_spoils_end], [v for v, _ in self.results()[0]])
        self.assertEqual(([], []), (self.client.prisoners[TEMP], self.client.members[TEMP]))
        self.deliver()
        self.assertEqual(({PRIS: 1}, {self.actor: 1, OWN: 5, MEN: 2}), self.have())
        self.assertEqual(1, self.client.values["$g_coop_pb_has_pris"])
        self.assertIn("closed left_prisoners=3 left_rescued=1", self.log[-1])
        self.client.run("coop_client_send_post_battle_pris") # the menu again: told once
        self.assertEqual([], self.client.sent)
        self.choose() # only the rest
        self.assertEqual(([(PRIS, 3)], [(MEN, 1)]), (self.client.prisoners[TEMP], self.client.members[TEMP]))
        self.shut(own=[(OWN, 5), (MEN, 3)])
        self.deliver()
        self.assertEqual(0, self.client.values["$g_coop_pb_has_pris"]) # the option is gone
        self.choose()
        self.assertEqual(2, len(self.windows)) # nothing left, no window

    def test_a_window_that_never_opened_sends_nothing(self):
        self.choose()
        self.client.run("coop_client_send_post_battle_pris")
        self.assertEqual([], self.client.sent)
        self.client.run("coop_client_spoils_drop")
        self.assertEqual(0, self.client.values["$g_coop_gar_wait"])
        self.client.run("coop_client_send_post_battle_pris")
        self.assertEqual([], self.client.sent)

    def test_a_working_party_that_was_emptied_takes_nothing(self):
        self.choose()
        self.shut()
        self.assertEqual([], self.client.sent)
        self.assertIn("nothing sent", self.log[-1])

    def promoting(self, left, own):
        for world in (self.server, self.client):
            world.troop_upgrades[OWN, 0] = MEN
            world.stack_upgradeable[self.party, 1] = 5
        self.server.gold[self.actor] = 5000
        self.server.stubs["game_get_upgrade_xp"] = lambda troop: self.server.values.__setitem__(header_common.reg0, 100)
        self.choose()
        self.shut(men=left, own=own)
        self.assertEqual([coop_ev_c2s_party_upgrade, coop_ev_c2s_post_battle_pris], [e for e, _ in self.client.sent][:2])
        self.deliver()
        self.assertLess(self.server.gold[self.actor], 5000)
        return self.have()[1]

    def test_promoted_and_taken_in_the_same_window(self):
        self.assertEqual({self.actor: 1, OWN: 3, MEN: 5}, self.promoting([], [(OWN, 3), (MEN, 5)]))

    def test_promoted_and_left_on_the_field(self):
        self.assertEqual({self.actor: 1, OWN: 3}, self.promoting([(MEN, 5)], [(OWN, 3)]))


if __name__ == "__main__":
    unittest.main()
