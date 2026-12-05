#!/usr/bin/env python3
"""Functional test of the RunGames-NG launcher protocol.

The launcher is built with the HOST compiler (HOST_TEST=1) against two dummy
payloads, and run against a fake "ELF loader" listening on 127.0.0.1. It
checks that:

  * both payloads are delivered, byte for byte, one connection each;
  * Kstuff-NG is sent first and BackPork second;
  * there is a pause between the two (>= PAUSE_MS);
  * if the loader is unreachable the launcher fails and sends nothing;
  * if the loader drops connections the launcher neither crashes nor hangs.

This tests the launcher logic only. It does not (and cannot) test the PS5
build or the behaviour of the real payloads.
"""
import hashlib
import os
import pathlib
import random
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAUSE_MS = 500


class FakeLoader:
    """Accepts connections one at a time and records what each one sends."""

    def __init__(self, port: int):
        self.port = port
        self.conns = []  # (data, t_start, t_end)
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", port))
        self.sock.listen(4)
        self.sock.settimeout(0.2)
        self.stop = False
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        while not self.stop:
            try:
                c, _ = self.sock.accept()
            except socket.timeout:
                continue
            t0 = time.monotonic()
            buf = bytearray()
            while True:
                chunk = c.recv(65536)
                if not chunk:
                    break
                buf += chunk
            c.close()
            self.conns.append((bytes(buf), t0, time.monotonic()))

    def close(self):
        self.stop = True
        self.thread.join(timeout=2)
        self.sock.close()


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def build(workdir: pathlib.Path, port: int, tries: int) -> pathlib.Path:
    shutil.copytree(ROOT / "launcher", workdir / "launcher")
    kstuff = workdir / "kstuff.bin"
    backpork = workdir / "backpork.bin"
    rnd = random.Random(1234)
    kstuff.write_bytes(bytes(rnd.getrandbits(8) for _ in range(700_001)))
    backpork.write_bytes(bytes(rnd.getrandbits(8) for _ in range(300_007)))
    exe = workdir / "launcher-host"
    subprocess.run(
        ["make", "-C", str(workdir / "launcher"), "HOST_TEST=1",
         f"KSTUFF_ELF={kstuff}", f"BACKPORK_ELF={backpork}", f"ELF={exe}",
         f"LOADER_PORT={port}", f"PAUSE_MS={PAUSE_MS}",
         f"CONNECT_TRIES={tries}"],
        check=True)
    return exe


def check(cond: bool, msg: str):
    print(("  PASS  " if cond else "  FAIL  ") + msg)
    if not cond:
        raise SystemExit(1)


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        kstuff = None

        print("== normal run ==")
        port = free_port()
        exe = build(tmp, port, tries=3)
        kstuff = (tmp / "kstuff.bin").read_bytes()
        bp = (tmp / "backpork.bin").read_bytes()
        loader = FakeLoader(port)
        r = subprocess.run([str(exe)], capture_output=True, text=True,
                           timeout=60)
        time.sleep(0.3)
        loader.close()
        print(r.stdout.rstrip())
        check(r.returncode == 0, "launcher exits with 0")
        check(len(loader.conns) == 2, "exactly two connections to the loader")
        check(loader.conns[0][0] == kstuff,
              "1st connection carries Kstuff-NG, byte for byte "
              f"({len(kstuff)} bytes, sha256 "
              f"{hashlib.sha256(kstuff).hexdigest()[:12]})")
        check(loader.conns[1][0] == bp,
              "2nd connection carries BackPork, byte for byte "
              f"({len(bp)} bytes, sha256 "
              f"{hashlib.sha256(bp).hexdigest()[:12]})")
        gap_ms = (loader.conns[1][1] - loader.conns[0][2]) * 1000
        check(gap_ms >= PAUSE_MS * 0.9,
              f"pause between payloads >= {PAUSE_MS} ms (measured "
              f"{gap_ms:.0f} ms)")

        print("== loader unreachable ==")
        t0 = time.monotonic()
        r = subprocess.run([str(exe)], capture_output=True, text=True,
                           timeout=60)
        check(r.returncode != 0, "launcher exits with an error")
        check("BackPork not sent" in r.stdout,
              "launcher reports that BackPork was not sent")
        check(time.monotonic() - t0 < 10, "gives up in a bounded time")

        print("== loader closes connections immediately: no crash, no hang ==")

        class RudeLoader(FakeLoader):
            """Accepts connections and closes them without reading."""

            def run(self):
                while not self.stop:
                    try:
                        c, _ = self.sock.accept()
                    except socket.timeout:
                        continue
                    self.conns.append((b"", 0, 0))
                    c.close()

        loader = RudeLoader(port)
        t0 = time.monotonic()
        r = subprocess.run([str(exe)], capture_output=True, text=True,
                           timeout=60)
        loader.close()
        check(r.returncode in (0, 1), "launcher terminates normally (no "
              "crash or signal)")
        check(time.monotonic() - t0 < 30, "launcher does not hang")
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
