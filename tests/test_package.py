#!/usr/bin/env python3
"""Tests of tools/package.py and launcher/instaleaza, without the game, Wine or the network: everything happens in temporary folders.
The archives of WSE2 and DirectX are small false ones; `cabextract` is a false program that unpacks them."""
import configparser, functools, gzip, hashlib, importlib.machinery, importlib.util, io, os, re, shutil, subprocess, sys, tarfile, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
# The false archives hold plain text; a cab is only a name in it.
FAKE_CABEXTRACT = """#!/bin/bash
[ "$1 $2 $4" = "-q -d -F" ] && grep -q "holds $5" "$6" && echo "holds ${5/#Jun2010_/}" | sed 's/_x64.cab/.dll/' >"$3/$5"
"""


def load(path, name):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(module)
    return module


package = load(REPO / "tools/package.py", "package")


@functools.cache
def built():
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run([sys.executable, REPO / "tools/package.py", "build", folder], check=True, capture_output=True)
        [path] = Path(folder).iterdir()
        return path.read_bytes()


def repack(data, change):
    """The package with one change; change(files) works on {name: TarInfo and bytes}."""
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for member in archive:
            files[member.name.split("/", 1)[1]] = (member, archive.extractfile(member).read())
    change(files)
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w") as archive:
        for name, (member, content) in files.items():
            member.name, member.size = f"{package.TOP}/{name}", len(content)
            archive.addfile(member, io.BytesIO(content))
    return gzip.compress(raw.getvalue(), 1)


class Temporary(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)


class PackageTest(Temporary):
    @classmethod
    def setUpClass(cls):
        cls.data = built()

    def refused(self, change):
        old, os.environ["COOP_GAME_DIR"] = os.environ.get("COOP_GAME_DIR"), str(self.root / "game")
        (self.root / "game").mkdir(exist_ok=True)
        (self.root / "game/secret.txt").write_text("a file of the game")
        try:
            return package.problems(repack(self.data, change))
        finally:
            os.environ.pop("COOP_GAME_DIR")
            if old:
                os.environ["COOP_GAME_DIR"] = old

    def test_clean_package_passes_and_says_whose_it_is(self):
        self.assertEqual(package.problems(self.data), [])  # also compared with the real game, where it is installed
        self.assertEqual(self.refused(lambda files: None), [])
        with tarfile.open(fileobj=io.BytesIO(self.data)) as archive:
            notice = archive.extractfile("warband-coop/CITESTE.md").read().decode()
            names = archive.getnames()
        for words in ("OmerF-CS", "https://github.com/OmerF-CS/Warband-Together", "CC BY-NC-SA 4.0", "versiune modificată", "fără scop comercial"):
            self.assertIn(words, notice)
        self.assertFalse([n for n in names if n.lower().endswith((".dll", ".cab", ".sav", ".zip", ".dat", ".reg", ".jpg"))])

    def test_same_commit_gives_the_same_file(self):
        subprocess.run([sys.executable, REPO / "tools/package.py", "build", self.root], check=True, capture_output=True)
        self.assertEqual([p.read_bytes() for p in self.root.iterdir()], [self.data])

    def test_refuses_what_must_not_be_shared(self):
        def add(name, content):
            return lambda files: files.update({name: (tarfile.TarInfo(), content)})

        key = b"-".join([b"A1B2", b"C3D4", b"E5F6", b"G7H8"])
        # assembled here, so that this file itself stays clean
        cases = {"the game's own file": add("mod/module_files/renamed.txt", b"a file of the game"),
                 "kind of file": add("d3dx9_43.dll", b"MZ\0\0"),
                 "another binary": add("mod/module_files/hidden.txt", b"MZ\x90\0"),
                 "cab": add("directx/a.cab", b"MSCF"),
                 "save": add("sg00.sav", b"WRDR"),
                 "serial key": add("docs/a.md", b"cheia: " + key),
                 "a key": add("docs/a.md", b"-----BEGIN OPENSSH " + b"PRIVATE KEY-----"),
                 "personal path": add("docs/a.md", b"see /ho" + b"me/ana/x"),
                 "personal data": add("docs/a.md", b"made by " + str(Path.home()).encode()),
                 "e-mail": add("docs/a.md", b"ana" + b"@example.com"),
                 "missing": lambda files: files.pop("mod/LICENSE")}
        expected = {"cab": "kind of file", "save": "kind of file", "another binary": "binary file"}
        for what, change in cases.items():
            with self.subTest(what):
                found = self.refused(change)
                self.assertTrue(any(expected.get(what, what) in line for line in found), found)

    def test_refuses_a_module_that_cannot_find_the_host(self):
        def edit(name, old, new):
            def change(files):
                member, content = files["mod/module_system/" + name]
                self.assertIn(old, content)
                files["mod/module_system/" + name] = (member, content.replace(old, new))
            return change

        for change in (edit("module_coop_identity.py", b"(str_store_module_setting,", b"#(str_store_module_setting,"),
                       edit("module_coop_identity.py", b"@server_address", b"@other"),
                       edit("module_coop_scripts.py", b"@{s62}:", b"@127.0.0.1:")):
            self.assertIn("server_address", str(self.refused(change)))

    def test_refuses_owner_and_strange_paths(self):
        def owner(files):
            files["LICENTA"][0].uname = "ana"

        self.assertIn("owner", str(self.refused(owner)))

        def link(files):
            info = tarfile.TarInfo()
            info.type, info.linkname = tarfile.SYMTYPE, "/etc/passwd"
            files["link.txt"] = (info, b"")

        self.assertIn("not a plain file", str(self.refused(link)))
        self.assertIn("not a plain file", str(self.refused(lambda files: files.update({"../out.txt": (tarfile.TarInfo(), b"x")}))))


class InstallBase(Temporary):
    def setUp(self):
        super().setUp()
        with tarfile.open(fileobj=io.BytesIO(built())) as archive:
            archive.extractall(self.root, filter="data")
        self.source, self.home, self.target = self.root / "warband-coop", self.root / "home", self.root / "home/Jocuri noi/coop"
        self.wse2, self.directx = self.root / "w.zip", self.root / "d.exe"
        self.wse2.write_text("false WSE2")
        self.directx.write_text("holds Jun2010_d3dx9_43_x64.cab\nholds Jun2010_D3DCompiler_43_x64.cab\n")
        # the script checks fixed sums; only they are replaced by those of the false archives
        script = self.source / "instaleaza"
        text = script.read_text()
        for name, (_, wanted, _) in load(script, "instaleaza").DOWNLOADS.items():
            false = self.wse2 if name == "WSE2.zip" else self.directx
            text = text.replace(wanted, hashlib.sha256(false.read_bytes()).hexdigest())
        script.write_text(text)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        (self.bin / "cabextract").write_text(FAKE_CABEXTRACT)
        (self.bin / "cabextract").chmod(0o755)
        for name in ("bash", "grep", "sed", "env"):
            (self.bin / name).symlink_to(shutil.which(name))
        (self.bin / "python3").symlink_to(sys.executable)

    def install(self, *extra, target=None, path=None):
        run = subprocess.run([sys.executable, self.source / "instaleaza", target or self.target, "--wse2", self.wse2, "--directx", self.directx, *extra],
                             env={"HOME": str(self.home), "PATH": str(path or self.bin)}, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        self.assertNotIn("Traceback", run.stderr)
        return run


class InstallTest(InstallBase):
    def test_installs_into_an_empty_folder(self):
        run = self.install()
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(sorted(p.name for p in (self.target / "directx").iterdir()), ["D3DCompiler_43.dll", "d3dx9_43.dll"])
        self.assertEqual((self.target / "directx/d3dx9_43.dll").read_text(), "holds d3dx9_43.dll\n")
        for words in ("Warband: instalează-l", "Proton Experimental", "gamescope", "coop join"):
            self.assertIn(words, run.stdout)
        config = configparser.ConfigParser()
        config.read(self.home / ".config/warband-coop.ini")
        self.assertEqual(dict(config["paths"]), {"work": str(self.target), "wse2": str(self.target / "descarcari/WSE2.zip")})
        source = {p.relative_to(self.source) for p in self.source.rglob("*")}
        self.assertEqual({p.relative_to(self.target / "program") for p in (self.target / "program").rglob("*")}, source)
        launched = subprocess.run([self.target / "coop", "stop"], env={"HOME": str(self.home), "PATH": str(self.bin)}, capture_output=True, text=True)
        self.assertEqual((launched.returncode, launched.stdout), (0, "Nu rulează nimic pornit de lansator.\n"), launched.stderr)

    def test_one_command_from_anywhere(self):
        command = self.home / ".local/bin/warband-coop"
        self.assertIn(str(command), self.install().stdout)  # the folder is not in PATH: the whole path is shown
        self.install()  # an update keeps it
        launched = subprocess.run([command, "stop"], env={"HOME": str(self.home), "PATH": str(self.bin)}, capture_output=True, text=True)
        self.assertEqual((launched.returncode, launched.stdout), (0, "Nu rulează nimic pornit de lansator.\n"), launched.stderr)
        command.unlink()
        command.write_text("somebody else's")
        self.assertIn("nu e al nostru", self.install().stdout)
        self.assertEqual("somebody else's", command.read_text())

    def test_update_changes_the_program_and_keeps_the_rest(self):
        self.install()
        for name in ("backups/sg00-000001.sav", "pfx/user.reg", "game/mb_warband.exe"):
            (self.target / name).parent.mkdir(exist_ok=True)
            (self.target / name).write_text("mine")
        (self.target / "program/old.py").write_text("old")
        settings = self.home / ".config/warband-coop.ini"
        settings.write_text(settings.read_text() + "proton = /my/proton\n")
        run = self.install()
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertFalse((self.target / "program/old.py").exists())
        for name in ("backups/sg00-000001.sav", "pfx/user.reg", "game/mb_warband.exe"):
            self.assertEqual((self.target / name).read_text(), "mine")
        self.assertIn("proton = /my/proton", settings.read_text())
        (self.target / "state.json").write_text("{}")
        self.assertIn("coop stop", self.install().stderr)

    def test_refuses_wrong_places_and_leaves_them_alone(self):
        full = self.root / "full"
        full.mkdir()
        (full / "mine").write_text("mine")
        (self.root / "file").write_text("x")
        for target in (full, self.root / "file", self.home / "steamapps/common/x", self.source, self.source / "in", self.root):
            with self.subTest(target.name):
                before = sorted(self.root.rglob("*"))
                self.assertEqual(self.install(target=target).returncode, 1)
                self.assertEqual(sorted(self.root.rglob("*")), before)

    def test_refuses_a_changed_download(self):
        for path, name in ((self.wse2, "WSE2.zip"), (self.directx, "directx_Jun2010_redist.exe")):
            with self.subTest(name):
                good = path.read_bytes()
                path.write_bytes(good + b"!")
                run = self.install()
                self.assertEqual(run.returncode, 1)
                self.assertIn("SHA-256", run.stderr)
                self.assertFalse((self.target / "descarcari" / name).exists())
                self.assertFalse((self.target / "program").exists())
                path.write_bytes(good)
        self.assertEqual(self.install().returncode, 0)  # the same folder can be used again after a failure

    def test_says_what_is_missing(self):
        (self.bin / "cabextract").unlink()
        run = self.install()
        self.assertEqual(run.returncode, 1)
        self.assertIn("cabextract", run.stderr)
        self.assertFalse(self.target.exists())


class LauncherWithPackageTest(InstallBase):
    """The installed program prepares a false game: the module of the package compiles, so no file is missing from it."""

    def test_installed_program_prepares_the_game(self):
        self.assertEqual(self.install().returncode, 0)
        coop = load(self.target / "program/launcher/coop", "coop")
        steam = self.home / ".local/share/Steam/steamapps/common"
        proton = steam / "Proton - Experimental/files/lib/wine/dxvk/x86_64-windows/d3d9.dll"
        for path in (steam / "Proton - Experimental/files/bin/wine", proton, self.target / "game/Modules/Native/map.txt"):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(path.name)
        proton.chmod(0o444)
        (self.target / "game/d3dx9_43.dll").write_text("the 32-bit one")
        os.environ["HOME"], old = str(self.home), os.environ["HOME"]
        self.addCleanup(os.environ.update, HOME=old)
        paths = coop.Paths()
        self.assertEqual(paths.work, self.target)
        self.assertEqual(paths.wse2_zip(), self.target / "descarcari/WSE2.zip")
        for _ in range(2):  # the second time finds everything in place
            coop.prepare_directx(paths)
        self.assertEqual([(self.target / "game" / n).read_text() for n in ("d3d9.dll", "d3dx9_43.dll", "D3DCompiler_43.dll")],
                         ["d3d9.dll", "holds d3dx9_43.dll\n", "holds D3DCompiler_43.dll\n"])
        # The slowest step goes through the launcher; the others need nothing from it, so they run beside it, each on its own copy.
        batch = self.target / "program/mod/module_system/build_module.bat"
        steps, slowest = re.search(r'set "STEPS=(.*?)"', batch.read_text())[1].split(), "process_scripts.py"
        steps.remove(slowest)
        batch.write_text(f'set "STEPS={slowest}"')

        def compiled(step):
            build, out = self.root / "steps" / step, self.root / "steps" / (step + ".out")
            shutil.copytree(batch.parent, build)
            out.mkdir()
            (build / "module_info.py").write_text(f'export_dir = "{out}/"\n')
            run = subprocess.run([sys.executable, self.target / "program/launcher/py2run.py", build, step], capture_output=True, text=True, errors="replace")
            return "" if run.returncode == 0 else f"{step}: {run.stderr[-500:]}"

        with ThreadPoolExecutor(3) as pool:
            others = pool.map(compiled, steps)
            coop.prepare_module(paths)
            self.assertEqual([problem for problem in others if problem], [])
        self.assertGreater(len(steps), 20)
        module = self.target / "game/Modules/CoopCampaign"
        for name in ("scripts.txt", "module.ini", "lua/main.lua", "server/campaign.txt", "client/rgl_config.ini", "map.txt"):
            self.assertTrue((module / name).stat().st_size, name)
        strings = (module / "quick_strings.txt").read_text(encoding="latin-1")
        self.assertIn("server_address", strings)
        self.assertNotRegex(strings, r"127\.0\.0\.1:")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        unittest.main()
    # the classes are independent and one compiles the whole module, so they run at the same time
    parts = [subprocess.Popen([sys.executable, __file__, name]) for name in ("PackageTest", "InstallTest", "LauncherWithPackageTest")]
    sys.exit(any([part.wait() for part in parts]))
