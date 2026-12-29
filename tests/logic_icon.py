"""The map icon of a player's party is the rider while his hero has a horse, and the man on foot without one. The compiled steps of
the scripts run in memory, no game is started. Runs in the box of run_all.sh, which puts test_coop_phase_ab.py beside the module."""
import unittest

from header_items import ek_horse
from module_coop_constants import *
import ID_map_icons, ID_parties, ID_troops
import test_coop_phase_ab as campaign
from test_coop_phase_ab import op


class IconTests(unittest.TestCase):
    def setUp(self):
        self.game = game = campaign.WarHost({})
        self.icons, self.sent, self.horses = {}, [], {}
        for name in ("coop_server_party_hash", "coop_server_send_party_sync"): game.stubs[name] = lambda *a: None

        def extra(code, args, get, put):
            if code == op.get_campaign_time: put(args[0], 0) # the rest of the tick
            elif code == op.party_get_icon: put(args[0], self.icons.get(get(args[1]), ID_map_icons.icon_player))
            elif code == op.party_set_icon:
                self.icons[get(args[0])] = get(args[1])
                self.sent.append((get(args[0]), get(args[1]))) # each one is a message to every client
            elif code == op.troop_get_inventory_slot and get(args[2]) == ek_horse: put(args[0], self.horses.get(get(args[1]), -1))
            else: return None
            return True
        game.early_op = extra
        self.parties = [ID_parties.p_coop_player_00 + i for i in range(2)]
        self.troops = [ID_troops.trp_coop_player_00 + i for i in range(2)]
        game.active_parties.update(self.parties)

    def tick(self):
        self.game.values["$g_coop_center_poll_last_ms"] = -100000
        self.game.run("coop_server_center_poll_tick")

    def test_each_party_follows_the_horse_of_its_own_hero_and_is_sent_only_on_a_change(self):
        foot, rider = ID_map_icons.icon_player, ID_map_icons.icon_player_horseman
        self.horses[self.troops[1]] = 5
        self.tick(), self.tick()
        self.assertEqual([(self.parties[1], rider)], self.sent)
        self.horses = {self.troops[0]: 7} # one bought a horse, the other lost his
        self.tick(), self.tick()
        self.assertEqual([(self.parties[0], rider), (self.parties[1], foot)], self.sent[1:])


if __name__ == "__main__":
    unittest.main()
