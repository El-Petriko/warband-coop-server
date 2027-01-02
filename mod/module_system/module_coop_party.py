# -*- coding: utf-8 -*-
# The exchange window of a garrison, as in Native. The engine lets a player promote his own men in it, moves prisoners
# as well and stops at the limits of a party with pf_limit_members (client exe, mbParty::getStackForTroop). Player
# parties do not carry that flag: until v41f the window let a full party take 271 men and the server sent them back.
from header_common import *
from header_operations import *
from header_parties import *
from module_constants import *
from module_coop_constants import *

_T = "trp_temp_array_a"
_put = lambda value, bits: (multiplayer_message_put_int, coop_msg_reg, value, bits)


def _slot(name, base, unit):
  return (store_add, name, base, unit)


def _head(first):
  return [(multiplayer_message_init, coop_msg_reg), _put(0, coop_bits_wse2_pad), _put("$g_coop_gar_center", coop_bits_troop), _put(first, coop_bits_stacks)]


# Wounded of one kind in a party. OUTPUT: var
def _wounded(var, party, unit):
  return [(assign, var, 0), (party_get_num_companion_stacks, ":ws", party),
    (try_for_range, ":w", 0, ":ws"),
      (party_stack_get_troop_id, ":wt", party, ":w"), (eq, ":wt", unit),
      (party_stack_get_num_wounded, ":wc", party, ":w"), (val_add, var, ":wc"),
    (try_end)]


# The exchange in messages of at most 63 kinds of soldiers and 40 of prisoners (Warband Together v53), into the garrison
# first. What is written down is taken off the list, the next message goes on behind it.
def _soldiers(into, out, cells):
  rows = lambda act: [i for way, base in ((0, into), (1, out)) if base for i in [
    (try_for_range, ":unit", soldiers_begin, soldiers_end),
      (lt, ":n", 63), (store_add, ":s", base, ":unit"), (troop_get_slot, ":count", _T, ":s"), (gt, ":count", 0),
      (val_add, ":n", 1)] + act(way) + [(try_end),]]
  prisoners = lambda act: [
    (try_for_range, ":unit", soldiers_begin, active_npcs_end),
      (lt, ":np", 40), _slot(":s", coop_gar_cells, ":unit"), (troop_get_slot, ":count", _T, ":s"), (neq, ":count", 0),
      (val_add, ":np", 1)] + act + [(try_end),] if cells else []
  write = lambda way: [
    # The wounded who went with them: what the window shows.
    (store_add, ":s2", coop_gar_hurt, ":unit"), (troop_get_slot, ":hurt", _T, ":s2"),
    ] + ([(val_mul, ":hurt", -1)] if way else []) + [(val_clamp, ":hurt", 0, 1024), (val_min, ":hurt", ":count"),
    (troop_set_slot, _T, ":s", 0), (val_min, ":count", 1023),
    _put(":unit", coop_bits_troop), _put(way, 1), _put(":count", coop_bits_count), _put(":hurt", coop_bits_count)]
  write_cell = [
    (troop_set_slot, _T, ":s", 0), (assign, ":way", 0),
    (try_begin), (lt, ":count", 0), (assign, ":way", 1), (val_mul, ":count", -1), (try_end),
    (val_min, ":count", 1023),
    _put(":unit", coop_bits_troop), _put(":way", 1), _put(":count", coop_bits_count)]
  return ([(try_for_range, ":unused_message", 0, 8),
             (assign, ":n", 0), (assign, ":np", 0)] + rows(lambda way: []) + prisoners([]) +
            [(this_or_next|gt, ":n", 0), (gt, ":np", 0)] + _head(":n") +
            [(assign, ":n", 0)] + rows(write) + [_put(":np", 6), (assign, ":np", 0)] + prisoners(write_cell) +
            [(multiplayer_send_composite_message_to_server, coop_ev_c2s_garrison_sync, coop_msg_reg),
           (try_end)])


# What moved between the window and his own party: in/out/later of every soldier, and his picture of the own party follows.
_moved = [
      (try_for_range, ":unit", soldiers_begin, soldiers_end),
        _slot(":s", coop_gar_base, ":unit"), (troop_get_slot, ":was", _T, ":s"),
        (party_count_members_of_type, ":now", "p_temp_party", ":unit"),
        (troop_set_slot, _T, ":s", ":now"), # told once
        (store_sub, ":in", ":now", ":was"), (store_sub, ":out", ":was", ":now"),
        _slot(":s", coop_gar_hurt_base, ":unit"), (troop_get_slot, ":hurt_was", _T, ":s"),
  ] + _wounded(":hurt_now", "p_temp_party", ":unit") + [
        (troop_set_slot, _T, ":s", ":hurt_now"),
        (val_sub, ":hurt_now", ":hurt_was"), _slot(":s", coop_gar_hurt, ":unit"), (troop_set_slot, _T, ":s", ":hurt_now"),
        (val_max, ":in", 0), (val_max, ":out", 0),
        (assign, ":later", 0),
        (try_begin),
          (eq, "$g_coop_gar_own", 1),
          (store_add, ":own_slot", 2100, ":unit"), (troop_get_slot, ":own", ":actor", ":own_slot"),
          (try_begin), (gt, ":in", ":own"), (store_sub, ":later", ":in", ":own"), (try_end),
          (val_add, ":own", ":out"), (val_sub, ":own", ":in"), (troop_set_slot, ":actor", ":own_slot", ":own"),
          (gt, ":out", 0),
          _slot(":s", coop_gar_ready, ":unit"), (troop_get_slot, ":ready", _T, ":s"), (val_min, ":ready", ":out"),
          (store_mul, ":s", ":unit", 3), (val_add, ":s", 6000),
          (troop_get_slot, ":count", ":actor", ":s"), (val_add, ":count", ":ready"), (troop_set_slot, ":actor", ":s", ":count"),
        (try_end),
        _slot(":s", coop_gar_in, ":unit"), (troop_set_slot, _T, ":s", ":in"),
        _slot(":s", coop_gar_out, ":unit"), (troop_set_slot, _T, ":s", ":out"),
        _slot(":s", coop_gar_later, ":unit"), (troop_set_slot, _T, ":s", ":later"),
        (val_add, ":changed", ":in"), (val_add, ":changed", ":out"),
      (try_end),
]

# The promotions that explain his own party, for _promote.
_solve = [
      (try_begin),
        (eq, "$g_coop_gar_own", 1),
        (assign, "$nr_party", "$g_coop_my_party"),
        (call_script, "script_coop_roster_solve", ":actor"),
        (try_begin),
          (eq, reg0, 1), (assign, ":moves", reg1),
        (else_try),
          (eq, "$cheat_mode", 1), (assign, ":cheat", 1), # v47: Ctrl+X in the window
        (else_try),
          (display_message, "@Party changes could not be matched to a single Native upgrade path. Upgrade or dismiss separately."),
        (try_end),
        (assign, "$g_coop_gar_own", 0), (assign, ":own_known", 1),
      (try_end),
]


# Sends the promotions. `old` corrects the size of the stack to what the server has when the message arrives.
def _promote(old):
  return [
      (try_for_range, ":move", 0, ":moves"),
        (store_mul, ":s", ":move", 4), (val_add, ":s", 6500), # _nr_roster_moves
        (troop_get_slot, ":unit", ":actor", ":s"),
        (val_add, ":s", 1), (troop_get_slot, ":branch", ":actor", ":s"),
        (val_add, ":s", 1), (troop_get_slot, ":gain", ":actor", ":s"),
        (val_add, ":s", 1), (troop_get_slot, ":old", ":actor", ":s"),
  ] + old + [
        (store_add, ":batches", ":gain", 254), (val_div, ":batches", 255),
        (try_for_range, ":unused", 0, ":batches"),
          (assign, ":count", ":gain"), (val_min, ":count", 255),
          (call_script, "script_nr_promote_count", ":unit", ":branch", ":old", ":count"),
          (val_sub, ":old", ":count"), (val_sub, ":gain", ":count"),
        (try_end),
      (try_end),
  ]


# Client. The window is closed: what moved, and whom he promoted in it. One message with the exchange, then the
# promotions, then the men he promoted first and put into the garrison afterwards.
coop_garrison_sync = ("coop_client_send_garrison_sync", [
    (call_script, "script_coop_client_gar_limit", 0),
    (try_begin),
      (multiplayer_is_campaign), (neg|multiplayer_is_server),
      (gt, "$g_coop_gar_center", 0),
      (multiplayer_get_my_player, ":me"), (player_get_troop_id, ":actor", ":me"), (gt, ":actor", 0),
      (assign, ":lost", 0),
      (try_begin), (eq, "$g_coop_gar_own", 1), (call_script, "script_coop_client_garrison_lost", ":actor"), (assign, ":lost", reg0), (try_end),
      (try_begin),
        (eq, ":lost", 1), (assign, "$g_coop_gar_own", 0),
        (display_message, "@Garrison transfer rejected because the roster changed. Open the garrison again."),
      (try_end),
      (eq, ":lost", 0),
      (assign, ":changed", 0), (assign, ":moves", 0), (assign, ":cheat", 0), (assign, ":own_known", 0),
  ] + _moved + _solve + [
      # Without promotions there is nothing to wait for.
      (assign, ":waiting", 0),
      (try_for_range, ":unit", soldiers_begin, soldiers_end),
        _slot(":s", coop_gar_later, ":unit"),
        (try_begin), (eq, ":moves", 0), (eq, ":cheat", 0), (troop_set_slot, _T, ":s", 0), (try_end),
        (troop_get_slot, ":later", _T, ":s"), (gt, ":later", 0),
        (val_add, ":waiting", ":later"),
        _slot(":s", coop_gar_in, ":unit"), (troop_get_slot, ":in", _T, ":s"), (val_sub, ":in", ":later"), (troop_set_slot, _T, ":s", ":in"),
      (try_end),
      # Prisoners. The slot of each one now holds the difference.
      (try_for_range, ":unit", soldiers_begin, active_npcs_end),
        _slot(":s", coop_gar_cells, ":unit"), (troop_get_slot, ":was", _T, ":s"),
        (party_count_prisoners_of_type, ":now", "p_temp_party", ":unit"),
        (store_sub, ":count", ":now", ":was"),
        (troop_set_slot, _T, ":s", ":count"),
      (try_end),
  ] + _soldiers(coop_gar_in, coop_gar_out, True) + [
      (try_for_range, ":unit", soldiers_begin, active_npcs_end), # told once as well
        (party_count_prisoners_of_type, ":now", "p_temp_party", ":unit"),
        _slot(":s", coop_gar_cells, ":unit"), (troop_set_slot, _T, ":s", ":now"),
      (try_end),
  ] + _promote([
        _slot(":s", coop_gar_later, ":unit"), (troop_get_slot, ":later", _T, ":s"), (val_add, ":old", ":later"),
  ]) + [
      (try_begin), (eq, ":cheat", 1), (call_script, "script_coop_client_cheat_roster", 1), (try_end),
      (try_begin),
        (gt, ":waiting", 0),
        (try_for_range, ":unit", soldiers_begin, soldiers_end), # promoted men are healthy
          _slot(":s", coop_gar_hurt, ":unit"), (troop_set_slot, _T, ":s", 0),
        (try_end),
  ] + _soldiers(coop_gar_later, 0, False) + [
      (try_end),
      # v47: both lists stand as he arranged them.
      (try_begin), (eq, ":own_known", 1), (call_script, "script_coop_client_send_order", ":actor"), (try_end),
      (call_script, "script_coop_client_garrison_order", 1),
    (try_end),
    (try_begin),
      (eq, "$g_coop_gar_center", coop_gar_spoils),
      (assign, "$g_coop_gar_center", 0),
      (call_script, "script_coop_client_spoils_closed"),
    (try_end),
  ])


coop_party_scripts = [
  # The character whose limits count: the one of this game, on the server the one whose menu or talk runs.
  ("coop_own_troop", [
    (assign, ":troop", "trp_player"),
    (try_begin),
      (multiplayer_is_campaign),
      (assign, ":own", -1),
      (try_begin),
        (multiplayer_is_server), (assign, ":own", "$g_coop_dlg_pt"),
      (else_try),
        (multiplayer_get_my_player, ":me"), (ge, ":me", 0), (player_get_troop_id, ":own", ":me"),
      (try_end),
      (store_add, ":end", "trp_coop_player_00", coop_max_players),
      (is_between, ":own", "trp_coop_player_00", ":end"),
      (assign, ":troop", ":own"),
    (try_end),
    (assign, reg0, ":troop"),
  ]),

  # Client. Only while the window is open: with the flag the engine would refuse men the server has already given.
  ("coop_client_gar_limit", [
    (store_script_param_1, ":on"),
    (try_begin),
      (gt, "$g_coop_my_party", 0), (party_is_active, "$g_coop_my_party"),
      (party_set_flags, "$g_coop_my_party", pf_limit_members, ":on"),
    (try_end),
  ]),

  # Client. The window is about to open: remember both sides.
  ("coop_client_gar_begin", [
    (try_for_range, ":unit", soldiers_begin, soldiers_end),
      (party_count_members_of_type, ":count", "p_temp_party", ":unit"),
      _slot(":s", coop_gar_base, ":unit"), (troop_set_slot, _T, ":s", ":count"),
  ] + _wounded(":count", "p_temp_party", ":unit") + [
      _slot(":s", coop_gar_hurt_base, ":unit"), (troop_set_slot, _T, ":s", ":count"),
      _slot(":s", coop_gar_ready, ":unit"), (troop_set_slot, _T, ":s", 0),
    (try_end),
    (party_get_num_companion_stacks, ":n", "p_temp_party"),
    (try_for_range, ":i", 0, ":n"),
      (party_stack_get_troop_id, ":unit", "p_temp_party", ":i"),
      (is_between, ":unit", soldiers_begin, soldiers_end),
      (party_stack_get_num_upgradeable, ":count", "p_temp_party", ":i"),
      _slot(":s", coop_gar_ready, ":unit"), (troop_set_slot, _T, ":s", ":count"),
    (try_end),
    (try_for_range, ":unit", soldiers_begin, active_npcs_end),
      (party_count_prisoners_of_type, ":count", "p_temp_party", ":unit"),
      _slot(":s", coop_gar_cells, ":unit"), (troop_set_slot, _T, ":s", ":count"),
    (try_end),
    (assign, "$g_coop_gar_own", 0),
    (try_begin),
      (gt, "$g_coop_my_party", 0), (party_is_active, "$g_coop_my_party"),
      (multiplayer_get_my_player, ":me"), (player_get_troop_id, ":actor", ":me"), (gt, ":actor", 0),
      (call_script, "script_nr_personal_begin", ":actor", window_party),
      (assign, "$nr_window", 0), # only its picture of the own party is wanted
      (assign, "$g_coop_party_watch", 0), # v51: from here on men go to the garrison
      (assign, "$g_coop_gar_own", 1),
    (try_end),
  ]),

  # Client. The windows after a victory, one after the other: the men, the loot, the map. The server's word moves it on.
  ("coop_client_pb_next", [
    (try_begin),
      (eq, "$g_coop_pb_has_pris", 1),
      (call_script, "script_coop_client_spoils_ask"),
    (else_try),
      (eq, "$g_coop_pb_has_loot", 1),
      (assign, "$g_coop_loot_menu", 0),
      (call_script, "script_coop_client_open_loot"),
    (else_try),
      (call_script, "script_coop_client_pb_leave"),
    (try_end),
  ]),

  # Client. What still waits on the battlefield is given up.
  ("coop_client_pb_leave", [
    (call_script, "script_coop_client_spoils_drop"),
    (try_begin),
      (multiplayer_is_campaign),
      (neg|multiplayer_is_server),
      (multiplayer_message_init, coop_msg_reg), _put(0, coop_bits_wse2_pad),
      (multiplayer_send_composite_message_to_server, coop_ev_c2s_post_battle_done, coop_msg_reg),
      (assign, "$g_coop_pb_open", 0),
    (try_end),
    (change_screen_map),
  ]),

  # Client. Asks for the window of the men.
  ("coop_client_spoils_ask", [
    (assign, "$g_coop_spoils_asked", 1),
    (assign, "$g_coop_spoils_want", 0),
    # The button lies under every window: one still noted as open has closed, as for the loot.
    (try_begin), (eq, "$nr_window", window_inventory), (call_script, "script_nr_personal_finish"), (try_end),
    (multiplayer_message_init, coop_msg_reg), _put(0, coop_bits_wse2_pad), _put(coop_spoils_open, 1),
    _put("$g_coop_reward_bid", coop_bits_market_id), _put("$g_coop_reward_generation", coop_bits_market_id),
    (multiplayer_send_composite_message_to_server, coop_ev_c2s_post_battle_pris, coop_msg_reg),
    (str_store_string, s59, "@[COOP-SPOILS] client window asked"),
    (call_script, "script_coop_metric_write"),
  ]),

  # Client. The answer. The window is the one of a garrison: the one of Native after a battle empties p_temp_party as it closes.
  ("coop_client_recv_spoils", [
    (multiplayer_cur_message_get_int, ":bid", coop_bits_market_id),
    (multiplayer_cur_message_get_int, ":generation", coop_bits_market_id),
    (try_begin),
      (gt, "$g_coop_spoils_asked", 0),
      (eq, "$g_coop_pb_open", 1),
      (eq, ":bid", "$g_coop_reward_bid"),
      (eq, ":generation", "$g_coop_reward_generation"),
      (assign, "$g_coop_spoils_asked", 0),
      (assign, ":show", 0),
      (multiplayer_get_my_player, ":me"), (player_get_troop_id, ":actor", ":me"),
      (try_begin),
        (eq, "$g_coop_gar_wait", 0), (eq, "$nr_window", 0), (eq, "$nr_merchant", 0),
        (eq, "$g_coop_inv_known", 1), (gt, ":actor", 0),
        (assign, ":show", 1),
        (party_clear, "p_temp_party"),
      (try_end),
      # His own things have not arrived: says so, asks for them, and coop_client_loot_stock asks again.
      (try_begin),
        (eq, "$g_coop_inv_known", 0),
        (assign, "$g_coop_spoils_want", 1),
        (call_script, "script_coop_client_trade_why", 0),
      (try_end),
      (assign, ":pris", 0), (assign, ":men", 0),
      (try_for_range, ":group", 0, 2),
        (assign, ":n", 0),
        (multiplayer_cur_message_get_int, ":n", 6),
        (try_for_range, ":unused", 0, ":n"),
          (multiplayer_cur_message_get_int, ":troop", coop_bits_troop),
          (multiplayer_cur_message_get_int, ":count", coop_bits_amount),
          (gt, ":troop", 0), (gt, ":count", 0),
          (try_begin),
            (eq, ":group", 0),
            (val_add, ":pris", ":count"),
            (eq, ":show", 1),
            (party_add_prisoners, "p_temp_party", ":troop", ":count"),
          (else_try),
            (val_add, ":men", ":count"),
            (eq, ":show", 1),
            (party_add_members, "p_temp_party", ":troop", ":count"),
          (try_end),
        (try_end),
      (try_end),
      (assign, "$g_coop_pb_has_pris", 0),
      (try_begin), (this_or_next|gt, ":pris", 0), (gt, ":men", 0), (assign, "$g_coop_pb_has_pris", 1), (try_end),
      (try_begin),
        (eq, ":show", 1), (eq, "$g_coop_pb_has_pris", 1),
        (call_script, "script_coop_client_mirror_to_native"), # the window shows p_main_party on its right side
        (assign, "$g_coop_gar_center", coop_gar_spoils), # the ends of a garrison visit end this window too
        (call_script, "script_coop_client_gar_begin"),
        (call_script, "script_coop_client_garrison_sig"), (assign, "$g_coop_gar_sig", reg0),
        (assign, "$g_coop_gar_wait", 1), # 2 as soon as the engine reports the window
        (call_script, "script_coop_client_gar_limit", 1),
        (str_store_string, s65, "@Battlefield"),
        (party_set_name, "p_temp_party", s65),
        (assign, reg1, ":pris"), (assign, reg2, ":men"),
        (str_store_string, s59, "@[COOP-SPOILS] client window opened prisoners={reg1} rescued={reg2}"),
        (call_script, "script_coop_metric_write"),
        (change_screen_exchange_members, 1, "p_temp_party"),
      (else_try),
        (eq, "$g_coop_pb_has_pris", 0), # nothing to show: the window is passed over
        (assign, "$g_coop_spoils_want", 0),
        (assign, "$g_coop_pb_go", 1),
        (jump_to_menu, "mnu_coop_post_battle"),
      (try_end),
    (try_end),
  ]),

  # Client, from the sync of the window. What still lies on the left goes to the server, which takes the rest for taken.
  ("coop_client_spoils_closed", [
    (multiplayer_get_my_player, ":me"), (player_get_troop_id, ":actor", ":me"),
    (assign, ":lost", 0),
    (try_begin), (eq, "$g_coop_gar_own", 1), (call_script, "script_coop_client_garrison_lost", ":actor"), (assign, ":lost", reg0), (try_end),
    # The rows left, heroes aside. A message holds 63 of each: a rest cut short would pass for taken.
    (party_get_num_companion_stacks, ":stacks", "p_temp_party"),
    (party_get_num_prisoner_stacks, ":cells", "p_temp_party"),
    (assign, ":n_men", 0), (assign, ":n_pris", 0), (assign, ":men", 0), (assign, ":pris", 0),
    (try_for_range, ":i", 0, ":stacks"),
      (party_stack_get_troop_id, ":unit", "p_temp_party", ":i"), (neg|troop_is_hero, ":unit"),
      (party_stack_get_size, ":count", "p_temp_party", ":i"),
      (val_add, ":n_men", 1), (val_add, ":men", ":count"),
    (try_end),
    (try_for_range, ":i", 0, ":cells"),
      (party_prisoner_stack_get_troop_id, ":unit", "p_temp_party", ":i"), (neg|troop_is_hero, ":unit"),
      (party_prisoner_stack_get_size, ":count", "p_temp_party", ":i"),
      (val_add, ":n_pris", 1), (val_add, ":pris", ":count"),
    (try_end),
    (try_begin),
      (eq, ":lost", 0), (le, ":n_men", 63), (le, ":n_pris", 63), (gt, ":actor", 0),
      # The promotions go first, while the server has his party as it stood before the window.
      (assign, ":moves", 0), (assign, ":cheat", 0), (assign, ":own_known", 0), (assign, ":changed", 0),
      (try_begin),
        (eq, "$g_coop_gar_own", 1),
  ] + _moved + _solve + _promote([
        _slot(":s", coop_gar_out, ":unit"), (troop_get_slot, ":moved", _T, ":s"), (val_sub, ":old", ":moved"),
        _slot(":s", coop_gar_in, ":unit"), (troop_get_slot, ":moved", _T, ":s"), (val_add, ":old", ":moved"),
  ]) + [
        (try_begin), (eq, ":cheat", 1), (call_script, "script_coop_client_cheat_roster", 1), (try_end),
      (try_end),
      (multiplayer_message_init, coop_msg_reg), _put(0, coop_bits_wse2_pad), _put(coop_spoils_result, 1),
      _put("$g_coop_reward_bid", coop_bits_market_id), _put("$g_coop_reward_generation", coop_bits_market_id),
      _put(":n_pris", 6),
      (try_for_range, ":i", 0, ":cells"),
        (party_prisoner_stack_get_troop_id, ":unit", "p_temp_party", ":i"), (neg|troop_is_hero, ":unit"),
        (party_prisoner_stack_get_size, ":count", "p_temp_party", ":i"), (val_min, ":count", 1023),
        _put(":unit", coop_bits_troop), _put(":count", coop_bits_amount),
      (try_end),
      _put(":n_men", 6),
      (try_for_range, ":i", 0, ":stacks"),
        (party_stack_get_troop_id, ":unit", "p_temp_party", ":i"), (neg|troop_is_hero, ":unit"),
        (party_stack_get_size, ":count", "p_temp_party", ":i"), (val_min, ":count", 1023),
        _put(":unit", coop_bits_troop), _put(":count", coop_bits_amount),
      (try_end),
      _put(coop_spoils_end, 8),
      (multiplayer_send_composite_message_to_server, coop_ev_c2s_post_battle_pris, coop_msg_reg),
      (try_begin), (eq, ":own_known", 1), (call_script, "script_coop_client_send_order", ":actor"), (try_end),
      (assign, "$g_coop_pb_has_pris", 1), # until the server says the step is over
      (call_script, "script_coop_client_party_request"),
      (assign, reg1, ":pris"), (assign, reg2, ":men"),
      (str_store_string, s59, "@[COOP-SPOILS] client window closed left_prisoners={reg1} left_rescued={reg2}"),
    (else_try),
      (str_store_string, s59, "@[COOP-SPOILS] client window closed, nothing sent"),
    (try_end),
    (call_script, "script_coop_metric_write"),
    (assign, "$g_coop_gar_own", 0),
    (party_clear, "p_temp_party"),
  ]),

  # Client. In the menu again: a window that opened is closed now. One the engine never showed sends nothing.
  ("coop_client_send_post_battle_pris", [
    (try_begin),
      (eq, "$g_coop_gar_center", coop_gar_spoils),
      (call_script, "script_coop_client_check_trade"),
    (try_end),
  ]),

  # Client. The menu is left or asks anew: a window that never opened is forgotten.
  ("coop_client_spoils_drop", [
    (assign, "$g_coop_spoils_asked", 0),
    (assign, "$g_coop_spoils_want", 0),
    (try_begin),
      (eq, "$g_coop_gar_center", coop_gar_spoils),
      (assign, "$g_coop_gar_center", 0), (assign, "$g_coop_gar_wait", 0), (assign, "$g_coop_gar_own", 0),
      (call_script, "script_coop_client_gar_limit", 0),
      (party_clear, "p_temp_party"),
    (try_end),
  ]),

  # Server. The prisoners of an exchange, rows in trp_temp_array_a. INPUT: party, garrison, rows, character
  # OUTPUT: reg0 = moved, reg1 = his limit if it stopped somebody, else 0
  ("coop_garrison_cells", [
    (store_script_param, ":party", 1), (store_script_param, ":center", 2), (store_script_param, ":rows", 3), (store_script_param, ":actor", 4),
    (assign, ":moved", 0), (assign, ":full", 0),
    (store_skill_level, ":limit", "skl_prisoner_management", ":actor"), (val_mul, ":limit", 5),
    (try_for_range, ":pass", 0, 2), # 0 = into the dungeon: first make room
      (this_or_next|eq, ":pass", 0), (is_between, ":center", centers_begin, centers_end),
      (try_for_range, ":i", 0, ":rows"),
        (store_mul, ":row", ":i", 3), (val_add, ":row", coop_gar_cell_rows),
        (troop_get_slot, ":unit", _T, ":row"),
        (val_add, ":row", 1), (troop_slot_eq, _T, ":row", ":pass"),
        (val_add, ":row", 1), (troop_get_slot, ":count", _T, ":row"),
        (is_between, ":unit", soldiers_begin, active_npcs_end),
        (assign, ":from", ":party"), (assign, ":to", ":center"),
        (try_begin),
          (eq, ":pass", 1),
          (assign, ":from", ":center"), (assign, ":to", ":party"),
          (party_get_num_prisoners, ":now", ":party"), (store_sub, ":room", ":limit", ":now"),
          (try_begin), (gt, ":count", ":room"), (assign, ":full", ":limit"), (val_max, ":full", 1), (try_end),
          (val_min, ":count", ":room"),
        (try_end),
        (party_count_prisoners_of_type, ":have", ":from", ":unit"), (val_min, ":count", ":have"),
        (gt, ":count", 0),
        (party_remove_prisoners, ":from", ":unit", ":count"), (assign, ":gone", reg0),
        (gt, ":gone", 0),
        (party_add_prisoners, ":to", ":unit", ":gone"),
        (val_add, ":moved", ":gone"),
        (troop_is_hero, ":unit"),
        (troop_set_slot, ":unit", slot_troop_prisoner_of_party, ":to"),
      (try_end),
    (try_end),
    (assign, reg0, ":moved"), (assign, reg1, ":full"),
  ]),

  # INPUT: player, soldier, number, stack size he saw, 0 = done, 1 stack, 2 experience, 3 gold, 4 engine
  ("coop_upgrade_refused", [
    (store_script_param, ":player", 1), (store_script_param, ":unit", 2), (store_script_param, ":count", 3),
    (store_script_param, ":size", 4), (store_script_param, ":why", 5),
    (try_begin),
      (gt, ":why", 0),
      (assign, reg1, ":player"), (assign, reg2, ":unit"), (assign, reg3, ":count"), (assign, reg4, ":size"), (assign, reg5, ":why"),
      (str_store_string, s60, "@[COOP] TERFI RED: oyuncu={reg1} asker={reg2} sayi={reg3} gordugu={reg4} neden={reg5} (1 birlik degismis, 2 tecrube, 3 para, 4 motor)"),
      (call_script, "script_coop_server_log"),
      (try_begin),
        (eq, ":why", 3), (str_store_string, s61, "@You do not have enough money to promote these soldiers."),
      (else_try),
        (str_store_string, s61, "@These soldiers were not promoted because your party has changed. Try again."),
      (try_end),
      (call_script, "script_coop_server_notice", ":player"),
    (else_try),
      (gt, ":count", 0), # v51: the log says as well what was done
      (assign, reg1, ":player"), (assign, reg2, ":unit"), (assign, reg3, ":count"),
      (str_store_string, s60, "@[COOP] TERFI: oyuncu={reg1} asker={reg2} sayi={reg3}"),
      (call_script, "script_coop_server_log"),
    (try_end),
  ]),
]
