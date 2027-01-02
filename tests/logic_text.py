"""L12: the text at the bottom left as in Native: blows, the fallen, news of the world. The compiled steps run in memory, no game is started.
Runs in the box of run_all.sh, beside test_coop_phase_ab.py."""
import glob
import io
import os
import re
import unittest

import header_common
from module_coop_constants import *
from module_coop_life import _NEWS
from module_mission_templates import mission_templates
from module_scripts import scripts
from module_simple_triggers import simple_triggers
from test_coop_phase_ab import WarHost, op, parse_block

ME, MY_HORSE, FOE, FOE_HORSE, LOOSE_HORSE, MY_MAN = 5, 6, 100, 101, 102, 103
HIT = [t for t in [m for m in mission_templates if m[0] == "coop_battle"][0][5] if (op.call_script, "script_coop_btl_tell_blow", ":damaged_agent", ":inflictor_agent", ":counts") in t[4]]


class PlayerTextTest(unittest.TestCase):
    """V5/V6: the player reads no tags and no technical wording. "[COOP...]" and "[PERF]" lines in s59 / s60 are the logs."""
    def test_no_tags_or_technical_wording(self):
        bad = []
        for path in glob.glob(os.path.join(os.path.dirname(os.path.abspath(header_common.__file__)), "module_coop*.py")):
            for number, line in enumerate(io.open(path, encoding="utf-8"), 1):
                log = re.search(r'"@?\[(COOP[-A-Z]*|PERF)\]', line) and not re.search(r"display_(log_)?message|str_store_string, s61", line)
                if not log and re.search(r'(?i)"@?(?-i:\[[A-Z][^\]"]*\])|"@[^"]*(saved to server|action (is )?unavailable|in co-op|\bserver\b|shared scene|connecting to)', line):
                    bad.append("%s:%d %s" % (os.path.basename(path), number, line.strip()[:90]))
        self.assertEqual(bad, [])


class Scene(WarHost):
    def __init__(self):
        WarHost.__init__(self, {})
        beast = lambda **more: dict({"alive": True, "team": 1, "beast": 1}, **more)
        self.agents = {ME: {"alive": True, "team": 0, "player": 2, "horse": MY_HORSE}, MY_HORSE: beast(), FOE: {"alive": True, "team": 1, "horse": FOE_HORSE},
                       FOE_HORSE: beast(), LOOSE_HORSE: beast(), MY_MAN: {"alive": True, "team": 0}}
        self.players = {2: (11, ME, 0)}
        self.said, self.showing = [], []
        base = self.extra_op
        def extra(code, args, get, put):
            if code == op.agent_is_human: return not self.agents[get(args[0])].get("beast")
            if code == op.agent_get_rider: put(args[0], ([a for a, r in self.agents.items() if r.get("horse", -1) == get(args[1])] or [-1])[0]); return True
            if code == op.agent_get_player_id: put(args[0], self.agents[get(args[1])].get("player", -1)); return True
            if code == op.agent_is_non_player: return "player" not in self.agents[get(args[0])]
            if code == op.agent_is_active: return get(args[0]) in self.agents
            if code == op.player_is_active: return get(args[0]) in self.players
            return base(code, args, get, put)
        self.extra_op = extra

    def blow(self, hurt, by, damage=32):
        self.sent = []
        self.run("coop_btl_tell_blow", hurt, by, damage)
        return [(player, packet[2][0], packet[3][0]) for player, event, packet in self.sent if event == coop_ev_btl_s2c_act and packet[1] == (coop_act_blow, 4)]


class TextTests(unittest.TestCase):
    def test_who_reads_which_line(self):
        s = Scene()
        for hurt, by, wanted in ((FOE, ME, coop_blow_delivered), (FOE_HORSE, ME, coop_blow_delivered + 1), (LOOSE_HORSE, ME, coop_blow_delivered),
                                 (FOE, MY_HORSE, coop_blow_charged), (ME, FOE, coop_blow_received), (MY_HORSE, FOE, coop_blow_received + 1),
                                 (ME, -1, coop_blow_received), (ME, ME, coop_blow_received)):
            self.assertEqual([(2, wanted, 32)], s.blow(hurt, by), (hurt, by))
        for hurt, by, damage in ((FOE, MY_MAN, 32), (MY_MAN, FOE, 32), (FOE, ME, 0), (-1, ME, 9)):
            self.assertEqual([], s.blow(hurt, by, damage), (hurt, by))
        self.assertEqual([(2, coop_blow_delivered, 4095)], s.blow(FOE, ME, 9999))

    def test_the_hit_of_the_battle_scene_tells_it_once(self):
        self.assertEqual(1, len(HIT))

    def test_every_news_line_of_native_is_passed_on(self):
        blocks = [s[1] for s in scripts] + [t[1] for t in simple_triggers]
        seen = set()
        for block in blocks:
            for k, o in enumerate(block):
                if isinstance(o, tuple) and o[0] in (op.display_message, op.display_log_message) and o[1] in _NEWS:
                    seen.add(o[1])
                    # the text is composed before the line is shown: display_log_message writes the date into s1
                    self.assertEqual((op.str_store_string, header_common.s66, o[1]), tuple(block[k - 1]))
                    self.assertEqual((op.call_script, "script_coop_world_news"), tuple(block[k + 1]))
                    self.assertNotIn((op.call_script, "script_coop_world_news"), block[k + 2:k + 4]) # not twice
        self.assertEqual(set(_NEWS), seen)

    def test_news_reach_everybody_on_the_map(self):
        s = Scene()
        s.players = {2: (11, ME, 0), 3: (12, -1, 0), 4: (13, -1, 0)}
        for player, state in ((2, coop_state_hello_ok), (3, coop_state_hello_ok), (4, 0)): s.player_slots[player, slot_player_coop_state] = state
        s.strings[header_common.s66] = "A has declared war against B."
        s.values["campaign"] = True
        base = s.extra_op
        s.extra_op = lambda c, a, g, p: True if c in (op.multiplayer_is_campaign, op.multiplayer_is_server) else base(c, a, g, p)
        s.early_op = lambda c, a, g, p: True if c in (op.multiplayer_is_campaign, op.multiplayer_is_server) else None
        s.sent = []
        s.run("coop_world_news")
        self.assertEqual([2, 3], sorted(m[0] for m in s.sent))
        self.assertEqual((11, 4), s.sent[0][2][1])
        self.assertEqual("A has declared war against B.", s.sent[0][2][2])


class BannerTest(unittest.TestCase):
    def test_shield_in_a_talk_asks_no_unknown_faction(self):
        """S10: in a talk the agent has no real team, the engine answers with faction 63."""
        host, asked = Scene(), []
        host.stubs["cf_coop_btl_banner"] = lambda *p: False
        host.values["$g_is_quick_battle"] = host.values["$g_multiplayer_allow_player_banners"] = 0
        def extra(code, args, get, put):
            if code == op.game_in_multiplayer_mode: return True
            if code in (op.agent_get_group, op.agent_get_player_id): put(args[0], -1); return True
            if code == op.player_is_active: return False
            if code == op.agent_get_team: put(args[0], 0); return True
            if code == op.team_get_faction: put(args[0], 63); return True
            if code == op.agent_is_human: return True
            if code == op.faction_get_slot: asked.append(get(args[1])); put(args[0], 0); return True
        host.early_op = extra
        host.run("agent_troop_get_banner_mesh", FOE, 1)
        self.assertEqual(asked, [])


if __name__ == "__main__":
    unittest.main()
