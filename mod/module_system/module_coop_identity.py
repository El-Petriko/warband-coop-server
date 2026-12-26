# -*- coding: utf-8 -*-
# Warband Co-op Campaign - server address and test identity (L3)
#
# Two test clients on one Steam account have the same unique id, and the server refuses the second one.
# With test_identity=1 in [Coop] of a SERVER ini, the client that arrives from 127.0.0.1 with the profile name CoopTest2
# gets a fixed id of its own. Only a program on the server's own computer can have that address, so nobody can use it
# from outside, not even on a server that has it switched on. The name alone gives nothing.
#
# Works with Python 2.7 (Module System) and Python 3.
from header_common import *
from header_operations import *

coop_test_identity_ip = "@127.0.0.1"
coop_test_identity_name = "@CoopTest2"
coop_test_identity_uid = 2000000002 # far above real ids, fits in 32 bits

# Every start and every load must run this: a saved game keeps global variables, and the setting may be gone since.
coop_test_identity_init = [
  (assign, "$g_coop_test_identity", 0),
  (str_store_module_setting, s2, "@test_identity", "@Coop"),
  (try_begin),
    (str_equals, s2, "@1"),
    (assign, "$g_coop_test_identity", 1),
    (str_store_string, s60, "@[COOP] TEST IDENTITY IS ON: only for a local test server"),
    (call_script, "script_coop_server_log"), # the campaign log shows only what this script writes
  (try_end),
  # L8: test_quiet_roads=1 next to it: nobody hunts the players on the map, or a session of two hours never ends.
  (assign, "$g_coop_test_quiet_roads", 0),
  (str_store_module_setting, s2, "@test_quiet_roads", "@Coop"),
  (try_begin),
    (eq, "$g_coop_test_identity", 1),
    (str_equals, s2, "@1"),
    (assign, "$g_coop_test_quiet_roads", 1),
    (str_store_string, s60, "@[COOP] TEST QUIET ROADS: nobody attacks players on the map"),
    (call_script, "script_coop_server_log"),
  (try_end),
]


def with_test_identity(block):
  """process_operations.py sends every block through here, so no player_get_unique_id can be forgotten.
  Changes no register but s67, and that only while the setting is on."""
  out = []
  for op in block:
    out.append(op)
    if isinstance(op, (tuple, list)) and op[0] == player_get_unique_id:
      uid, player = op[1], op[2]
      if uid == player:
        raise ValueError("player_get_unique_id must not overwrite its player: %r" % (op,))
      out += [
        (try_begin),
          (eq, "$g_coop_test_identity", 1),
          (gt, uid, 0),
          (str_store_player_ip, s67, player),
          (str_equals, s67, coop_test_identity_ip),
          (str_store_player_username, s67, player, 1), # 1 = the real one, not the name of the character
          (str_equals, s67, coop_test_identity_name),
          (assign, uid, coop_test_identity_uid),
        (try_end),
      ]
  return out


def coop_server_address(dest):
  """The host's address from [Coop] server_address in the client's ini, 127.0.0.1 when it is missing."""
  return [
    (str_store_module_setting, dest, "@server_address", "@Coop"),
    (try_begin),
      (str_is_empty, dest),
      (str_store_string, dest, "@127.0.0.1"),
    (try_end),
  ]
