"""Meniul lansatorului: `coop` fără argumente. Explicații: docs/l15-meniu.md
Nu ține nimic pornit: lumea rulează în fundal ca un `coop host` obișnuit, deci meniul se poate închide oricând.
`coop` = modulul lansatorului (launcher/coop), `p` = căile lui."""
import configparser, contextlib, curses, json, os, re, shutil, struct, subprocess, sys, time, zipfile
from pathlib import Path

with contextlib.suppress(ImportError):
    import readline  # săgeți și istoric la întrebările scrise

NAME = re.compile(r"[^\W_][\w .'-]{0,39}")  # numele unei lumi e și numele folderului ei
FIRST_WORLD = "Lumea principală"
ONE = re.compile(r"PERSONAJ nr=(\d+) om=(\d+) ales=(\d) intrat=(\d) nivel=(-?\d+) faima=(-?\d+) bani=(-?\d+) oameni=(-?\d+) nume=(.*)")
SIZES = ("1280x720", "1600x900", "1920x1080", "2560x1440")
DAMAGE = {25: "25%", 50: "50%", 100: "100%, ca în vanilla"}
FALLEN = {1: "continui ca unul dintre soldații tăi", 2: "privești lupta"}


class Back(Exception):
    """Omul a renunțat (rând gol sau Ctrl+C): înapoi la ecranul de dinainte."""


# ---------------------------------------------------------------- ecranul

def pick(title, status, items, start=0):
    """Un ecran cu o listă. status() și items() se citesc din nou în fiecare secundă; items() dă (cheie, text). Întoarce cheia sau None."""
    def loop(screen):
        try:
            curses.curs_set(0)
            curses.use_default_colors()
            curses.init_pair(1, curses.COLOR_YELLOW, -1)
        except curses.error:
            pass
        screen.timeout(1000)
        rows, chosen, top, key = items(), None, 0, None
        at = start
        while True:
            if key in (-1, None):  # a trecut o secundă
                if rows and at < len(rows):
                    chosen = rows[at][0]
                rows, lines = items(), status()
                at = next((i for i, row in enumerate(rows) if row[0] == chosen), min(at, max(0, len(rows) - 1)))
            screen.erase()
            height, width = screen.getmaxyx()

            def put(y, text, style=0):
                if 0 <= y < height:
                    try:
                        screen.addnstr(y, 0, text.ljust(width - 1) if style & curses.A_REVERSE else text, max(0, width - 1), style)
                    except curses.error:
                        pass

            head = [title, ""] + [f"  {line}" for line in lines] + ([""] if lines else [])
            head = head[:max(1, height - 5)]
            for y, line in enumerate(head):
                put(y, line, curses.A_BOLD | (curses.color_pair(1) if curses.has_colors() else 0) if not y else 0)
            room = max(1, height - len(head) - 2)
            top = max(min(top, at), at - room + 1)
            for y, (_, text) in enumerate(rows[top:top + room]):
                number = top + y + 1
                put(len(head) + y, f" {number if number < 10 else ' '}  {text}", curses.A_REVERSE if top + y == at else 0)
            put(height - 1, "↑↓ alege · Enter sau cifra · q înapoi", curses.A_DIM)
            screen.refresh()
            key = screen.getch()
            if key in (ord("q"), 27, curses.KEY_LEFT, curses.KEY_BACKSPACE):
                return None
            if not rows:
                continue
            if key in (curses.KEY_DOWN, ord("j")):
                at = (at + 1) % len(rows)
            elif key in (curses.KEY_UP, ord("k")):
                at = (at - 1) % len(rows)
            elif key in (10, 13, curses.KEY_ENTER, curses.KEY_RIGHT):
                return rows[at][0]
            elif ord("1") <= key <= ord("9") and key - ord("1") < len(rows):
                return rows[key - ord("1")][0]

    os.environ.setdefault("ESCDELAY", "25")
    try:
        return curses.wrapper(loop)
    except KeyboardInterrupt:
        return None


def simple(title, items, lines=(), start=0):
    return pick(title, lambda: list(lines), lambda: list(items), start)


def ask(question, default=""):
    try:
        text = input(f"{question}{f' [{default}]' if default else ''}: ").strip() or default
    except (KeyboardInterrupt, EOFError):
        print()
        raise Back from None
    if not text:
        raise Back
    return text


def sure(question):
    return simple(question, [("nu", "Nu"), ("da", "Da")]) == "da"


def pause():
    try:
        input("\nEnter pentru meniu...")
    except (KeyboardInterrupt, EOFError):
        print()


# ---------------------------------------------------------------- lumile

def world_name(p):
    return p.world.name if p.saves.is_symlink() else FIRST_WORLD


def world_folders(p):
    found = sorted((f for f in p.worlds.glob("*") if f.is_dir() and not f.name.startswith(".")), key=lambda f: f.name.lower()) if p.worlds.exists() else []
    return found if p.saves.is_symlink() else [p.work, *found]


def point_to(p, folder):
    """Alege lumea: o singură înlocuire de legătură, deci o cădere aici lasă fie lumea veche, fie pe cea nouă."""
    link = p.saves.with_name("Savegames.nou")
    link.unlink(missing_ok=True)
    link.symlink_to(folder / "Savegames", target_is_directory=True)
    link.replace(p.saves)


def make_folders(p):
    """Prima dată când e nevoie de mai multe lumi: cea de până acum e copiată în worlds/ și abia apoi folosită de acolo.
    Fișierele de la început rămân pe disc, sub alt nume."""
    if p.saves.is_symlink():
        return
    target, partial, old = p.worlds / FIRST_WORLD, p.worlds / ".nou", p.saves.with_name(f"Savegames.vechi-{time.time_ns()}")
    if target.exists():
        raise coop.CoopError(f"Există deja {target}, dar nu e folosit. Mută-l de acolo și încearcă din nou.")
    shutil.rmtree(partial, ignore_errors=True)
    partial.mkdir(parents=True)
    p.saves.mkdir(parents=True, exist_ok=True)
    shutil.copytree(p.saves, partial / "Savegames")
    if p.backups.exists():
        shutil.copytree(p.backups, partial / "backups")
    if p.rules.exists():
        shutil.copy2(p.rules, partial / "rules.json")
    partial.rename(target)
    p.saves.rename(old)
    try:
        point_to(p, target)
    except OSError:
        old.rename(p.saves)
        raise


def new_name(p, question, default=""):
    while True:
        name = ask(question, default)
        if not NAME.fullmatch(name) or name.endswith((".", " ")):
            print("Folosește litere, cifre, spații, punct, cratimă sau apostrof; cel mult 40.")
        elif name.lower() in (f.name.lower() for f in (*p.worlds.glob("*"), Path(FIRST_WORLD))):
            print("Există deja o lume cu numele ăsta.")
        else:
            return name


def last_save(folder, p):
    save = (p.saves if folder == p.work else folder / "Savegames") / "sg00.sav"
    if not save.exists():
        return "nouă, încă nejucată"
    return time.strftime("salvată %d.%m.%Y %H:%M", time.localtime(save.stat().st_mtime))


def worlds(p):
    while True:
        rows = [(f, f"{'●' if f == p.world else '○'} {world_name(p) if f == p.work else f.name}  ({last_save(f, p)})") for f in world_folders(p)]
        choice = simple("Lumi", [*rows, ("new", "+ Lume nouă"), ("import", "+ Lume dintr-un fișier .sav (de la prieten sau dintr-o copie)")],
                        ["Fiecare lume are salvările, copiile, personajele și regulile ei. ● e cea care pornește."])
        if choice is None:
            return
        idle(p)
        if choice == "new":
            name = new_name(p, "Numele lumii noi")
            with coop.locked(p):
                make_folders(p)
                (p.worlds / name / "Savegames").mkdir(parents=True)
                point_to(p, p.worlds / name)
        elif choice == "import":
            data = read_save(p, ask("Fișierul .sav"))
            name = new_name(p, "Numele lumii")
            with coop.locked(p):
                make_folders(p)
                (p.worlds / name / "Savegames").mkdir(parents=True)
                put_save(p.worlds / name, data)
                point_to(p, p.worlds / name)
        else:
            one_world(p, choice)


def one_world(p, folder):
    name, chosen = world_name(p) if folder == p.work else folder.name, folder == p.world
    action = simple(f"Lumea „{name}”", [*([] if chosen else [("use", "Alege lumea asta")]), ("rename", "Schimbă numele"), ("copy", "Fă o copie a ei"),
                                       *([] if chosen else [("drop", "Scoate-o din listă (rămâne pe disc)")])], [last_save(folder, p)])
    if not action:
        return
    with_name = {"rename": "Numele nou", "copy": "Numele copiei"}.get(action)
    wanted = with_name and new_name(p, with_name)
    with coop.locked(p):
        make_folders(p)
        folder = p.worlds / name
        if action == "use":
            point_to(p, folder)
        elif action == "rename":
            target = p.worlds / wanted
            folder.rename(target)
            if chosen:
                point_to(p, target)
        elif action == "copy":
            partial = p.worlds / ".nou"
            shutil.rmtree(partial, ignore_errors=True)
            shutil.copytree(folder, partial)
            partial.rename(p.worlds / wanted)
        elif action == "drop":
            away = p.work / "worlds-scoase"
            away.mkdir(exist_ok=True)
            folder.rename(away / f"{time.strftime('%Y%m%d-%H%M%S')} {name}")
            print(f"Lumea e în {away}. Se poate șterge de acolo cu mâna.")
            pause()


# ---------------------------------------------------------------- salvările

def read_save(p, text):
    path = Path(text.strip("'\"")).expanduser()
    if not path.is_file():
        raise coop.CoopError(f"Nu găsesc fișierul {path}.")
    if not (p.module / "module.ini").exists():
        raise coop.CoopError("Pornește întâi o dată lumea, ca să se pregătească jocul; apoi adu salvarea.")
    data = path.read_bytes()
    if problem := coop.save_problem(p, data):
        raise coop.CoopError(f"Salvarea {problem}.")
    return data


def put_save(folder, data):
    """Salvarea aleasă intră și între copii: lansatorul are încredere doar într-o salvare care e și acolo."""
    copies = folder / "backups"
    copies.mkdir(parents=True, exist_ok=True)
    digest = coop.sha256(data)[:16]
    if not any(copies.glob(f"sg00-*-{digest}.sav")):
        number = max((int(f.name.split("-")[1]) for f in copies.glob("sg00-[0-9]*-*.sav")), default=0) + 1
        coop.write_safely(copies / f"sg00-{number:06}-{time.strftime('%Y%m%d.%H%M%S')}-{digest}.sav", data)
    coop.write_safely(folder / "Savegames/sg00.sav", data)


def saves(p):
    while True:
        copies = coop.good_copies(p)
        rows = []
        for copy in copies:
            when = time.strptime(copy.name.split("-")[2], "%Y%m%d.%H%M%S")
            rows.append((copy, f"Întoarce-te la {time.strftime('%d.%m.%Y %H:%M:%S', when)}"))
        choice = simple(f"Salvările lumii „{world_name(p)}”", [("export", "Păstrează salvarea de acum într-un fișier separat"), *rows],
                        [f"Lumea e {last_save(p.world, p)}.", f"Mai jos sunt ultimele {coop.KEEP_SAVES} copii bune, făcute automat."])
        if choice is None:
            return
        if choice == "export":
            source = p.saves / "sg00.sav"
            with coop.locked(p):
                if not source.exists():
                    raise coop.CoopError("Lumea asta nu are încă nicio salvare.")
                data = source.read_bytes()
            if problem := coop.save_problem(p, data):
                raise coop.CoopError(f"Salvarea {problem}.")
            folder = p.work.with_name(p.work.name + "-salvari")
            folder.mkdir(exist_ok=True)
            target = folder / f"{world_name(p)} {time.strftime('%Y-%m-%d %H.%M.%S')}.sav"
            coop.write_safely(target, data)
            print(f"Păstrată: {target}\nPrietenul o poate aduce la el din Lumi, „Lume dintr-un fișier .sav”.")
            pause()
            continue
        idle(p)
        if sure("Te întorci la copia asta? Ce ai jucat după ea se pune deoparte, nu se șterge."):
            with coop.locked(p):
                current = p.saves / "sg00.sav"
                data = choice.read_bytes()
                if current.exists() and current.read_bytes() != data:
                    shutil.copy2(current, p.backups / f"pusa-deoparte-{time.time_ns()}.sav")
                coop.write_safely(current, data)
            print("Gata. Lumea pornește de acolo.")
            pause()


# ---------------------------------------------------------------- pornirea și oprirea

def running(p):
    """Starea sesiunii: None sau dicționarul din state.json, cu `open` = jocul de pe calculatorul ăsta e deschis."""
    state = coop.read_state(p)
    pids = coop.session_pids(state["token"]) if state else []
    if not pids:
        return None
    return {"hosting": False, **state, "open": not state.get("hosting") or state.get("client") in pids}


def idle(p):
    if running(p):
        raise coop.CoopError("Oprește întâi jocul: lumile și salvările se schimbă doar cât nu rulează nimic.")


def steam_ready():
    try:
        os.kill(int((Path.home() / ".steam/steam.pid").read_text()), 0)
        return True
    except (OSError, ValueError):
        return False


def need_steam():
    if steam_ready():
        return
    if not shutil.which("steam"):
        raise coop.CoopError("Steam nu este pornit. Pornește-l și încearcă din nou.")
    print("Steam nu e pornit; îl pornesc eu. Dacă îți cere parola, scrie-o în fereastra lui.")
    subprocess.Popen(["steam", "-silent"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    end = time.monotonic() + 90
    while not steam_ready():
        if time.monotonic() > end:
            raise coop.CoopError("Steam nu a pornit în 90 de secunde. Pornește-l tu și încearcă din nou.")
        time.sleep(1)
    time.sleep(5)  # pid-ul apare puțin înainte ca Steam să răspundă jocului


def in_background(p, *command):
    """Un `coop ...` care nu depinde de fereastra meniului; aici se văd doar mesajele lui, până la „Totul e pornit”."""
    p.logs.mkdir(parents=True, exist_ok=True)
    log = p.logs / "host.log"
    if log.exists() and log.stat().st_size > 1 << 20:
        log.replace(log.with_suffix(".vechi.log"))
    with open(log, "ab") as out:
        seen = out.tell()
        process = subprocess.Popen([sys.executable, "-u", coop.__file__, *command], stdin=subprocess.DEVNULL, stdout=out, stderr=out, start_new_session=True)
    try:
        while True:
            code = process.poll()
            with open(log, "rb") as file:
                file.seek(seen)
                new = file.read()
            new = new[:len(new) if code is not None else new.rfind(b"\n") + 1]
            seen += len(new)
            text = new.decode("utf-8", "replace")
            print(text.replace(" Lasă fereastra deschisă; Ctrl+C sau `coop stop` salvează și oprește.", ""), end="", flush=True)
            if code is not None:
                return code == 0
            if "Totul e pornit" in text:
                return True
            time.sleep(0.2)
    except KeyboardInterrupt:
        print("\nPornirea continuă în fundal. O poți opri din meniu.")
        return False


def play(p, game=True):
    need_steam()
    print(f"Pornesc lumea „{world_name(p)}”. Prima dată durează câteva minute.\n")
    good = in_background(p, "host", *([] if game else ["--no-game"]))
    if not good:
        pause()
    return good


def stop_all(p, force=False):
    if coop.stop(p, force):
        pause()


# ---------------------------------------------------------------- prietenii

def notes(p):
    try:
        found = json.loads((p.work / "menu.json").read_text(encoding="utf-8"))["friends"]
        return [f for f in found if isinstance(f["name"], str) and isinstance(f["address"], str)]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def keep_notes(p, friends):
    p.work.mkdir(parents=True, exist_ok=True)
    partial = p.work / "menu.json.nou"
    partial.write_text(json.dumps({"friends": friends}, ensure_ascii=False, indent=1), encoding="utf-8")
    partial.replace(p.work / "menu.json")


def answers(address):
    """Răspunde calculatorul prietenului? None când nu putem afla (lipsește ping)."""
    if not shutil.which("ping"):
        return None
    return subprocess.run(["ping", "-c", "2", "-W", "2", address], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def enter(p, friend):
    need_steam()
    print(f"Caut calculatorul lui {friend['name']} ({friend['address']})...")
    if answers(friend["address"]) is False and not sure(f"{friend['name']} nu răspunde. ZeroTier e pornit la amândoi? Încerc oricum?"):
        return
    others = [f for f in notes(p) if f["address"] != friend["address"]]
    keep_notes(p, [friend, *others])  # ultimul folosit e primul
    in_background(p, "join", friend["address"])
    time.sleep(1.5)
    if not running(p):
        pause()


def friends(p):
    while True:
        known = notes(p)
        choice = simple("Intră la un prieten", [*((i, f"{f['name']}  ({f['address']})") for i, f in enumerate(known)), ("new", "+ Prieten nou"),
                                                *([("drop", "- Șterge un prieten")] if known else [])],
                        ["Adresa e cea de ZeroTier a gazdei; meniul ei o arată sus."])
        if choice is None:
            return
        if choice == "new":
            address = coop.valid_address(ask("Adresa ZeroTier a gazdei"))
            friend = {"name": ask("Cum îi zici", address)[:40], "address": address}
            keep_notes(p, [friend, *(f for f in known if f["address"] != address)])
            if sure(f"Intri acum la {friend['name']}?"):
                return enter(p, friend)
        elif choice == "drop":
            gone = simple("Pe cine ștergi din listă?", [(i, f["name"]) for i, f in enumerate(known)])
            if gone is not None:
                keep_notes(p, [f for i, f in enumerate(known) if i != gone])
        else:
            return enter(p, known[choice])


# ---------------------------------------------------------------- personajele

def people(p):
    """Personajele din lumea pornită, după jucător. Jucătorul e doar un număr al jocului; îl numim după personajul ales."""
    rows = ONE.findall(coop.ask_server(p, "wchars", r"\[COOP\] PERSONAJE:").replace("_", " "))
    keys = ("nr", "owner", "chosen", "inside", "level", "renown", "gold", "men")
    return sorted(({**dict(zip(keys, map(int, row))), "name": row[8].strip()} for row in rows), key=lambda c: (c["owner"], -c["chosen"], c["nr"]))


def characters(p):
    state = running(p)
    if state and not state["hosting"]:
        raise coop.CoopError("Personajele le schimbă gazda, din meniul ei, cât tu nu ești în joc.")
    if not state:
        if not sure("Personajele se văd doar cu lumea pornită. O pornesc, fără joc?") or not play(p, game=False):
            return
    while True:
        everybody = people(p)
        owners = list(dict.fromkeys(c["owner"] for c in everybody))
        rows = [(c["nr"], f"{'●' if c['chosen'] else '○'} jucătorul {owners.index(c['owner']) + 1}: {c['name']}  nivel {c['level']}, faimă {c['renown']}, "
                          f"{c['gold']} dinari, {c['men']} oameni{'  (în joc)' if c['inside'] else ''}") for c in everybody]
        lines = ["● e personajul cu care intră jucătorul. ○ stă deoparte, cu tot ce are, ca un jucător plecat."]
        for owner in owners:
            if not any(c["chosen"] for c in everybody if c["owner"] == owner):
                lines.append(f"Jucătorul {owners.index(owner) + 1} își face un personaj nou la următoarea intrare.")
        if not rows:
            lines.append("Nimeni nu are încă personaj: intră în joc și fă-l pe primul.")
        nr = simple(f"Personajele din „{world_name(p)}”", rows, lines)
        if nr is None:
            return
        who = next(c for c in everybody if c["nr"] == nr)
        if who["inside"]:
            raise coop.CoopError(f"{who['name']} e în joc sau într-o luptă. Jucătorul lui închide întâi jocul, apoi schimbi personajul.")
        action = simple(who["name"], [("new", "Pune-l deoparte și fă unul nou la următoarea intrare")] if who["chosen"] else [("use", "Joacă de acum cu el")])
        if not action:
            continue
        log = coop.ask_server(p, f"{'wnew' if action == 'new' else 'wchar'}{nr}", r"\[COOP\] PERSONAJ[ _]SCHIMBAT:")
        result = re.findall(r"SCHIMBAT: (\d)", log)[-1]
        if result != "0":
            raise coop.CoopError("Personajul nu s-a putut schimba: jucătorul e în joc." if result == "2" else "Personajul nu mai există.")
        with coop.locked(p):
            if not coop.save_world(p, coop.read_state(p)):
                raise coop.CoopError("Personajul e schimbat, dar salvarea nu a fost confirmată. Alege „Salvează acum” din meniu.")


# ---------------------------------------------------------------- regulile și setările

def rules(p):
    while True:
        now = {"damage": 100, "battle_size": 200, "fallen": 1, **coop.saved_rules(p)}
        choice = simple(f"Regulile lumii „{world_name(p)}”", [
            ("damage", f"Damage primit de jucători: {DAMAGE[now['damage']]}"), ("battle_size", f"Oameni deodată pe teren: {now['battle_size']}"),
            ("fallen", f"Când cazi: {FALLEN[now['fallen']]}")], ["Se aplică la următoarea pornire a lumii."] if running(p) else [])
        if choice is None:
            return
        if choice == "battle_size":
            text = ask("Câți oameni stau deodată pe teren (40-500)", str(now["battle_size"]))
            if not text.isdecimal() or int(text) not in coop.RULES["battle_size"][1]:
                raise coop.CoopError("Scrie un număr între 40 și 500.")
            value = int(text)
        else:
            names = DAMAGE if choice == "damage" else FALLEN
            value = simple("Alege", list(names.items()), start=list(names).index(now[choice]))
        if value is not None:
            p.rules.parent.mkdir(parents=True, exist_ok=True)
            p.rules.write_text(json.dumps({**coop.saved_rules(p), choice: value}), encoding="utf-8")


def settings(p):
    client, own = p.module / "client/rgl_config.ini", Path.home() / ".config/warband-coop.ini"
    while True:
        text = client.read_text(encoding="utf-8") if client.exists() else ""
        value = lambda key: (re.findall(rf"(?m)^[ \t]*{key}[ \t]*=[ \t]*(\S+)", text) or ["?"])[-1]
        size = f"{value('iWindowedDisplayWidth')}x{value('iWindowedDisplayHeight')}"
        rows = [("vsync", f"Vsync: {'da' if p.vsync else 'nu'}")]
        if text:
            rows.append(("size", f"Mărimea ferestrei: {size}"))
        choice = simple("Setările jocului", rows, ["Se aplică la următoarea deschidere a jocului.", *([] if text else ["Mărimea ferestrei apare după prima pornire."])])
        if choice is None:
            return
        if choice == "vsync":
            config = configparser.ConfigParser(interpolation=None)
            config.read(own, encoding="utf-8")
            if not config.has_section("client"):
                config.add_section("client")
            config["client"]["vsync"] = "nu" if p.vsync else "da"
            own.parent.mkdir(parents=True, exist_ok=True)
            with open(own, "w", encoding="utf-8") as file:
                config.write(file)
            p.vsync = not p.vsync
        elif wanted := simple("Mărimea ferestrei", [(s, s) for s in SIZES], start=SIZES.index(size) if size in SIZES else 0):
            for key, number in zip(("iWindowedDisplayWidth", "iWindowedDisplayHeight"), wanted.split("x")):
                text = coop.set_ini(text, "Graphics", key, number)
            coop.write_safely(client, text.encode())


# ---------------------------------------------------------------- verificările

def my_addresses():
    """[(interfață, adresă)] ale rețelelor ZeroTier de pe calculatorul ăsta."""
    try:
        listed = json.loads(subprocess.run(["ip", "-j", "-4", "addr"], capture_output=True, text=True, timeout=5).stdout)
        return [(i["ifname"], a["local"]) for i in listed if i["ifname"].startswith("zt") for a in i.get("addr_info", [])]
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return []


def version():
    try:
        return (coop.HERE.parent / "VERSIUNE").read_text(encoding="utf-8").strip()
    except OSError:
        return "din sursă"


def checks(p):
    """[(e bine, ce, ce faci dacă nu e bine)]"""
    def exists(find):
        try:
            return bool(find())
        except coop.CoopError:
            return False

    state, found = running(p), []
    add = lambda good, what, advice="": found.append((bool(good), what, advice))
    add(steam_ready(), "Steam pornit", "pornește Steam; meniul îl pornește și singur")
    add(exists(p.steam_game), "Warband instalat din Steam", "instalează Mount & Blade: Warband din Steam")
    add(exists(p.proton), "Proton Experimental", "în Steam, la Bibliotecă, Unelte: instalează Proton Experimental")
    add((p.game / "Modules").exists() or exists(p.wse2_zip), "WSE2", "rulează din nou ./instaleaza din pachet")
    directx = [p.work / "directx" / name for name in coop.DIRECTX]
    add(all(f.exists() for f in directx) or p.directx_archive(), "DirectX", "rulează din nou ./instaleaza din pachet")
    add(shutil.which("gamescope"), "gamescope (doar pentru gazdă)", "instalează pachetul gamescope")
    add(my_addresses(), "ZeroTier conectat", "sudo zerotier-cli listnetworks trebuie să scrie OK; vezi ghidul, pasul 3")
    busy = coop.server_ports() & coop.used_udp_ports()
    add(state or not busy, "Porturile UDP libere", f"alt program folosește {sorted(busy)}")
    disk = next(f for f in (p.work, *p.work.parents) if f.exists())
    free = shutil.disk_usage(disk).free / 1e9
    add(free > 5, f"Spațiu pe disc: {free:.0f} GB liberi", "eliberează câțiva GB")
    save = p.saves / "sg00.sav"
    if save.exists() and (p.module / "module.ini").exists():
        add(not coop.save_problem(p, save.read_bytes()), f"Salvarea lumii „{world_name(p)}”", "alege o copie mai veche, la Salvări")
        add(coop.good_copies(p), "Copii bune ale lumii", "pornește lumea o dată; prima copie se face imediat")
    return found


def doctor(p):
    found = checks(p)
    print(f"Versiunea {version()} (gazda și prietenul: aceeași)\n")
    for good, what, advice in found:
        print(f"  {'✓' if good else '✗'} {what}" + ("" if good else f"\n      {advice}"))
    print("\nTotul e bine." if all(good for good, *_ in found) else "\nCe are ✗ trebuie rezolvat.")
    if my_addresses():
        print("\nDacă prietenul nu poate intra și ai firewall, vezi ghidul, pasul 4 (porturile UDP 7240-7263, doar pe ZeroTier).")
    pause()


def clean(text):
    """Fără numele de utilizator și fără adrese: fișierul de ajutor se trimite altcuiva."""
    text = text.replace(str(Path.home()), "~")
    if len(Path.home().name) > 2:
        text = re.sub(rf"\b{re.escape(Path.home().name)}\b", "utilizator", text)
    return re.sub(r"\b(?!127\.)(?:\d{1,3}\.){3}\d{1,3}\b", "x.x.x.x", text)


def logs(p):
    host = p.logs / "host.log"
    choice = simple("Jurnale", [("host", "Mesajele lansatorului"), ("server", "Serverul campaniei"), ("zip", "Fă un fișier de ajutor (.zip) cu toate jurnalele")])
    if choice == "zip":
        target = p.work / f"ajutor-{time.strftime('%Y%m%d-%H%M%S')}.zip"
        files = [*sorted(p.logs.glob("*.log")), *sorted((p.game / "Logs").glob("coop_*.log"), key=lambda f: f.stat().st_mtime)[-12:]]
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as pack:
            pack.writestr("verificari.txt", clean(f"versiunea {version()}\n" + "\n".join(f"{'ok' if good else 'NU'} {what}" for good, what, _ in checks(p))))
            for file in files:
                pack.writestr(file.name, clean(file.read_bytes()[-(4 << 20):].decode("utf-8", "replace")))
        print(f"Fișierul: {target}\nNu conține salvări, cheia serială, numele tău de utilizator sau adrese. Numele din joc rămân în el.")
        pause()
    elif choice:
        show(host if choice == "host" else p.server_log)


def show(path):
    if not path.exists():
        raise coop.CoopError("Jurnalul nu există încă.")
    if shutil.which("less"):
        subprocess.run(["less", "+G" if path.suffix == ".log" else "+g", str(path)])
    else:
        print("\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[-60:]))
        pause()


# ---------------------------------------------------------------- meniul principal

def status(p):
    state = running(p)
    if not state:
        line = "Nu rulează nimic."
    elif not state["hosting"]:
        line = "Ești în lumea unui prieten."
    elif not state["ready"]:
        line = "Lumea pornește sau se repornește..."
    else:
        line = "Lumea e pornită" + (" și jocul tău e deschis." if state["open"] else "; jocul tău e închis.")
    lines = [line, f"Lumea aleasă: {world_name(p)} ({last_save(p.world, p)})"]
    if addresses := my_addresses():
        lines.append("Adresa ta pentru prieten: " + " sau ".join(a for _, a in addresses))
    return lines


def main_items(p):
    state = running(p)
    if not state:
        last = notes(p)[:1]
        return [("play", f"Joacă: pornește lumea „{world_name(p)}”"), ("friends", "Intră la un prieten"),
                *((("again", f"Intră din nou la {f['name']}") for f in last)), ("characters", "Personaje"), ("worlds", "Lumi"), ("saves", "Salvări"),
                ("rules", "Regulile lumii"), ("settings", "Setările jocului"), ("server", "Pornește doar lumea, fără jocul meu"),
                ("doctor", "Verifică totul"), ("logs", "Jurnale și ajutor"), ("guide", "Ghidul"), ("quit", "Ieși")]
    if not state["hosting"]:
        return [("stop", "Închide jocul"), ("settings", "Setările jocului"), ("doctor", "Verifică totul"), ("logs", "Jurnale și ajutor"),
                ("guide", "Ghidul"), ("quit", "Ieși din meniu (jocul rămâne deschis)")]
    return [*([] if state["open"] or not state["ready"] else [("open", "Deschide jocul")]),
            *([("characters", "Personaje"), ("save", "Salvează acum")] if state["ready"] else []),
            ("stop", "Salvează și oprește lumea"), ("saves", "Salvări"), ("rules", "Regulile lumii"), ("settings", "Setările jocului"),
            ("doctor", "Verifică totul"), ("logs", "Jurnale și ajutor"), ("guide", "Ghidul"), ("force", "Oprește forțat, fără salvare"),
            ("quit", "Ieși din meniu (lumea merge mai departe)")]


def open_again(p):
    p.game_request.touch()
    print("Deschid jocul...")
    end = time.monotonic() + 20
    while time.monotonic() < end:
        if (state := running(p)) and state["open"]:
            return
        time.sleep(0.5)
    raise coop.CoopError("Jocul nu s-a deschis. Vezi Jurnale, „Mesajele lansatorului”.")


def save_now(p):
    with coop.locked(p):
        state = coop.read_state(p)
        if not state or not coop.save_world(p, state):
            raise coop.CoopError("Salvarea nu a fost confirmată. Mai încearcă o dată.")
    print("Lumea e salvată.")
    pause()


def force(p):
    if sure("Sigur? Ce s-a jucat după ultima salvare se pierde."):
        stop_all(p, True)


ACTIONS = {"play": play, "server": lambda p: play(p, False), "friends": friends, "again": lambda p: enter(p, notes(p)[0]), "characters": characters,
           "worlds": worlds, "saves": saves, "rules": rules, "settings": settings, "doctor": doctor, "logs": logs, "open": open_again,
           "save": save_now, "stop": stop_all, "force": force, "guide": lambda p: show(coop.HERE.parent / "docs/ghid.md")}


def run(launcher, p):
    global coop
    coop = launcher
    try:
        curses.setupterm()
    except curses.error:  # un terminal pe care sistemul nu îl cunoaște
        os.environ["TERM"] = "xterm-256color"
    while True:
        choice = pick(f"Warband coop, versiunea {version()}", lambda: status(p), lambda: main_items(p))
        if choice in (None, "quit"):
            return 0
        try:
            ACTIONS[choice](p)
        except Back:
            pass
        except (coop.CoopError, OSError, shutil.Error, struct.error) as error:
            print(f"\n{error}")
            pause()
        except KeyboardInterrupt:
            print()
