#!/usr/bin/env python3
"""Testele meniului: lumile, salvările și prietenii direct, iar drumul întreg printr-un terminal fals, pe calculatorul fals din test_launcher.py."""
import ast, contextlib, io, json, os, re, string, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent / "launcher")]
import english, menu, test_launcher, texts, ui
from fake_terminal import Terminal
from test_launcher import sha, write


class Base(unittest.TestCase):
    """Doar uneltele din LauncherTest, fără testele lui."""
    for _name, _value in vars(test_launcher.LauncherTest).items():
        if not _name.startswith(("test_", "__")):
            locals()[_name] = _value


class WorldTests(Base):
    def setUp(self):
        test_launcher.LauncherTest.setUp(self)
        self.coop, self.p = self.launcher()
        menu.coop = self.coop
        home = mock.patch.object(menu.Path, "home", lambda: self.home)  # nimic din acasa adevărată
        home.start()
        self.addCleanup(home.stop)
        self.game_saves(self.coop, self.p, self.save_file("unu"))
        self.coop.write_safely(self.p.rules, b'{"damage": 50}')

    def answer(self, action, *choices, texts=()):
        """Rulează un ecran cu alegerile date; după ele omul iese. Întoarce mesajele și greșelile arătate în ferestre."""
        given, typed, self.shown, said = iter(choices), iter(texts), [], []

        def pick(title, status, items, start=None, back=None):
            choice, rows = next(given, None), items()
            self.shown += [title, *status()]
            for key, text, *more in rows:
                self.shown += [text, *(more if not more or isinstance(more[0], str) else more[0])]
            if choice is not None:
                self.assertIn(choice, [row[0] for row in rows], title)
            return choice

        def dialog(title, lines=(), options=None, danger=False):
            if not options:
                said.extend([title, *lines])
                return "ok"
            choice = next(given, None)
            self.shown += [title, *lines]
            self.assertIn(choice, [None, *(key for key, _ in options)], title)
            return choice

        def ask(question, default="", check=None, lines=()):
            while text := next(typed, ""):
                if not (wrong := check and check(text)):
                    return text
                said.append(wrong)
            raise menu.Back

        def view(title, source, end=False):
            said.extend([title, *source()])

        with mock.patch.multiple(menu, pick=pick, dialog=dialog, ask=ask, view=view):
            try:
                action(self.p)
            finally:
                self.said = "\n".join(said)
        return self.said

    def saved(self):
        return self.world(self.p.saves / "sg00.sav")

    def test_worlds_are_separate_and_nothing_is_lost(self):
        p, first = self.p, self.p.saves / "sg00.sav"
        before = first.read_bytes()
        self.assertEqual(p.work, p.world)
        self.answer(menu.worlds, "new", texts=["A doua"])
        self.assertEqual("A doua", menu.world_name(p))
        self.assertFalse(self.coop.choose_save(p), "o lume nouă nu are salvare")
        self.assertEqual({}, self.coop.saved_rules(p))
        self.game_saves(self.coop, p, self.save_file("doi"))
        self.assertEqual(1, len(self.coop.good_copies(p)))
        self.answer(menu.worlds, p.worlds / menu.FIRST_WORLD, "use")
        self.assertEqual(("unu", {"damage": 50}, 1), (self.saved(), self.coop.saved_rules(p), len(self.coop.good_copies(p))))
        self.assertTrue(self.coop.choose_save(p))
        old = list(p.saves.parent.glob("Savegames.vechi-*/sg00.sav"))
        self.assertEqual([before], [f.read_bytes() for f in old])

    def test_rename_copy_and_take_out(self):
        p = self.p
        self.answer(menu.worlds, p.work, "rename", texts=["Calradia noastră"])
        self.assertEqual(("Calradia noastră", "unu"), (menu.world_name(p), self.saved()))
        self.answer(menu.worlds, p.world, "copy", texts=["Calradia noastră", "Copie"])  # numele luat e refuzat, al doilea merge
        copy = p.worlds / "Copie"
        self.assertEqual("unu", self.world(copy / "Savegames/sg00.sav"))
        self.answer(menu.worlds, copy, "drop", "nu")
        self.assertTrue(copy.exists())
        self.answer(menu.worlds, copy, "drop", "da")
        self.assertFalse(copy.exists())
        self.assertEqual(1, len(list(p.work.glob("worlds-scoase/*Copie/Savegames/sg00.sav"))))
        for bad in ("../afara", ".ascuns", "a/b", "punct."):
            with self.assertRaises(menu.Back):
                self.answer(lambda p: menu.new_name(p, "x"), texts=[bad])
            self.assertIn("Folosește litere", self.said)

    def test_deleting_and_bringing_back_a_world(self):
        p = self.p
        with self.assertRaisesRegex(self.coop.CoopError, "singura"):
            self.answer(menu.worlds, p.work, "drop")
        self.assertEqual((False, "unu"), (p.saves.is_symlink(), self.saved()))
        self.answer(menu.worlds, "new", texts=["A doua"])
        first, second = p.worlds / menu.FIRST_WORLD, p.worlds / "A doua"
        self.answer(menu.worlds, second, "drop", None)  # aleasă: renunț la alegerea alteia, nu se mută nimic
        self.assertTrue(second.exists())
        self.answer(menu.worlds, second, "drop", first)
        self.assertEqual((False, menu.FIRST_WORLD, "unu"), (second.exists(), menu.world_name(p), self.saved()))
        gone = next((p.work / "worlds-scoase").iterdir())
        self.answer(menu.worlds, "new", texts=["A doua"])  # numele e ocupat din nou
        self.answer(menu.worlds, "trash", gone, "back", texts=["A doua", "A treia"])
        self.assertTrue((p.worlds / "A treia/Savegames").is_dir())
        self.assertFalse(gone.exists())
        self.answer(menu.worlds, first, "drop", "da")  # „Lumea principală” se întoarce sub numele ei
        self.answer(menu.worlds, "trash", next((p.work / "worlds-scoase").iterdir()), "back")
        self.assertEqual("unu", self.world(first / "Savegames/sg00.sav"))

    def test_erasing_a_world_for_good(self):
        p = self.p
        self.answer(menu.worlds, "new", texts=["A doua"])
        self.answer(menu.worlds, p.worlds / menu.FIRST_WORLD, "drop", "da")
        gone = next((p.work / "worlds-scoase").iterdir())
        outside = self.root / "afara"
        write(outside / "ceva", "x")
        (gone / "legatura").symlink_to(outside, target_is_directory=True)
        self.answer(menu.worlds, "trash", gone, "erase", "nu")
        self.assertTrue(gone.exists())
        self.assertIn("Nu se mai poate aduce înapoi", "\n".join(self.shown))
        (gone.parent / "straina").symlink_to(outside, target_is_directory=True)
        for bad in (gone.parent / "straina", outside, gone.parent / ".." / "worlds"):
            with self.assertRaises(self.coop.CoopError):
                menu.erase(gone.parent, bad)
        self.answer(menu.worlds, "trash", gone, "erase", "da")
        self.assertFalse(gone.exists())
        self.assertEqual("x", (outside / "ceva").read_text())
        self.answer(menu.worlds)
        self.assertNotIn("Lumi șterse", "".join(self.shown))

    def test_worlds_stay_while_the_world_runs(self):
        p = self.p
        self.answer(menu.worlds, "new", texts=["A doua"])
        first = p.worlds / menu.FIRST_WORLD
        self.answer(menu.worlds, first, "drop", "da")
        gone = next((p.work / "worlds-scoase").iterdir())
        self.answer(menu.worlds, "new", texts=["A treia"])
        with mock.patch.object(menu, "running", lambda p: {"hosting": True, "ready": True, "open": True}):
            for choices in ((p.worlds / "A doua",), ("trash", gone, "erase", "da"), ("trash", gone, "back")):
                with self.assertRaisesRegex(self.coop.CoopError, "Oprește"):
                    self.answer(menu.worlds, *choices)
        self.assertTrue(gone.exists() and (p.worlds / "A doua").exists())

    def test_a_save_of_a_friend_becomes_a_world(self):
        source = self.root / "de la prieten.sav"
        source.write_bytes(self.save_file("prieten"))
        self.answer(menu.worlds, "import", texts=[f"'{source}'", "A prietenului"])
        self.assertEqual("prieten", self.saved())
        self.assertTrue(self.coop.choose_save(self.p))
        source.write_bytes(self.save_file("veche", version=7))
        with self.assertRaisesRegex(self.coop.CoopError, "altă versiune"):
            self.answer(menu.worlds, "import", texts=[str(source), "Rea"])
        self.assertEqual("A prietenului", menu.world_name(self.p))

    def test_going_back_keeps_what_was_played(self):
        self.game_saves(self.coop, self.p, self.save_file("doi"))
        old = self.coop.good_copies(self.p)[-1]
        self.answer(menu.saves, old, "back", "da", "nu")
        self.assertEqual("unu", self.saved())
        self.assertTrue(self.coop.choose_save(self.p))
        self.assertIn("doi", [self.world(f) for f in self.p.backups.glob("pusa-deoparte-*.sav")])
        self.answer(menu.saves, "export")
        self.assertEqual(["unu"], [self.world(f) for f in self.work.with_name("warband-coop-salvari").glob("*.sav")])

    def test_nothing_is_swapped_while_the_world_runs(self):
        with mock.patch.object(menu, "running", lambda p: {"hosting": True, "ready": True, "open": True}):
            for action, choices in ((menu.worlds, ["new"]), (menu.saves, [self.coop.good_copies(self.p)[0], "back"])):
                with self.assertRaisesRegex(self.coop.CoopError, "Oprește"):
                    self.answer(action, *choices)
        self.assertFalse(self.p.saves.is_symlink())

    def test_rules_friends_and_settings(self):
        p = self.p
        self.answer(menu.rules, "fallen", 2, "battle_size", texts=["300"])
        self.assertEqual({"damage": 50, "fallen": 2, "battle_size": 300}, self.coop.saved_rules(p))
        (p.work / "menu.json").write_text("stricat")
        self.assertEqual([], menu.notes(p))
        self.answer(menu.friends, "new", "nu", texts=["10.147.17.5", "Ana"])
        self.assertEqual([{"name": "Ana", "address": "10.147.17.5"}], menu.notes(p))
        self.assertIn("Adresă invalidă", self.answer(menu.friends, "new", texts=["nu e adresa"]))
        self.answer(menu.friends, "drop", 0)
        self.assertEqual([], menu.notes(p))
        config = p.module / "client/rgl_config.ini"
        write(config, "[Graphics]\nbWindowed=true\niWindowedDisplayWidth=1600\niWindowedDisplayHeight=900\n")
        self.answer(menu.settings, "size", "1920x1080")
        self.assertRegex(config.read_text(), r"iWindowedDisplayWidth=1920(.|\n)*bWindowed=true|bWindowed=true(.|\n)*iWindowedDisplayWidth=1920")

    def dated(self, name, hours):
        """O salvare cu antetul adevărat: două texte, un număr și timpul."""
        text = lambda t: len(t).to_bytes(4, "little") + t
        return self.save_file("", 0) + text(b"Eu") + text(b"Eu") + (1).to_bytes(4, "little") + menu.struct.pack("<f", hours) + name.encode() + b"." * 1000

    HERO = {"nr": 0, "owner": 77, "chosen": 1, "inside": 0, "level": 9, "renown": 120, "gold": 450, "men": 31, "fiefs": 2, "near": "Praven",
            "kingdom": "Kingdom of Swadia", "name": "Alaric"}

    def test_a_save_says_what_is_in_it(self):
        p, other = self.p, {**self.HERO, "nr": 1, "chosen": 0, "name": "Berta", "fiefs": 0, "kingdom": "", "near": ""}
        with mock.patch.object(self.coop, "character_list", lambda *a: [self.HERO, other]):
            self.game_saves(self.coop, p, self.dated("unu", 520.6))
            self.coop.describe_save(p)
        old = self.coop.good_copies(p)[0]
        self.game_saves(self.coop, p, self.dated("doi", 568.6))  # fără detalii, ca o salvare veche
        self.assertEqual(("ziua 22", "ziua 24"), (menu.day(old), menu.day(p.saves / "sg00.sav")))
        self.answer(menu.saves, old)
        text = "\n".join(self.shown)
        for words in ("ziua 22, Alaric (nivel 9)", "● Alaric, nivel 9, faimă 120, 450 dinari, 31 oameni, 2 feude, Kingdom of Swadia, lângă Praven",
                      "○ Berta, nivel 9, faimă 120, 450 dinari, 31 oameni", "te întorci cu 2.0 zile de joc"):
            self.assertIn(words, text)
        self.answer(menu.saves, "point", old, "back", "da", "nu", texts=["Aici"])
        self.assertEqual("ziua 22", menu.day(p.saves / "sg00.sav"))
        self.answer(menu.saves, "point", texts=["Detalii"])
        self.assertEqual(["Alaric", "Berta"], [c["name"] for c in menu.people_in(p.world / "puncte/Detalii.sav")])
        self.answer(menu.worlds, p.work)
        self.assertIn("● Alaric", "\n".join(self.shown))
        for bad in (b"", b"[]", b'{"characters": [{"name": 3}]}', b"\xff"):
            old.with_suffix(".json").write_bytes(bad)
            self.assertEqual([], menu.people_in(old))
        old.write_bytes(b"WRDR" + b"\xff" * 30)
        self.assertEqual("", menu.day(old))

    def test_details_go_away_with_their_copy(self):
        with mock.patch.object(self.coop, "character_list", lambda *a: [self.HERO]):
            for k in range(9):
                self.game_saves(self.coop, self.p, self.save_file(f"z{k}"))
                self.coop.describe_save(self.p)
        self.assertEqual({f.stem for f in self.p.backups.glob("*.sav")}, {f.stem for f in self.p.backups.glob("*.json")})

    def test_new_game_keeps_the_old_one(self):
        with mock.patch.object(menu, "play") as play:
            self.answer(menu.new_game, "play", texts=["Campania a doua"])
            play.assert_called_once()
            self.assertEqual("Campania a doua", menu.world_name(self.p))
            self.assertEqual({"damage": 50}, self.coop.saved_rules(self.p), "pornește cu regulile de până acum")
            self.assertFalse(self.coop.choose_save(self.p))
            self.answer(menu.worlds, self.p.worlds / menu.FIRST_WORLD, "play")
            self.assertEqual((2, "unu"), (play.call_count, self.saved()))

    def test_new_character_takes_only_mine(self):
        p, asked = self.p, []
        friend = {**self.HERO, "nr": 4, "owner": 88, "name": "Al Anei"}
        menu.remember(p, names={"77": "Eu (tu)", "88": "Ana"})
        state = {"hosting": True, "ready": True, "open": False}
        with mock.patch.object(menu, "running", lambda p: state), mock.patch.object(menu, "open_again") as opened, \
             mock.patch.object(self.coop, "character_list", lambda *a: [friend, self.HERO]), \
             mock.patch.object(menu, "switch", lambda p, c, aside: asked.append((c["nr"], aside))):
            self.answer(menu.new_character, "da")
            self.assertEqual([(0, True)], asked)
            opened.assert_called_once()
            (p.work / "menu.json").unlink()  # încă nu știe care e al gazdei: întreabă
            self.answer(menu.new_character, "da", 0)
            self.answer(menu.new_character, "da")
            self.assertEqual(([(0, True)] * 2, 2), (asked, opened.call_count))
            state["open"] = True
            with self.assertRaisesRegex(self.coop.CoopError, "Închide întâi"):
                self.answer(menu.new_character)

    def characters_screen(self, result="0", saved=True, who=None):
        """Ecranul personajelor cu lumea pornită; întoarce ce a ajuns în consolă și punctele de atunci."""
        sent = []

        def ask_server(paths, command, answer, timeout=10):
            sent.append((command, [f.stem for f in menu.points(self.p)]))
            word = "REDENUMIT" if command.startswith("wname") else "STERS"
            return f"[COOP] PERSONAJ_{word}: {result}\n"
        state = {"hosting": True, "ready": True, "open": False}
        for name, value in (("running", lambda p: state),):
            patch = mock.patch.object(menu, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        for name, value in (("character_list", lambda *a: [who or self.HERO]), ("who", lambda p: ([], 0)), ("ask_server", ask_server),
                            ("read_state", lambda p: state), ("save_world", lambda *a: saved)):
            patch = mock.patch.object(self.coop, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        return sent

    def test_renaming_a_character(self):
        sent = self.characters_screen()
        self.answer(menu.characters, 0, "rename", texts=["  Ion   cel Mare 2 "])
        self.assertEqual(["wname0 Ion cel Mare 2"], [c for c, _ in sent])
        for bad in ("Ștefan", "D'Arc", "a_b", "x" * 29):
            self.assertIn("litere fără diacritice", self.answer(menu.characters, 0, "rename", texts=[bad]))
        self.assertEqual(1, len(sent))

    def test_deleting_a_character_asks_and_keeps_a_point_first(self):
        sent = self.characters_screen()
        self.answer(menu.characters, 0, "delete", "nu")
        self.answer(menu.characters, 0, "delete")  # Esc
        self.assertEqual(([], []), (sent, menu.points(self.p)))
        self.assertIn("Se pierd", "\n".join(self.shown))
        with mock.patch.object(menu, "fresh_save", side_effect=self.coop.CoopError("Salvarea nu a fost confirmată.")):
            with self.assertRaisesRegex(self.coop.CoopError, "nu a fost confirmată"):
                self.answer(menu.characters, 0, "delete", "da")
        self.assertEqual([], sent, "fără punct nu se șterge nimic")
        with mock.patch.object(menu, "fresh_save", lambda p: (p.saves / "sg00.sav").read_bytes()):
            self.answer(menu.characters, 0, "delete", "da")
            self.answer(menu.characters, 0, "delete", "da")
        self.assertEqual(["wdel0", "wdel0"], [c for c, _ in sent])
        self.assertEqual(1, len(sent[0][1]), "punctul e făcut înainte de ștergere")
        self.assertEqual(2, len(menu.points(self.p)), "al doilea nu îl înlocuiește pe primul")
        for point in menu.points(self.p):
            self.assertTrue(point.stem.startswith("înainte de ștergere Alaric "))
            self.assertTrue(menu.NAME.fullmatch(point.stem), point.stem)

    def test_refusals_to_delete_say_why(self):
        for result, words in (("2", "în joc"), ("3", "regatul lui"), ("4", "nu ține de niciun regat"), ("5", "asediu"), ("1", "nu mai există")):
            self.characters_screen(result, who={**self.HERO, "name": "Un nume foarte lung de tot!"})
            with mock.patch.object(menu, "fresh_save", lambda p: (p.saves / "sg00.sav").read_bytes()), \
                 self.assertRaisesRegex(self.coop.CoopError, words):
                self.answer(menu.characters, 0, "delete", "da")
        self.assertTrue(all(menu.NAME.fullmatch(f.stem) for f in menu.points(self.p)))

    def test_points_stay_until_dropped(self):
        p = self.p
        self.answer(menu.saves, "point", texts=["Înainte de asediu"])
        self.assertIn("Există deja", self.answer(menu.saves, "point", texts=["Înainte de asediu"]))
        self.assertIn("Folosește litere", self.answer(menu.saves, "point", texts=["../afara"]))
        self.assertEqual(1, len(menu.points(p)))
        point = p.world / "puncte/Înainte de asediu.sav"
        for k in range(8):
            self.game_saves(self.coop, p, self.save_file(f"alt{k}"))
        self.assertEqual("unu", self.world(point))
        self.answer(menu.saves, point, "back", "da")
        self.assertEqual("unu", self.saved())
        self.assertTrue(self.coop.choose_save(p))
        self.answer(menu.worlds, "new", texts=["A doua"])  # punctele merg cu lumea lor
        self.assertEqual([], menu.points(p))
        first = p.worlds / menu.FIRST_WORLD
        self.answer(menu.worlds, first, "use")
        self.answer(menu.saves, first / "puncte" / point.name, "drop", "da")
        self.assertEqual([], menu.points(p))

    def test_renaming_a_point_takes_its_details(self):
        p = self.p
        with mock.patch.object(self.coop, "character_list", lambda *a: [self.HERO]):
            self.coop.describe_save(p)
        self.answer(menu.saves, "point", texts=["Unu"])
        self.answer(menu.saves, "point", texts=["Doi"])
        folder = p.world / "puncte"
        self.assertIn("Există deja", self.answer(menu.saves, folder / "Unu.sav", "rename", texts=["Doi"]))
        self.answer(menu.saves, folder / "Unu.sav", "rename", texts=["Trei"])
        self.assertEqual(["Doi.json", "Doi.sav", "Trei.json", "Trei.sav"], sorted(f.name for f in folder.iterdir()))

    def test_dropping_automatic_copies(self):
        p = self.p
        with mock.patch.object(self.coop, "character_list", lambda *a: [self.HERO]):
            self.coop.describe_save(p)
            self.game_saves(self.coop, p, self.save_file("doi"))
        newest, old = self.coop.good_copies(p)
        with self.assertRaisesRegex(self.coop.CoopError, "salvării de acum"):
            self.answer(menu.saves, newest, "drop", "da")
        self.answer(menu.saves, old, "drop", "nu")
        self.assertTrue(old.exists() and old.with_suffix(".json").exists())
        with mock.patch.object(menu, "running", lambda p: {"hosting": True, "ready": True, "open": True}):
            with self.assertRaisesRegex(self.coop.CoopError, "Oprește"):
                self.answer(menu.saves, old, "drop", "da")
        self.assertTrue(old.exists())
        self.answer(menu.saves, old, "drop", "da")
        self.assertEqual((False, False, True), (old.exists(), old.with_suffix(".json").exists(), newest.exists()))
        self.assertTrue(self.coop.choose_save(p))

    def test_a_save_put_aside_can_be_loaded_and_dropped(self):
        p = self.p
        aside = p.backups / "pusa-deoparte-1.sav"
        aside.write_bytes(self.save_file("deoparte"))
        self.answer(menu.saves, aside, "back", "da", "nu")
        self.assertEqual("deoparte", self.saved())
        self.assertTrue(self.coop.choose_save(p))
        self.answer(menu.saves, aside, "drop", "da")
        self.assertFalse(aside.exists())

    def test_new_settings_reach_the_launcher(self):
        p, config = self.p, Path.home() / ".config/warband-coop.ini"
        self.assertTrue(str(config).startswith(str(self.home)))
        write(config, "[paths]\nwork = /undeva\n")
        self.assertEqual((300, True, False), (p.save_every(), p.yes("host", "notify", "da"), p.yes("host", "autostop", "nu")))
        self.answer(menu.settings, "save", "10", "notify", "autostop", "fps", "60", "language", "de")
        self.assertEqual((600, False, True), (p.save_every(), p.yes("host", "notify", "da"), p.yes("host", "autostop", "nu")))
        self.assertEqual(("60", "/undeva"), (p.option("client", "fps", "0"), p.option("paths", "work", "")))
        self.assertEqual(["de"], [f.read_text() for f in p.client_prefix.rglob("language.txt")])
        config.write_text("stricat")
        self.assertEqual(300, p.save_every())

    def test_the_title_says_the_version(self):
        with mock.patch.object(self.coop, "HERE", self.root / "instalat/launcher"):
            self.assertEqual("WARBAND COOP · Beta 1.8 (din sursă)", menu.title())
            write(self.root / "instalat/VERSIUNE", "2026.12.28-4e989750\n")
            self.assertEqual("WARBAND COOP · Beta 1.8 (2026.12.28-4e989750)", menu.title())

    def test_connection_verdict(self):
        reply = lambda times, sent: "\n".join(f"64 bytes: time={t} ms" for t in times) + f"\n{sent} packets transmitted, {len(times)} received"
        self.assertIn("Nu răspunde", menu.verdict("20 packets transmitted, 0 received"))
        self.assertIn("Bună", menu.verdict(reply([20, 25] * 10, 20)))
        self.assertIn("Se poate juca", menu.verdict(reply([100, 110] * 10, 20)))
        bad = menu.verdict(reply([40] * 15, 20))
        self.assertTrue("Slabă" in bad and "pierdute 25%" in bad, bad)

    def rows(self):
        found = [row for row in menu.main_items(self.p) if row[0]]
        self.assertFalse([row[0] for row in found if row[0] not in menu.ACTIONS])
        return [row[1] for row in found]

    def test_only_the_address_in_the_chosen_network_is_shown(self):
        p, two = self.p, [("ztaa", "10.147.17.5"), ("ztbb", "10.147.18.5")]
        with mock.patch.object(menu, "my_addresses", lambda: two):
            self.assertEqual(["10.147.17.5", "10.147.18.5"], menu.friend_addresses(p))
            self.assertIn("alege rețeaua în Setări", menu.status(p)[-1])
            menu.remember(p, network="ztbb")
            self.assertEqual(["# Adresa ta pentru prieten", "10.147.18.5"], menu.status(p)[-2:])
            two.pop()  # rețeaua aleasă nu mai e
            self.assertEqual(["10.147.17.5"], menu.friend_addresses(p))

    def test_the_approved_menu(self):
        p = self.p
        self.game_saves(self.coop, p, self.dated("unu", 520.6))
        with mock.patch.object(menu, "my_addresses", lambda: [("zt0", "10.147.17.5")]):
            lines = menu.status(p)
            self.assertEqual(["# Lumea principală", "○ lumea e oprită"], [lines[0], lines[2]])
            self.assertTrue(lines[1].startswith("ziua 22, salvată"), lines)
            self.assertEqual(["# Adresa ta pentru prieten", "10.147.17.5"], lines[-2:])
            last = ["Setări", "Unelte și verificări", "Limba / Language: Română"]
            self.assertEqual(["Joacă", "Joc nou", "Intră la un prieten", "Personaje", "Lumi și salvări", *last], self.rows())
            self.assertEqual("○ Lumea principală, oprită", menu.state_line(p))
            state = {"hosting": True, "ready": True, "open": False, "players": [{"om": 8, "nume": "Ana", "gazda": False}]}
            with mock.patch.object(menu, "running", lambda p: state):
                for line in ("● lumea e pornită", "○ jocul tău e închis", "# În joc", "Ana"):
                    self.assertIn(line, menu.status(p))
                self.assertEqual("● Lumea principală, pornită", menu.state_line(p))
                self.assertEqual(["Intră în joc", "Salvează acum", "Salvează și oprește", "Personaje", "Lumi și salvări", *last], self.rows())
                self.answer(menu.tools)
                for words in ("Cine e în joc", "Oprește forțat, fără salvare"):
                    self.assertIn(words, self.shown)
                state["open"] = True
                self.assertIn("● jocul tău e deschis", menu.status(p))
                self.assertIn("deja deschis", self.answer(menu.enter_game))
                self.answer(menu.worlds, "saves")  # salvările se văd și cu lumea pornită
                self.assertIn("+ Punct de revenire, cu nume", self.shown)
                state["hosting"] = False
                self.assertEqual(["Intră în joc", "Închide jocul", *last], self.rows())
                self.answer(menu.settings)
                self.assertNotIn("Regulile lumii", self.shown)
        self.answer(menu.heroes)
        self.assertIn("Schimbă personajul", self.shown)
        self.answer(menu.settings)
        self.assertIn("Regulile lumii", self.shown)
        self.answer(menu.tools)
        self.assertNotIn("Oprește forțat, fără salvare", self.shown)
        self.answer(menu.worlds, "saves")
        self.assertIn("+ Punct de revenire, cu nume", self.shown)

    def test_names_learned_in_game(self):
        p = self.p
        self.assertEqual("Ana (tu)", menu.player_names(p, [{"om": 7, "nume": "Ana", "gazda": True}])["7"])
        self.assertEqual("Ana (tu)", menu.player_names(p)["7"])

    def test_package_goes_to_the_friend_and_back(self):
        p, program = self.p, self.root / "instalat"
        installer = "import sys, pathlib\npathlib.Path(sys.argv[1], 'instalat').write_text(pathlib.Path(__file__).with_name('VERSIUNE').read_text())\n"
        for name, text in {"VERSIUNE": "2.0", "instaleaza": installer, "launcher/coop": "x", "launcher/__pycache__/a.pyc": "x"}.items():
            write(program / name, text)
        (self.home / "Downloads").mkdir(exist_ok=True)
        with mock.patch.object(self.coop, "HERE", program / "launcher"):
            self.answer(menu.make_package)
            pack = self.home / "Downloads/warband-coop-2.0.tar.gz"
            with menu.tarfile.open(pack) as tar:
                self.assertEqual({(0, "")}, {(m.uid, m.uname) for m in tar})
                self.assertFalse([n for n in tar.getnames() if "pycache" in n])
            with self.assertRaises(menu.Restart) as again:
                self.answer(menu.update, pack, "da")
            self.assertEqual([sys.executable, str(p.work / "coop")], again.exception.args[0])
            self.assertEqual("2.0", (p.work / "instalat").read_text())
            self.assertEqual(["înainte de 2.0"], [f.stem for f in menu.points(p)])
            pack.write_bytes(b"rupt")
            with self.assertRaisesRegex(self.coop.CoopError, "nu e un pachet întreg"):
                self.answer(menu.update, pack, "da")
            evil = self.root / "rau.tar.gz"
            with menu.tarfile.open(evil, "w:gz") as tar:
                info = menu.tarfile.TarInfo("../../scapat")
                tar.addfile(info, io.BytesIO())
            with self.assertRaisesRegex(self.coop.CoopError, "nu e un pachet întreg"):
                self.answer(menu.update, "other", texts=[str(evil)])

    def test_shortcut_on_and_off(self):
        write(self.p.work / "coop", "x")
        entry = self.home / ".local/share/applications/warband-coop.desktop"
        self.answer(menu.shortcut)
        self.assertIn(f'Exec="{self.p.work}/coop"', entry.read_text())
        self.answer(menu.shortcut, "da")
        self.assertFalse(entry.exists())

    def test_checks_and_help_file(self):
        out = self.answer(menu.doctor)
        self.assertIn("✓ Warband instalat din Steam", out)
        self.assertIn("✓ Salvarea lumii", out)
        write(self.p.logs / "host.log", f"{Path.home()}/x 10.147.17.5\n")
        self.answer(menu.logs, "zip")
        with menu.zipfile.ZipFile(next(self.p.work.glob("ajutor-*.zip"))) as pack:
            self.assertEqual("~/x x.x.x.x\n", pack.read("host.log").decode())
            self.assertFalse([n for n in pack.namelist() if n.endswith(".sav")])

    def test_help_file_names_nobody(self):
        with mock.patch.object(menu.Path, "home", lambda: Path("/home/georgel")):
            text = menu.clean("/home/georgel/Games georgel 10.147.17.5 127.0.0.1 Georgeline")
        self.assertEqual("~/Games utilizator x.x.x.x 127.0.0.1 Georgeline", text)


LAUNCHER = Path(menu.__file__).parent
ROMANIAN = re.compile(r"[ăîâșțĂÎȘȚ„]")


class LanguageTests(unittest.TestCase):
    """Fiecare text arătat omului trece prin tr() și are traducere."""
    KEPT = {"amânată", "Descărcări"}  # o valoare internă și un folder al sistemului

    def test_nothing_is_left_untranslated(self):
        used = set()
        for name in ("menu.py", "ui.py", "coop", "instaleaza"):
            tree, inside = ast.parse((LAUNCHER / name).read_text(encoding="utf-8")), set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("tr", "N"):
                    self.assertNotIsInstance(node.args[0], ast.JoinedStr, f"{name}:{node.lineno}: un f-string nu se poate traduce")
                    if isinstance(node.args[0], ast.Constant):
                        used.add(node.args[0].value)
                        inside.add(id(node.args[0]))
                elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                    inside.add(id(node.value))  # docstring
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in inside and node.value not in self.KEPT:
                    self.assertNotRegex(node.value, ROMANIAN, f"{name}:{node.lineno}: text în afara lui tr()")
        self.assertEqual((set(), set()), (used - set(english.TEXTS), set(english.TEXTS) - used), "lipsesc / nu mai sunt folosite")

    def test_translations_keep_their_fields(self):
        fields = lambda text: sorted((name, spec, how) for _, name, spec, how in string.Formatter().parse(text) if name is not None)
        for romanian, translated in english.TEXTS.items():
            self.assertEqual(fields(romanian), fields(translated), romanian)
            self.assertNotRegex(translated, ROMANIAN)
            self.assertTrue(translated.strip())

    def test_the_language_comes_from_the_system_and_is_kept(self):
        for env, wanted in (({"LANG": "ro_RO.UTF-8"}, "ro"), ({"LANG": "en_US.UTF-8"}, "en"), ({"LANG": "de_DE.UTF-8"}, "en"),
                            ({"LANG": "en_US.UTF-8", "LC_ALL": "ro_RO.UTF-8"}, "ro"), ({"LANG": "ro_RO.UTF-8", "LC_MESSAGES": "en_US.UTF-8"}, "en")):
            with mock.patch.dict(os.environ, env, clear=True):
                self.assertEqual(wanted, texts.system(), env)
        self.addCleanup(texts.use, "ro")
        with tempfile.TemporaryDirectory() as home, mock.patch.object(Path, "home", lambda: Path(home)):
            self.assertIsNone(texts.stored())
            write(Path(home, texts.CONFIG), "[client]\nvsync = nu\n")
            menu.language(None)
            self.assertEqual(("en", "en", "Yes"), (texts.language, texts.stored(), texts.tr("Da")))
            self.assertIn("vsync = nu", Path(home, texts.CONFIG).read_text())
            menu.language(None)
            self.assertEqual(("ro", "Da"), (texts.stored(), texts.tr("Da")))

    def test_the_guide_exists_in_both(self):
        count = lambda path: len(re.findall(r"(?m)^#", path.read_text(encoding="utf-8")))
        self.assertEqual(count(LAUNCHER.parent / "docs/ghid.md"), count(LAUNCHER / "guide.en.md"))


class TextTests(unittest.TestCase):
    def test_wrapping_never_loses_or_overflows(self):
        long = "● Nu găsesc /home/undeva/un/folder/foarte/lung/fără/niciun/spațiu/fișier.sav, 简体中文 și restul"
        for room in range(6, 60):
            lines = ui.wrap(long, room)
            self.assertLessEqual(max(map(ui.size, lines)), room)
            self.assertEqual(re.sub(r"\s", "", long), re.sub(r"\s", "", "".join(lines)))
        self.assertEqual(["  a b"], ui.wrap("  a b", 20))
        self.assertEqual("abc…", ui.cut("abcdef", 4))
        self.assertEqual("a b", ui.cut("a\0b", 9))
        self.assertEqual(["简体…"], [ui.cut("简体中文", 6)])

    def test_the_work_window_listens(self):
        ui.stages.clear(), ui.said.clear()
        out = ui.Listener()
        for part in ("Copiez jocul  [███░░░░░░░]  3/10", "  fișiere\nAlt", "ceva\n\n"):
            out.write(part)
        self.assertEqual(({"Copiez jocul": (3, 10, "fișiere")}, ["Altceva"]), (ui.stages, list(ui.said)))


class TerminalTests(Base):
    """`coop` într-un terminal adevărat (pty), cu serverele false."""
    def setUp(self):
        test_launcher.LauncherTest.setUp(self)
        for name, code in {"ip": 'echo \'[{"ifname":"zt0","addr_info":[{"local":"10.147.17.5"}]}]\'', "steam": "exit 0", "notify-send": "exit 0",
                           "ping": 'for i in 1 2 3; do echo "64 bytes: time=2$i ms"; done; echo "3 packets transmitted, 3 received"'}.items():
            write(self.root / "bin" / name, f"#!/bin/sh\n{code}\n")
            (self.root / "bin" / name).chmod(0o755)
        write(self.root / "docs/ghid.md", (LAUNCHER.parent / "docs/ghid.md").read_bytes())

    def open(self, rows=24, columns=80, **env):
        self.t = Terminal([sys.executable, str(self.root / "launcher/coop")], {**self.env, **env}, rows, columns)
        self.addCleanup(self.t.close)
        self.t.see("WARBAND")
        return self.t

    def go(self, *steps):
        """Perechi: tasta, apoi textul care trebuie să apară."""
        for key, text in zip(steps[::2], steps[1::2]):
            self.t.press(key)
            self.t.see(text, 20)

    def quit(self, code=0):
        self.t.press("q")
        self.assertEqual(code, self.t.process.wait(15))
        self.t.read(0.2)
        self.assertEqual(("", False, set()), (self.t.outside.strip(), self.t.alternate, self.t.unknown), "nimic în afara ecranului meniului")

    def test_from_start_to_stop(self):
        t = self.open()
        t.see("Beta 1.8")
        self.go("1", "● lumea e pornită")
        t.see("● jocul tău e deschis")
        self.assertEqual(1, sum("client_coop.exe" in e for e in self.events()), self.events())
        for folder in Path("/proc").glob("[0-9]*"):  # niciun program pornit nu ține terminalul
            with contextlib.suppress(OSError):
                if f"TEST_ROOT={self.root}".encode() in (folder / "environ").read_bytes() and int(folder.name) != t.process.pid:
                    self.assertNotIn(t.name, [os.readlink(folder / "fd" / n) for n in "012"])
        write(self.root / "players", "Eu\nAna")
        self.go("7", "Verifică totul", "2", "Ana  întârziere 41 ms", "q", "Verifică totul", "q", "Campanie")
        self.go("4", "Schimbă personajul", "2", "Erou 5")
        self.go("2", "Joacă cu el", "\r", "Personajele din")
        self.wait(lambda: "wchar5" in self.events())
        t.see("○ Eu (tu): Erou 3")
        self.go("q", "Campanie")
        self.go("2", "Lumea e salvată", "\r", "Campanie")
        self.kill_game()  # jocul se închide; lumea merge mai departe
        self.wait(lambda: not self.state()["seen"])
        t.see("○ jocul tău e închis")
        self.go("4", "Personaj nou", "1", "Îți faci un personaj nou", "2", "Campanie")
        self.wait(lambda: sum("client_coop.exe" in e for e in self.events()) == 2)
        self.assertIn("wnew5", self.events())
        saved = json.loads(sorted((self.work / "backups").glob("sg00-*.json"))[-1].read_text())
        self.assertEqual([0, 0], [c["chosen"] for c in saved["characters"]])
        self.wait(lambda: self.state()["seen"])
        t.see("● jocul tău e deschis")
        self.quit()
        self.assertGreater(self.ours(), 0, "lumea merge și fără meniu")
        self.open()
        self.go("3", "○ lumea e oprită")
        self.wait(lambda: self.ours() == 0)
        self.quit()

    def test_every_screen_speaks_both_languages(self):
        for language, words in (("ro_RO.UTF-8", {}), ("en_US.UTF-8", english.TEXTS)):
            with self.subTest(language):
                (self.home / ".config/warband-coop.ini").unlink(missing_ok=True)
                t = self.open(30, 110, LC_MESSAGES=language, LANG="C.UTF-8")
                seen = []

                def go(*steps):
                    for key, text in zip(steps[::2], steps[1::2]):
                        self.go(key, words.get(text, text))
                        t.read(0.05)
                        seen.append(t.text())

                go("", "Joacă", "2", "Numele jocului nou", "\x1b", "Joacă", "3", "+ Prieten nou", "1", "Adresa ZeroTier a gazdei", "x\r", "renunță", "\x1b", "+ Prieten nou")
                go("q", "Joacă", "4", "Schimbă personajul", "2", "Pornesc lumea, fără joc?", "1", "Joacă")
                go("5", "Lumile tale", "1", "Fă o copie a ei", "q", "Lumile tale", "3", "Fișierul .sav", "\x1b", "Lumile tale", "4", "+ Fișier separat", "q", "Lumile tale", "q", "Joacă")
                go("6", "Regulile lumii", "2", "fără limită", "q", "Regulile lumii", "6", "200",
                   "3", "privești lupta", "q", "200", "q", "Regulile lumii", "q", "Joacă")
                go("7", "Verifică totul", "1", "Steam pornit", "q", "Verifică totul", "2", "Altă adresă", "1", "Adresa ZeroTier", "10.147.17.9\r", "Bună pentru joc.",
                   "\r", "Verifică totul", "3", "Mesajele lansatorului", "3", "Fișierul de ajutor", "\r", "Mesajele lansatorului", "q", "Verifică totul")
                go("4", "derulează", "/", "Ce cauți în text?", "ZeroTier\r", "derulează", "q", "Verifică totul", "5", "Nu a mers", "\r", "Verifică totul")
                go("7", "Nu a mers")
                go("\r", "Verifică totul")
                t.gone(words.get("Nu a mers", "Nu a mers"))
                go("q", "Joacă")
                if words:
                    for screen in seen:
                        self.assertNotRegex(screen.replace("Română", ""), ROMANIAN)
                self.quit()

    def test_the_language_changes_on_the_spot(self):
        t = self.open()
        self.go("8", "Play", "6", "Settings", "q", "Play")
        self.assertIn("Language: English", t.text())
        self.quit()
        self.open(LANG="ro_RO.UTF-8").see("Play")
        self.go("8", "Joacă")
        self.quit()

    def test_small_and_changing_windows(self):
        t = self.open()
        for rows, columns in ((23, 79), (20, 60), (12, 40), (9, 30), (7, 24)):
            t.resize(rows, columns)
            t.see("› 1  Joacă")
            t.press("\x1bOB")
            t.see("› 2  Joc nou")
            for line in t.text().split("\n"):
                self.assertLessEqual(ui.size(line), columns)
            t.press("\x1bOA")
            t.see("› 1  Joacă")
            self.go("7", "Unelte" if columns > 30 else "›", "1", "Versiunea", "q", "›", "q", "› 7  Unelte")
            t.press("\x1bOH")
            t.see("› 1  Joacă")
            self.go("2", "Numele jocului", "\x1b", "› 2  Joc nou")
            t.press("\x1bOH")
        for rows, columns in ((3, 12), (1, 1), (50, 200), (24, 80)):
            t.resize(rows, columns)
            t.read(0.3)
            self.assertIsNone(t.process.poll())
        t.see("› 1  Joacă")
        self.quit()

    def test_typing_a_name(self):
        t = self.open()
        self.go("5", "Lumile tale", "1", "Schimbă numele", "2", "Numele nou")
        self.go("a/b\r", "✗ Folosește litere", "\x15Țara lui Ștefannn\x7f\x7f\r", "● Țara lui Ștefan")
        self.assertTrue((self.work / "worlds/Țara lui Ștefan/Savegames").is_dir())
        self.go("q", "Joacă")
        self.quit()

    def test_a_failed_start_is_told_in_the_menu(self):
        write(self.root / "mode", "die")
        t = self.open()
        self.go("1", "Lumea nu a pornit")
        self.assertIn("s-a închis la pornire", " ".join(t.text().replace("│", " ").split()))
        self.go("\r", "Joacă")
        self.quit()

    def test_a_start_left_in_the_background(self):
        write(self.root / "mode", "hang")
        t = self.open()
        self.go("1", "Pornesc serverele", "\x1b", "○ lumea pornește")
        self.assertGreater(self.ours(), 0)
        self.quit()

    def test_an_unexpected_problem_stays_in_the_menu(self):
        t = self.open()
        write(self.work / "state.json", "{stricat")
        t.see("Ceva neprevăzut")
        self.go("1", "Ceva neprevăzut")
        (self.work / "state.json").unlink()
        self.go("1", "Joacă")
        self.assertIn("JSONDecodeError", (self.work / "logs/menu.log").read_text())
        write(self.work / "state.json", "{stricat")
        t.see("Ceva neprevăzut")
        t.press("2")
        self.assertEqual(1, t.process.wait(10))
        t.read(0.2)
        self.assertEqual(("", False), (t.outside.strip(), t.alternate))

    def test_a_killed_menu_leaves_the_terminal_clean(self):
        t = self.open()
        t.process.terminate()
        self.assertEqual(143, t.process.wait(10))
        t.read(0.2)
        self.assertEqual(("", False), (t.outside.strip(), t.alternate))

    def test_without_colors(self):
        for options in ({"NO_COLOR": "1"}, {}):
            t = Terminal([sys.executable, str(self.root / "launcher/coop")], {**self.env, **options}, term="xterm-256color" if options else "vt100")
            self.addCleanup(t.close)
            t.see("› 1  Joacă")
            self.assertEqual({(None, None)}, {look[:2] for line in t.cells for _, look in line})
            self.assertTrue(any(look[3] for line in t.cells for _, look in line), "rândul ales e inversat")


if __name__ == "__main__":
    unittest.main()
