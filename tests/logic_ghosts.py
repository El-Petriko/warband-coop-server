"""The client makes a new game at every connection: what it spawns by itself there has to go before the server's parties come."""
import unittest

from test_coop_phase_ab import ID_parties, SCRIPTS, WarHost, op


class GhostTests(unittest.TestCase):
    def left(self, server):
        host = WarHost({})
        static = ID_parties.p_coop_player_15
        host.active_parties = set([ID_parties.p_town_1, static, static + 1, static + 300])
        def early(code, args, get, put):
            if code == op.multiplayer_is_server: return server
            if code == op.game_in_multiplayer_mode: return False
        host.early_op = early
        host.run("coop_client_drop_own_parties")
        return host.active_parties - set([ID_parties.p_town_1, static])

    def test_the_client_drops_what_it_spawned_and_the_server_keeps_it(self):
        self.assertEqual(set(), self.left(False))
        self.assertEqual(2, len(self.left(True)))
        self.assertIn("coop_client_drop_own_parties", repr(SCRIPTS["game_start"]))


if __name__ == "__main__":
    unittest.main()
