# Numeric, local diagnostics only. App time is meaningful inside the same process.
from header_common import *
from header_operations import *
from module_constants import *
from module_coop_constants import *

# Measuring logs for two open bugs: how the street walkers move on both sides, and how late a key of the map is answered.
coop_walk_rows_max = 20 # per scene and per side
coop_key_rows_max = 60 # per session
coop_key_wait_ms = 5000 # a press with no new state after this is forgotten

coop_probe_scripts = [
  # Three walkers of a street, from the moment a player stands in the scene. Server and client pick the same agents.
  ("coop_walk_log", [
    (assign, ":here", 0),
    (try_begin),
      (multiplayer_is_server),
      (try_for_players, ":p", 1),
        (player_is_active, ":p"), (player_get_agent_id, ":pa", ":p"), (ge, ":pa", 0),
        (assign, ":here", 1),
      (try_end),
    (else_try),
      (multiplayer_get_my_player, ":p"), (ge, ":p", 0), (player_is_active, ":p"),
      (player_get_agent_id, ":pa", ":p"), (ge, ":pa", 0),
      (assign, ":here", 1),
    (try_end),
    (eq, ":here", 1),
    (set_fixed_point_multiplier, 100),
    (assign, ":seen", 0),
    (try_for_agents, ":agent"),
      (lt, ":seen", 3), (lt, "$g_coop_walk_rows", coop_walk_rows_max),
      (agent_is_active, ":agent"), (agent_is_human, ":agent"), (agent_is_alive, ":agent"),
      (agent_get_troop_id, ":troop", ":agent"), (is_between, ":troop", walkers_begin, walkers_end),
      (val_add, ":seen", 1), (val_add, "$g_coop_walk_rows", 1),
      (agent_get_speed, pos1, ":agent"), (position_get_x, ":x", pos1), (position_get_y, ":y", pos1),
      (store_mul, ":speed", ":x", ":x"), (val_mul, ":y", ":y"), (val_add, ":speed", ":y"),
      (convert_to_fixed_point, ":speed"), (store_sqrt, ":speed", ":speed"), (convert_from_fixed_point, ":speed"),
      (assign, reg1, ":agent"), (assign, reg2, ":troop"), (assign, reg3, ":speed"),
      (try_begin),
        (multiplayer_is_server),
        (str_store_string, s59, "@[COOP-WALK] side=server agent={reg1} troop={reg2} speed={reg3}"),
      (else_try),
        (agent_get_animation, reg4, ":agent", 0), # lower body
        (str_store_string, s59, "@[COOP-WALK] side=client agent={reg1} troop={reg2} speed={reg3} anim={reg4}"),
      (try_end),
      (call_script, "script_coop_metric_write"),
    (try_end),
  ]),
  # Client, map. A key that asks for another pace of the world: 1 = space, 2 = Ctrl down, 3 = Ctrl up, 4 = click while it stands.
  ("coop_key_mark", [
    (store_script_param_1, ":kind"),
    (assign, "$g_coop_key_kind", ":kind"),
    (store_application_time, "$g_coop_key_ms"),
    (assign, "$g_coop_key_paused", "$g_coop_paused"),
  ]),
  # Every frame: has the new state arrived?
  ("coop_key_seen", [
    (try_begin), # never fails: the frame script that calls it would end here
      (gt, "$g_coop_key_kind", 0),
      (store_application_time, ":now"), (store_sub, ":ms", ":now", "$g_coop_key_ms"),
      (try_begin),
        (neg|is_between, ":ms", 0, coop_key_wait_ms),
        (assign, "$g_coop_key_kind", 0),
      (else_try),
        (neq, "$g_coop_paused", "$g_coop_key_paused"),
        (try_begin),
          (lt, "$g_coop_key_rows", coop_key_rows_max),
          (val_add, "$g_coop_key_rows", 1),
          (try_begin), (eq, "$g_coop_key_kind", 1), (str_store_string, s58, "@space"),
          (else_try), (eq, "$g_coop_key_kind", 2), (str_store_string, s58, "@ctrl"),
          (else_try), (eq, "$g_coop_key_kind", 3), (str_store_string, s58, "@release"),
          (else_try), (str_store_string, s58, "@click"),
          (try_end),
          (assign, reg1, ":ms"),
          (str_store_string, s59, "@[COOP-KEY] key={s58} ms={reg1}"),
          (call_script, "script_coop_metric_write"),
        (try_end),
        (assign, "$g_coop_key_kind", 0),
      (try_end),
    (try_end),
  ]),
]

coop_link_scripts = [
  ("coop_link_log", [
    (store_script_param, ":stage", 1), (store_script_param, ":conn", 2),
    (store_script_param, ":slot", 3), (store_script_param, ":bid", 4),
    (store_script_param, ":generation", 5), (store_script_param, ":kind", 6),
    (store_script_param, ":code", 7),
    (assign, ":r1", reg1), (assign, ":r2", reg2), (assign, ":r3", reg3),
    (assign, ":r4", reg4), (assign, ":r5", reg5), (assign, ":r6", reg6),
    (assign, ":r7", reg7), (assign, ":r8", reg8),
    (assign, reg1, ":stage"), (assign, reg2, ":conn"), (assign, reg3, ":slot"),
    (val_max, ":bid", 0), (val_max, ":generation", 0),
    (assign, reg4, ":bid"), (assign, reg5, ":generation"), (assign, reg6, ":kind"),
    (store_application_time, reg7), (assign, reg8, ":code"),
    (str_store_string, s59, "@[COOP-LINK] stage={reg1} conn={reg2} slot={reg3} bid={reg4} gen={reg5} kind={reg6} t_ms={reg7} code={reg8}"),
    (call_script, "script_coop_metric_write"),
    (assign, reg1, ":r1"), (assign, reg2, ":r2"), (assign, reg3, ":r3"),
    (assign, reg4, ":r4"), (assign, reg5, ":r5"), (assign, reg6, ":r6"),
    (assign, reg7, ":r7"), (assign, reg8, ":r8"),
  ]),
  ("coop_link_client_log", [
    (store_script_param, ":stage", 1), (store_script_param, ":code", 2),
    (multiplayer_get_my_player, ":me"),
    (assign, ":slot", -1), (assign, ":bid", 0), (assign, ":kind", 0),
    (try_begin),
      (gt, "$g_coop_cur_battle_id", 0),
      (assign, ":bid", "$g_coop_cur_battle_id"),
      (assign, ":slot", "$g_coop_cur_battle_slot"),
      (assign, ":kind", "$g_coop_cur_battle_mode"),
    (try_end),
    # The client has bid and slot from 207. Only the campaign/worker knows generation.
    (call_script, "script_coop_link_log", ":stage", ":me", ":slot", ":bid", 0, ":kind", ":code"),
  ]),
  # This runs only until the first free map frame after HELLO and the initial context reply.
  ("coop_link_map_frame", [
    (try_begin),
      (eq, "$g_coop_link_map_state", 0),
      (assign, "$g_coop_link_map_state", 1),
      (call_script, "script_coop_link_client_log", 100, 0),
    (try_end),
    (try_begin),
      (eq, "$g_coop_link_map_state", 3),
      (map_free), (eq, "$g_coop_nm_active", 0), (eq, "$nr_window", 0),
      (eq, "$g_coop_creating_char", 0), (eq, "$g_coop_in_center", 0),
      (neg|is_presentation_active, "prsnt_coop_loading"),
      (neg|is_presentation_active, "prsnt_coop_dialog"),
      (multiplayer_get_my_player, ":me"), (ge, ":me", 0), (player_is_active, ":me"),
      (assign, ":party", "$g_coop_my_party"), (gt, ":party", 0), (party_is_active, ":party"),
      (player_get_troop_id, ":actor", ":me"), (ge, ":actor", 0),
      (assign, "$g_coop_link_map_state", 4),
      (call_script, "script_coop_link_client_log", 104, 0),
    (try_end),
  ]),
  # The first local frame with a living, owned agent, a HUD and no loading overlay.
  ("coop_link_scene_frame", [
    (try_begin),
      (eq, "$g_coop_link_scene_state", 2),
      (eq, "$g_coop_btl_returning", 0),
      (neg|is_presentation_active, "prsnt_coop_loading"),
      (neg|is_presentation_active, "prsnt_coop_dialog"),
      (multiplayer_get_my_player, ":me"), (ge, ":me", 0), (player_is_active, ":me"),
      (player_get_agent_id, ":agent", ":me"), (ge, ":agent", 0),
      (agent_is_active, ":agent"), (agent_is_alive, ":agent"),
      (assign, "$g_coop_link_scene_state", 3),
      (call_script, "script_coop_link_client_log", 113, 0),
    (try_end),
  ]),
  # The server's first unblocked map frame is independent of the client's UI frame.
  ("coop_link_map_server", [
    (store_script_param_1, ":player"),
    (try_begin),
      (player_slot_eq, ":player", slot_player_coop_link_pending, 1),
      (call_script, "script_cf_coop_player_can_manage", ":player"),
      (player_get_party_id, ":party", ":player"),
      (party_slot_eq, ":party", slot_party_coop_encounter_locked, 0),
      (player_set_slot, ":player", slot_player_coop_link_pending, 2),
      (call_script, "script_coop_link_log", 123, ":player", -1, 0, 0, 0, 0),
    (try_end),
  ]),
  ("coop_metric_write", [
    (assign, ":source", -1),
    (try_begin),
      (multiplayer_is_server),
      (try_begin),
        (multiplayer_is_campaign), (assign, ":source", 0),
      (else_try),
        (store_add, ":source", "$g_coop_btl_slot", 1),
      (try_end),
    (try_end),
    # Never disturb operands owned by a caller. Measure only when the Lua stack is free.
    (try_begin),
      (lua_get_top, ":top"), (eq, ":top", 0),
      (lua_push_int, ":source"), (lua_push_str, s59),
      (lua_call, "@coop_metric_write", 2), (lua_set_top, 0),
    (try_end),
  ]),
]
