"""Meniul lansatorului: `coop` fără argumente. Explicații: docs/l15-meniu.md și docs/l25-meniu.md
Nu ține nimic pornit: lumea rulează în fundal ca un `coop host` obișnuit, deci meniul se poate închide oricând.
Aici sunt ecranele și ce fac ele; ferestrele sunt în ui.py, iar textele trec prin tr() (texts.py, english.py).
`coop` = modulul lansatorului (launcher/coop), `p` = căile lui."""
import configparser, contextlib, curses, json, os, re, shutil, struct, subprocess, sys, tarfile, tempfile, time, traceback, zipfile
from pathlib import Path

import texts, ui
from texts import N, tr
from ui import Back, Restart, ask, dialog, pick, said, view, work

VERSION_NAME = "Beta 1.8"  # numele arătat în titlu; pachetul are separat fișierul VERSIUNE
MAX_CHARACTERS = 16  # coop_max_players din modul
NAME = re.compile(r"[^\W_][\w .'-]{0,39}")  # numele unei lumi e și numele folderului ei
FIRST_WORLD = N("Lumea principală")  # numele folderului; pe ecran se traduce, cu shown()
SIZES = ("1280x720", "1600x900", "1920x1080", "2560x1440")
DAMAGE = {25: "25%", 50: "50%", 100: N("100%, ca în vanilla")}
LANGUAGES = {"en": "English", "de": "Deutsch", "es": "Español", "fr": "Français", "pl": "Polski", "ru": "Русский", "tr": "Türkçe", "cns": "简体中文"}
FPS = {"0": N("fără limită"), "60": "60", "75": "75", "90": "90", "120": "120", "144": "144"}
SAVE_MINUTES = {"2": N("la 2 minute"), "5": N("la 5 minute"), "10": N("la 10 minute"), "15": N("la 15 minute"), "30": N("la 30 de minute")}
FALLEN = {1: N("continui ca unul dintre soldații tăi"), 2: N("privești lupta")}
LONGEST = 1 << 20  # atât se citește din capătul unui jurnal arătat pe ecran


# ---------------------------------------------------------------- ecranul

def simple(title, items, lines=(), start=None):
    return pick(title, lambda: list(lines), lambda: list(items), start)


def sure(question, lines=(), yes="", danger=False):
    return dialog(question, lines, [("nu", tr("Nu")), ("da", yes or tr("Da"))], danger) == "da"


def tell(text, title=""):
    first, *rest = text.strip().split("\n")
    dialog(title or first, [first, *rest] if title else rest)


def ago(stamp):
    """Cât a trecut, pe înțeles."""
    minutes = int(max(0, time.time() - stamp) // 60)
    if minutes < 60:
        return tr("chiar acum") if minutes < 1 else tr("acum {minutes} min", minutes=minutes)
    if minutes < 48 * 60:
        return tr("acum {hours} h", hours=minutes // 60)
    return tr("acum {days} zile", days=minutes // 1440)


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
    return "" if hours is None else tr("ziua {number}", number=int(hours // 24) + 1)


def people_in(save):
    """Personajele scrise de lansator lângă salvare. O salvare mai veche sau adusă fără detalii nu le are."""
    try:
        found = json.loads(save.with_suffix(".json").read_text(encoding="utf-8"))["characters"]
        return [c for c in found if about(c)]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def about(c):
    """Un personaj, pe un rând."""
    parts = [tr("{name}, nivel {level}, faimă {renown}, {gold} dinari, {men} oameni", **{key: c[key] for key in ("name", "level", "renown", "gold", "men")}),
             {0: "", 1: tr("un feud")}.get(c["fiefs"], tr("{count} feude", count=c["fiefs"])), c["kingdom"], c["near"] and tr("lângă {place}", place=c["near"])]
    return ", ".join(filter(None, parts))


def short(save):
    """Ziua și personajele folosite, pentru liste."""
    names = [tr("{name} (nivel {level})", name=c["name"], level=c["level"]) for c in people_in(save) if c["chosen"]]
    return ", ".join(filter(None, [day(save), *names]))


def details(p, save):
    """Rândurile arătate înainte de încărcare."""
    known, lines = player_names(p), []
    hours = game_hours(save)
    if hours is not None:
        lines.append(tr("În joc: {day}, după {hours} de ore de campanie.", day=day(save), hours=int(hours)))
    people = people_in(save)
    lines += [f"{'●' if c['chosen'] else '○'} {called(known[str(c['owner'])]) + ': ' if str(c['owner']) in known else ''}{about(c)}" for c in people]
    return lines if people else [*lines, tr("Personajele apar doar la salvările făcute de la versiunea asta încolo.")]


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


def shown(name):
    """Numele unei lumi, pentru ecran."""
    return tr(name) if name == FIRST_WORLD else name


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
        raise coop.CoopError(tr("Există deja {target}, dar nu e folosit. Mută-l de acolo și încearcă din nou.", target=target))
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


def bad_name(name):
    return None if NAME.fullmatch(name) and not name.endswith((".", " ")) else tr("Folosește litere, cifre, spații, punct, cratimă sau apostrof; cel mult 40.")


def new_name(p, question, default="", lines=()):
    def check(name):
        taken = {f.name.lower() for f in p.worlds.glob("*")} | {text.lower() for text in texts.every(FIRST_WORLD)}
        return bad_name(name) or (tr("Există deja o lume cu numele ăsta.") if name.lower() in taken else None)

    return ask(question, default, check, lines)


def erase(folder, *targets):
    """Ștergere definitivă, doar pentru ce stă direct în folder. O legătură simbolică nu e urmată: se refuză."""
    for target in targets:
        if folder.is_symlink() or target.is_symlink() or target.resolve().parent != folder.resolve():
            raise coop.CoopError(tr("Nu șterg {target}: nu e un fișier sau un folder obișnuit din {folder}.", target=target, folder=folder))
    for target in targets:
        shutil.rmtree(target) if target.is_dir() else target.unlink(missing_ok=True)


def deleted_worlds(p):
    return sorted((f for f in (p.work / "worlds-scoase").glob("*") if f.is_dir() and not f.is_symlink()), key=lambda f: f.name, reverse=True)


def deleted_name(folder):
    return re.sub(r"^\d{8}-\d{6} ", "", folder.name)


def trash(p):
    """Lumile șterse: se aduc înapoi sau se șterg de tot."""
    while found := deleted_worlds(p):
        folder = simple(tr("Lumi șterse"), [(f, shown(deleted_name(f)), about_world(p, f)) for f in found])
        if folder is None:
            return
        name = deleted_name(folder)
        action = simple(tr("Lumea ștearsă „{name}”", name=shown(name)), [("back", tr("Adu-o înapoi")), ("erase", tr("Șterge definitiv"))], about_world(p, folder))
        with contextlib.suppress(Back):
            if action == "back":
                idle(p)
                taken = [f.name.lower() for f in p.worlds.glob("*")] + ([] if p.saves.is_symlink() else [FIRST_WORLD.lower()])
                if name.lower() in taken:
                    name = new_name(p, tr("Există deja o lume „{name}”. Numele nou", name=shown(name)))
                work(tr("Aduc lumea înapoi"), bring_back, p, folder, name)
            elif action == "erase" and sure(tr("Ștergi definitiv lumea „{name}”?", name=shown(name)), [tr("Nu se mai poate aduce înapoi.")], tr("Da, șterge-o"), True):
                with coop.locked(p):
                    idle(p)
                    work(tr("Șterg lumea"), erase, p.work / "worlds-scoase", folder)


def bring_back(p, folder, name):
    with coop.locked(p):
        idle(p)
        make_folders(p)
        folder.rename(p.worlds / name)


def about_world(p, folder):
    save = current(p, folder)
    return [last_save(folder, p).capitalize() + ".", *(details(p, save) if save.exists() else [])]


def last_save(folder, p):
    save = (p.saves if folder == p.work else folder / "Savegames") / "sg00.sav"
    if not save.exists():
        return tr("nouă, încă nejucată")
    try:
        minutes = int((folder / "jucat").read_text()) // 60
    except (OSError, ValueError):
        minutes = 0
    played = tr("jucată {hours} h {minutes} min", hours=minutes // 60, minutes=minutes % 60) if minutes else ""
    return ", ".join(filter(None, [day(save), tr("salvată {ago}", ago=ago(save.stat().st_mtime)), played]))


def make_world(p, name):
    """O lume goală, aleasă de acum. Cea de până acum rămâne în listă."""
    with coop.locked(p):
        make_folders(p)
        (p.worlds / name / "Savegames").mkdir(parents=True)
        point_to(p, p.worlds / name)


def new_game(p):
    """Campanie de la zero: nume, reguli, apoi jocul, care deschide singur crearea personajului."""
    idle(p)
    name = new_name(p, tr("Numele jocului nou"), lines=[tr("Un joc nou are lumea, salvările și personajele lui. Cel de acum rămâne la „Lumi și salvări”.")])
    old_rules = p.rules.read_bytes() if p.rules.exists() else None
    work(tr("Fac lumea „{name}”", name=name), make_world, p, name)
    if old_rules:
        coop.write_safely(p.rules, old_rules)
    while True:
        choice = simple(tr("Joc nou: „{name}”", name=name), [("play", tr("Pornește-l"), tr("Îți faci personajul în joc, la prima intrare.")),
                                                             ("rules", tr("Schimbă întâi regulile"), tr("Damage, mărimea bătăliei, ce se întâmplă când cazi."))],
                        [tr("Prietenul își face și el personaj nou când intră.")])
        if choice == "rules":
            with contextlib.suppress(Back):
                rules(p)
        else:
            return play(p) if choice else None


def worlds(p):
    while True:
        rows = [(f, f"{'●' if f == p.world else '○'} {shown(world_name(p) if f == p.work else f.name)}", about_world(p, f)) for f in world_folders(p)]
        choice = simple(tr("Lumi și salvări"), [
            (None, tr("Lumile tale")), *rows, (None, tr("Altă lume")), ("new", tr("+ Joc nou, gol"), tr("Lumea aleasă acum rămâne în listă.")),
            ("import", tr("+ Joc dintr-un fișier .sav"), tr("De la prieten sau dintr-o copie.")),
            (None, tr("Înapoi în timp")), ("saves", tr("Salvări mai vechi"), tr("Copiile automate și punctele de revenire ale lumii „{name}”.", name=shown(world_name(p)))),
            *([("trash", tr("Lumi șterse"), tr("Le aduci înapoi sau le ștergi definitiv."))] if deleted_worlds(p) else [])],
                        [tr("Fiecare joc e o lume cu salvările, personajele și regulile ei. ● e cea aleasă acum.")])
        if choice is None:
            return
        with contextlib.suppress(Back):
            if choice == "saves":  # merge și cu lumea pornită
                if saves(p):
                    return
            elif choice == "trash":
                trash(p)
            elif choice == "new":
                idle(p)
                name = new_name(p, tr("Numele jocului nou"))
                work(tr("Fac lumea „{name}”", name=name), make_world, p, name)
            elif choice == "import":
                idle(p)
                source = ask(tr("Fișierul .sav"), lines=[tr("Scrie calea lui sau trage fișierul peste terminal.")]).strip("'\"")
                data = read_save(p, source)
                name = new_name(p, tr("Numele lumii"))
                work(tr("Aduc salvarea"), import_world, p, name, data, Path(source).expanduser())
            else:
                idle(p)
                if one_world(p, choice):
                    return


def import_world(p, name, data, beside):
    with coop.locked(p):
        make_folders(p)
        (p.worlds / name / "Savegames").mkdir(parents=True)
        put_save(p.worlds / name / "backups", p.worlds / name / "Savegames/sg00.sav", data, beside)
        point_to(p, p.worlds / name)


def one_world(p, folder):
    name, chosen = world_name(p) if folder == p.work else folder.name, folder == p.world
    action = simple(tr("Lumea „{name}”", name=shown(name)), [
        ("play", tr("Încarcă și joacă")), *([] if chosen else [("use", tr("Doar alege-o"), tr("Fără să pornească."))]), ("rename", tr("Schimbă numele")),
        ("copy", tr("Fă o copie a ei")), ("drop", tr("Șterge lumea"), tr("Trece la „Lumi șterse”, de unde o poți aduce înapoi."))], about_world(p, folder))
    if not action:
        return
    with_name = {"rename": tr("Numele nou"), "copy": tr("Numele copiei")}.get(action)
    wanted = with_name and new_name(p, with_name)
    other = None
    if action == "drop":
        others = [(world_name(p) if f == p.work else f.name, f) for f in world_folders(p) if f != folder]
        if not others:
            raise coop.CoopError(tr("E singura lume, deci nu o șterg. Fă întâi un joc nou."))
        if chosen:
            other = simple(tr("Cu ce lume rămâi?"), [(f, shown(label)) for label, f in others], [tr("Ștergi lumea „{name}”.", name=shown(name))])
            if other is None:
                return
            other = next(label for label, f in others if f == other)
        elif not sure(tr("Ștergi lumea „{name}”?", name=shown(name)), [tr("Trece la „Lumi șterse”, de unde o poți aduce înapoi.")], tr("Da, șterge-o")):
            return
    work({"play": tr("Aleg lumea"), "use": tr("Aleg lumea"), "rename": tr("Schimb numele"), "copy": tr("Copiez lumea"), "drop": tr("Șterg lumea")}[action],
         change_world, p, action, name, chosen, wanted, other)
    if action == "drop":
        tell(tr("Lumea e la „Lumi șterse”, în „Lumi și salvări”."))
    if action == "play":
        play(p)
        return True


def change_world(p, action, name, chosen, wanted, other):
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


# ---------------------------------------------------------------- salvările

def read_save(p, text):
    path = Path(text).expanduser()
    if not path.is_file():
        raise coop.CoopError(tr("Nu găsesc fișierul {path}.", path=path))
    if not (p.module / "module.ini").exists():
        raise coop.CoopError(tr("Pornește întâi o dată lumea, ca să se pregătească jocul; apoi adu salvarea."))
    data = path.read_bytes()
    if problem := coop.save_problem(p, data):
        raise coop.CoopError(tr("Salvarea {problem}.", problem=problem))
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
    return work(tr("Salvez lumea"), saved_now, p)


def saved_now(p):
    with coop.locked(p):
        state = running(p)
        if state and state["hosting"] and state["ready"]:
            if not coop.save_world(p, coop.read_state(p)):
                raise coop.CoopError(tr("Salvarea nu a fost confirmată. Mai încearcă o dată."))
        save = p.saves / "sg00.sav"
        if not save.exists():
            raise coop.CoopError(tr("Lumea asta nu are încă nicio salvare."))
        data = save.read_bytes()
    if problem := coop.save_problem(p, data):
        raise coop.CoopError(tr("Salvarea {problem}.", problem=problem))
    return data


def points(p):
    return sorted((p.world / "puncte").glob("*.sav"), key=lambda f: f.stat().st_mtime, reverse=True)


def keep_point(p, name, data):
    folder = p.world / "puncte"
    folder.mkdir(parents=True, exist_ok=True)
    coop.write_safely(folder / f"{name}.sav", data)
    copy_details(current(p, p.world), folder / f"{name}.sav")


def point_name(p, question, default):
    def check(name):
        if not NAME.fullmatch(name):
            return tr("Folosește litere, cifre, spații, punct, cratimă sau apostrof; cel mult 40.")
        return tr("Există deja un punct cu numele ăsta.") if (p.world / "puncte" / f"{name}.sav").exists() else None

    return ask(question, default, check)


def needed(p, copy):
    """Copia salvării de acum: lansatorul are încredere în sg00.sav doar cât e și între copii."""
    save = p.saves / "sg00.sav"
    if copy.parent == p.backups and copy.name.startswith("sg00-") and save.exists() and copy.read_bytes() == save.read_bytes():
        raise coop.CoopError(tr("E copia salvării de acum, lansatorul are nevoie de ea. Nu se poate șterge."))


def go_back(p, source):
    """Lumea reia de la o copie sau de la un punct. Salvarea de acum se pune deoparte."""
    data = source.read_bytes()
    if problem := coop.save_problem(p, data):
        raise coop.CoopError(tr("Copia {problem}.", problem=problem))
    with coop.locked(p):
        now = p.saves / "sg00.sav"
        if now.exists() and now.read_bytes() != data:
            p.backups.mkdir(exist_ok=True)
            aside = p.backups / f"pusa-deoparte-{time.time_ns()}.sav"
            shutil.copy2(now, aside)
            copy_details(current(p, p.world), aside)
        put_save(p.backups, now, data, source)


def when(stamp):
    return time.strftime("%d.%m.%Y %H:%M", time.localtime(stamp))


def save_rows(p):
    """Tot ce se poate încărca în lumea aleasă: [(fișier, text, detalii)], pe grupuri."""
    now = game_hours(p.saves / "sg00.sav")

    def more(save, note=""):
        then, lines = game_hours(save), [short(save), *details(p, save)]
        if then is not None and now is not None and now - then >= 1:
            lines.append(tr("Față de salvarea de acum te întorci cu {days} zile de joc.", days=f"{(now - then) / 24:.1f}"))
        return [*filter(None, lines), *([note] if note else [])]

    rows = []
    if found := points(p):
        rows += [(None, tr("Puncte de revenire")), *((f, f"{f.stem}  ({ago(f.stat().st_mtime)})", more(f)) for f in found)]
    if found := coop.good_copies(p):
        rows.append((None, tr("Copii automate")))
        for copy in found:
            stamp = time.mktime(time.strptime(copy.name.split("-")[2], "%Y%m%d.%H%M%S"))
            rows.append((copy, f"{when(stamp)}  ({ago(stamp)})", more(copy)))
    if found := sorted(p.backups.glob("pusa-deoparte-*.sav"), key=lambda f: f.stat().st_mtime, reverse=True):
        rows.append((None, tr("Puse deoparte la o întoarcere")))
        rows += [(f, f"{when(f.stat().st_mtime)}  ({ago(f.stat().st_mtime)})", more(f)) for f in found]
    return rows


def saves(p):
    while True:
        rows = [("point", tr("+ Punct de revenire, cu nume"), tr("Rămâne până îl ștergi tu. Bun înainte de un asediu sau de un război.")),
                ("export", tr("+ Fișier separat"), tr("De păstrat sau de dat prietenului. El îl aduce din „Lumi și salvări” și poate fi el gazda.")),
                *work(tr("Citesc salvările"), save_rows, p)]
        choice = simple(tr("Salvările lumii „{name}”", name=shown(world_name(p))), rows,
                        [tr("Lumea e {state}.", state=last_save(p.world, p)),
                         tr("Automat rămân ultimele {count} copii și ultima din fiecare zi jucată ({days} zile).", count=coop.KEEP_SAVES, days=coop.KEEP_DAYS)])
        if choice is None:
            return
        with contextlib.suppress(Back):
            if choice == "point":
                name = point_name(p, tr("Numele punctului"), time.strftime("%d.%m %H.%M"))
                keep_point(p, name, fresh_save(p))
            elif choice == "export":
                export(p)
            elif one_save(p, choice, next(row[2] for row in rows if row[0] == choice)):
                return True


def export(p):
    data = fresh_save(p)
    folder = p.work.with_name(p.work.name + "-salvari")
    folder.mkdir(exist_ok=True)
    target = folder / f"{world_name(p)} {time.strftime('%Y-%m-%d %H.%M.%S')}.sav"
    coop.write_safely(target, data)
    copy_details(current(p, p.world), target)
    tell(tr("{target}\nPrietenul o poate aduce la el din „Lumi și salvări”, „Joc dintr-un fișier .sav”. Dă-i și fișierul .json, dacă e: are detaliile.",
            target=target), tr("Salvarea e păstrată"))


def one_save(p, choice, lines):
    """Ce faci cu o copie sau cu un punct. Întoarce True dacă a pornit jocul din ea."""
    point, aside = choice.parent.name == "puncte", choice.name.startswith("pusa-deoparte-")
    title = tr("Punctul „{name}”", name=choice.stem) if point else tr("Salvare pusă deoparte") if aside else tr("Copie automată")
    action = simple(title, [("back", tr("Încarcă salvarea asta")), *([("rename", tr("Schimbă numele"))] if point else []),
                            ("drop", tr("Șterge punctul") if point else tr("Șterge salvarea asta"))], lines)
    if not action:
        return
    idle(p)
    if action == "rename":
        target = choice.with_name(f"{point_name(p, tr('Numele punctului'), choice.stem)}.sav")
        with coop.locked(p):
            idle(p)
            choice.rename(target)
            if choice.with_suffix(".json").exists():
                choice.with_suffix(".json").replace(target.with_suffix(".json"))
            else:
                target.with_suffix(".json").unlink(missing_ok=True)
    elif action == "drop":
        needed(p, choice)
        if sure(tr("Ștergi punctul „{name}”?", name=choice.stem) if point else tr("Ștergi salvarea asta?"), [lines[0], tr("Nu se mai poate aduce înapoi.")],
                tr("Da, șterge"), True):
            with coop.locked(p):
                idle(p)
                needed(p, choice)
                erase(p.world / "puncte" if point else p.backups, choice, choice.with_suffix(".json"))
    elif sure(tr("Încarci salvarea asta?"), [lines[0], tr("Ce ai jucat după ea se pune deoparte, nu se șterge.")], tr("Da, încarcă")):
        work(tr("Încarc salvarea"), go_back, p, choice)
        if dialog(tr("Salvarea e încărcată."), options=[("play", tr("Joacă acum")), ("nu", tr("Înapoi"))]) == "play":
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
        raise coop.CoopError(tr("Oprește întâi jocul: lumile și salvările se schimbă doar cât nu rulează nimic."))


def steam_ready():
    try:
        os.kill(int((Path.home() / ".steam/steam.pid").read_text()), 0)
        return True
    except (OSError, ValueError):
        return False


def need_steam():
    if not steam_ready():
        if not shutil.which("steam"):
            raise coop.CoopError(tr("Steam nu este pornit. Pornește-l și încearcă din nou."))
        work(tr("Pornesc Steam"), start_steam, leave=tr("renunță"))


def start_steam():
    print(tr("Dacă îți cere parola, scrie-o în fereastra lui."))
    subprocess.Popen(["steam", "-silent"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    end, ready = time.monotonic() + 90, None
    while not ready or time.monotonic() - ready < 5:  # pid-ul apare puțin înainte ca Steam să răspundă jocului
        if ui.left.is_set():
            raise Back
        if time.monotonic() > end:
            raise coop.CoopError(tr("Steam nu a pornit în 90 de secunde. Pornește-l tu și încearcă din nou."))
        ready = ready or (time.monotonic() if steam_ready() else None)
        time.sleep(0.2)


def in_background(p, *command):
    """Un `coop ...` care nu depinde de fereastra meniului; aici se văd doar mesajele lui, până la „Totul e pornit”."""
    p.logs.mkdir(parents=True, exist_ok=True)
    log = p.logs / "host.log"
    if log.exists() and log.stat().st_size > 1 << 20:
        log.replace(log.with_suffix(".vechi.log"))
    with open(log, "ab") as out:
        seen = out.tell()
        process = subprocess.Popen([sys.executable, "-u", coop.__file__, *command], stdin=subprocess.DEVNULL, stdout=out, stderr=out, start_new_session=True)
    while True:
        code = process.poll()
        with open(log, "rb") as file:
            file.seek(seen)
            new = file.read()
        new = new[:len(new) if code is not None else new.rfind(b"\n") + 1]
        seen += len(new)
        text = new.decode("utf-8", "replace")
        print(text, end="", flush=True)
        if code is not None:
            return code == 0
        if any(ready in text for ready in texts.every("Totul e pornit.")):
            return True
        if ui.left.is_set():  # pornirea continuă în fundal; se poate opri din meniu
            return False
        time.sleep(0.2)


def play(p, game=True):
    need_steam()
    remember(p, last="host")
    good = work(tr("Pornesc lumea „{name}”", name=shown(world_name(p))), in_background, p, "host", *([] if game else ["--no-game"]),
                leave=tr("lasă pornirea în fundal"))
    if not good and not ui.left.is_set():
        failed(tr("Lumea nu a pornit"))
    return good


def failed(title):
    """Ce a spus ultima lucrare, când nu a reușit."""
    dialog(title, [line.removeprefix(start) for start in [tr("Eroare: {error}", error="")] for line in list(said)[-12:]] or [tr("Vezi „Unelte și verificări”, „Jurnale și ajutor”.")])


def stop_all(p, force=False):
    state = running(p)
    if work(tr("Salvez și opresc lumea") if state and state["hosting"] and not force else tr("Opresc jocul"), coop.stop, p, force):
        failed(tr("Nu s-a oprit nimic"))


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


def called(name):
    """Numele unui jucător, pentru ecran; „(tu)” e ținut minte în română."""
    return tr("{name} (tu)", name=name.removesuffix(" (tu)")) if name.endswith(" (tu)") else name


def answers(address):
    """Răspunde calculatorul prietenului? None când nu putem afla (lipsește ping)."""
    if not shutil.which("ping"):
        return None
    return subprocess.run(["ping", "-c", "2", "-W", "2", address], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def enter(p, friend):
    need_steam()
    name, address = friend["name"], friend["address"]
    if work(tr("Caut calculatorul lui {name}", name=name), answers, address) is False and \
       not sure(tr("{name} nu răspunde. Încerc oricum?", name=name), [tr("ZeroTier e pornit la amândoi? Adresa lui: {address}", address=address)]):
        return
    others = [f for f in notes(p) if f["address"] != address]
    remember(p, friends=[friend, *others], last="friend")  # ultimul folosit e primul

    def go():
        in_background(p, "join", address)
        time.sleep(1.5)
        return running(p)

    if not work(tr("Intru la {name}", name=name), go, leave=tr("lasă pornirea în fundal")) and not ui.left.is_set():
        failed(tr("Jocul nu a pornit"))


def friends(p):
    while True:
        known = notes(p)
        choice = simple(tr("Intră la un prieten"), [
            *((i, f["name"], f["address"]) for i, f in enumerate(known)), ("new", tr("+ Prieten nou")),
            *([("drop", tr("- Șterge un prieten"))] if known else [])], [tr("Adresa e cea de ZeroTier a gazdei; o vede în meniul ei.")])
        if choice is None:
            return
        with contextlib.suppress(Back):
            if choice == "new":
                address = coop.valid_address(ask(tr("Adresa ZeroTier a gazdei"), check=bad_address))
                friend = {"name": ask(tr("Cum îi zici"), address)[:40], "address": address}
                keep_notes(p, [friend, *(f for f in known if f["address"] != address)])
                if sure(tr("Intri acum la {name}?", name=friend["name"])):
                    return enter(p, friend)
            elif choice == "drop":
                gone = simple(tr("Pe cine ștergi din listă?"), [(i, f["name"], f["address"]) for i, f in enumerate(known)])
                if gone is not None:
                    keep_notes(p, [f for i, f in enumerate(known) if i != gone])
            else:
                return enter(p, known[choice])


def bad_address(text):
    try:
        coop.valid_address(text)
    except coop.CoopError as error:
        return str(error)


# ---------------------------------------------------------------- personajele

def people(p):
    """Personajele din lumea pornită, după jucător. Jucătorul e doar un număr al jocului; îl numim după personajul ales."""
    return sorted(coop.character_list(p), key=lambda c: (c["owner"], -c["chosen"], c["nr"]))


def change(p, command, word, refusals):
    """O comandă despre un personaj în consola campaniei, apoi lumea salvată."""
    work(tr("Schimb personajul și salvez lumea"), change_now, p, command, word, refusals)


def change_now(p, command, word, refusals):
    log = coop.ask_server(p, command, rf"\[COOP\] PERSONAJ[ _]{word}:")
    result = re.findall(rf"{word}: (\d)", log)[-1]
    if result != "0":
        raise coop.CoopError(refusals.get(result, tr("Personajul nu mai există.")))
    with coop.locked(p):
        if not coop.save_world(p, coop.read_state(p)):
            raise coop.CoopError(tr("Personajul e schimbat, dar salvarea nu a fost confirmată. Alege „Salvează acum” din meniu."))


def switch(p, c, aside):
    """Pune personajul deoparte sau îl face cel activ."""
    change(p, f"{'wnew' if aside else 'wchar'}{c['nr']}", "SCHIMBAT", {"2": tr("Personajul nu s-a putut schimba: jucătorul e în joc.")})


# Serverul primește numele prin consolă, unde semnele de punctuație sunt taste (apostroful e săgeată, punctul e Delete).
CHARACTER_NAME = re.compile(r"(?=.{1,28}$)[A-Za-z0-9]+( [A-Za-z0-9]+)*")


def busy(name):
    return tr("{name} e în joc sau într-o luptă. Jucătorul lui închide întâi jocul.", name=name)


def rename_character(p, c):
    plain = lambda text: " ".join(text.split())
    name = plain(ask(tr("Numele nou"), c["name"], lambda text: None if plain(text) == c["name"] or CHARACTER_NAME.fullmatch(plain(text)) else
                     tr("Folosește litere fără diacritice, cifre și spații; cel mult 28.")))
    if name != c["name"]:
        change(p, f"wname{c['nr']} {name}", "REDENUMIT", {"2": busy(c["name"])})


def delete_character(p, c):
    name = c["name"]
    if not sure(tr("Ștergi definitiv personajul {name}?", name=name),
                [about(c), "", tr("Se pierd: nivelul, banii, lucrurile, oamenii, prizonierii, companionii (se întorc la taverne), misiunile, "
                                  "relațiile, căsătoria, atelierele și depozitele. Feudele se întorc la regat."),
                 "", tr("Înainte se face un punct de revenire din care poate fi adus înapoi.")], tr("Da, șterge-l"), True):
        return
    short_name = re.sub(r"[^\w '-]|_", "", name).strip()
    point = tr("înainte de ștergere {name} {date}", name=short_name[:8].strip(), date=time.strftime("%d.%m %H.%M"))
    k = 1
    while (p.world / "puncte" / f"{point}.sav").exists():
        k += 1
        point = f"{point[:37].rstrip('. ')} {k}"
    keep_point(p, point, fresh_save(p))  # dacă nu reușește, nu se șterge nimic
    change(p, f"wdel{c['nr']}", "STERS", {
        "2": busy(name),
        "3": tr("{name} are regatul lui. Un rege nu se poate șterge.", name=name),
        "4": tr("{name} are un feud care nu ține de niciun regat, nu are cui să se întoarcă.", name=name),
        "5": tr("{name} e într-un asediu. Încheie-l întâi.", name=name)})


def new_character(p):
    """Alt personaj pentru gazdă, în lumea aleasă: cel de acum stă deoparte, apoi jocul deschide crearea personajului."""
    state = running(p)
    if state and (not state["hosting"] or state["open"]):
        raise coop.CoopError(tr("Închide întâi jocul (doar jocul, lumea poate rămâne pornită), apoi alege din nou.")
                             if state["hosting"] else tr("Personajul ți-l schimbă gazda, din meniul ei, cât tu nu ești în joc."))
    if not (p.saves / "sg00.sav").exists():
        return play(p) if not state else open_again(p)  # o lume nouă cere oricum un personaj
    if not sure(tr("Îți faci un personaj nou în lumea asta?"), [tr("Cel de acum stă deoparte, cu tot ce are.")]) or not state and not play(p, game=False):
        return
    everybody, known = work(tr("Citesc personajele"), people, p), player_names(p)
    if len(everybody) >= MAX_CHARACTERS:
        raise coop.CoopError(tr("Lumea are deja {count} personaje, cât încap. Folosește unul vechi sau începe un joc nou.", count=MAX_CHARACTERS))
    mine = {c["owner"] for c in everybody if known.get(str(c["owner"]), "").endswith(" (tu)")}
    playing = [c for c in everybody if c["chosen"] and (not mine or c["owner"] in mine)]
    if len(playing) > 1 or playing and not mine and len({c["owner"] for c in everybody}) > 1:
        nr = simple(tr("Care e personajul tău de acum?"), [(c["nr"], c["name"], about(c)) for c in playing])
        playing = [c for c in playing if c["nr"] == nr]
        if not playing:
            return
    for c in playing:  # gol: e deja pus deoparte și încă nu ai făcut altul
        switch(p, c, aside=True)
    open_again(p)


def characters(p):
    state = running(p)
    if state and not state["hosting"]:
        raise coop.CoopError(tr("Personajele le schimbă gazda, din meniul ei, cât tu nu ești în joc."))
    if not state:
        if not sure(tr("Pornesc lumea, fără joc?"), [tr("Personajele se văd doar cu lumea pornită.")]) or not play(p, game=False):
            return
    while True:
        everybody, (players, _) = work(tr("Citesc personajele"), lambda: (people(p), coop.who(p)))
        known = player_names(p, players)
        owners = list(dict.fromkeys(c["owner"] for c in everybody))
        names = {owner: called(known[str(owner)]) if str(owner) in known else tr("jucătorul {number}", number=k) for k, owner in enumerate(owners, 1)}
        rows = [(c["nr"], f"{'●' if c['chosen'] else '○'} {names[c['owner']]}: {c['name']}", [about(c), *([tr("E în joc acum.")] if c["inside"] else [])]) for c in everybody]
        lines = [tr("● e personajul cu care intră jucătorul. ○ stă deoparte, cu tot ce are, ca un jucător plecat.")]
        for owner in owners:
            if not any(c["chosen"] for c in everybody if c["owner"] == owner):
                lines.append(tr("{name} își face un personaj nou la următoarea intrare.", name=names[owner]))
        if not rows:
            lines.append(tr("Nimeni nu are încă personaj: intră în joc și fă-l pe primul."))
        nr = simple(tr("Personajele din „{name}”", name=shown(world_name(p))), rows, lines)
        if nr is None:
            return
        who = next(c for c in everybody if c["nr"] == nr)
        if who["inside"]:
            raise coop.CoopError(busy(who["name"]))
        action = simple(who["name"], [("new", tr("Pune-l deoparte"), tr("Jucătorul face unul nou la următoarea intrare.")) if who["chosen"] else ("use", tr("Joacă cu el")),
                                      ("rename", tr("Schimbă numele")), ("delete", tr("Șterge personajul"))], [about(who)], start="new" if who["chosen"] else "use")
        with contextlib.suppress(Back):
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
        choice = simple(tr("Regulile lumii „{name}”", name=shown(world_name(p))), [
            ("damage", tr("Damage primit de jucători: {value}", value=tr(DAMAGE[now["damage"]]))),
            ("battle_size", tr("Oameni deodată pe teren: {value}", value=now["battle_size"])),
            ("fallen", tr("Când cazi: {value}", value=tr(FALLEN[now["fallen"]])))], [tr("Se aplică la următoarea pornire a lumii.")] if running(p) else [])
        if choice is None:
            return
        with contextlib.suppress(Back):
            if choice == "battle_size":
                fine = lambda text: text.isdecimal() and int(text) in coop.RULES["battle_size"][1]
                value = int(ask(tr("Câți oameni stau deodată pe teren (40-500)"), str(now["battle_size"]),
                                lambda text: None if fine(text) else tr("Scrie un număr între 40 și 500.")))
            elif choice == "damage":
                value = one_of(tr("Damage primit de jucători"), DAMAGE, now[choice])
            else:
                value = one_of(tr("Când cazi"), FALLEN, now[choice])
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
    """Alege o valoare dintr-un dicționar {valoare: text}; cea de acum e însemnată."""
    return simple(title, [(value, f"{'●' if value == now else '○'} {tr(text)}") for value, text in names.items()], start=now)


def language(p):
    """Limba meniului, schimbată pe loc: a doua din două."""
    names = list(texts.LANGUAGES)
    texts.use(names[(names.index(texts.language) + 1) % len(names)])
    set_option("menu", "language", texts.language)


def language_row():
    return "lang", "Limba / Language: " + texts.LANGUAGES[texts.language], tr("Limba meniului și a mesajelor lui. Enter o schimbă.")


def settings(p):
    client = p.module / "client/rgl_config.ini"
    spoken = p.client_prefix / "drive_c/users/steamuser/AppData/Roaming/Mount&Blade Warband WSE2/language.txt"
    while True:
        text = client.read_text(encoding="utf-8") if client.exists() else ""
        value = lambda key: (re.findall(rf"(?m)^[ \t]*{key}[ \t]*=[ \t]*(\S+)", text) or ["?"])[-1]
        size = f"{value('iWindowedDisplayWidth')}x{value('iWindowedDisplayHeight')}"
        spoken_now = spoken.read_text(encoding="utf-8", errors="replace").strip() if spoken.exists() else "en"
        fps, minutes = p.option("client", "fps", "0"), p.option("host", "save_minutes", str(coop.SAVE_EVERY // 60))
        yes = lambda on: tr("da") if on else tr("nu")
        state, networks = running(p), dict(my_addresses())
        network = memory(p).get("network")
        rows = [(None, tr("Jocul")),
                ("language", tr("Limba jocului: {value}", value=LANGUAGES.get(spoken_now, spoken_now)), tr("Doar la tine. În rusă multe texte rămân în engleză.")),
                *([("size", tr("Mărimea ferestrei: {value}", value=size))] if text else []),
                ("fps", tr("Limită de cadre: {value}", value=tr(FPS.get(fps, fps))), tr("O limită ține laptopul mai rece și mai silențios.")),
                ("vsync", tr("Vsync: {value}", value=yes(p.vsync)), tr("Fără imagine ruptă; mouse-ul răspunde puțin mai târziu.")),
                ("mangohud", tr("Arată cadrele (MangoHud): {value}", value=yes(p.yes("client", "mangohud", "nu"))), tr("Ai nevoie de pachetul mangohud.")),
                ("calm", tr("Procesor mai liber: {value}", value=yes(p.yes("client", "calm", "da"))), tr("Jocul nu mai ține un nucleu ocupat între cadre. Oprește dacă mersul sacadează.")),
                (None, tr("Lumea")),
                *([("rules", tr("Regulile lumii"), tr("Damage, mărimea bătăliei, ce se întâmplă când cazi."))] if not state or state["hosting"] else []),
                ("save", tr("Salvare automată: {value}", value=tr(SAVE_MINUTES[minutes]) if minutes in SAVE_MINUTES else minutes + " min"),
                 tr("Doar când ești gazdă. Mai rar înseamnă mai puține opriri scurte, dar pierzi mai mult la o cădere.")),
                ("notify", tr("Notificări: {value}", value=yes(p.yes("host", "notify", "da"))), tr("Când intră un prieten sau cade serverul. Doar când ești gazdă.")),
                ("autostop", tr("Oprește lumea goală: {value}", value=yes(p.yes("host", "autostop", "nu"))),
                 tr("La un minut după ce ai închis jocul, dacă nici prietenul nu mai e. Salvează întâi.")),
                *([("network", tr("Rețeaua cu prietenul: {value}", value=networks.get(network, tr("nealeasă"))),
                    tr("Ești în mai multe rețele ZeroTier; primul ecran arată doar adresa din cea aleasă."))] if len(networks) > 1 else [])]
        choice = simple(tr("Setări"), rows, [tr("Cele despre joc se aplică la următoarea deschidere a lui; salvarea, notificările și oprirea, imediat.")])
        if choice is None:
            return
        if choice == "rules":
            rules(p)
        elif choice == "vsync":
            set_option("client", "vsync", "nu" if p.vsync else "da")
            p.vsync = not p.vsync
        elif choice == "calm":
            set_option("client", "calm", "nu" if p.yes("client", "calm", "da") else "da")
        elif choice == "mangohud":
            if not p.yes("client", "mangohud", "nu") and not shutil.which("mangohud"):
                tell(tr("Instalează întâi pachetul mangohud."))
                continue
            set_option("client", "mangohud", "nu" if p.yes("client", "mangohud", "nu") else "da")
        elif choice in ("notify", "autostop"):
            before = p.yes("host", choice, "da" if choice == "notify" else "nu")
            set_option("host", choice, "nu" if before else "da")
        elif choice == "network":
            if wanted := one_of(tr("Rețeaua cu prietenul"), {name: f"{a}  ({name})" for name, a in networks.items()}, network):
                remember(p, network=wanted)
        elif choice == "fps":
            if wanted := one_of(tr("Limita de cadre pe secundă"), FPS, fps):
                set_option("client", "fps", wanted)
        elif choice == "save":
            if wanted := one_of(tr("Salvarea automată"), SAVE_MINUTES, minutes):
                set_option("host", "save_minutes", wanted)
        elif choice == "language":
            if wanted := one_of(tr("Limba jocului"), LANGUAGES, spoken_now):
                spoken.parent.mkdir(parents=True, exist_ok=True)
                spoken.write_text(wanted)
        elif wanted := one_of(tr("Mărimea ferestrei"), dict(zip(SIZES, SIZES)), size):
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


def friend_addresses(p):
    """Adresele de dat prietenului: doar cea din rețeaua aleasă în Setări; toate, cât nu e aleasă una sau cea aleasă lipsește."""
    found = my_addresses()
    return [a for name, a in found if name == memory(p).get("network")] or [a for _, a in found]


def version():
    try:
        return (coop.HERE.parent / "VERSIUNE").read_text(encoding="utf-8").strip()
    except OSError:
        return tr("din sursă")


def checks(p):
    """[(e bine, ce, ce faci dacă nu e bine)]"""
    def exists(find):
        try:
            return bool(find())
        except coop.CoopError:
            return False

    state, found = running(p), []
    add = lambda good, what, advice="": found.append((bool(good), what, advice))
    add(steam_ready(), tr("Steam pornit"), tr("pornește Steam; meniul îl pornește și singur"))
    add(exists(p.steam_game), tr("Warband instalat din Steam"), tr("instalează Mount & Blade: Warband din Steam"))
    add(exists(p.proton), "Proton Experimental", tr("în Steam, la Bibliotecă, Unelte: instalează Proton Experimental"))
    add((p.game / "Modules").exists() or exists(p.wse2_zip), "WSE2", tr("rulează din nou ./instaleaza din pachet"))
    directx = [p.work / "directx" / name for name in coop.DIRECTX]
    add(all(f.exists() for f in directx) or p.directx_archive(), "DirectX", tr("rulează din nou ./instaleaza din pachet"))
    add(shutil.which("gamescope"), tr("gamescope (doar pentru gazdă)"), tr("instalează pachetul gamescope"))
    add(my_addresses(), tr("ZeroTier conectat"), tr("sudo zerotier-cli listnetworks trebuie să scrie OK; vezi ghidul, pasul 3"))
    busy = coop.server_ports() & coop.used_udp_ports()
    add(state or not busy, tr("Porturile UDP libere"), tr("alt program folosește {ports}", ports=sorted(busy)))
    disk = next(f for f in (p.work, *p.work.parents) if f.exists())
    free = shutil.disk_usage(disk).free / 1e9
    add(free > 5, tr("Spațiu pe disc: {free} GB liberi", free=round(free)), tr("eliberează câțiva GB"))
    save = p.saves / "sg00.sav"
    if save.exists() and (p.module / "module.ini").exists():
        add(not coop.save_problem(p, save.read_bytes()), tr("Salvarea lumii „{name}”", name=shown(world_name(p))), tr("alege o copie mai veche, la „Salvări mai vechi”"))
        add(coop.good_copies(p), tr("Copii bune ale lumii"), tr("pornește lumea o dată; prima copie se face imediat"))
    return found


def doctor(p):
    found, addresses = work(tr("Verific totul"), lambda: (checks(p), my_addresses()))
    lines = [tr("Versiunea {version} (gazda și prietenul: aceeași)", version=version()), ""]
    for good, what, advice in found:
        lines += [f"{'✓' if good else '✗'} {what}"] + ([] if good else [f"      {advice}"])
    lines += ["", tr("Totul e bine.") if all(good for good, *_ in found) else tr("Ce are ✗ trebuie rezolvat.")]
    if addresses:
        lines += ["", tr("Dacă prietenul nu poate intra și ai firewall, vezi ghidul, pasul 4 (porturile UDP 7240-7263, doar pe ZeroTier).")]
    view(tr("Verifică totul"), lambda: lines)


def clean(text):
    """Fără numele de utilizator și fără adrese: fișierul de ajutor se trimite altcuiva."""
    text = text.replace(str(Path.home()), "~")
    if len(Path.home().name) > 2:
        text = re.sub(rf"\b{re.escape(Path.home().name)}\b", "utilizator", text)
    return re.sub(r"\b(?!127\.)(?:\d{1,3}\.){3}\d{1,3}\b", "x.x.x.x", text)


def logs(p):
    files = {"host": p.logs / "host.log", "server": p.server_log, "menu": p.logs / "menu.log"}
    while choice := simple(tr("Jurnale și ajutor"), [
            ("host", tr("Mesajele lansatorului")), ("server", tr("Serverul campaniei"), tr("Scris de modul, cu unele cuvinte în turcă.")),
            *([("menu", tr("Problemele meniului"))] if files["menu"].exists() else []),
            ("zip", tr("Fă un fișier de ajutor (.zip)"), tr("Toate jurnalele, de trimis când ceva nu merge. Fără salvări, cheia serială, numele tău de utilizator sau adrese."))]):
        if choice == "zip":
            target = work(tr("Strâng jurnalele"), help_file, p)
            tell(tr("{target}\nNu conține salvări, cheia serială, numele tău de utilizator sau adrese. Numele din joc rămân în el.", target=target), tr("Fișierul de ajutor"))
        else:
            show(files[choice])


def help_file(p):
    target = p.work / f"ajutor-{time.strftime('%Y%m%d-%H%M%S')}.zip"
    files = [*sorted(p.logs.glob("*.log")), *sorted((p.game / "Logs").glob("coop_*.log"), key=lambda f: f.stat().st_mtime)[-12:]]
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as pack:
        pack.writestr("verificari.txt", clean(tr("versiunea {version}", version=version()) + "\n" + "\n".join(f"{'ok' if good else 'NU'} {what}" for good, what, _ in checks(p))))
        for file in files:
            pack.writestr(file.name, clean(file.read_bytes()[-(4 << 20):].decode("utf-8", "replace")))
    return target


def show(path):
    if not path.exists():
        raise coop.CoopError(tr("Jurnalul nu există încă."))

    def lines():
        try:
            with open(path, "rb") as file:
                start = max(0, file.seek(0, os.SEEK_END) - LONGEST)
                file.seek(start)
                found = file.read().decode("utf-8", "replace").splitlines()
        except OSError:  # jurnalul tocmai își schimbă numele
            return []
        return found[1:] if start else found

    view(path.name, lines, end=path.suffix == ".log")


def guide(p):
    show(coop.HERE / "guide.en.md" if texts.language == "en" else coop.HERE.parent / "docs/ghid.md")


# ---------------------------------------------------------------- uneltele

def online(p):
    """Cine e în joc, cu întârzierea fiecăruia. Întreabă serverul doar când se deschide ecranul sau la cerere."""
    while True:
        players, fights = work(tr("Întreb serverul"), coop.who, p)
        names = player_names(p, players)
        rows = [tr("● {name}  întârziere {ping} ms", name=called(names[str(q["om"])]), ping=q["ping"]) for q in players] or [tr("Nimeni nu e pe hartă.")]
        if fights:
            rows.append(tr("În luptă sau într-o scenă: {count}", count=fights))
        if simple(tr("Cine e în joc"), [("again", tr("Întreabă din nou"))], rows) is None:
            return


def connection(p):
    """Douăzeci de pachete spre prieten: destul ca să se vadă o legătură proastă."""
    known = notes(p)
    choice = simple(tr("Conexiunea cu cine?"), [*((f["address"], f["name"], f["address"]) for f in known), ("other", tr("Altă adresă"))])
    if choice is None:
        return
    address = coop.valid_address(ask(tr("Adresa ZeroTier"), check=bad_address)) if choice == "other" else choice
    if not shutil.which("ping"):
        raise coop.CoopError(tr("Lipsește programul ping (pachetul iputils)."))
    tell(verdict(work(tr("Măsor legătura cu {address}", address=address), measure, address)))


def measure(address):
    lines = []
    with subprocess.Popen(["ping", "-c", "20", "-i", "0.25", "-W", "2", address], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          text=True, env={**os.environ, "LC_ALL": "C"}) as process:
        for line in process.stdout:
            lines.append(line)
            if "time" in line:
                coop.progress(tr("Pachete întoarse"), min(20, sum("time=" in one or "time<" in one for one in lines)), 20, tr("pachete"))
    return "".join(lines)


def verdict(out):
    times = [float(t) for t in re.findall(r"time[=<]([\d.]+)", out)]
    if not times:
        return tr("Nu răspunde.\nVerificați amândoi că ZeroTier e pornit, în aceeași rețea și aprobat (ghidul, pasul 3).\n"
                  "Unele firewalluri opresc ping, dar lasă jocul: încercați totuși să intrați.")
    sent = int((re.findall(r"(\d+) packets transmitted", out) or [len(times)])[0])
    lost, average = 100 * max(0, sent - len(times)) // max(1, sent), sum(times) / len(times)
    shaky = max(times) - min(times)
    opinion = (tr("Bună pentru joc.") if average < 80 and lost < 2 and shaky < 60 else
               tr("Se poate juca, dar luptele pot sări puțin.") if average < 160 and lost < 6 else
               tr("Slabă: încercați prin cablu sau mai aproape de router."))
    return opinion + "\n" + tr("Întârziere medie {average} ms (între {low} și {high}), pachete pierdute {lost}%.",
                               average=round(average), low=round(min(times)), high=round(max(times)), lost=lost)


def program():
    folder = coop.HERE.parent
    if not (folder / "instaleaza").exists() or not (folder / "VERSIUNE").exists():
        raise coop.CoopError(tr("Merge doar din versiunea instalată, nu din sursa proiectului."))
    return folder


def downloads():
    return next((f for f in (Path.home() / "Downloads", Path.home() / "Descărcări") if f.is_dir()), Path.home())


def make_package(p):
    """Același pachet din care e instalat programul; nu conține salvări, chei sau setări."""
    source, target = program(), downloads() / f"warband-coop-{version()}.tar.gz"
    work(tr("Fac pachetul"), pack_program, source, target)
    tell(tr("{target}\nTrimite-l prietenului. El îl alege din meniul lui, la „Actualizează dintr-un pachet”, sau îl dezarhivează și rulează ./instaleaza.",
            target=target), tr("Pachetul e gata"))


def pack_program(source, target):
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


def update(p):
    program()
    idle(p)
    found = sorted(downloads().glob("warband-coop-*.tar.gz"), key=lambda f: f.stat().st_mtime, reverse=True)[:8]
    choice = simple(tr("Actualizează dintr-un pachet"), [*((f, f.name, ago(f.stat().st_mtime)) for f in found), ("other", tr("Alt fișier"))],
                    [tr("Acum ai versiunea {version}. Alege doar un pachet primit de la cineva de încredere: el conține programe.", version=version())])
    if choice is None:
        return
    path = Path(ask(tr("Pachetul .tar.gz"), lines=[tr("Scrie calea lui sau trage fișierul peste terminal.")]).strip("'\"")).expanduser() if choice == "other" else choice
    with tempfile.TemporaryDirectory() as folder:
        fresh = Path(folder) / "warband-coop"
        wanted = work(tr("Citesc pachetul"), unpack, path, folder)
        if not sure(tr("Treci de la {old} la {new}?", old=version(), new=wanted), [tr("Salvările rămân; se face și un punct de revenire.")]):
            return
        if not work(tr("Actualizez la {version}", version=wanted), install, p, fresh, wanted):
            return failed(tr("Actualizarea nu a reușit; a rămas versiunea de dinainte."))
    dialog(tr("Versiunea {version} e instalată.", version=wanted), [*list(said)[-8:], "", tr("Meniul nou pornește acum.")])
    raise Restart([sys.executable, str(p.work / "coop")])


def unpack(path, folder):
    """Desface pachetul și întoarce versiunea lui."""
    fresh = Path(folder) / "warband-coop"
    try:
        with tarfile.open(path) as pack:
            pack.extractall(folder, filter="data")  # refuză căile care ies din folder
        wanted = (fresh / "VERSIUNE").read_text(encoding="utf-8").strip()
        if not (fresh / "instaleaza").is_file() or not (fresh / "launcher/coop").is_file():
            raise FileNotFoundError
        return wanted
    except (OSError, tarfile.TarError, UnicodeError):
        raise coop.CoopError(tr("{name} nu e un pachet întreg al jocului.", name=path.name)) from None


def install(p, fresh, wanted):
    if (p.saves / "sg00.sav").exists():
        name = tr("înainte de {version}", version=wanted)
        if not (p.world / "puncte" / f"{name}.sav").exists():
            keep_point(p, name, (p.saves / "sg00.sav").read_bytes())
            print(tr("Am făcut punctul de revenire „{name}”.", name=name))
    with subprocess.Popen([sys.executable, "-u", str(fresh / "instaleaza"), str(p.work)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, errors="replace") as process:
        for line in process.stdout:
            print(line, end="")
    return process.returncode == 0


def shortcut(p):
    """Un rând în lista de aplicații a sistemului."""
    path = Path.home() / ".local/share/applications/warband-coop.desktop"
    if path.exists():
        if sure(tr("Meniul e deja în lista de aplicații. Îl scoți?")):
            path.unlink()
        return
    command = str(p.work / "coop")
    if not Path(command).exists():
        raise coop.CoopError(tr("Merge doar din versiunea instalată, nu din sursa proiectului."))
    quoted = re.sub(r'(["`$\\])', r"\\\1", command).replace("%", "%%")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'[Desktop Entry]\nType=Application\nName=Warband coop\nComment=The campaign for two\nComment[ro]=Campania pentru doi\nExec="{quoted}"\n'
                    "Icon=applications-games\nTerminal=true\nCategories=Game;\n", encoding="utf-8")
    tell(tr("Gata: caută „Warband coop” în lista de aplicații."))


def tools(p):
    """Tot ce nu e de zi cu zi."""
    while True:
        state = running(p)
        hosting = bool(state) and state["hosting"]
        choice = simple(tr("Unelte și verificări"), [
            (None, tr("Verificări")), ("doctor", tr("Verifică totul"), tr("Ce lipsește și cum repari.")),
            *([("online", tr("Cine e în joc"), tr("Jucătorii și întârzierea lor."))] if hosting and state["ready"] else []),
            ("connection", tr("Testează conexiunea cu prietenul"), tr("Întârzierea și pachetele pierdute.")),
            ("logs", tr("Jurnale și ajutor"), tr("Mesajele lansatorului și un .zip de trimis când ceva nu merge.")), ("guide", tr("Ghidul")),
            (None, tr("Versiunea")), ("package", tr("Fă pachetul pentru prieten"), tr("Gazda și prietenul au nevoie de aceeași versiune.")),
            ("update", tr("Actualizează dintr-un pachet"), tr("Salvările rămân; se face și un punct de revenire.")),
            ("shortcut", tr("Pune meniul în lista de aplicații"), tr("Sau îl scoate, dacă e deja acolo.")),
            *([] if state and not hosting else [(None, tr("Lumea"))]),
            *([] if state else [("server", tr("Pornește doar lumea"), tr("Fără jocul tău: pentru când joacă doar prietenul."))]),
            *([("force", tr("Oprește forțat, fără salvare"), tr("Doar când serverul e blocat."))] if hosting else [])])
        if choice is None:
            return
        act(p, choice)
        if choice in ("server", "force"):
            return


def heroes(p):
    choice = simple(tr("Personaje"), [("newchar", tr("Personaj nou"), tr("În aceeași lume; cel de acum stă deoparte, cu tot ce are.")),
                                      ("characters", tr("Schimbă personajul"), tr("Înapoi la unul vechi, al tău sau al prietenului."))])
    if choice:
        ACTIONS[choice](p)


# ---------------------------------------------------------------- meniul principal

def state_line(p):
    """Starea lumii pe un rând, sus în dreapta pe fiecare ecran."""
    state = running(p)
    if not state:
        return "○ " + tr("{name}, oprită", name=shown(world_name(p)))
    if not state["hosting"]:
        return "● " + tr("la un prieten")
    return "● " + tr("{name}, pornită", name=shown(world_name(p))) if state["ready"] else "○ " + tr("{name}, pornește...", name=shown(world_name(p)))


def status(p):
    """Panoul din dreapta al primului ecran: lumea, jocul, cine e în joc, personajele și adresa."""
    state = running(p)
    if state and state.get("players"):
        player_names(p, state["players"])  # așa află meniul care număr ești tu
    game = [("● " + tr("jocul tău e deschis")) if state["open"] else ("○ " + tr("jocul tău e închis"))] if state else []
    if state and not state["hosting"]:
        lines = ["# " + tr("Ești în lumea unui prieten"), *game]
    else:
        lines = ["# " + shown(world_name(p)), last_save(p.world, p),
                 ("○ " + tr("lumea e oprită")) if not state else ("● " + tr("lumea e pornită")) if state["ready"] else "○ " + tr("lumea pornește sau se repornește..."), *game]
        if state and state["ready"]:
            lines += ["", "# " + tr("În joc"), ", ".join(q["nume"] for q in state.get("players", [])) or tr("nimeni")]
        if heroes_now := [c for c in people_in(current(p, p.world)) if c["chosen"]]:
            lines += ["", "# " + tr("Personaje"), *(f"● {about(c)}" for c in heroes_now)]
    if addresses := friend_addresses(p):
        lines += ["", "# " + tr("Adresa ta pentru prieten"), *addresses]
        if len(addresses) > 1:
            lines.append(tr("Doar una e a prietenului: alege rețeaua în Setări."))
    return lines


def main_items(p):
    state = running(p)
    heroes_row = "heroes", tr("Personaje"), tr("Unul nou sau înapoi la unul vechi.")
    worlds_row = "worlds", tr("Lumi și salvări"), tr("Toate campaniile tale și salvările mai vechi.")
    more = [(None, tr("Altele")), ("settings", tr("Setări"), tr("Joc, lume, salvare, notificări.")),
            ("tools", tr("Unelte și verificări"), tr("Verificări, conexiune, pachet, actualizare, jurnale, ghid.")), language_row()]
    if not state:
        friend = next((tr("Ultimul: {name} ({address}).", name=f["name"], address=f["address"]) for f in notes(p)[:1]), tr("Adresele ținute minte sau una nouă."))
        return [(None, tr("Joc")), ("play", tr("Joacă"), tr("Pornește lumea „{name}” și jocul tău; prietenul intră după aceea.", name=shown(world_name(p)))),
                ("newgame", tr("Joc nou"), tr("O campanie de la zero, cu alt nume. Cea de acum rămâne.")), ("friends", tr("Intră la un prieten"), friend),
                (None, tr("Campanie")), heroes_row, worlds_row, *more]
    join = "open", tr("Intră în joc"), tr("E deja deschis; caută fereastra lui.") if state["open"] else tr("Deschide fereastra jocului.")
    if not state["hosting"]:
        return [(None, tr("Joc")), join, ("stop", tr("Închide jocul")), *more]
    return [(None, tr("Joc")), join, *([("save", tr("Salvează acum"))] if state["ready"] else []),
            ("stop", tr("Salvează și oprește"), tr("Oprește lumea. Iese și prietenul din joc.")),
            (None, tr("Campanie")), *([heroes_row] if state["ready"] else []), worlds_row, *more]


def enter_game(p):
    state = running(p)
    if state and state["open"]:
        tell(tr("Jocul e deja deschis; caută fereastra lui."))
    elif not state or not state["ready"]:
        raise coop.CoopError(tr("Lumea încă pornește. Mai așteaptă puțin."))
    else:
        open_again(p)


def open_again(p):
    def wait():
        p.game_request.touch()
        end = time.monotonic() + 20
        while time.monotonic() < end:
            if (state := running(p)) and state["open"]:
                return
            time.sleep(0.5)
        raise coop.CoopError(tr("Jocul nu s-a deschis. Vezi „Unelte și verificări”, „Jurnale și ajutor”."))

    work(tr("Deschid jocul"), wait)


def save_now(p):
    def save():
        with coop.locked(p):
            state = coop.read_state(p)
            if not state or not coop.save_world(p, state):
                raise coop.CoopError(tr("Salvarea nu a fost confirmată. Mai încearcă o dată."))

    work(tr("Salvez lumea"), save)
    tell(tr("Lumea e salvată."))


def force(p):
    if sure(tr("Oprești lumea fără salvare?"), [tr("Ce s-a jucat după ultima salvare se pierde.")], tr("Da, oprește"), True):
        stop_all(p, True)


ACTIONS = {"play": play, "server": lambda p: play(p, False), "friends": friends, "heroes": heroes, "characters": characters, "newgame": new_game,
           "newchar": new_character, "worlds": worlds, "saves": saves, "rules": rules, "settings": settings, "doctor": doctor, "logs": logs, "open": enter_game,
           "save": save_now, "online": online, "tools": tools, "connection": connection, "package": make_package, "update": update, "shortcut": shortcut,
           "stop": stop_all, "force": force, "guide": guide, "lang": language}


def title():
    return f"{ui.BRAND} · {VERSION_NAME} ({version()})"


def act(p, choice):
    """O alegere din meniu. Ce nu merge se spune într-o fereastră, apoi se revine la ecranul de dinainte."""
    try:
        ACTIONS[choice](p)
    except Back:
        pass
    except (coop.CoopError, OSError, shutil.Error, struct.error) as error:
        tell(str(error), tr("Nu a mers"))
    except Restart:
        raise
    except Exception as error:
        broken(p, error)


def broken(p, error, options=None):
    """O problemă neprevăzută: se vede în meniu și rămâne în logs/menu.log."""
    story = "".join(traceback.format_exception(error))
    with contextlib.suppress(OSError):
        p.logs.mkdir(parents=True, exist_ok=True)
        with open(p.logs / "menu.log", "a", encoding="utf-8") as file:
            file.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {version()}\n{story}\n")
    return dialog(tr("Ceva neprevăzut în meniu"), [f"{type(error).__name__}: {error}", "", tr("Lumea și salvările nu sunt atinse de asta. Detaliile: „Unelte și verificări”, „Jurnale și ajutor”.")], options)


def main_loop(p):
    while True:
        try:
            # Dacă ultima dată ai intrat la un prieten, cursorul stă pe rândul lui.
            start = "friends" if not running(p) and memory(p).get("last") == "friend" else None
            choice = pick(title(), lambda: status(p), lambda: main_items(p), start, tr("ieși"))
        except Exception as error:  # nici ecranul principal nu se poate arăta: omul hotărăște dacă mai încearcă
            if broken(p, error, [("again", tr("Încearcă din nou")), ("out", tr("Ieși"))]) == "again":
                continue
            return 1
        if choice is None:
            return 0
        act(p, choice)


def run(launcher, p):
    global coop
    coop = launcher
    with contextlib.suppress(OSError):
        p.work.mkdir(parents=True, exist_ok=True)
    if not texts.stored():  # prima pornire: limba sistemului, ținută minte
        texts.use(texts.system())
        with contextlib.suppress(OSError, configparser.Error, UnicodeError):
            set_option("menu", "language", texts.language)
    ui.badge = lambda: state_line(p)
    try:
        curses.setupterm()
    except curses.error:  # un terminal pe care sistemul nu îl cunoaște
        os.environ["TERM"] = "xterm-256color"
    try:
        return ui.session(lambda: main_loop(p))
    except Restart as again:
        command = again.args[0]
    except curses.error as error:
        print(tr("Meniul nu se poate desena în terminalul ăsta: {error}", error=error), file=sys.stderr)
        return 1
    os.execv(command[0], command)
