"""Ferestrele meniului: liste, întrebări, mesaje, progres și texte lungi, toate în același ecran curses. Explicații: docs/l25-meniu.md
Cât ține session(), nimic nu scrie direct în terminal: print() ajunge în fereastra de progres, iar stderr nicăieri."""
import collections, contextlib, curses, os, re, signal, sys, threading, time, unicodedata

from texts import tr

BRAND = "WARBAND COOP"
WIDEST, TALLEST = 110, 36     # pe un ecran mare, rama stă în mijloc
TWO_PANELS = 70               # sub atâtea coloane, panoul din dreapta trece sub listă
SMALLEST = 24, 7
MARKS = {"●": "good", "✓": "good", "○": "dim", "✗": "bad", "!": "bad"}  # primul semn al unui rând își ia singur culoarea
SPINNER = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
PROGRESS = re.compile(r"(.+?)  \[[█░]+\]  (\d+)/(\d+)  (.*)")  # rândurile scrise de progress() din coop

badge = lambda: ""            # starea lumii, sus în dreapta; o dă meniul
screen, looks = None, {}
panel = None                  # (y, x, înălțime, lățime): panoul din dreapta, cât e pe ecran
repaint = lambda dim=False: None  # desenează din nou ultimul ecran, sub o fereastră mică
cursors = {}                  # {titlu: ultima alegere}
stages, said = {}, collections.deque(maxlen=200)  # ce a spus lucrarea de acum: etapele cu bară și celelalte rânduri
left = threading.Event()      # omul a apăsat Esc la o lucrare pe care o poate lăsa


class Back(Exception):
    """Omul a renunțat (Esc sau un câmp gol): înapoi la ecranul de dinainte."""


class Restart(Exception):
    """Meniul se închide curat, apoi pornește programul dat."""


# ---------------------------------------------------------------- textul

def size(text):
    """Câte coloane ocupă."""
    if text.isascii():
        return len(text)
    return sum(0 if unicodedata.category(c) in ("Mn", "Me", "Cf") else 2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def clean(text):
    text = text.replace("\t", "    ")
    return text if text.isprintable() else "".join(c if c.isprintable() else " " for c in text)


def cut(text, room):
    text = clean(text)
    if size(text) <= room:
        return text
    while text and size(text) > room - 1:
        text = text[:-1]
    return text + "…" if room > 0 else ""


def wrap(text, room):
    """Rândurile unui text, cu aliniere sub semnul din față."""
    text, room = clean(text).rstrip(), max(4, room)
    if size(text) <= room:
        return [text]
    lead = re.match(r"\s*(?:[●○✓✗!-] )?", text)[0][:room // 2]
    hang = " " * size(lead)
    lines, line, empty = [], lead, True
    for word in text[len(lead):].split():
        if not empty and size(line) + 1 + size(word) > room:
            lines.append(line)
            line, empty = hang, True
        while empty and size(line) + size(word) > room:  # un cuvânt mai lung decât rândul, de exemplu o cale
            fits = next(k for k in range(len(word), 0, -1) if k == 1 or size(line) + size(word[:k]) <= room)
            lines.append(line + word[:fits])
            line, word = hang, word[fits:]
        line, empty = line + ("" if empty else " ") + word, False
    return [*lines, line]


# ---------------------------------------------------------------- desenul

def colors():
    """Culorile au contrast și pe fundal închis, și pe cel deschis. Fără culori rămân semnele, îngroșatul și rândul inversat."""
    bold, plain = curses.A_BOLD, curses.A_NORMAL
    looks.update({"": plain, "frame": plain, "head": bold, "good": bold, "bad": bold, "dim": plain, "sel": curses.A_REVERSE | bold})
    if not curses.has_colors():
        return
    with contextlib.suppress(curses.error):
        curses.use_default_colors()  # și fără culori: altfel fundalul terminalului devine negru
        if os.environ.get("NO_COLOR"):
            return
        rich = curses.COLORS >= 256
        for number, (name, ink, paper) in enumerate((("frame", 136, -1), ("head", 136, -1), ("good", 28, -1), ("bad", 160, -1), ("dim", 243, -1),
                                                     ("sel", 231, 88)) if rich else (("good", 2, -1), ("bad", 1, -1)), 1):
            curses.init_pair(number, ink, paper)
            looks[name] = curses.color_pair(number) | (bold if name in ("head", "good", "bad", "sel") else plain)


def put(y, x, text, room, look="", fill=False):
    """Un text tăiat la `room` coloane; cu `fill`, restul rândului se umple cu spații."""
    height, width = screen.getmaxyx()
    room = min(room, width - x)
    if 0 <= y < height and x >= 0 and room > 0:
        with contextlib.suppress(curses.error):  # colțul din dreapta jos: curses scrie, apoi se plânge
            text = cut(text, room)
            screen.addstr(y, x, text + " " * (room - size(text) if fill else 0), looks[look])


def write(y, x, text, room, look=""):
    """Un rând de text: „# ” face un titlu, iar semnul din față își ia culoarea."""
    if text.startswith("#"):
        return put(y, x, text.lstrip("#").strip(), room, look or "head")
    put(y, x, text, room, look)
    body = text.lstrip()
    if not look and body[:1] in MARKS and body[1:2] in ("", " "):
        put(y, x + len(text) - len(body), body[0], 1, MARKS[body[0]])


def rule(y, x, width, ends, title="", look="frame"):
    put(y, x, ends[0] + "─" * (width - 2) + ends[1], width, look)
    if title:
        put(y, x + 2, f" {cut(title, width - 6)} ", width - 4, "bad" if look == "bad" else "head")


def box(y, x, height, width, title="", look="frame"):
    rule(y, x, width, "╭╮", title, look)
    for row in range(y + 1, y + height - 1):
        put(row, x, "│" + " " * (width - 2) + "│", width)
        put(row, x, "│", 1, look)
        put(row, x + width - 1, "│", 1, look)
    rule(y + height - 1, x, width, "╰╯", "", look)


def area():
    """(y, x, înălțime, lățime): locul meniului pe ecran, sau None dacă fereastra e prea mică."""
    height, width = screen.getmaxyx()
    if width < SMALLEST[0] or height < SMALLEST[1]:
        put(0, 0, tr("Mărește fereastra."), width)
        return None
    tall, wide = min(height, TALLEST), min(width, WIDEST)
    return (height - tall) // 2, (width - wide) // 2, tall, wide


def header(y, x, width, title, state):
    name = title if title.startswith(BRAND) or width < TWO_PANELS else f"{BRAND} › {title}"
    room = width - 4 if not state else max(width - 5 - size(state), width // 2)
    put(y, x, " ⚔  ", 4, "frame")
    put(y, x + 4, name, room - 1, "head")
    if state:
        spare = width - 4 - min(size(clean(name)), room - 1) - 2
        write(y, x + width - min(size(state), spare) - 1, cut(state, spare), spare)


def keys(y, x, width, *pairs):
    """Rândul de jos: tasta îngroșată, apoi ce face."""
    at = x + 1
    for key, meaning in pairs:
        if at + size(key) + 1 + size(meaning) > x + width:
            break
        put(y, at, key, width, "head")
        put(y, at + size(key) + 1, meaning, width, "dim")
        at += size(key) + size(meaning) + 4


def paragraph(lines, room):
    return [part for line in lines for part in (wrap(line, room) if line else [""])]


# ---------------------------------------------------------------- tastele

NAMES = {"\n": "enter", "\r": "enter", "\x1b": "esc", "\x03": "esc", "\x7f": "back", "\b": "back", "\x15": "clear"}
CODES = {"KEY_ENTER": "enter", "KEY_BACKSPACE": "back", "KEY_DC": "delete", "KEY_UP": "up", "KEY_DOWN": "down", "KEY_LEFT": "left", "KEY_RIGHT": "right",
         "KEY_HOME": "home", "KEY_END": "end", "KEY_PPAGE": "pageup", "KEY_NPAGE": "pagedown"}
CODES = {getattr(curses, name): word for name, word in CODES.items()}


def press(wait=1000):
    """O tastă: un cuvânt pentru cele speciale, semnul ei pentru restul, None când a trecut timpul."""
    screen.refresh()
    screen.timeout(wait)
    try:
        key = screen.get_wch()
    except curses.error:
        return None
    word = CODES.get(key) if isinstance(key, int) else NAMES.get(key, key if key.isprintable() else None)
    if not word:  # altă mărime a ferestrei (sau Ctrl+L): totul se desenează din nou, de la zero
        screen.clearok(True)
    return word or "resize"


# ---------------------------------------------------------------- lista

def pick(title, status, items, start=None, back=None):
    """Un ecran cu o listă. status() și items() se citesc din nou în fiecare secundă; items() dă (cheie, text) sau (cheie, text, explicație),
    explicația fiind un text sau mai multe rânduri. Cheia None e un titlu de grup. În dreapta stau rândurile din status() și explicația
    rândului ales. Întoarce cheia sau None."""
    global repaint
    data = {}

    def read():
        data.update(rows=items(), lines=status(), state=badge())
        data["keys"] = [row[0] for row in data["rows"] if row[0] is not None]

    def draw(dim=False):
        global panel
        panel = None
        screen.erase()
        if not (place := area()):
            return
        y, x, height, width = place
        two = width >= TWO_PANELS
        header(y, x, width, title, data["state"] if not two or not title.startswith(BRAND) else "")
        rows, number, shown = data["rows"], 0, []  # shown: (text, cheie sau None)
        for key, text, *_ in rows:
            if key is None:
                shown += [("", None), ("# " + text, None)] if shown else [("# " + text, None)]
            else:
                number += 1
                shown.append((f"{number if number < 10 else ' '}  {text}", key))
        extra = next((row[2] for row in rows if len(row) > 2 and row[0] == chosen and chosen is not None), [])
        extra = [extra] if isinstance(extra, str) else list(extra)
        longest = max((size(text) for text, _ in shown), default=0) + 5
        if two:
            side = min(max(longest, 28), (width - 3) * (6 if extra or data["lines"] else 9) // 10)
            room, top_row = height - 4, y + 2
            box(y + 1, x, height - 2, width)
            rule(y + 1, x + side + 1, 2, "┬─")
            rule(y + height - 2, x + side + 1, 2, "┴─")
            for row in range(room):
                put(top_row + row, x + side + 1, "│", 1, "frame")
            panel = top_row, x + side + 3, room, width - side - 5
        else:
            side = width - 2
            below = paragraph([*extra, *([""] if extra and data["lines"] else []), *data["lines"]], width - 2)
            room = max(1, height - 4 - min(len(below), max(2, (height - 4) // 3)))
            room, top_row = min(room, len(shown)), y + 1
            rule(top_row + room, x, width, "──")
            for row, text in enumerate(below[:height - room - 3]):
                write(top_row + room + 1 + row, x + 1, text, width - 2)
        if len(shown) > room:
            shown = [row for row in shown if row[0]]
        at = next((k for k, (_, key) in enumerate(shown) if key == chosen and key is not None), 0)
        data["top"] = top = max(min(data.get("top", 0), at if at > 1 else 0, max(0, len(shown) - room)), at - room + 1)
        data["page"] = max(1, room - 1)
        for row, (text, key) in enumerate(shown[top:top + room]):
            if key is not None and key == chosen and not dim:
                put(top_row + row, x + 1, " › " + text, side, "sel", True)
            elif key is None:
                write(top_row + row, x + 3, text, side - 3)
            else:
                write(top_row + row, x + 4, text, side - 4, "dim" if dim else "")
                mark = text[3:4]
                if mark in MARKS and not dim:
                    put(top_row + row, x + 7, mark, 1, MARKS[mark])
        for more, row in ((top > 0, 0), (top + room < len(shown), room - 1)):
            if more:
                put(top_row + row, x + side, "↑" if not row else "↓", 1, "head")
        if two and not dim:
            py, px, tall, wide = panel
            whole = next((row[1] for row in rows if row[0] == chosen and size(row[1]) + 7 > side), None)
            first = paragraph(data["lines"], wide)
            last = paragraph([*(["# " + whole] if whole else []), *extra], wide)
            space = max(0, tall - len(last) - 1) if last else tall
            if len(first) > space:
                first = [*first[:space - 1], "…"] if space else []
            block = [*first, *(["─" * wide] if first and last else []), *last]
            for row, text in enumerate(block[:tall]):
                write(py + row, px, text, wide, "frame" if first and row == len(first) else "")
        keys(y + height - 1, x, width, *([] if dim else [("↑↓", tr("alege")), ("Enter", tr("deschide")), ("q", back or tr("înapoi")), ("1-9", tr("direct"))]))

    read()
    chosen = start if start in data["keys"] else cursors.get(title)
    key = "resize"
    while True:
        if key is None:  # a trecut o secundă
            read()
        if chosen not in data["keys"]:
            chosen = next(iter(data["keys"]), None)
        repaint = draw
        draw()
        key = press()
        if key in ("q", "esc", "left", "back"):
            return None
        known = data["keys"]
        if not known or key is None:
            continue
        at = known.index(chosen)
        if key in ("down", "j", "up", "k"):
            chosen = known[(at + (1 if key in ("down", "j") else -1)) % len(known)]
        elif key in ("home", "g", "end", "G"):
            chosen = known[0 if key in ("home", "g") else -1]
        elif key in ("pageup", "pagedown"):
            step = data.get("page", 5)
            chosen = known[max(0, min(len(known) - 1, at + (step if key == "pagedown" else -step)))]
        elif key in ("enter", "right") or key in "123456789" and int(key) <= len(known):
            chosen = cursors[title] = chosen if key in ("enter", "right") else known[int(key) - 1]
            return chosen


# ---------------------------------------------------------------- ferestrele mici

def window(title, body, look="frame", least=44):
    """O fereastră în mijloc, peste ultimul ecran. Întoarce (y, x, câte rânduri de text încap, lățimea textului)."""
    repaint()
    height, width = screen.getmaxyx()
    wide = min(width, 76, max(least, size(title) + 8, *(size(line) + 6 for line in body)))
    tall = min(height, len(body) + 2)
    y, x = (height - tall) // 2, (width - wide) // 2
    box(y, x, tall, wide, title, look)
    return y + 1, x + 3, tall - 2, wide - 6


def text_room():
    return max(8, min(screen.getmaxyx()[1], 76) - 6)


def dialog(title, lines=(), options=None, danger=False):
    """Un mesaj sau o întrebare. Prima variantă e cea aleasă la început, deci la o ștergere e „Nu”. Întoarce cheia sau None (Esc)."""
    options, at, top = options or [("ok", tr("Bine"))], 0, 0
    while True:
        heads = wrap(title, text_room() - 2)  # o întrebare lungă nu încape pe ramă
        text = paragraph([*(heads if len(heads) > 1 else []), *([""] if len(heads) > 1 and lines else []), *lines], text_room())
        rows = max(1, screen.getmaxyx()[0] - len(options) - 5)
        top = max(0, min(top, len(text) - rows))
        seen = text[top:top + rows]
        hint = tr("PgUp/PgDn: restul textului") if len(text) > rows else ""
        body = [*seen, hint, *(f"   {label}" for _, label in options)]
        y, x, room, wide = window(heads[0] if len(heads) == 1 else BRAND, body, "bad" if danger else "frame")
        for row, line in enumerate(seen[:room]):
            write(y + row, x, line, wide)
        put(y + len(seen), x, hint, wide, "dim")
        for row, (_, label) in enumerate(options, len(seen) + 1):
            chosen = row - len(seen) - 1 == at
            put(y + row, x, (" › " if chosen else "   ") + label, wide, "sel" if chosen else "", True)
        key = press()
        if key in ("esc", "q", "left", "back"):
            return None
        if key in ("up", "down", "k", "j"):
            at = (at + (1 if key in ("down", "j") else -1)) % len(options)
        elif key in ("pageup", "pagedown"):
            top += rows if key == "pagedown" else -rows
        elif key in ("enter", "right"):
            return options[at][0]
        elif key and key in "123456789" and int(key) <= len(options):
            return options[int(key) - 1][0]


def ask(question, default="", check=None, lines=()):
    """Un rând scris de om. check(text) întoarce ce e greșit sau None; greșeala apare pe loc, iar textul rămâne. Esc sau un câmp gol: Back."""
    text, at, wrong = default, len(default), ""
    while True:
        above = paragraph(lines, text_room())
        body = [*above, *([""] if above else []), " " * text_room(), *(["", *wrap("✗ " + wrong, text_room())] if wrong else [""]), ""]
        y, x, room, wide = window(question, body)
        row = len(above) + bool(above)
        for k, line in enumerate(body[:room]):
            write(y + k, x, line, wide)
        begin = 0
        while size(text[begin:at]) > wide - 3:  # câmpul se derulează după cursor
            begin += 1
        put(y + row, x, "› ", 2, "head")
        put(y + row, x + 2, text[begin:], wide - 2, fill=True)
        keys(y + len(body) - 1, x - 1, wide + 1, ("Enter", tr("gata")), ("Esc", tr("renunță")), ("Ctrl+U", tr("golește")))
        with contextlib.suppress(curses.error):
            curses.curs_set(1)
        with contextlib.suppress(curses.error):
            screen.move(y + row, x + 2 + size(text[begin:at]))
        try:
            key = press()
        finally:
            with contextlib.suppress(curses.error):
                curses.curs_set(0)
        if key == "esc":
            raise Back
        if key == "enter":
            if not text.strip():
                raise Back
            if not (wrong := check and check(text.strip()) or ""):
                return text.strip()
        elif key == "back":
            text, at = text[:max(0, at - 1)] + text[at:], max(0, at - 1)
        elif key == "delete":
            text = text[:at] + text[at + 1:]
        elif key == "clear":
            text, at = "", 0
        elif key in ("left", "right"):
            at = max(0, min(len(text), at + (1 if key == "right" else -1)))
        elif key in ("home", "end"):
            at = 0 if key == "home" else len(text)
        elif key and len(key) == 1:
            text, at = text[:at] + key + text[at:], at + 1


# ---------------------------------------------------------------- progresul

class Listener:
    """Ține locul lui stdout: rândurile scrise de lansator ajung în fereastra de progres."""
    encoding, rest = "utf-8", ""

    def write(self, text):
        *lines, self.rest = (self.rest + text).split("\n")
        for line in lines:
            if found := PROGRESS.fullmatch(line.strip()):
                stages[found[1]] = int(found[2]), int(found[3]), found[4]
            elif line.strip():
                said.append(line.rstrip())
        return len(text)

    def flush(self):
        pass

    def isatty(self):
        return False


def draw_work(title, began, leave):
    repaint(dim=True)
    seconds, turn = int(time.monotonic() - began), SPINNER[int(time.monotonic() * 10) % len(SPINNER)]
    height, width = screen.getmaxyx()
    if panel:
        y, x, tall, wide = panel
    else:
        tall, wide = min(height, 14) - 2, min(width, 76) - 4
        y, x = (height - tall) // 2, (width - wide) // 2
        box(y - 1, x - 2, tall + 2, wide + 4)
    clock = f"{seconds // 60}:{seconds % 60:02}"
    heading = wrap(title, wide - 6)
    rows = [("head", line) for line in heading] + [("", "")]
    for label, (done, total, unit) in list(stages.items()):
        if done >= total:
            rows.append(("", f"✓ {label}"))
            continue
        rows.append(("", f"{turn} {label}  {tr('{done} din {total} {unit}', done=done, total=total, unit=unit)}"))
        rows.append(("bar", done * wide // max(1, total)))
    if all(done >= total for done, total, _ in list(stages.values())):
        rows.append(("", f"{turn} {tr('Lucrez...')}"))
    rows.append(("", ""))
    news = [("dim", line) for text in list(said) for line in wrap(text, wide)]
    spare = tall - len(rows) - (2 if leave else 0)
    rows += news[-spare:] if spare > 0 else []
    for row, (look, text) in enumerate(rows[:tall]):
        if look == "bar":
            put(y + row, x, "━" * text, wide, "head")
            put(y + row, x + text, "─" * (wide - text), wide - text, "dim")
        else:
            write(y + row, x, text, wide, look)
    put(y, x + wide - len(clock), clock, len(clock), "dim")
    if leave:
        keys(y + tall - 1, x - 1, wide + 1, ("Esc", leave))


def work(title, action, *args, leave="", **options):
    """Face o treabă care durează, cu ecranul viu: etapele, timpul trecut și ultimele rânduri scrise de ea. Cu `leave`, Esc ridică
    steagul `left`, iar acțiunea hotărăște ce înseamnă. Ce se întâmplă în ea (rezultat sau excepție) ajunge la cine a chemat-o."""
    stages.clear(), said.clear(), left.clear()
    if not screen:  # fără ecran (în teste)
        return action(*args, **options)
    result = {}

    def run():
        try:
            result["value"] = action(*args, **options)
        except BaseException as error:
            result["error"] = error

    thread, began = threading.Thread(target=run), time.monotonic()
    thread.start()
    thread.join(0.15)  # treburile scurte nu clipesc pe ecran
    try:
        while thread.is_alive():
            draw_work(title, began, leave)
            if press(100) == "esc" and leave:
                left.set()
    except BaseException:
        left.set()
        raise
    if "error" in result:
        raise result["error"]
    return result["value"]


# ---------------------------------------------------------------- textele lungi

def view(title, source, end=False):
    """Un text care se derulează. source() se citește în fiecare secundă; cine e la capăt rămâne la capăt, deci un jurnal curge."""
    global repaint
    state = {"lines": source(), "top": 0, "wide": 0, "text": [], "end": end, "badge": badge()}

    def draw(dim=False):
        global panel
        panel = None
        screen.erase()
        if not (place := area()):
            return
        y, x, height, width = place
        header(y, x, width, title, state["badge"])
        box(y + 1, x, height - 2, width)
        if state["wide"] != width or state["fresh"]:
            state.update(text=paragraph(state["lines"], width - 4), wide=width, fresh=False)
        text, room = state["text"], height - 4
        last = max(0, len(text) - room)
        state["top"] = last if state["end"] else max(0, min(state["top"], last))
        state["room"] = room
        for row, line in enumerate(text[state["top"]:state["top"] + room]):
            write(y + 2 + row, x + 2, line, width - 4)
        where = f" {min(len(text), state['top'] + room)}/{len(text)} "
        put(y + height - 2, x + width - len(where) - 2, where, len(where), "dim")
        keys(y + height - 1, x, width, ("q", tr("înapoi")), ("↑↓ PgUp PgDn", tr("derulează")), ("/", tr("caută")), ("n", tr("următorul")))

    state["fresh"], wanted, key = True, "", "resize"
    while True:
        if key is None and (new := source()) != state["lines"]:
            state.update(lines=new, fresh=True)
        repaint = draw
        draw()
        key = press()
        page = state.get("room", 10) - 1
        steps = {"up": -1, "k": -1, "down": 1, "j": 1, "enter": 1, "pageup": -page, "pagedown": page, " ": page, "home": -10 ** 9, "g": -10 ** 9,
                 "end": 10 ** 9, "G": 10 ** 9}
        if key in ("q", "esc", "left", "back"):
            return
        if key in steps:
            state["top"] += steps[key]
            state["end"] = steps[key] > 0 and state["top"] >= len(state["text"]) - state.get("room", 10)
        elif key in ("/", "n"):
            with contextlib.suppress(Back):
                wanted = wanted if key == "n" and wanted else ask(tr("Ce cauți în text?"), wanted)
                order = [*range(state["top"] + 1, len(state["text"])), *range(0, state["top"] + 1)]
                found = next((k for k in order if wanted.lower() in state["text"][k].lower()), None)
                if found is None:
                    dialog(tr("Nu am găsit „{text}”.", text=wanted))
                else:
                    state.update(top=found, end=False)


# ---------------------------------------------------------------- ecranul

def session(action):
    """Rulează meniul pe tot ecranul și lasă terminalul cum era, orice s-ar întâmpla."""
    global screen

    def inside(window):
        global screen
        screen = window
        curses.raw()  # Ctrl+C e o tastă ca oricare: nu întrerupe o copiere la jumătate
        with contextlib.suppress(curses.error):
            curses.curs_set(0)
        colors()
        return action()

    def ended(*_):
        raise SystemExit(143)

    with contextlib.suppress(AttributeError):
        curses.set_escdelay(25)
    streams, errors, nowhere = (sys.stdout, sys.stderr), os.dup(2), os.open(os.devnull, os.O_WRONLY)
    before = signal.signal(signal.SIGTERM, ended)
    os.dup2(nowhere, 2)
    sys.stdout = sys.stderr = Listener()
    try:
        return curses.wrapper(inside)
    finally:
        screen = None
        sys.stdout, sys.stderr = streams
        os.dup2(errors, 2)
        os.close(errors), os.close(nowhere)
        signal.signal(signal.SIGTERM, before)
