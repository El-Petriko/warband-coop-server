# -*- coding: utf-8 -*-
# v47: the party and garrison windows keep what was done in them, and the server stops for a save when nobody rides.
from header_common import *
from header_operations import *
from header_triggers import *
from header_parties import *
from module_constants import *
from module_coop_constants import *

_T = "trp_temp_array_a"
_put = lambda value, bits: (multiplayer_message_put_int, coop_msg_reg, value, bits)
_begin = [(multiplayer_message_init, coop_msg_reg), _put(0, coop_bits_wse2_pad)]
_send = (multiplayer_send_composite_message_to_server, coop_ev_c2s_camp_action, coop_msg_reg)

# The parties the engine and Native only count with. The server cleared and filled them during the battles of the lords,
# and each time every player got the same content: a garrison window that was open lost its men and showed bandits.
coop_private_parties = ("p_temp_party", "p_temp_party_2", "p_temp_casualties", "p_temp_casualties_2", "p_temp_casualties_3",
  "p_temp_wounded", "p_temp_killed", "p_main_party_backup", "p_encountered_party_backup", "p_collective_friends_backup",
  "p_player_casualties", "p_enemy_casualties", "p_ally_casualties", "p_collective_enemy", "p_collective_ally",
  "p_collective_friends", "p_total_enemy_casualties", "p_routed_enemies")


def private_parties(parties):
  names = [p[2:] for p in coop_private_parties]
  found = [p[0] for p in parties if p[0] in names]
  assert sorted(found) == sorted(names), found
  return [(p[0], p[1], p[2] | pf_dont_send_to_clients) + tuple(p[3:]) if p[0] in names else p for p in parties]


coop_v47_scripts = [
  # Server, new and loaded worlds: a saved world keeps the flags it was made with.
  ("coop_server_private_parties", [(party_set_flags, party, pf_dont_send_to_clients, 1) for party in coop_private_parties]),

  # Client. The order of the own party after a window. The server takes it only if it names exactly the men he has.
  ("coop_client_send_order", [
    (store_script_param_1, ":actor"),
    (party_get_num_companion_stacks, ":stacks", "$nr_party"),
    (try_begin),
      (is_between, ":stacks", 1, 64),
      (assign, ":changed", 0),
      (try_begin), (neq, ":stacks", "$nr_stacks"), (assign, ":changed", 1), (try_end),
      (try_for_range, ":i", 0, ":stacks"),
        (party_stack_get_troop_id, ":unit", "$nr_party", ":i"),
        (store_add, ":slot", 2001, ":i"),
        (neg|troop_slot_eq, ":actor", ":slot", ":unit"),
        (assign, ":changed", 1),
      (try_end),
      (eq, ":changed", 1),
  ] + _begin + [
      _put(7, coop_bits_order), _put(":stacks", coop_bits_troop),
      (try_for_range, ":i", 0, ":stacks"),
        (party_stack_get_troop_id, ":unit", "$nr_party", ":i"),
        (party_stack_get_size, ":size", "$nr_party", ":i"),
        (val_clamp, ":size", 0, 1024),
        _put(":unit", coop_bits_troop), _put(":size", coop_bits_count),
      (try_end),
      _send,
    (try_end),
  ]),

  # Client. The order of the garrison: remembered when the window opens, told when it was changed.
  ("coop_client_garrison_order", [
    (store_script_param_1, ":tell"),
    (party_get_num_companion_stacks, ":stacks", "p_temp_party"), (val_min, ":stacks", 63),
    (assign, ":changed", 0),
    (try_for_range, ":i", 0, ":stacks"),
      (party_stack_get_troop_id, ":unit", "p_temp_party", ":i"),
      (store_add, ":slot", coop_gar_order, ":i"),
      (try_begin), (neg|troop_slot_eq, _T, ":slot", ":unit"), (assign, ":changed", 1), (troop_set_slot, _T, ":slot", ":unit"), (try_end),
    (try_end),
    (try_begin),
      (eq, ":tell", 1), (eq, ":changed", 1), (gt, ":stacks", 1),
      (is_between, "$g_coop_gar_center", centers_begin, centers_end),
  ] + _begin + [
      _put(9, coop_bits_order), _put("$g_coop_gar_center", coop_bits_troop), _put(":stacks", 6),
      (try_for_range, ":i", 0, ":stacks"),
        (party_stack_get_troop_id, ":unit", "p_temp_party", ":i"), _put(":unit", coop_bits_troop),
      (try_end),
      _send,
    (try_end),
  ]),
  # Server. INPUT: player, center. The rows are in the message.
  ("coop_server_garrison_order", [
    (store_script_param, ":player", 1), (store_script_param, ":center", 2),
    (multiplayer_cur_message_get_int, ":rows", 6),
    (try_for_range, ":i", 0, ":rows"),
      (multiplayer_cur_message_get_int, ":unit", coop_bits_troop),
      (store_add, ":slot", coop_gar_rows, ":i"), (troop_set_slot, _T, ":slot", ":unit"),
    (try_end),
    (try_begin),
      (is_between, ":center", centers_begin, centers_end),
      (call_script, "script_coop_garrison_check", ":player", ":center"), (eq, reg0, coop_gar_ok),
      (party_get_num_companion_stacks, ":stacks", ":center"),
      (assign, ":place", 0),
      (try_for_range, ":i", 0, ":rows"),
        (store_add, ":slot", coop_gar_rows, ":i"), (troop_get_slot, ":unit", _T, ":slot"),
        (assign, ":at", -1),
        (try_for_range, ":j", ":place", ":stacks"),
          (eq, ":at", -1), (party_stack_get_troop_id, ":actual", ":center", ":j"), (eq, ":actual", ":unit"), (assign, ":at", ":j"),
        (try_end),
        (ge, ":at", 0),
        (try_begin), (neq, ":at", ":place"), (party_switch_stacks, ":center", ":place", ":at"), (try_end),
        (val_add, ":place", 1),
      (try_end),
    (try_end),
  ]),

  # Client, test world with cheats: Ctrl+X in the window gives experience the server knows nothing of, so its result is
  # told as a whole. INPUT: 1 = count the men he put into the garrison after promoting them as well
  ("coop_client_cheat_roster", [
    (store_script_param_1, ":later"),
    (assign, ":rows", 0),
  ] + [i for step in (0, 1) for i in (_begin + [_put(8, coop_bits_order), _put(":rows", coop_bits_troop), (assign, ":rows", 0)] if step else []) + [
    (try_for_range, ":unit", soldiers_begin, soldiers_end),
      (party_count_members_of_type, ":count", "$g_coop_my_party", ":unit"),
      (try_begin),
        (eq, ":later", 1),
        (store_add, ":slot", coop_gar_later, ":unit"), (troop_get_slot, ":more", _T, ":slot"), (val_add, ":count", ":more"),
      (try_end),
      (gt, ":count", 0), (lt, ":rows", 63),
      (val_add, ":rows", 1),
  ] + ([(val_min, ":count", 1023), _put(":unit", coop_bits_troop), _put(":count", coop_bits_count)] if step else []) + [
    (try_end)]] + [
    _send,
  ]),
  # Server. INPUT: player, party, character, rows. Only the test world takes this.
  ("coop_server_cheat_roster", [
    (store_script_param, ":player", 1), (store_script_param, ":party", 2), (store_script_param, ":actor", 3), (store_script_param, ":rows", 4),
    (val_clamp, ":rows", 0, 64),
    (try_for_range, ":unit", soldiers_begin, soldiers_end),
      (store_add, ":slot", coop_gar_wanted, ":unit"), (troop_set_slot, _T, ":slot", 0),
    (try_end),
    (try_for_range, ":unused", 0, ":rows"),
      (multiplayer_cur_message_get_int, ":unit", coop_bits_troop), (multiplayer_cur_message_get_int, ":count", coop_bits_count),
      (is_between, ":unit", soldiers_begin, soldiers_end), (neg|troop_is_hero, ":unit"),
      (store_add, ":slot", coop_gar_wanted, ":unit"), (troop_set_slot, _T, ":slot", ":count"),
    (try_end),
    (call_script, "script_coop_native_party_limit", ":actor"), (assign, ":limit", reg0),
    (try_for_range, ":pass", 0, 2), # first those who left or were promoted
      (try_for_range, ":unit", soldiers_begin, soldiers_end),
        (neg|troop_is_hero, ":unit"),
        (store_add, ":slot", coop_gar_wanted, ":unit"), (troop_get_slot, ":count", _T, ":slot"),
        (party_count_members_of_type, ":have", ":party", ":unit"),
        (val_sub, ":count", ":have"),
        (try_begin),
          (eq, ":pass", 0), (lt, ":count", 0),
          (val_mul, ":count", -1), (party_remove_members, ":party", ":unit", ":count"),
        (else_try),
          (eq, ":pass", 1), (gt, ":count", 0),
          (party_get_num_companions, ":size", ":party"), (store_sub, ":room", ":limit", ":size"), (val_min, ":count", ":room"),
          (gt, ":count", 0), (party_add_members, ":party", ":unit", ":count"),
        (try_end),
      (try_end),
    (try_end),
    (call_script, "script_coop_server_send_party_sync", ":player"),
  ]),

  # Client. OUTPUT: reg0 = 1 -> the garrison in the window is gone and nobody of it came to him: not his doing
  ("coop_client_garrison_lost", [
    (store_script_param_1, ":actor"),
    (assign, ":base", 0), (assign, ":left", 0), (assign, ":gain", 0),
    (try_for_range, ":unit", soldiers_begin, soldiers_end),
      (store_add, ":slot", coop_gar_base, ":unit"), (troop_get_slot, ":count", _T, ":slot"), (val_add, ":base", ":count"),
      (party_count_members_of_type, ":count", "p_temp_party", ":unit"), (val_add, ":left", ":count"),
      (party_count_members_of_type, ":count", "$g_coop_my_party", ":unit"), (val_add, ":gain", ":count"),
      (store_add, ":slot", 2100, ":unit"), (troop_get_slot, ":count", ":actor", ":slot"), (val_sub, ":gain", ":count"),
    (try_end),
    (assign, reg0, 0),
    (try_begin), (gt, ":base", 0), (eq, ":left", 0), (le, ":gain", 0), (assign, reg0, 1), (try_end),
  ]),

  # Server. A save stops the world for 0.1 to 0.6 seconds, and whoever rides sees it as a jump. OUTPUT: reg0 = 2 -> nobody is on the map
  # (settlement, menu, talk, battle, loading, rest, captivity), 1 -> those who are there stand, or the world does, 0 -> somebody rides
  ("coop_save_quiet", [
    (assign, ":quiet", 2),
    (assign, ":runs", 1),
    (try_begin),
      (this_or_next|eq, "$g_coop_paused", coop_time_paused), (eq, "$g_coop_paused", coop_time_stands),
      (assign, ":runs", 0),
    (try_end),
    (try_for_players, ":player", 1),
      (gt, ":quiet", 0),
      (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
      (player_get_party_id, ":pp", ":player"), (ge, ":pp", 0), (party_is_active, ":pp"),
      (party_get_slot, ":rides", ":pp", slot_party_coop_rides),
      (try_begin), # his window C, P or I alone does not stop his party while the world goes on for somebody else
        (call_script, "script_coop_on_map", ":player"), (eq, reg0, 0),
        (assign, ":window", 0),
        (try_begin),
          (player_slot_eq, ":player", slot_player_coop_window, 1), (eq, ":runs", 1), (eq, ":rides", 1),
          (party_slot_eq, ":pp", slot_party_coop_battle, 0), (party_slot_eq, ":pp", slot_party_coop_captive, 0),
          (party_slot_eq, ":pp", slot_party_coop_mnu_rest_on, 0),
          (call_script, "script_coop_lock_windows", ":player"), (eq, reg0, 0),
          (assign, ":window", 1),
        (try_end),
        (try_begin), (eq, ":window", 1), (assign, ":quiet", 0), (try_end),
      (else_try),
        (val_min, ":quiet", 1),
        (eq, ":runs", 1),
        # rides is one turn of the engine and can miss a rider; go_ms holds when he last rode or clicked
        (assign, ":since", -1),
        (try_begin),
          (player_slot_ge, ":player", slot_player_coop_go_ms, 1),
          (player_get_slot, ":since", ":player", slot_player_coop_go_ms),
          (store_application_time, ":now"), (val_sub, ":since", ":now"), (val_mul, ":since", -1),
        (try_end),
        (this_or_next|eq, ":rides", 1), # L10h O1: he moves. The order never shows a click, and a click stays after he arrived
        (is_between, ":since", 0, coop_save_rode_ms),
        (assign, ":quiet", 0),
      (try_end),
    (try_end),
    (assign, reg0, ":quiet"),
  ]),

  # Server. The result of a battle or a scene keeps its server until the world is saved. OUTPUT: reg0 = 1 -> one waits and no server is free
  ("coop_save_servers_full", [
    (assign, ":waits", 0),
    (try_for_range, ":scene", 0, coop_battle_max_slots),
      (store_add, ":meta", "p_coop_player_00", ":scene"),
      (party_slot_eq, ":meta", slot_battle_meta_active, 0), (party_slot_eq, ":meta", slot_battle_meta_peer_pending, 1),
      (assign, ":waits", 1),
    (try_end),
    (assign, ":full", 0),
    (try_begin),
      (eq, ":waits", 1),
      (assign, ":free", 0),
      (lua_set_top, 0),
      (lua_push_int, -1), (lua_push_int, -1),
      (lua_call, "@coop_ipc_campaign_find_free", 2), # only looks
      (lua_to_int, ":free", 1),
      (lua_set_top, 0),
      (lt, ":free", 0),
      (assign, ":full", 1),
    (try_end),
    (assign, reg0, ":full"),
  ]),

  # Server, every turn of the game loop: how long the last one took. The log then tells what made the map stand still.
  ("coop_server_stall_look", [
    (store_application_time, ":now"),
    (try_begin),
      (gt, "$g_coop_loop_ms", 0),
      (store_sub, ":gap", ":now", "$g_coop_loop_ms"),
      (assign, ":save", 0),
      (try_begin), (ge, "$g_coop_save_last_ms", "$g_coop_loop_ms"), (assign, ":save", 1), (try_end),
      (try_begin), # L10h O3: written with IZ-OZET. A save is known already
        (ge, ":gap", coop_stall_short_ms), (eq, ":save", 0),
        (val_add, "$g_coop_gaps", 1), (val_max, "$g_coop_gap_max", ":gap"),
      (try_end),
      (ge, ":gap", coop_stall_ms),
      (val_add, "$g_coop_stalls", 1),
      (store_sub, ":since", ":now", "$g_coop_stall_told"),
      (this_or_next|ge, ":gap", coop_stall_long_ms),
      (neg|is_between, ":since", 0, 5000),
      (assign, "$g_coop_stall_told", ":now"),
      (store_current_hours, ":hour"),
      (assign, reg1, ":gap"), (assign, reg2, ":save"), (assign, reg3, ":hour"), (assign, reg4, "$g_coop_stalls"),
      (str_store_string, s60, "@[COOP] DURAKLAMA: sure={reg1}ms kayit={reg2} kampanya_saati={reg3} toplam={reg4}"),
      (call_script, "script_coop_server_log"),
    (try_end),
    (assign, "$g_coop_loop_ms", ":now"),
  ]),

  # Client, end of game_start. Its game is new at every connection and it spawns its own bandits and lords, on ids the server may
  # hold free: they stand on the map and nobody can reach them. The parties of the server come after this.
  ("coop_client_drop_own_parties", [
    (try_begin),
      (neg|multiplayer_is_server), # not asked: game_in_multiplayer_mode, nobody has seen its value this early. The module has no single player
      (assign, "$g_coop_ghosts", 0),
      (try_for_parties, ":party"),
        (gt, ":party", coop_last_static_party),
        (remove_party, ":party"),
        (val_add, "$g_coop_ghosts", 1),
      (try_end),
    (try_end),
  ]),

  # Scene server: a second after the birth, is he on a horse?
  ("coop_btl_cal_tick", [
    (store_application_time, ":now"),
    (try_for_players, ":player", 1),
      (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_cal_ms, 1),
      (player_get_slot, ":born", ":player", slot_player_coop_cal_ms), (store_sub, ":since", ":now", ":born"), (ge, ":since", 1000),
      (player_get_agent_id, ":agent", ":player"), (ge, ":agent", 0), (agent_is_active, ":agent"),
      (player_set_slot, ":player", slot_player_coop_cal_ms, 0),
      (agent_get_horse, ":horse", ":agent"),
      (assign, reg1, ":player"), (assign, reg2, 0),
      (try_begin), (ge, ":horse", 0), (assign, reg2, 1), (try_end),
      (str_store_string, s60, "@[COOP] IZ-CAL dupa 1s: player_no={reg1} calare={reg2}"),
      (call_script, "script_coop_server_log"),
    (try_end),
  ]),

  # Both sides: reg1 = parties made while the game runs, reg2 = how many of them are looters.
  ("coop_party_census", [
    (assign, reg1, 0), (assign, reg2, 0),
    (try_for_parties, ":party"),
      (gt, ":party", coop_last_static_party), (party_is_active, ":party"),
      (val_add, reg1, 1),
      (party_get_template_id, ":template", ":party"), (eq, ":template", "pt_looters"),
      (val_add, reg2, 1),
    (try_end),
  ]),

  # Client, every frame of the map, at most one row in 10 s of riding: how the groups near him moved between two frames.
  ("coop_client_pos_look", [
    (try_begin),
      (store_application_time, ":now"),
      (try_begin), # once a connection: 5 s after the first map, when the parties of the server are here
        (eq, "$g_coop_census_ms", 0), (assign, "$g_coop_census_ms", ":now"),
      (else_try),
        (gt, "$g_coop_census_ms", 0),
        (store_sub, ":since", ":now", "$g_coop_census_ms"), (ge, ":since", 5000),
        (assign, "$g_coop_census_ms", -1),
        (call_script, "script_coop_party_census"),
        (assign, reg3, "$g_coop_ghosts"),
        (str_store_string, s59, "@[COOP] IZ-PARTI client: dinamice={reg1} looteri={reg2} sterse_la_start={reg3}"),
        (call_script, "script_coop_metric_write"),
      (try_end),
      (gt, "$g_coop_my_party", 0), (party_is_active, "$g_coop_my_party"),
      (set_fixed_point_multiplier, 100),
      (party_get_position, pos61, "$g_coop_my_party"),
      (position_get_x, ":x", pos61), (position_get_y, ":y", pos61),
      (assign, ":riding", 0),
      (try_begin),
        (this_or_next|neg|party_slot_eq, "$g_coop_my_party", slot_party_coop_seen_x, ":x"),
        (neg|party_slot_eq, "$g_coop_my_party", slot_party_coop_seen_y, ":y"),
        (assign, ":riding", 1),
      (try_end),
      (try_for_parties, ":party"),
        (party_is_active, ":party"),
        (party_get_position, pos62, ":party"),
        (get_distance_between_positions, ":far", pos61, pos62), (le, ":far", 3000),
        (position_get_x, ":px", pos62), (position_get_y, ":py", pos62),
        (party_get_slot, ":ox", ":party", slot_party_coop_seen_x), (party_get_slot, ":oy", ":party", slot_party_coop_seen_y),
        (this_or_next|neq, ":ox", ":px"), (neq, ":oy", ":py"),
        (party_get_slot, ":seen", ":party", slot_party_coop_seen_ms),
        (party_set_slot, ":party", slot_party_coop_seen_x, ":px"), (party_set_slot, ":party", slot_party_coop_seen_y, ":py"),
        (party_set_slot, ":party", slot_party_coop_seen_ms, ":now"),
        (eq, ":riding", 1),
        (store_sub, ":gap", ":now", ":seen"), (is_between, ":gap", 0, 3000), # longer: it stood, or was not in sight
        (val_add, "$g_coop_pos_count", 1), (val_add, "$g_coop_pos_sum", ":gap"),
        (position_set_x, pos62, ":ox"), (position_set_y, pos62, ":oy"),
        (position_set_x, pos63, ":px"), (position_set_y, pos63, ":py"),
        (get_distance_between_positions, ":jump", pos62, pos63),
        (val_max, "$g_coop_pos_max", ":jump"),
        (gt, ":jump", coop_pos_jump),
        (val_add, "$g_coop_pos_jumps", 1),
      (try_end),
      (eq, ":riding", 1),
      (store_sub, ":frame", ":now", "$g_coop_pos_ms"), (assign, "$g_coop_pos_ms", ":now"),
      (val_clamp, ":frame", 0, 100),
      (val_add, "$g_coop_pos_ridden", ":frame"),
      (ge, "$g_coop_pos_ridden", 10000),
      (val_max, "$g_coop_pos_count", 1),
      (assign, reg1, "$g_coop_pos_jumps"), (assign, reg2, "$g_coop_pos_max"),
      (store_div, reg3, "$g_coop_pos_sum", "$g_coop_pos_count"),
      (str_store_string, s59, "@[COOP] IZ-SALT: sarituri={reg1} maxim_x100={reg2} interval_mediu={reg3}ms"),
      (call_script, "script_coop_metric_write"),
      (assign, "$g_coop_pos_ridden", 0), (assign, "$g_coop_pos_jumps", 0), (assign, "$g_coop_pos_max", 0),
      (assign, "$g_coop_pos_sum", 0), (assign, "$g_coop_pos_count", 0),
    (try_end),
  ]),

  # Client, every frame of the map: a picture that stood still, into his own connection log.
  ("coop_client_stall_look", [
    (store_application_time, ":now"),
    (try_begin), (key_clicked, key_left_mouse_button), (map_free), (call_script, "script_coop_link_client_log", 143, 0), (try_end), # L10b: the click
    (call_script, "script_coop_clock_ease"), # L10b
    (call_script, "script_coop_client_pos_look"),
    (try_begin),
      (gt, "$g_coop_loop_ms", 0),
      (store_sub, ":gap", ":now", "$g_coop_loop_ms"),
      (is_between, ":gap", coop_stall_ms, 3000), # longer: another window was open
      (eq, "$g_coop_stall_window", 0),
      (store_sub, ":since", ":now", "$g_coop_stall_told"),
      (neg|is_between, ":since", 0, 2000),
      (assign, "$g_coop_stall_told", ":now"),
      (call_script, "script_coop_link_client_log", 140, ":gap"),
    (try_end),
    (assign, "$g_coop_stall_window", 0),
    (assign, "$g_coop_loop_ms", ":now"),
  ]),
]
