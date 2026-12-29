"""A player who chose a battle gets the loading screen at once, not on the next round of the server, or the campaign map is seen
in between. The compiled steps run in memory, no game is started. Runs in the box of run_all.sh, which puts test_coop_phase_ab.py
beside the module."""
import unittest

import header_triggers
import module_coop_presentations as pres
from module_coop_constants import *
from module_coop_v38 import coop_menu_msg_loading
import ID_factions
import test_coop_phase_ab as campaign
from test_coop_phase_ab import SCRIPTS, op


class Entry(campaign.BattleReturnTests):
    def test_the_screen_is_asked_for_in_the_step_that_starts_to_wait(self):
        world, outlaws = self.world, 901
        self.online(2, self.mine, 11)
        world.parties[self.mine, slot_party_coop_battle] = 0
        world.active_parties.add(outlaws)
        world.members[outlaws] = [(self.foe, 9)]
        world.parties[outlaws, "faction"] = ID_factions.fac_deserters
        world.stubs["coop_server_battle_pack_party"] = lambda *a: None
        world.stubs["coop_server_publish_session"] = lambda *a: world.values.__setitem__(campaign.reg0, 1)
        world.lua_results["coop_ipc_campaign_find_free"] = 2
        del world.sent[:]
        world.run("coop_server_battle_start", 2, outlaws)
        self.assertEqual(3, world.player_slots[2, slot_player_coop_wait_slot])
        screens = [(who, p) for who, event, p in world.sent if event == coop_ev_s2c_native_menu]
        self.assertEqual(1, len(screens))
        self.assertEqual(2, screens[0][0])
        self.assertIn(coop_menu_msg_loading, [v[0] if isinstance(v, tuple) else v for v in screens[0][1]])

    def test_the_join_button_covers_the_map_until_the_answer(self):
        entry = [p for p in pres.coop_presentations if p[0] == "coop_battle_join"][0]
        SCRIPTS["test_join_click"] = [t[1] for t in entry[3] if t[0] == header_triggers.ti_on_presentation_event_state_change][0]
        self.addCleanup(SCRIPTS.pop, "test_join_click")
        client, shown = campaign.WarHost({}), []
        client.is_server = False
        client.stubs["coop_client_party_late"] = lambda *a: None
        client.stubs["coop_client_loading_show"] = lambda *a: shown.append(a)
        def engine(code, args, get, put):
            if code == op.store_trigger_param_1: put(args[0], 0) # the object clicked
            elif code != op.presentation_set_duration: return None
            return True
        client.early_op = engine
        client.values.update({"$g_coop_join_btl_id": 77, "$g_coop_bj_ov_att": 0, "$g_coop_bj_ov_def": 1, "$g_coop_bj_ov_skip": 2})
        client.run("test_join_click") # 0 = "attack"
        self.assertEqual([(77, 0)], shown)


for name in dir(Entry): # the tests of the class whose battle we borrow run in their own place
    if name.startswith("test") and name in dir(campaign.BattleReturnTests): setattr(Entry, name, None)


if __name__ == "__main__":
    unittest.main()
