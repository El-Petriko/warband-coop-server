"""The village as in Native: the fugitive, the horse of a visitor, the gold counter, and the two measuring logs.
The compiled steps run in memory, no game is started. See logic_pause.py for the box."""
import io
import os
import unittest

from module_coop_constants import *
from module_constants import *
import header_common
import test_coop_phase_ab as campaign
from test_coop_phase_ab import (ArenaWorld, MenuBridgeTests, V44Tests, ID_items, ID_parties, ID_quests, ID_scripts, ID_troops, op)

VILLAGE = ID_parties.p_village_1
reg0 = header_common.reg0


class FugitiveTests(unittest.TestCase):
    def enter(self, night):
        g = V44Tests("test_the_quick_wedding_of_a_test_world").world()
        g.parties[ID_parties.p_coop_player_00 + 1, slot_party_coop_char_created] = 1
        g.player_slots[1, slot_player_coop_state] = coop_state_hello_ok
        g.distances[ID_parties.p_coop_player_00 + 1, VILLAGE] = 1
        for name in ("cf_coop_player_can_manage", "cf_coop_player_owns_party"):
            g.stubs[name] = lambda player, *a: g.values.__setitem__(reg0, ID_troops.trp_coop_player_00 + player)
        for name in ("coop_server_fix_stale_battle", "coop_server_dict_add_look", "coop_tn_dict", "nr_battle_marker", "coop_go_sent", "coop_server_log", "coop_link_log"):
            g.stubs[name] = lambda *a: None
        g.stubs["coop_night_trap"] = g.stubs["coop_feast_door"] = lambda *a: g.values.__setitem__(reg0, 0)
        g.stubs["cf_coop_server_session_ready"] = g.stubs["cf_coop_fugitive_here"] = lambda *a: True
        g.lua_results["coop_ipc_campaign_find_free"] = 3
        g.values["$g_coop_next_battle_id"] = 40
        base = g.extra_op
        g.extra_op = lambda code, args, get, put: night if code == op.is_currently_night else base(code, args, get, put)
        published = []
        def publish(slot, bid, d, ms):
            published.append(dict(g.dictionaries[d])); g.values[reg0] = 1
        g.stubs["coop_server_publish_session"] = publish
        g.run("coop_server_enter_scene_do", 1, VILLAGE, coop_scene_village)
        d, = published
        return [d["@npc_%d_ep" % k] for k in range(d["@npc_n"]) if d["@npc_%d_t" % k] == ID_troops.trp_fugitive]

    def test_the_fugitive_stands_where_native_puts_him_and_only_by_day(self):
        self.assertEqual([45], self.enter(False))
        self.assertEqual([], self.enter(True))


if __name__ == "__main__":
    unittest.main()
