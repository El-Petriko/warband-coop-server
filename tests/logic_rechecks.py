"""A shared menu and a talk look at the condition of an option a second time, when it is picked. A condition that changes the
world would change it twice. This walks every checked condition, through the scripts it calls."""
import unittest

from test_coop_phase_ab import SCRIPTS, op

WRITES = ("party_set_slot troop_set_slot faction_set_slot quest_set_slot player_set_slot scene_set_slot item_set_slot "
          "party_template_set_slot troop_add_gold troop_remove_gold troop_add_item troop_remove_item troop_add_items "
          "troop_remove_items troop_clear_inventory party_add_members party_add_prisoners party_remove_members "
          "party_remove_members_wounded_first party_remove_prisoners party_clear party_join party_join_as_prisoner "
          "party_force_add_members party_force_add_prisoners set_relation party_set_faction troop_set_faction "
          "add_xp_to_troop add_xp_as_reward add_gold_to_party spawn_around_party remove_party disable_party enable_party "
          "party_relocate_near_party party_set_position party_set_ai_behavior party_set_ai_object set_party_creation_random_limits "
          "complete_quest succeed_quest fail_quest conclude_quest cancel_quest setup_quest_text troop_set_health "
          "party_set_morale party_set_extra_text party_set_flags troop_raise_attribute troop_raise_skill troop_set_inventory_slot "
          "troop_set_inventory_slot_modifier troop_inventory_slot_set_item_amount troop_join troop_join_as_prisoner "
          "add_companion_party remove_member_from_party remove_troops_from_prisoners party_add_template add_troop_to_site").split()
CODES = dict((getattr(op, name), name) for name in WRITES if hasattr(op, name))
# What may be written twice, and why: (script that writes, operation, what it writes to).
ALLOWED = {
    ("calculate_center_assailability_score", "faction_set_slot", ":faction_no"): "a score worked out again from the same world",
    ("cf_coop_bond", "troop_set_slot", ":lord"): "writes only for a change; a condition asks with 0 (no change of relation is reached, see below)",
    ("coop_dc_1240", "quest_set_slot", "qst_capture_enemy_hero"): "notes which prisoner he carries, the same one both times",
    ("coop_dc_2488", "party_add_members", "p_temp_party"): "a party to count in, cleared before",
    ("coop_dc_2488", "party_add_members", "p_temp_party_2"): "a party to count in, cleared before",
    ("coop_dc_872", "troop_set_slot", "$g_talk_troop"): "sets a slot to a fixed value",
    ("coop_works_load", "troop_set_slot", ":master"): "loads the baggage of this player; loaded already, it does nothing",
    ("coop_works_load", "troop_set_inventory_slot", ":master"): "the same load",
    ("coop_works_load", "troop_set_inventory_slot_modifier", ":master"): "the same load",
    ("coop_works_load", "troop_inventory_slot_set_item_amount", ":master"): "the same load",
}
CHECKS = {"coop_mnu_still": "coop_mc_", "coop_dlg_take": "coop_dc_"}


def walk(ops):
    """Every operation, inside the blocks of the simulator too."""
    for entry in ops:
        if isinstance(entry, (list, tuple)) and entry and isinstance(entry[0], int):
            yield entry[0] & 0x0FFFFFFF, entry[1:]
            for arg in entry[1:]:
                if isinstance(arg, (list, tuple)):
                    for found in walk(arg): yield found
        elif isinstance(entry, (list, tuple)):
            for found in walk(entry): yield found


def calls(ops):
    return [args[0][len("script_"):] for code, args in walk(ops) if code == op.call_script and isinstance(args[0], str)]


def effects(name, seen):
    """{(script that writes, operation, what it writes to)} reachable from this script; seen gets every script walked."""
    if name in seen or name not in SCRIPTS: return set()
    seen.add(name)
    found = set((name, CODES[code], str(args[0])) for code, args in walk(SCRIPTS[name]) if code in CODES)
    for other in calls(SCRIPTS[name]): found |= effects(other, seen)
    return found


class RecheckedConditionTests(unittest.TestCase):
    def test_the_walk_sees_a_write(self):
        self.assertIn("party_set_slot", [name for _, name, _ in effects("coop_server_rescue_done", set())])

    def test_no_rechecked_condition_changes_the_world(self):
        unexplained, walked = {}, set()
        for check, prefix in CHECKS.items():
            checked = sorted(set(n for n in calls(SCRIPTS[check]) if n.startswith(prefix)))
            self.assertGreater(len(checked), 100, check)
            for condition in checked:
                seen = set()
                for found in effects(condition, seen):
                    if found not in ALLOWED: unexplained.setdefault(found, []).append(condition)
                walked |= seen
        self.assertEqual({}, unexplained)
        self.assertNotIn("troop_change_relation_with_troop", walked)


if __name__ == "__main__":
    unittest.main()
