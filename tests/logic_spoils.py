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
PRIS, MEN, OWN, HERO = 11, 12, 13, 14 # troops


class SpoilsTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
