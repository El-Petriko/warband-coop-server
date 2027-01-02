# -*- coding: utf-8 -*-
# v49. Append only: the order of the scripts must not change.
# The arena: a duel between two players who agree on it there, everybody else looks on from the stand.
# And a world that was made in another language gets the names of the language it is opened in.
from header_common import *
from header_operations import *
from header_parties import *
from header_items import *
from module_constants import *
from module_coop_constants import *
from header_mission_templates import *
from header_presentations import *
from header_triggers import *
from module_coop_tournament import _send
from module_coop_war import _hk
from module_coop_dialogs import talk_state
from module_troops import troops

_text = lambda name: "str_coop_v49_" + name
def _tell(player, name):
  return [(str_store_string, s61, _text(name))] + _send(player, coop_ev_btl_s2c_notice, [s61])

_arena = [
  # Scene server. INPUT: agent. OUTPUT: reg0 = 1 he fights in this bout, reg1 = his team. A horse counts as its rider.
  ("coop_ar_fights", [
    (store_script_param_1, ":agent"),
    (assign, ":fights", 0), (assign, ":team", -1),
    (try_begin), (agent_is_active, ":agent"), (neg|agent_is_human, ":agent"), (agent_get_rider, ":agent", ":agent"), (try_end),
    (try_begin),
      (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_get_team, ":team", ":agent"),
      (try_begin),
        (agent_slot_eq, ":agent", slot_agent_coop_arena, 1), (assign, ":fights", 1),
      (else_try),
        (neg|agent_is_non_player, ":agent"), (agent_get_player_id, ":p", ":agent"), (ge, ":p", 0), (player_is_active, ":p"),
        (player_slot_eq, ":p", slot_player_coop_ar_in, 1), (player_slot_eq, ":p", slot_player_coop_ar_out, 0), (assign, ":fights", 1),
      (try_end),
    (try_end),
    (assign, reg0, ":fights"), (assign, reg1, ":team"),
  ]),

  # ti_on_agent_hit during a bout. Who looks on neither strikes nor is struck, comrades of a tournament do not hurt each other,
  # and a duel begins three seconds after both have been put on their places. INPUT: who was hit, who hit him. OUTPUT: reg0 = 1 it counts
  ("coop_ar_blow", [
    (store_script_param, ":hurt", 1), (store_script_param, ":from", 2),
    (call_script, "script_coop_ar_fights", ":hurt"), (assign, ":counts", reg0), (assign, ":team", reg1),
    (try_begin),
      (eq, ":team", -1), (neg|agent_is_human, ":hurt"), (assign, ":counts", 1), # a horse without a rider
    (try_end),
    (try_begin),
      (eq, ":counts", 1), (ge, ":from", 0), (neq, ":from", ":hurt"),
      (call_script, "script_coop_ar_fights", ":from"),
      (try_begin), (eq, reg0, 0), (assign, ":counts", 0),
      (else_try), (eq, "$g_coop_ar_state", 2), (eq, reg1, ":team"), (assign, ":counts", 0), (try_end),
    (try_end),
    (try_begin),
      (eq, "$g_coop_ar_state", coop_ar_state_duel),
      (store_application_time, ":now"), (val_sub, ":now", "$g_coop_ar_t0"), (is_between, ":now", 0, coop_ad_ready_ms), (assign, ":counts", 0),
    (try_end),
    (assign, reg0, ":counts"),
  ]),

  # Somebody leaves the sands, with his horse. INPUT: agent
  ("coop_ar_gone", [
    (store_script_param_1, ":agent"),
    (try_begin),
      (ge, ":agent", 0), (agent_is_active, ":agent"),
      (try_begin), (agent_get_horse, ":horse", ":agent"), (ge, ":horse", 0), (agent_is_active, ":horse"), (agent_fade_out, ":horse"), (try_end),
      (agent_fade_out, ":agent"),
    (try_end),
  ]),
  # The horses whose riders have fallen
  ("coop_ar_strays", [
    (try_for_agents, ":horse"),
      (agent_is_active, ":horse"), (neg|agent_is_human, ":horse"),
      (agent_get_rider, ":rider", ":horse"), (assign, ":ridden", 0),
      (try_begin), (ge, ":rider", 0), (agent_is_active, ":rider"), (agent_is_alive, ":rider"), (assign, ":ridden", 1), (try_end),
      (eq, ":ridden", 0), (agent_fade_out, ":horse"),
    (try_end),
  ]),

  # Where a visitor of the arena stands: on the stand, as in Native (entry 50, the master at 52). OUTPUT: reg0 = entry
  ("coop_ar_stand", [
    (set_fixed_point_multiplier, 100), (assign, ":entry", 50),
    (entry_point_get_position, pos50, 50), (position_get_x, ":x", pos50), (position_get_y, ":y", pos50),
    (try_begin), (eq, ":x", 0), (eq, ":y", 0), (assign, ":entry", 0), (try_end),
    (assign, reg0, ":entry"),
  ]),
  # Once a second: who has fallen, or has no man for another reason, gets up on the stand after three seconds and looks on.
  ("coop_ar_stand_tick", [
    (try_begin),
      (gt, "$g_coop_ar_state", 0),
      (store_application_time, ":now"), (val_max, ":now", 1),
      (try_for_players, ":p", 1), # who looks on is nobody's enemy, or the fighters would run and shoot at the stand
        (player_is_active, ":p"), (this_or_next|neg|player_slot_eq, ":p", slot_player_coop_ar_in, 1), (player_slot_ge, ":p", slot_player_coop_ar_out, 1),
        (player_get_agent_id, ":agent", ":p"), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
        (agent_get_team, ":team", ":agent"), (neq, ":team", 7),
        (agent_set_team, ":agent", 7), (agent_set_slot, ":agent", slot_agent_coop_side, 7),
      (try_end),
      (try_for_players, ":p", 1),
        (player_is_active, ":p"), (player_slot_eq, ":p", slot_player_coop_btl_spawned, 1), (player_slot_eq, ":p", slot_player_coop_btl_retreated, 0),
        (player_slot_eq, ":p", slot_player_coop_ar_in, 1), (player_slot_ge, ":p", slot_player_coop_ar_out, 1),
        (player_get_agent_id, ":agent", ":p"), (assign, ":up", 0),
        (try_begin), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"), (player_slot_eq, ":p", slot_player_coop_ar_out, coop_ar_on_stand), (assign, ":up", 1), (try_end),
        (player_get_slot, ":since", ":p", slot_player_coop_btl_fell_ms),
        (try_begin),
          (eq, ":up", 1), (player_set_slot, ":p", slot_player_coop_btl_fell_ms, 0),
        (else_try),
          (eq, ":since", 0), (player_set_slot, ":p", slot_player_coop_btl_fell_ms, ":now"),
        (else_try),
          (store_sub, ":lies", ":now", ":since"), (neg|is_between, ":lies", 0, coop_ar_lies_ms),
          (player_set_slot, ":p", slot_player_coop_btl_fell_ms, 0), (player_set_slot, ":p", slot_player_coop_ar_out, coop_ar_on_stand),
          (call_script, "script_coop_ar_respawn_player", ":p"),
        (try_end),
      (try_end),
    (try_end),
  ]),

  # The places of a duel in the middle (Native mt_arena_challenge_fight). INPUT: team 0 / 1. OUTPUT: reg0 = entry
  ("coop_ad_place", [
    (store_script_param_1, ":team"),
    (set_fixed_point_multiplier, 100),
    (store_mul, ":entry", ":team", 2), (val_add, ":entry", 56),
    (entry_point_get_position, pos50, ":entry"), (position_get_x, ":x", pos50), (position_get_y, ":y", pos50),
    (try_begin), (eq, ":x", 0), (eq, ":y", 0), (call_script, "script_coop_ar_entry", ":team", 0), (assign, ":entry", reg0), (try_end),
    (assign, reg0, ":entry"),
  ]),

  # He speaks to another player in the arena. INPUT: player, agent
  ("coop_ad_talk", [
    (store_script_param, ":p", 1), (store_script_param, ":agent", 2),
    (try_begin),
      (dict_get_int, ":kind", "$g_coop_btl_dict", "@skind", -1), (eq, ":kind", coop_scene_arena),
      (agent_get_player_id, ":other", ":agent"), (ge, ":other", 0), (neq, ":other", ":p"), (player_is_active, ":other"),
      (player_get_agent_id, ":own", ":p"), (agent_get_position, pos51, ":own"), (agent_get_position, pos52, ":agent"),
      (get_distance_between_positions, ":distance", pos51, pos52), (le, ":distance", coop_npc_use_dist),
      (try_begin),
        (gt, "$g_coop_ar_state", 0), ] + _tell(":p", "ad_wait") + [
      (else_try),
        (player_set_slot, ":p", slot_player_coop_ad_with, ":other"), (player_get_unique_id, ":uid", ":other"), (player_set_slot, ":p", slot_player_coop_ad_uid, ":uid"),
        (call_script, "script_coop_ad_page", ":p", 1),
      (try_end),
    (try_end),
  ]),

  # INPUT: player, 1 = he may challenge the other / 2 = he is challenged. The other: slot_player_coop_ad_with
  ("coop_ad_page", [
    (store_script_param, ":p", 1), (store_script_param, ":page", 2),
    (player_set_slot, ":p", slot_player_coop_ad_page, ":page"),
    (player_get_slot, ":other", ":p", slot_player_coop_ad_with), (player_get_slot, ":face", ":other", slot_player_coop_btl_troop), (val_max, ":face", 0),
    (str_store_player_username, s1, ":other"),
    (assign, ":n", 3), (str_store_string, s51, _text("ad_talk")),
    (try_begin),
      (eq, ":page", 2), (assign, ":n", 2), (str_store_string, s51, _text("ad_asked_arena")),
      (player_slot_eq, ":p", slot_player_coop_ad_kit, coop_ad_kit_own), (str_store_string, s51, _text("ad_asked_own")),
    (try_end),
    ] + _send(":p", coop_ev_btl_s2c_dlg_line, [(":face", coop_bits_troop), (":n", coop_bits_dlg_n), (0, coop_bits_order), (0, coop_bits_talk_bar), s51]) + [
    (try_for_range, ":k", 0, ":n"),
      (try_begin), (eq, ":page", 1), (eq, ":k", 0), (str_store_string, s52, _text("ad_own")),
      (else_try), (eq, ":page", 1), (eq, ":k", 1), (str_store_string, s52, _text("ad_arena")),
      (else_try), (eq, ":page", 1), (str_store_string, s52, _text("ad_not")),
      (else_try), (eq, ":k", 0), (str_store_string, s52, _text("ad_yes")),
      (else_try), (str_store_string, s52, _text("ad_no")), (try_end),
      ] + _send(":p", coop_ev_btl_s2c_dlg_opt, [(":k", coop_bits_dlg_n), (0, coop_bits_order), s52]) + [
    (try_end),
    ] + _send(":p", coop_ev_btl_s2c_dlg_close, [(1, coop_bits_order)]) + [
  ]),

  # INPUT: player. OUTPUT: reg0 = 1 the other one of his page is still the same and stands here
  ("coop_ad_there", [
    (store_script_param_1, ":p"),
    (assign, ":there", 0), (player_get_slot, ":other", ":p", slot_player_coop_ad_with),
    (try_begin),
      (ge, ":other", 0), (player_is_active, ":other"), (player_slot_eq, ":other", slot_player_coop_btl_retreated, 0),
      (player_get_unique_id, ":uid", ":other"), (player_slot_eq, ":p", slot_player_coop_ad_uid, ":uid"),
      (player_get_agent_id, ":agent", ":other"), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
      (assign, ":there", 1),
    (try_end),
    (assign, reg0, ":there"),
  ]),

  # INPUT: player, option. OUTPUT: reg0 = 1 it was one of these windows
  ("coop_ad_pick", [
    (store_script_param, ":p", 1), (store_script_param, ":idx", 2),
    (assign, ":ours", 0), (player_get_slot, ":page", ":p", slot_player_coop_ad_page),
    (try_begin),
      (gt, ":page", 0), (assign, ":ours", 1),
      (player_set_slot, ":p", slot_player_coop_ad_page, 0),
      ] + _send(":p", coop_ev_btl_s2c_dlg_close, [(0, coop_bits_order)]) + [
      (store_application_time, ":now"),
      (player_get_slot, ":other", ":p", slot_player_coop_ad_with),
      (call_script, "script_coop_ad_there", ":p"), (assign, ":there", reg0),
      (try_begin),
        (eq, ":page", 1),
        (try_begin),
          (neg|is_between, ":idx", 0, 2), # farewell
        (else_try),
          (eq, ":there", 0), ] + _tell(":p", "ad_late") + [
        (else_try),
          (gt, "$g_coop_ar_state", 0), ] + _tell(":p", "ad_wait") + [
        (else_try),
          (player_slot_ge, ":other", slot_player_coop_ad_page, 1), (player_get_slot, ":since", ":other", slot_player_coop_ad_ms), (store_sub, ":since", ":now", ":since"),
          (is_between, ":since", 0, coop_ad_open_ms), (str_store_player_username, s1, ":other"), ] + _tell(":p", "ad_busy") + [
        (else_try),
          (assign, ":kit", coop_ad_kit_own), (try_begin), (eq, ":idx", 1), (store_random_in_range, ":kit", 0, 4), (try_end), # no bow
          (player_set_slot, ":other", slot_player_coop_ad_with, ":p"), (player_get_unique_id, ":uid", ":p"), (player_set_slot, ":other", slot_player_coop_ad_uid, ":uid"),
          (player_set_slot, ":other", slot_player_coop_ad_kit, ":kit"), (player_set_slot, ":other", slot_player_coop_ad_ms, ":now"),
          (call_script, "script_coop_ad_page", ":other", 2),
          (str_store_player_username, s1, ":other"), ] + _tell(":p", "ad_sent") + [
        (try_end),
      (else_try),
        (player_get_slot, ":since", ":p", slot_player_coop_ad_ms), (store_sub, ":since", ":now", ":since"),
        (try_begin),
          (this_or_next|eq, ":there", 0), (neg|is_between, ":since", 0, coop_ad_open_ms), ] + _tell(":p", "ad_late") + [
        (else_try),
          (neq, ":idx", 0), (str_store_player_username, s1, ":p"), ] + _tell(":other", "ad_refused") + [
        (else_try),
          (gt, "$g_coop_ar_state", 0), ] + _tell(":p", "ad_wait") + _tell(":other", "ad_wait") + [
        (else_try),
          (player_get_agent_id, ":agent", ":p"), (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
          (player_get_slot, ":kit", ":p", slot_player_coop_ad_kit),
          (call_script, "script_coop_ad_start", ":other", ":p", ":kit"),
        (try_end),
      (try_end),
    (try_end),
    (assign, reg0, ":ours"),
  ]),

  # INPUT: the two players, what they fight with (0-3 the weapons of the arena, 9 their own)
  ("coop_ad_start", [
    (store_script_param, ":a", 1), (store_script_param, ":b", 2), (store_script_param, ":kit", 3),
    (try_for_range, ":x", 0, 8), (try_for_range, ":y", 0, 8),
      (assign, ":rel", 1), (store_add, ":sum", ":x", ":y"), (try_begin), (eq, ":sum", 1), (assign, ":rel", -1), (try_end),
      (team_set_relation, ":x", ":y", ":rel"),
    (try_end), (try_end),
    (assign, "$g_coop_ar_state", coop_ar_state_duel), (store_application_time, "$g_coop_ar_t0"),
    (assign, "$g_coop_ad_a", ":a"), (assign, "$g_coop_ad_b", ":b"), (assign, "$g_coop_ad_over", 0),
    (player_get_unique_id, "$g_coop_ad_ua", ":a"), (player_get_unique_id, "$g_coop_ad_ub", ":b"),
    (try_for_range, ":team", 0, 2),
      (assign, ":p", ":a"), (try_begin), (eq, ":team", 1), (assign, ":p", ":b"), (try_end),
      (player_set_slot, ":p", slot_player_coop_ad_page, 0),
      (player_set_slot, ":p", slot_player_coop_ar_in, 1), (player_set_slot, ":p", slot_player_coop_ar_out, 0), (player_set_slot, ":p", slot_player_coop_ar_kills, 0),
      (player_set_slot, ":p", slot_player_coop_ar_team, ":team"), (player_set_slot, ":p", slot_player_coop_ar_kit, ":kit"),
      (call_script, "script_coop_ar_respawn_player", ":p"),
    (try_end),
    (str_store_player_username, s1, ":a"), (str_store_player_username, s2, ":b"), (str_store_string, s61, _text("ad_begins")), (call_script, "script_coop_ar_say"),
    (str_store_player_username, s53, ":a"), (str_store_player_username, s54, ":b"), (assign, reg1, ":kit"),
    (str_store_string, s60, "@[COOP-BTL] ARENA DUELLO: {s53} - {s54} silah={reg1}"), (server_add_message_to_log, s60),
  ]),

  # INPUT: player, unique id he had when it began. OUTPUT: reg0 = 1 he still stands
  ("coop_ad_stands", [
    (store_script_param, ":p", 1), (store_script_param, ":uid", 2),
    (assign, ":stands", 0),
    (try_begin),
      (player_is_active, ":p"), (player_get_unique_id, ":now_uid", ":p"), (eq, ":now_uid", ":uid"),
      (player_slot_eq, ":p", slot_player_coop_btl_retreated, 0), (player_slot_eq, ":p", slot_player_coop_ar_out, 0),
      (player_get_agent_id, ":agent", ":p"),
      (try_begin),
        (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_alive, ":agent"), (assign, ":stands", 1),
      (else_try), # not born yet
        (store_application_time, ":now"), (val_sub, ":now", "$g_coop_ar_t0"), (is_between, ":now", 0, 15000), (assign, ":stands", 1),
      (try_end),
    (try_end),
    (assign, reg0, ":stands"),
  ]),

  # Once a second in the arena
  ("coop_ad_tick", [
    (try_begin),
      (eq, "$g_coop_ar_state", coop_ar_state_duel),
      (store_application_time, ":now"),
      (try_begin),
        (gt, "$g_coop_ad_over", 0),
        (try_begin), (ge, ":now", "$g_coop_ad_over"), (assign, "$g_coop_ad_over", 0), (call_script, "script_coop_ar_finish_players"), (try_end),
      (else_try),
        (call_script, "script_coop_ad_stands", "$g_coop_ad_a", "$g_coop_ad_ua"), (assign, ":a", reg0),
        (call_script, "script_coop_ad_stands", "$g_coop_ad_b", "$g_coop_ad_ub"), (assign, ":b", reg0),
        (store_sub, ":since", ":now", "$g_coop_ar_t0"),
        (store_add, ":both", ":a", ":b"),
        (this_or_next|lt, ":both", 2), (ge, ":since", coop_ad_most_ms),
        (store_add, "$g_coop_ad_over", ":now", coop_tourn_after_ms),
        (try_begin), (player_is_active, "$g_coop_ad_a"), (str_store_player_username, s1, "$g_coop_ad_a"), (else_try), (str_store_string, s1, "@-"), (try_end),
        (try_begin), (player_is_active, "$g_coop_ad_b"), (str_store_player_username, s2, "$g_coop_ad_b"), (else_try), (str_store_string, s2, "@-"), (try_end),
        (str_store_string, s61, _text("ad_draw")),
        (try_begin),
          (eq, ":both", 1),
          (try_begin), (eq, ":b", 1), (str_store_string_reg, s53, s1), (str_store_string_reg, s1, s2), (str_store_string_reg, s2, s53), (try_end), # s1 = who won
          (str_store_string, s61, _text("ad_won")),
          (this_or_next|str_equals, s1, "@-"), (str_equals, s2, "@-"), (str_store_string, s61, _text("ad_left")),
        (try_end),
        (call_script, "script_coop_ar_say"),
      (try_end),
    (try_end),
  ]),
]

_names = [
  # Campaign server, when a world opens. A save keeps the names of its places, lords and parties in the language in which it was
  # made. Opened by a host who plays in another one they would stay as they were.
  ("coop_world_names", [
    (str_store_party_name, s64, "p_castle_1"), (str_store_string, s65, "str_coop_v46_language"),
    (assign, ":on", 0),
    (try_begin), (lua_set_top, 0), (lua_push_str, s64), (lua_push_str, s65), (lua_call, "@coop_text_world", 2), (lua_to_int, ":on", 1), (try_end),
    (lua_set_top, 0),
    (try_begin),
      (eq, ":on", 1), (assign, ":count", 0), (store_add, ":pl_end", "p_coop_player_00", coop_max_players),
      (try_for_parties, ":p"),
        (neg|is_between, ":p", "p_coop_player_00", ":pl_end"),
        (str_store_party_name, s65, ":p"), (assign, ":new", 0),
        (try_begin), (lua_set_top, 0), (lua_push_str, s65), (lua_call, "@coop_text_name", 1), (lua_to_int, ":new", 1), (lua_to_str, s66, 2), (try_end),
        (lua_set_top, 0),
        (eq, ":new", 1), (party_set_name, ":p", s66), (val_add, ":count", 1),
      (try_end),
      (try_for_range, ":troop", active_npcs_begin, kingdom_ladies_end),
        (str_store_troop_name, s65, ":troop"), (assign, ":new", 0),
        (try_begin), (lua_set_top, 0), (lua_push_str, s65), (lua_call, "@coop_text_name", 1), (lua_to_int, ":new", 1), (lua_to_str, s66, 2), (try_end),
        (lua_set_top, 0),
        (eq, ":new", 1), (troop_set_name, ":troop", s66), (val_add, ":count", 1),
      (try_end),
      (try_begin), (lua_set_top, 0), (lua_call, "@coop_text_world_done", 0), (try_end),
      (lua_set_top, 0),
      (assign, reg1, ":count"), (str_store_string, s60, "@[COOP] DIL: dunya baska dilde kurulmus, {reg1} ad cevrildi"), (call_script, "script_coop_server_log"),
    (try_end),
  ]),
]

_lords = [
  # Does this lord follow a player because he was asked to, or as his marshal? INPUT: party, party of the player (-1 = any). OUTPUT: reg0
  ("coop_lord_called", [
    (store_script_param, ":party", 1), (store_script_param, ":member", 2),
    (assign, ":called", 0), (store_add, ":pl_end", "p_coop_player_00", coop_max_players),
    (try_begin),
      (party_slot_eq, ":party", slot_party_type, spt_kingdom_hero_party), (party_slot_eq, ":party", slot_party_ai_state, spai_accompanying_army),
      (party_get_slot, ":leader", ":party", slot_party_ai_object), (is_between, ":leader", "p_coop_player_00", ":pl_end"),
      (this_or_next|eq, ":member", -1), (eq, ":leader", ":member"),
      (assign, ":called", 1),
    (try_end),
    (assign, reg0, ":called"),
  ]),

  # Native: a lord who changes to the kingdom of the player is inactive until the player accepts him. Here every king who is a player.
  # Fails when he may come in at once: another king, the king himself has just won him over in a talk, or his whole kingdom joins.
  # INPUT: lord, his new kingdom
  ("cf_coop_lord_must_ask", [
    (store_script_param, ":troop", 1), (store_script_param, ":fac", 2),
    (multiplayer_is_campaign), (multiplayer_is_server), (neq, "$g_coop_realm_joins", 1),
    (is_between, ":troop", active_npcs_begin, active_npcs_end), (is_between, ":fac", kingdoms_begin, kingdoms_end),
    (faction_get_slot, ":king", ":fac", slot_faction_leader), (store_add, ":pt_end", "trp_coop_player_00", coop_max_players),
    (is_between, ":king", "trp_coop_player_00", ":pt_end"),
    (assign, ":asked", 0),
    (try_begin), (gt, "$g_coop_dlg_ctx_owner", 0), (eq, "$g_talk_troop", ":troop"), (eq, "$players_kingdom", ":fac"), (assign, ":asked", 1), (try_end),
    (eq, ":asked", 0),
  ]),

  # Where those wait who want to serve him: his court, or the first walled place of his own. INPUT: kingdom. OUTPUT: reg0 = center or -1
  ("coop_lord_hall", [
    (store_script_param_1, ":fac"),
    (faction_get_slot, ":king", ":fac", slot_faction_leader), (faction_get_slot, ":hall", ":fac", slot_faction_coop_court_center),
    (assign, ":good", 0),
    (try_begin),
      (is_between, ":hall", walled_centers_begin, walled_centers_end), (store_faction_of_party, ":its", ":hall"), (eq, ":its", ":fac"), (assign, ":good", 1),
    (try_end),
    (try_for_range, ":round", 0, 2),
      (try_for_range, ":center", walled_centers_begin, walled_centers_end),
        (eq, ":good", 0), (store_faction_of_party, ":its", ":center"), (eq, ":its", ":fac"),
        (this_or_next|eq, ":round", 1), (party_slot_eq, ":center", slot_town_lord, ":king"),
        (assign, ":hall", ":center"), (assign, ":good", 1),
      (try_end),
    (try_end),
    (try_begin), (eq, ":good", 0), (assign, ":hall", -1), (try_end),
    (assign, reg0, ":hall"),
  ]),

  # INPUT: lord, center. OUTPUT: reg0 = 1 he stands in the hall there and waits for the king
  ("coop_lord_waits", [
    (store_script_param, ":lord", 1), (store_script_param, ":center", 2),
    (assign, ":waits", 0), (store_add, ":pt_end", "trp_coop_player_00", coop_max_players),
    (try_begin),
      (is_between, ":lord", active_npcs_begin, active_npcs_end), (troop_slot_eq, ":lord", slot_troop_occupation, slto_inactive),
      (neg|troop_slot_ge, ":lord", slot_troop_prisoner_of_party, 0),
      (store_faction_of_party, ":fac", ":center"), (is_between, ":fac", kingdoms_begin, kingdoms_end),
      (store_troop_faction, ":his", ":lord"), (eq, ":his", ":fac"),
      (faction_get_slot, ":king", ":fac", slot_faction_leader), (is_between, ":king", "trp_coop_player_00", ":pt_end"),
      (neg|faction_slot_eq, ":fac", slot_faction_coop_minister_troop, ":lord"),
      (call_script, "script_coop_lord_hall", ":fac"), (eq, reg0, ":center"),
      (assign, ":waits", 1),
    (try_end),
    (assign, reg0, ":waits"),
  ]),

  # After script_change_troop_faction: he has come to a king who is a player. His men went their own way, the king hears of it.
  # INPUT: lord, his old kingdom, the new one
  ("coop_lord_arrives", [
    (store_script_param, ":lord", 1), (store_script_param, ":old", 2), (store_script_param, ":fac", 3),
    (store_add, ":pt_end", "trp_coop_player_00", coop_max_players),
    (try_begin),
      (neq, ":old", ":fac"), (neq, "$g_coop_realm_joins", 1),
      (is_between, ":lord", active_npcs_begin, active_npcs_end), (troop_slot_eq, ":lord", slot_troop_occupation, slto_inactive),
      (is_between, ":fac", kingdoms_begin, kingdoms_end), (faction_get_slot, ":king", ":fac", slot_faction_leader), (is_between, ":king", "trp_coop_player_00", ":pt_end"),
      (try_begin),
        (troop_get_slot, ":party", ":lord", slot_troop_leaded_party), (gt, ":party", 0), (party_is_active, ":party"),
        (party_slot_eq, ":party", slot_party_type, spt_kingdom_hero_party), (party_slot_eq, ":party", slot_party_coop_battle, 0),
        (party_get_battle_opponent, ":foe", ":party"), (lt, ":foe", 0),
        (remove_party, ":party"), (troop_set_slot, ":lord", slot_troop_leaded_party, -1),
      (try_end),
      (call_script, "script_coop_lord_hall", ":fac"), (assign, ":hall", reg0),
      (str_store_troop_name, s55, ":lord"), (str_store_string, s61, "str_coop_v49_lord_asks_later"),
      (try_begin), (ge, ":hall", 0), (str_store_party_name, s56, ":hall"), (str_store_string, s61, "str_coop_v49_lord_asks"), (try_end),
      (store_sub, ":pp", ":king", "trp_coop_player_00"), (val_add, ":pp", "p_coop_player_00"),
      (party_get_slot, ":player", ":pp", slot_party_coop_player), (val_sub, ":player", 1),
      (try_begin), (ge, ":player", 0), (player_is_active, ":player"), (call_script, "script_coop_server_notice", ":player"), (try_end),
      (assign, reg1, ":lord"), (assign, reg2, ":fac"), (assign, reg3, ":hall"),
      (str_store_string, s60, "@[COOP] LORD KABUL BEKLIYOR: lord=#{reg1} krallik=#{reg2} salon=#{reg3}"), (call_script, "script_coop_server_log"),
    (try_end),
  ]),
]

_siege = [
  # While a place is besieged nobody gets through the gate. Whoever was inside before stays inside.
  # INPUT: party of the player, center. OUTPUT: reg0 = 1 the gate is shut for him
  ("coop_gate_shut", [
    (store_script_param, ":pp", 1), (store_script_param, ":center", 2),
    (assign, ":shut", 0),
    (try_begin),
      (is_between, ":center", walled_centers_begin, walled_centers_end), (gt, ":pp", 0),
      (party_get_slot, ":besieger", ":center", slot_center_is_besieged_by), (gt, ":besieger", 0), (neq, ":besieger", ":pp"), (party_is_active, ":besieger"),
      (store_add, ":place", ":center", 1), (neg|party_slot_eq, ":pp", slot_party_coop_inside, ":place"),
      (assign, ":shut", 1),
    (try_end),
    (assign, reg0, ":shut"),
  ]),

  # Does he come into this siege from inside the walls? INPUT: party, side, number of the battle server. OUTPUT: reg0
  ("coop_from_inside", [
    (store_script_param, ":party", 1), (store_script_param, ":side", 2), (store_script_param, ":slot", 3),
    (assign, ":inside", 0), (store_add, ":pl_end", "p_coop_player_00", coop_max_players), (store_add, ":lock", ":slot", 1),
    (try_begin),
      (eq, ":side", 1), (is_between, ":party", "p_coop_player_00", ":pl_end"),
      (party_get_slot, ":center", ":party", slot_party_coop_inside), (val_sub, ":center", 1),
      (is_between, ":center", walled_centers_begin, walled_centers_end),
      (party_slot_eq, ":center", slot_party_coop_battle, ":lock"), (party_slot_eq, ":center", slot_party_coop_battle_side, 1),
      (assign, ":inside", 1),
    (try_end),
    (assign, reg0, ":inside"),
  ]),
]

def _own_menu(name):
  from module_coop_v41 import _OWN_MENU
  return _OWN_MENU[name]


_fled = [
  # He left a battle with Tab. Does somebody stand before him who will not let him go? INPUT: his party, leader of the other side
  ("coop_fled_set", [
    (store_script_param, ":pp", 1), (store_script_param, ":foe", 2),
    (party_set_slot, ":pp", slot_party_coop_fled, 0), (party_set_slot, ":pp", slot_party_coop_fled_ms, 0),
    (store_add, ":pl_end", "p_coop_player_00", coop_max_players),
    (try_begin),
      (eq, "$g_coop_native_menus", 1),
      (gt, ":foe", 0), (party_is_active, ":foe"),
      (neg|is_between, ":foe", centers_begin, centers_end), # from an assault he goes back to his camp
      (neg|is_between, ":foe", "p_coop_player_00", ":pl_end"),
      (neg|party_slot_eq, ":foe", slot_party_type, spt_bandit_lair), (party_slot_eq, ":foe", slot_party_coop_mnu_gang, 0),
      (party_slot_eq, ":pp", slot_party_coop_captive, 0),
      (store_add, ":mark", ":foe", 1), (party_set_slot, ":pp", slot_party_coop_fled, ":mark"),
    (try_end),
  ]),

  # Every 250 ms on the campaign server. As long as his friends fight he has a menu with two answers. Then the enemy turns to him.
  ("coop_fled_tick", [
    (store_application_time, ":now"), (store_add, ":pl_end", "p_coop_player_00", coop_max_players),
    (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
      (party_slot_ge, ":pp", slot_party_coop_fled, 1),
      (party_get_slot, ":foe", ":pp", slot_party_coop_fled), (val_sub, ":foe", 1),
      (party_get_slot, ":player", ":pp", slot_party_coop_player), (val_sub, ":player", 1),
      (assign, ":here", 0),
      (try_begin), (ge, ":player", 0), (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok), (assign, ":here", 1), (try_end),
      (try_begin), (eq, ":here", 1), (party_set_slot, ":pp", slot_party_coop_fled_ms, 0),
      (else_try), (party_slot_eq, ":pp", slot_party_coop_fled_ms, 0), (party_set_slot, ":pp", slot_party_coop_fled_ms, ":now"), (try_end),
      (party_get_slot, ":since", ":pp", slot_party_coop_fled_ms), (store_sub, ":away", ":now", ":since"),
      (assign, ":open", 0),
      (try_begin), (party_slot_eq, ":pp", slot_party_coop_mnu_active, _own_menu("coop_fled") + 1), (assign, ":open", 1), (try_end),
      (assign, ":over", 0),
      (try_begin),
        (this_or_next|neg|party_slot_eq, ":pp", slot_party_coop_battle, 0), (neg|party_slot_eq, ":pp", slot_party_coop_captive, 0),
        (assign, ":over", 1), # he fights again or he gave up
      (else_try),
        (eq, ":here", 0), (neg|is_between, ":away", 0, coop_back_wait_ms), (assign, ":over", 1), # he left the game
      (else_try),
        (neg|party_is_active, ":foe"), (assign, ":over", 1),
      (else_try),
        (party_slot_ge, ":foe", slot_party_coop_battle, 1),
        (eq, ":here", 1), (eq, ":open", 0),
        (party_slot_eq, ":pp", slot_party_coop_post_btl_ready, 0), (party_slot_eq, ":pp", slot_party_coop_in_post_btl, 0), # the losses were shown
        (party_slot_eq, ":pp", slot_party_coop_mnu_active, 0), (party_slot_eq, ":pp", slot_party_coop_mnu_pending, 0),
        (party_slot_eq, ":pp", slot_party_coop_interact_with, 0),
        (player_slot_eq, ":player", slot_player_coop_center, 0), (player_slot_eq, ":player", slot_player_coop_wait_slot, 0),
        (call_script, "script_coop_mnu_open", ":player", _own_menu("coop_fled"), ":foe", 0),
      (else_try),
        (party_slot_eq, ":foe", slot_party_coop_battle, 0),
        (assign, ":over", 1),
        (try_begin), (eq, ":open", 1), (eq, ":here", 1), (call_script, "script_coop_mnu_close", ":player"), (assign, ":open", 0), (try_end),
        (party_slot_eq, ":pp", slot_party_coop_inside, 0), # behind the walls nobody reaches him
        (store_distance_to_party_from_party, ":distance", ":pp", ":foe"),
        (try_begin), (is_between, ":distance", 4, 9), (party_relocate_near_party, ":pp", ":foe", 1), (try_end),
        (party_set_slot, ":pp", slot_party_coop_fled_hard, 1),
        (party_set_slot, ":pp", slot_party_coop_back_own, 0), (party_set_slot, ":pp", slot_party_coop_back_foe, 0),
        (party_set_slot, ":pp", slot_party_coop_back_ms, 0),
        (store_add, ":mark", ":foe", 1), (party_set_slot, ":pp", slot_party_coop_back_enemy, ":mark"), # coop_back_tick
      (try_end),
      (eq, ":over", 1),
      (party_set_slot, ":pp", slot_party_coop_fled, 0),
      (eq, ":open", 1), (eq, ":here", 1), (party_slot_eq, ":pp", slot_party_coop_battle, 0), (party_slot_eq, ":pp", slot_party_coop_captive, 0),
      (call_script, "script_coop_mnu_close", ":player"),
    (try_end),
  ]),

  # INPUT: player, his party, enemy, 1 = he surrenders, 0 = he rides back
  ("coop_fled_answer", [
    (store_script_param, ":player", 1), (store_script_param, ":pp", 2), (store_script_param, ":foe", 3), (store_script_param, ":yield", 4),
    (try_begin),
      (gt, ":foe", 0), (party_is_active, ":foe"), (party_slot_ge, ":pp", slot_party_coop_fled, 1),
      (party_slot_eq, ":pp", slot_party_coop_battle, 0), (party_slot_eq, ":pp", slot_party_coop_captive, 0),
      (try_begin),
        (eq, ":yield", 1),
        (call_script, "script_coop_mnu_close", ":player"),
        (party_set_slot, ":pp", slot_party_coop_battle_dead, 0), (party_set_slot, ":pp", slot_party_coop_battle_wounded, 0),
        (store_add, ":meta", "p_coop_player_00", coop_battle_auto_slot), (party_set_slot, ":meta", slot_battle_meta_lead_1, ":foe"),
        (call_script, "script_coop_mnu_defeated", ":pp", ":meta", 1, coop_outcome_defeat),
      (else_try),
        (call_script, "script_coop_def_running", ":player", ":foe", 1), # it may be over by now, then coop_fled_tick goes on
      (try_end),
    (try_end),
  ]),
]

_clock = [
  # v50: one clock for everybody. The engine lets every client count for itself, and it stands still behind windows and battles.
  # Campaign server, called with the poll: once a second each player hears how late it is (100000 = one hour of the campaign).
  ("coop_clock_send", [
    (store_application_time, ":now"), (store_sub, ":since", ":now", "$g_coop_clock_ms"),
    (try_begin),
      (this_or_next|lt, ":since", 0), (ge, ":since", 1000),
      (assign, "$g_coop_clock_ms", ":now"),
      (get_campaign_time, ":time"), (ge, ":time", 0),
      (store_div, ":hours", ":time", 100000), (store_mod, ":rest", ":time", 100000),
      (try_for_players, ":player", 1),
        (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
        (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
        (multiplayer_message_put_int, coop_msg_reg, 6, 4),
        (multiplayer_message_put_int, coop_msg_reg, ":hours", 20), (multiplayer_message_put_int, coop_msg_reg, ":rest", 17),
        (multiplayer_send_composite_message_to_player, ":player", coop_ev_s2c_chat, coop_msg_reg),
      (try_end),
    (try_end),
  ]),

  # Client. A few minutes of the campaign are the way of the message, everything else is put right.
  ("coop_clock_recv", [
    (multiplayer_cur_message_get_int, ":hours", 20), (multiplayer_cur_message_get_int, ":rest", 17),
    (store_mul, ":time", ":hours", 100000), (val_add, ":time", ":rest"),
    (get_campaign_time, ":mine"), (store_sub, ":off", ":time", ":mine"),
    (assign, ":late", ":off"), (val_abs, ":off"),
    # Where does a client get ahead of the server? 153 how far, each time it grows; 154 frames of the map since the last message
    # (0 = window, scene, loading); 155 $g_coop_paused. The lines before them tell what he did.
    (store_sub, ":ahead", 0, ":late"), (val_max, ":ahead", 0), (val_min, "$g_coop_clock_ahead", ":ahead"),
    (try_begin),
      (store_sub, ":grown", ":ahead", "$g_coop_clock_ahead"), (ge, ":grown", coop_clock_leap),
      (assign, "$g_coop_clock_ahead", ":ahead"),
      (call_script, "script_coop_link_client_log", 153, ":ahead"),
      (call_script, "script_coop_link_client_log", 154, "$g_coop_clock_frames"),
      (call_script, "script_coop_link_client_log", 155, "$g_coop_paused"),
    (try_end),
    (assign, "$g_coop_clock_frames", 0),
    (try_begin),
      (this_or_next|eq, "$g_coop_paused", coop_time_stands), (eq, "$g_coop_paused", coop_time_paused), (gt, ":late", 0), (set_campaign_time, ":time"), # it stands, coop_clock_ease
    (else_try),
      (neq, "$g_coop_paused", coop_time_stands), (neq, "$g_coop_paused", coop_time_paused),
      (this_or_next|ge, ":late", coop_clock_leap), (le, ":late", -coop_clock_back), (set_campaign_time, ":time"), (assign, "$g_coop_clock_off", 0), (assign, "$g_coop_clock_last", ":time"),
      (call_script, "script_coop_link_client_log", 141, ":late"), # L10b: every leap, below zero = back
    (else_try),
      (assign, "$g_coop_clock_off", 0), (ge, ":off", coop_clock_slack), (assign, "$g_coop_clock_off", ":late"),
    (try_end),
    # L10b: the largest difference of half a minute
    (try_begin), (gt, ":off", "$g_coop_clock_top"), (assign, "$g_coop_clock_top", ":off"), (try_end),
    (val_add, "$g_coop_clock_n", 1),
    (try_begin),
      (ge, "$g_coop_clock_n", 30),
      (call_script, "script_coop_link_client_log", 142, "$g_coop_clock_top"),
      (call_script, "script_coop_link_client_log", 152, "$g_coop_map_frames"), (assign, "$g_coop_map_frames", 0), # frames of the map that heard the keys
      (assign, "$g_coop_clock_n", 0), (assign, "$g_coop_clock_top", 0),
    (try_end),
    (call_script, "script_coop_client_party_ask"), # v51: comes once a second, behind windows too
  ]),

  # Client, every frame of the map: a small difference is made up for bit by bit. The clock never goes back: the engine runs a trigger
  # only when the clock has reached the hour of its last run, so every step back made the map deaf to Space, clicks and Ctrl.
  # stop_time here, not with the message: a scene or a battle in between lets the engine count again. See tools/world_pause.py.
  ("coop_clock_ease", [
    (val_add, "$g_coop_map_frames", 1), (val_add, "$g_coop_clock_frames", 1),
    # L27, bugs 40 and 50, measuring only: his own party as this client has it, one line for every change.
    # 156: 1 = drawn as usual, 2 = disabled here, 3 = inside (attached to) a place here
    (try_begin),
      (gt, "$g_coop_my_party", 0), (assign, ":own", 2),
      (try_begin),
        (party_is_active, "$g_coop_my_party"), (assign, ":own", 1),
        (party_get_attached_to, ":host", "$g_coop_my_party"), (ge, ":host", 0), (assign, ":own", 3),
      (try_end),
      (neq, ":own", "$g_coop_own_seen"), (assign, "$g_coop_own_seen", ":own"),
      (call_script, "script_coop_link_client_log", 156, ":own"),
    (try_end),
    (try_begin),
      (this_or_next|eq, "$g_coop_paused", coop_time_stands), (eq, "$g_coop_paused", coop_time_paused), (stop_time, 1),
    (else_try),
      (stop_time, 0),
      (get_campaign_time, ":time"), (assign, ":more", 0),
      (try_begin),
        (this_or_next|eq, "$g_coop_paused", coop_time_rests), (eq, "$g_coop_paused", coop_time_fast), # L11f: the engine of the client counts at the usual speed
        (store_sub, ":more", ":time", "$g_coop_clock_last"),
        (val_clamp, ":more", 0, coop_clock_leap),
        (assign, ":times", coop_fast_times - 1), (try_begin), (eq, "$g_coop_paused", coop_time_rests), (assign, ":times", coop_rest_times - 1), (try_end),
        (val_mul, ":more", ":times"),
      (try_end),
      (try_begin),
        (neq, "$g_coop_clock_off", 0),
        (assign, ":step", "$g_coop_clock_off"), (val_clamp, ":step", -coop_clock_step, coop_clock_step + 1),
        (val_add, ":more", ":step"), (val_sub, "$g_coop_clock_off", ":step"),
      (try_end),
      (val_add, ":time", ":more"), (assign, "$g_coop_clock_last", ":time"),
      (neq, ":more", 0), (set_campaign_time, ":time"),
    (try_end),
  ]),
]

_meet = [
  # Campaign server, every turn, only for the log: which party this player clicked, and why no talk opens though they touch.
  # One line for every change. INPUT: player, his party
  ("coop_meet_watch", [
    (store_script_param, ":player", 1), (store_script_param, ":pp", 2),
    (store_application_time, ":now"),
    (get_party_ai_current_object, ":goal", ":pp"), # L10d: his click, see coop_rides_at
    (try_begin),
      (this_or_next|le, ":goal", 0), (is_between, ":goal", centers_begin, centers_end), (assign, ":goal", 0),
    (else_try),
      (neg|party_is_active, ":goal"), (assign, ":goal", 0),
    (else_try),
      (call_script, "script_coop_rides_at", ":pp", ":goal"), (eq, reg0, 0), (assign, ":goal", 0),
    (try_end),
    (try_begin),
      (neg|player_slot_eq, ":player", slot_player_coop_meet_goal, ":goal"),
      (player_set_slot, ":player", slot_player_coop_meet_goal, ":goal"), (player_set_slot, ":player", slot_player_coop_meet_ms, ":now"),
      (player_set_slot, ":player", slot_player_coop_meet_near, 0), (player_set_slot, ":player", slot_player_coop_meet_why, 0),
    (try_end),
    # The click stays when he has arrived. While he stands he goes to nobody: the time counts from when he sets out (again).
    (set_fixed_point_multiplier, 1000),
    (party_get_position, pos61, ":pp"), (position_get_x, ":x", pos61), (position_get_y, ":y", pos61),
    (set_fixed_point_multiplier, 100),
    # L17: only the engine moves a party, once between two of its own turns. The turn of the "wtick" from the console, 20 a second, comes in
    # between: whoever looked there and then again in the turn of the engine saw a rider stand still.
    (party_get_slot, ":rides", ":pp", slot_party_coop_rides),
    (try_begin),
      (eq, "$g_coop_tr_src", 0),
      (assign, ":rides", 1),
      (try_begin),
        (player_slot_eq, ":player", slot_player_coop_meet_x, ":x"), (player_slot_eq, ":player", slot_player_coop_meet_y, ":y"),
        (assign, ":rides", 0),
        (player_set_slot, ":player", slot_player_coop_meet_ms, ":now"),
        (player_set_slot, ":player", slot_player_coop_meet_near, 0), (player_set_slot, ":player", slot_player_coop_meet_why, 0),
      (try_end),
      (party_set_slot, ":pp", slot_party_coop_rides, ":rides"),
      (player_set_slot, ":player", slot_player_coop_meet_x, ":x"), (player_set_slot, ":player", slot_player_coop_meet_y, ":y"),
    (try_end),
    (try_begin),
      (gt, ":goal", 0), (eq, ":rides", 1),
      (store_distance_to_party_from_party, ":distance", ":pp", ":goal"), (le, ":distance", 1),
      (try_begin), (player_slot_eq, ":player", slot_player_coop_meet_near, 0), (player_set_slot, ":player", slot_player_coop_meet_near, ":now"), (try_end),
      (neg|party_slot_eq, ":pp", slot_party_coop_interact_with, ":goal"), # they talk already
      (assign, ":why", 0),
      (try_begin), (party_slot_ge, ":pp", slot_party_coop_mnu_active, 1), (val_add, ":why", 1), (try_end),
      (try_begin), (party_slot_ge, ":pp", slot_party_coop_captive, 1), (val_add, ":why", 2), (try_end),
      (try_begin), (player_slot_ge, ":player", slot_player_coop_center, 1), (val_add, ":why", 4), (try_end),
      (try_begin), (party_slot_ge, ":pp", slot_party_coop_interact_with, 1), (val_add, ":why", 8), (try_end),
      (try_begin), (party_slot_ge, ":pp", slot_party_coop_in_post_btl, 1), (val_add, ":why", 16), (try_end),
      (try_begin), (this_or_next|party_slot_ge, ":goal", slot_party_coop_interact_with, 1), (party_slot_ge, ":goal", slot_party_coop_battle, 1), (val_add, ":why", 32), (try_end),
      (try_begin), (call_script, "script_cf_coop_may_meet", ":pp", ":goal"), (else_try), (val_add, ":why", 64), (try_end),
      (try_begin), (party_get_battle_opponent, ":foe", ":goal"), (ge, ":foe", 0), (neq, ":foe", ":pp"), (val_add, ":why", 128), (try_end),
      (neg|player_slot_eq, ":player", slot_player_coop_meet_why, ":why"),
      (player_set_slot, ":player", slot_player_coop_meet_why, ":why"),
      (gt, ":why", 0),
      (assign, reg1, ":player"), (assign, reg2, ":goal"), (assign, reg3, ":why"),
      (party_get_slot, reg4, ":pp", slot_party_coop_interact_cd), (val_sub, reg4, ":now"), (val_max, reg4, 0),
      (str_store_string, s60, "@[COOP] INTALNIRE_OPRITA: oyuncu={reg1} hedef=#{reg2} sebep={reg3} (1 menu, 2 esir, 4 merkez, 8 diyalog, 16 savas sonu, 32 hedef mesgul, 64 bekleme, 128 hedef savasta) kalan={reg4}ms"),
      (call_script, "script_coop_server_log"),
    (try_end),
  ]),

  # INPUT: player, party he meets. OUTPUT: reg1 = distance in cm, reg2 = ms since his click reached the server, reg3 = ms since they touch.
  # -1 = he did not click this party.
  ("coop_meet_times", [
    (store_script_param, ":player", 1), (store_script_param, ":target", 2),
    (player_get_party_id, ":pp", ":player"),
    (set_fixed_point_multiplier, 100),
    (party_get_position, pos61, ":pp"), (party_get_position, pos62, ":target"),
    (get_distance_between_positions, reg1, pos61, pos62),
    (assign, reg2, -1), (assign, reg3, -1),
    (try_begin),
      (player_slot_eq, ":player", slot_player_coop_meet_goal, ":target"),
      (store_application_time, ":now"),
      (player_get_slot, ":since", ":player", slot_player_coop_meet_ms), (store_sub, reg2, ":now", ":since"),
      (player_get_slot, ":since", ":player", slot_player_coop_meet_near), (gt, ":since", 0), (store_sub, reg3, ":now", ":since"),
    (try_end),
  ]),
]

_foes = [
  # Campaign server, only for the log: an enemy is near a player. Does he come for him, and if not, what speaks against it?
  # One line when he comes near and one for every change. Reason 0 = nothing of ours, the engine does not want to.
  ("coop_foe_watch", [
    (store_application_time, ":now"), (store_sub, ":since", ":now", "$g_coop_foe_ms"),
    (try_begin),
      (this_or_next|lt, ":since", 0), (ge, ":since", coop_foe_ms),
      (assign, "$g_coop_foe_ms", ":now"),
      (store_add, ":pl_end", "p_coop_player_00", coop_max_players),
      (try_for_players, ":player", 1),
        (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
        (player_get_party_id, ":pp", ":player"), (gt, ":pp", 0), (party_is_active, ":pp"),
        (party_slot_eq, ":pp", slot_party_coop_battle, 0), (party_slot_eq, ":pp", slot_party_coop_captive, 0),
        (party_slot_eq, ":pp", slot_party_coop_inside, 0),
        (assign, ":told", 0),
        (try_for_parties, ":foe"),
          (eq, ":told", 0),
          (ge, ":foe", ":pl_end"), (party_is_active, ":foe"),
          (neg|party_slot_eq, ":foe", slot_party_type, spt_bandit_lair),
          (store_distance_to_party_from_party, ":distance", ":pp", ":foe"),
          (party_get_slot, ":last", ":foe", slot_party_coop_foe_told), (store_div, ":by", ":last", 1000),
          (this_or_next|eq, ":last", 0), (eq, ":by", ":player"),
          (try_begin),
            (gt, ":last", 0), (gt, ":distance", coop_foe_far), (party_set_slot, ":foe", slot_party_coop_foe_told, 0),
          (try_end),
          (le, ":distance", coop_foe_near),
          (call_script, "script_cf_coop_party_hostile_to", ":foe", ":pp"),
          (get_party_ai_current_behavior, ":does", ":foe"), (get_party_ai_current_object, ":whom", ":foe"),
          (assign, ":why", 0),
          (try_begin), (eq, ":does", ai_bhvr_attack_party), (eq, ":whom", ":pp"), (val_add, ":why", 1), (try_end),
          (try_begin), (eq, ":does", ai_bhvr_avoid_party), (eq, ":whom", ":pp"), (val_add, ":why", 2), (try_end),
          (try_begin), (call_script, "script_cf_coop_def_prey", ":player"), (else_try), (val_add, ":why", 4), (try_end),
          (try_begin), (call_script, "script_coop_ignores", ":foe", ":pp"), (gt, reg0, 0), (val_add, ":why", 8), (try_end),
          (party_get_ai_initiative, ":initiative", ":foe"),
          (try_begin), (le, ":initiative", 0), (val_add, ":why", 16), (try_end),
          (party_get_battle_opponent, ":other", ":foe"), (party_get_attached_to, ":host", ":foe"),
          (try_begin), (this_or_next|ge, ":other", 0), (ge, ":host", 0), (val_add, ":why", 32), (try_end),
          (store_mul, ":code", ":player", 1000), (val_add, ":code", ":why"), (val_add, ":code", 1),
          (neq, ":code", ":last"),
          (party_set_slot, ":foe", slot_party_coop_foe_told, ":code"),
          (assign, ":told", 1),
          (call_script, "script_party_calculate_strength", ":pp", 0), (assign, ":mine", reg0),
          (call_script, "script_party_calculate_strength", ":foe", 0), (assign, ":his", reg0),
          (assign, reg1, ":player"), (assign, reg2, ":foe"), (assign, reg3, ":distance"), (assign, reg4, ":his"), (assign, reg5, ":mine"),
          (assign, reg6, ":does"), (assign, reg7, ":whom"), (assign, reg8, ":initiative"), (assign, reg9, ":why"),
          (str_store_party_name, s55, ":foe"),
          (str_store_string, s60, "@[COOP] DUSMAN YAKIN: oyuncu={reg1} #{reg2} {s55} mesafe={reg3} guc={reg4}/{reg5} su_an={reg6}/{reg7} girisim={reg8} sebep={reg9} (1 geliyor, 2 kaciyor, 4 oyuncu korunuyor, 8 odendi, 16 girisim yok, 32 mesgul, 0 motor istemiyor)"),
          (call_script, "script_coop_server_log"),
        (try_end),
      (try_end),
    (try_end),
  ]),
]

_camera = [
  # Client: the camera goes back to the party of the player once, when he comes to the map or his captivity begins or ends.
  # After that it is his: he may look elsewhere.
  ("coop_camera_bind", [
    (try_begin),
      (eq, "$g_coop_camera_due", 1),
      (ge, "$g_coop_my_party", 0), (party_is_active, "$g_coop_my_party"),
      (assign, "$g_coop_camera_due", 0),
      (set_camera_follow_party, "$g_coop_my_party", 1),
    (try_end),
  ]),

  # Campaign server, every turn: tell him when he was taken prisoner or is free again. INPUT: player, his party
  ("coop_camera_watch", [
    (store_script_param, ":player", 1), (store_script_param, ":pp", 2),
    (party_get_slot, ":mark", ":pp", slot_party_coop_captive), (val_add, ":mark", 1),
    (player_get_slot, ":last", ":player", slot_player_coop_camera),
    (try_begin),
      (neq, ":last", ":mark"),
      (player_set_slot, ":player", slot_player_coop_camera, ":mark"),
      (gt, ":last", 0), # the first look after he joined: his client has just bound it
      (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
      (multiplayer_message_put_int, coop_msg_reg, 7, 4),
      (multiplayer_send_composite_message_to_player, ":player", coop_ev_s2c_chat, coop_msg_reg),
    (try_end),
  ]),
]

_v51 = [
  # Battle server. The engine keeps for every player number what his men were told last, also when he said nothing in this battle:
  # some stood, some charged. Who said nothing charges, as in Native. INPUT: player
  ("coop_btl_first_order", [
    (store_script_param_1, ":player"),
    (assign, ":told", 0), (assign, ":before", -1),
    (try_begin),
      (call_script, "script_cf_coop_order_owner", ":player"),
      (try_for_range, ":class", 0, 9),
        (store_add, ":slot", slot_player_coop_btl_said, ":class"), (player_slot_eq, ":player", ":slot", 0),
        (store_add, ":slot", slot_player_coop_btl_div_ord_begin, ":class"), (player_slot_eq, ":player", ":slot", coop_btl_order_charge),
        (team_get_movement_order, ":order", ":player", ":class"), (neq, ":order", mordr_charge),
        (set_show_messages, 0), (team_give_order, ":player", ":class", mordr_charge), (set_show_messages, 1),
        (val_add, ":told", 1), (assign, ":before", ":order"),
      (try_end),
      (gt, ":told", 0),
      (assign, reg1, ":player"), (assign, reg2, ":told"), (assign, reg3, ":before"),
      (str_store_string, s60, "@[COOP] ILK_EMIR: oyuncu={reg1} hucuma gecirilen sinif={reg2} motordaki eski emir={reg3}"),
      (call_script, "script_coop_server_log"),
    (try_end),
  ]),

  # Battle server, one line for every battle that ends. INPUT: winner, men on the field and in reserve of both sides, players
  ("coop_btl_end_trace", [
    (store_script_param, ":winner", 1), (store_script_param, ":a0", 2), (store_script_param, ":r0", 3),
    (store_script_param, ":a1", 4), (store_script_param, ":r1", 5), (store_script_param, ":humans", 6),
    (try_begin),
      (eq, "$g_coop_btl_mode", 0),
      (dict_get_int, reg7, "$g_coop_btl_res_dict", "@no_contest", 0),
      (store_application_time, reg8), (val_sub, reg8, "$g_coop_btl_start_ms"),
      (assign, reg1, "$g_coop_btl_id"), (assign, reg2, ":winner"), (assign, reg3, ":a0"), (assign, reg4, ":r0"),
      (assign, reg5, ":a1"), (assign, reg6, ":r1"), (assign, reg9, ":humans"),
      (str_store_string, s60, "@[COOP] SAVAS_SONU: id=#{reg1} kazanan={reg2} taraf0={reg3}+{reg4} taraf1={reg5}+{reg6} oyuncu={reg9} sonucsuz={reg7} sure={reg8}ms"),
      (call_script, "script_coop_server_log"),
    (try_end),
  ]),

  # Campaign server, test worlds only: gold and men of a player party. INPUT: party, battle id (0 = no battle), dead, wounded
  ("coop_test_party_trace", [
    (store_script_param, ":party", 1), (store_script_param, ":bid", 2), (store_script_param, ":dead", 3), (store_script_param, ":wnd", 4),
    (try_begin),
      (eq, "$g_coop_test_world_enabled", 1),
      (party_is_active, ":party"),
      (str_clear, s61),
      (party_get_num_companion_stacks, ":n", ":party"),
      (assign, ":total", 0), (assign, ":gold", 0),
      (try_for_range, ":i", 0, ":n"),
        (party_stack_get_troop_id, ":t", ":party", ":i"),
        (party_stack_get_size, reg2, ":party", ":i"), (party_stack_get_num_wounded, reg3, ":party", ":i"),
        (val_add, ":total", reg2),
        (try_begin), (eq, ":i", 0), (store_troop_gold, ":gold", ":t"), (try_end), # the leader is always the first stack
        (assign, reg1, ":t"),
        (str_store_string, s61, "@{s61} {reg1}:{reg2}/{reg3}"),
      (try_end),
      (assign, reg7, 0), # things in the pack
      (try_begin),
        (gt, ":n", 0),
        (party_stack_get_troop_id, ":leader", ":party", 0),
        (troop_get_inventory_capacity, ":capacity", ":leader"),
        (try_for_range, ":i", ek_food + 1, ":capacity"),
          (troop_get_inventory_slot, ":item", ":leader", ":i"),
          (gt, ":item", 0),
          (val_add, reg7, 1),
        (try_end),
      (try_end),
      (assign, reg1, ":party"), (assign, reg2, ":bid"), (assign, reg3, ":dead"), (assign, reg4, ":wnd"), (assign, reg5, ":gold"), (assign, reg6, ":total"),
      (str_store_string, s60, "@[COOP] TEST TRUPA: parti=#{reg1} id=#{reg2} olu={reg3} yarali={reg4} esya={reg7} altin={reg5} toplam={reg6} birlik={s61}"),
      (call_script, "script_coop_server_log"),
    (try_end),
  ]),

  # Campaign server. Does this party stand still for a player who left a battle and still loads the map? INPUT: party. OUTPUT: reg0
  ("coop_back_awaits", [
    (store_script_param_1, ":party"),
    (store_add, ":mark", ":party", 1), (assign, ":awaits", 0),
    (store_add, ":pl_end", "p_coop_player_00", coop_max_players),
    (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
      (party_slot_eq, ":pp", slot_party_coop_back_enemy, ":mark"), (assign, ":awaits", 1),
    (try_end),
    (assign, reg0, ":awaits"),
  ]),

  # He ran with Tab. While he comes back his party drifts away a little: that is no escape. INPUT: his party, the enemy
  ("coop_back_near", [
    (store_script_param, ":pp", 1), (store_script_param, ":enemy", 2),
    (try_begin),
      (party_slot_eq, ":pp", slot_party_coop_fled_hard, 1),
      (gt, ":enemy", 0), (party_is_active, ":enemy"), (party_slot_eq, ":enemy", slot_party_coop_battle, 0),
      (party_slot_eq, ":pp", slot_party_coop_battle, 0), (party_slot_eq, ":pp", slot_party_coop_captive, 0),
      (store_distance_to_party_from_party, ":distance", ":pp", ":enemy"),
      (is_between, ":distance", 4, 13),
      (party_relocate_near_party, ":pp", ":enemy", 1),
    (try_end),
  ]),

  # Who ran and gets no menu: write down why. INPUT: his party, enemy, waited ms, 1 = the enemy still stood before him
  ("coop_back_lost", [
    (store_script_param, reg1, 1), (store_script_param, reg2, 2), (store_script_param, reg3, 3), (store_script_param, reg4, 4),
    (assign, reg5, -1),
    (try_begin), (gt, reg2, 0), (party_is_active, reg2), (store_distance_to_party_from_party, reg5, reg1, reg2), (try_end),
    (str_store_string, s60, "@[COOP] SAVASTAN_DONUS yok: parti=#{reg1} dusman=#{reg2} beklenen={reg3}ms karsisinda={reg4} mesafe={reg5}"),
    (call_script, "script_coop_server_log"),
  ]),
]

_promote = [
  # Client. The party window is closed, or the map only believes so: on a slow computer it still draws some frames after the
  # window was reported. Remember how the party looks now.
  ("coop_client_party_watch", [
    (assign, "$g_coop_party_watch", 0),
    (try_begin),
      (multiplayer_is_campaign), (neg|multiplayer_is_server), (eq, "$g_coop_inv_known", 1),
      (gt, "$g_coop_my_party", 0), (party_is_active, "$g_coop_my_party"),
      (multiplayer_get_my_player, ":me"), (ge, ":me", 0), (player_get_troop_id, ":actor", ":me"), (gt, ":actor", 0),
      (assign, ":open", "$nr_window"), # the inventory may be open while the party changes
      (call_script, "script_nr_personal_begin", ":actor", window_party),
      (assign, "$nr_window", ":open"),
      (assign, "$g_coop_party_watch", 1),
    (try_end),
  ]),

  # Client. What no window has reported: promotions, men and prisoners sent home, a new order. The server takes a dismissal
  # only while it still has the old number, so men who went another way are not taken twice. OUTPUT: reg0 = 1 sent
  ("coop_client_party_late", [
    (assign, ":sent", 0),
    (try_begin),
      (eq, "$g_coop_party_watch", 1), (eq, "$nr_window", 0), (eq, "$g_coop_gar_wait", 0), (eq, "$g_coop_gar_own", 0),
      (eq, "$g_coop_inv_known", 1), (eq, "$nr_party", "$g_coop_my_party"), (party_is_active, "$nr_party"),
      (multiplayer_get_my_player, ":me"), (ge, ":me", 0), (player_get_troop_id, ":actor", ":me"), (eq, ":actor", "$nr_owner"),
      (assign, "$g_coop_solve_last", 0),
      (call_script, "script_coop_roster_solve", ":actor"),
      (assign, ":valid", reg0), (assign, ":moves", reg1), (assign, ":left", reg2),
      (call_script, "script_coop_roster_undo", ":actor", ":moves"),
      (eq, ":valid", 1),
      (party_get_num_companion_stacks, ":stacks", "$nr_party"),
      (val_min, ":stacks", 63),
      (try_begin), (this_or_next|gt, ":moves", 0), (neq, ":stacks", "$nr_stacks"), (assign, ":left", 1), (try_end),
      (try_for_range, ":i", 0, ":stacks"),
        (party_stack_get_troop_id, ":unit", "$nr_party", ":i"),
        (store_add, ":slot", 2001, ":i"),
        (neg|troop_slot_eq, ":actor", ":slot", ":unit"),
        (assign, ":left", 1),
      (try_end),
      (try_for_range, ":i", 0, "$nr_prisoners"),
        (store_mul, ":slot", ":i", 2), (val_add, ":slot", 3600),
        (troop_get_slot, ":unit", ":actor", ":slot"),
        (val_add, ":slot", 1), (troop_get_slot, ":old", ":actor", ":slot"),
        (party_count_prisoners_of_type, ":now", "$nr_party", ":unit"),
        (lt, ":now", ":old"),
        (assign, ":left", 1),
      (try_end),
      (eq, ":left", 1),
      (assign, "$nr_window", window_party),
      (assign, "$g_coop_window_stays", 1), # no window is open, nothing to tell
      (call_script, "script_nr_personal_finish"),
      (call_script, "script_coop_client_party_watch"),
      (assign, ":sent", 1),
    (try_end),
    (assign, reg0, ":sent"),
  ]),

  # Client. Ask for the party. The answer carries this number, every other party is an older one.
  ("coop_client_party_request", [
    (val_add, "$g_coop_party_token", 1),
    (try_begin), (neg|is_between, "$g_coop_party_token", 1, 1 << coop_bits_count), (assign, "$g_coop_party_token", 1), (try_end),
    (assign, "$g_coop_party_due", "$g_coop_party_token"),
    (store_application_time, "$g_coop_party_sent_ms"),
    (call_script, "script_nr_promote_count", 0, 0, "$g_coop_party_token", 0),
  ]),

  # Client, once a second. No answer (he went into a battle, or joined again): ask once more.
  ("coop_client_party_ask", [
    (try_begin),
      (gt, "$g_coop_party_due", 0),
      (store_application_time, ":since"), (val_sub, ":since", "$g_coop_party_sent_ms"),
      (neg|is_between, ":since", 0, coop_party_reply_ms),
      (call_script, "script_coop_client_party_request"),
    (try_end),
  ]),

  # Client. The solver used up the men who are ready, give them back. INPUT: actor, moves
  ("coop_roster_undo", [
    (store_script_param, ":actor", 1), (store_script_param, ":moves", 2),
    (try_for_range, ":move", 0, ":moves"),
      (store_mul, ":slot", ":move", 4), (val_add, ":slot", 6500), # _nr_roster_moves
      (troop_get_slot, ":unit", ":actor", ":slot"),
      (val_add, ":slot", 2), (troop_get_slot, ":gain", ":actor", ":slot"),
      (store_mul, ":slot", ":unit", 3), (val_add, ":slot", 6000),
      (troop_get_slot, ":room", ":actor", ":slot"), (val_add, ":room", ":gain"), (troop_set_slot, ":actor", ":slot", ":room"),
    (try_end),
  ]),

  # Client. What the moves cost. INPUT: actor, moves. OUTPUT: reg0
  ("coop_roster_cost", [
    (store_script_param, ":actor", 1), (store_script_param, ":moves", 2),
    (assign, ":total", 0),
    (try_for_range, ":move", 0, ":moves"),
      (store_mul, ":slot", ":move", 4), (val_add, ":slot", 6500),
      (troop_get_slot, ":unit", ":actor", ":slot"),
      (val_add, ":slot", 2), (troop_get_slot, ":gain", ":actor", ":slot"),
      (call_script, "script_game_get_upgrade_cost", ":unit"),
      (assign, ":each", reg0), (val_max, ":each", 1), (val_mul, ":each", ":gain"), (val_add, ":total", ":each"),
    (try_end),
    (assign, reg0, ":total"),
  ]),

  # Client. Two kinds of soldiers can become the same one. When one was promoted and the other sent home, only the money tells
  # which. INPUT: actor. OUTPUT: like coop_roster_solve
  ("coop_roster_fit", [
    (store_script_param_1, ":actor"),
    (assign, "$g_coop_solve_last", 0),
    (call_script, "script_coop_roster_solve", ":actor"),
    (assign, ":valid", reg0), (assign, ":moves", reg1), (assign, ":left", reg2),
    (try_begin),
      (eq, ":valid", 1), (eq, ":left", 1), (gt, ":moves", 0),
      (troop_get_slot, ":spent", ":actor", 5999), (store_troop_gold, ":gold", ":actor"), (val_sub, ":spent", ":gold"),
      (call_script, "script_coop_roster_cost", ":actor", ":moves"),
      (neq, reg0, ":spent"),
      (call_script, "script_coop_roster_undo", ":actor", ":moves"),
      (assign, "$g_coop_solve_last", 1),
      (call_script, "script_coop_roster_solve", ":actor"),
      (assign, "$g_coop_solve_last", 0),
      (assign, ":valid", reg0), (assign, ":moves", reg1), (assign, ":left", reg2),
      (call_script, "script_coop_roster_cost", ":actor", ":moves"),
      (this_or_next|neq, reg0, ":spent"), (eq, ":valid", 0),
      (call_script, "script_coop_roster_undo", ":actor", ":moves"),
      (call_script, "script_coop_roster_solve", ":actor"),
      (assign, ":valid", reg0), (assign, ":moves", reg1), (assign, ":left", reg2),
    (try_end),
    (assign, reg0, ":valid"), (assign, reg1, ":moves"), (assign, reg2, ":left"),
  ]),
]

_l5 = [
  # Battle server: a party left early and its result is on its way. If it comes back, its companions start from nothing,
  # otherwise the end of the battle gives them the same experience and practice once more. INPUT: party row
  ("coop_heroes_sent", [
    (store_script_param_1, ":row"),
    (assign, ":kind", 0),
    (assign, reg20, ":row"),
    (str_store_string, s51, "@p{reg20}_n"),
    (dict_get_int, ":stacks", "$g_coop_btl_dict", s51, 0),
    (try_for_range, ":j", 0, ":stacks"),
      (assign, reg20, ":row"), (assign, reg21, ":j"),
      (str_store_string, s51, "@p{reg20}_s{reg21}_t"),
      (dict_get_int, ":id", "$g_coop_btl_dict", s51, -1),
      (gt, ":id", 0),
      (troop_is_hero, ":id"),
  ] + _hk("kills") + [(dict_set_int, "$g_coop_btl_res_dict", s51, 0)] + _hk("kxp") + [(dict_set_int, "$g_coop_btl_res_dict", s51, 0),
      (try_for_range, ":k", 0, 6),
  ] + _hk("use", ":k") + [
        (dict_set_int, "$g_coop_btl_res_dict", s51, 0),
      (try_end),
    (try_end),
  ]),
]

_pause = [
  # L11b, campaign server. Is this player on the map, with nothing else open? INPUT: player. OUTPUT: reg0
  ("coop_on_map", [
    (store_script_param_1, ":player"),
    (assign, ":here", 0),
    (try_begin),
      (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
      (player_slot_eq, ":player", slot_player_coop_table, 0), (player_slot_eq, ":player", slot_player_coop_window, 0),
      (player_get_party_id, ":pp", ":player"), (ge, ":pp", 0), (party_is_active, ":pp"),
      (party_slot_eq, ":pp", slot_party_coop_char_created, 1),
      (party_slot_eq, ":pp", slot_party_coop_battle, 0), (party_slot_eq, ":pp", slot_party_coop_captive, 0),
      (party_slot_eq, ":pp", slot_party_coop_mnu_rest_on, 0),
      (call_script, "script_coop_lock_windows", ":player"), (eq, reg0, 0),
      (assign, ":here", 1),
    (try_end),
    (assign, reg0, ":here"),
  ]),

  # L17, campaign server: he pressed Space. The pause belongs to the world, not to a player: anybody stops it for all, anybody lets it go
  # on (docs/l17-timp.md). His client says what he wants, by what it shows, so two who press at once want the same. Where the world stood
  # by itself, Space lets the time pass until somebody stops it or he rides off. INPUT: player, 1 = go on, 2 = stop
  ("coop_pause_ask", [
    (store_script_param_1, ":player"), (store_script_param_2, ":what"),
    (try_begin),
      (call_script, "script_cf_coop_player_owns_party", ":player"),
      (player_set_slot, ":player", slot_player_coop_window, 0), # only the open map sends this
      (call_script, "script_coop_on_map", ":player"), (eq, reg0, 1),
      (player_get_party_id, ":pp", ":player"), (party_set_slot, ":pp", slot_party_coop_fresh, 0),
      (try_begin),
        (eq, ":what", 1),
        (try_begin),
          (this_or_next|eq, "$g_coop_paused", coop_time_stands), (eq, "$g_coop_time_goes", 0), # nobody would go on after the pause
          (player_set_slot, ":player", slot_player_coop_wait, 1),
        (try_end),
        (call_script, "script_coop_go_ask", ":player"),
      (else_try),
        (eq, "$g_coop_pause_on", 0), (neq, "$g_coop_paused", coop_time_stands),
        (assign, "$g_coop_pause_on", 1), (store_sub, "$g_coop_time_by", ":pp", "p_coop_player_00"),
        (str_store_party_name, s55, ":pp"),
        (try_for_players, ":other", 1),
          (neq, ":other", ":player"),
          (player_is_active, ":other"), (player_slot_ge, ":other", slot_player_coop_state, coop_state_hello_ok),
          (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
          (multiplayer_message_put_int, coop_msg_reg, 9, 4), (multiplayer_message_put_string, coop_msg_reg, s55),
          (multiplayer_send_composite_message_to_player, ":other", coop_ev_s2c_chat, coop_msg_reg),
        (try_end),
      (try_end),
    (try_end),
  ]),

  # L13, campaign server: he clicked on the map while the world stood. The order comes from the engine, and it cannot be seen before he
  # moves. L17: it ends the pause too, whoever began it. INPUT: player
  ("coop_go_ask", [
    (store_script_param_1, ":player"),
    (try_begin),
      (call_script, "script_cf_coop_player_owns_party", ":player"),
      (player_set_slot, ":player", slot_player_coop_window, 0),
      (call_script, "script_coop_on_map", ":player"), (eq, reg0, 1),
      (player_get_party_id, ":pp", ":player"), (party_set_slot, ":pp", slot_party_coop_fresh, 0),
      (try_begin), (eq, "$g_coop_pause_on", 1), (assign, "$g_coop_pause_on", 0), (store_sub, "$g_coop_time_by", ":pp", "p_coop_player_00"), (try_end),
      (store_application_time, ":now"), (player_set_slot, ":player", slot_player_coop_go_ms, ":now"),
    (try_end),
  ]),

  # L23, campaign server: he pressed Ctrl alone. He says what he wants, as with Space: 1 = he agrees to the fast speed, 0 = he takes
  # it back. Nothing to hurry while the world stands or somebody is busy. INPUT: player, wish
  ("coop_fast_ask", [
    (store_script_param_1, ":player"), (store_script_param_2, ":wish"),
    (try_begin),
      (call_script, "script_cf_coop_player_owns_party", ":player"),
      (player_set_slot, ":player", slot_player_coop_window, 0), # only the open map sends this
      (call_script, "script_coop_on_map", ":player"), (eq, reg0, 1),
      (try_begin),
        (eq, ":wish", 0), (player_set_slot, ":player", slot_player_coop_fast, 0),
      (else_try),
        (neq, "$g_coop_paused", coop_time_paused), (neq, "$g_coop_paused", coop_time_stands), (eq, "$g_coop_time_busy", 0),
        (player_set_slot, ":player", slot_player_coop_fast, 2),
      (try_end),
    (try_end),
  ]),

  # Campaign server, every turn: how fast the world goes (docs/l17-timp.md, approved on 29.12.2026). As in Native it goes on while
  # somebody rides, waits (Space), rests or is a prisoner, and stands while they all stand or have a window open. A pause
  # ($g_coop_pause_on) stops it for all, while anybody is on the map. While somebody is busy (battle, scene, menu) it goes at its own pace.
  # The fast speed needs the word of everybody for whom it goes on; rest and captivity are a yes. It never begins by itself:
  # $g_coop_fast_on needs a Ctrl, the beginning of a rest, or that all of them rest.
  # Who loads the map does not count, but the world stands and waits for him where he is the only one. Who comes back to the map, or
  # closes a window, does not set it going: the second of coop_go_ms is for who rode or clicked.
  ("coop_pause_tick", [
    (assign, ":heres", 0), (assign, ":goes", 0), (assign, ":rests", 0), (assign, ":loads", 0), (assign, ":all", 0),
    (assign, ":fights", 0), (assign, ":windows", 0), (assign, ":votes", 0), (assign, ":noes", 0), (assign, ":gesture", 0),
    (store_application_time, ":now"),
    (store_add, ":pl_end", "p_coop_player_00", coop_max_players),
    (try_for_range, ":pp", "p_coop_player_00", ":pl_end"), (party_set_slot, ":pp", slot_party_coop_time_row, 0), (try_end),
    (try_for_players, ":player", 1),
      (call_script, "script_coop_on_map", ":player"), (assign, ":here", reg0),
      (try_begin), # he does something else than ride: slot_party_coop_fresh
        (player_is_active, ":player"), (player_get_party_id, ":pp", ":player"), (ge, ":pp", 0), (party_is_active, ":pp"),
        (this_or_next|player_slot_ge, ":player", slot_player_coop_center, 1),
        (this_or_next|party_slot_ge, ":pp", slot_party_coop_captive, 1), (this_or_next|party_slot_eq, ":pp", slot_party_coop_mnu_rest_on, 1),
        (this_or_next|party_slot_ge, ":pp", slot_party_coop_raid_center, 1), (party_slot_ge, ":pp", slot_party_coop_siege_center, 1),
        (party_set_slot, ":pp", slot_party_coop_fresh, 0),
      (try_end),
      (try_begin),
        (eq, ":here", 0),
        (player_set_slot, ":player", slot_player_coop_fast, 0),
        (player_set_slot, ":player", slot_player_coop_wait, 0), (player_set_slot, ":player", slot_player_coop_go_ms, -1),
        (player_is_active, ":player"),
        (assign, ":state", coop_ts_loads),
        (player_get_party_id, ":pp", ":player"),
        (try_begin),
          (player_slot_eq, ":player", slot_player_coop_state, coop_state_joined), (val_add, ":loads", 1),
        (else_try),
          (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
          (val_add, ":all", 1),
          (ge, ":pp", 0), (party_is_active, ":pp"),
          (assign, ":state", coop_ts_window),
          (try_begin),
            (neg|party_slot_eq, ":pp", slot_party_coop_battle, 0),
            (assign, ":state", coop_ts_fight),
            (store_add, ":until", ":now", coop_entry_timeout_ms), (party_set_slot, ":pp", slot_party_coop_time_until, ":until"), # he is about to leave for it
          (else_try),
            (this_or_next|party_slot_eq, ":pp", slot_party_coop_mnu_rest_on, 1), (neg|party_slot_eq, ":pp", slot_party_coop_captive, 0),
            (party_slot_eq, ":pp", slot_party_coop_mnu_active, 0), # a menu came up: he has to answer first
            (assign, ":state", coop_ts_rests),
            (val_add, ":rests", 1), (val_add, ":votes", 1),
            (try_begin),
              (party_get_slot, ":old", ":pp", slot_party_coop_time_sent), (val_div, ":old", 2), (neq, ":old", coop_ts_rests), (assign, ":gesture", 1),
            (try_end),
          (else_try), # the old raids and sieges, which only wait for their hour
            (val_add, ":windows", 1),
            (party_slot_eq, ":pp", slot_party_coop_mnu_active, 0),
            (this_or_next|party_slot_ge, ":pp", slot_party_coop_raid_center, 1), (party_slot_ge, ":pp", slot_party_coop_siege_center, 1),
            (val_add, ":goes", 1),
          (try_end),
        (try_end),
        (ge, ":pp", 0), (party_is_active, ":pp"),
        (val_mul, ":state", 2), (party_set_slot, ":pp", slot_party_coop_time_row, ":state"),
      (try_end),
      (eq, ":here", 1),
      (val_add, ":all", 1), (val_add, ":heres", 1),
      (player_get_party_id, ":pp", ":player"), (party_get_slot, ":rides", ":pp", slot_party_coop_rides),
      (try_begin), # the first turn back on the map: he was put where he is, that was no ride. Only the turn of the engine knows, see coop_meet_watch
        (player_slot_eq, ":player", slot_player_coop_go_ms, -1),
        (assign, ":rides", 0), (party_set_slot, ":pp", slot_party_coop_rides, 0),
        # The gate he was put before is where he stands: coop_meet_watch took it for a ride in the next turn, and the world went on for a second.
        (set_fixed_point_multiplier, 1000), (party_get_position, pos61, ":pp"), (position_get_x, ":x", pos61), (position_get_y, ":y", pos61),
        (set_fixed_point_multiplier, 100),
        (player_set_slot, ":player", slot_player_coop_meet_x, ":x"), (player_set_slot, ":player", slot_player_coop_meet_y, ":y"),
        (try_begin), (eq, "$g_coop_tr_src", 0), (player_set_slot, ":player", slot_player_coop_go_ms, 0), (try_end),
      (else_try),
        (eq, ":rides", 1),
        (player_set_slot, ":player", slot_player_coop_go_ms, ":now"), (player_set_slot, ":player", slot_player_coop_wait, 0),
        (party_set_slot, ":pp", slot_party_coop_fresh, 0),
      (try_end),
      (assign, ":state", coop_ts_stands),
      (try_begin),
        (player_get_slot, ":since", ":player", slot_player_coop_go_ms), (val_sub, ":since", ":now"), (val_mul, ":since", -1),
        (is_between, ":since", 0, coop_go_ms),
        (assign, ":state", coop_ts_rides),
      (else_try),
        (this_or_next|player_slot_eq, ":player", slot_player_coop_wait, 1),
        (this_or_next|party_slot_ge, ":pp", slot_party_coop_raid_center, 1), (party_slot_ge, ":pp", slot_party_coop_siege_center, 1),
        (assign, ":state", coop_ts_waits),
      (try_end),
      (try_begin), (player_slot_eq, ":player", slot_player_coop_fast, 2), (player_set_slot, ":player", slot_player_coop_fast, 1), (assign, ":gesture", 1), (try_end),
      (player_get_slot, ":yes", ":player", slot_player_coop_fast),
      (try_begin), (neq, ":state", coop_ts_stands), (val_add, ":goes", 1), (try_end),
      (try_begin), # who only stands blocks nobody, but his yes counts
        (this_or_next|neq, ":state", coop_ts_stands), (eq, ":yes", 1),
        (val_add, ":votes", 1),
        (try_begin), (eq, ":yes", 0), (val_add, ":noes", 1), (try_end),
      (try_end),
      (val_mul, ":state", 2), (val_add, ":state", ":yes"), (party_set_slot, ":pp", slot_party_coop_time_row, ":state"),
    (try_end),
    # Who is in a battle or a scene has left this server. The server there says that he is still in it, not only that his battle goes on.
    (assign, ":look", 0),
    (try_begin),
      (store_sub, ":since", ":now", "$g_coop_away_ms"), (neg|is_between, ":since", 0, coop_away_look_ms),
      (assign, "$g_coop_away_ms", ":now"), (assign, ":look", 1),
    (try_end),
    (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
      (try_begin),
        (party_slot_eq, ":pp", slot_party_coop_time_row, 0),
        (party_slot_ge, ":pp", slot_party_coop_owner_uid, 1), (party_slot_ge, ":pp", slot_party_coop_battle, 1),
        (try_begin),
          (eq, ":look", 1), (call_script, "script_cf_coop_peer_scene_session", ":pp", 1),
          (store_add, ":until", ":now", coop_away_keep_ms), (party_set_slot, ":pp", slot_party_coop_time_until, ":until"),
        (try_end),
        (party_get_slot, ":until", ":pp", slot_party_coop_time_until), (val_sub, ":until", ":now"),
        (is_between, ":until", 1, coop_entry_timeout_ms + 1),
        (party_set_slot, ":pp", slot_party_coop_time_row, coop_ts_fight * 2),
      (try_end),
      (party_slot_eq, ":pp", slot_party_coop_time_row, coop_ts_fight * 2),
      (val_add, ":fights", 1),
      (party_get_slot, ":slot", ":pp", slot_party_coop_battle), (val_sub, ":slot", 1), (is_between, ":slot", 0, coop_battle_max_slots),
      (store_add, ":meta", "p_coop_player_00", ":slot"), (party_slot_eq, ":meta", slot_battle_meta_mode, 1),
      (party_set_slot, ":pp", slot_party_coop_time_row, coop_ts_visit * 2),
    (try_end),
    (try_begin), (eq, ":heres", 0), (assign, "$g_coop_pause_on", 0), (try_end), # nobody could end it
    (store_add, "$g_coop_time_goes", ":goes", ":rests"), (store_add, "$g_coop_time_busy", ":fights", ":windows"),
    (try_begin),
      (eq, "$g_coop_pause_on", 0), (gt, "$g_coop_time_goes", 0), (eq, "$g_coop_time_busy", 0), (gt, ":votes", 0), (eq, ":noes", 0),
      (try_begin), (this_or_next|eq, ":gesture", 1), (eq, ":rests", ":all"), (assign, "$g_coop_fast_on", 1), (try_end),
    (else_try),
      (assign, "$g_coop_fast_on", 0),
    (try_end),
    (assign, ":paused", coop_time_runs), (assign, ":speed", 0), # what stop_time gets, see tools/world_pause.py
    (try_begin),
      (eq, ":all", 0), (eq, ":loads", 0), # nobody is here
    (else_try),
      (eq, "$g_coop_pause_on", 1), (assign, ":speed", 1), (assign, ":paused", coop_time_paused),
    (else_try),
      (eq, "$g_coop_time_goes", 0), (assign, ":speed", 1), (assign, ":paused", coop_time_stands),
    (else_try),
      (eq, "$g_coop_fast_on", 1), (assign, ":speed", 1 + coop_fast_times), (assign, ":paused", coop_time_fast),
      (eq, ":rests", ":all"), (assign, ":speed", 1 + coop_rest_times), (assign, ":paused", coop_time_rests),
    (try_end),
    (stop_time, ":speed"),
    (try_begin), # it stands, or somebody is busy: everybody is asked again afterwards
      (this_or_next|eq, ":speed", 1), (gt, "$g_coop_time_busy", 0),
      (try_for_players, ":player", 1),
        (player_slot_ge, ":player", slot_player_coop_fast, 1),
        (player_set_slot, ":player", slot_player_coop_fast, 0),
        (player_get_party_id, ":pp", ":player"), (ge, ":pp", 0),
        (party_get_slot, ":row", ":pp", slot_party_coop_time_row), (val_div, ":row", 2), (val_mul, ":row", 2), (party_set_slot, ":pp", slot_party_coop_time_row, ":row"),
      (try_end),
    (try_end),
    (assign, ":new", 0),
    (try_begin),
      (neq, ":paused", "$g_coop_paused"),
      (assign, ":new", 1),
      (assign, reg1, "$g_coop_paused"), (assign, reg2, ":paused"), (assign, reg3, ":all"), (assign, reg4, ":votes"), (assign, reg5, ":goes"),
      (assign, reg6, "$g_coop_pause_on"), (assign, reg7, ":rests"), (assign, reg8, ":noes"), (assign, reg9, ":loads"), (assign, reg10, ":fights"), (assign, reg11, ":windows"),
      (str_store_string, s60, "@[COOP] IZ-ZAMAN: {reg1}->{reg2} oyuncu={reg3} oy={reg4} hayir={reg8} gider={reg5} durak={reg6} dinlenen={reg7} yuklenen={reg9} savasta={reg10} pencerede={reg11} (0 runs, 1 paused, 2 fast, 3 stands, 4 rests)"),
      (call_script, "script_coop_server_log"),
    (try_end),
    (assign, "$g_coop_paused", ":paused"),
    (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
      (party_get_slot, ":row", ":pp", slot_party_coop_time_row),
      (neg|party_slot_eq, ":pp", slot_party_coop_time_sent, ":row"),
      (party_set_slot, ":pp", slot_party_coop_time_sent, ":row"), (assign, ":new", 1),
    (try_end),
    (val_max, "$g_coop_time_rev", 1), (val_add, "$g_coop_time_rev", ":new"),
    (store_add, ":told", ":paused", 1),
    (get_campaign_time, ":time"), (val_max, ":time", 0),
    (store_div, ":hours", ":time", 100000), (store_mod, ":rest", ":time", 100000),
    (try_for_players, ":player", 1),
      (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
      (try_begin), # why: before the speed itself
        (neg|player_slot_eq, ":player", slot_player_coop_time_told, "$g_coop_time_rev"),
        (player_set_slot, ":player", slot_player_coop_time_told, "$g_coop_time_rev"),
        (assign, ":by", "$g_coop_time_by"),
        (try_begin), (neg|is_between, ":by", 0, coop_max_players), (assign, ":by", coop_time_nobody), (try_end),
        (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
        (multiplayer_message_put_int, coop_msg_reg, 10, 4), (multiplayer_message_put_int, coop_msg_reg, ":paused", 3),
        (multiplayer_message_put_int, coop_msg_reg, ":by", 5), (multiplayer_message_put_int, coop_msg_reg, coop_max_players, 5),
        (try_for_range, ":pp", "p_coop_player_00", ":pl_end"),
          (party_get_slot, ":row", ":pp", slot_party_coop_time_row), (multiplayer_message_put_int, coop_msg_reg, ":row", 5),
        (try_end),
        (multiplayer_send_composite_message_to_player, ":player", coop_ev_s2c_chat, coop_msg_reg),
      (try_end),
      (try_begin),
        (neg|player_slot_eq, ":player", slot_player_coop_pause_told, ":told"),
        (player_set_slot, ":player", slot_player_coop_pause_told, ":told"),
        (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
        (multiplayer_message_put_int, coop_msg_reg, 8, 4), (multiplayer_message_put_int, coop_msg_reg, ":paused", 3),
        (multiplayer_message_put_int, coop_msg_reg, ":hours", 20), (multiplayer_message_put_int, coop_msg_reg, ":rest", 17),
        (multiplayer_send_composite_message_to_player, ":player", coop_ev_s2c_chat, coop_msg_reg),
      (try_end),
    (try_end),
    # These hang on the hours of the campaign, and whoever is in a town needs his menu now too. The poll has its own limit of 250 ms;
    # the other one closes talks that were left open and sends the state of the world.
    (try_begin),
      (eq, ":speed", 1),
      (call_script, "script_coop_server_center_poll_tick"),
      (store_sub, ":since", ":now", "$g_coop_stand_tick_ms"), (neg|is_between, ":since", 0, 2000),
      (assign, "$g_coop_stand_tick_ms", ":now"),
      (call_script, "script_coop_server_v20_1_tick"),
    (try_end),
  ]),

  # Client: coop_time_*. Each begins at the hour of the server. Only what somebody asked for is told, the rest is as in Native.
  ("coop_pause_recv", [
    (multiplayer_cur_message_get_int, ":paused", 3),
    (multiplayer_cur_message_get_int, ":hours", 20), (multiplayer_cur_message_get_int, ":rest", 17),
    (store_mul, ":time", ":hours", 100000), (val_add, ":time", ":rest"),
    (get_campaign_time, ":mine"), (store_sub, "$g_coop_clock_off", ":time", ":mine"),
    (try_begin), # behind: at once. Ahead: made up for while the world goes on
      (this_or_next|ge, "$g_coop_clock_off", 0), (le, "$g_coop_clock_off", -coop_clock_back),
      (set_campaign_time, ":time"), (assign, "$g_coop_clock_off", 0), (assign, ":mine", ":time"),
    (try_end),
    (assign, "$g_coop_clock_last", ":mine"),
    (try_begin),
      (neq, ":paused", "$g_coop_paused"),
      (assign, ":old", "$g_coop_paused"),
      (assign, "$g_coop_paused", ":paused"),
      (try_begin),
        (eq, ":paused", 1), (display_message, "str_coop_l11_pause_on", 0xFFFFE680),
      (else_try),
        (this_or_next|eq, ":paused", coop_time_runs), (eq, ":paused", coop_time_fast), (eq, ":old", coop_time_paused),
        (display_message, "str_coop_l11_pause_off", 0xFFFFE680),
      (try_end),
    (try_end),
  ]),

  # ---- L23, client: why the time goes as it goes. The rows are the ones of the server, in the parties of the players here.
  # INPUT: party. OUTPUT: reg0 = coop_ts_*, reg1 = he agrees, reg2 = the time goes on for him
  ("coop_time_row", [
    (store_script_param_1, ":pp"),
    (party_get_slot, ":row", ":pp", slot_party_coop_time_row),
    (store_div, reg0, ":row", 2), (store_mod, reg1, ":row", 2),
    (assign, reg2, 0),
    (try_begin), (is_between, reg0, coop_ts_waits, coop_ts_rests + 1), (assign, reg2, 1), (try_end),
    (try_begin), (eq, reg0, coop_ts_rests), (assign, reg1, 1), (try_end),
  ]),

  # Counts the votes: $g_coop_tm_votes, _yes, _asks (who pressed Ctrl), _busy (the first one who is, + 1), _busy_n, _asker, _no (the first
  # who has not agreed, + 1), _no_n, _speed (0, 1, coop_fast_times, coop_rest_times)
  ("coop_time_count", [
    (assign, "$g_coop_tm_votes", 0), (assign, "$g_coop_tm_yes", 0), (assign, "$g_coop_tm_asks", 0), (assign, "$g_coop_tm_asker", 0),
    (assign, "$g_coop_tm_busy", 0), (assign, "$g_coop_tm_busy_n", 0), (assign, "$g_coop_tm_no", 0), (assign, "$g_coop_tm_no_n", 0),
    (store_add, ":end", "p_coop_player_00", coop_max_players),
    (try_for_range, ":pp", "p_coop_player_00", ":end"),
      (call_script, "script_coop_time_row", ":pp"), (assign, ":state", reg0), (assign, ":yes", reg1), (assign, ":goes", reg2),
      (store_add, ":mark", ":pp", 1),
      (try_begin),
        (ge, ":state", coop_ts_window),
        (val_add, "$g_coop_tm_busy_n", 1),
        (assign, ":first", 1),
        (try_begin), # a battle is said before a menu
          (gt, "$g_coop_tm_busy", 0),
          (store_sub, ":other", "$g_coop_tm_busy", 1), (call_script, "script_coop_time_row", ":other"),
          (this_or_next|neq, reg0, coop_ts_window), (eq, ":state", coop_ts_window),
          (assign, ":first", 0),
        (try_end),
        (eq, ":first", 1), (assign, "$g_coop_tm_busy", ":mark"),
      (else_try),
        (this_or_next|eq, ":goes", 1), (eq, ":yes", 1),
        (val_add, "$g_coop_tm_votes", 1), (val_add, "$g_coop_tm_yes", ":yes"),
        (try_begin),
          (eq, ":yes", 0), (val_add, "$g_coop_tm_no_n", 1), (eq, "$g_coop_tm_no", 0), (assign, "$g_coop_tm_no", ":mark"),
        (else_try),
          (eq, ":yes", 1), (neq, ":state", coop_ts_rests), (val_add, "$g_coop_tm_asks", 1), (eq, "$g_coop_tm_asker", 0), (assign, "$g_coop_tm_asker", ":mark"),
        (try_end),
      (try_end),
    (try_end),
    (assign, "$g_coop_tm_speed", 1),
    (try_begin), (this_or_next|eq, "$g_coop_tm_state", coop_time_paused), (eq, "$g_coop_tm_state", coop_time_stands), (assign, "$g_coop_tm_speed", 0),
    (else_try), (eq, "$g_coop_tm_state", coop_time_fast), (assign, "$g_coop_tm_speed", coop_fast_times),
    (else_try), (eq, "$g_coop_tm_state", coop_time_rests), (assign, "$g_coop_tm_speed", coop_rest_times),
    (try_end),
  ]),

  # "Player2", "Player2 and 1 more"; reg11 = more than one. INPUT: party + 1, how many. OUTPUT: s55
  ("coop_time_names", [
    (store_script_param_1, ":mark"), (store_script_param_2, ":count"),
    (store_sub, ":pp", ":mark", 1), (store_sub, reg10, ":count", 1), (assign, reg11, 0),
    (try_begin), (ge, ":pp", 0), (str_store_party_name, s55, ":pp"), (else_try), (str_clear, s55), (try_end),
    (try_begin), (gt, reg10, 0), (assign, reg11, 1), (str_store_string, s55, "str_coop_tm_more"), (try_end),
  ]),

  # What has just happened: for coop_time_flash_ms on the line above the button. INPUT: text, party + 1 and how many for s55, coop_ts_* for s56
  ("coop_time_say", [
    (store_script_param, "$g_coop_tm_f_text", 1), (store_script_param, "$g_coop_tm_f_mark", 2),
    (store_script_param, "$g_coop_tm_f_count", 3), (store_script_param, "$g_coop_tm_f_word", 4),
    (store_application_time, "$g_coop_tm_f_ms"), (assign, "$g_coop_tm_dirty", 1),
  ]),
  ("coop_time_say_busy", [
    (store_script_param_1, ":text"),
    (store_sub, ":pp", "$g_coop_tm_busy", 1), (call_script, "script_coop_time_row", ":pp"), (assign, ":state", reg0),
    (call_script, "script_coop_time_say", ":text", "$g_coop_tm_busy", "$g_coop_tm_busy_n", ":state"),
  ]),

  # The line above the button: what has just happened, else what lasts. OUTPUT: s57
  ("coop_time_line", [
    (assign, ":text", 0), (assign, ":mark", 0), (assign, ":count", 1),
    (call_script, "script_coop_time_row", "$g_coop_my_party"), (assign, ":state", reg0), (assign, ":yes", reg1),
    (try_begin),
      (gt, "$g_coop_tm_f_text", 0),
      (assign, ":text", "$g_coop_tm_f_text"), (assign, ":mark", "$g_coop_tm_f_mark"), (assign, ":count", "$g_coop_tm_f_count"),
      (store_add, ":word", "str_coop_tm_off", "$g_coop_tm_f_word"), (str_store_string, s56, ":word"),
    (else_try),
      (eq, "$g_coop_tm_state", coop_time_paused),
      (is_between, "$g_coop_tm_by", 0, coop_max_players),
      (assign, ":text", "str_coop_tm_paused_by"), (store_add, ":mark", "p_coop_player_00", "$g_coop_tm_by"), (val_add, ":mark", 1),
    (else_try),
      (eq, "$g_coop_tm_state", coop_time_stands), (assign, ":text", "str_coop_tm_idle"),
    (else_try),
      (eq, "$g_coop_tm_speed", 1), (eq, "$g_coop_tm_busy", 0), (gt, "$g_coop_tm_asks", 0),
      (try_begin),
        (eq, "$g_coop_tm_no", 0), (assign, ":text", "str_coop_tm_press"),
      (else_try),
        (this_or_next|eq, ":yes", 1), (eq, ":state", coop_ts_stands),
        (assign, reg12, "$g_coop_tm_yes"), (assign, reg13, "$g_coop_tm_votes"), (assign, ":text", "str_coop_tm_agree"),
      (else_try),
        (assign, ":text", "str_coop_tm_wants"), (assign, ":mark", "$g_coop_tm_asker"), (assign, ":count", "$g_coop_tm_asks"),
      (try_end),
    (try_end),
    (call_script, "script_coop_time_names", ":mark", ":count"),
    (try_begin), (gt, ":text", 0), (str_store_string, s57, ":text"), (else_try), (str_clear, s57), (try_end),
  ]),

  # A movement of the button. INPUT: 1 = fast, 2 = slower, 3 = the world stands, 4 = no
  ("coop_time_move", [
    (store_script_param, "$g_coop_tm_anim", 1), (store_application_time, "$g_coop_tm_anim_ms"),
  ]),

  # Where the button is. INPUT: moved to the right, up, size in thousandths. pos1 is written.
  ("coop_time_place", [
    (store_script_param, ":dx", 1), (store_script_param, ":dy", 2), (store_script_param, ":size", 3),
    (store_sub, ":more", ":size", 1000),
    (store_mul, ":x", ":more", -coop_tm_w), (val_div, ":x", 2000), (val_add, ":x", coop_tm_x), (val_add, ":x", ":dx"),
    (store_mul, ":y", ":more", -coop_tm_h), (val_div, ":y", 2000), (val_add, ":y", coop_tm_y), (val_add, ":y", ":dy"),
    (position_set_x, pos1, ":x"), (position_set_y, pos1, ":y"),
    (overlay_set_position, "$g_coop_tm_o_button", pos1), (overlay_set_position, "$g_coop_tm_o_dark", pos1),
    (store_mul, ":x", ":size", coop_tm_mesh_x), (val_div, ":x", 1000), (store_mul, ":y", ":size", coop_tm_mesh_y), (val_div, ":y", 1000),
    (position_set_x, pos1, ":x"), (position_set_y, pos1, ":y"),
    (overlay_set_size, "$g_coop_tm_o_button", pos1), (overlay_set_size, "$g_coop_tm_o_dark", pos1),
    (store_add, ":x", ":dx", coop_tm_x + coop_tm_w // 2 - 3), (store_add, ":y", ":dy", coop_tm_label_y),
    (position_set_x, pos1, ":x"), (position_set_y, pos1, ":y"), (overlay_set_position, "$g_coop_tm_o_label", pos1),
  ]),

  # Everything that changes only with a message, with the mouse or when a line is over. Only from the triggers of prsnt_coop_time.
  ("coop_time_draw", [
    (assign, "$g_coop_tm_dirty", 0),
    (assign, ":label", "str_coop_tm_slow"), (assign, ":dark", 0), (assign, ":ink", 0xFF3A2A17),
    (try_begin), (eq, "$g_coop_tm_speed", 0), (assign, ":label", "str_coop_tm_paused"), (assign, ":dark", 1),
    (else_try), (gt, "$g_coop_tm_speed", 1), (assign, ":label", "str_coop_tm_fast"), (assign, ":ink", 0xFF8A2A06),
      (try_begin), (eq, "$g_coop_tm_state", coop_time_rests), (assign, ":label", "str_coop_tm_rest_fast"), (try_end),
    (try_end),
    (overlay_set_text, "$g_coop_tm_o_label", ":label"), (overlay_set_color, "$g_coop_tm_o_label", ":ink"),
    (overlay_set_display, "$g_coop_tm_o_dark", ":dark"),
    (call_script, "script_coop_time_line"), (overlay_set_text, "$g_coop_tm_o_line", s57),
    # a tick for each vote, while the fast speed is asked for or is on
    (assign, ":ticks", 0),
    (try_begin),
      (gt, "$g_coop_tm_votes", 1),
      (this_or_next|gt, "$g_coop_tm_speed", 1), (eq, "$g_coop_tm_speed", 1),
      (this_or_next|gt, "$g_coop_tm_speed", 1), (eq, "$g_coop_tm_busy", 0),
      (this_or_next|gt, "$g_coop_tm_speed", 1), (gt, "$g_coop_tm_asks", 0),
      (assign, ":ticks", "$g_coop_tm_votes"),
    (try_end),
    (assign, ":n", 0), (assign, ":row_y", coop_tm_list_y),
    (try_for_range_backwards, ":i", 0, coop_max_players),
      (store_add, ":pp", "p_coop_player_00", ":i"),
      (call_script, "script_coop_time_row", ":pp"), (assign, ":state", reg0), (assign, ":yes", reg1), (assign, ":goes", reg2),
      (store_mul, ":off", ":i", 2), (val_add, ":off", "$g_coop_tm_o_ticks"), (store_add, ":on", ":off", 1),
      (assign, ":show_off", 0), (assign, ":show_on", 0),
      (try_begin),
        (lt, ":n", ":ticks"), (lt, ":state", coop_ts_window), (this_or_next|eq, ":goes", 1), (eq, ":yes", 1),
        (val_add, ":n", 1),
        (store_mul, ":x", ":n", -45), (val_div, ":x", 2), (val_add, ":x", coop_tm_x - 7),
        (position_set_x, pos1, ":x"), (position_set_y, pos1, coop_tm_tick_y),
        (overlay_set_position, ":off", pos1), (overlay_set_position, ":on", pos1),
        (assign, ":show_on", ":yes"), (store_sub, ":show_off", 1, ":yes"),
      (try_end),
      (overlay_set_display, ":off", ":show_off"), (overlay_set_display, ":on", ":show_on"),
      # under the mouse: what everybody does
      (store_add, ":line", "$g_coop_tm_o_list", ":i"), (assign, ":show", 0),
      (try_begin),
        (eq, "$g_coop_tm_hover", 1), (party_slot_eq, ":pp", slot_party_coop_time_sent, 1),
        (assign, ":show", 1),
        (str_store_party_name, s55, ":pp"),
        (store_add, ":word", "str_coop_tm_off", ":state"), (str_store_string, s56, ":word"),
        (assign, reg10, ":yes"), (overlay_set_text, ":line", "str_coop_tm_row"),
        (assign, ":ink", 0xFFF3E6C4), (try_begin), (eq, ":state", coop_ts_off), (assign, ":ink", 0xFFA79C86), (try_end),
        (overlay_set_color, ":line", ":ink"),
        (position_set_x, pos1, coop_tm_right), (position_set_y, pos1, ":row_y"), (overlay_set_position, ":line", pos1),
        (val_add, ":row_y", 22),
      (try_end),
      (overlay_set_display, ":line", ":show"),
    (try_end),
    (store_sub, ":show", 1, "$g_coop_tm_hover"), (overlay_set_display, "$g_coop_tm_o_line", ":show"),
  ]),

  # Space, a click on the map and Ctrl. INPUT: 10 = Space, 11 = Ctrl, 12 = a click; what he wants
  ("coop_time_send", [
    (store_script_param_1, ":what"), (store_script_param_2, ":arg"),
    (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
    (multiplayer_message_put_int, coop_msg_reg, ":what", coop_bits_order),
    (multiplayer_message_put_int, coop_msg_reg, ":arg", coop_bits_troop),
    (multiplayer_send_composite_message_to_server, coop_ev_c2s_camp_action, coop_msg_reg),
    (store_sub, ":key", ":what", 9), (try_begin), (eq, ":what", 12), (assign, ":key", 4), (try_end),
    (call_script, "script_coop_key_mark", ":key"),
  ]),
  ("coop_time_space", [
    (assign, ":arg", 1), # L17: what he wants, by what he sees: 1 = go on, 2 = stop
    (try_begin), (neq, "$g_coop_paused", coop_time_stands), (neq, "$g_coop_paused", coop_time_paused), (assign, ":arg", 2), (try_end),
    (call_script, "script_coop_time_send", 10, ":arg"),
  ]),

  # What everybody does now, and why the time goes as it goes. Comes before the message with the speed (8).
  ("coop_time_recv", [
    (assign, ":old_state", "$g_coop_tm_state"), (assign, ":old_speed", "$g_coop_tm_speed"), (assign, ":known", "$g_coop_tm_known"),
    (multiplayer_cur_message_get_int, "$g_coop_tm_state", 3), (multiplayer_cur_message_get_int, "$g_coop_tm_by", 5),
    (multiplayer_cur_message_get_int, ":count", 5),
    (assign, ":took", 0),
    (try_for_range, ":i", 0, ":count"),
      (multiplayer_cur_message_get_int, ":row", 5),
      (lt, ":i", coop_max_players),
      (store_add, ":pp", "p_coop_player_00", ":i"),
      (call_script, "script_coop_time_row", ":pp"), (assign, ":was_yes", reg1),
      (party_set_slot, ":pp", slot_party_coop_time_row, ":row"),
      (call_script, "script_coop_time_row", ":pp"),
      (try_begin), (gt, reg0, coop_ts_off), (party_set_slot, ":pp", slot_party_coop_time_sent, 1), (try_end), # here: he has been seen, coop_time_draw
      (eq, ":was_yes", 1), (eq, reg1, 0), (eq, reg2, 1),
      (store_add, ":took", ":pp", 1),
    (try_end),
    (call_script, "script_coop_time_count"),
    (assign, "$g_coop_tm_known", 1),
    (assign, ":mine", 0), (try_begin), (gt, "$g_coop_my_party", 0), (store_add, ":mine", "$g_coop_my_party", 1), (try_end),
    (assign, ":text", 0), (assign, ":about", 0), (assign, ":about_n", 1), (assign, ":word", 0),
    (try_begin), (eq, ":known", 1), (neq, "$g_coop_tm_speed", ":old_speed"),
      (try_begin), (gt, "$g_coop_tm_speed", 1), (call_script, "script_coop_time_move", 1),
      (else_try), (eq, "$g_coop_tm_speed", 0), (call_script, "script_coop_time_move", 3),
      (else_try), (gt, ":old_speed", 1), (call_script, "script_coop_time_move", 2),
      (try_end),
    (try_end),
    (try_begin),
      (eq, ":known", 0), # he has just come
    (else_try),
      (eq, "$g_coop_tm_speed", ":old_speed"),
    (else_try),
      (gt, "$g_coop_tm_speed", 1), (gt, "$g_coop_tm_votes", 1),
      (assign, ":text", "str_coop_tm_all"),
      (try_begin), (eq, "$g_coop_tm_asks", 0), (assign, ":text", "str_coop_tm_all_rest"), (try_end),
    (else_try),
      (gt, ":old_speed", 1), (eq, "$g_coop_tm_speed", 1),
      (try_begin),
        (gt, "$g_coop_tm_busy", 0),
        (assign, ":text", "str_coop_tm_slow_busy"), (assign, ":about", "$g_coop_tm_busy"), (assign, ":about_n", "$g_coop_tm_busy_n"),
        (store_sub, ":pp", ":about", 1), (call_script, "script_coop_time_row", ":pp"), (assign, ":word", reg0),
      (else_try),
        (gt, ":took", 0), (neq, ":took", ":mine"),
        (assign, ":text", "str_coop_tm_took_back"), (assign, ":about", ":took"),
      (else_try),
        (gt, "$g_coop_tm_no", 0), (neq, "$g_coop_tm_no", ":mine"),
        (assign, ":text", "str_coop_tm_slow_no"), (assign, ":about", "$g_coop_tm_no"), (assign, ":about_n", "$g_coop_tm_no_n"),
      (try_end),
    (else_try),
      (eq, ":old_state", coop_time_paused), (is_between, "$g_coop_tm_by", 0, coop_max_players),
      (store_add, ":mark", "p_coop_player_00", "$g_coop_tm_by"), (val_add, ":mark", 1), (neq, ":mark", ":mine"),
      (assign, ":text", "str_coop_tm_ended"), (assign, ":about", ":mark"),
    (try_end),
    (call_script, "script_coop_time_say", ":text", ":about", ":about_n", ":word"), # no text: what was said before is old now
  ]),

  # He let go of Ctrl, pressed alone. Says what he wants, or why it cannot be.
  ("coop_time_ctrl", [
    (assign, ":text", 0),
    (try_begin),
      (eq, "$g_coop_tm_state", coop_time_paused), (assign, ":text", "str_coop_tm_no_paused"),
    (else_try),
      (eq, "$g_coop_tm_state", coop_time_stands), (assign, ":text", "str_coop_tm_idle"),
    (try_end),
    (try_begin),
      (gt, ":text", 0), (call_script, "script_coop_time_say", ":text", 0, 1, 0), (call_script, "script_coop_time_move", 4),
    (else_try),
      (gt, "$g_coop_tm_busy", 0), (call_script, "script_coop_time_say_busy", "str_coop_tm_no_busy"), (call_script, "script_coop_time_move", 4),
    (else_try),
      (call_script, "script_coop_time_row", "$g_coop_my_party"),
      (assign, ":wish", 1),
      (try_begin), # agreed already: he takes it back, unless all agree and the world still waits for a Ctrl
        (eq, reg1, 1), (this_or_next|gt, "$g_coop_tm_no", 0), (gt, "$g_coop_tm_speed", 1), (assign, ":wish", 0),
      (try_end),
      (call_script, "script_coop_time_send", 11, ":wish"),
    (try_end),
  ]),
]

# L11d2: the talk of the campaign server in the original window (state "coop_talk", last in module_dialogs.py). Client only.
# $g_coop_od_on 1 asked for, 2 open; _wait 1 = the pick is on its way; _end = why it closes (coop_od_*); _shown = rows on the screen
# Log of the client, [COOP-LINK] stage=: 145 asked for (troop), 146 the other one (agent, -2 = nobody), 147 row sent, 148 closes (coop_od_*),
# 149 window gone (the same, 0 = by itself, -1 = it never opened), 150 Ctrl+D (1 = original window),
# 151 the usual window was chosen (1 Ctrl+D or two failures, 2 troop, 3 rows, 4 another player, 5 inventory, 6 menu, 7 town, 8 loading,
# 9 battle, 10 the other one is not the agent of F, 11 arena)
# With two or more rows the engine closes only at a click on a row, see docs/l11d-dialog.md.
coop_od_server, coop_od_fight, coop_od_escape, coop_od_late, coop_od_no_npc, coop_od_read = range(1, 7)
_talk = [
  # It has to close. INPUT: why
  ("coop_talk_end", [
    (store_script_param, ":why", 1),
    (try_begin),
      (eq, "$g_coop_od_end", 0),
      (assign, "$g_coop_od_end", ":why"),
      (call_script, "script_coop_link_client_log", 148, ":why"),
      (gt, "$g_coop_od_shown", 1),
      (neq, ":why", coop_od_read),
      (display_message, "str_coop_l11_talk_over", 0xFFFFE680),
    (try_end),
  ]),

  # Did the server end it, or is its answer late?
  ("coop_talk_check", [
    (try_begin),
      (eq, "$g_coop_dlg_kill", 1),
      (assign, "$g_coop_dlg_kill", 0),
      (call_script, "script_coop_talk_end", coop_od_server),
    (else_try),
      (eq, "$g_coop_od_wait", 1),
      (store_application_time, ":now"),
      (val_sub, ":now", "$g_coop_od_ms"),
      (neg|is_between, ":now", 0, coop_dlg_reply_ms),
      (call_script, "script_coop_talk_end", coop_od_late),
    (try_end),
  ]),

  # Native setup_talk_info and setup_talk_info_companions: what the engine shows with the cursor on the speaker. The value came with
  # the line, see coop_talk_bar.
  ("coop_talk_info", [
    (try_begin),
      (is_between, "$g_coop_dlg_bar", 1, coop_talk_bar_morale + 101),
      (str_store_troop_name, s61, "$g_coop_dlg_troop"), (str_store_string, s61, "@{!} {s61}"),
      (try_begin),
        (ge, "$g_coop_dlg_bar", coop_talk_bar_morale),
        (store_sub, reg1, "$g_coop_dlg_bar", coop_talk_bar_morale),
        (str_store_string, s62, "str_morale_reg1"), (str_clear, s63),
      (else_try),
        (store_sub, reg1, "$g_coop_dlg_bar", coop_talk_bar_zero),
        (str_store_string, s62, "str_relation_reg1"),
        (call_script, "script_describe_relation_to_s63", reg1),
      (try_end),
      (talk_info_set_relation_bar, reg1),
      (talk_info_set_line, 0, s61), (talk_info_set_line, 1, s62), (talk_info_set_line, 3, s63),
      (talk_info_show, 1),
    (else_try),
      (talk_info_show, 0),
    (try_end),
  ]),

  # What the other one says. OUTPUT: s54
  ("coop_talk_line", [
    (assign, "$g_coop_od_on", 2),
    (call_script, "script_coop_talk_info"),
    (dict_get_str, s54, "$g_coop_dlg_dict", "@l", "@..."),
    (try_begin),
      (eq, "$g_coop_od_wait", 1),
      (assign, "$g_coop_od_shown", 0),
    (else_try),
      (assign, "$g_coop_od_fresh", 0),
      (assign, "$g_coop_od_shown", 2),
      (eq, "$g_coop_dlg_n", 1),
      (eq, "$g_coop_dlg_close", 0),
      # The engine does not show a single row, only "click to continue"
      (assign, "$g_coop_od_shown", 1),
      (dict_get_str, s55, "$g_coop_dlg_dict", "@o0", "@..."),
      (str_store_string, s54, "@{s54}^^- {s55}"),
    (try_end),
  ]),

  # INPUT: row, 255 = the last line was read
  ("coop_talk_pick", [
    (store_script_param, ":row", 1),
    (call_script, "script_coop_talk_check"),
    (try_begin),
      (eq, "$g_coop_od_end", 0),
      (eq, "$g_coop_od_wait", 0),
      (try_begin),
        (eq, "$g_coop_od_fresh", 1), # these rows are old, the new ones come now
        (try_begin), (eq, ":row", 255), (assign, "$g_coop_od_again", 1), (call_script, "script_coop_talk_end", coop_od_read), (try_end),
      (else_try),
        (eq, ":row", 255),
        (try_begin), (eq, "$g_coop_dlg_close", 0), (call_script, "script_coop_client_dlg_pick_any", 255), (try_end),
        (call_script, "script_coop_talk_end", coop_od_read),
      (else_try),
        (assign, "$g_coop_od_wait", 1),
        (store_application_time, "$g_coop_od_ms"),
        (call_script, "script_coop_client_dlg_pick_any", ":row"),
        (call_script, "script_coop_link_client_log", 147, ":row"),
      (try_end),
    (try_end),
  ]),

  # The engine creates nobody in this mission on a client, so the other one is created here
  ("coop_talk_spawn", [
    (try_begin),
      (eq, "$g_coop_od_npc", -1),
      (entry_point_get_position, pos1, 17), # where Native puts the other party
      (set_spawn_position, pos1),
      (assign, reg0, -1),
      (spawn_agent, "$g_coop_dlg_troop"),
      (assign, "$g_coop_od_npc", reg0),
      (try_begin),
        (this_or_next|lt, "$g_coop_od_npc", 0),
        (neg|agent_is_active, "$g_coop_od_npc"),
        (assign, "$g_coop_od_npc", -2),
        (call_script, "script_coop_talk_end", coop_od_no_npc),
      (try_end),
      (call_script, "script_coop_link_client_log", 146, "$g_coop_od_npc"),
    (try_end),
  ]),

  # Every frame of the window
  ("coop_talk_frame", [
    (assign, "$g_coop_od_on", 2),
    (call_script, "script_coop_talk_spawn"),
    (call_script, "script_coop_talk_check"),
    (try_begin),
      (eq, "$g_coop_od_end", 0),
      (eq, "$g_coop_od_wait", 0),
      (key_clicked, key_escape),
      (try_begin), (eq, "$g_coop_dlg_close", 0), (call_script, "script_coop_client_dlg_pick_any", 255), (try_end),
      (call_script, "script_coop_talk_end", coop_od_escape),
    (try_end),
    (try_begin),
      (conversation_screen_is_active),
      (try_begin),
        (ge, "$g_coop_od_npc", 0),
        (eq, "$g_coop_od_speaker", 0),
        (assign, "$g_coop_od_speaker", 1),
        (set_conversation_speaker_agent, "$g_coop_od_npc"),
      (try_end),
      # The same as a click while no row is on the screen. With two or more rows the engine keeps it until a row is clicked.
      (assign, ":go", 0),
      (try_begin),
        (gt, "$g_coop_od_end", 0),
        (assign, ":go", 1),
      (else_try),
        (eq, "$g_coop_od_fresh", 1),
        (le, "$g_coop_od_shown", 1),
        (assign, ":go", 1),
      (try_end),
      (eq, ":go", 1),
      (conversation_screen_auto_update_choice),
    (try_end),
  ]),

  # The window of before L11d2
  ("coop_talk_old", [
    (call_script, "script_coop_client_dlg_show"),
    (try_begin),
      (eq, reg0, 0),
      (assign, "$g_coop_dlg_kill", 1),
      (start_presentation, "prsnt_coop_dialog"),
    (try_end),
  ]),

  # A whole line of the server is here: in which window?
  ("coop_talk_show", [
    (try_begin), (gt, "$g_coop_od_on", 0), (call_script, "script_coop_talk_check"), (try_end),
    (try_begin),
      (gt, "$g_coop_od_on", 0),
      (try_begin),
        (gt, "$g_coop_od_end", 0),
        (assign, "$g_coop_od_again", 1), # the window is closing, this line opens it again from the map
      (else_try),
        (assign, "$g_coop_od_fresh", 1),
        (assign, "$g_coop_od_wait", 0),
      (try_end),
    (else_try),
      (neg|multiplayer_is_server),
      (assign, ":scene", 0),
      (try_begin), (neg|multiplayer_is_campaign), (eq, "$g_coop_cur_battle_mode", 1), (assign, ":scene", 1), (try_end),
      (assign, ":ok", ":scene"),
      (try_begin), (multiplayer_is_campaign), (assign, ":ok", 1), (try_end),
      (eq, ":ok", 1),
      (neg|is_presentation_active, "prsnt_coop_dialog"), # the old window is open and shows this line too
      # No map_free here: this runs from a message, where it always fails. The engine opens the window at the next frame of the map by itself.
      (assign, ":why", 0),
      (try_begin), (eq, "$g_coop_od_off", 1), (assign, ":why", 1),
      (else_try), (neg|is_between, "$g_coop_dlg_troop", 1, len(troops)), (assign, ":why", 2),
      (else_try), (neg|is_between, "$g_coop_dlg_n", 0, 21), (assign, ":why", 3), # module_dialogs.py has 20 rows
      (else_try), (neq, "$g_coop_peer_token", 0), (assign, ":why", 4), # ponytail: talks between players keep the old window
      (else_try), (eq, ":scene", 1), (eq, "$g_coop_music", coop_scene_arena), (assign, ":why", 11),
      (else_try), (eq, ":scene", 1), (neg|agent_is_active, "$g_coop_dlg_agent"), (assign, ":why", 10),
      (else_try), (eq, ":scene", 1), (agent_get_troop_id, ":t", "$g_coop_dlg_agent"), (neq, ":t", "$g_coop_dlg_troop"), (assign, ":why", 10),
      (else_try), (eq, ":scene", 0), (neq, "$nr_window", 0), (assign, ":why", 5), # these three belong to the map
      (else_try), (eq, ":scene", 0), (neq, "$g_coop_nm_active", 0), (assign, ":why", 6),
      (else_try), (eq, ":scene", 0), (neq, "$g_coop_in_center", 0), (assign, ":why", 7),
      (else_try), (is_presentation_active, "prsnt_coop_loading"), (assign, ":why", 8),
      (else_try), (is_presentation_active, "prsnt_coop_battle_join"), (assign, ":why", 9),
      (try_end),
      (try_begin), (gt, ":why", 0), (call_script, "script_coop_link_client_log", 151, ":why"), (try_end),
      (eq, ":why", 0),
      (assign, "$g_coop_od_on", 1),
      (assign, "$g_coop_od_end", 0),
      (assign, "$g_coop_od_wait", 0),
      (assign, "$g_coop_od_fresh", 0),
      (assign, "$g_coop_od_again", 0),
      (assign, "$g_coop_od_shown", 2),
      (assign, "$g_coop_od_npc", -1),
      (assign, "$g_coop_od_speaker", 0),
      (assign, "$g_coop_dlg_kill", 0),
      (store_application_time, "$g_coop_od_ms"),
      (try_begin),
        (eq, ":scene", 1),
        (assign, "$g_coop_od_scene", 1), # the first row of dialogs leads from "start" to coop_talk
        (assign, "$g_coop_od_npc", "$g_coop_dlg_agent"),
        (start_mission_conversation, "$g_coop_dlg_troop"),
      (else_try),
        (assign, "$g_coop_od_scene", 0),
        (start_map_conversation, "$g_coop_dlg_troop", -1, 1, talk_state()),
      (try_end),
      (call_script, "script_coop_link_client_log", 145, "$g_coop_dlg_troop"),
    (else_try),
      (call_script, "script_coop_talk_old"),
    (try_end),
  ]),

  # Is the window gone, or did it never open? On the map and in a scene. One failure only costs that talk, two in a row turn the window off.
  ("coop_talk_watch", [
    (neg|conversation_screen_is_active),
    (assign, ":failed", 0),
    (try_begin),
      (eq, "$g_coop_od_on", 2),
      (assign, "$g_coop_od_on", 0),
      (call_script, "script_coop_link_client_log", 149, "$g_coop_od_end"),
      (try_begin),
        (eq, "$g_coop_od_end", coop_od_no_npc),
        (assign, ":failed", 1),
      (else_try),
        (assign, "$g_coop_od_fails", 0),
        (eq, "$g_coop_od_again", 1),
        (assign, "$g_coop_od_again", 0),
        (assign, "$g_coop_dlg_kill", 0),
        (call_script, "script_coop_talk_show"),
      (try_end),
    (else_try),
      (eq, "$g_coop_od_on", 1),
      (store_application_time, ":now"),
      (val_sub, ":now", "$g_coop_od_ms"),
      (neg|is_between, ":now", 0, 3000),
      (assign, "$g_coop_od_on", 0), # it did not open
      (call_script, "script_coop_link_client_log", 149, -1),
      (assign, ":failed", 1),
    (try_end),
    (try_begin),
      (eq, ":failed", 1),
      (val_add, "$g_coop_od_fails", 1),
      (try_begin), (ge, "$g_coop_od_fails", 2), (assign, "$g_coop_od_off", 1), (try_end),
      (display_message, "str_coop_l11_talk_failed", 0xFFFFE680),
      (eq, "$g_coop_dlg_kill", 0),
      (neq, "$g_coop_od_end", coop_od_fight),
      (call_script, "script_coop_talk_old"),
    (try_end),
    (try_begin), (eq, "$g_coop_od_on", 0), (assign, "$g_coop_od_end", 0), (assign, "$g_coop_od_scene", 0), (try_end),
  ]),

  # Every frame of a scene while such a talk is on
  ("coop_talk_scene_frame", [
    (try_begin),
      (conversation_screen_is_active),
      (call_script, "script_coop_talk_frame"),
    (else_try),
      (call_script, "script_coop_talk_watch"),
    (try_end),
  ]),

  # Every frame of the map while such a talk is on, and with Ctrl held. The map stands still behind the window, so here the window is gone.
  ("coop_talk_map_frame", [
    (call_script, "script_coop_talk_watch"),
    (try_begin),
      (this_or_next|key_is_down, key_left_control), (key_is_down, key_right_control),
      (key_clicked, key_d),
      (map_free),
      (eq, "$g_coop_od_on", 0),
      (eq, "$g_coop_boot_guard_done", 1),
      (eq, "$g_coop_nm_active", 0), (eq, "$nr_window", 0), (eq, "$g_coop_in_center", 0),
      (neg|is_presentation_active, "prsnt_coop_dialog"),
      (neg|is_presentation_active, "prsnt_coop_loading"),
      (neg|is_presentation_active, "prsnt_coop_battle_join"),
      (neg|is_presentation_active, "prsnt_coop_chat"),
      (assign, "$g_coop_od_fails", 0),
      (store_sub, "$g_coop_od_off", 1, "$g_coop_od_off"),
      (store_sub, ":on", 1, "$g_coop_od_off"),
      (call_script, "script_coop_link_client_log", 150, ":on"),
      (try_begin),
        (eq, ":on", 1), (display_message, "str_coop_l11_talk_new", 0xFFFFE680),
      (else_try),
        (display_message, "str_coop_l11_talk_old", 0xFFFFE680),
      (try_end),
    (try_end),
  ]),
]

_text = [
  # Campaign server: a line about the world for everybody on the map. s66 = text
  ("coop_world_news", [
    (try_begin),
      (multiplayer_is_server), (multiplayer_is_campaign),
      (try_for_players, ":player", 1),
        (player_is_active, ":player"), (player_slot_ge, ":player", slot_player_coop_state, coop_state_hello_ok),
        (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
        (multiplayer_message_put_int, coop_msg_reg, 11, 4), (multiplayer_message_put_string, coop_msg_reg, s66),
        (multiplayer_send_composite_message_to_player, ":player", coop_ev_s2c_chat, coop_msg_reg),
      (try_end),
    (try_end),
  ]),

  # Battle server, end of ti_on_agent_hit: "Delivered 32 damage." The engine writes it only in single player (mbAgent::updateBlow),
  # so who struck and who was struck get the number. INPUT: who was hit, who hit him, damage that counts
  ("coop_btl_tell_blow", [
    (store_script_param, ":hurt", 1), (store_script_param, ":from", 2), (store_script_param, ":damage", 3),
    (try_begin),
      (gt, ":damage", 0), (ge, ":hurt", 0), (agent_is_active, ":hurt"),
      (val_min, ":damage", 4095),
      (assign, ":victim", ":hurt"), (assign, ":mount", 0),
      (try_begin),
        (neg|agent_is_human, ":hurt"), (agent_get_rider, ":victim", ":hurt"), (ge, ":victim", 0), (assign, ":mount", 1),
      (try_end),
      (assign, ":by", ":from"), (assign, ":charge", 0),
      (try_begin),
        (ge, ":from", 0), (agent_is_active, ":from"),
        (neg|agent_is_human, ":from"), (agent_get_rider, ":by", ":from"), (assign, ":charge", 1),
      (try_end),
      (store_add, ":line", coop_blow_received, ":mount"),
      (call_script, "script_coop_btl_blow_line", ":victim", ":line", ":damage"),
      (neq, ":by", ":victim"),
      (store_add, ":line", coop_blow_delivered, ":mount"),
      (try_begin), (eq, ":charge", 1), (assign, ":line", coop_blow_charged), (try_end),
      (call_script, "script_coop_btl_blow_line", ":by", ":line", ":damage"),
    (try_end),
  ]),

  # INPUT: agent, line, damage. Nothing for an agent no player leads.
  ("coop_btl_blow_line", [
    (store_script_param, ":agent", 1), (store_script_param, ":line", 2), (store_script_param, ":damage", 3),
    (try_begin),
      (ge, ":agent", 0), (agent_is_active, ":agent"), (agent_is_human, ":agent"), (neg|agent_is_non_player, ":agent"),
      (agent_get_player_id, ":player", ":agent"), (ge, ":player", 0), (player_is_active, ":player"),
      (multiplayer_message_init, coop_msg_reg), (multiplayer_message_put_int, coop_msg_reg, 0, coop_bits_wse2_pad),
      (multiplayer_message_put_int, coop_msg_reg, coop_act_blow, 4),
      (multiplayer_message_put_int, coop_msg_reg, ":line", 3), (multiplayer_message_put_int, coop_msg_reg, ":damage", 12),
      (multiplayer_send_composite_message_to_player, ":player", coop_ev_btl_s2c_act, coop_msg_reg),
    (try_end),
  ]),

  # Client: the texts and colours of Native
  ("coop_client_blow", [
    (multiplayer_cur_message_get_int, ":line", 3), (multiplayer_cur_message_get_int, reg1, 12),
    (try_begin), (eq, ":line", coop_blow_received), (display_message, "str_coop_l12_received", 0xFFE0C0C0),
    (else_try), (eq, ":line", coop_blow_received + 1), (display_message, "str_coop_l12_received_horse", 0xFFE0C0C0),
    (else_try), (eq, ":line", coop_blow_delivered), (display_message, "str_coop_l12_delivered", 0xFFFFFEFB),
    (else_try), (eq, ":line", coop_blow_delivered + 1), (display_message, "str_coop_l12_delivered_horse", 0xFFFFFEFB),
    (else_try), (eq, ":line", coop_blow_charged), (display_message, "str_coop_l12_charged", 0xFFFFFEFB),
    (try_end),
  ]),
]

coop_v49_scripts = _arena + _names + _lords + _siege + _fled + _clock + _meet + _v51 + _promote + _l5 + _camera + _foes + _pause + _talk + _text

# The button of the time. The map window itself opens the LAST presentation of the module and gives it its turns (tools/map_button.py), so:
# nothing may come behind it in module_presentations.py; no operation that opens, ends or asks for a presentation; and overlay operations
# only from the triggers here, because outside of them they meet a null pointer. The rest talks to it through $g_coop_tm_dirty, _anim and _f_*.
def _overlay(var, x, y, size, height=None):
  return [(position_set_x, pos1, size), (position_set_y, pos1, height or size), (overlay_set_size, var, pos1),
          (position_set_x, pos1, x), (position_set_y, pos1, y), (overlay_set_position, var, pos1)]

_wave = lambda period: [ # ":wave" goes 0..1000..0
  (store_mod, ":wave", ":now", period), (val_mul, ":wave", 2000), (val_div, ":wave", period),
  (try_begin), (gt, ":wave", 1000), (val_mul, ":wave", -1), (val_add, ":wave", 2000), (try_end)]

coop_time_presentations = [
  ("coop_time", prsntf_manual_end_only, 0, [
    (ti_on_presentation_load, [
      (assign, ":unit", 1), (convert_to_fixed_point, ":unit"), (set_fixed_point_multiplier, 1000),
      (assign, "$g_coop_tm_hover", 0), (assign, "$g_coop_tm_shown", 0), (assign, "$g_coop_tm_anim", 0),
      (assign, "$g_coop_tm_colour", 0), (assign, "$g_coop_tm_alpha", 0),
      (create_image_button_overlay, "$g_coop_tm_o_button", "mesh_coop_time_light", "mesh_coop_time_dark"),
      (create_mesh_overlay, "$g_coop_tm_o_dark", "mesh_coop_time_dark"), # a picture takes no click: the button under it gets it
      (create_text_overlay, "$g_coop_tm_o_label", "str_empty_string", tf_center_justify),
  ] + _overlay("$g_coop_tm_o_label", coop_tm_x, coop_tm_label_y, 1175) + [
      (create_text_overlay, "$g_coop_tm_o_line", "str_empty_string", tf_right_align | tf_with_outline), (overlay_set_color, "$g_coop_tm_o_line", 0xFFF3E6C4),
  ] + _overlay("$g_coop_tm_o_line", coop_tm_right, coop_tm_line_y, 930) + [
      (overlay_set_display, "$g_coop_tm_o_button", 0), (overlay_set_display, "$g_coop_tm_o_dark", 0),
      (overlay_set_display, "$g_coop_tm_o_label", 0), (overlay_set_display, "$g_coop_tm_o_line", 0),
      (try_for_range, ":i", 0, coop_max_players), # the numbers of overlays follow one another
        (create_mesh_overlay, ":off", "mesh_checkbox_off"), (create_mesh_overlay, ":on", "mesh_checkbox_on"),
        (position_set_x, pos1, 889), (position_set_y, pos1, 889), (overlay_set_size, ":off", pos1), (overlay_set_size, ":on", pos1),
        (overlay_set_display, ":off", 0), (overlay_set_display, ":on", 0),
        (try_begin), (eq, ":i", 0), (assign, "$g_coop_tm_o_ticks", ":off"), (try_end),
      (try_end),
      (try_for_range, ":i", 0, coop_max_players),
        (create_text_overlay, ":line", "str_empty_string", tf_right_align | tf_with_outline),
        (position_set_x, pos1, 830), (position_set_y, pos1, 830), (overlay_set_size, ":line", pos1), (overlay_set_display, ":line", 0),
        (try_begin), (eq, ":i", 0), (assign, "$g_coop_tm_o_list", ":line"), (try_end),
      (try_end),
      (call_script, "script_coop_time_place", 0, 0, 1000),
      (set_fixed_point_multiplier, ":unit"),
    ]),
    (ti_on_presentation_event_state_change, [
      (store_trigger_param_1, ":object"),
      (eq, ":object", "$g_coop_tm_o_button"), (eq, "$g_coop_tm_shown", 1),
      (call_script, "script_coop_time_space"),
    ]),
    (ti_on_presentation_mouse_enter_leave, [
      (store_trigger_param_1, ":object"), (store_trigger_param_2, ":left"),
      (eq, ":object", "$g_coop_tm_o_button"),
      (store_sub, "$g_coop_tm_hover", 1, ":left"), (assign, "$g_coop_tm_dirty", 1),
    ]),
    (ti_on_presentation_run, [
      (assign, ":unit", 1), (convert_to_fixed_point, ":unit"), (set_fixed_point_multiplier, 1000),
      (store_application_time, ":now"),
      (assign, ":show", 0),
      (try_begin),
        (eq, "$g_coop_tm_known", 1), (eq, "$g_coop_resting", 0), (eq, "$g_coop_boot_guard_done", 1),
        (eq, "$g_coop_nm_active", 0), (eq, "$nr_window", 0), (eq, "$g_coop_in_center", 0), (gt, "$g_coop_my_party", 0),
        (assign, ":show", 1),
      (try_end),
      (try_begin),
        (neq, ":show", "$g_coop_tm_shown"), (assign, "$g_coop_tm_shown", ":show"),
        (overlay_set_display, "$g_coop_tm_o_button", ":show"), (overlay_set_display, "$g_coop_tm_o_label", ":show"),
        (assign, "$g_coop_tm_dirty", 1),
        (eq, ":show", 0),
        (assign, "$g_coop_tm_hover", 0), # the button is gone, and so is the message that the mouse has left it
        (overlay_set_display, "$g_coop_tm_o_dark", 0), (overlay_set_display, "$g_coop_tm_o_line", 0),
        (store_add, ":end", "$g_coop_tm_o_list", coop_max_players),
        (try_for_range, ":i", "$g_coop_tm_o_ticks", ":end"), (overlay_set_display, ":i", 0), (try_end),
      (try_end),
      (try_begin),
        (eq, ":show", 1),
        (try_begin),
          (gt, "$g_coop_tm_f_text", 0), (store_sub, ":since", ":now", "$g_coop_tm_f_ms"), (neg|is_between, ":since", 0, coop_time_flash_ms),
          (assign, "$g_coop_tm_f_text", 0), (assign, "$g_coop_tm_dirty", 1),
        (try_end),
        (try_begin), (eq, "$g_coop_tm_dirty", 1), (call_script, "script_coop_time_draw"), (try_end),
        # one movement
        (try_begin),
          (gt, "$g_coop_tm_anim", 0),
          (store_sub, ":since", ":now", "$g_coop_tm_anim_ms"),
          (assign, ":ms", 340),
          (try_begin), (eq, "$g_coop_tm_anim", 2), (assign, ":ms", 300), (else_try), (eq, "$g_coop_tm_anim", 3), (assign, ":ms", 220),
          (else_try), (eq, "$g_coop_tm_anim", 4), (assign, ":ms", 260), (try_end),
          (assign, ":dx", 0), (assign, ":dy", 0), (assign, ":size", 1000),
          (try_begin),
            (neg|is_between, ":since", 0, ":ms"), (assign, "$g_coop_tm_anim", 0),
          (else_try),
            (eq, "$g_coop_tm_anim", 4),
            (store_div, ":part", ":since", 65), (store_mod, ":dx", ":part", 2), (val_mul, ":dx", 10), (val_sub, ":dx", 5), # -5, 5, -5, 5
          (else_try),
            (store_mul, ":wave", ":since", 2000), (val_div, ":wave", ":ms"),
            (try_begin), (gt, ":wave", 1000), (val_mul, ":wave", -1), (val_add, ":wave", 2000), (try_end),
            (try_begin), (eq, "$g_coop_tm_anim", 1), (store_mul, ":size", ":wave", 130), (val_div, ":size", 1000), (val_add, ":size", 1000),
            (else_try), (eq, "$g_coop_tm_anim", 2), (store_mul, ":size", ":wave", -70), (val_div, ":size", 1000), (val_add, ":size", 1000),
            (else_try), (store_mul, ":dy", ":wave", -3), (val_div, ":dy", 1000),
            (try_end),
          (try_end),
          (call_script, "script_coop_time_place", ":dx", ":dy", ":size"),
        (try_end),
        # the pulse: warm at the fast speed, grey while he is asked for it, the word while the world stands
        (assign, ":colour", 0xFFFFFFFF), (assign, ":alpha", 255),
        (try_begin),
          (gt, "$g_coop_tm_speed", 1),
  ] + _wave(1500) + [
          (store_mul, ":g", ":wave", 45), (val_div, ":g", 1000), (val_add, ":g", 210),
          (store_mul, ":b", ":wave", 105), (val_div, ":b", 1000), (val_add, ":b", 150),
          (store_mul, ":colour", ":g", 256), (val_add, ":colour", ":b"), (val_add, ":colour", 0xFFFF0000),
        (else_try),
          (eq, "$g_coop_tm_speed", 0),
  ] + _wave(2200) + [
          (store_mul, ":alpha", ":wave", 140), (val_div, ":alpha", 1000), (val_add, ":alpha", 115),
        (else_try),
          (eq, "$g_coop_tm_busy", 0), (gt, "$g_coop_tm_asks", 0),
          (call_script, "script_coop_time_row", "$g_coop_my_party"), (eq, reg1, 0), (eq, reg2, 1),
  ] + _wave(1000) + [
          (store_mul, ":g", ":wave", 70), (val_div, ":g", 1000), (val_add, ":g", 185),
          (store_mul, ":colour", ":g", 0x010101), (val_add, ":colour", 0xFF000000),
        (try_end),
        (try_begin), (neq, ":colour", "$g_coop_tm_colour"), (assign, "$g_coop_tm_colour", ":colour"), (overlay_set_color, "$g_coop_tm_o_button", ":colour"), (try_end),
        (try_begin), (neq, ":alpha", "$g_coop_tm_alpha"), (assign, "$g_coop_tm_alpha", ":alpha"), (overlay_set_alpha, "$g_coop_tm_o_label", ":alpha"), (try_end),
      (try_end),
      (set_fixed_point_multiplier, ":unit"),
    ]),
  ]),
]

coop_v49_strings = [
  ("coop_v49_ad_talk", "{s1} stands beside you in the arena."),
  ("coop_v49_ad_own", "I challenge you to a duel, with our own weapons."),
  ("coop_v49_ad_arena", "I challenge you to a duel, with the weapons of the arena."),
  ("coop_v49_ad_not", "Nothing for now. Farewell."),
  ("coop_v49_ad_asked_own", "{s1} challenges you to a duel. Each of you fights with his own weapons, everybody else looks on. Do you accept?"),
  ("coop_v49_ad_asked_arena", "{s1} challenges you to a duel. You both get the same weapons of the arena, everybody else looks on. Do you accept?"),
  ("coop_v49_ad_yes", "I accept. To the sands!"),
  ("coop_v49_ad_no", "Not now."),
  ("coop_v49_ad_sent", "You have challenged {s1}. Waiting for an answer."),
  ("coop_v49_ad_refused", "{s1} does not want to fight a duel now."),
  ("coop_v49_ad_busy", "{s1} has not answered another challenge yet."),
  ("coop_v49_ad_late", "The challenge is no longer open."),
  ("coop_v49_ad_wait", "Another bout is under way in the arena. Wait until it is over."),
  ("coop_v49_ad_begins", "DUEL: {s1} against {s2}! It begins in three seconds."),
  ("coop_v49_ad_won", "DUEL: {s1} has beaten {s2}!"),
  ("coop_v49_ad_draw", "DUEL: neither {s1} nor {s2} has won. It is a draw."),
  ("coop_v49_ad_left", "DUEL: one of the two has left the arena. The duel is over."),
  ("coop_v49_lord_asks", "{s55} has left his king and asks to serve you. He waits in the hall of {s56}: speak to him to accept or refuse him."),
  ("coop_v49_lord_asks_later", "{s55} has left his king and asks to serve you. As soon as you own a castle or a town he waits in its hall."),
  ("coop_v49_gate_shut", "The place is besieged and its gates are shut, nobody gets in now. When the assault begins you can join the fight from outside."),
  ("coop_v49_arena_keys", "Walk up to another player and press F to challenge him to a duel. The tournament master arranges the other bouts."),
  ("coop_v50_worn", "{s1} (worn)"),
  ("coop_l11_pause_on", "The world stands still. It goes on when you click where you want to go, or press Space."),
  ("coop_l11_pause_off", "The world goes on."),
  ("coop_l17_pause_by", "{s55} stopped the world."),
  ("coop_tm_more", "{s55} and {reg10} more"),
  # one for each coop_ts_*, in that order
  ("coop_tm_off", "offline"),
  ("coop_tm_loads", "joining"),
  ("coop_tm_stands", "standing"),
  ("coop_tm_waits", "waiting"),
  ("coop_tm_rides", "riding"),
  ("coop_tm_rests", "resting"),
  ("coop_tm_window", "in a menu"),
  ("coop_tm_fight", "in battle"),
  ("coop_tm_visit", "visiting a place"),
  ("coop_tm_row", "{s55}: {s56}{reg10?, %dx:}" % coop_fast_times),
  ("coop_tm_paused", "Paused"),
  ("coop_tm_paused_by", "Paused by {s55}"),
  ("coop_tm_press", "Press Ctrl for %dx" % coop_fast_times),
  ("coop_tm_agree", "%dx: {reg12} of {reg13} agree" % coop_fast_times),
  ("coop_tm_wants", "{s55} {reg11?want:wants} %dx (Ctrl)" % coop_fast_times),
  ("coop_tm_fast", "%dx" % coop_fast_times),
  ("coop_tm_rest_fast", "%dx" % coop_rest_times),
  ("coop_tm_slow", "1x"),
  ("coop_tm_all", "%dx: everyone agrees" % coop_fast_times),
  ("coop_tm_all_rest", "%dx: everyone is resting" % coop_rest_times),
  ("coop_tm_slow_busy", "1x: {s55} {reg11?are:is} {s56}"),
  ("coop_tm_took_back", "1x: {s55} took back %dx" % coop_fast_times),
  ("coop_tm_slow_no", "1x: {s55} {reg11?have:has} not agreed"),
  ("coop_tm_ended", "{s55} ended the pause"),
  ("coop_tm_no_paused", "Paused: press Space first"),
  ("coop_tm_idle", "Nobody is moving"),
  ("coop_tm_no_busy", "No %dx: {s55} {reg11?are:is} {s56}" % coop_fast_times),
  ("coop_l11_talk_over", "This talk is over. Click any answer to close the window."),
  ("coop_l20_no_answer", "No answer. Press F again."),
  ("coop_l11_talk_new", "Talks on the map: original window. Ctrl+D goes back to the usual one."),
  ("coop_l11_talk_old", "Talks on the map: usual window."),
  ("coop_l11_talk_failed", "The original talk window did not work. The usual window is back."),
  # L12: word for word the lines of Native (languages/en/ui.csv)
  ("coop_l12_received", "Received {reg1} damage."),
  ("coop_l12_received_horse", "Horse received {reg1} damage."),
  ("coop_l12_delivered", "Delivered {reg1} damage."),
  ("coop_l12_delivered_horse", "Delivered {reg1} damage to horse."),
  ("coop_l12_charged", "Horse charged for {reg1} damage."),
  ("coop_l12_killed", "{s52} killed by {s53}."),
  ("coop_l12_dead", "{s52} fell dead."),
  ("coop_l12_knocked", "{s52} knocked unconscious by {s53}."),
  ("coop_l12_out", "{s52} fell unconscious."),
]
