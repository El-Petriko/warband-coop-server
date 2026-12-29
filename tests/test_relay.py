#!/usr/bin/env python3
"""Tests of tools/relay.py with false traffic: delay, loss, several ports and clients, both directions. Never uses UDP 7240-7269."""
import json, random, signal, socket, statistics, subprocess, sys, tempfile, threading, time, unittest
from pathlib import Path

RELAY = Path(__file__).resolve().parent.parent / "tools/relay.py"
SHIFT = 20


def bound(port=0):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 << 20)
    s.settimeout(1.5)
    s.bind(("127.0.0.1", port))
    return s


class RelayTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.stats = Path(folder.name) / "stats"
        while True:  # three server ports, like the map and two battles, and their relay ports
            base = random.randrange(20000, 30000)
            self.ports, self.servers = [base, base + 1, base + 3], []
            try:
                for port in self.ports:
                    self.servers.append(bound(port + SHIFT))
                    bound(port).close()
                break
            except OSError:
                for s in self.servers:
                    s.close()
        for s in self.servers:
            self.addCleanup(s.close)

    def relay(self, **options):
        args = [f"--{name}={value}" for name, value in {"shift": SHIFT, "seed": 7, "stats": self.stats, **options}.items()]
        # SIGINT ignored, as for a background job of a script
        process = subprocess.Popen([sys.executable, RELAY, *args, *map(str, self.ports)], stdout=subprocess.PIPE, text=True,
                                   preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_IGN))
        self.addCleanup(process.stdout.close)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        self.assertEqual(process.stdout.readline(), "relay ready\n")
        return process

    def finish(self, process, how=signal.SIGTERM):
        time.sleep(0.05)  # the relay sends a packet first and counts it then
        process.send_signal(how)
        self.assertEqual(process.wait(5), 0)
        return {int(port): value for port, value in json.loads(self.stats.read_text()).items()}

    def client(self):
        s = bound()
        self.addCleanup(s.close)
        return s

    def test_every_port_keeps_bytes_and_clients_apart(self):
        process, seen = self.relay(delay=1, loss=0), set()
        clients = [self.client(), self.client()]
        payloads = [b"", b"\x00\xff" * 700, random.Random(1).randbytes(9000)]
        for port, server in zip(self.ports, self.servers):
            for number, client in enumerate(clients):
                for payload in payloads:
                    client.sendto(payload, ("127.0.0.1", port))
                    data, address = server.recvfrom(65535)
                    self.assertEqual(data, payload)
                    server.sendto(bytes([number]) + payload[::-1], address)
                    self.assertEqual(client.recvfrom(65535), (bytes([number]) + payload[::-1], ("127.0.0.1", port)))
                seen.add((port, address))
        self.assertEqual(len(seen), 6)  # the server sees each client as another address
        for port, value in self.finish(process).items():
            self.assertEqual(value, dict(clients=2, up=6, up_lost=0, down=6, down_lost=0), port)

    def test_delay_in_each_direction(self):
        process, client = self.relay(delay=80, loss=0), self.client()
        up, down = [], []
        for _ in range(15):
            start = time.monotonic()
            client.sendto(b"x", ("127.0.0.1", self.ports[1]))
            _, address = self.servers[1].recvfrom(10)
            middle = time.monotonic()
            self.servers[1].sendto(b"y", address)
            client.recvfrom(10)
            up.append(middle - start)
            down.append(time.monotonic() - middle)
        for times in (up, down):
            self.assertGreaterEqual(min(times), 0.080)
            self.assertLess(statistics.median(times), 0.100)
        self.finish(process, signal.SIGINT)

    def test_loss_and_order_in_each_direction(self):
        count, process, client = 10000, self.relay(delay=80, loss=1), self.client()
        server, port = self.servers[0], self.ports[0]
        client.sendto(b"hello", ("127.0.0.1", port))
        _, address = server.recvfrom(10)
        for sender, target, receiver, way in ((client, ("127.0.0.1", port), server, "up"), (server, address, client, "down")):
            got = []

            def receive():
                try:
                    while True:
                        got.append(int.from_bytes(receiver.recv(100)[:4], "big"))
                except TimeoutError:
                    pass

            thread = threading.Thread(target=receive)
            thread.start()
            for number in range(count):
                sender.sendto(number.to_bytes(4, "big") + b"." * 60, target)
                if number % 20 == 0:
                    time.sleep(0.002)
            thread.join()
            self.assertEqual(got, sorted(set(got)), way)  # nothing doubled or out of order
            self.assertTrue(0.005 * count < count - len(got) < 0.016 * count, (way, count - len(got)))
            setattr(self, way, len(got))
        value = self.finish(process)[port]
        self.assertEqual((value["up"], value["down"]), (self.up + 1, self.down))
        self.assertEqual((value["up"] + value["up_lost"], value["down"] + value["down_lost"]), (count + 1, count))

    def test_survives_a_server_that_restarts(self):
        process, client = self.relay(delay=5, loss=0), self.client()
        target, port = ("127.0.0.1", self.ports[2]), self.ports[2] + SHIFT
        self.servers[2].close()
        for _ in range(3):
            client.sendto(b"nobody", target)
            time.sleep(0.02)
        server = bound(port)
        self.addCleanup(server.close)
        client.sendto(b"back", target)
        client.sendto(b"back", target)  # the first one may only report the earlier refusal
        self.assertEqual(server.recvfrom(10)[0], b"back")
        self.finish(process)


if __name__ == "__main__":
    unittest.main()
