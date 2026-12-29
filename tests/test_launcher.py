#!/usr/bin/env python3
"""Testele lansatorului, cu jocul, Wine și gamescope înlocuite de procese false, într-un folder temporar."""
import contextlib, hashlib, importlib.machinery, importlib.util, io, json, os, re, signal, socket, subprocess, sys, tempfile, time, unittest, zipfile
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
EXES = {"client": ("mb_warband_wse2_x64.exe", "client_coop.exe"), "campaign": ("campaign.exe", "campaign_coop.exe"),
        "battle": ("battle.exe", "battle_coop.exe")}

# Un singur program fals care joacă rolul lui wine: se poartă după numele executabilului cerut.
FAKE_WINE = r'''#!%(python)s
import os, re, signal, socket, subprocess, sys, time
from pathlib import Path
T = Path("%(root)s"); args = sys.argv[1:]; exe = Path(args[0]).name
mode = (T / "mode").read_text(); console = T / "console"
def event(text):
    with open(T / "events", "a") as f: f.write(text + "\n")
def on_term(*_): event("term " + exe); os._exit(0)
signal.signal(signal.SIGTERM, on_term)
def bind(config):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", int(re.search(r"iServerPort=(\d+)", Path(config.replace("\\", "/")).read_text())[1]))); return s
def log(text):
    if not Path("Logs").is_dir(): return  # the real server writes no log then, and says nothing
    with open("Logs/coop_campaign_server.log", "a") as f: f.write("12:00:00 - " + text + "\n")
event("start " + " ".join([exe] + args[1:]))
if exe == "wineboot":
    Path(os.environ["WINEPREFIX"]).mkdir(parents=True)
elif exe == "campaign_coop.exe":
    if mode == "die": sys.exit(3)
    console.unlink(missing_ok=True)
    s = bind(args[2])
    saves = Path(os.environ["WINEPREFIX"], "drive_c/users/steamuser/Documents/Mount&Blade Warband WSE2/CoopCampaign/Savegames")
    if "--load-game" in args: event("loaded " + (saves / "sg00.sav").read_bytes()[12:].decode().strip("."))
    log("[COOP] Kampanya sunucusu kayit yuklendi" if "--load-game" in args else "[COOP] Campaign server world initialized")
    time.sleep(0.3)
    if mode == "hang": event("hanging"); time.sleep(600)
    event("ready"); log("[COOP] HAZIR: dunya calisiyor"); seen = 0; ticks = 0; chosen = {3: 1, 5: 0}
    while True:
        lines = console.read_text().split("\n")[:-1] if console.exists() else []
        for line in lines[seen:]:
            if line == "wtick":
                ticks += 1
                if ticks == 1: log("[COOP] Konsol IPC tetigi aktif.")
                if ticks == 5: event("ticked")
            if line == "wchars":  # two characters of one player, as coop_char_list writes them
                for nr, on in chosen.items(): log(f"[COOP] PERSONAJ nr={nr} om=77 ales={on} intrat=0 nivel=4 faima=20 bani=300 oameni=12 feude={nr // 5} loc=(Praven) regat=() nume=Erou {nr}")
                log("[COOP] PERSONAJE: 2")
            if line == "wwho":  # the players of the file "players", as coop_who writes them
                players = [p for p in ((T / "players").read_text().splitlines() if (T / "players").exists() else []) if p]
                for k, p in enumerate(players): log(f"[COOP] JUCATOR om={77 + k} ping=4{k} gazda={int(k == 0)} nume={p}")
                log(f"[COOP] JUCATORI: {len(players)} lupte={int((T / 'mode').read_text() == 'fight')}")
            for nr in chosen:
                if line in (f"wchar{nr}", f"wnew{nr}"):
                    event(line); chosen = {k: int(k == nr and line.startswith("wchar")) for k in chosen}; log("[COOP] PERSONAJ SCHIMBAT: 0"); break
            if line not in ("wsave", "wask", "wauto"): continue  # wauto: salvarea făcută de joc, fără cererea lansatorului
            mode = (T / "mode").read_text()
            if line == "wask" and mode == "rides": log("[COOP] KAYIT ODA: asked"); event("asked"); continue
            if mode == "mute": event("muted"); continue
            if mode == "nosave": log("[COOP] KAYIT ODA: failed"); continue
            log("[COOP] IZ-KAYIT giris no=1")
            count = (T / "events").read_text().count("saved") + 1
            data = b"WRDR" + (1174).to_bytes(4, "little") + (1601).to_bytes(4, "little") + f"lume{count}".encode() + b"." * 1000
            saves.mkdir(parents=True, exist_ok=True)
            if mode == "crash-in-save": (saves / "sg00.sav").write_bytes(data[:700]); event("crashed"); os._exit(9)
            time.sleep(0.2)
            (saves / "sg00.sav").write_bytes(data[:100] if mode == "small" else data)
            log("[COOP] KAYIT: dunya kaydedildi (kampanya saati=1h)"); event("saved")
            if line != "wauto": log("[COOP] KAYIT ODA: verified slot=0")
        seen = len(lines); time.sleep(0.02)
elif exe == "tick.exe":
    request = Path(args[1].removeprefix("Z:"))
    while True:
        text = "wtick"
        if request.exists(): text = request.read_text(); request.unlink()
        with open(console, "a") as f: f.write(text + "\n")
        time.sleep(0.05)
elif exe == "battle_coop.exe":
    if mode == "battle-die": sys.exit(4)
    s = bind(args[2])
    slot = re.search(r"battle_config_(\d)", args[2])[1]
    Path("WSE/CoopCampaign").mkdir(parents=True, exist_ok=True)
    beat = 0
    while True:  # as battle_ipc.lua: a sign of life, unless the test froze this server ("load": froze while loading a scene)
        freeze = T / f"freeze{slot}"
        word = freeze.read_text() if freeze.exists() else None
        beat += 1
        if word != "hard": Path(f"WSE/CoopCampaign/coop_alive_{slot}.txt").write_text(f"{beat} {int(word == 'load')}")
        if word == "load": (T / f"freeze{slot}").write_text("hard")
        time.sleep(0.1)
elif exe.endswith("steam.exe"):  # ca în Proton: jocul e alt proces, cu calea lui la început; steam.exe rămâne viu după el
    subprocess.Popen(["Z:" + args[1].replace("/", "\\"), "600"], executable="/bin/sleep")
    time.sleep(600)
else:
    time.sleep(600)
'''


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, content=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content if isinstance(content, bytes) else content.encode())


def free_port():
    while True:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        with contextlib.suppress(OSError), contextlib.ExitStack() as stack:
            for offset in (0, 1, 3, 5, 7):
                stack.enter_context(socket.socket(socket.AF_INET, socket.SOCK_DGRAM)).bind(("127.0.0.1", port + offset))
            return port


def is_64_bit(data):
    header = int.from_bytes(data[60:64], "little")
    return data[:2] == b"MZ" and data[header:header + 6] == b"PE\0\0\x64\x86"


class LauncherTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.home, self.work = self.root / "home", self.root / "home/Games/warband-coop"
        self.steam = self.home / ".local/share/Steam/steamapps/common"
        self.port, self.children = free_port(), []
        self.addCleanup(self.kill_leftovers)
        self.make_repo()
        self.make_computer()

    def make_repo(self):
        """Copia lansatorului, lângă un „mod” mic; doar portul diferă, ca testul să nu depindă de un server adevărat."""
        code = (REPO / "launcher/coop").read_text()
        self.assertIn("\nPORT = 7240 ", code)
        write(self.root / "launcher/coop", code.replace("\nPORT = 7240 ", f"\nPORT = {self.port} "))
        self.constant("WATCH_EVERY", 0.2)
        for name in ("py2run.py", "menu.py", "ui.py", "texts.py", "english.py", "guide.en.md"):
            write(self.root / "launcher" / name, (REPO / "launcher" / name).read_bytes())
        mod, go = self.root / "mod", []
        for kind, (before, after) in EXES.items():
            old = f"{kind} AAAA".encode()
            new = old.replace(b"AAAA", b"BBBB")
            a, b, c, d, e = {"client": ("origExe", "clientExe", "origSHA", "patchedSHA", "patches"),
                             "campaign": ("serverExe", "patchedServerExe", "serverOrigSHA", "serverPatchedSHA", "serverPatches"),
                             "battle": ("battleExe", "patchedBattleExe", "battleOrigSHA", "battlePatchedSHA", "battlePatches")}[kind]
            go.append(f'{a} = "{before}"\n{b} = "{after}"\n{c} = "{sha(old)}"\n{d} = "{sha(new)}"\n'
                      f'var {e} = []patch{{\n\t{{{old.index(b"A"):#x}, "41414141", "42424242"}},\n}}\n')
        write(mod / "golauncher/files.go", "\n".join(go))
        write(mod / "module_system/build_module.bat", 'set "STEPS=process_a.py"\n')
        write(mod / "module_system/module_info.py", 'export_dir = "C:/nu/aici/"\n')
        write(mod / "module_system/process_a.py", 'from module_info import *\nprint "python 2"\nopen(export_dir + "scripts.txt", "w").write("compilat")\n')
        write(mod / "module_files/module.ini", "compatible_savegame_module_version = 1601\n")
        write(mod / "module_files/client/rgl_config.ini", "[Graphics]\nbWindowed=true\n\n[Network]\niNumPlayersLimit=16\n")
        for name in ("server_config.ini", "campaign.txt", "battle_0.txt", "battle_config_0.ini"):
            text = (REPO / "mod/module_files/server" / name).read_text()
            write(mod / "module_files/server" / name, text.replace("7240", str(self.port)))

    def make_computer(self):
        game = self.steam / "MountBlade Warband"
        for name, content in {"mb_warband.exe": "joc", "dinput8.dll": "x", "Modules/Native/map.txt": "harta",
                              "Modules/Native/Sounds/a.ogg": "sunet", "Modules/Altul/module.ini": "x"}.items():
            write(game / name, content)
        self.make_zip()
        for path, code in ((self.steam / "Proton - Experimental/files/bin/wine", FAKE_WINE % {"python": sys.executable, "root": self.root}),
                           (self.root / "bin/gamescope", '#!/bin/sh\nwhile [ "$1" != -- ]; do shift; done; shift\nDISPLAY=:77 exec "$@"\n')):
            write(path, code)
            path.chmod(0o755)
        write(self.home / ".steam/steam.pid", str(os.getpid()))
        write(self.root / "mode", "ok")
        self.env = {"HOME": str(self.home), "PATH": f"{self.root / 'bin'}:{os.environ['PATH']}", "DISPLAY": ":0", "TEST_ROOT": str(self.root)}

    def make_zip(self, campaign=b"campaign AAAA"):
        (self.home / "Downloads").mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(self.home / "Downloads/WSE2.zip", "w") as archive:
            for kind, (name, _) in EXES.items():
                archive.writestr(name, campaign if kind == "campaign" else f"{kind} AAAA")

    def kill_leftovers(self):
        mark = f"TEST_ROOT={self.root}".encode()
        for folder in Path("/proc").glob("[0-9]*"):
            with contextlib.suppress(OSError):
                if mark in (folder / "environ").read_bytes().split(b"\0"):
                    os.kill(int(folder.name), signal.SIGKILL)
        for child in self.children:
            child.wait()

    # -------- ajutoare

    def constant(self, name, value):
        path = self.root / "launcher/coop"
        code, count = re.subn(rf"(?m)^{name} = \S+", f"{name} = {value}", path.read_text())
        self.assertEqual(count, 1, name)
        path.write_text(code)

    def coop(self, *args):
        return subprocess.run([sys.executable, str(self.root / "launcher/coop"), *args], env=self.env, capture_output=True, text=True, timeout=60)

    def test_rules_of_the_host_stay_for_the_next_time(self):
        code = (f"import importlib.util as u, importlib.machinery as m, argparse, pathlib\n"
                f"s = u.spec_from_loader('coop', m.SourceFileLoader('coop', {str(REPO / 'launcher/coop')!r})); c = u.module_from_spec(s); s.loader.exec_module(c)\n"
                f"p = argparse.Namespace(work=pathlib.Path({str(self.root)!r}), rules=pathlib.Path({str(self.root / 'rules.json')!r}))\n"
                "a = lambda **k: argparse.Namespace(**{'damage': None, 'fallen': None, 'battle_size': None, **k})\n"
                "assert c.saved_rules(p) == {}\n"
                "c.choose_rules(p, a(damage='50', fallen='privesc')); c.choose_rules(p, a()); c.choose_rules(p, a(battle_size=300))\n"
                "assert c.saved_rules(p) == {'damage': 50, 'fallen': 2, 'battle_size': 300}, c.saved_rules(p)\n"
                "for bad in ('[]', 'x', '{\"damage\": 7, \"fallen\": \"2\"}'):\n"
                "    p.rules.write_text(bad); assert c.saved_rules(p) == {}, bad\n")
        done = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True)
        self.assertEqual("", done.stderr)
        for wrong in (["--damage", "30"], ["--battle-size", "9"], ["--battle-size", "x"], ["--fallen", "nu"]):
            self.assertEqual(2, self.coop("host", *wrong).returncode)

    def host(self):
        """Mereu cu SIGINT ignorat, ca un job pornit cu & de bash: așa a picat testul când suita rula în fundal."""
        with open(self.root / "host.out", "w") as out:
            before = signal.signal(signal.SIGINT, signal.SIG_IGN)
            try:
                process = subprocess.Popen([sys.executable, "-u", str(self.root / "launcher/coop"), "host"], env=self.env, stdout=out, stderr=out)
            finally:
                signal.signal(signal.SIGINT, before)
        self.children.append(process)
        self.wait(lambda: "Totul e pornit" in self.output() or process.poll() is not None)
        self.assertIsNone(process.poll(), self.output())
        return process

    def output(self):
        return (self.root / "host.out").read_text()

    def events(self):
        path = self.root / "events"
        return path.read_text().splitlines() if path.exists() else []

    def position(self, start):
        return next(i for i, line in enumerate(self.events()) if line.startswith(start))

    def wait(self, condition, seconds=20):
        end = time.monotonic() + seconds
        while not condition():
            self.assertLess(time.monotonic(), end, f"a durat prea mult; {self.events()}")
            time.sleep(0.05)

    def ours(self):
        mark = f"TEST_ROOT={self.root}".encode()
        count = 0
        for folder in Path("/proc").glob("[0-9]*"):
            with contextlib.suppress(OSError):
                variables = (folder / "environ").read_bytes().split(b"\0")
                count += mark in variables and any(v.startswith(b"COOP_SESSION=") for v in variables)
        return count

    def marked(self, prefix=None):
        """{pid: linia de comandă} pentru procesele testului, eventual doar cele dintr-un prefix."""
        found = {}
        for folder in Path("/proc").glob("[0-9]*"):
            with contextlib.suppress(OSError):
                variables = (folder / "environ").read_bytes().split(b"\0")
                if f"TEST_ROOT={self.root}".encode() in variables and (not prefix or f"WINEPREFIX={self.work / prefix}".encode() in variables):
                    found[int(folder.name)] = (folder / "cmdline").read_bytes().decode()
        return found

    def games(self):
        return [pid for pid, line in self.marked().items() if line.startswith("Z:") and "client_coop.exe" in line]

    def kill_game(self):
        """Omul închide jocul: moare doar procesul lui, pornitorul rămâne."""
        self.wait(self.games)
        os.kill(self.games()[0], signal.SIGKILL)

    def steam_files(self):
        return {str(p): sha(p.read_bytes()) for p in self.steam.rglob("*") if p.is_file()}

    def saves(self):
        return self.work / "pfx/drive_c/users/steamuser/Documents/Mount&Blade Warband WSE2/CoopCampaign/Savegames"

    def state(self):
        return json.loads((self.work / "state.json").read_text())

    def copies(self):
        """Lumile din copii, cea mai veche prima."""
        return [self.world(p) for p in sorted((self.work / "backups").glob("sg00-*.sav"))]

    def world(self, path):
        return path.read_bytes()[12:].decode().strip(".")

    def last(self, start):
        return [e for e in self.events() if e.startswith(start)][-1]

    def autosave(self):
        """Jocul salvează singur; întoarce numele lumii după ce lansatorul a copiat-o."""
        self.wait(self.copies)  # prima salvare, cerută de lansator, să nu se amestece cu aceasta
        count = self.events().count("saved")
        with open(self.root / "console", "a") as file:
            file.write("wauto\n")
        self.wait(lambda: self.events().count("saved") > count)
        world = self.world(self.saves() / "sg00.sav")
        self.wait(lambda: world in self.copies())
        return world

    def save_file(self, name, size=1000, version=1601):
        return b"WRDR" + (1174).to_bytes(4, "little") + version.to_bytes(4, "little") + name.encode() + b"." * size

    def launcher(self):
        """Lansatorul ca modul, cu un folder de lucru fals: pentru regulile salvărilor, fără procese."""
        loader = importlib.machinery.SourceFileLoader("coop_launcher", str(self.root / "launcher/coop"))
        module = importlib.util.module_from_spec(importlib.util.spec_from_loader("coop_launcher", loader))
        loader.exec_module(module)
        paths = module.Paths()
        for name, value in vars(paths).items():
            if isinstance(value, Path):
                setattr(paths, name, self.home / value.relative_to(Path.home()))
        write(paths.module / "module.ini", "compatible_savegame_module_version = 1601\n")
        paths.saves.mkdir(parents=True)
        return module, paths

    def game_saves(self, module, paths, data, finished=True):
        write(paths.server_log, f"{module.SAVING} no=1\n" + (f"{module.SAVED}\n" if finished else ""))
        (paths.saves / "sg00.sav").write_bytes(data)
        return module.keep_save(paths)

    # -------- testele

    def test_prepare_copy(self):
        before = self.steam_files()
        self.assertEqual(self.coop("join", "10.147.17.5").returncode, 0)
        game, module = self.work / "game", self.work / "game/Modules/CoopCampaign"
        self.assertEqual(self.steam_files(), before, "instalarea Steam s-a schimbat")
        self.assertEqual((game / "campaign_coop.exe").read_bytes(), b"campaign BBBB")
        self.assertEqual((game / "campaign.exe").read_bytes(), b"campaign AAAA")
        self.assertFalse((game / "dinput8.dll").exists() or (game / "Modules/Altul").exists())
        self.assertEqual([(module / n).read_text() for n in ("scripts.txt", "map.txt", "Sounds/a.ogg")], ["compilat", "harta", "sunet"])
        client = (module / "client/rgl_config.ini").read_text()
        for line in ("bWindowed=true", "iNumPlayersLimit=250", "server_address=10.147.17.5", "[Messages]\niMultiplayerKills=0"):
            self.assertIn(line, client)
        self.assertNotIn("iNumPlayersLimit=16", client)
        self.wait(lambda: any(e.startswith("start steam.exe") for e in self.events()) or any("steam.exe" in e for e in self.events()))
        self.assertIn("--address 10.147.17.5 --campaign", self.events()[-1])
        self.assertFalse(any("campaign_coop" in e for e in self.events()), "invitatul nu pornește servere")
        self.assertEqual(self.coop("stop").returncode, 0)
        self.assertEqual(self.ours(), 0)

    def test_only_the_client_waits_for_the_screen(self):
        module, paths = self.launcher()
        started = {}
        def start(paths, state, name, command, env):
            started[name] = env
            return mock.Mock(wait=mock.Mock(side_effect=subprocess.TimeoutExpired("joc", 3)))
        def dxvk(paths, **before):
            with mock.patch.dict(os.environ, before), mock.patch.multiple(module, start=start, address_for_client=lambda *a: [], wine=lambda p: "wine",
                                 server_env=lambda p, s, **extra: module.wine_env(p, **extra)):
                if not before:
                    os.environ.pop("DXVK_CONFIG", None)
                module.start_client(paths, {}, "127.0.0.1")
                module.start_battle(paths, {}, 0)
            return started["client"].get("DXVK_CONFIG"), started["battle_0"].get("DXVK_CONFIG")
        paths.proton = lambda: self.steam / "Proton - Experimental"
        paths.vsync = True
        self.assertEqual(dxvk(paths), ("d3d9.presentInterval = 1", None))
        self.assertEqual(dxvk(paths, DXVK_CONFIG="a = 1"), ("a = 1; d3d9.presentInterval = 1", "a = 1"))
        own = "d3d9.presentInterval = 0"
        self.assertEqual(dxvk(paths, DXVK_CONFIG=own), (own, own))
        write(self.home / ".config/warband-coop.ini", "[client]\nvsync = nu\n")
        with mock.patch.dict(os.environ, HOME=str(self.home)):
            off = module.Paths()
        off.proton = paths.proton
        self.assertEqual(dxvk(off), (None, None))

    def test_directx_is_64_bit(self):
        library = lambda machine, name: b"MZ" + b"\0" * 58 + (64).to_bytes(4, "little") + b"PE\0\0" + machine + name
        wide, narrow = b"\x64\x86", b"\x4c\x01"
        module, paths = self.launcher()
        paths.steam_game = lambda: self.steam / "MountBlade Warband"
        paths.proton = lambda: self.steam / "Proton - Experimental"
        paths._custom = lambda name: self.root / "lipsa.exe"
        dxvk = paths.proton() / "files/lib/wine/dxvk/x86_64-windows/d3d9.dll"
        write(dxvk, library(wide, b"dxvk"))
        write(paths.game / "d3dx9_43.dll", library(narrow, b"steam"))
        dxvk.chmod(0o444), (paths.game / "d3dx9_43.dll").chmod(0o444)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            module.prepare_directx(paths)  # fără arhivă: doar un avertisment, serverele pot merge
        self.assertIn("lipsesc bibliotecile DirectX", out.getvalue())
        self.assertIn(b"steam", (paths.game / "d3dx9_43.dll").read_bytes())
        write(self.root / "lipsa.exe", "altceva")
        with self.assertRaisesRegex(module.CoopError, "SHA-256"):
            module.prepare_directx(paths)
        for name in module.DIRECTX:
            write(paths.work / "directx" / name, library(wide, name.encode()))
        for _ in range(2):
            module.prepare_directx(paths)
        for name in (*module.DIRECTX, "d3d9.dll"):
            self.assertTrue(is_64_bit((paths.game / name).read_bytes()), name)

    def test_directx_from_the_real_archive(self):
        archive = Path.home() / ".cache/winetricks/directx9/directx_Jun2010_redist.exe"
        if not archive.exists():
            self.skipTest("arhiva Microsoft nu e pe disc")
        module, _ = self.launcher()
        module.extract_directx(archive, self.root / "directx")
        self.assertEqual({p.name for p in (self.root / "directx").iterdir()}, set(module.DIRECTX))
        self.assertTrue(all(is_64_bit(p.read_bytes()) for p in (self.root / "directx").iterdir()))

    def test_second_preparation_keeps_player_files(self):
        self.coop("join", "10.0.0.1"), self.coop("stop")
        config = self.work / "game/Modules/CoopCampaign/client/rgl_config.ini"
        config.write_text(config.read_text().replace("bWindowed=true", "bWindowed=false"))
        write(self.work / "game/WSE/CoopCampaign/stare.db", "stare")
        write(self.root / "mod/module_files/nou.txt", "nou")  # modul schimbat: se recompilează
        self.assertEqual(self.coop("join", "10.0.0.2").returncode, 0)
        text = config.read_text()
        self.assertTrue("bWindowed=false" in text and "server_address=10.0.0.2" in text and "10.0.0.1" not in text)
        self.assertEqual((self.work / "game/WSE/CoopCampaign/stare.db").read_text(), "stare")
        self.assertTrue((self.work / "game/Modules/CoopCampaign/nou.txt").exists())

    def test_wrong_sha_is_refused(self):
        self.make_zip(campaign=b"campaign AAAA alta versiune")
        result = self.coop("host")
        self.assertEqual(result.returncode, 1)
        self.assertIn("campaign.exe nu este din WSE2 1.1.5.8", result.stderr)
        self.assertFalse((self.work / "game").exists())
        self.assertEqual(self.events(), [])

    def test_work_folder_inside_steam_is_refused(self):
        write(self.home / ".config/warband-coop.ini", f"[paths]\nwork = {self.steam / 'MountBlade Warband/coop'}\n")
        self.assertIn("atinge instalarea Steam", self.coop("host").stderr)

    def test_invalid_address(self):
        for address in ("", "gazda", "10.0.0", "10.0.0.256", "0.0.0.0", "239.1.1.1", "255.255.255.255", "10.0.0.1:7240", "10.0.0.1\nx=1", "::1"):
            result = self.coop("join", address)
            self.assertEqual(result.returncode, 1, address)
            self.assertRegex(result.stderr, "Adres")
        self.assertFalse(self.work.exists())

    def test_host_order_tick_and_stop(self):
        host = self.host()
        self.wait(lambda: "ticked" in self.events())
        order = [self.position(s) for s in ("start wineboot", "start campaign_coop.exe", "ready", "start tick.exe", "start battle_coop.exe")]
        client = next(i for i, line in enumerate(self.events()) if "client_coop.exe" in line)
        self.assertEqual(order, sorted(order))
        self.assertGreater(client, max(i for i, line in enumerate(self.events()) if "battle_coop" in line))
        self.assertIn("--address 127.0.0.1 --campaign", self.events()[client])
        self.assertNotIn("--load-game", self.events()[order[1]])
        server = self.work / "game/Modules/CoopCampaign/server"
        self.assertIn(f"set_port {self.port + 7}", (server / "battle_3.txt").read_text())
        passwords = {re.search(r"set_pass_admin (\S+)", p.read_text())[1] for p in (*server.glob("battle_[0-3].txt"), server / "campaign.txt")}
        self.assertTrue(len(passwords) == 1 and "DEGISTIR" not in passwords)
        # un proces străin care arată ca al nostru, dar are alt cod de sesiune
        stranger = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)", "campaign_coop.exe"], env={**self.env, "COOP_SESSION": "alta"})
        self.children.append(stranger)
        self.assertIn("rulează deja", self.coop("host").stderr)
        # ajutorul de consolă căzut este repornit
        os.kill(json.loads((self.work / "state.json").read_text())["tick"], signal.SIGKILL)
        self.wait(lambda: sum(e.startswith("start tick.exe") for e in self.events()) == 2)

        result = self.coop("stop")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertLess(self.position("saved"), min(i for i, line in enumerate(self.events()) if line.startswith("term")))
        self.assertEqual(self.ours(), 1, "trebuia să rămână doar procesul străin")
        self.assertIsNone(stranger.poll())
        self.assertEqual(host.wait(10), 0, self.output())
        # a doua pornire încarcă lumea; Ctrl+C salvează și el
        saved = self.events().count("saved")
        host = self.host()
        self.assertTrue(any("campaign_coop.exe" in e and "--load-game" in e for e in self.events()))
        host.send_signal(signal.SIGINT)
        self.assertEqual(host.wait(20), 0, self.output())
        self.assertGreater(self.events().count("saved"), saved)

    def test_game_and_servers_use_separate_prefixes(self):
        """Cu un singur prefix, Wine ținea ferestrele pe ecranul invizibil al serverelor, iar jocul cădea la pornire pe ecranul gazdei."""
        self.host()
        found = {}
        for folder in Path("/proc").glob("[0-9]*"):
            with contextlib.suppress(OSError):
                env = dict(v.split("=", 1) for v in (folder / "environ").read_text(errors="replace").split("\0") if "=" in v)
                if env.get("TEST_ROOT") == str(self.root) and "WINEPREFIX" in env:
                    found.setdefault(env["WINEPREFIX"], set()).add(env["DISPLAY"])
        self.assertEqual(found, {str(self.work / "pfx"): {":77"}, str(self.work / "pfx-client"): {":0"}})

    def test_unconfirmed_save_stops_nothing(self):
        write(self.root / "mode", "nosave")
        self.host()
        running = self.ours()
        result = self.coop("stop")
        self.assertEqual((result.returncode, self.ours()), (1, running))
        self.assertIn("nu am oprit nimic", result.stderr)
        self.assertEqual(self.coop("stop", "--force").returncode, 0)
        self.assertEqual(self.ours(), 0)

    def test_frozen_campaign_tells_the_player_what_to_do(self):
        self.constant("SAVE_EVERY", 1)
        write(self.root / "mode", "nosave")
        self.host()
        self.wait(lambda: self.output().count("nu a fost confirmată") >= 4, 30)
        self.assertEqual(self.output().count("coop stop --force"), 1)
        self.assertLess(self.output().index("nu a fost confirmată"), self.output().index("de 3 ori la rând"))
        self.assertEqual(self.coop("stop", "--force").returncode, 0)

    def test_server_dies_at_start(self):
        for mode, name in (("die", "Serverul de campanie"), ("battle-die", "Serverul de luptă 0")):
            write(self.root / "mode", mode)
            result = self.coop("host")
            self.assertEqual(result.returncode, 1)
            self.assertIn(f"{name} s-a închis la pornire", result.stderr)
            self.assertFalse(any("client_coop.exe" in e for e in self.events()))
            self.assertEqual(self.ours(), 0)
            self.assertFalse((self.work / "state.json").exists())

    def test_saves_are_never_replaced(self):
        saves = self.saves()
        write(self.work / "pfx/.coop-ready")
        write(self.work / "pfx-client/.coop-ready")
        for name, message in (("last_savegame_backup.sav", "Nu creez o lume nouă"), ("sg00.sav", "stricată")):
            write(saves / name, "vechi")
            self.assertIn(message, self.coop("host").stderr)
            self.assertEqual((saves / name).read_text(), "vechi")
        self.assertEqual(self.events(), [])

    def test_signals(self):
        """SIGTERM salvează și oprește, ca Ctrl+C; o fereastră închisă (SIGHUP) nu oprește supravegherea."""
        host = self.host()
        world = self.autosave()
        host.send_signal(signal.SIGHUP)
        os.kill(self.state()["campaign"], signal.SIGKILL)
        self.wait(lambda: f"loaded {world}" in self.events())
        self.wait(lambda: "merge din nou" in (self.work / "logs/host.log").read_text())
        count = self.events().count("saved")
        host.send_signal(signal.SIGTERM)
        self.assertEqual(host.wait(20), 0)
        self.assertGreater(self.events().count("saved"), count)
        self.assertEqual(self.ours(), 0)

    def test_periodic_save(self):
        self.constant("SAVE_EVERY", 1)
        self.host()
        self.wait(lambda: len(self.copies()) >= 3)
        worlds = self.copies()
        self.assertEqual(worlds, sorted(set(worlds), key=lambda w: int(w[4:])))
        self.assertEqual(self.coop("stop").returncode, 0)
        self.assertEqual(self.copies()[-1], self.world(self.saves() / "sg00.sav"), "oprirea păstrează ultima lume")

    def test_a_postponed_save_is_no_failure(self):
        """Cât merge cineva pe hartă, serverul amână salvarea periodică; `coop stop` salvează oricum pe loc."""
        self.constant("SAVE_EVERY", 1)
        self.host()
        self.wait(self.copies)
        write(self.root / "mode", "rides")
        self.wait(lambda: self.events().count("asked") >= 5)
        self.assertNotIn("nu a fost confirmată", self.output())
        saved = self.events().count("saved")
        self.assertEqual(self.coop("stop").returncode, 0)
        self.assertEqual(self.events().count("saved"), saved + 1)

    def test_a_postponed_save_that_never_comes_is_told(self):
        self.constant("SAVE_EVERY", 1)
        self.constant("SAVE_ASKED", 1)
        self.host()
        self.wait(self.copies)
        write(self.root / "mode", "rides")
        self.wait(lambda: self.output().count("nu a fost confirmată") >= 1, 30)
        self.assertEqual(self.coop("stop").returncode, 0)

    def test_keeps_last_five_good_copies(self):
        module, paths = self.launcher()
        for number in range(1, 8):
            self.assertIsNone(self.game_saves(module, paths, self.save_file(f"lume{number}")))
            self.assertIsNone(module.keep_save(paths), "aceeași salvare nu ocupă două locuri")
        good = [f"lume{n}" for n in range(3, 8)]
        self.assertEqual(self.copies(), good)
        # nimic din ce e gol, neterminat, stricat sau suspect de mic nu intră între copii și nu scoate una bună
        for data, finished in ((b"", True), (b"WRDR", True), (b"x" * 1000, True), (self.save_file("alta", version=7), True),
                               (self.save_file("scurt", size=10), True), (self.save_file("neterminat"), False)):
            self.assertIsNotNone(self.game_saves(module, paths, data, finished))
            self.assertEqual(self.copies(), good)
        # disc plin în timpul copierii
        def full(*_):
            raise OSError(28, "No space left on device")
        real, module.os = module.os, type("os", (), {**vars(os), "fsync": staticmethod(full)})
        self.assertIn("No space left", self.game_saves(module, paths, self.save_file("lume8")))
        module.os = real
        self.assertEqual(self.copies(), good)
        # o copie stricată pe disc nu se numără printre cele cinci
        broken = sorted(paths.backups.glob("sg00-*.sav"))[-1]
        broken.write_bytes(broken.read_bytes()[:300])
        self.assertIsNone(self.game_saves(module, paths, self.save_file("lume9")))
        self.assertEqual([self.world(p) for p in reversed(module.good_copies(paths))], ["lume3", "lume4", "lume5", "lume6", "lume9"])

    def test_start_returns_to_newest_good_copy(self):
        module, paths = self.launcher()
        save = paths.saves / "sg00.sav"
        self.assertFalse(module.choose_save(paths), "fără salvări: lume nouă")
        for world in ("veche", "buna"):
            self.game_saves(module, paths, self.save_file(world))
        self.assertTrue(module.choose_save(paths))
        self.assertFalse(list(paths.backups.glob("pusa-deoparte-*")))
        whole = save.read_bytes()
        for number, damaged in enumerate((whole[:500], b"", b"altceva", self.save_file("neconfirmata")), 1):
            save.write_bytes(damaged)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertTrue(module.choose_save(paths))
            self.assertIn("Revin la cea mai nouă copie bună", out.getvalue())
            self.assertEqual(save.read_bytes(), whole)
            aside = [p.read_bytes() for p in paths.backups.glob("pusa-deoparte-*")]
            self.assertTrue(len(aside) == number and damaged in aside, "fișierul înlocuit se păstrează")
        save.unlink()
        newest = module.good_copies(paths)[0]
        newest.write_bytes(newest.read_bytes()[:500])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(module.choose_save(paths))
        self.assertEqual(self.world(save), "veche", "copia cea mai nouă era stricată")

    def test_truncated_save_after_stop(self):
        self.host()
        self.assertEqual(self.coop("stop").returncode, 0)
        save = self.saves() / "sg00.sav"
        world = self.world(save)
        save.write_bytes(save.read_bytes()[:500])
        self.host()
        self.assertIn("Revin la cea mai nouă copie bună", self.output())
        self.assertEqual(self.last("loaded"), f"loaded {world}")

    def test_crash_is_restarted_from_last_good_save(self):
        host = self.host()
        world = self.autosave()
        for text, crash in (("cădere simplă", None), ("cădere în timpul salvării", "crash-in-save")):
            starts = self.output().count("merge din nou")
            if crash:
                write(self.root / "mode", crash)
                with open(self.root / "console", "a") as file:
                    file.write("wauto\n")
                self.wait(lambda: "crashed" in self.events())
                write(self.root / "mode", "ok")
            else:
                os.kill(self.state()["campaign"], signal.SIGKILL)
            self.wait(lambda: self.output().count("merge din nou") > starts, 40)
            self.assertEqual(self.last("loaded"), f"loaded {world}", text)
        self.assertEqual(sum("client_coop.exe" in e for e in self.events()), 3, "jocul gazdei pornește din nou")
        self.assertEqual(self.coop("stop").returncode, 0)
        self.assertEqual((host.wait(10), self.ours()), (0, 0))

    def test_a_friend_comes_and_the_world_stops_after_everybody(self):
        self.constant("ALONE_FOR", 1)
        write(self.root / "bin/notify-send", f'#!/bin/sh\necho "$4" >> "{self.root}/told"\n')
        (self.root / "bin/notify-send").chmod(0o755)
        write(self.home / ".config/warband-coop.ini", "[host]\nautostop = da\n")
        host = self.host()
        def players(*names, word="KATILDI"):
            write(self.root / "players", "\n".join(names))
            with open(self.work / "game/Logs/coop_campaign_server.log", "a") as log:
                log.write(f"12:00:00 - [COOP] {word}: player_no=1\n")
            self.wait(lambda: [p["nume"] for p in self.state().get("players", [])] == list(names))
        players("Eu"), players("Eu", "Ana")
        self.wait((self.root / "told").exists)
        self.kill_game()
        players("Ana", word="AYRILDI")
        time.sleep(2.5)
        self.assertIsNone(host.poll(), "prietenul încă joacă")
        write(self.root / "mode", "fight")
        players(word="AYRILDI")
        time.sleep(2.5)
        self.assertIsNone(host.poll(), "prietenul e în luptă")
        write(self.root / "mode", "ok")
        self.assertEqual((host.wait(20), self.ours()), (0, 0), self.output())
        self.assertIn("Lumea e salvată", self.output())
        self.assertEqual("Ana a intrat în lume.\n", (self.root / "told").read_text(), "o singură dată, și nu despre gazdă")

    def test_last_copy_of_each_day_stays(self):
        module, paths = self.launcher()
        with mock.patch.object(module.time, "strftime") as clock:
            for day in range(1, 11):
                for hour in (10, 20):
                    clock.return_value = f"202601{day:02}.{hour}0000"
                    self.assertIsNone(self.game_saves(module, paths, self.save_file(f"z{day}o{hour}")))
        left = [self.world(p) for p in module.good_copies(paths)]
        # ultima din 7 zile (z4 e a șaptea) și ultima din fiecare dintre ultimele 12 ore jucate (z5..z10)
        self.assertEqual([f"z{day}o{hour}" for day in range(10, 4, -1) for hour in (20, 10)] + ["z4o20"], left)

    def test_one_copy_of_each_of_the_last_hours_stays(self):
        module, paths = self.launcher()
        with mock.patch.object(module.time, "strftime") as clock:
            for hour in range(14):
                for minute in (10, 50):
                    clock.return_value = f"20260101.{hour:02}{minute}00"
                    self.assertIsNone(self.game_saves(module, paths, self.save_file(f"o{hour}m{minute}")))
        left = [self.world(p) for p in module.good_copies(paths)]
        self.assertEqual(["o13m50", "o13m10", "o12m50", "o12m10", "o11m50"] + [f"o{hour}m50" for hour in range(10, 1, -1)], left)

    def test_start_keeps_the_last_logs_and_never_touches_the_world(self):
        game = self.work / "game"
        self.host()  # întâi lumea pregătită, apoi fișierele
        self.assertEqual(self.coop("stop").returncode, 0)
        old = [game / name.format(n) for name in ("Logs/coop_campaign_server.{}.log", "WSE/CoopCampaign/coop_metrics_campaign_{}_0.log") for n in range(25)]
        world = [self.saves() / "sg00.sav.old", self.saves() / "sg01.sav", self.work / "backups/sg00-000001-20260101.000000-0123456789abcdef.sav",
                 self.work / "backups/pusa-deoparte-1.sav", self.work / "worlds/alta/Savegames/sg00.sav", game / "WSE/CoopCampaign/coop_battle_ipc.db",
                 game / "WSE/CoopCampaign/coop_battle_ipc.db-wal", game / "WSE/CoopCampaign/coop pb 1.ini"]
        world += [game / f"WSE/CoopCampaign/coop_battle_{n}.dict" for n in range(25)]
        for number, path in enumerate(old + world):
            write(path, "x")
            os.utime(path, (1000 + number % 25, 1000 + number % 25))
        self.host()
        self.assertEqual([p for p in world if not p.exists() or p.read_bytes() != b"x"], [])
        self.assertEqual([p for p in old if p.exists()], old[6:25] + old[30:])  # al douăzecilea e jurnalul sesiunii de dinainte

    def test_restart_limit(self):
        host = self.host()
        self.autosave()
        write(self.root / "mode", "die")
        os.kill(self.state()["campaign"], signal.SIGKILL)
        self.assertEqual(host.wait(60), 1)
        self.assertEqual(sum(e.startswith("start campaign_coop.exe") for e in self.events()), 1 + 3)
        self.assertIn("a căzut iar după 3 reporniri", self.output())
        self.assertEqual(self.ours(), 0)
        self.assertTrue(self.copies())

    def battle_starts(self, slot):
        return sum(e.startswith("start battle_coop.exe") and f"battle_config_{slot}.ini" in e for e in self.events())

    def test_frozen_battle_server_is_restarted(self):
        self.constant("FROZEN_AFTER", 1)
        self.constant("LOAD_LIMIT", 8)
        self.host()
        time.sleep(2)
        (self.root / "freeze2").write_text("load")
        (self.root / "freeze1").write_text("hard")
        self.wait(lambda: self.battle_starts(1) == 2)
        (self.root / "freeze1").unlink()
        self.assertEqual([self.battle_starts(s) for s in (0, 2, 3)], [1, 1, 1], "cel care încarcă o scenă e lăsat în pace")
        self.wait(lambda: self.battle_starts(2) == 2, 30)  # dar nu la nesfârșit

    def test_battle_server_restart_limit(self):
        host = self.host()
        write(self.root / "mode", "battle-die")
        for folder in Path("/proc").glob("[0-9]*"):
            with contextlib.suppress(OSError):
                line = (folder / "cmdline").read_bytes()
                if b"battle_config_0.ini" in line and str(self.root).encode() in line:
                    os.kill(int(folder.name), signal.SIGKILL)
        self.wait(lambda: "nu îl mai pornesc" in self.output(), 30)
        time.sleep(1)
        self.assertEqual(self.battle_starts(0), 1 + 3)
        self.assertEqual(self.output().count("nu îl mai pornesc"), 1)
        self.assertIsNone(host.poll(), "lumea merge mai departe")

    def test_stop_during_restart(self):
        host = self.host()
        self.autosave()
        write(self.root / "mode", "hang")
        os.kill(self.state()["campaign"], signal.SIGKILL)
        self.wait(lambda: "hanging" in self.events())
        result = self.coop("stop")
        self.assertEqual((result.returncode, host.wait(10), self.ours()), (0, 0, 0), self.output())
        self.assertNotIn("Eroare", self.output())

    def test_suspicious_save_does_not_stop_the_world(self):
        self.host()
        world = self.autosave()
        write(self.root / "mode", "small")
        result = self.coop("stop")
        self.assertEqual((result.returncode, self.copies()[-1]), (1, world))
        self.assertIn("sub jumătate", result.stderr)

    def test_force_stop_with_blocked_server(self):
        self.constant("SAVE_EVERY", 1)
        write(self.root / "mode", "mute")
        host = self.host()
        self.wait(lambda: "muted" in self.events())  # lansatorul ține lacătul și așteaptă confirmarea
        start = time.monotonic()
        self.assertEqual(self.coop("stop", "--force").returncode, 0)
        self.assertLess(time.monotonic() - start, 10)
        self.assertEqual((host.wait(10), self.ours()), (0, 0))

    def test_busy_port(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as other:
            other.bind(("127.0.0.1", self.port + 3))
            self.assertIn("deja folosite", self.coop("host").stderr)

    def test_a_closed_game_is_seen(self):
        host = self.host()
        self.wait(lambda: self.state().get("seen"))
        starter = self.state()["client"]
        self.assertNotIn(starter, self.games())
        self.kill_game()
        self.wait(lambda: not self.marked("pfx-client"))  # start.exe / steam.exe rămase sunt închise
        self.wait(lambda: not self.state()["seen"])
        self.assertIsNone(host.poll())
        self.assertNotIn("a căzut", self.output())
        self.assertTrue(self.marked("pfx"), "serverele nu sunt atinse")
        (self.work / "open-game").touch()
        self.wait(self.games)
        self.assertEqual(self.coop("stop").returncode, 0)
        self.assertEqual((host.wait(10), self.ours()), (0, 0))

    def test_the_guest_can_join_again_after_closing_the_game(self):
        self.assertEqual(self.coop("join", "10.0.0.1").returncode, 0)
        self.assertTrue(self.state()["seen"])
        self.assertIn("rulează deja", self.coop("join", "10.0.0.1").stderr)
        self.kill_game()
        result = self.coop("join", "10.0.0.1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(1, len(self.games()))
        self.assertEqual(self.coop("stop").returncode, 0)

    def test_only_the_game_itself_counts_as_the_game(self):
        module, paths = self.launcher()
        exe = str(paths.game / "client_coop.exe")
        def process(*line, token="a"):
            child = subprocess.Popen(list(line), executable="/bin/sleep", env={**self.env, "COOP_SESSION": token})
            self.children.append(child)
            self.addCleanup(child.kill)
            return child.pid
        games = [process("Z:" + exe.replace("/", "\\"), "60"), process(exe, "60")]
        starter = process("start.exe", "60", "0")
        process("Z:" + exe.replace("/", "\\"), "60", token="alta")
        self.wait(lambda: sorted(module.game_pids(paths, "a")) == sorted(games), 5)
        state = {"token": "b", "client": process("start.exe", "60", token="b"), "seen": False, "until": time.time() + 60}
        self.wait(lambda: module.game_open(paths, state), 5)  # încă nu a apărut: nu înseamnă că s-a închis
        self.assertFalse(module.game_open(paths, {**state, "until": time.time() - 1}))
        self.assertFalse(module.game_open(paths, {**state, "seen": True}))
        self.assertFalse(module.game_open(paths, {**state, "client": starter}), "pornitorul a murit fără joc")

    def test_progress_bar(self):
        module, _ = self.launcher()
        for tty, wanted in ((False, "Compilez  [█████░░░░░]  15/30  pași\n"), (True, "\rCompilez  [█████░░░░░]  15/30  pași\x1b[K")):
            out = io.StringIO()
            out.isatty = lambda: tty
            with contextlib.redirect_stdout(out):
                module.progress("Compilez", 15, 30, "pași")
            self.assertEqual(wanted, out.getvalue())

    def test_long_steps_show_bars_in_the_log(self):
        self.host()
        for line in ("Copiez jocul  [██████████]", "Compilez modulul  [██████████]  1/1  scripturi", "Copiez modulul  [██████████]  8/8  foldere",
                     "Pregătesc Proton  [██████████]  2/2  prefixe", "Pornesc serverele  [██████████]  5/5  servere"):
            self.assertIn(line, self.output())
        self.assertNotIn("\r", self.output())
        self.assertEqual(self.coop("stop").returncode, 0)

    def test_real_tick_helper_source(self):
        """Ritmul adevărat stă în tick.exe; aici se verifică doar sursa lui, fără Wine."""
        source = (REPO / "launcher/tick.cs").read_text()
        self.assertIn('Cmd("wtick")', source)
        self.assertIn("Thread.Sleep(50)", source)


if __name__ == "__main__":
    unittest.main()
