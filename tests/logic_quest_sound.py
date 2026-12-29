"""The quest sounds on the client: the real server sync feeds the real client script, the engine is a small model."""
import unittest

from module_coop_constants import *
from module_constants import *
from test_coop_phase_ab import DialogueCampaign, ID_parties, ID_quests, ID_troops, op

A = ID_troops.trp_coop_player_00
Q = ID_quests.qst_deliver_message
SOUNDS = {op.succeed_quest: "succeeded", op.fail_quest: "failed", op.conclude_quest: "concluded",
          op.cancel_quest: "cancelled", op.complete_quest: "completed"}


class Engine(DialogueCampaign):
    """The quest checks of the engine, a failed quest too."""
    def early_op(self, code, args, get, put):
        states = self.__dict__.setdefault("quest_states", {})
        if code in (op.check_quest_succeeded, op.check_quest_failed, op.check_quest_concluded):
            want = {op.check_quest_succeeded: ("succeeded",), op.check_quest_failed: ("failed",),
                    op.check_quest_concluded: ("succeeded", "failed", "concluded")}[code]
            return states.get(get(args[0])) in want


class Client(Engine):
    """Keeps the quests of the engine. Every step of a quest is heard, stop_all_sounds cuts what plays."""
    def __init__(self):
        DialogueCampaign.__init__(self)
        self.is_server, self.heard = False, []

    def early_op(self, code, args, get, put):
        if code in SOUNDS:
            states, q = self.__dict__.setdefault("quest_states", {}), get(args[0])
            self.heard.append(SOUNDS[code])
            if code in (op.cancel_quest, op.complete_quest): self.active_quests.discard(q); states.pop(q, None)
            else: states[q] = SOUNDS[code]
            return True
        return Engine.early_op(self, code, args, get, put)

    def extra_op(self, code, args, get, put):
        if code == op.stop_all_sounds: del self.heard[:]
        elif code == op.multiplayer_cur_message_get_string: self.strings[args[0]] = next(self.message)
        elif code == op.setup_quest_text: pass
        elif code == op.dict_set_str: self.dictionaries[get(args[0])][self.strings[args[1]]] = self.strings[args[2]]
        elif code == op.dict_get_str: self.strings[args[0]] = self.dictionaries[get(args[1])][self.strings[args[2]]]
        else: return Engine.extra_op(self, code, args, get, put)
        return True


class QuestSoundTests(unittest.TestCase):
    def setUp(self):
        self.server, self.client = Engine(), Client()
        self.server.troops[A, "type"] = 0
        self.player = 1
        self.server.players[self.player] = (101, ID_parties.p_coop_player_00, A)
        self.days(9)
        self.server.active_quests.add(Q)
        self.server.quests[Q, slot_quest_coop_owner] = A

    def days(self, n):
        self.server.quests[Q, slot_quest_expiration_days] = n

    def sync(self):
        """One round of the server, delivered. What the player hears."""
        self.server.sent = []
        self.server.run("coop_server_quest_sync", self.player)
        self.client.heard = []
        for row in self.server.sent:
            self.client.message = iter([f if isinstance(f, str) else f[0] for f in row[2][1:]])
            self.client.run("coop_client_recv_quest")
        return self.client.heard

    def rejoin(self, forgets):
        self.server.player_slots[self.player, slot_player_coop_quest_ready] = 0
        if forgets: self.client = Client()

    def test_a_day_that_passes_is_silent(self):
        self.assertEqual([], self.sync())
        self.days(8)
        self.assertEqual([], self.sync())
        for forgets in (False, True):
            self.rejoin(forgets)
            self.assertEqual([], self.sync())

    def test_a_failure_is_heard_once(self):
        for forgets in (False, True):
            self.setUp()
            self.sync()
            self.server.quest_states = {Q: "failed"}
            self.rejoin(forgets) # it failed inside a scene
            self.assertEqual(["failed"], self.sync())
            self.days(8)
            self.assertEqual([], self.sync())
            self.rejoin(forgets)
            self.assertEqual([], self.sync())
            self.assertEqual("failed", self.client.quest_states[Q])

    def test_success_and_the_end_sound_like_native(self):
        self.sync()
        self.server.quest_states = {Q: "succeeded"}
        self.assertEqual(["succeeded"], self.sync())
        self.server.active_quests.discard(Q)
        self.assertEqual(["completed"], self.sync())


if __name__ == "__main__":
    unittest.main()
