"""Meniul lansatorului: `coop` fără argumente. Explicații: docs/l15-meniu.md
Nu ține nimic pornit: lumea rulează în fundal ca un `coop host` obișnuit, deci meniul se poate închide oricând.
`coop` = modulul lansatorului (launcher/coop), `p` = căile lui."""
import configparser, contextlib, curses, json, os, re, shutil, struct, subprocess, sys, tarfile, tempfile, time, zipfile
from pathlib import Path

with contextlib.suppress(ImportError):
    import readline  # săgeți și istoric la întrebările scrise

VERSION_NAME = "Beta 1.4"  # numele arătat în titlu; pachetul are separat fișierul VERSIUNE
MAX_CHARACTERS = 16  # coop_max_players din modul
NAME = re.compile(r"[^\W_][\w .'-]{0,39}")  # numele unei lumi e și numele folderului ei
FIRST_WORLD = "Lumea principală"
SIZES = ("1280x720", "1600x900", "1920x1080", "2560x1440")
DAMAGE = {25: "25%", 50: "50%", 100: "100%, ca în vanilla"}
LANGUAGES = {"en": "English", "de": "Deutsch", "es": "Español", "fr": "Français", "pl": "Polski", "ru": "Русский", "tr": "Türkçe", "cns": "简体中文"}
FPS = {"0": "fără limită", "60": "60", "75": "75", "90": "90", "120": "120", "144": "144"}
SAVE_MINUTES = {"2": "la 2 minute", "5": "la 5 minute", "10": "la 10 minute", "15": "la 15 minute", "30": "la 30 de minute"}
FALLEN = {1: "continui ca unul dintre soldații tăi", 2: "privești lupta"}


class Back(Exception):
    """Omul a renunțat (rând gol sau Ctrl+C): înapoi la ecranul de dinainte."""


# ---------------------------------------------------------------- ecranul

def pick(title, status, items, start=0, back="înapoi"):
    """Un ecran cu o listă. status() și items() se citesc din nou în fiecare secundă; items() dă (cheie, text)
    sau (cheie, text, explicație); explicația apare jos, pentru rândul ales. Întoarce cheia sau None."""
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
            head = head[:max(1, height - 6)]
            for y, line in enumerate(head):
                put(y, line, curses.A_BOLD | (curses.color_pair(1) if curses.has_colors() else 0) if not y else 0)
            room = max(1, height - len(head) - 3)
            top = max(min(top, at), at - room + 1)
            for y, (_, text, *_) in enumerate(rows[top:top + room]):
                number = top + y + 1
                put(len(head) + y, f" {number if number < 10 else ' '}  {text}", curses.A_REVERSE if top + y == at else 0)
            if rows and len(rows[at]) > 2:
                put(height - 2, f"  {rows[at][2]}")
            put(height - 1, f"↑↓ alege · Enter sau cifra · q {back}", curses.A_DIM)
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
            elif key in (curses.KEY_HOME, ord("g")):
                at = 0
            elif key in (curses.KEY_END, ord("G")):
                at = len(rows) - 1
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


def ago(stamp):
    """Cât a trecut, pe înțeles."""
    minutes = int(max(0, time.time() - stamp) // 60)
    if minutes < 60:
        return "chiar acum" if minutes < 1 else f"acum {minutes} min"
    if minutes < 48 * 60:
        return f"acum {minutes // 60} h"
    return f"acum {minutes // 1440} zile"


# ---------------------------------------------------------------- ce e într-o salvare

def game_hours(save):
    """Orele trecute în joc, din antetul .sav: după cele trei numere vin două texte, un număr și timpul."""
    try:
        with open(save, "rb") as file:
            head = file.read(1024)
        at = 12
        for _ in range(2):
            at += 4 + struct.unpack_from("<I", head, at)[0]
        hours = struct.unpack_from("<f", head, at + 4)[0]
        return hours if 0 <= hours < 1e6 else None
    except (OSError, struct.error):
        return None


def day(save):
    hours = game_hours(save)
    return "" if hours is None else f"ziua {int(hours // 24) + 1}"


def people_in(save):
    """Personajele scrise de lansator lângă salvare. O salvare mai veche sau adusă fără detalii nu le are."""
    try:
        found = json.loads(save.with_suffix(".json").read_text(encoding="utf-8"))["characters"]
        return [c for c in found if about(c)]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def about(c):
    """Un personaj, pe un rând."""
    fiefs = {0: "", 1: ", un feud"}.get(c["fiefs"], f", {c['fiefs']} feude")
    return (f"{c['name']}  nivel {c['level']}, faimă {c['renown']}, {c['gold']} dinari, {c['men']} oameni{fiefs}"
            + (f", {c['kingdom']}" if c["kingdom"] else "") + (f", lângă {c['near']}" if c["near"] else ""))


def short(save):
    """Ziua și personajele folosite, pentru liste."""
    names = [f"{c['name']} (nivel {c['level']})" for c in people_in(save) if c["chosen"]]
    return ", ".join(filter(None, [day(save), *names]))


def details(p, save):
    """Rândurile arătate înainte de încărcare."""
    known, lines = player_names(p), []
    hours = game_hours(save)
    if hours is not None:
        lines.append(f"În joc: {day(save)}, după {int(hours)} de ore de campanie.")
    people = people_in(save)
    lines += [f"{'●' if c['chosen'] else '○'} {known[str(c['owner'])] + ': ' if str(c['owner']) in known else ''}{about(c)}" for c in people]
    return lines if people else [*lines, "Personajele apar doar la salvările făcute de la versiunea asta încolo."]


def current(p, folder):
    """Salvarea cu care pornește lumea: copia cu același conținut, care are și detaliile, sau chiar sg00.sav."""
    save = (p.saves if folder == p.work else folder / "Savegames") / "sg00.sav"
    if save.exists():
        digest = coop.sha256(save.read_bytes())[:16]
        return next((folder / "backups").glob(f"sg00-*-{digest}.sav"), save)
    return save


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
    for name in ("backups", "puncte"):
        if (p.work / name).exists():
            shutil.copytree(p.work / name, partial / name)
    for name in ("rules.json", "jucat"):
        if (p.work / name).exists():
            shutil.copy2(p.work / name, partial / name)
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


def erase(folder, *targets):
    """Ștergere definitivă, doar pentru ce stă direct în folder. O legătură simbolică nu e urmată: se refuză."""
    for target in targets:
        if folder.is_symlink() or target.is_symlink() or target.resolve().parent != folder.resolve():
            raise coop.CoopError(f"Nu șterg {target}: nu e un fișier sau un folder obișnuit din {folder}.")
    for target in targets:
        shutil.rmtree(target) if target.is_dir() else target.unlink(missing_ok=True)


def deleted_worlds(p):
    return sorted((f for f in (p.work / "worlds-scoase").glob("*") if f.is_dir() and not f.is_symlink()), key=lambda f: f.name, reverse=True)


def deleted_name(folder):
    return re.sub(r"^\d{8}-\d{6} ", "", folder.name)


def trash(p):
    """Lumile șterse: se aduc înapoi sau se șterg de tot."""
    while found := deleted_worlds(p):
        folder = simple("Lumi șterse", [(f, f"{deleted_name(f)}  ({last_save(f, p)})", "Enter pentru detalii.") for f in found])
        if folder is None:
            return
        name, save = deleted_name(folder), current(p, folder)
        action = simple(f"Lumea ștearsă „{name}”", [("back", "Adu-o înapoi"), ("erase", "Șterge definitiv")],
                        [last_save(folder, p).capitalize() + ".", *(details(p, save) if save.exists() else [])])
        if action == "back":
            idle(p)
            taken = [f.name.lower() for f in p.worlds.glob("*")] + ([] if p.saves.is_symlink() else [FIRST_WORLD.lower()])
            if name.lower() in taken:
                name = new_name(p, f"Există deja o lume „{name}”. Numele nou")
            with coop.locked(p):
                idle(p)
                make_folders(p)
                folder.rename(p.worlds / name)
        elif action == "erase" and sure(f"Ștergi definitiv lumea „{name}”? Nu se mai poate aduce înapoi."):
            with coop.locked(p):
                idle(p)
                erase(p.work / "worlds-scoase", folder)


def last_save(folder, p):
    save = (p.saves if folder == p.work else folder / "Savegames") / "sg00.sav"
    if not save.exists():
        return "nouă, încă nejucată"
    try:
        minutes = int((folder / "jucat").read_text()) // 60
    except (OSError, ValueError):
        minutes = 0
    played = f", jucată {minutes // 60} h {minutes % 60} min" if minutes else ""
    return ", ".join(filter(None, [day(save), f"salvată {ago(save.stat().st_mtime)}"])) + played


def make_world(p, name):
    """O lume goală, aleasă de acum. Cea de până acum rămâne în listă."""
    with coop.locked(p):
        make_folders(p)
        (p.worlds / name / "Savegames").mkdir(parents=True)
        point_to(p, p.worlds / name)


def new_game(p):
    """Campanie de la zero: nume, reguli, apoi jocul, care deschide singur crearea personajului."""
    idle(p)
    print("Un joc nou are lumea, salvările și personajele lui. Cel de acum rămâne la „Încarcă un joc”.\n")
    name = new_name(p, "Numele jocului nou")
    old_rules = p.rules.read_bytes() if p.rules.exists() else None
    make_world(p, name)
    if old_rules:
        coop.write_safely(p.rules, old_rules)
    while True:
        choice = simple(f"Joc nou: „{name}”", [("play", "Pornește-l", "Îți faci personajul în joc, la prima intrare."),
                                               ("rules", "Schimbă întâi regulile", "Damage, mărimea bătăliei, ce se întâmplă când cazi.")],
                        ["Prietenul își face și el personaj nou când intră."])
        if choice == "rules":
            rules(p)
        else:
            return play(p) if choice else None


def worlds(p):
    while True:
        rows = [(f, f"{'●' if f == p.world else '○'} {world_name(p) if f == p.work else f.name}  ({last_save(f, p)})",
                 ", ".join(c["name"] for c in people_in(current(p, f))) or "Enter pentru detalii.") for f in world_folders(p)]
        gone = [("trash", "Lumi șterse", "Le aduci înapoi sau le ștergi definitiv.")] if deleted_worlds(p) else []
        choice = simple("Încarcă un joc", [*rows, ("new", "+ Joc nou, gol"), ("import", "+ Joc dintr-un fișier .sav (de la prieten sau dintr-o copie)"),
                                          ("saves", f"Salvări mai vechi ale lumii „{world_name(p)}”", "Copiile automate și punctele de revenire."), *gone],
                        ["Fiecare joc e o lume cu salvările, personajele și regulile ei. ● e cea aleasă acum."])
        if choice is None:
            return
        if choice == "saves":  # merge și cu lumea pornită
            if saves(p):
                return
            continue
        if choice == "trash":
            trash(p)
            continue
        idle(p)
        if choice == "new":
            make_world(p, new_name(p, "Numele jocului nou"))
        elif choice == "import":
            source = ask("Fișierul .sav").strip("'\"")
            data, beside = read_save(p, source), Path(source).expanduser()
            name = new_name(p, "Numele lumii")
            with coop.locked(p):
                make_folders(p)
                (p.worlds / name / "Savegames").mkdir(parents=True)
                put_save(p.worlds / name / "backups", p.worlds / name / "Savegames/sg00.sav", data, beside)
                point_to(p, p.worlds / name)
        else:
            if one_world(p, choice):
                return


def one_world(p, folder):
    name, chosen = world_name(p) if folder == p.work else folder.name, folder == p.world
    save = current(p, folder)
    action = simple(f"Lumea „{name}”", [("play", "Încarcă și joacă"), *([] if chosen else [("use", "Doar alege-o, fără să pornească")]), ("rename", "Schimbă numele"), ("copy", "Fă o copie a ei"),
                                       ("drop", "Șterge lumea", "Trece la „Lumi șterse”, de unde o poți aduce înapoi.")],
                    [last_save(folder, p).capitalize() + ".", *(details(p, save) if save.exists() else [])])
    if not action:
        return
    with_name = {"rename": "Numele nou", "copy": "Numele copiei"}.get(action)
    wanted = with_name and new_name(p, with_name)
    other = None
    if action == "drop":
        others = [(world_name(p) if f == p.work else f.name, f) for f in world_folders(p) if f != folder]
        if not others:
            raise coop.CoopError("E singura lume, deci nu o șterg. Fă întâi un joc nou.")
        if chosen:
            other = simple(f"Ștergi lumea „{name}”. Cu ce lume rămâi?", [(f, label) for label, f in others])
            if other is None:
                return
            other = next(label for label, f in others if f == other)
    with coop.locked(p):
        idle(p)
        make_folders(p)
        folder = p.worlds / name
        if action in ("use", "play"):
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
            if other:
                point_to(p, p.worlds / other)
            folder.rename(away / f"{time.strftime('%Y%m%d-%H%M%S')} {name}")
            print("Lumea e la „Lumi șterse”, în „Încarcă un joc”.")
            pause()
    if action == "play":
        play(p)
        return True


# ---------------------------------------------------------------- salvările

def read_save(p, text):
    path = Path(text).expanduser()
    if not path.is_file():
        raise coop.CoopError(f"Nu găsesc fișierul {path}.")
    if not (p.module / "module.ini").exists():
        raise coop.CoopError("Pornește întâi o dată lumea, ca să se pregătească jocul; apoi adu salvarea.")
    data = path.read_bytes()
    if problem := coop.save_problem(p, data):
        raise coop.CoopError(f"Salvarea {problem}.")
    return data


def copy_details(source, target):
    if source.with_suffix(".json").exists():
        shutil.copy2(source.with_suffix(".json"), target.with_suffix(".json"))


def put_save(copies, save, data, source):
    """Salvarea aleasă intră și între copii: lansatorul are încredere doar într-o salvare care e și acolo."""
    copies.mkdir(parents=True, exist_ok=True)
    digest = coop.sha256(data)[:16]
    if not any(copies.glob(f"sg00-*-{digest}.sav")):
        number = max((int(f.name.split("-")[1]) for f in copies.glob("sg00-[0-9]*-*.sav")), default=0) + 1
        target = copies / f"sg00-{number:06}-{time.strftime('%Y%m%d.%H%M%S')}-{digest}.sav"
        coop.write_safely(target, data)
        copy_details(source, target)
    coop.write_safely(save, data)


def fresh_save(p):
    """Salvarea de acum, citită întreagă. Dacă lumea e pornită, cere întâi una nouă."""
    with coop.locked(p):
        state = running(p)
        if state and state["hosting"] and state["ready"]:
            print("Salvez lumea...")
            if not coop.save_world(p, coop.read_state(p)):
                raise coop.CoopError("Salvarea nu a fost confirmată. Mai încearcă o dată.")
        save = p.saves / "sg00.sav"
        if not save.exists():
            raise coop.CoopError("Lumea asta nu are încă nicio salvare.")
        data = save.read_bytes()
    if problem := coop.save_problem(p, data):
        raise coop.CoopError(f"Salvarea {problem}.")
    return data


def points(p):
    return sorted((p.world / "puncte").glob("*.sav"), key=lambda f: f.stat().st_mtime, reverse=True)


def keep_point(p, name, data):
    folder = p.world / "puncte"
    folder.mkdir(parents=True, exist_ok=True)
    coop.write_safely(folder / f"{name}.sav", data)
    copy_details(current(p, p.world), folder / f"{name}.sav")


def point_name(p, default):
    name = ask("Numele punctului", default)
    if not NAME.fullmatch(name):
        raise coop.CoopError("Folosește litere, cifre, spații, punct, cratimă sau apostrof; cel mult 40.")
    if (p.world / "puncte" / f"{name}.sav").exists():
        raise coop.CoopError("Există deja un punct cu numele ăsta.")
    return name


def needed(p, copy):
    """Copia salvării de acum: lansatorul are încredere în sg00.sav doar cât e și între copii."""
    save = p.saves / "sg00.sav"
    if copy.parent == p.backups and copy.name.startswith("sg00-") and save.exists() and copy.read_bytes() == save.read_bytes():
        raise coop.CoopError("E copia salvării de acum, lansatorul are nevoie de ea. Nu se poate șterge.")


def go_back(p, source):
    """Lumea reia de la o copie sau de la un punct. Salvarea de acum se pune deoparte."""
    data = source.read_bytes()
    if problem := coop.save_problem(p, data):
        raise coop.CoopError(f"Copia {problem}.")
    with coop.locked(p):
        now = p.saves / "sg00.sav"
        if now.exists() and now.read_bytes() != data:
            p.backups.mkdir(exist_ok=True)
            aside = p.backups / f"pusa-deoparte-{time.time_ns()}.sav"
            shutil.copy2(now, aside)
            copy_details(current(p, p.world), aside)
        put_save(p.backups, now, data, source)


def saves(p):
    while True:
        rows = [("point", "+ Punct de revenire, cu nume", "Rămâne până îl ștergi tu. Bun înainte de un asediu sau de un război."),
                ("export", "+ Fișier separat, de păstrat sau de dat prietenului", "Prietenul îl aduce la el din „Încarcă un joc” și poate fi el gazda.")]
        rows += [(f, f"Punct: {f.stem}  ({ago(f.stat().st_mtime)})  {short(f)}", "Enter: detalii, apoi îl încarci, îl redenumești sau îl ștergi.") for f in points(p)]
        for copy in coop.good_copies(p):
            when = time.mktime(time.strptime(copy.name.split("-")[2], "%Y%m%d.%H%M%S"))
            rows.append((copy,
                         f"Copie automată: {time.strftime('%d.%m.%Y %H:%M', time.localtime(when))}  ({ago(when)})  {short(copy)}", "Enter: detalii, apoi o încarci sau o ștergi."))
        rows += [(f, f"Pusă deoparte: {time.strftime('%d.%m.%Y %H:%M', time.localtime(f.stat().st_mtime))}  ({ago(f.stat().st_mtime)})  {short(f)}",
                  "Salvarea înlocuită la o întoarcere. Enter: detalii, apoi o încarci sau o ștergi.")
                 for f in sorted(p.backups.glob("pusa-deoparte-*.sav"), key=lambda f: f.stat().st_mtime, reverse=True)]
        choice = simple(f"Salvările lumii „{world_name(p)}”", rows,
                        [f"Lumea e {last_save(p.world, p)}.", f"Automat rămân ultimele {coop.KEEP_SAVES} copii și ultima din fiecare zi jucată ({coop.KEEP_DAYS} zile)."])
        if choice is None:
            return
        if choice == "point":
            name = point_name(p, time.strftime("%d.%m %H.%M"))
            keep_point(p, name, fresh_save(p))
        elif choice == "export":
            data = fresh_save(p)
            folder = p.work.with_name(p.work.name + "-salvari")
            folder.mkdir(exist_ok=True)
            target = folder / f"{world_name(p)} {time.strftime('%Y-%m-%d %H.%M.%S')}.sav"
            coop.write_safely(target, data)
            copy_details(current(p, p.world), target)
            print(f"Păstrată: {target}\nPrietenul o poate aduce la el din „Încarcă un joc”, „Joc dintr-un fișier .sav”. Dă-i și fișierul .json, dacă e: are detaliile.")
            pause()
        else:
            point, lines = choice.parent.name == "puncte", details(p, choice)
            then, now = game_hours(choice), game_hours(p.saves / "sg00.sav")
            if then is not None and now is not None and now - then >= 1:
                lines.append(f"Față de salvarea de acum te întorci cu {(now - then) / 24:.1f} zile de joc.")
            aside = choice.name.startswith("pusa-deoparte-")
            title = f"Punctul „{choice.stem}”" if point else "Salvare pusă deoparte" if aside else "Copie automată"
            action = simple(title, [("back", "Încarcă salvarea asta"), *([("rename", "Schimbă numele")] if point else []),
                                    ("drop", "Șterge punctul" if point else "Șterge salvarea asta")], lines)
            if action == "rename":
                idle(p)
                target = choice.with_name(f"{point_name(p, choice.stem)}.sav")
                with coop.locked(p):
                    idle(p)
                    choice.rename(target)
                    if choice.with_suffix(".json").exists():
                        choice.with_suffix(".json").replace(target.with_suffix(".json"))
                    else:
                        target.with_suffix(".json").unlink(missing_ok=True)
            elif action == "drop":
                idle(p)
                needed(p, choice)
                what = f"punctul „{choice.stem}”" if point else "salvarea asta"
                if sure(f"Ștergi {what}? Nu se mai poate aduce înapoi."):
                    with coop.locked(p):
                        idle(p)
                        needed(p, choice)
                        erase(p.world / "puncte" if point else p.backups, choice, choice.with_suffix(".json"))
            elif action == "back":
                idle(p)
                if sure("Încarci salvarea asta? Ce ai jucat după ea se pune deoparte, nu se șterge."):
                    go_back(p, choice)
                    if simple("Salvarea e încărcată.", [("play", "Joacă acum"), ("nu", "Înapoi")]) == "play":
                        play(p)
                        return True


# ---------------------------------------------------------------- pornirea și oprirea

def running(p):
    """Starea sesiunii: None sau dicționarul din state.json, cu `open` = jocul de pe calculatorul ăsta e deschis."""
    state = coop.read_state(p)
    if not state or not coop.session_pids(state["token"]) or coop.guest_left(p, state):
        return None
    return {"hosting": False, **state, "open": coop.game_open(p, state)}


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
    remember(p, last="host")
    print(f"Pornesc lumea „{world_name(p)}”. Prima dată durează câteva minute.\n")
    good = in_background(p, "host", *([] if game else ["--no-game"]))
    if not good:
        pause()
    return good


def stop_all(p, force=False):
    if coop.stop(p, force):
        pause()


# ---------------------------------------------------------------- prietenii

def memory(p):
    """Ce ține minte meniul: prietenii, numele jucătorilor văzuți și cum s-a jucat ultima dată. Un fișier stricat înseamnă gol."""
    try:
        found = json.loads((p.work / "menu.json").read_text(encoding="utf-8"))
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def remember(p, **changes):
    p.work.mkdir(parents=True, exist_ok=True)
    partial = p.work / "menu.json.nou"
    partial.write_text(json.dumps({**memory(p), **changes}, ensure_ascii=False, indent=1), encoding="utf-8")
    partial.replace(p.work / "menu.json")


def notes(p):
    try:
        return [f for f in memory(p).get("friends", []) if isinstance(f["name"], str) and isinstance(f["address"], str)]
    except (KeyError, TypeError):
        return []


def keep_notes(p, friends):
    remember(p, friends=friends)


def player_names(p, players=()):
    """{numărul jucătorului: numele profilului}, învățat de câte ori e cineva în joc."""
    names = memory(p).get("names")
    names = names if isinstance(names, dict) else {}
    new = {str(q["om"]): q["nume"] + (" (tu)" if q["gazda"] else "") for q in players}
    if not new.items() <= names.items():
        names = {**names, **new}
        remember(p, names=names)
    return names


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
    remember(p, friends=[friend, *others], last="friend")  # ultimul folosit e primul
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
    return sorted(coop.character_list(p), key=lambda c: (c["owner"], -c["chosen"], c["nr"]))


def change(p, command, word, refusals):
    """O comandă despre un personaj în consola campaniei, apoi lumea salvată."""
    log = coop.ask_server(p, command, rf"\[COOP\] PERSONAJ[ _]{word}:")
    result = re.findall(rf"{word}: (\d)", log)[-1]
    if result != "0":
        raise coop.CoopError(refusals.get(result, "Personajul nu mai există."))
    with coop.locked(p):
        if not coop.save_world(p, coop.read_state(p)):
            raise coop.CoopError("Personajul e schimbat, dar salvarea nu a fost confirmată. Alege „Salvează acum” din meniu.")


def switch(p, c, aside):
    """Pune personajul deoparte sau îl face cel activ."""
    change(p, f"{'wnew' if aside else 'wchar'}{c['nr']}", "SCHIMBAT", {"2": "Personajul nu s-a putut schimba: jucătorul e în joc."})


# Serverul primește numele prin consolă, unde semnele de punctuație sunt taste (apostroful e săgeată, punctul e Delete).
CHARACTER_NAME = re.compile(r"(?=.{1,28}$)[A-Za-z0-9]+( [A-Za-z0-9]+)*")
BUSY = "e în joc sau într-o luptă. Jucătorul lui închide întâi jocul."


def rename_character(p, c):
    name = " ".join(ask("Numele nou", c["name"]).split())
    if name == c["name"]:
        return
    if not CHARACTER_NAME.fullmatch(name):
        raise coop.CoopError("Folosește litere fără diacritice, cifre și spații; cel mult 28.")
    change(p, f"wname{c['nr']} {name}", "REDENUMIT", {"2": f"{c['name']} {BUSY}"})


def delete_character(p, c):
    name = c["name"]
    if not simple(f"Ștergi definitiv personajul {name}?", [("nu", "Nu"), ("da", "Da, șterge-l")],
                  [about(c), "Se pierd: nivelul, banii, lucrurile, oamenii, prizonierii, companionii (se întorc la taverne), misiunile,",
                   "relațiile, căsătoria, atelierele și depozitele. Feudele se întorc la regat.",
                   "Înainte se face un punct de revenire din care poate fi adus înapoi."]) == "da":
        return
    short_name = re.sub(r"[^\w '-]|_", "", name).strip()
    point = f"înainte de ștergere {short_name[:8].strip()} {time.strftime('%d.%m %H.%M')}"
    k = 1
    while (p.world / "puncte" / f"{point}.sav").exists():
        k += 1
        point = f"{point[:37].rstrip('. ')} {k}"
    keep_point(p, point, fresh_save(p))  # dacă nu reușește, nu se șterge nimic
    change(p, f"wdel{c['nr']}", "STERS", {
        "2": f"{name} {BUSY}",
        "3": f"{name} are regatul lui. Un rege nu se poate șterge.",
        "4": f"{name} are un feud care nu ține de niciun regat, nu are cui să se întoarcă.",
        "5": f"{name} e într-un asediu. Încheie-l întâi."})


def new_character(p):
    """Alt personaj pentru gazdă, în lumea aleasă: cel de acum stă deoparte, apoi jocul deschide crearea personajului."""
    state = running(p)
    if state and (not state["hosting"] or state["open"]):
        raise coop.CoopError("Închide întâi jocul (doar jocul, lumea poate rămâne pornită), apoi alege din nou."
                             if state["hosting"] else "Personajul ți-l schimbă gazda, din meniul ei, cât tu nu ești în joc.")
    if not (p.saves / "sg00.sav").exists():
        return play(p) if not state else open_again(p)  # o lume nouă cere oricum un personaj
    if not sure("Îți faci un personaj nou în lumea asta? Cel de acum stă deoparte, cu tot ce are.") or not state and not play(p, game=False):
        return
    everybody, known = people(p), player_names(p)
    if len(everybody) >= MAX_CHARACTERS:
        raise coop.CoopError(f"Lumea are deja {MAX_CHARACTERS} personaje, cât încap. Folosește unul vechi sau începe un joc nou.")
    mine = {c["owner"] for c in everybody if known.get(str(c["owner"]), "").endswith(" (tu)")}
    playing = [c for c in everybody if c["chosen"] and (not mine or c["owner"] in mine)]
    if len(playing) > 1 or playing and not mine and len({c["owner"] for c in everybody}) > 1:
        nr = simple("Care e personajul tău de acum?", [(c["nr"], about(c)) for c in playing])
        playing = [c for c in playing if c["nr"] == nr]
        if not playing:
            return
    for c in playing:  # gol: e deja pus deoparte și încă nu ai făcut altul
        switch(p, c, aside=True)
    open_again(p)


def characters(p):
    state = running(p)
    if state and not state["hosting"]:
        raise coop.CoopError("Personajele le schimbă gazda, din meniul ei, cât tu nu ești în joc.")
    if not state:
        if not sure("Personajele se văd doar cu lumea pornită. O pornesc, fără joc?") or not play(p, game=False):
            return
    while True:
        everybody, known = people(p), player_names(p, coop.who(p)[0])
        owners = list(dict.fromkeys(c["owner"] for c in everybody))
        called = {owner: known.get(str(owner), f"jucătorul {k}") for k, owner in enumerate(owners, 1)}
        rows = [(c["nr"], f"{'●' if c['chosen'] else '○'} {called[c['owner']]}: {about(c)}{'  (în joc)' if c['inside'] else ''}") for c in everybody]
        lines = ["● e personajul cu care intră jucătorul. ○ stă deoparte, cu tot ce are, ca un jucător plecat."]
        for owner in owners:
            if not any(c["chosen"] for c in everybody if c["owner"] == owner):
                lines.append(f"{called[owner]} își face un personaj nou la următoarea intrare.")
        if not rows:
            lines.append("Nimeni nu are încă personaj: intră în joc și fă-l pe primul.")
        nr = simple(f"Personajele din „{world_name(p)}”", rows, lines)
        if nr is None:
            return
        who = next(c for c in everybody if c["nr"] == nr)
        if who["inside"]:
            raise coop.CoopError(f"{who['name']} e în joc sau într-o luptă. Jucătorul lui închide întâi jocul, apoi schimbi personajul.")
        action = simple(who["name"], [("new", "Pune-l deoparte", "Jucătorul face unul nou la următoarea intrare.") if who["chosen"] else ("use", "Joacă cu el"),
                                      ("rename", "Schimbă numele"), ("delete", "Șterge personajul")])
        if action == "rename":
            rename_character(p, who)
        elif action == "delete":
            delete_character(p, who)
        elif action:
            switch(p, who, aside=action == "new")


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


def set_option(section, key, value):
    path = Path.home() / ".config/warband-coop.ini"
    config = configparser.ConfigParser(interpolation=None)
    config.read(path, encoding="utf-8")
    if not config.has_section(section):
        config.add_section(section)
    config[section][key] = value
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".nou")
    with open(partial, "w", encoding="utf-8") as file:
        config.write(file)
    partial.replace(path)


def one_of(title, names, now):
    """Alege o valoare dintr-un dicționar {valoare: text}."""
    keys = list(names)
    return simple(title, list(names.items()), start=keys.index(now) if now in keys else 0)


def settings(p):
    client = p.module / "client/rgl_config.ini"
    spoken = p.client_prefix / "drive_c/users/steamuser/AppData/Roaming/Mount&Blade Warband WSE2/language.txt"
    while True:
        text = client.read_text(encoding="utf-8") if client.exists() else ""
        value = lambda key: (re.findall(rf"(?m)^[ \t]*{key}[ \t]*=[ \t]*(\S+)", text) or ["?"])[-1]
        size = f"{value('iWindowedDisplayWidth')}x{value('iWindowedDisplayHeight')}"
        language = spoken.read_text(encoding="utf-8", errors="replace").strip() if spoken.exists() else "en"
        fps, minutes = p.option("client", "fps", "0"), p.option("host", "save_minutes", str(coop.SAVE_EVERY // 60))
        yes = lambda on: "da" if on else "nu"
        rows = [("language", f"Limba jocului: {LANGUAGES.get(language, language)}", "Doar la tine. În rusă multe texte rămân în engleză."),
                *([("size", f"Mărimea ferestrei: {size}")] if text else []),
                ("fps", f"Limită de cadre pe secundă: {FPS.get(fps, fps)}", "O limită ține laptopul mai rece și mai silențios."),
                ("vsync", f"Vsync: {yes(p.vsync)}", "Fără imagine ruptă; mouse-ul răspunde puțin mai târziu."),
                ("mangohud", f"Arată cadrele pe secundă (MangoHud): {yes(p.yes('client', 'mangohud', 'nu'))}", "Ai nevoie de pachetul mangohud."),
                ("save", f"Salvare automată: {SAVE_MINUTES.get(minutes, minutes + ' min')}", 
                 "Doar când ești gazdă. Mai rar = mai puține opriri scurte, dar pierzi mai mult la o cădere."),
                ("notify", f"Notificări: {yes(p.yes('host', 'notify', 'da'))}", "Când intră un prieten sau cade serverul. Doar când ești gazdă."),
                ("autostop", f"Oprește lumea când nu mai e nimeni: {yes(p.yes('host', 'autostop', 'nu'))}",
                 "La un minut după ce ai închis jocul, dacă nici prietenul nu mai e. Salvează întâi.")]
        choice = simple("Setări", rows, ["Cele despre joc se aplică la următoarea deschidere a lui; salvarea, notificările și oprirea, imediat."])
        if choice is None:
            return
        if choice == "vsync":
            set_option("client", "vsync", "nu" if p.vsync else "da")
            p.vsync = not p.vsync
        elif choice == "mangohud":
            if not p.yes("client", "mangohud", "nu") and not shutil.which("mangohud"):
                raise coop.CoopError("Instalează întâi pachetul mangohud.")
            set_option("client", "mangohud", "nu" if p.yes("client", "mangohud", "nu") else "da")
        elif choice in ("notify", "autostop"):
            before = p.yes("host", choice, "da" if choice == "notify" else "nu")
            set_option("host", choice, "nu" if before else "da")
        elif choice == "fps":
            if wanted := one_of("Limita de cadre pe secundă", FPS, fps):
                set_option("client", "fps", wanted)
        elif choice == "save":
            if wanted := one_of("Salvarea automată", SAVE_MINUTES, minutes):
                set_option("host", "save_minutes", wanted)
        elif choice == "language":
            if wanted := one_of("Limba jocului", LANGUAGES, language):
                spoken.parent.mkdir(parents=True, exist_ok=True)
                spoken.write_text(wanted)
        elif wanted := simple("Mărimea ferestrei", [(v, v) for v in SIZES], start=SIZES.index(size) if size in SIZES else 0):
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
        add(not coop.save_problem(p, save.read_bytes()), f"Salvarea lumii „{world_name(p)}”", "alege o copie mai veche, la „Salvări mai vechi”")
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


# ---------------------------------------------------------------- uneltele

def online(p):
    """Cine e în joc, cu întârzierea fiecăruia. Întreabă serverul doar când se deschide ecranul sau la cerere."""
    while True:
        players, fights = coop.who(p)
        names = player_names(p, players)
        rows = [f"{names[str(q['om'])]}  întârziere {q['ping']} ms" for q in players] or ["Nimeni nu e pe hartă."]
        if fights:
            rows.append(f"În luptă sau într-o scenă: {fights}")
        if simple("Cine e în joc", [("again", "Întreabă din nou")], rows) is None:
            return


def connection(p):
    """Zece pachete spre prieten: destul ca să se vadă o legătură proastă."""
    known = notes(p)
    choice = simple("Conexiunea cu cine?", [*((f["address"], f"{f['name']}  ({f['address']})") for f in known), ("other", "Altă adresă")])
    if choice is None:
        return
    address = coop.valid_address(ask("Adresa ZeroTier")) if choice == "other" else choice
    if not shutil.which("ping"):
        raise coop.CoopError("Lipsește programul ping (pachetul iputils).")
    print(f"Măsor legătura cu {address}, 5 secunde...")
    out = subprocess.run(["ping", "-c", "20", "-i", "0.25", "-W", "2", address], capture_output=True, text=True, env={**os.environ, "LC_ALL": "C"}).stdout
    print("\n" + verdict(out))
    pause()


def verdict(out):
    times = [float(t) for t in re.findall(r"time[=<]([\d.]+)", out)]
    if not times:
        return ("Nu răspunde. Verificați amândoi că ZeroTier e pornit, în aceeași rețea și aprobat (ghidul, pasul 3).\n"
                "Unele firewalluri opresc ping, dar lasă jocul: încercați totuși să intrați.")
    sent = int((re.findall(r"(\d+) packets transmitted", out) or [len(times)])[0])
    lost, average = 100 * max(0, sent - len(times)) // max(1, sent), sum(times) / len(times)
    shaky = max(times) - min(times)
    opinion = ("Bună pentru joc." if average < 80 and lost < 2 and shaky < 60 else
               "Se poate juca, dar luptele pot sări puțin." if average < 160 and lost < 6 else
               "Slabă: încercați prin cablu sau mai aproape de router.")
    return f"{opinion}\nÎntârziere medie {average:.0f} ms (între {min(times):.0f} și {max(times):.0f}), pachete pierdute {lost}%."


def program():
    folder = coop.HERE.parent
    if not (folder / "instaleaza").exists() or not (folder / "VERSIUNE").exists():
        raise coop.CoopError("Merge doar din versiunea instalată, nu din sursa proiectului.")
    return folder


def downloads():
    return next((f for f in (Path.home() / "Downloads", Path.home() / "Descărcări") if f.is_dir()), Path.home())


def make_package(p):
    """Același pachet din care e instalat programul; nu conține salvări, chei sau setări."""
    source, target = program(), downloads() / f"warband-coop-{version()}.tar.gz"

    def anonymous(info):
        if "__pycache__" in info.name:
            return None
        info.uid = info.gid = 0
        info.uname = info.gname = ""
        return info

    partial = target.with_name(target.name + ".partial")
    with tarfile.open(partial, "w:gz") as pack:
        pack.add(source, "warband-coop", filter=anonymous)
    partial.replace(target)
    print(f"Pachetul: {target}\nTrimite-l prietenului. El îl alege din meniul lui, la „Actualizează dintr-un pachet”, sau îl dezarhivează și rulează ./instaleaza.")
    pause()


def update(p):
    program()
    idle(p)
    found = sorted(downloads().glob("warband-coop-*.tar.gz"), key=lambda f: f.stat().st_mtime, reverse=True)[:8]
    choice = simple("Actualizează dintr-un pachet", [*((f, f"{f.name}  ({ago(f.stat().st_mtime)})") for f in found), ("other", "Alt fișier")],
                    [f"Acum ai versiunea {version()}. Alege doar un pachet primit de la cineva de încredere: el conține programe."])
    if choice is None:
        return
    path = Path(ask("Pachetul .tar.gz").strip("'\"")).expanduser() if choice == "other" else choice
    with tempfile.TemporaryDirectory() as folder:
        try:
            with tarfile.open(path) as pack:
                pack.extractall(folder, filter="data")  # refuză căile care ies din folder
            fresh = Path(folder) / "warband-coop"
            wanted = (fresh / "VERSIUNE").read_text(encoding="utf-8").strip()
            if not (fresh / "instaleaza").is_file() or not (fresh / "launcher/coop").is_file():
                raise FileNotFoundError
        except (OSError, tarfile.TarError, UnicodeError):
            raise coop.CoopError(f"{path.name} nu e un pachet întreg al jocului.") from None
        if not sure(f"Treci de la {version()} la {wanted}?"):
            return
        if (p.saves / "sg00.sav").exists():
            name = f"înainte de {wanted}"
            if not (p.world / "puncte" / f"{name}.sav").exists():
                keep_point(p, name, (p.saves / "sg00.sav").read_bytes())
                print(f"Am făcut punctul de revenire „{name}”.")
        if subprocess.run([sys.executable, str(fresh / "instaleaza"), str(p.work)]).returncode:
            raise coop.CoopError("Actualizarea nu a reușit; a rămas versiunea de dinainte.")
    pause()
    os.execv(sys.executable, [sys.executable, str(p.work / "coop")])  # meniul nou


def shortcut(p):
    """Un rând în lista de aplicații a sistemului."""
    path = Path.home() / ".local/share/applications/warband-coop.desktop"
    if path.exists():
        if sure("Meniul e deja în lista de aplicații. Îl scoți?"):
            path.unlink()
        return
    command = str(p.work / "coop")
    if not Path(command).exists():
        raise coop.CoopError("Merge doar din versiunea instalată, nu din sursa proiectului.")
    quoted = re.sub(r'(["`$\\])', r"\\\1", command).replace("%", "%%")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'[Desktop Entry]\nType=Application\nName=Warband coop\nComment=Campania pentru doi\nExec="{quoted}"\n'
                    "Icon=applications-games\nTerminal=true\nCategories=Game;\n", encoding="utf-8")
    print("Gata: caută „Warband coop” în lista de aplicații.")
    pause()


def tools(p):
    """Setări și unelte: tot ce nu e de zi cu zi."""
    while True:
        state = running(p)
        hosting = bool(state) and state["hosting"]
        choice = simple("Setări și unelte", [
            ("settings", "Setări", "Limbă, fereastră, cadre pe secundă, salvare, notificări."),
            *([("rules", "Regulile lumii", "Damage, mărimea bătăliei, ce se întâmplă când cazi.")] if not state or hosting else []),
            *([("online", "Cine e în joc", "Jucătorii și întârzierea lor.")] if hosting and state["ready"] else []),
            *([("saves", "Salvări mai vechi", "Copiile și punctele de revenire ale lumii alese.")] if hosting else []),
            ("doctor", "Verifică totul", "Ce lipsește și cum repari."), ("connection", "Testează conexiunea cu prietenul", "Întârzierea și pachetele pierdute."),
            ("package", "Fă pachetul pentru prieten", "Gazda și prietenul au nevoie de aceeași versiune."),
            ("update", "Actualizează dintr-un pachet", "Salvările rămân; se face și un punct de revenire."),
            ("shortcut", "Pune meniul în lista de aplicații", "Sau îl scoate, dacă e deja acolo."),
            *([] if state else [("server", "Pornește doar lumea, fără jocul meu", "Pentru când joacă doar prietenul.")]),
            ("logs", "Jurnale și ajutor", "Mesajele lansatorului și un .zip de trimis când ceva nu merge."), ("guide", "Ghidul"),
            *([("force", "Oprește forțat, fără salvare", "Doar când serverul e blocat.")] if hosting else [])])
        if choice is None:
            return
        ACTIONS[choice](p)
        if choice in ("server", "force"):
            return


def heroes(p):
    choice = simple("Personaje", [("newchar", "Personaj nou", "În aceeași lume; cel de acum stă deoparte, cu tot ce are."),
                                  ("characters", "Schimbă personajul", "Înapoi la unul vechi, al tău sau al prietenului.")])
    if choice:
        ACTIONS[choice](p)


# ---------------------------------------------------------------- meniul principal

def status(p):
    state = running(p)
    if state and state.get("players"):
        player_names(p, state["players"])  # așa află meniul care număr ești tu
    if not state:
        lines = [" · ".join(filter(None, [world_name(p), day(p.saves / "sg00.sav"), "oprită"]))]
    elif not state["hosting"]:
        lines = ["Ești în lumea unui prieten · jocul tău e " + ("deschis" if state["open"] else "închis")]
    elif not state["ready"]:
        lines = ["Lumea pornește sau se repornește..."]
    else:
        names = ", ".join(q["nume"] for q in state.get("players", [])) or "nimeni"
        lines = [f"Lumea e pornită · jocul tău e {'deschis' if state['open'] else 'închis'} · în joc: {names}"]
    if addresses := my_addresses():
        lines.append("Adresa ta pentru prieten: " + " sau ".join(a for _, a in addresses))
    return lines


def main_items(p):
    state = running(p)
    more = ("tools", "Setări și unelte", "Setări, regulile lumii, verificări, pachet, jurnale, ghid.")
    if not state:
        friend = next((f"Ultimul: {f['name']} ({f['address']})." for f in notes(p)[:1]), "Adresele ținute minte sau una nouă.")
        return [("play", "Joacă", f"Pornește lumea „{world_name(p)}” și jocul tău; prietenul intră după aceea."),
                ("newgame", "Joc nou", "O campanie de la zero, cu alt nume. Cea de acum rămâne."),
                ("worlds", "Încarcă un joc", "Toate campaniile tale și salvările mai vechi."),
                ("friends", "Intră la un prieten", friend), ("heroes", "Personaje", "Unul nou sau înapoi la unul vechi."), more]
    join = ("open", "Intră în joc" + (" (e deja deschis)" if state["open"] else ""))
    if not state["hosting"]:
        return [join, ("stop", "Închide jocul"), more]
    return [join, *([("save", "Salvează acum")] if state["ready"] else []), ("stop", "Salvează și oprește lumea", "Iese și prietenul din joc."),
            *([("heroes", "Personaje", "Unul nou sau înapoi la unul vechi.")] if state["ready"] else []), more]


def enter_game(p):
    state = running(p)
    if state and state["open"]:
        print("Jocul e deja deschis; caută fereastra lui.")
        pause()
    elif not state or not state["ready"]:
        raise coop.CoopError("Lumea încă pornește. Mai așteaptă puțin.")
    else:
        open_again(p)


def open_again(p):
    p.game_request.touch()
    print("Deschid jocul...")
    end = time.monotonic() + 20
    while time.monotonic() < end:
        if (state := running(p)) and state["open"]:
            return
        time.sleep(0.5)
    raise coop.CoopError("Jocul nu s-a deschis. Vezi „Setări și unelte”, „Jurnale”.")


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


ACTIONS = {"play": play, "server": lambda p: play(p, False), "friends": friends, "heroes": heroes, "characters": characters, "newgame": new_game,
           "newchar": new_character, "worlds": worlds, "saves": saves, "rules": rules, "settings": settings, "doctor": doctor, "logs": logs, "open": enter_game,
           "save": save_now, "online": online, "tools": tools, "connection": connection, "package": make_package, "update": update, "shortcut": shortcut,
           "stop": stop_all, "force": force, "guide": lambda p: show(coop.HERE.parent / "docs/ghid.md")}


def title():
    return f"WARBAND COOP · {VERSION_NAME} ({version()})"


def run(launcher, p):
    global coop
    coop = launcher
    try:
        curses.setupterm()
    except curses.error:  # un terminal pe care sistemul nu îl cunoaște
        os.environ["TERM"] = "xterm-256color"
    while True:
        # Dacă ultima dată ai intrat la un prieten, cursorul stă pe rândul lui.
        start = 3 if not running(p) and memory(p).get("last") == "friend" else 0
        choice = pick(title(), lambda: status(p), lambda: main_items(p), start, "ieși")
        if choice is None:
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
