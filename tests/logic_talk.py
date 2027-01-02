"""L11d2: a talk of the campaign server in the original window. The compiled steps run in memory with a small copy of what the engine
does with the rows (docs/l11d-dialog.md), no game is started. Runs in the box of run_all.sh, beside test_coop_phase_ab.py."""
import unittest

import header_common
from header_dialogs import plyr
from header_triggers import key_d, key_escape, key_left_control
from module_coop_constants import *
from module_coop_dialogs import _analyze, engine_order, talk_state
from module_dialogs import dialogs
from module_mission_templates import mission_templates
from module_presentations import presentations
from module_triggers import triggers
from test_coop_phase_ab import ID_troops, MenuBridgeTests, WarHost, op, parse_block

LORD = ID_troops.trp_knight_1_1
SERVER, FIGHT, ESCAPE, LATE, NO_NPC, READ = range(1, 7)
ROWS = [d for d in dialogs if d[1] == "coop_talk"]
ENTRY = [d for d in dialogs if d[1] == "start" and d[4] == "coop_talk"]
MISSION = [t for t in mission_templates if t[0] == "conversation_encounter"][0][5]
MAP = [t for t in triggers if (op.call_script, "script_coop_talk_map_frame") in t[4]]
OPS = set((op.is_presentation_active, op.start_presentation, op.key_clicked, op.key_is_down, op.map_free, op.start_map_conversation,
           op.conversation_screen_is_active, op.conversation_screen_auto_update_choice, op.set_conversation_speaker_agent, op.spawn_agent,
           op.agent_is_active, op.entry_point_get_position, op.set_spawn_position, op.store_application_time, op.display_message,
           op.str_store_string, op.multiplayer_is_server, op.multiplayer_is_campaign, op.dict_get_str, op.assign, op.str_clear, op.str_is_empty, op.dict_set_str,
           op.talk_info_show, op.talk_info_set_relation_bar, op.talk_info_set_line,
           op.start_mission_conversation, op.agent_get_troop_id, op.store_mission_timer_a_msec))


class Client(WarHost):
    def __init__(self, off=0):
        WarHost.__init__(self, {})
        self.window, self.old, self.keys, self.held, self.said, self.sent, self.log = None, 0, set(), set(), [], [], []
        self.asked, self.npc, self.flag, self.rows, self.text, self.free = None, 7, False, [], "", False
        self.dictionaries[1], self.info = {}, {}
        self.campaign = True
        self.values.update({"$g_coop_od_off": off, "$g_coop_dlg_dict": 1, "$g_coop_boot_guard_done": 1, "$g_coop_dlg_troop": LORD})
        self.stubs["coop_client_dlg_pick_any"] = lambda row: self.sent.append(row)
        self.stubs["coop_link_client_log"] = lambda stage, code: self.log.append((stage, code))
        self.stubs["coop_client_dlg_show"] = self.show_old
        self.early_op = lambda c, a, g, p: self.engine(c, a, g, p) if c in OPS else None
        base = self.extra_op
        self.extra_op = lambda c, a, g, p: self.engine(c & ~(op.neg | op.this_or_next), a, g, p) if c & ~(op.neg | op.this_or_next) in OPS else base(c, a, g, p)

    def show_old(self):
        self.values[header_common.reg0] = 1 if self.old else 0

    def engine(self, code, args, get, put):
        text = lambda arg: self.strings.get(arg, arg)
        if code == op.assign: put(args[0], get(args[1]))
        elif code == op.str_clear: self.strings[args[0]] = ""
        elif code == op.dict_set_str: self.dictionaries[get(args[0])][text(args[1]).lstrip("@")] = self.strings.get(args[2], "")
        elif code == op.str_is_empty: return not self.strings.get(args[0])
        elif code == op.multiplayer_is_server: return False
        elif code == op.multiplayer_is_campaign: return self.campaign
        elif code == op.start_mission_conversation: self.asked = [get(args[0])]
        elif code == op.agent_get_troop_id: put(args[0], LORD)
        elif code == op.store_mission_timer_a_msec: put(args[0], self.now)
        elif code == op.is_presentation_active: return args[0] == "prsnt_coop_dialog" and self.old > 0
        elif code == op.start_presentation: self.old += 1
        elif code == op.key_clicked: return get(args[0]) in self.keys
        elif code == op.key_is_down: return get(args[0]) in self.held
        elif code == op.map_free: return self.free
        elif code == op.start_map_conversation: self.asked = [get(a) for a in args]
        elif code == op.conversation_screen_is_active: return self.window == "talk"
        elif code == op.conversation_screen_auto_update_choice: self.flag = True
        elif code == op.spawn_agent: put(header_common.reg0, self.npc)
        elif code == op.agent_is_active: return get(args[0]) >= 0
        elif code == op.store_application_time: put(args[0], self.now)
        elif code == op.display_message: self.said.append(args[0])
        elif code == op.dict_get_str: self.strings[args[0]] = self.dictionaries[get(args[1])].get(text(args[2]).lstrip("@"), text(args[3]).lstrip("@") if len(args) > 3 else "")
        elif code == op.talk_info_show: self.info["show"] = get(args[0])
        elif code == op.talk_info_set_relation_bar: self.info["bar"] = get(args[0])
        elif code == op.talk_info_set_line: self.info[args[0]] = self.strings.get(args[1])
        elif code == op.str_store_string:
            out = args[1].lstrip("@")
            for i in range(50, 60): out = out.replace("{s%d}" % i, self.strings.get(getattr(header_common, "s%d" % i), ""))
            self.strings[args[0]] = out.replace("{reg20}", str(self.values[header_common.reg20]))
        return True

    # the engine: mbConversationWindow
    def valid(self, player):
        out = []
        for row in ROWS:
            if bool(row[0] & plyr) == player and self.execute(parse_block(row[2])[0], {}, ()):
                shown = row[3].replace("{!}", "")
                for i in (54, 55): shown = shown.replace("{s%d}" % i, self.strings.get(getattr(header_common, "s%d" % i), ""))
                out.append((row, shown))
                if not player: break
        return out

    def select(self, row):
        self.state = row[4]
        self.execute(parse_block(row[5])[0], {}, ())

    def update(self, choice=-2):
        if len(self.rows) == 1: self.select(self.rows[0][0])
        elif len(self.rows) > 1: self.select(self.rows[choice][0])
        if self.state == "close_window":
            self.window, self.flag = None, False
            return
        for row, shown in self.valid(False):
            self.select(row)
            self.text = shown
        self.rows = self.valid(True) if self.state == "coop_talk" else []

    def mission(self):
        for when, _, _, conditions, block in MISSION:
            if when == 0 and self.execute(parse_block(conditions)[0], {}, ()): self.execute(parse_block(block)[0], {}, ())

    def scene_frame(self): # the trigger of the scene mission
        if self.values.get("$g_coop_od_on", 0) > 0: self.run("coop_talk_scene_frame")

    def open(self):
        assert self.asked
        self.asked, self.window, self.state, self.flag, self.rows = None, "talk", "coop_talk", False, []
        if not self.campaign: # the engine starts at "start"
            row = ENTRY[0]
            assert self.execute(parse_block(row[2])[0], {}, ())
            self.text = row[3].replace("{!}", "").replace("{s54}", self.strings[header_common.s54])
            self.state = row[4]
            self.rows = self.valid(True)
            return
        for _ in range(3): self.mission()
        self.update()

    def frame(self, click=None, keys=(), ms=16):
        self.now += ms
        self.keys = set(keys)
        if not self.campaign:
            self.scene_frame()
        if self.window:
            if self.campaign: self.mission()
            if len(self.rows) > 1:
                if click is not None: self.update(click)
            elif click is not None or self.flag:
                self.flag = False
                self.update()
        elif self.campaign:
            self.free = True # only in the frames of the map, never in a message
            for t in MAP:
                if self.execute(parse_block(t[3])[0], {}, ()): self.execute(parse_block(t[4])[0], {}, ())
            self.free = False
        self.keys = set()

    def line(self, text, *rows, **more):
        self.dictionaries[1] = dict([("l", text)] + [("o%d" % i, row) for i, row in enumerate(rows)])
        self.values.update({"$g_coop_dlg_n": len(rows), "$g_coop_dlg_close": more.get("close", 0)})
        self.run("coop_talk_show")

    def shown(self):
        return [text for _, text in self.rows]

    def frames(self, n):
        for _ in range(n): self.frame()


class Talk(unittest.TestCase):
    def start(self, *rows, **more):
        c = Client()
        c.line("Hello.", *rows, **more)
        c.open()
        return c

    def why(self, c):
        return [code for stage, code in c.log if stage in (148, 149)]

    def test_text_and_rows_come_from_the_server(self):
        c = self.start("One", "Two", "Three")
        self.assertEqual((c.text, c.shown()), ("Hello.", ["One", "Two", "Three"]))
        self.assertEqual(c.log, [(145, LORD), (146, 7)])
        self.assertEqual(self.start(*["r%d" % i for i in range(20)]).shown(), ["r%d" % i for i in range(20)])

    def test_the_relation_and_the_morale_of_a_companion_stand_beside_the_speaker(self):
        for value, bar, line in ((coop_talk_bar_zero - 40, -40, "str_relation_reg1"), (coop_talk_bar_zero + 100, 100, "str_relation_reg1"),
                                 (coop_talk_bar_morale + 65, 65, "str_morale_reg1")):
            c = Client()
            c.values["$g_coop_dlg_bar"] = value
            c.run("coop_talk_info")
            self.assertEqual((1, bar, line), (c.info["show"], c.info["bar"], c.info[1]))
        c = Client()
        c.values["$g_coop_dlg_bar"] = 0 # somebody without a relation
        c.run("coop_talk_info")
        self.assertEqual({"show": 0}, c.info)

    def test_the_only_row_is_not_written_and_a_click_picks_it(self):
        c = self.start("One")
        self.assertEqual(c.text, "Hello.")
        c.frames(5)
        self.assertEqual(c.sent, [])
        c.frame(click=0)
        self.assertEqual(c.sent, [0])

    def test_a_pick_is_sent_once_and_the_answer_is_shown(self):
        c = self.start("One", "Two")
        c.frame(click=1)
        for _ in range(5): c.frame(click=0)
        self.assertEqual((c.sent, c.shown(), c.text, c.window), ([1], [], "Hello.", "talk"))
        c.line("Good.", "Three")
        c.frames(2)
        self.assertEqual((c.text, c.sent), ("Good.", [1]))
        c.frames(200)
        self.assertEqual((c.window, c.sent), ("talk", [1]))

    def test_old_rows_send_nothing(self):
        c = self.start("One", "Two")
        c.line("New.", "A", "B")
        c.frame(click=1)
        self.assertEqual((c.sent, c.text, c.shown()), ([], "New.", ["A", "B"]))

    def test_late_answer_closes(self):
        c = self.start("One", "Two")
        c.frame(click=0)
        c.frame(ms=coop_dlg_reply_ms + 1)
        c.frames(3)
        self.assertEqual((c.window, self.why(c)), (None, [LATE, LATE]))

    def test_every_reason_closes_with_any_number_of_rows(self):
        def server(c): c.values["$g_coop_dlg_kill"] = 1
        def fight(c): c.run("coop_talk_end", FIGHT)
        def escape(c): c.frame(keys=[key_escape])
        for why, do, sent in ((SERVER, server, []), (FIGHT, fight, []), (ESCAPE, escape, [255])):
            for count in (1, 2, 20):
                c = self.start(*["r"] * count)
                do(c)
                c.frames(4)
                if count > 1:
                    self.assertEqual((c.window, c.said), ("talk", ["str_coop_l11_talk_over"]))
                    c.frame(click=count - 1)
                    c.frames(2)
                c.frames(2)
                self.assertEqual((c.window, c.sent, self.why(c), c.values["$g_coop_od_on"]), (None, sent, [why, why], 0), (why, count))

    def test_last_line_closes_at_a_click(self):
        for close, sent in ((1, []), (0, [255])):
            c = self.start(close=close)
            c.frames(5)
            self.assertEqual(c.window, "talk")
            c.frame(click=0)
            c.frame()
            self.assertEqual((c.window, c.sent, self.why(c)), (None, sent, [READ, READ]))

    def test_a_line_during_the_closing_opens_again(self):
        c = self.start("One")
        c.values["$g_coop_dlg_kill"] = 1
        c.line("Again.", "A", "B")
        c.frames(4)
        self.assertEqual(c.window, None)
        c.open()
        self.assertEqual((c.text, c.shown()), ("Again.", ["A", "B"]))

    def test_without_mission_triggers_clicks_still_close(self):
        c = self.start("One", "Two")
        c.mission = lambda: None
        c.values["$g_coop_dlg_kill"] = 1
        c.frame(click=0)
        c.frame(click=0)
        self.assertEqual((c.window, c.sent), (None, []))

    def test_nobody_there_brings_the_old_window(self):
        c = Client()
        c.npc = -1
        c.line("Hello.", "One", "Two")
        c.open()
        c.frames(4)
        self.assertEqual((c.window, c.old, c.values["$g_coop_od_off"], c.sent), (None, 1, 0, []))
        self.assertIn((149, NO_NPC), c.log)

    def test_a_window_that_never_opens_brings_the_old_one(self):
        c = Client()
        c.line("Hello.", "One")
        c.frames(3)
        self.assertEqual(c.old, 0)
        c.frame(ms=3000)
        self.assertEqual((c.old, c.values["$g_coop_od_on"], c.values["$g_coop_od_off"]), (1, 0, 0))

    def test_what_it_cannot_show_goes_to_the_old_window(self):
        for why, change in ((1, {"$g_coop_od_off": 1}), (2, {"$g_coop_dlg_troop": 99999}), (2, {"$g_coop_dlg_troop": -1}), (4, {"$g_coop_peer_token": 5}),
                            (5, {"$nr_window": 1}), (6, {"$g_coop_nm_active": 1}), (7, {"$g_coop_in_center": 3})):
            c = Client()
            c.values.update(change)
            c.line("Hello.", "One")
            self.assertEqual((c.asked, c.old, c.log), (None, 1, [(151, why)]), change)
        c = Client()
        c.line("Hello.", *["r"] * 21)
        self.assertEqual((c.asked, c.old, c.log), (None, 1, [(151, 3)]))
        c.line("Next.", "One") # the old window is open and draws itself again
        self.assertEqual((c.asked, c.old), (None, 1))

    def test_original_at_first_and_ctrl_d_goes_back(self):
        c = Client()
        del c.values["$g_coop_od_off"]
        c.line("Hello.", "One", "Two")
        self.assertEqual((c.asked, c.old), ([LORD, -1, 1, talk_state()], 0))
        c.open()
        c.values["$g_coop_dlg_kill"] = 1
        c.frame(click=0)
        c.frames(3)
        c.frame(keys=[key_d])
        self.assertEqual(c.values.get("$g_coop_od_off", 0), 0)
        c.held = {key_left_control}
        c.frame(keys=[key_d])
        self.assertEqual((c.window, c.values["$g_coop_od_off"], c.said[-1]), (None, 1, "str_coop_l11_talk_old"))
        c.line("Hello.", "One")
        self.assertEqual((c.asked, c.old), (None, 1))
        c.old = 0
        c.frame(keys=[key_d])
        self.assertEqual((c.values["$g_coop_od_off"], c.said[-1]), (0, "str_coop_l11_talk_new"))

    def test_the_server_scripts_do_not_know_the_new_rows(self):
        kept = _analyze()["dialogs"]
        self.assertEqual(kept, dialogs[:len(kept)])
        self.assertEqual(dialogs[len(kept):], ROWS + ENTRY)
        order = engine_order(dialogs)
        self.assertEqual((dialogs[order[0]], order[1:]), (ENTRY[0], list(range(len(dialogs) - 1))))
        self.assertNotIn("coop_talk", _analyze()["states"])


class SceneTalk(unittest.TestCase):
    def client(self):
        c = Client()
        c.campaign = False
        c.values.update({"$g_coop_cur_battle_mode": 1, "$g_coop_dlg_agent": 3, "$g_coop_music": 0})
        return c

    def start(self, *rows):
        c = self.client()
        c.line("Hello.", *rows)
        self.assertEqual((c.asked, c.old), ([LORD], 0))
        c.open()
        return c

    def test_the_end_of_a_line_in_a_scene_asks_for_the_original_window(self):
        c = self.client()
        c.values["$g_coop_dlg_n"] = 1
        ints = iter([0, 1]) # pad, mode 1 = the whole line is here
        c.values.update({"$g_coop_dlg_close": 0})
        base = c.early_op
        def early(code, args, get, put):
            if code == op.multiplayer_cur_message_get_int:
                put(args[0], next(ints))
                return True
            return base(code, args, get, put)
        c.early_op = early
        c.run("coop_battle_client_on_message", coop_ev_btl_s2c_dlg_close)
        self.assertEqual((c.asked, c.old), ([LORD], 0))

    def test_text_rows_and_the_agent_of_f(self):
        c = self.start("One", "Two")
        self.assertEqual((c.text, c.shown(), c.values["$g_coop_od_npc"]), ("Hello.", ["One", "Two"], 3))
        c.frames(3)
        self.assertEqual((c.window, c.values["$g_coop_od_on"]), ("talk", 2))

    def test_the_fight_closes_the_window_without_another_click(self):
        c = self.start("Fight!", "No")
        c.frame(click=0)
        c.values["$g_coop_dlg_kill"] = 1
        c.frames(4)
        self.assertEqual((c.window, c.sent, c.values["$g_coop_od_on"], c.values["$g_coop_od_scene"]), (None, [0], 0, 0))

    def test_a_window_that_never_opens_brings_the_old_one_and_two_in_a_row_turn_it_off(self):
        c = self.client()
        for n, off in ((1, 0), (2, 1)):
            c.old = 0
            c.line("Hello.", "One")
            c.frame()
            self.assertEqual(c.old, 0)
            c.frame(ms=3000)
            self.assertEqual((c.old, c.values["$g_coop_od_on"], c.values["$g_coop_od_off"]), (1, 0, off), n)
            self.assertIn((149, -1), c.log)

    def test_the_arena_and_a_stranger_agent_keep_the_old_window(self):
        for why, change in ((11, {"$g_coop_music": coop_scene_arena}), (10, {"$g_coop_dlg_agent": -1}), (4, {"$g_coop_peer_token": 5})):
            c = self.client()
            c.values.update(change)
            c.line("Hello.", "One")
            self.assertEqual((c.asked, c.old, c.log), (None, 1, [(151, why)]), change)

    def test_no_quick_panel_and_f_works_again_after_no_answer(self):
        self.assertNotIn("coop_npc_panel", [p[0] for p in presentations])
        c = self.client()
        c.values.update({"$g_coop_use_deadline": 100, "$g_coop_dlg_cam_on": 0})
        c.now = 101
        c.run("coop_btl_client_social_frame")
        self.assertEqual((c.said, c.values["$g_coop_use_deadline"], c.old), (["str_coop_l20_no_answer"], 0, 0))


class LongTextTest(unittest.TestCase):
    """Bugs 53 and 55: a network message carries 299 bytes, what the server says on the map reaches the client whole."""
    LINE = u"\u0219i \u00een \u021bar\u0103 " * 60
    ANSWERS = ["a" * 500, "Farewell."]

    def pieces(self): # the Lua side: rows of at most 120 bytes, code = text number * 16 + "this continues it"
        rows = []
        for idx, text in [(254, self.LINE)] + list(enumerate(self.ANSWERS)):
            part = u""
            cut = []
            for ch in text:
                if len((part + ch).encode("utf-8")) > 120:
                    cut.append(part)
                    part = u""
                part += ch
            rows += [(idx * 16 + (k > 0), t) for k, t in enumerate(cut + [part])]
        return rows

    def test_every_message_is_short_and_the_client_has_the_whole_text(self):
        rows, said = self.pieces(), {}

        case = MenuBridgeTests(methodName="setUp")
        case.setUp()
        server, base = case.game, case.game.extra_op

        def lua(code, args, get, put):
            if code == op.str_store_string_reg: # left out in MenuWorld
                server.strings[args[0]] = server.strings.get(args[1], "")
                return True
            if code == op.lua_call and args[0] in ("@coop_dlg_map_build", "@coop_dlg_map_count", "@coop_dlg_map_code", "@coop_dlg_map_text"):
                kind = args[0].rsplit("_", 1)[1]
                server.stack = [len(rows) if kind == "count" else rows[server.stack[0]][kind == "text"]] if kind != "build" else []
                return True
            return base(code, args, get, put)

        server.extra_op = lua
        actor = server.players[1][2]
        server.values["$g_coop_ctx_lock_owner"] = actor
        server.run("coop_server_map_dlg_flush", server.players[1][0], LORD, len(self.ANSWERS), 0)
        client = Client()
        join = lambda name, text: (client.strings.__setitem__(header_common.s54, text), client.run(name), client.strings[header_common.s54])[2]
        order = []
        for _, event, packet in server.sent:
            if event not in (coop_ev_s2c_map_dlg_line, coop_ev_s2c_map_dlg_opt):
                continue
            text = packet[-1]
            self.assertLessEqual(len(text.encode("utf-8")), 299)
            idx = packet[1][0] if event == coop_ev_s2c_map_dlg_opt else 254
            if idx == coop_dlg_piece:
                join("coop_client_dlg_piece", text)
            else:
                order.append(idx)
                said[idx] = join("coop_client_dlg_whole", text)
        self.assertEqual([254, 0, 1], order)
        self.assertEqual([self.LINE] + self.ANSWERS, [said[254], said[0], said[1]])


if __name__ == "__main__":
    unittest.main()
