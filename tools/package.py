#!/usr/bin/env python3
"""Builds the package for the friend from the last commit, on this computer only, and checks it. It is never published or sent.
usage: package.py build [FOLDER]   (default: build/, which git ignores)
       package.py check FILE.tar.gz
The check refuses game files, DirectX or other programs, keys, saves and personal data. A failed build leaves no package behind."""
import functools, getpass, gzip, hashlib, io, os, re, socket, subprocess, sys, tarfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TOP = "warband-coop"
# Only these paths of the repository go in; anything new must be added here by hand.
PATHS = ("launcher", "mod/module_system", "mod/module_files", "mod/golauncher/files.go", "mod/LICENSE", "mod/THIRD_PARTY_LICENSES.md", "docs/ghid.md")
TEXT = {".py", ".go", ".md", ".bat", ".ini", ".txt", ".csv", ".lua", ".sql", ".cs", ".c"}
BINARY = {"mod/module_files/Resource/coop_social.brf", "mod/module_files/Sounds/coop_clap.ogg", "launcher/tick.exe"}  # the author's two, and ours
PLAIN = {"instaleaza", "LICENTA", "VERSIUNE", "launcher/coop", "mod/LICENSE"}  # text files without an extension
NOTICE = """# Campanie coop pentru Mount & Blade: Warband

Versiunea {version}. Începe cu `docs/ghid.md`.

## Autor și licență

Baza este **Warband Together (Co-op Campaign Mod)** de **OmerF-CS**, https://github.com/OmerF-CS/Warband-Together, commitul e5e7500,
sub licența **CC BY-NC-SA 4.0**: https://creativecommons.org/licenses/by-nc-sa/4.0/

**Este o versiune modificată.** Sunt incluse doar părțile necesare: `mod/module_system`, `mod/module_files` și `mod/golauncher/files.go`.
{changes}
Adăugate de noi: `launcher/`, `instaleaza` și `docs/ghid.md`. Autorul original nu a verificat și nu susține această versiune.

Tot pachetul, inclusiv ce am adăugat, se dă mai departe sub aceeași licență: cu numele autorului, cu schimbările arătate și **fără scop comercial**.
Textul licenței e în `LICENTA`; părțile altora (TaleWorlds, WSE2) sunt în `mod/THIRD_PARTY_LICENSES.md`.

## Ce nu este în pachet

- Jocul: fiecare are copia și cheia lui, din Steam.
- WSE2 (de K700 și alții): nu are o licență care să permită redistribuirea, deci `instaleaza` îl ia de la publicarea oficială.
- Bibliotecile DirectX: `instaleaza` le ia din arhiva Microsoft, după termenii Microsoft.
"""


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], check=True, capture_output=True).stdout


def contents():
    """Files of the last commit: {path: (bytes, executable)}. Files that are not committed can never get in."""
    files = {}
    with tarfile.open(fileobj=io.BytesIO(git("archive", "HEAD", *PATHS))) as archive:
        for member in archive:
            if member.isfile():
                files[member.name] = (archive.extractfile(member).read(), bool(member.mode & 0o100))
            elif not member.isdir():
                raise SystemExit(f"not a plain file: {member.name}")
    base = git("rev-list", "--max-parents=0", "HEAD").decode().split()[0]
    first = git("log", "--diff-filter=A", "--format=%H", "--", "mod/LICENSE").decode().split()
    changed = git("diff", "--name-only", first[-1] if first else base, "HEAD", "--", *(p for p in PATHS if p.startswith("mod"))).decode().split()
    changes = "Fișiere schimbate față de original:\n" + "\n".join(f"- `{p}`" for p in changed) + "\n" if changed else "Fișierele din `mod/` sunt încă neschimbate.\n"
    version = git("log", "-1", "--format=%cd-%h", "--date=format:%Y.%m.%d", "--abbrev=8").decode().strip()
    files["instaleaza"] = (files.pop("launcher/instaleaza")[0], True)
    files["LICENTA"] = (files["mod/LICENSE"][0], False)
    files["VERSIUNE"] = (version.encode() + b"\n", False)
    files["CITESTE.md"] = (NOTICE.format(version=version, changes=changes).encode(), False)
    return version, files


def build(folder):
    version, files = contents()
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as archive:
        for name in sorted(files):  # no owner, no dates: the same commit gives the same file
            data, executable = files[name]
            info = tarfile.TarInfo(f"{TOP}/{name}")
            info.size, info.mode = len(data), 0o755 if executable else 0o644
            archive.addfile(info, io.BytesIO(data))
    package = gzip.compress(raw.getvalue(), mtime=0)
    if found := problems(package):
        raise SystemExit("PACKAGE REFUSED\n" + "\n".join(found))
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"warband-coop-{version}.tar.gz"
    path.write_bytes(package)
    print(f"{path}\n{len(files)} files, {len(package) / 1e6:.1f} MB, SHA-256 {hashlib.sha256(package).hexdigest()}")


def private_words():
    """What identifies whoever builds the package; it must not appear in it."""
    words = {str(Path.home()), getpass.getuser(), socket.gethostname()}
    for key in ("user.name", "user.email"):
        words.add(subprocess.run(["git", "-C", str(REPO), "config", key], capture_output=True, text=True).stdout.strip())
    return {w for w in words if len(w) > 3}


def game_folder():
    default = Path.home() / ".local/share/Steam/steamapps/common/MountBlade Warband"
    return Path(os.environ.get("COOP_GAME_DIR", default))


def patterns():
    words = [(re.compile(rb"(?<![A-Za-z0-9])" + re.escape(w.encode()) + rb"(?![A-Za-z0-9])", re.I), "personal data") for w in private_words()]
    return (*words, (re.compile(rb"/home/[a-z]|[A-Z]:[\\/]+Users[\\/]+\w", re.I), "a personal path"),
            (re.compile(rb"(?<![A-Z0-9-])[A-Z0-9]{4}(-[A-Z0-9]{4}){3}(?![A-Z0-9-])"), "something like a serial key"),
            (re.compile(rb"BEGIN [A-Z ]*PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{30}|serial_key\"?="), "a key"),
            (re.compile(rb"[\w.+-]+@[\w-]+\.(?!png|dds)[a-z]{2,}", re.I), "an e-mail address"))


@functools.lru_cache(None)
def scan(data, forbidden):
    return [f"{what} at byte {match.start()}" for pattern, what in forbidden if (match := pattern.search(data))]


def problems(package):
    """Everything that must not be in a package, as a list of sentences. Empty means clean."""
    found, sums, forbidden, module = [], {}, patterns(), b""
    with tarfile.open(fileobj=io.BytesIO(package), mode="r:gz") as archive:
        for member in archive:
            path = Path(member.name)
            if member.isdir():
                continue
            if not member.isfile() or path.is_absolute() or ".." in path.parts or path.parts[0] != TOP:
                found.append(f"{member.name}: not a plain file inside {TOP}/")
                continue
            if member.uname or member.gname or member.uid or member.gid:
                found.append(f"{member.name}: carries the name or number of the owner")
            name, data = str(path.relative_to(TOP)), archive.extractfile(member).read()
            sums.setdefault(len(data), []).append((hashlib.sha256(data).digest(), name))
            if name not in BINARY:
                if path.suffix.lower() not in TEXT and name not in PLAIN:
                    found.append(f"{name}: this kind of file does not belong in the package")
                elif b"\0" in data or data[:2] == b"MZ" or data[:4] == b"MSCF":
                    found.append(f"{name}: a program or another binary file with a text name")
            if name.startswith("mod/module_system/") and path.suffix == ".py":
                module += data
            found += [f"{name}: contains {what}" for what in scan(data, forbidden)]
    names = {name for group in sums.values() for _, name in group}
    for needed in ("mod/LICENSE", "LICENTA", "CITESTE.md", "mod/THIRD_PARTY_LICENSES.md", "docs/ghid.md", "instaleaza", "launcher/coop"):
        if needed not in names:
            found.append(f"{needed}: missing")
    # without this the friend reaches the map, but the battle sends him to his own computer
    if not re.search(rb"(?m)^[^#\n]*str_store_module_setting[^\n]*@server_address", module) or re.search(rb"(?m)^[^#\n]*@127\.0\.0\.1:", module):
        found.append("mod/module_system: the module does not read server_address, or it uses a fixed address")
    # the same bytes as a file of the installed game, under any name
    game = game_folder()
    if not game.is_dir():
        print(f"note: {game} not found, so the package was not compared with the files of the game", file=sys.stderr)
    for path in (p for p in game.rglob("*") if p.is_file()):
        if (size := path.stat().st_size) and size in sums:
            digest = hashlib.sha256(path.read_bytes()).digest()
            found += [f"{name}: is the game's own file {path.name}" for other, name in sums[size] if other == digest]
    return found


def main():
    if len(sys.argv) in (2, 3) and sys.argv[1] == "build":
        return build(Path(sys.argv[2]) if len(sys.argv) == 3 else REPO / "build")
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        if found := problems(Path(sys.argv[2]).read_bytes()):
            raise SystemExit("\n".join(found))
        return print("package ok")
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
