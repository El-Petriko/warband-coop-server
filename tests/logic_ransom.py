"""The prisoners sold in the ransom screen of a scene: the campaign server takes them once."""
import unittest

from module_coop_constants import *
from test_coop_phase_ab import ID_troops, WarHost


class Ransom(unittest.TestCase):
    def test_three_sold_once(self):
        g = WarHost({})
        party, pt, man = 100, ID_troops.trp_coop_player_00, ID_troops.trp_swadian_footman
        g.prisoners[party] = [(man, 5)]
        g.troops[pt, slot_troop_coop_dlg_troop] = ID_troops.trp_ramun_the_slave_trader # 50 a head
        g.gold[pt] = 10
        for _ in range(2): # the same message again
            g.run("coop_talk_ransom_sold", party, pt, man, 2)
            self.assertEqual(sum(n for t, n in g.prisoners[party] if t == man), 2)
            self.assertEqual(g.gold[pt], 160)


unittest.main()
