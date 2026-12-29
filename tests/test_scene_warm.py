#!/usr/bin/env python3
"""A menu of a town loads its scene ahead: the arena for the tournament, the streets otherwise, the yard of a friendly village or castle."""
import re, unittest
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent.parent / "mod/module_system/module_coop_menus.py").read_text(encoding="utf-8")
SEND = SOURCE.split('("coop_mnu_send", [', 1)[1].split('("coop_mnu_close", [', 1)[0]


V38 = (Path(__file__).resolve().parent.parent / "mod/module_system/module_coop_v38.py").read_text(encoding="utf-8")
CENTER = V38.split('("coop_warm_center", [', 1)[1].split('("coop_warm_ride", [', 1)[0]


class SceneWarm(unittest.TestCase):
    def test_the_menu_of_a_place_warms_the_scene_it_leads_to(self):
        self.assertIn('(call_script, "script_coop_warm_center", ":pp", ":center", ":menu")', SEND)
        steps = [r'assign, ":scene", 0', r'is_between, ":center", towns_begin, towns_end',
                 r'eq, ":menu", coop_tourn_menu', r'party_get_slot, ":scene", ":center", slot_town_arena', r'else_try',
                 r'party_get_slot, ":scene", ":center", slot_town_center', r'try_end', r'else_try', r'is_between, ":center", centers_begin, centers_end', r'ge, ":relation", 0',
                 r'party_get_slot, ":scene", ":center", slot_castle_exterior', r'try_end', r'call_script, "script_coop_warm_scene", ":scene"']
        self.assertRegex(CENTER, re.compile(".*?".join(map(re.escape, steps)), re.S))


if __name__ == "__main__":
    unittest.main()
