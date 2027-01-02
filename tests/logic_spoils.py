"""The men of the reward: the server offers those not taken, takes back what still lies in the window and gives the difference. Men on top
of the offer are his own, left there. The compiled steps run in memory, no game is started. Runs in the box of run_all.sh."""
import itertools
import unittest

import header_common
from module_coop_constants import *
import ID_menus, ID_parties, ID_skills, ID_troops
import test_coop_phase_ab as campaign
from test_coop_phase_ab import op
from header_items import ek_food
from module_game_menus import game_menus

BID, GENERATION = 42, 7
PRIS, MEN, OWN, HERO = ID_troops.trp_looter, ID_troops.trp_swadian_militia, ID_troops.trp_swadian_recruit, ID_troops.trp_knight_1_1
TEMP = ID_parties.p_temp_party
MERCHANT, SWORD = ID_troops.trp_temp_troop, (5, 0, 0)
MENU = [m for m in game_menus if m[0] == "coop_post_battle"][0]


class World(unittest.TestCase):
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


class SpoilsTests(World):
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

    def test_an_answer_during_a_save_is_told_and_can_be_given_again(self):
        self.ask()
        self.server.parties[self.party, slot_party_coop_market_applied] = 1 # the save of the last change is not confirmed yet
        synced = []
        self.server.stubs["coop_server_send_party_sync"] = synced.append
        self.server.stubs["coop_market_confirm"] = lambda party: None
        self.close()
        self.assertEqual({}, self.have()[0]) # nothing was given
        self.assertEqual(1, len(self.notices)) # not in silence: "The campaign is saving. Try again in a moment."
        self.assertEqual([5], synced) # his party as the server has it
        self.server.parties[self.party, slot_party_coop_market_confirmed] = 1
        self.ask()
        self.close()
        self.assertTrue(self.have()[0])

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


class WindowTests(World):
    """The client: what it asks, what the window shows and what it says when it closes. The window is played by hand."""
    def setUp(self):
        World.setUp(self)
        server = self.server
        self.client = client = campaign.WarHost({})
        client.is_server, client.local_player, client.players[5] = False, 5, server.players[5]
        client.active_parties.add(self.party)
        client.heroes.add(HERO)
        client.members[self.party], client.prisoners[self.party] = [(self.actor, 1), (OWN, 5)], []
        client.values.update({"$g_coop_pb_open": 1, "$g_coop_reward_bid": BID, "$g_coop_reward_generation": GENERATION,
                              "$g_coop_my_party": self.party, "$g_coop_inv_known": 1})
        server.members[self.party] = [(self.actor, 1), (OWN, 5)]
        self.windows, self.log = [], []
        for name in ("coop_client_mirror_to_native", "coop_client_party_request", "coop_client_send_order"):
            client.stubs[name] = lambda *args: None
        client.stubs["coop_metric_write"] = lambda: self.log.append(client.strings[header_common.s59])
        client.stubs["game_get_upgrade_xp"] = lambda troop: client.values.__setitem__(header_common.reg0, 100)
        base = client.extra_op
        def extra(code, args, get, put):
            if code == op.change_screen_exchange_members: self.windows.append(get(args[1]))
            elif code == op.party_clear: client.members[get(args[0])], client.prisoners[get(args[0])] = [], []
            elif code == op.party_add_prisoners: client.prisoners[get(args[0])].append((get(args[1]), get(args[2])))
            elif code not in (op.party_set_flags, op.party_set_name, op.display_message, op.jump_to_menu,
                              op.party_stack_set_num_upgradeable): return base(code, args, get, put)
            return True
        client.early_op = extra

    def deliver(self):
        """Everything the client has said goes to the server, and its answers come back."""
        client, server = self.client, self.server
        server.skills = {(self.actor, ID_skills.skl_prisoner_management): 2}
        while client.sent:
            event, packet = client.sent.pop(0)
            values = [v for v, _ in packet][1:]
            server.now += coop_market_save_interval_ms
            server.message = iter(values)
            told = len(server.sent)
            if event == coop_ev_c2s_post_battle_pris: server.run("coop_server_recv_post_battle_pris", 5)
            else:
                server.message = iter([v for v, _ in packet]) # this one reads the pad itself
                server.run("coop_server_on_message", 5, event)
            for _, answer, reply in server.sent[told:]:
                client.message = iter([v for v, _ in reply][1:])
                if answer == coop_ev_s2c_spoils: client.run("coop_client_recv_spoils")
                if answer == coop_ev_s2c_market_result: client.run("coop_client_market_result")

    def choose(self):
        self.client.run("coop_client_spoils_drop")
        self.client.run("coop_client_spoils_ask", 1)
        self.deliver()

    def shut(self, pris=(), men=(), own=None, reported=True):
        """The player leaves these on the left, and the menu is entered again."""
        client = self.client
        client.prisoners[TEMP], client.members[TEMP] = list(pris), list(men)
        if own is not None: client.members[self.party] = [(self.actor, 1)] + own
        if reported: client.values["$g_coop_gar_wait"] = 2 # wse_window_opened
        client.run("coop_client_send_post_battle_pris")

    def results(self):
        return [p for e, p in self.client.sent if e == coop_ev_c2s_post_battle_pris and p[1][0] == coop_spoils_result]

    def test_without_his_things_the_window_comes_when_they_arrive(self):
        client, asked = self.client, []
        client.stubs["coop_client_trade_why"] = asked.append
        client.values["$g_coop_inv_known"] = 0
        self.choose()
        self.assertEqual([0], asked)
        self.assertNotEqual(1, client.values["$g_coop_gar_wait"])
        client.values["$g_coop_inv_known"] = 1
        client.run("coop_client_loot_stock", self.actor)
        self.deliver()
        self.assertEqual(1, client.values["$g_coop_gar_wait"]) # the window is open
        client.run("coop_client_loot_stock", self.actor)
        self.assertFalse(client.sent) # asked for once

    def test_the_rest_of_the_window_is_what_is_sent(self):
        self.choose()
        self.assertEqual(([(PRIS, 4)], [(MEN, 3)]), (self.client.prisoners[TEMP], self.client.members[TEMP]))
        self.assertEqual([1], self.windows)
        self.shut(pris=[(PRIS, 3)], men=[(MEN, 1)], own=[(OWN, 5), (MEN, 2)])
        self.assertEqual([0, coop_spoils_result, BID, GENERATION, 1, PRIS, 3, 1, MEN, 1, coop_spoils_end], [v for v, _ in self.results()[0]])
        self.assertEqual(([], []), (self.client.prisoners[TEMP], self.client.members[TEMP]))
        self.deliver()
        self.assertEqual(({PRIS: 1}, {self.actor: 1, OWN: 5, MEN: 2}), self.have())
        self.assertEqual(0, self.client.values["$g_coop_pb_has_pris"]) # what he left by choice stays there
        self.assertIn("closed left_prisoners=3 left_rescued=1", self.log[-1])
        self.client.run("coop_client_send_post_battle_pris") # the menu again: told once
        self.assertEqual([], self.client.sent)
        self.choose() # only the rest
        self.assertEqual(([(PRIS, 3)], [(MEN, 1)]), (self.client.prisoners[TEMP], self.client.members[TEMP]))
        self.shut(own=[(OWN, 5), (MEN, 3)])
        self.deliver()
        self.assertEqual(0, self.client.values["$g_coop_pb_has_pris"])
        self.choose()
        self.assertEqual(2, len(self.windows)) # nothing left, no window

    def test_a_window_that_never_opened_sends_nothing(self):
        self.choose()
        self.client.run("coop_client_send_post_battle_pris")
        self.assertEqual([], self.client.sent)
        self.client.run("coop_client_spoils_drop")
        self.assertEqual(0, self.client.values["$g_coop_gar_wait"])
        self.client.run("coop_client_send_post_battle_pris")
        self.assertEqual([], self.client.sent)

    def test_a_working_party_that_was_emptied_takes_nothing(self):
        self.choose()
        self.shut()
        self.assertEqual([], self.client.sent)
        self.assertIn("nothing sent", self.log[-1])

    def promoting(self, left, own):
        for world in (self.server, self.client):
            world.troop_upgrades[OWN, 0] = MEN
            world.stack_upgradeable[self.party, 1] = 5
        self.server.gold[self.actor] = 5000
        self.server.stubs["game_get_upgrade_xp"] = lambda troop: self.server.values.__setitem__(header_common.reg0, 100)
        self.choose()
        self.shut(men=left, own=own)
        self.assertEqual([coop_ev_c2s_party_upgrade, coop_ev_c2s_post_battle_pris], [e for e, _ in self.client.sent][:2])
        self.deliver()
        self.assertLess(self.server.gold[self.actor], 5000)
        return self.have()[1]

    def test_promoted_and_taken_in_the_same_window(self):
        self.assertEqual({self.actor: 1, OWN: 3, MEN: 5}, self.promoting([], [(OWN, 3), (MEN, 5)]))

    def test_promoted_and_left_on_the_field(self):
        self.assertEqual({self.actor: 1, OWN: 3}, self.promoting([(MEN, 5)], [(OWN, 3)]))




class UnseenWindowTests(World):
    """The client: the engine never reported the party window. The man he promoted still goes to the server."""
    setUp = WindowTests.__dict__["setUp"]
    deliver = WindowTests.__dict__["deliver"]

    def sync(self):
        self.server.stubs.pop("coop_server_send_party_sync", None)
        told = len(self.server.sent)
        self.server.run("coop_server_send_party_sync", 5)
        for _, event, packet in self.server.sent[told:]:
            if event == coop_ev_s2c_party_sync:
                self.client.message = iter([v for v, _ in packet])
                self.client.run("coop_client_on_message", event)

    def test_the_promotion_arrives_before_the_tavern(self):
        client, server = self.client, self.server
        for world in (server, client):
            world.troop_upgrades[OWN, 0] = MEN
            world.stack_upgradeable[self.party, 1] = 5
            world.gold[self.actor] = 5000
        server.stubs["game_get_upgrade_xp"] = lambda troop: server.values.__setitem__(header_common.reg0, 100)
        client.values["$g_coop_party_watch"] = 0
        self.sync()
        client.members[self.party] = [(self.actor, 1), (OWN, 3), (MEN, 2)] # the native window, never reported
        client.gold[self.actor] = 4000
        client.run("coop_client_req_scene", ID_parties.p_town_1, coop_scene_tavern)
        events = [e for e, _ in client.sent]
        self.assertIn(coop_ev_c2s_party_upgrade, events)
        self.assertLess(events.index(coop_ev_c2s_party_upgrade), events.index(coop_ev_c2s_enter_scene))
        client.sent[:] = [(e, p) for e, p in client.sent if e == coop_ev_c2s_party_upgrade]
        self.deliver()
        self.assertEqual({self.actor: 1, OWN: 3, MEN: 2}, self.have()[1])
        self.sync() # back from the scene
        self.assertEqual({self.actor: 1, OWN: 3, MEN: 2}, dict(client.members[self.party]))
        self.assertTrue(any("found=1 sent=1" in line for line in self.log), self.log)

    def test_dismissals_and_the_order_reach_the_server(self):
        client, server = self.client, self.server
        server.members[self.party] = [(self.actor, 1), (OWN, 5), (MEN, 4)]
        server.prisoners[self.party] = [(PRIS, 6)]
        client.gold[self.actor] = server.gold[self.actor] = 5000
        client.values["$g_coop_party_watch"] = 0
        self.sync()
        # The window nobody saw close: two recruits and one prisoner sent home, the militia moved up.
        client.members[self.party] = [(self.actor, 1), (MEN, 4), (OWN, 3)]
        client.prisoners[self.party] = [(PRIS, 5)]
        del client.stubs["coop_client_send_order"], client.sent[:]
        client.run("coop_client_party_late")
        self.deliver()
        self.assertEqual([(self.actor, 1), (MEN, 4), (OWN, 3)], server.members[self.party])
        self.assertEqual({PRIS: 5}, self.have()[0])

    def test_a_party_that_is_empty_for_a_moment_dismisses_nobody(self):
        client = self.client
        self.server.members[self.party] = [(self.actor, 1), (OWN, 20)]
        client.values["$g_coop_party_watch"] = 0
        self.sync()
        client.members[self.party] = []
        del client.sent[:]
        client.run("coop_client_party_late")
        self.assertNotIn(coop_ev_c2s_camp_action, [e for e, _ in client.sent])

    def test_no_greeting_on_any_connection(self):
        client, said = self.client, []
        base = client.early_op
        def early(code, args, get, put):
            if code == op.display_message: said.append(args[0])
            if code == op.multiplayer_cur_message_get_string: client.strings[args[0]] = next(client.message); return True
            if code == op.enable_party: return True
            return base(code, args, get, put)
        client.early_op = early
        for name in ("coop_camera_bind", "coop_link_client_log", "coop_client_language"):
            client.stubs[name] = lambda *a: None
        client.message = iter([0, coop_mod_version, coop_protocol_version, self.party, 0, 0, "en"])
        client.run("coop_client_on_message", coop_ev_s2c_welcome)
        self.assertFalse([text for text in said if "joined the campaign" in str(text)], said)



class ChainTests(World):
    """After a victory: the men, the loot, the map. The menu entry and its options run as compiled, the windows are played by hand."""
    def setUp(self):
        WindowTests.setUp(self)
        server, client = self.server, self.client
        self.reward = server.files["@coop_pb_11"]
        self.reward.update({"@lt_n": 1, "@lt_0_id": SWORD[0], "@lt_0_md": 0, "@lt_0_am": 0})
        for world in (server, client):
            for troop in (self.actor, MERCHANT):
                world.inventories[troop] = [[-1, 0, 0] for _ in range(20)]
        def send_inventory(player, troop):
            if troop == MERCHANT: self.stock = [list(x) for x in server.inventories[troop]]
        server.stubs["coop_server_send_inventory"] = send_inventory
        self.stock, self.jumps, self.screens = None, [], []
        base = client.early_op
        def extra(code, args, get, put):
            if code == op.jump_to_menu: self.jumps.append(get(args[0]))
            elif code == op.change_screen_map: self.screens.append("map")
            elif code == op.change_screen_loot: self.screens.append("loot")
            elif code == op.change_screen_exchange_members:
                self.screens.append("men")
                return base(code, args, get, put)
            else: return base(code, args, get, put)
            return True
        client.early_op = extra
        for name in ("coop_client_send_discards", "coop_client_send_trade"):
            client.stubs[name] = lambda *a: None
        client.stubs["coop_client_inv_sig"] = lambda troop: client.values.update({header_common.reg0: 1})
        client.values.update({"$nr_window": 0, "$nr_merchant": 0, "$g_coop_pb_has_pris": 1, "$g_coop_pb_has_loot": 1,
                              "$g_coop_pb_tried": 0, "$g_coop_pb_go": 0, "$g_coop_loot_state": 0, "$g_coop_pb_wait_loot": 0})
        self.enter()

    deliver_base = WindowTests.deliver
    shut_men = WindowTests.shut

    def block(self, ops):
        return self.client.execute(campaign.parse_block([(o,) if isinstance(o, int) else o for o in ops])[0], {}, ())

    def enter(self):
        self.block(MENU[4])

    def options(self):
        out = []
        for option in MENU[5]:
            if self.block(option[1]) is not False: out.append(option[0])
        return out

    def press(self, name="coop_pb_next"):
        self.assertIn(name, self.options())
        self.block([o for o in MENU[5] if o[0] == name][0][3])
        self.pump()

    def pump(self):
        """The messages both ways and the menu entered again, until nothing moves."""
        client, server = self.client, self.server
        server.skills = {(self.actor, ID_skills.skl_prisoner_management): 2}
        while client.sent or self.jumps or self.stock:
            if self.stock:
                client.inventories[MERCHANT], self.stock = self.stock, None
                client.run("coop_client_loot_stock", MERCHANT)
            elif client.sent:
                event, packet = client.sent.pop(0)
                server.message = iter([v for v, _ in packet][1:])
                server.now += coop_market_save_interval_ms
                told = len(server.sent)
                if event == coop_ev_c2s_post_battle_pris: server.run("coop_server_recv_post_battle_pris", 5)
                elif event == coop_ev_c2s_post_battle_loot: server.run("coop_server_recv_post_battle_loot", 5)
                elif event == coop_ev_c2s_post_battle_done: self.screens.append("done")
                for player, answer, reply in server.sent[told:]:
                    self.assertEqual(5, player) # nothing of one player reaches the other
                    client.message = iter([v for v, _ in reply][1:])
                    if answer == coop_ev_s2c_spoils: client.run("coop_client_recv_spoils")
                    if answer == coop_ev_s2c_market_result: client.run("coop_client_market_result")
            else:
                self.assertEqual(ID_menus.menu_coop_post_battle, self.jumps.pop(0))
                self.enter()

    def close_men(self, **kw):
        kw.setdefault("pris", [(PRIS, 4)])
        kw.setdefault("men", [(MEN, 3)])
        self.shut_men(**kw)
        self.enter()
        self.pump()

    def close_loot(self, *left):
        """The loot window closes with these left in it, and the menu is entered again."""
        client = self.client
        client.inventories[MERCHANT] = [list(x) for x in left] + [[-1, 0, 0]] * (20 - len(left))
        client.values.update({"$g_coop_loot_state": 3, "$nr_window": 7, "$nr_owner": self.actor})
        self.enter()
        self.pump()

    def fill_bag(self):
        self.server.inventories[self.actor] = [[9, 0, 0] for _ in range(20)]

    def test_one_window_after_the_other_and_nothing_taken(self):
        self.assertEqual((["coop_pb_next"], []), (self.options(), self.screens))
        self.press()
        self.assertEqual(["men"], self.screens)
        self.close_men()
        self.assertEqual(["men", "loot"], self.screens)
        self.close_loot(SWORD)
        self.assertEqual(["men", "loot", "map", "done"], self.screens)
        self.assertEqual(({}, {self.actor: 1, OWN: 5}), self.have())
        self.assertEqual((0, 0), (self.client.values["$nr_window"], self.client.values.get("$g_coop_window_stays", 0)))

    def test_only_the_loot(self):
        self.client.values["$g_coop_pb_has_pris"] = 0
        self.press()
        self.close_loot()
        self.assertEqual(["loot", "map", "done"], self.screens)

    def test_only_the_men(self):
        self.client.values["$g_coop_pb_has_loot"] = 0
        self.press()
        self.close_men()
        self.assertEqual(["men", "map", "done"], self.screens)

    def test_windows_with_nothing_to_show_are_passed_over(self):
        self.reward.update({"@pr_n": 0, "@rs_n": 0, "@lt_n": 0})
        self.press()
        self.assertEqual(["map", "done"], self.screens)

    def test_no_room_keeps_him_in_the_menu_and_continue_goes_on_from_there(self):
        self.client.values["$g_coop_pb_has_pris"] = 0
        self.fill_bag()
        self.server.heroes.add(self.actor)
        self.press()
        self.close_loot() # the window showed it as taken
        self.assertEqual(["loot"], self.screens)
        self.assertEqual(["coop_pb_next", "coop_pb_leave"], self.options())
        self.press()
        self.assertEqual(["loot", "loot"], self.screens)
        self.close_loot(SWORD)
        self.assertEqual(["loot", "loot", "map", "done"], self.screens)

    def test_a_server_that_is_saving_leaves_the_men_step_unfinished(self):
        self.press()
        self.server.parties[self.party, slot_party_coop_market_applied] = 3 # not confirmed yet
        self.server.stubs["coop_market_confirm"] = lambda party: None
        self.close_men(pris=[], men=[])
        self.assertEqual(["men"], self.screens)
        self.assertEqual(1, self.client.values["$g_coop_pb_has_pris"])
        self.server.parties[self.party, slot_party_coop_market_applied] = 0
        self.press()
        self.assertEqual(["men", "men"], self.screens)

    def test_a_server_that_never_answers_leaves_the_step_unfinished(self):
        self.press()
        self.shut_men()
        self.client.sent.clear() # the connection fell
        self.enter()
        self.assertEqual((1, 1), (self.client.values["$g_coop_pb_has_pris"], self.client.values["$g_coop_pb_has_loot"]))
        self.press()
        self.assertEqual(["men", "men"], self.screens)

    def test_leave_the_rest_behind(self):
        self.press()
        self.press("coop_pb_leave")
        self.assertEqual(["men", "map", "done"], self.screens)
        self.assertEqual(0, self.client.values["$g_coop_pb_open"])


if __name__ == "__main__":
    unittest.main()
