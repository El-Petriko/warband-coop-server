#!/usr/bin/env python3
"""UDP relay that makes a local connection behave like a distant one: fixed delay and random loss, in both directions.
usage: relay.py [--listen 127.0.0.1] [--to 127.0.0.1] [--shift 20] [--delay 80] [--loss 1] [--seed N] [--stats FILE] PORT...
Listens on every PORT and passes packets to PORT+shift, and the answers back. --delay is milliseconds one way, --loss is percent.
Stops on SIGTERM or Ctrl+C; then writes, for every port, how many packets passed and were lost each way (JSON)."""
import argparse, collections, contextlib, json, random, selectors, signal, socket, sys, time

MAX_WAITING = 200_000   # packets kept in memory while they wait; far above what two players send


def udp(address=None):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 << 20)
    s.setblocking(False)
    if address:
        s.bind(address)
    return s


def run(options):
    chance, delay = random.Random(options.seed), options.delay / 1000
    ready, waiting = selectors.DefaultSelector(), collections.deque()  # constant delay, so the order of arrival is the order of sending
    stats = {port: dict(clients=0, up=0, up_lost=0, down=0, down_lost=0) for port in options.ports}
    for port in options.ports:
        ready.register(udp((options.listen, port)), selectors.EVENT_READ, (port, None, {}))
    print("relay ready", flush=True)

    def stop(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, signal.default_int_handler)  # a script starts background jobs with SIGINT ignored
    try:
        while True:
            wait = max(0, waiting[0][0] - time.monotonic()) if waiting else None
            for key, _ in ready.select(wait):
                port, client, flows = key.data
                way = "up" if client is None else "down"
                for _ in range(256):
                    try:
                        data, sender = key.fileobj.recvfrom(65535)
                    except BlockingIOError:
                        break
                    except ConnectionRefusedError:  # nobody listens on the server port right now
                        continue
                    if client is None:
                        if sender not in flows:
                            # ponytail: one socket per client address, never closed; fine for a test, not for a public relay
                            flows[sender] = udp()
                            flows[sender].connect((options.to, port + options.shift))
                            ready.register(flows[sender], selectors.EVENT_READ, (port, (key.fileobj, sender), None))
                            stats[port]["clients"] += 1
                        target = (flows[sender], None)
                    else:
                        target = client
                    if chance.random() * 100 < options.loss or len(waiting) >= MAX_WAITING:
                        stats[port][way + "_lost"] += 1
                    else:
                        waiting.append((time.monotonic() + delay, data, *target, port, way))
            now = time.monotonic()
            while waiting and waiting[0][0] <= now:
                _, data, out, address, port, way = waiting.popleft()
                with contextlib.suppress(OSError):  # refused or buffer full: the packet is gone, as on a real network
                    out.sendto(data, address) if address else out.send(data)
                    stats[port][way] += 1
    except KeyboardInterrupt:
        pass
    text = json.dumps(stats)
    if options.stats:
        with open(options.stats, "w") as file:
            file.write(text)
    print(text, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--listen", default="127.0.0.1")
    parser.add_argument("--to", default="127.0.0.1")
    parser.add_argument("--shift", type=int, default=20)
    parser.add_argument("--delay", type=float, default=80)
    parser.add_argument("--loss", type=float, default=1)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--stats")
    parser.add_argument("ports", type=int, nargs="+", metavar="PORT")
    options = parser.parse_args()
    if not (0 <= options.loss <= 100 and options.delay >= 0) or {p + options.shift for p in options.ports} & set(options.ports):
        parser.error("loss is 0-100, delay is not negative, and the ports must not overlap the shifted ones")
    run(options)


if __name__ == "__main__":
    sys.exit(main())
