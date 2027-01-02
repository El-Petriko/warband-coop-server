"""L16: an order of the player counts at once, and who has won stays on the field until he presses Tab. The compiled steps of the scripts
run in memory, no game is started. Runs in the box of run_all.sh, which puts test_coop_phase_ab.py beside the module."""
import unittest

import header_common
from header_common import reg0
from header_mission_templates import mordr_charge, mordr_follow, mordr_hold
from module_coop_constants import *
import test_coop_phase_ab as campaign
from test_coop_phase_ab import op

ORDER = coop_ev_btl_c2s_engine_order


class Field(campaign.BattleReturnTests):
    def setUp(self):
        campaign.BattleReturnTests.setUp(self)
        scene, self.moves, self.logs = self.scene, {}, []
        scene.stubs["coop_server_log"] = lambda: self.logs.append(scene.strings[header_common.s60])
        for name in ("coop_btl_go_idle", "coop_btl_send_agents", "coop_btl_end_trace", "coop_btl_place", "coop_btl_obey"): scene.stubs[name] = lambda *a: None
        base = scene.extra_op
        def extra(code, args, get, put):
            if code == op.team_get_movement_order: put(args[0], self.moves.get((get(args[1]), get(args[2])), mordr_charge))
            elif code == op.team_give_order: self.moves[get(args[0]), get(args[1])] = get(args[2])
            elif code == op.agent_get_class: put(args[0], 0)
            elif code in (op.agent_force_rethink, op.agent_clear_scripted_mode): pass
            elif code == op.agent_set_group: scene.agents[get(args[0])]["group"] = get(args[1])
            elif code == op.store_shl: put(args[0], get(args[1]) << get(args[2]))
            elif code == op.team_get_order_position: pass
            elif code in (op.position_get_x, op.position_get_y) and get(args[1]) == 57: put(args[0], 0)
            else: return base(code, args, get, put)
            return True
        scene.extra_op = extra


for name in dir(Field): # the tests of the class whose battle we borrow run in their own place
    if name.startswith("test"): setattr(Field, name, None)


class OrderTests(Field):
    def may_march(self, agent):
        self.scene.run("coop_btl_may_march", agent)
        return self.scene.values[reg0]

    def test_the_server_hears_the_order_of_the_engine_without_our_message(self):
        scene = self.scene
        scene.agents[100]["group"] = 5
        self.assertEqual(1, self.may_march(100)) # nothing said: he is led to the enemy
        self.moves[5, 0] = mordr_hold # the engine applies the keys and runs ti_on_order_issued in the same frame
        scene.run("coop_btl_engine_heard", mordr_hold, 5)
        self.assertEqual(0, self.may_march(100))
        scene.run("coop_btl_first_order", 5) # does not take it back
        self.assertEqual(mordr_hold, self.moves[5, 0])
        self.assertTrue([line for line in self.logs if "IZ-EMIR-MOTOR" in line])
        self.moves[5, 0] = mordr_charge
        scene.run("coop_btl_engine_heard", mordr_charge, 5)
        self.assertEqual(1, self.may_march(100))

    def settled(self):
        """Player 5 leads man 100, and the first seconds of his body are over."""
        scene = self.scene
        scene.agents[100]["group"] = 5
        scene.values["$g_coop_btl_state"], scene.values["$g_coop_btl_mode"], scene.values["$g_coop_btl_fight_ms"] = 1, 0, scene.now
        scene.run("coop_btl_flag_tick")
        scene.now += coop_first_order_ms
        scene.run("coop_btl_flag_tick")

    def flags(self):
        return [line for line in self.logs if "IZ-STEAG" in line]

    def test_a_flag_the_server_was_never_told_of_holds_the_men(self):
        self.settled()
        self.moves[5, 0] = mordr_hold # the engine put the flag down: no trigger, no message
        self.scene.run("coop_btl_flag_tick")
        self.scene.run("coop_btl_flag_tick")
        self.assertEqual(0, self.may_march(100))
        self.assertEqual(mordr_hold, self.moves[5, 0])
        self.assertEqual(1, len(self.flags()))

    def test_the_hold_of_the_engine_at_the_entry_does_not_stop_the_men(self):
        scene = self.scene
        scene.agents[100]["group"] = 5
        scene.values["$g_coop_btl_state"], scene.values["$g_coop_btl_mode"], scene.values["$g_coop_btl_fight_ms"] = 1, 0, scene.now
        for _ in range(3):
            self.moves[5, 0] = mordr_hold
            scene.run("coop_btl_flag_tick")
            scene.now += coop_first_order_ms // 2
        self.assertEqual(mordr_charge, self.moves[5, 0])
        self.assertEqual(1, self.may_march(100))
        self.assertEqual([], self.flags())

    def test_the_message_of_the_flag_counts_in_the_first_seconds_and_frees_who_marches(self):
        scene = self.scene
        scene.agents[100]["group"] = 5
        scene.agents[100][slot_agent_coop_rush] = 1
        scene.values["$g_coop_btl_state"] = 1
        self.moves[5, 0] = mordr_hold
        scene.message = iter([0, coop_ord_flag, 511])
        scene.run("coop_battle_server_on_message", 5, ORDER)
        self.assertEqual(0, self.may_march(100))
        self.assertEqual(0, scene.agents[100][slot_agent_coop_rush])
        self.assertEqual(0, scene.player_slots[5, slot_player_coop_btl_said + 1]) # class 1 was not on hold
        scene.run("coop_btl_first_order", 5)
        self.assertEqual(mordr_hold, self.moves[5, 0])
        self.assertEqual(1, len(self.flags()))

    def test_the_client_tells_once_that_the_flag_is_down(self):
        scene, flag = self.scene, [True]
        sent, scene.stubs["coop_panel_note"] = [], lambda *a: sent.append(a)
        scene.stubs["coop_client_key_line"] = lambda *a: None
        def early(code, args, get, put):
            if code == op.order_flag_is_active: return flag[0]
            return True if code in (op.multiplayer_message_init, op.multiplayer_message_put_int,
                                    op.multiplayer_send_composite_message_to_server) else None
        scene.early_op = early
        scene.values.update({"$g_coop_cur_battle_mode": 0, "$g_coop_ord_mask": 511, "$g_coop_key_flag": 0, "$g_coop_key_menu": 0})
        scene.run("coop_client_flag_trace")
        flag[0] = False
        scene.run("coop_client_flag_trace")
        scene.run("coop_client_flag_trace")
        self.assertEqual([(mordr_hold, 511)], sent)
        flag[0] = True; scene.run("coop_client_flag_trace")
        flag[0] = False; scene.now += 60000; scene.run("coop_client_flag_trace") # left over from the battle before
        self.assertEqual(1, len(sent))

    def test_only_the_classes_that_the_engine_moved_and_only_players(self):
        scene = self.scene
        self.moves.update({(5, 0): mordr_follow, (5, 1): mordr_hold})
        scene.run("coop_btl_engine_heard", mordr_follow, 5)
        said = [scene.player_slots[5, slot_player_coop_btl_said + k] for k in range(3)]
        self.assertEqual([mordr_follow + 1, 0, 0], said)
        scene.run("coop_btl_engine_heard", mordr_follow, 100) # a man of his, not he
        self.assertEqual([mordr_follow + 1, 0, 0], [scene.player_slots[5, slot_player_coop_btl_said + k] for k in range(3)])

    def test_what_comes_from_the_client_is_in_the_log_even_when_it_is_refused(self):
        self.scene.values["$g_coop_btl_state"] = 2
        self.scene.message = iter([0, mordr_hold, 511])
        self.scene.run("coop_battle_server_on_message", 5, ORDER)
        self.assertTrue([line for line in self.logs if "IZ-EMIR-ALINDI" in line])


class SwingTests(Field):
    def test_every_blow_leaves_two_lines(self):
        scene, self.lines, act = self.scene, [], [0]
        scene.stubs["coop_btl_nearest_foe"] = lambda agent: scene.values.update({reg0: 200, header_common.reg1: 140})
        scene.stubs["coop_metric_write"] = lambda: None
        scene.early_op = lambda code, args, get, put: (put(args[0], act[0]), True)[1] if code == op.agent_get_attack_action else (
            True if code in (op.agent_get_look_position, op.position_transform_position_to_local) else None)
        for act[0] in (0, 1, 2, 2, 2, 6, 0): scene.run("coop_swing_look", 5)
        self.assertEqual(2, len(self.logs))
        for act[0] in (2, 2, 3):
            scene.run("coop_swing_look", 5)
            if act[0] == 2: scene.run("coop_swing_hit", 5, 200, 17)
        hits = [line for line in self.logs if "[COOP-HIT]" in line]
        self.assertEqual(2, len(hits))
        self.assertRegex(hits[0], r"ms=\S+ atacator=\S+ victima=\S+ damage=")
        self.assertEqual(6, len(self.logs))
        self.assertEqual(201, scene.agents[5][slot_agent_coop_swing_hit])


class VictoryTests(Field):
    def win(self):
        for agent in (200, 201): self.scene.agents[agent]["alive"] = False
        for key in list(self.scene.dictionaries[1]):
            if key.startswith("@p1_") and key.endswith("_rem"): self.scene.dictionaries[1][key] = 0
        self.scene.run("coop_btl_check_end")

    def returns(self, player):
        """The third number of every return message he got: 1 = later."""
        return [[v[0] if isinstance(v, tuple) else v for v in packet][3] for who, event, packet in self.scene.sent
                if who == player and event == coop_ev_btl_s2c_return]

    def later(self, ms):
        self.scene.now += ms
        self.scene.run("coop_btl_check_end")
        return self.scene.values["$g_coop_btl_state"]

    def test_each_one_leaves_with_his_own_tab(self):
        self.win()
        self.assertEqual(2, self.scene.values["$g_coop_btl_state"]) # the result is out at once
        self.assertEqual(([1], [1]), (self.returns(5), self.returns(6)))
        self.assertEqual(2, self.later(60000))
        self.tab(5)
        self.assertEqual(([1, 0], [1]), (self.returns(5), self.returns(6)))
        self.tab(5) # twice is once: he is on his way, what comes now is the old message
        del self.scene.players[5]
        self.assertEqual(2, self.later(60000))
        self.tab(6)
        self.assertEqual([1, 0], self.returns(6))
        self.assertEqual(2, self.later(1000))
        self.assertEqual(0, self.later(600))
        self.assertTrue([line for line in self.logs if "CIKIS" in line] and [line for line in self.logs if "TEMIZLIK" in line])

    def test_after_three_minutes_everybody_goes(self):
        self.win()
        self.later(coop_btl_stay_ms - coop_btl_stay_warn_ms)
        self.assertEqual({5, 6}, {who for who, event, _ in self.scene.sent if event == coop_ev_btl_s2c_notice})
        self.assertEqual([1], self.returns(5))
        self.later(coop_btl_stay_warn_ms)
        self.assertEqual(([1, 0], [1, 0]), (self.returns(5), self.returns(6)))
        self.assertEqual(0, self.later(1600))

    def test_a_lost_connection_does_not_hold_the_scene(self):
        self.win()
        self.tab(6); del self.scene.players[6]
        self.scene.run("coop_btl_winner_leaves", 5, 3); del self.scene.players[5]
        self.assertEqual(0, self.later(100))

    def test_who_has_lost_goes_at_once(self):
        for agent in list(self.scene.agents):
            if self.scene.agents[agent]["team"] == 0: self.scene.agents[agent]["alive"] = False
        for key in list(self.scene.dictionaries[1]):
            if key.endswith("_rem") and not key.startswith("@p1_"): self.scene.dictionaries[1][key] = 0
        self.scene.run("coop_btl_check_end")
        self.assertEqual(([0], [0]), (self.returns(5), self.returns(6)))
        self.assertEqual(0, self.later(1600))


class AbsentTests(Field):
    def test_the_party_of_who_is_still_on_the_field_cannot_be_met(self):
        world, gone = self.world, []
        def early(code, args, get, put):
            if code == op.disable_party: gone.append(get(args[0])); world.active_parties.discard(get(args[0]))
            elif code == op.party_get_attached_to: put(args[0], -1)
            else: return None
            return True
        world.early_op = early
        world.run("coop_server_absent_parties")
        self.assertEqual([], gone) # in the battle: it stands on the map, a friend may join
        for party in (self.mine, self.friend): world.parties[party, slot_party_coop_battle] = 0
        world.parties[self.friend, slot_party_coop_player] = 3 # he is back
        world.run("coop_server_absent_parties"); world.run("coop_server_absent_parties")
        self.assertEqual([self.mine], gone)


class BornTests(Field):
    def test_a_body_made_later_gets_health_and_baggage_once(self): # v54d of Warband Together
        scene, done = self.scene, []
        scene.stubs["coop_hero_born"] = lambda d, kind, uid, agent: done.append(("health", uid, agent))
        scene.stubs["coop_btl_bag_place"] = lambda player: done.append(("bag", player))
        scene.stubs["coop_btl_outside"] = lambda row, n: scene.values.update({reg0: 0})
        base = scene.extra_op
        scene.extra_op = lambda code, args, get, put: True if code == op.agent_set_team else base(code, args, get, put)
        scene.run("coop_btl_player_born", 5, 5)
        self.assertEqual([("health", 11, 5), ("bag", 5)], done)
        self.assertEqual(1, scene.agents[5][slot_agent_coop_born])


del Field
class ChargeTests(unittest.TestCase):
    def test_on_charge_each_man_of_a_player_goes_to_his_own_nearest_enemy(self):
        war = campaign.WarSceneTests("test_both_sides_stand_ready_and_parties_share_the_field")
        scene = war.scene([(0, 11, [(war.FOOT, 1)]), (1, 0, [(war.FOOT, 1)])], btl_had_player=1)
        scene.players[5] = (11, -1, -1)
        # the middle of the two enemies is 2.5 m from him, each of them is over 30 m away (places in cm)
        for agent, side, at in ((101, 0, (0, 0)), (201, 1, (-4000, 0)), (202, 1, (3500, 0))):
            scene.agents[agent] = {"alive": True, "team": side, "troop": war.FOOT, "group": 5 if side == 0 else -1}
            scene.where[agent] = at
        scene.run("coop_btl_advance_tick")
        self.assertEqual((3500, 0), scene.goals.get(101))

    def test_a_charging_man_is_led_until_he_can_strike(self):
        # seen in play: let go at 16-25 m, the engine left them standing there
        for far, wanted in ((2000, (2000, 0)), (400, None)):
            war = campaign.WarSceneTests("test_both_sides_stand_ready_and_parties_share_the_field")
            scene = war.scene([(0, 11, [(war.FOOT, 1)]), (1, 0, [(war.FOOT, 1)])], btl_had_player=1)
            scene.players[5] = (11, -1, -1)
            for agent, side, at in ((101, 0, (0, 0)), (201, 1, (far, 0))):
                scene.agents[agent] = {"alive": True, "team": side, "troop": war.FOOT, "group": 5 if side == 0 else -1}
                scene.where[agent] = at
            scene.run("coop_btl_advance_tick")
            self.assertEqual(wanted, scene.goals.get(101), far)


class ObeyTests(unittest.TestCase):
    """The engine reports "hold" and the men walk on: the places come from us, in the same moment as the order."""
    def setUp(self):
        war = campaign.WarSceneTests("test_both_sides_stand_ready_and_parties_share_the_field")
        self.scene = scene = war.scene([(0, 11, [(war.FOOT, 1)]), (1, 0, [(war.FOOT, 1)])], btl_had_player=1)
        scene.players[5] = (11, -1, -1)
        scene.stubs["cf_coop_order_owner"] = lambda player: None
        scene.stubs["coop_btl_let_go"] = lambda player, mask: None
        rows = [(50, 0, war.FOOT, (1000, 1000)), (101, 0, war.FOOT, (0, 0)), (102, 0, war.FOOT, (200, 0)), (103, 0, war.BOW, (400, 0)),
                (201, 1, war.FOOT, (0, 25000))]
        for agent, side, troop, at in rows:
            scene.agents[agent] = {"alive": True, "team": side, "troop": troop, "group": 5 if agent > 100 and side == 0 else -1}
            scene.where[agent] = at
        scene.agents[50]["player"] = 5
        flag, base = (3000, 2000), scene.extra_op
        self.engine = {}
        def extra(code, args, get, put):
            if code == op.team_get_movement_order: put(args[0], self.engine.get(get(args[2]), mordr_charge))
            elif code == op.team_give_order: self.engine[get(args[1])] = get(args[2])
            elif code == op.team_get_order_position:
                base(op.init_position, (args[0],), get, put)
                base(op.position_set_x, (args[0], flag[0]), get, put); base(op.position_set_y, (args[0], flag[1]), get, put)
            elif code == op.player_get_agent_id: put(args[0], 50 if get(args[1]) == 5 else -1)
            elif code == op.position_get_rotation_around_z: put(args[0], 0)
            elif code == op.position_rotate_z: pass
            elif code == op.agent_get_ammo: put(args[0], 20)
            elif code == op.store_shl: put(args[0], get(args[1]) << get(args[2]))
            else: return base(code, args, get, put)
            return True
        scene.extra_op = extra

    def near(self, agent, x, y):
        goal = self.scene.goals.get(agent)
        self.assertIsNotNone(goal, agent)
        self.assertLess(((goal[0] - x) ** 2 + (goal[1] - y) ** 2) ** .5, 1100, (agent, goal))

    def test_the_flag_the_own_place_and_a_single_body(self):
        scene = self.scene
        self.engine.update({0: mordr_hold, 1: mordr_hold})
        scene.run("coop_btl_flag", 5, 511)
        for agent in (101, 102, 103): self.near(agent, 3000, 2000) # at once, no tick between
        self.assertNotEqual(scene.goals[101], scene.goals[102])
        scene.run("coop_btl_advance_tick") # does not take it away
        self.near(101, 3000, 2000)
        scene.run("coop_btl_engine_order", 5, mordr_hold, 1) # F1 F1, only the infantry
        self.near(101, 1000, 1000); self.near(103, 3000, 2000)
        scene.run("coop_btl_engine_order", 5, mordr_follow, 511)
        scene.where[50] = (9000, 9000)
        scene.run("coop_btl_obey_tick")
        for agent in (101, 103): self.near(agent, 9000, 9000)
        scene.run("coop_btl_engine_order", 5, mordr_charge, 511)
        scene.run("coop_btl_advance_tick")
        self.assertEqual((0, 25000), scene.goals[101])

    def test_who_holds_fights_what_comes_and_returns(self):
        scene = self.scene
        scene.run("coop_btl_engine_order", 5, mordr_hold, 511)
        scene.where[101], scene.where[201] = scene.goals[101], (600, 1300)
        scene.run("coop_btl_obey_tick")
        self.assertNotIn(101, scene.goals) # free to fight
        scene.where[101], scene.where[201] = (1000, 4000), (1000, 4500) # he ran after him
        scene.run("coop_btl_obey_tick")
        self.near(101, 1000, 1000)


if __name__ == "__main__":
    unittest.main()
