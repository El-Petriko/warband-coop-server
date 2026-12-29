"""Un terminal xterm mic, pentru testele meniului: pornește un program într-un pty și ține minte ce se vede pe ecran, cu tot cu culori."""
import contextlib, fcntl, os, pty, re, select, struct, subprocess, termios, time, unicodedata

TOKEN = re.compile(r"\x1b\[([?>=]?)([\d;]*)([@-~])|\x1b[()][A-Z0-9]|\x1b[=>78MDEc]|\x1b\][^\x07]*\x07|[\x00-\x1f]|[^\x00-\x1f]")
NUMBERS = {38: 0, 48: 1}


class Terminal:
    def __init__(self, command, env, rows=24, columns=80, term="xterm-256color"):
        self.alternate, self.outside, self.rest, self.unknown = False, "", "", set()
        self.look = self.y = self.x = 0
        self.master, slave = pty.openpty()
        self.name = os.ttyname(slave)
        self.shape(rows, columns)
        self.process = subprocess.Popen(command, env={**env, "TERM": term}, stdin=slave, stdout=slave, stderr=slave, start_new_session=True)
        os.close(slave)

    def shape(self, rows, columns):
        self.rows, self.columns, self.scroll, self.look = rows, columns, (0, rows - 1), (None, None, False, False)
        self.cells = [[(" ", self.look)] * columns for _ in range(rows)]
        self.y = self.x = 0
        fcntl.ioctl(self.master, termios.TIOCSWINSZ, struct.pack("HHHH", rows, columns, 0, 0))

    def resize(self, rows, columns):
        self.read()
        self.shape(rows, columns)
        self.process.send_signal(28)  # SIGWINCH; nucleul îl trimite doar grupului din față

    def read(self, seconds=0.0):
        """Citește ce a venit; așteaptă cel mult atât primul octet."""
        while select.select([self.master], [], [], seconds)[0]:
            try:
                new = os.read(self.master, 65536)
            except OSError:  # programul s-a închis
                return
            if not new:
                return
            self.feed(new)
            seconds = 0.02

    def feed(self, new):
        data = self.rest.encode("utf-8", "surrogateescape") + new
        text = data.decode("utf-8", "surrogateescape")
        cut = re.search(r"\x1b[^@-~]*$|\x1b\[[^@-~]*$|[\udc80-\udcff]{1,3}$", text)  # o secvență sau o literă venită pe jumătate
        self.rest = text[cut.start():] if cut else ""
        for token in TOKEN.finditer(text[:cut.start()] if cut else text):
            self.token(token)

    def token(self, token):
        text, (private, numbers, final) = token[0], token.groups()
        blank = " ", (None, self.look[1], False, False)
        if final:
            values = [int(n or 0) for n in numbers.split(";")]
            n = max(1, values[0])
            line = self.cells[self.y]
            if private:
                if values[0] == 1049:
                    self.alternate = final == "h"
            elif final in "Hf":
                self.y, self.x = min(self.rows, n) - 1, min(self.columns, max(1, values[1] if len(values) > 1 else 1)) - 1
            elif final in "ABCDGd":
                self.y = max(0, min(self.rows - 1, {"A": self.y - n, "B": self.y + n, "d": n - 1}.get(final, self.y)))
                self.x = max(0, min(self.columns - 1, {"C": self.x + n, "D": self.x - n, "G": n - 1}.get(final, self.x)))
            elif final == "J":
                if values[0] == 0:
                    line[self.x:] = [blank] * (self.columns - self.x)
                for y in range(self.y + 1 if values[0] == 0 else 0, self.y if values[0] == 1 else self.rows):
                    self.cells[y] = [blank] * self.columns
                if values[0] == 1:
                    line[:self.x + 1] = [blank] * (self.x + 1)
            elif final == "K":
                begin, end = {0: (self.x, self.columns), 1: (0, self.x + 1), 2: (0, self.columns)}[values[0]]
                line[begin:end] = [blank] * (end - begin)
            elif final == "X":
                line[self.x:self.x + n] = [blank] * min(n, self.columns - self.x)
            elif final == "P":
                self.cells[self.y] = (line[:self.x] + line[self.x + n:] + [blank] * n)[:self.columns]
            elif final == "@":
                self.cells[self.y] = (line[:self.x] + [blank] * n + line[self.x:])[:self.columns]
            elif final in "LMST":
                begin, end = self.y if final in "LM" else self.scroll[0], self.scroll[1] + 1
                part, n = self.cells[begin:end], min(n, end - begin)
                empty = [[blank] * self.columns for _ in range(n)]
                self.cells[begin:end] = empty + part[:-n] if final in "LT" else part[n:] + empty
            elif final == "r":
                self.scroll = n - 1, (values[1] if len(values) > 1 else self.rows) - 1
                self.y = self.x = 0
            elif final == "b":
                for _ in range(n):
                    self.letter(self.last)
            elif final == "m":
                self.color(values)
            elif final not in "hltnc":
                self.unknown.add(text)
        elif text == "\r":
            self.x = 0
        elif text == "\n":
            if self.y == self.scroll[1]:
                self.cells.insert(self.scroll[1] + 1, [blank] * self.columns)
                del self.cells[self.scroll[0]]
            else:
                self.y = min(self.rows - 1, self.y + 1)
        elif text == "\b":
            self.x = max(0, self.x - 1)
        elif text == "\t":
            self.x = min(self.columns - 1, self.x // 8 * 8 + 8)
        elif text == "\x1bM":
            if self.y == self.scroll[0]:
                self.cells.insert(self.scroll[0], [blank] * self.columns)
                del self.cells[self.scroll[1] + 1]
            else:
                self.y -= 1
        elif text >= " ":
            self.letter(text)

    def letter(self, text):
        self.last = text
        if not self.alternate:
            self.outside += text
        wide = 2 if unicodedata.east_asian_width(text) in "WF" else 0 if unicodedata.combining(text) else 1
        if not wide:
            return
        if self.x + wide > self.columns:
            self.x, self.y = 0, min(self.rows - 1, self.y + 1)
        self.cells[self.y][self.x] = text, self.look
        if wide == 2:
            self.cells[self.y][self.x + 1] = "", self.look
        self.x += wide

    def color(self, values):
        ink, paper, bold, reverse = self.look
        while values:
            n = values.pop(0)
            if n in NUMBERS and values[:1] == [5]:
                ink, paper = (values[1], paper) if n == 38 else (ink, values[1])
                del values[:2]
            elif n == 0:
                ink, paper, bold, reverse = None, None, False, False
            elif n in (1, 22):
                bold = n == 1
            elif n in (7, 27):
                reverse = n == 7
            elif 30 <= n <= 39:
                ink = None if n == 39 else n - 30
            elif 40 <= n <= 49:
                paper = None if n == 49 else n - 40
        self.look = ink, paper, bold, reverse

    def text(self):
        return "\n".join("".join(letter for letter, _ in line).rstrip() for line in self.cells)

    def press(self, keys):
        os.write(self.master, keys.encode())

    def see(self, text, seconds=30):
        """Așteaptă până când textul e pe ecran; întoarce ecranul."""
        end = time.monotonic() + seconds
        while text not in self.text():
            if time.monotonic() > end:
                raise AssertionError(f"nu văd {text!r} în:\n{self.text()}")
            self.read(0.1)
        return self.text()

    def gone(self, text, seconds=30):
        end = time.monotonic() + seconds
        while text in self.text():
            if time.monotonic() > end:
                raise AssertionError(f"încă văd {text!r} în:\n{self.text()}")
            self.read(0.1)
        return self.text()

    def close(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()
        with contextlib.suppress(OSError):
            os.close(self.master)
