#!/usr/bin/env python3
"""Testele meniului: lumile, salvările și prietenii direct, iar drumul întreg printr-un terminal fals, pe calculatorul fals din test_launcher.py."""
import contextlib, fcntl, io, os, pty, re, select, struct, subprocess, sys, termios, time, unittest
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
        self.game_saves(self.coop, self.p, self.save_file("unu"))
        self.coop.write_safely(self.p.rules, b'{"damage": 50}')

    def answer(self, action, *choices, texts=()):
        """Rulează un ecran cu alegerile date; după ele omul iese."""
        given, typed = iter(choices), iter(texts)

        def pick(title, status, items, start=0):
            choice = next(given, None)
            status()
            if choice is not None:
                self.assertIn(choice, [key for key, _ in items()], title)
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
        self.answer(menu.saves, old, "da")
        self.assertEqual("unu", self.saved())
        self.assertTrue(self.coop.choose_save(self.p))
        self.assertIn("doi", [self.world(f) for f in self.p.backups.glob("pusa-deoparte-*.sav")])
        self.answer(menu.saves, "export")
        self.assertEqual(["unu"], [self.world(f) for f in self.work.with_name("warband-coop-salvari").glob("*.sav")])

    def test_nothing_is_swapped_while_the_world_runs(self):
        with mock.patch.object(menu, "running", lambda p: {"hosting": True, "ready": True, "open": True}):
            for action, choices in ((menu.worlds, ["new"]), (menu.saves, [self.coop.good_copies(self.p)[0]])):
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

    def test_from_start_to_stop(self):
        self.see("Joacă: pornește lumea")
        self.press("1")
        self.see("Personaje", 60)
        self.see("Salvează și oprește lumea")
        self.assertEqual(1, sum("client_coop.exe" in e for e in self.events()), self.events())
        self.press("1")
        self.see("Erou 5")
        self.press("2")
        self.see("Joacă de acum cu el")
        self.press("\r")
        self.wait(lambda: "wchar5" in self.events())
        self.see("jucătorul 1: Erou 3")
        self.press("q")
        self.see("Salvează și oprește lumea")
        os.kill(self.state()["client"], 9)  # jocul se închide; lumea merge mai departe
        self.see("jocul tău e închis")
        self.press("1")
        self.wait(lambda: sum("client_coop.exe" in e for e in self.events()) == 2)
        self.see("jocul tău e deschis")
        self.press("q")
        self.assertEqual(0, self.menu.wait(10))
        self.assertGreater(self.ours(), 0, "lumea merge și fără meniu")
        self.assertEqual(0, self.coop("stop").returncode)
        self.wait(lambda: self.ours() == 0)


if __name__ == "__main__":
    unittest.main()
