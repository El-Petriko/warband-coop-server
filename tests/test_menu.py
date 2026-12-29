#!/usr/bin/env python3
"""Testele meniului: lumile, salvările și prietenii direct, iar drumul întreg printr-un terminal fals, pe calculatorul fals din test_launcher.py."""
import contextlib, fcntl, io, json, os, pty, re, select, struct, subprocess, sys, termios, time, unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent / "launcher")]
import menu, test_launcher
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
        """Rulează un ecran cu alegerile date; după ele omul iese."""
        given, typed, self.shown = iter(choices), iter(texts), []

        def pick(title, status, items, start=0):
            choice = next(given, None)
            self.shown += [title, *status(), *(row[1] for row in items())]
            if choice is not None:
                self.assertIn(choice, [row[0] for row in items()], title)
            return choice

        with mock.patch.object(menu, "pick", pick), mock.patch("builtins.input", lambda *_: next(typed, "")), contextlib.redirect_stdout(io.StringIO()) as out:
            action(self.p)
        return out.getvalue()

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
        self.answer(menu.worlds, copy, "drop")
        self.assertFalse(copy.exists())
        self.assertEqual(1, len(list(p.work.glob("worlds-scoase/*Copie/Savegames/sg00.sav"))))
        for bad in ("../afara", ".ascuns", "a/b", "punct."):
            with self.assertRaises(menu.Back), mock.patch("builtins.input", mock.Mock(side_effect=[bad, ""])), contextlib.redirect_stdout(io.StringIO()):
                menu.new_name(p, "x")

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
        self.answer(menu.worlds, first, "drop", second)  # „Lumea principală” se întoarce sub numele ei
        self.answer(menu.worlds, "trash", next((p.work / "worlds-scoase").iterdir()), "back")
        self.assertEqual("unu", self.world(first / "Savegames/sg00.sav"))

    def test_erasing_a_world_for_good(self):
        p = self.p
        self.answer(menu.worlds, "new", texts=["A doua"])
        self.answer(menu.worlds, p.worlds / menu.FIRST_WORLD, "drop")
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
        self.answer(menu.worlds, first, "drop")
        gone = next((p.work / "worlds-scoase").iterdir())
        self.answer(menu.worlds, "new", texts=["A treia"])
        with mock.patch.object(menu, "running", lambda p: {"hosting": True, "ready": True, "open": True}):
            for choices in ((p.worlds / "A doua", "drop"), ("trash", gone, "erase", "da"), ("trash", gone, "back")):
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
        with self.assertRaises(self.coop.CoopError):
            self.answer(menu.friends, "new", texts=["nu e adresa"])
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
        for words in ("ziua 22, Alaric (nivel 9)", "● Alaric  nivel 9, faimă 120, 450 dinari, 31 oameni, 2 feude, Kingdom of Swadia, lângă Praven",
                      "○ Berta  nivel 9, faimă 120, 450 dinari, 31 oameni", "te întorci cu 2.0 zile de joc"):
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
            with self.assertRaisesRegex(self.coop.CoopError, "litere fără diacritice"):
                self.answer(menu.characters, 0, "rename", texts=[bad])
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
        with self.assertRaisesRegex(self.coop.CoopError, "Există deja"):
            self.answer(menu.saves, "point", texts=["Înainte de asediu"])
        with self.assertRaises(self.coop.CoopError):
            self.answer(menu.saves, "point", texts=["../afara"])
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
        with self.assertRaisesRegex(self.coop.CoopError, "Există deja"):
            self.answer(menu.saves, folder / "Unu.sav", "rename", texts=["Doi"])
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
            self.assertEqual("WARBAND COOP · Beta 1.4 (din sursă)", menu.title())
            write(self.root / "instalat/VERSIUNE", "2026.12.28-4e989750\n")
            self.assertEqual("WARBAND COOP · Beta 1.4 (2026.12.28-4e989750)", menu.title())

    def test_connection_verdict(self):
        reply = lambda times, sent: "\n".join(f"64 bytes: time={t} ms" for t in times) + f"\n{sent} packets transmitted, {len(times)} received"
        self.assertIn("Nu răspunde", menu.verdict("20 packets transmitted, 0 received"))
        self.assertIn("Bună", menu.verdict(reply([20, 25] * 10, 20)))
        self.assertIn("Se poate juca", menu.verdict(reply([100, 110] * 10, 20)))
        bad = menu.verdict(reply([40] * 15, 20))
        self.assertTrue("Slabă" in bad and "pierdute 25%" in bad, bad)

    def rows(self):
        found = menu.main_items(self.p)
        self.assertFalse([row[0] for row in found if row[0] not in menu.ACTIONS])
        return [row[1] for row in found]

    def test_the_approved_menu(self):
        p = self.p
        self.game_saves(self.coop, p, self.dated("unu", 520.6))
        with mock.patch.object(menu, "my_addresses", lambda: []):
            self.assertEqual("Lumea principală · ziua 22 · oprită", menu.status(p)[0])
            self.assertEqual(["Joacă", "Joc nou", "Încarcă un joc", "Intră la un prieten", "Personaje", "Setări și unelte"], self.rows())
            state = {"hosting": True, "ready": True, "open": False, "players": [{"om": 8, "nume": "Ana", "gazda": False}]}
            with mock.patch.object(menu, "running", lambda p: state):
                self.assertEqual(["Lumea e pornită · jocul tău e închis · în joc: Ana"], menu.status(p))
                self.assertEqual(["Intră în joc", "Salvează acum", "Salvează și oprește lumea", "Personaje", "Setări și unelte"], self.rows())
                self.answer(menu.tools)
                for words in ("Setări", "Regulile lumii", "Cine e în joc", "Salvări mai vechi", "Oprește forțat, fără salvare"):
                    self.assertIn(words, self.shown)
                state["open"] = True
                self.assertEqual("Intră în joc (e deja deschis)", self.rows()[0])
                self.assertIn("deja deschis", self.answer(menu.enter_game))
        self.answer(menu.heroes)
        self.assertIn("Schimbă personajul", self.shown)
        self.answer(menu.tools)
        self.assertIn("Regulile lumii", self.shown)
        self.assertNotIn("Oprește forțat, fără salvare", self.shown)
        self.answer(menu.worlds, "saves")  # salvările vechi sunt în „Încarcă un joc”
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
        with mock.patch.object(self.coop, "HERE", program / "launcher"), mock.patch.object(menu.os, "execv") as again:
            self.answer(menu.make_package)
            pack = self.home / "Downloads/warband-coop-2.0.tar.gz"
            with menu.tarfile.open(pack) as tar:
                self.assertEqual({(0, "")}, {(m.uid, m.uname) for m in tar})
                self.assertFalse([n for n in tar.getnames() if "pycache" in n])
            self.answer(menu.update, pack, "da")
            self.assertEqual("2.0", (p.work / "instalat").read_text())
            self.assertEqual(["înainte de 2.0"], [f.stem for f in menu.points(p)])
            again.assert_called_once()
            pack.write_bytes(b"rupt")
            with self.assertRaisesRegex(self.coop.CoopError, "nu e un pachet întreg"):
                self.answer(menu.update, pack, "da")
            evil = self.root / "rau.tar.gz"
            with menu.tarfile.open(evil, "w:gz") as tar:
                info = menu.tarfile.TarInfo("../../scapat")
                tar.addfile(info, io.BytesIO())
            with self.assertRaisesRegex(self.coop.CoopError, "nu e un pachet întreg"):
                self.answer(menu.update, "other", "da", texts=[str(evil)])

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


class TerminalTests(Base):
    """`coop` într-un terminal adevărat (pty), cu serverele false."""
    def setUp(self):
        test_launcher.LauncherTest.setUp(self)
        for name in ("ip", "ping", "steam", "less"):
            write(self.root / "bin" / name, "#!/bin/sh\nexit 0\n")
            (self.root / "bin" / name).chmod(0o755)
        self.master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 140, 0, 0))
        self.screen = ""
        self.menu = subprocess.Popen([sys.executable, str(self.root / "launcher/coop")], env={**self.env, "TERM": "xterm-256color"},
                                     stdin=slave, stdout=slave, stderr=slave, start_new_session=True)
        os.close(slave)
        self.children.append(self.menu)
        self.addCleanup(os.close, self.master)

    def see(self, text, seconds=30):
        """Așteaptă textul în ce s-a desenat de la ultima tastă."""
        end = time.monotonic() + seconds
        while text not in self.screen:
            self.assertLess(time.monotonic(), end, f"nu văd {text!r} în:\n{self.screen[-3000:]}")
            if select.select([self.master], [], [], 0.2)[0]:
                with contextlib.suppress(OSError):
                    self.raw = os.read(self.master, 65536).decode("utf-8", "replace")
                    self.screen += re.sub(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b\(B|\x1b[=>]", "", self.raw)

    def press(self, keys):
        self.screen = ""
        os.write(self.master, keys.encode())

    def redraw(self):
        """curses trimite doar ce s-a schimbat într-un rând; un alt ecran și înapoi îl desenează întreg."""
        self.press("5")
        self.see("Ghidul")
        self.press("q")

    def test_from_start_to_stop(self):
        self.see("WARBAND COOP · Beta 1.4")
        self.see("Intră la un prieten")
        self.press("1")
        self.see("Salvează și oprește lumea", 60)
        self.see("Intră în joc (e deja deschis)")
        self.assertEqual(1, sum("client_coop.exe" in e for e in self.events()), self.events())
        write(self.root / "players", "Eu\nAna")
        self.press("5")
        self.see("Oprește forțat")
        self.press("3")
        self.see("Ana")
        self.see("întârziere 41 ms")
        self.press("q")
        self.see("Oprește forțat")
        self.press("q")
        self.see("Salvează și oprește lumea")
        self.press("4")
        self.see("Schimbă personajul")
        self.press("2")
        self.see("Erou 5")
        self.see("lângă Praven")
        self.press("2")
        self.see("Joacă cu el")
        self.press("\r")
        self.wait(lambda: "wchar5" in self.events())
        self.see("Eu (tu): Erou 3")
        self.press("q")
        self.see("Salvează și oprește lumea")
        self.kill_game()  # jocul se închide; lumea merge mai departe
        self.wait(lambda: not self.state()["seen"])
        self.redraw()
        self.see("jocul tău e închis")
        self.press("4")
        self.see("Personaj nou")
        self.press("1")
        self.see("Îți faci un personaj nou")
        self.press("2")
        self.wait(lambda: sum("client_coop.exe" in e for e in self.events()) == 2)
        self.assertIn("wnew5", self.events())
        saved = json.loads(sorted((self.work / "backups").glob("sg00-*.json"))[-1].read_text())
        self.assertEqual([0, 0], [c["chosen"] for c in saved["characters"]])
        self.wait(lambda: self.state()["seen"])
        self.redraw()
        self.see("jocul tău e deschis")
        self.press("q")
        self.assertEqual(0, self.menu.wait(10))
        self.assertGreater(self.ours(), 0, "lumea merge și fără meniu")
        self.assertEqual(0, self.coop("stop").returncode)
        self.wait(lambda: self.ours() == 0)


if __name__ == "__main__":
    unittest.main()
