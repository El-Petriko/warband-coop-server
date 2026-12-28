"""L18: virtual players on the campaign map. The compiled scripts of the mod run in memory, no game is started and no rule is written here.

  python3 -B tests/sim.py                         commands from the keyboard
  python3 -B tests/sim.py FILE...                 scenarios (tests/scenarii/*.txt), exit 0 only if all of them hold
  python3 -B tests/sim.py --random N --seed S     N random commands of two players; an error is written with the shortest list that shows it
  --code DIR    the mod of another git copy       COOP_TEST_DIR  the folder with a finished build of it (tools/build-mod.sh)

Commands, 1 and 2 are the players:
  1 space | 1 click X Y | 1 ctrl jos|sus | 1 fereastra I|inchide     the keys and windows of the map
  1 intra village_1 | 1 intalneste | 1 meniu | 1 alege N|name        visits a place, meets the hostile lord, his menu
  1 lupta | 1 victorie | 1 infrangere                                goes into the battle with the lord and ends it
  1 ia | 1 arunca | 1 inchide                                        the menu after the battle: takes the loot, throws a thing away, back to the map
  1 primeste village_1                                               the place is his (the script of a grant)
  1 oaste 30                                                         so many footmen join his party
  1 sparge castle_1                                                  attacks the guards of the cells (coop_break_fight); victorie/infrangere end it
  1 pleaca | 1 revine                                                his connection
  trec 5                                                             seconds pass
  dusman village_1 | porneste coop_tn_lists                          scenario setup: the two parties are at war with the
                                                                     owners of the place; a script that is quiet otherwise runs
  stare | astept lumea=sta | astept 2.aur=100                        shows, checks (also != < >)
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def boxed(argv):
    """The same program in the box of run_all.sh: a throwaway copy of mod/, no network, nothing of the home folder."""
    import shutil, tempfile
    code = os.path.dirname(HERE)
    if "--code" in argv:
        at = argv.index("--code"); code = os.path.abspath(argv[at + 1]); del argv[at:at + 2]
    build = os.path.join(os.environ.get("COOP_TEST_DIR") or os.path.expanduser("~/Games/warband-omerf-test"), "build", "module_system")
    w = tempfile.mkdtemp()
    try:
        shutil.copytree(os.path.join(code, "mod"), w + "/mod"); os.mkdir(w + "/in")
        ids = [n for n in os.listdir(build) if n.startswith("ID_") and n.endswith(".py")]
        if not ids: sys.exit("no module build in " + build)
        for n in ids: shutil.copy(os.path.join(build, n), w + "/mod/module_system")
        shutil.copy(w + "/mod/tools/test_coop_phase_ab.py", w + "/mod/module_system")
        shutil.copy(os.path.join(os.path.dirname(HERE), "launcher", "py2run.py"), w); shutil.copy(os.path.abspath(__file__), w + "/sim.py")
        for i, a in enumerate(argv):
            if os.path.isfile(a):
                shutil.copy(a, w + "/in/%d_%s" % (i, os.path.basename(a))); argv[i] = "/w/in/%d_%s" % (i, os.path.basename(a))
        root = ["--ro-bind", "/usr", "/usr"] # this machine's layout, as in tools/box.sh
        for d in ("/bin", "/sbin", "/lib", "/lib64"):
            if os.path.islink(d): root += ["--symlink", os.readlink(d), d]
            elif os.path.isdir(d): root += ["--ro-bind", d, d]
        return subprocess.call(["bwrap", "--unshare-all", "--die-with-parent"] + root + ["--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--bind", w, "/w",
            "--clearenv", "--setenv", "PATH", "/usr/bin", "--setenv", "HOME", "/tmp", "--setenv", "LANG", "C.UTF-8", "--setenv", "PYTHONHASHSEED", "0",
            "--setenv", "PYTHONDONTWRITEBYTECODE", "1", "--chdir", "/w/mod", "python3", "-W", "ignore", "/w/py2run.py", "/w/mod/module_system", "/w/sim.py"] + argv)
    finally: shutil.rmtree(w)


if __name__ == "__main__" and not os.path.exists("/w/py2run.py"): sys.exit(boxed(sys.argv[1:]))

import copy
import random
import re
import zlib

loud, sys.stdout = sys.stdout, open(os.devnull, "w") # the module talks while it is read
import header_common
import test_coop_phase_ab as campaign
from header_common import reg0
from header_items import ek_food
from module_constants import slot_center_is_besieged_by, slot_faction_prison_guard_troop, slot_town_lord, slot_village_raided_by, slot_village_state
from module_coop_constants import *
from test_coop_phase_ab import ID_items, ID_parties, ID_troops, op
sys.stdout = loud

FRAME = 17 # ms, the engine; every third frame the "wtick" of the launcher comes too (tests/logic_pause.py, EngineTests)
STEP = 0.025 # what a party rides in a frame
QUIET = ("coop_server_stall_look", "coop_server_ipc_poll_tick", "coop_server_ipc_poll_now", "coop_server_telemetry_tick", "coop_server_entry_poll", "coop_server_v20_1_tick",
         "coop_map_bump", "coop_foe_watch", "coop_trace_lock_reasons", "coop_link_log", "coop_perf_log", "coop_def_hunt_tick", "coop_server_party_hash",
         "coop_life_tick", "coop_table_tick", "coop_world_tick", "coop_release_tick", "coop_tn_lists", "coop_save_player_left", "coop_save_result_wait", "coop_server_autosave_run")
WORLD = dict((v, k) for k, v in (("merge", 0), ("sta", 3), ("pauza", 1), ("repede", 2), ("odihna", 4)))


class Wrong(Exception):
    """The mod did something it must not do."""


class Cannot(Exception):
    """The player cannot do this now: the command is not valid here."""


class Sim(object):
    def __init__(self):
        case = self.case = campaign.DefenceTests(methodName="setUp"); case.setUp()
        g = self.g = case.game
        case.real_battles()
        self.battles, self.eid, self.frames, self.changes, self.gone = [], 0, 0, [], {}
        self.at, self.goal, self.ctrl, self.moved_by = {}, {}, {}, {}
        self.pos, self.fpm, self.speed, self.said = {}, 100.0, None, []
        g.clock, g.now = 137 * 100000 + 42000, 100000; g.hours = 137
        g.values.update({"$g_coop_world_activated": 1})
        for name in QUIET: g.stubs[name] = lambda *a: None
        g.stubs["coop_trace_tick_end"] = lambda *a: g.values.__setitem__("$g_coop_tr_src", 0) # as the real one
        g.stubs["coop_server_session_checkpoint"] = lambda *a: g.values.__setitem__(reg0, 1)
        def notice(player): self.said.append((player, g.strings.get(header_common.s61, "")))
        g.stubs["coop_server_notice"] = notice
        g.values["$g_coop_ipc_initialized"] = 1
        g.stubs["coop_scene_people"] = lambda *a: None
        def publish(slot, bid, d, ms): # the real one; the test class only wrote the roster down
            self.battles.append(dict(g.dictionaries[d]))
            g.lua_results["coop_ipc_campaign_reserve"] = len(self.battles)
            return campaign.Campaign.run(g, "coop_server_publish_session", slot, bid, d, ms)
        g.stubs["coop_server_publish_session"] = publish
        self.lord = case.lord
        places = {"town_1": case.town, "castle_1": case.castle, "village_1": case.villages[0], "village_2": case.villages[1]}
        self.places = places
        for i, name in enumerate(sorted(places)): self.at[places[name]] = [20.0 + 10 * i, 20.0]
        g.active_parties.update(places.values()) # as in the game: a prisoner of a place that is not there is let go
        for p in (1, 2): self.at[self.party(p)] = [5.0 + p, 5.0]
        for lord in (case.lord, case.second): self.at[lord] = [6.0, 9.0]
        old = g.early_op
        def early(code, args, get, put):
            done = self.engine(code, args, get, put)
            return old(code, args, get, put) if done is None else done
        g.early_op = early
        self.idle, self.told_go = {1: True, 2: True}, 0 # idle: he has done nothing since he is (back) on the map
        for p in (1, 2):
            for i, thing in enumerate((ID_items.itm_grain, ID_items.itm_bread, ID_items.itm_smoked_fish)): g.inventories[self.troop(p)][ek_food + 1 + i] = [thing, 0, 10]
            g.run("coop_server_make_hostile", self.party(p), case.enemy)
            g.player_slots[p, slot_player_coop_go_ms] = -1
        g.strings[header_common.s0] = "wtick"

    # ---- the engine
    def engine(self, code, args, get, put):
        g = self.g
        if code == op.stop_time: self.speed = get(args[0])
        elif code == op.get_campaign_time: put(args[0], g.clock)
        elif code == op.set_fixed_point_multiplier: self.fpm = float(get(args[0]))
        elif code == op.party_get_position: self.pos[args[0]] = list(self.at.get(get(args[1]), (0.0, 0.0)))
        elif code == op.init_position: self.pos[args[0]] = [0.0, 0.0]
        elif code == op.copy_position: self.pos[args[0]] = list(self.pos.get(args[1], (0.0, 0.0)))
        elif code in (op.position_get_x, op.position_get_y): put(args[0], int(round(self.pos.get(args[1], (0.0, 0.0))[code == op.position_get_y] * self.fpm)))
        elif code in (op.position_set_x, op.position_set_y): self.pos.setdefault(args[0], [0.0, 0.0])[code == op.position_set_y] = get(args[1]) / self.fpm
        elif code == op.party_set_position: self.at[get(args[0])] = list(self.pos.get(args[1], (0.0, 0.0)))
        elif code == op.store_distance_to_party_from_party:
            a, b = (self.at.get(get(x), (0.0, 0.0)) for x in args[1:3])
            put(args[0], int(((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5))
        elif code == op.get_level_boundary: put(args[0], 1000 * get(args[1]))
        elif code in (op.player_set_party_id, op.player_set_troop_id): pass # one_revine has said which
        elif code == op.enable_party: g.active_parties.add(get(args[0]))
        elif code in (op.player_get_wse2_version, op.player_get_ping): put(args[0], 1158 if code == op.player_get_wse2_version else 40)
        elif code == op.troop_loot_troop: # the engine picks from what the fallen wore
            free = [row for row in g.inventories[get(args[0])][ek_food + 1:] if row[0] <= 0]
            if free: free[0][:] = [ID_items.itm_sword_medieval_a, 0, 0]
        elif code == op.lua_call and args[0] == "@coop_ipc_campaign_find_free":
            g.stack = [([s for s in range(2, coop_battle_max_slots) if not g.parties[ID_parties.p_coop_player_00 + s, slot_battle_meta_active]] or [-1])[0]]
        elif code == op.party_set_ai_behavior and get(args[1]) == campaign.ai_bhvr_hold: self.goal.pop(get(args[0]), None); return None
        else: return None
        return True

    def frame(self):
        g = self.g
        self.frames += 1; g.now += FRAME
        for p in sorted(self.ctrl): # what the client repeats while it is held and the map is open
            if p in g.players and g.now - self.ctrl[p] >= coop_fast_beat_ms and self.on_map(p): self.ctrl[p] = g.now; self.camp(p, 11, 1)
        g.strings[header_common.s0] = "wtick"
        if self.frames % 3 == 0: g.run("coop_console_command", 0, 1)
        g.run("coop_server_realtime_tick")
        state = g.values["$g_coop_paused"]
        if not self.changes or self.changes[-1][1] != state: self.changes.append((g.now, state))
        for name, every in (("coop_server_v20_1_tick", 30), ("coop_tn_lists", 60)): # their triggers of 0.5 and 1 s, once "porneste" lets them
            if self.frames % every == 0 and name not in g.stubs: g.run(name)
        if self.speed == 1: self.told_go = 0; return
        excused = not all(self.idle[p] and self.look(p) not in ("odihna", "captiv", "jaf") for p in g.players)
        self.told_go = 0 if excused else self.told_go + 1
        if self.told_go > 2 and g.players:
            raise Wrong("lumea merge, desi nimeni nu a facut nimic")
        times = max(1, self.speed)
        g.clock += 277 * times; g.hours = g.clock // 100000
        if self.frames % 12 == 0: g.run("coop_server_center_poll_tick")
        for party, (x, y) in sorted(self.goal.items()):
            at = self.at[party]; dx, dy = x - at[0], y - at[1]
            far = (dx * dx + dy * dy) ** 0.5
            if far <= STEP * times: self.at[party] = [x, y]; del self.goal[party]
            else: at[0] += dx / far * STEP * times; at[1] += dy / far * STEP * times

    # ---- what is seen from outside
    def party(self, p): return ID_parties.p_coop_player_00 + p - 1
    def troop(self, p): return ID_troops.trp_coop_player_00 + p - 1
    def slot(self, p, slot): return self.g.parties[self.party(p), slot]

    def on_map(self, p):
        g = self.g
        return not (self.slot(p, slot_party_coop_mnu_active) or self.slot(p, slot_party_coop_battle) or self.slot(p, slot_party_coop_in_post_btl)
                    or self.slot(p, slot_party_coop_captive) or g.player_slots[p, slot_player_coop_center] or g.player_slots[p, slot_player_coop_window])

    def look(self, p):
        """The place where he is."""
        if p not in self.g.players: return "plecat"
        for slot, name in ((slot_party_coop_battle, "lupta"), (slot_party_coop_in_post_btl, "dupa_lupta"), (slot_party_coop_mnu_active, "meniu")):
            if self.slot(p, slot): return name
        if self.g.player_slots[p, slot_player_coop_window]: return "fereastra"
        for slot, name in ((slot_party_coop_captive, "captiv"), (slot_party_coop_raid_center, "jaf"), (slot_party_coop_mnu_rest_on, "odihna")):
            if self.slot(p, slot): return name
        return "loc" if self.g.player_slots[p, slot_player_coop_center] else "harta"

    def prey(self, p):
        self.g.stubs["cf_coop_player_can_manage"] = lambda *a: True
        try: return bool(self.g.run("cf_coop_def_prey", p))
        finally: del self.g.stubs["cf_coop_player_can_manage"]

    def things(self, p): return sum(1 for row in self.g.inventories[self.troop(p)] if row[0] > 0)

    def state(self):
        g, out = self.g, {}
        out["lumea"] = WORLD[g.values["$g_coop_paused"]]
        for p in (1, 2):
            out.update({"%d.loc" % p: self.look(p), "%d.trupa" % p: sum(n for _, n in g.members.get(self.party(p), ())), "%d.aur" % p: g.gold[self.troop(p)],
                        "%d.prizonieri" % p: sum(n for _, n in g.prisoners.get(self.party(p), ())), "%d.obiecte" % p: self.things(p),
                        "%d.meniu" % p: (self.case.menu(p) or "-") if p in g.players else "-"})
            out["%d.atacabil" % p] = "da" if p in g.players and self.prey(p) else "nu"
        who = dict([(self.party(p), str(p)) for p in (1, 2)] + [(self.troop(p), str(p)) for p in (1, 2)])
        for name, place in self.places.items():
            out[name + ".asediator"] = who.get(g.parties[place, slot_center_is_besieged_by], "-")
            out[name + ".stapan"] = who.get(g.parties[place, slot_town_lord], "-")
            out[name + ".stare"] = g.parties[place, slot_village_state]
            out[name + ".jefuitor"] = who.get(g.parties[place, slot_village_raided_by], "-")
        return out

    # ---- the commands
    def camp(self, p, *values): self.g.message = iter(values); self.g.run("coop_server_camp_action", p)
    def need(self, right, why):
        if not right: raise Cannot(why)

    def send(self, p, event, *values):
        """A message of his client through the real dispatcher. What the server refuses is an error: the window offered it."""
        del self.said[:]
        self.g.message = iter((0,) + values); self.g.run("coop_server_on_message", p, event)
        for who, text in self.said:
            if who == p and "rejected" in text: raise Wrong("jucatorul %d: %s" % (p, text.lstrip("@")))

    def do(self, line):
        """One line. Returns the text to show."""
        words = line.split("#")[0].split()
        if not words: return
        before = dict((p, self.look(p)) for p in (1, 2))
        try: text = self.one_line(words)
        finally:
            for p in (1, 2):
                now = self.look(p)
                if now != before[p] and self.party(p) not in self.goal: self.idle[p] = True # a ride goes on behind a window
                if str(p) == words[0] and words[1] in ("click", "space"): self.idle[p] = False

        if words[0].isdigit():
            for _ in range(3): self.frame() # nobody is faster: the server has a turn, also one of the engine, between two things that he does
        return text

    def one_line(self, words):
        if words[0] in ("trec", "stare", "astept", "dusman", "porneste"): return getattr(self, "all_" + words[0])(*words[1:])
        p = int(words[0]); self.need(p in (1, 2), "nu exista")
        self.need((p in self.g.players) != (words[1] == "revine"), "nu e aici" if words[1] != "revine" else "e deja aici")
        return getattr(self, "one_" + words[1])(p, *words[2:])

    def all_trec(self, seconds):
        self.changes = self.changes[-1:]
        for _ in range(int(float(seconds) * 1000) // FRAME): self.frame()
        for a, b, c in zip(self.changes[1:], self.changes[2:], self.changes[3:]):
            if a[1] == c[1] and c[0] - a[0] < 500: raise Wrong("lumea palpaie: %s, %s, %s in %d ms" % (WORLD[a[1]], WORLD[b[1]], WORLD[c[1]], c[0] - a[0]))

    def all_dusman(self, name):
        theirs = self.g.parties[self.places[name], "faction"]
        for p in (1, 2): # the native "fac_player_supporters_faction" of a menu is the faction of his party
            mine = self.g.parties[self.party(p), "faction"]
            self.g.relations[theirs, mine] = self.g.relations[mine, theirs] = -40

    def all_porneste(self, script): del self.g.stubs[script]

    def all_stare(self):
        s = self.state()
        return "\n".join(["lumea " + s["lumea"]] + [" ".join(["%d:" % p] + ["%s=%s" % (k[2:], s[k]) for k in sorted(s) if k.startswith("%d." % p)]) for p in (1, 2)] + [" ".join("%s=%s" % (k, s[k]) for k in sorted(s) if "_" in k and s[k] not in ("-", 0))])

    def all_astept(self, *checks):
        s = self.state()
        for check in checks:
            sign = [c for c in ("!=", "=", "<", ">") if c in check][0]
            key, want = check.split(sign)
            have = s[key]
            if not (str(have) == want if sign == "=" else str(have) != want if sign == "!=" else have < int(want) if sign == "<" else have > int(want)):
                raise Wrong("astept %s, dar %s=%s" % (check, key, have))

    def one_space(self, p):
        self.need(self.on_map(p), "nu e pe harta")
        self.camp(p, 10, 1 if WORLD[self.g.values["$g_coop_paused"]] in ("sta", "pauza") else 2)

    def one_click(self, p, x, y):
        self.need(self.on_map(p), "nu e pe harta")
        self.goal[self.party(p)] = (float(x), float(y)); self.g.behavior[self.party(p)] = campaign.ai_bhvr_travel_to_party
        self.camp(p, 12, 0)

    def one_ctrl(self, p, what):
        if what == "jos": self.ctrl[p] = -10 ** 6
        else:
            self.need(p in self.ctrl, "nu tine Ctrl"); del self.ctrl[p]; self.camp(p, 11, 0)

    def one_fereastra(self, p, what):
        opens = what != "inchide"
        self.need(self.look(p) == ("harta" if opens else "fereastra"), "nu se poate acum")
        self.camp(p, 12, 1 + opens)

    def one_intra(self, p, name):
        self.need(self.on_map(p), "nu e pe harta")
        self.at[self.party(p)] = list(self.at[self.places[name]]); self.goal.pop(self.party(p), None)
        self.g.run("coop_server_center_enter", p, self.places[name])

    def one_intalneste(self, p):
        self.need(self.on_map(p) and self.lord in self.g.active_parties, "nu are pe cine")
        self.at[self.lord] = list(self.at[self.party(p)]); self.goal.pop(self.party(p), None)
        self.g.run("coop_mnu_open_enemy", p, self.lord)

    def options(self, p):
        self.need(self.look(p) == "meniu", "nu are meniu")
        return self.case.ids(p)

    def one_meniu(self, p): return "\n".join([self.case.menu(p)] + ["%d %s" % row for row in enumerate(self.options(p))]) if self.look(p) == "meniu" else "-"

    def one_alege(self, p, what):
        names = self.options(p)
        self.need(what in names or what.isdigit() and int(what) < len(names), "nu e in meniu: " + " ".join(names))
        self.g.message = iter((self.slot(p, slot_party_coop_mnu_serial), names.index(what) if what in names else int(what)))
        self.g.run("coop_server_menu_pick", p)
        self.closes(p)

    def closes(self, p):
        """His client: the menu of a place is gone, so he says that he leaves the place (a prisoner of its cells too)."""
        place = self.g.player_slots[p, slot_player_coop_center]
        if place and self.look(p) in ("loc", "jaf", "captiv"): self.send(p, coop_ev_c2s_center_leave, place - 1, self.g.gold[self.troop(p)], self.g.gold[self.troop(p)], 0)

    def one_primeste(self, p, name): self.g.run("coop_fief_give", self.places[name], self.troop(p))

    def one_oaste(self, p, n): self.g.members.setdefault(self.party(p), []).append((ID_troops.trp_swadian_footman, int(n)))

    def one_sparge(self, p, name):
        self.need(self.on_map(p), "nu e pe harta")
        self.at[self.party(p)] = list(self.at[self.places[name]]); self.goal.pop(self.party(p), None)
        self.g.factions[self.g.parties[self.places[name], "faction"], slot_faction_prison_guard_troop] = ID_troops.trp_swadian_footman
        self.g.parties[self.party(p), slot_party_coop_mnu_target] = self.places[name] # the menu of the place was opened there
        self.g.run("coop_break_fight", p, self.party(p), self.places[name])
        self.need(self.slot(p, slot_party_coop_mnu_fight), "nu are cu cine lupta")

    def one_lupta(self, p):
        if self.look(p) != "meniu": self.one_intalneste(p)
        self.one_alege(p, "encounter_attack")

    def end(self, p, winner):
        """The scene server is over: its result, in the file and under the names the campaign reads."""
        g = self.g
        self.need(self.look(p) == "lupta", "nu e in lupta")
        meta = ID_parties.p_coop_player_00 + self.slot(p, slot_party_coop_battle) - 1
        bid, generation = g.parties[meta, slot_battle_meta_id], g.parties[meta, slot_battle_meta_generation]
        slot = meta - ID_parties.p_coop_player_00
        d = dict([t for t in self.battles if t.get("@battle_id") == bid][-1])
        joined = g.files.get("@coop_battle_%d" % slot, {}) # who stepped in later is only in the file of the battle
        if joined.get("@battle_id") == bid and joined.get("@num_parties", 0) > d["@num_parties"]: d = dict(joined)
        side = self.slot(p, slot_party_coop_battle_side)
        if winner != "el": side = 1 - side
        result = {"@battle_id": bid, "@generation": generation, "@winner": side, "@num_parties": d["@num_parties"],
                  "@world_id": g.parties[meta, slot_battle_meta_world_id], "@scene_slot": slot}
        for i in range(d["@num_parties"]):
            for k in ("id", "side", "n"): result["@p%d_%s" % (i, k)] = d["@p%d_%s" % (i, k)]
            for s in range(d["@p%d_n" % i]):
                troop, count = d["@p%d_s%d_t" % (i, s)], d["@p%d_s%d_c" % (i, s)]
                result["@p%d_s%d_t" % (i, s)] = troop
                if d["@p%d_side" % i] != side and troop not in g.heroes: result["@p%d_s%d_dead" % (i, s)] = count
        lost = sum(v for k, v in result.items() if k.endswith("_dead"))
        result["@total_enemy_defeated"] = result["@side%d_defeated" % (1 - side)] = lost
        g.files["@coop_battle_%d_g%d_res" % (slot, generation)] = result
        self.eid += 1
        g.run("coop_server_session_event", coop_ipc_cmd_ready, slot, bid, 0, generation, self.eid) # the scene was up, he has stopped waiting
        self.eid += 1
        g.run("coop_server_session_event", coop_ipc_cmd_end, slot, bid, side, generation, self.eid)
        self.need(not g.parties[meta, slot_battle_meta_active], "rezultatul nu a fost primit")

    def one_victorie(self, p): self.end(p, "el")
    def one_infrangere(self, p): self.end(p, "ceilalti")

    def one_inchide(self, p):
        self.need(self.look(p) == "dupa_lupta", "nu e dupa o lupta")
        self.send(p, coop_ev_c2s_post_battle_done)

    def one_ia(self, p):
        self.need(self.look(p) == "dupa_lupta", "nu e dupa o lupta")
        had, reward = self.things(p), (self.slot(p, slot_party_coop_reward_bid), self.slot(p, slot_party_coop_reward_generation))
        rows = self.g.files.get("@coop_pb_%d" % self.g.players[p][0], {}).get("@lt_n", 0)
        self.need(rows, "nu e prada")
        self.send(p, coop_ev_c2s_post_battle_loot, coop_loot_open, reward[0], reward[1], 0)
        self.g.now += coop_market_save_interval_ms
        self.send(p, coop_ev_c2s_post_battle_loot, coop_loot_result, reward[0], reward[1], 0)
        if self.things(p) > had + rows: raise Wrong("jucatorul %d a primit mai mult decat prada" % p)

    def one_arunca(self, p):
        self.need(self.look(p) in ("harta", "dupa_lupta", "fereastra"), "nu are inventarul la indemana")
        bag = [row for row in self.g.inventories[self.troop(p)][ek_food + 1:] if row[0] > 0]
        self.need(bag, "nu are obiecte")
        had = self.things(p)
        self.send(p, coop_ev_c2s_discard, 0, 1, *bag[-1])
        if self.things(p) != had - 1: raise Wrong("jucatorul %d arunca un obiect si il are tot" % p)

    def one_pleaca(self, p):
        self.ctrl.pop(p, None); self.goal.pop(self.party(p), None)
        self.gone[p] = self.g.players[p]
        self.g.run("coop_server_player_left", p); del self.g.players[p]

    def one_revine(self, p):
        g = self.g
        g.players[p] = self.gone.pop(p)
        g.run("coop_server_player_joined", p)
        for _ in range(60): self.frame() # his client loads the map
        g.player_slots[p, slot_player_coop_state] = coop_state_hello_ok


    # ---- a game at random
    def data(self):
        """Everything that changes, as it is now. back() puts it back in place, because the test classes hold on to the same objects."""
        kinds = (dict, list, set, int, float, str, tuple, type(None))
        return [dict((k, copy.deepcopy(v)) for k, v in vars(o).items() if isinstance(v, kinds) and k not in ("stubs", "blocks", "places", "battles")) for o in (self, self.g)]

    def back(self, data):
        for o, saved in zip((self, self.g), data):
            for k, v in saved.items():
                have = vars(o).get(k)
                if isinstance(have, dict) and isinstance(v, dict): have.clear(); have.update(copy.deepcopy(v))
                elif isinstance(have, list) and isinstance(v, list): have[:] = copy.deepcopy(v)
                else: setattr(o, k, copy.deepcopy(v))

    def owned(self, p):
        g = self.g
        return {"oameni": sorted(g.members.get(self.party(p), ())), "prizonieri": sorted(g.prisoners.get(self.party(p), ())), "aur": g.gold[self.troop(p)],
                "obiecte": sorted(tuple(row) for row in g.inventories[self.troop(p)] if row[0] > 0)}

    def check(self, line, before):
        """What holds after every command, whatever the rules of the game are."""
        g, words = self.g, line.split()
        for p in (1, 2):
            now, his = self.owned(p), words[0] == str(p)
            if now["aur"] < 0: raise Wrong("jucatorul %d are aur negativ" % p)
            if words[0] == "trec" or words[1] in ("click", "space", "ctrl", "fereastra", "pleaca", "revine", "inchide", "intra", "intalneste") or \
               (not his and words[1] in ("alege", "ia", "arunca")):
                for what in now:
                    if now[what] != before[p][what]: raise Wrong("jucatorul %d: %s s-au schimbat la '%s': %s, inainte %s" % (p, what, " ".join(words[:2]), now[what], before[p][what]))
        heroes = [t for where in (g.members, g.prisoners) for party, rows in where.items() if party in g.active_parties or party in (self.party(1), self.party(2)) for t, n in rows if t in g.heroes and n > 0]
        for t in set(heroes):
            if heroes.count(t) > 1: raise Wrong("eroul %d e in %d locuri" % (t, heroes.count(t)))
        for p in g.players:
            if (self.look(p) in ("meniu", "fereastra", "dupa_lupta") or self.slot(p, slot_party_coop_fresh)) and self.prey(p): raise Wrong("jucatorul %d poate fi atacat in %s" % (p, self.look(p)))
        saved = self.data()
        for p in sorted(g.players):
            if self.look(p) == "harta" and g.values["$g_coop_paused"] in (coop_time_paused, coop_time_stands):
                self.camp(p, 12, 0); self.frame(); self.frame()
                stands = self.speed == 1
                self.back(saved)
                if stands: raise Wrong("lumea sta si un click al jucatorului %d nu o porneste" % p)
            if self.look(p) == "meniu" and not self.way_out(p, 4): raise Wrong("jucatorul %d nu poate iesi din meniul %s" % (p, self.case.menu(p)))

    exits = {} # menu and its options: known to have a way out

    def way_out(self, p, deep):
        if self.look(p) != "meniu": return True
        key = (self.case.menu(p),) + tuple(self.case.ids(p))
        if key in Sim.exits: return True
        saved = self.data()
        try:
            for i in reversed(range(len(key) - 1)) if deep else ():
                self.one_alege(p, str(i))
                found = self.way_out(p, deep - 1)
                self.back(saved)
                if found: Sim.exits[key] = True; return True
        finally: self.back(saved)
        return False

    def choose(self, rnd):
        """A command that is valid now."""
        g, p = self.g, rnd.choice((1, 2))
        if rnd.random() < 0.25: return "trec %s" % rnd.choice(("0.1", "0.5", "1", "3"))
        where, its = self.look(p), []
        if where == "plecat": its = ["revine"]
        elif where == "meniu": its = ["alege %d" % i for i in range(len(self.case.ids(p)))] * 3
        elif where == "lupta": its = ["victorie", "victorie", "infrangere"]
        elif where == "dupa_lupta": its = ["ia", "arunca", "inchide", "inchide"]
        elif where == "fereastra": its = ["fereastra inchide"] * 3 + ["arunca"]
        elif where in ("harta", "jaf"):
            its = ["click %d %d" % (rnd.randrange(60), rnd.randrange(30))] * 4 + ["space", "space", "arunca", "fereastra I", "ctrl " + ("sus" if p in self.ctrl else "jos")]
            its += ["intra " + rnd.choice(sorted(self.places))] * 3 + ["intalneste"] * 2
        if where != "plecat": its.append("pleaca")
        return "%d %s" % (p, rnd.choice(its)) if its else "trec 1"


def broken(lines, stop=None):
    """(kind of the error, text, commands up to it): the list played with all checks. What is not valid any more is left out."""
    sim, done = Sim(), []
    rnd = lines if hasattr(lines, "random") else None
    for i in range(stop if rnd else len(lines)):
        line = sim.choose(rnd) if rnd else lines[i]
        before = dict((p, sim.owned(p)) for p in (1, 2))
        try: sim.do(line)
        except Cannot: continue
        except Wrong as e: return re.sub(r"\d+", "#", str(e).split(":")[0]), str(e), done + [line]
        except Exception as e: return "unealta " + type(e).__name__, "%s: %s" % (type(e).__name__, str(e)[:300]), done + [line]
        done.append(line)
        try: sim.check(line, before)
        except Wrong as e: return re.sub(r"\d+", "#", str(e).split(":")[0]), str(e), done
        except Exception as e: return "unealta " + type(e).__name__, "%s: %s" % (type(e).__name__, str(e)[:300]), done
    if rnd: print("state at the end: %08x" % zlib.crc32(("\n".join(done) + sim.all_stare()).encode())) # the same for the same seed


def shorten(lines, kind):
    """Leaves out pieces, large ones first, as long as the same error comes."""
    size = len(lines) // 2
    while size:
        at = 0
        while at < len(lines):
            found = broken(lines[:at] + lines[at + size:])
            if found and found[0] == kind: lines = found[2]
            else: at += size
        size //= 2
    return lines


def at_random(count, seed):
    found = broken(random.Random(seed), count)
    if not found: print("PASS %d random commands, seed %d" % (count, seed)); return 0
    print("FAIL seed %d, comanda %d: %s" % (seed, len(found[2]), found[1]))
    lines = shorten(found[2], found[0])
    print("\n".join(["# --random %d --seed %d: %s" % (count, seed, broken(lines)[1])] + lines))
    return 1


def play(lines, sim=None):
    """(number of the line, text) of the first thing that is wrong, or None."""
    sim = sim or Sim()
    for number, line in enumerate(lines, 1):
        try:
            text = sim.do(line)
            if text: print(text)
        except (Wrong, Cannot) as e: return number, "%s: %s" % (type(e).__name__, e)


def main(argv):
    if "--random" in argv: return at_random(int(argv[argv.index("--random") + 1]), int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 1)
    if argv:
        bad = 0
        for name in argv:
            found = play(open(name, encoding="utf-8").read().split("\n"))
            print("%s %s%s" % ("FAIL" if found else "ok", os.path.basename(name), ", linia %d: %s" % found if found else "")); bad |= bool(found)
        if not bad: print("PASS %d scenarios" % len(argv))
        return bad
    sim = Sim()
    for line in sys.stdin:
        found = play([line], sim)
        if found: print(found[1])


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
