#!/usr/bin/env python3
"""Măsoară campania coop cât se joacă: procesor pe proces și pe fir, memorie, placa video, o dată pe secundă.

Doar citește /proc și nvidia-smi. Nu cere sudo și nu pornește, nu oprește și nu atinge jocul.
Pornit înaintea jocului, îl așteaptă. Ctrl+C îl oprește și afișează rezumatul.
100% procesor = un nucleu întreg."""
import argparse, csv, os, re, shutil, signal, subprocess, sys, threading, time
from pathlib import Path

HZ = os.sysconf("SC_CLK_TCK")
MARK = b"COOP_SESSION="  # pusă de launcher/coop tuturor proceselor lui
GPU = ("utilization.gpu", "memory.used", "clocks.sm", "power.draw", "temperature.gpu")
FIELDS = ("ora", "tip", "nume", "pid", "tid", "cpu", "ram_mb", "swap_mb", "gpu", "gpu_mem_mb", "gpu_mhz", "gpu_w", "gpu_c")


def stat(path):
    """(numele, momentul pornirii, tactele de procesor) din /proc/.../stat; numele poate conține spații și paranteze."""
    text = Path(path).read_text(errors="replace")
    fields = text[text.rindex(")") + 2:].split()
    return text[text.index("(") + 1:text.rindex(")")], fields[19], int(fields[11]) + int(fields[12])


def role(pid):
    words = [w.decode(errors="replace") for w in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0") if w]
    line, first = " ".join(words), re.split(r"[/\\]", words[0])[-1] if words else ""
    if battle := re.search(r"battle_config_(\d+)\.ini", line):
        name = f"lupta_{battle[1]}"
    elif "server_config.ini" in line:
        name = "campanie"
    elif "client\\rgl_config.ini" in line:
        name = "client"
    else:
        return first or stat(f"/proc/{pid}/stat")[0]
    return name if "mb_warband" in first or "wine" in first else f"{name}:{first}"


def session():
    for folder in Path("/proc").glob("[0-9]*"):
        try:
            if any(entry.startswith(MARK) for entry in (folder / "environ").read_bytes().split(b"\0")):
                yield int(folder.name)
        except OSError:
            pass  # s-a închis între timp sau e al altui utilizator


def memory(pid):
    """RAM și swap în MB."""
    found = dict(re.findall(r"(VmRSS|VmSwap):\s+(\d+)", Path(f"/proc/{pid}/status").read_text()))
    return int(found.get("VmRSS", 0)) / 1024, int(found.get("VmSwap", 0)) / 1024


def machine():
    cpu = [int(x) for x in Path("/proc/stat").read_text().split("\n", 1)[0].split()[1:9]]
    mem = {k: int(v) / 1024 for k, v in re.findall(r"(\w+):\s+(\d+)", Path("/proc/meminfo").read_text())}
    return sum(cpu) - cpu[3] - cpu[4], mem["MemTotal"] - mem["MemAvailable"], mem["SwapTotal"] - mem["SwapFree"]


class Gpu:
    """Un singur nvidia-smi pornit tot timpul; mai ieftin decât unul nou la fiecare secundă."""

    def __init__(self):
        self.last, self.process = None, None
        if shutil.which("nvidia-smi"):
            self.process = subprocess.Popen(["nvidia-smi", "--query-gpu=" + ",".join(GPU), "--format=csv,noheader,nounits", "-l", "1"],
                                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, start_new_session=True)
            threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        for line in self.process.stdout:
            values = [v.strip() for v in line.split(",")]
            if len(values) == len(GPU):
                self.last = values

    def stop(self):
        if self.process:
            self.process.terminate()
            self.process.wait()


def percentile(values, share):
    values = sorted(values)
    return values[min(len(values) - 1, int(len(values) * share))]


def summary(rows, seconds):
    if not rows:
        return "Nicio măsurătoare."
    out = [f"{seconds:.0f} secunde măsurate. 100% = un nucleu; calculatorul are {os.cpu_count()}.", "",
           f"{'proces':<26}{'pid':>8}{'CPU mediu':>11}{'95%':>7}{'maxim':>7}{'RAM+swap MB: început':>22}{'sfârșit':>9}{'maxim':>8}"]
    groups, threads, gpu = {}, {}, []
    for row in rows:
        if row["tip"] == "fir":
            threads.setdefault((row["pid"], row["tid"]), []).append(row)
        elif row["tip"] == "placa":
            gpu.append(row)
        else:
            groups.setdefault((row["nume"], row["pid"]), []).append(row)
    for (name, pid), own in sorted(groups.items(), key=lambda g: -sum(r["cpu"] for r in g[1])):
        cpu, mem = [r["cpu"] for r in own], [r["ram_mb"] + r["swap_mb"] for r in own]
        out.append(f"{name[:25]:<26}{pid:>8}{sum(cpu) / len(cpu):>11.1f}{percentile(cpu, .95):>7.0f}{max(cpu):>7.0f}{mem[0]:>22.0f}{mem[-1]:>9.0f}{max(mem):>8.0f}")
    out += ["", "Firele cele mai ocupate (media cât a rulat procesul):"]
    length = {pid: len(own) for (_, pid), own in groups.items()}
    busy = sorted(((sum(r["cpu"] for r in own) / length[pid], max(r["cpu"] for r in own), own[0]) for (pid, _), own in threads.items()),
                  key=lambda t: -t[0])
    out += [f"  {mean:>5.1f}%  maxim {top:>4.0f}%  {row['nume']} (pid {row['pid']}, fir {row['tid']})" for mean, top, row in busy[:12]]
    if gpu:
        def numbers(key):
            return [float(r[key]) for r in gpu if re.fullmatch(r"[\d.]+", r[key])] or [0]
        load, mem = numbers("gpu"), numbers("gpu_mem_mb")
        out += ["", f"Placa video: folosită {sum(load) / len(load):.0f}% în medie, 95% din timp sub {percentile(load, .95):.0f}%; memorie {mem[0]:.0f} -> {mem[-1]:.0f} MB, "
                    f"maxim {max(mem):.0f}; cel mult {max(numbers('gpu_c')):.0f} °C."]
    else:
        out += ["", "Placa video: nvidia-smi nu a răspuns."]
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pid", type=int, action="append", help="măsoară procesul acesta, nu jocul (se poate repeta)")
    parser.add_argument("--seconds", type=float, help="se oprește singur după atâtea secunde de măsurat")
    parser.add_argument("--out", type=Path, default=Path.home() / "warband-perf", help="folderul rezultatelor (implicit ~/warband-perf)")
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    args.out.mkdir(parents=True, exist_ok=True)
    base = args.out / time.strftime("perf-%Y%m%d-%H%M%S")
    rows, before, old_cpu, began, last = [], {}, None, None, None
    names, waiting, gpu = {}, False, Gpu()
    with open(f"{base}.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, FIELDS, restval="")
        writer.writeheader()
        try:
            while True:
                turn = time.monotonic()
                pids, new, batch, clock = args.pid or list(session()), {}, [], time.strftime("%H:%M:%S")
                busy, used, swap = machine()
                now = time.monotonic()
                step = now - last if last else None
                for pid in pids:
                    try:
                        _, start, ticks = stat(f"/proc/{pid}/stat")
                        # Un proces abia pornit își schimbă linia de comandă (sh, wine, joc), deci numele se recitește o vreme.
                        if (pid, start) not in names or names[pid, start][1] < 15:
                            names[pid, start] = (role(pid), names.get((pid, start), ("", 0))[1] + 1)
                        name = names[pid, start][0]
                        ram, swapped = memory(pid)
                        new[pid, start, 0] = ticks
                        for task in Path(f"/proc/{pid}/task").iterdir():
                            try:
                                thread, born, spent = stat(task / "stat")
                            except OSError:
                                continue
                            new[pid, born, int(task.name)] = spent
                            if (delta := spent - before.get((pid, born, int(task.name)), spent)) and step:
                                batch.append({"tip": "fir", "nume": f"{name}/{thread}", "pid": pid, "tid": int(task.name), "cpu": round(delta / HZ / step * 100, 1)})
                        if (pid, start, 0) in before:
                            batch.append({"tip": "proces", "nume": name, "pid": pid, "cpu": round((ticks - before[pid, start, 0]) / HZ / step * 100, 1),
                                          "ram_mb": round(ram, 1), "swap_mb": round(swapped, 1)})
                    except (OSError, ValueError):
                        continue  # s-a închis chiar acum
                if new and began is None:
                    began = now
                    print(f"Măsor {len(pids)} procese. Ctrl+C la sfârșit.", flush=True)
                if not new and began is None and not args.pid and not waiting:
                    waiting = True
                    print("Aștept jocul (pornește-l cu `coop host`)...", flush=True)
                if new and old_cpu is not None and step:
                    batch.append({"tip": "calculator", "nume": "tot calculatorul", "pid": 0, "cpu": round((busy - old_cpu) / HZ / step * 100, 1),
                                  "ram_mb": round(used, 1), "swap_mb": round(swap, 1)})
                    if gpu.last:
                        batch.append({"tip": "placa", "nume": "placa video", **dict(zip(FIELDS[8:], gpu.last))})
                for row in batch:
                    writer.writerow({"ora": clock, **row})
                file.flush()
                rows += batch
                before, old_cpu, last = new, busy, now
                if began is not None and (not new or args.seconds and now - began >= args.seconds):
                    break  # jocul s-a închis sau a trecut timpul cerut
                time.sleep(max(0, 1 - (time.monotonic() - turn)))
        except KeyboardInterrupt:
            pass
        finally:
            gpu.stop()
    text = summary(rows, (last - began) if began else 0)
    Path(f"{base}.txt").write_text(text + "\n", encoding="utf-8")
    print(f"\n{text}\n\nRezultate: {base}.txt și {base}.csv")
    return 0 if rows else 1


if __name__ == "__main__":
    sys.exit(main())
