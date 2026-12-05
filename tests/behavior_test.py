#!/usr/bin/env python3
"""Behavioural test of the patched BackPork logic (host build, fake kernel).

The patched main.c is compiled on the host together with small stand-ins for
the kernel calls (nmount, unmount, kevent, notifications). The absolute paths
in the code (/mnt/sandbox, /data/homebrew) are redirected into a temporary
directory. patch_game() is then run for a game in four situations and the
source of the unionfs mount is checked:

  1. only /data/homebrew/backports/<TITLE> exists     -> mounted from it
  2. both it and the game's own app0/fakelib exist    -> backport preferred
  3. only the game's own app0/fakelib exists          -> upstream behaviour
  4. neither exists                                   -> nothing is mounted

It also runs the ORIGINAL code through the same harness to prove the harness
sees the difference (original ignores situation 1), and checks that the
patched code never sends a console notification.

This tests the C logic only; it does not test the PS5 build or the real
kernel behaviour.

Usage: behavior_test.py <BackPork-checkout>
"""
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
STUBS = ROOT / "tests" / "stubs"
TITLE = "PPSA00001"
RANDOM_DIR = "rnd123"

HARNESS = r'''
#include <stdint.h>
#include <limits.h>
#include <errno.h>
#include <dirent.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <stdarg.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/sysctl.h>
#include <sys/user.h>
#define sleep(x) 0
#define main bp_main
#include "main_under_test.c"
#undef main

static int notify_calls, nmount_calls;
static char mount_type[64], mount_from[PATH_MAX], mount_to[PATH_MAX];

int sceKernelSendNotificationRequest(int a, notify_request_t *r, size_t n, int f) {
    (void)a; (void)r; (void)n; (void)f; notify_calls++; return 0;
}
int sceKernelGetAppInfo(pid_t pid, app_info_t *info) {
    (void)pid; (void)info; return 0;
}
int nmount(struct iovec *iov, unsigned int niov, int flags) {
    (void)flags; nmount_calls++;
    for (unsigned i = 0; i + 1 < niov; i += 2) {
        const char *k = iov[i].iov_base, *v = iov[i + 1].iov_base;
        if (!strcmp(k, "fstype")) snprintf(mount_type, sizeof mount_type, "%s", v);
        if (!strcmp(k, "from")) snprintf(mount_from, sizeof mount_from, "%s", v);
        if (!strcmp(k, "fspath")) snprintf(mount_to, sizeof mount_to, "%s", v);
    }
    return 0;
}
int unmount(const char *d, int f) { (void)d; (void)f; return 0; }
int sysctl(const int *n, unsigned int nl, void *o, size_t *ol, const void *np, size_t nlen) {
    (void)n; (void)nl; (void)o; (void)ol; (void)np; (void)nlen; return -1;
}
int kqueue(void) { return 3; }
int kevent(int kq, const struct kevent *c, int nc, struct kevent *e, int ne,
           const struct timespec *t) {
    (void)kq; (void)c; (void)nc; (void)t;
    if (ne > 0) { e->fflags = NOTE_EXIT; return 1; }
    return 0;
}

int main(int argc, char **argv) {
    (void)argc;
    patch_game(1234, argv[1]);
    printf("RESULT nmount=%d notify=%d type=%s from=%s to=%s\n",
           nmount_calls, notify_calls, mount_type, mount_from, mount_to);
    return 0;
}
'''


def check(cond: bool, msg: str):
    print(("  PASS  " if cond else "  FAIL  ") + msg)
    if not cond:
        raise SystemExit(1)


def build(src: pathlib.Path, work: pathlib.Path, prefix: str, name: str):
    text = src.read_bytes().decode("utf-8")
    # redirect the absolute paths used by the code into the temp tree
    text = text.replace('"/mnt/sandbox', f'"{prefix}/mnt/sandbox')
    text = text.replace('"/data/homebrew', f'"{prefix}/data/homebrew')
    (work / "main_under_test.c").write_text(text, encoding="utf-8")
    (work / "harness.c").write_text(HARNESS, encoding="utf-8")
    exe = work / name
    r = subprocess.run(
        ["gcc", "-std=gnu11", "-w", "-I", str(STUBS), "-I", str(work),
         "-DSYS_thr_set_name=464", str(work / "harness.c"), "-o", str(exe)],
        capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[:3000])
        raise SystemExit("harness build failed")
    return exe


def make_tree(prefix: pathlib.Path, backport: bool, own_fakelib: bool):
    shutil.rmtree(prefix, ignore_errors=True)
    sb = prefix / "mnt" / "sandbox" / f"{TITLE}_000"
    (sb / RANDOM_DIR / "common" / "lib").mkdir(parents=True)
    if own_fakelib:
        (sb / "app0" / "fakelib").mkdir(parents=True)
    if backport:
        (prefix / "data" / "homebrew" / "backports" / TITLE).mkdir(parents=True)
    return sb


def run(exe, prefix, backport, own_fakelib):
    make_tree(prefix, backport, own_fakelib)
    r = subprocess.run([str(exe), TITLE], capture_output=True, text=True,
                       timeout=60)
    m = re.search(r"RESULT nmount=(\d+) notify=(\d+) type=(\S*) from=(\S*) "
                  r"to=(\S*)", r.stdout)
    if not m:
        print(r.stdout, r.stderr)
        raise SystemExit("no RESULT line from the harness")
    return {"nmount": int(m[1]), "notify": int(m[2]), "type": m[3],
            "from": m[4], "to": m[5]}


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    src = pathlib.Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        prefix = tmp / "root"
        # original and patched copies of the checkout
        orig_dir, pat_dir = tmp / "orig", tmp / "patched"
        shutil.copytree(src, orig_dir)
        shutil.copytree(src, pat_dir)
        for tool, args in (("nonotify.py", ["backpork"]), ("backports.py", [])):
            r = subprocess.run([sys.executable, str(ROOT / "tools" / tool)]
                               + args + [str(pat_dir)], capture_output=True,
                               text=True)
            check(r.returncode == 0, f"{tool} applies cleanly")
        (tmp / "w1").mkdir()
        (tmp / "w2").mkdir()
        exe_orig = build(orig_dir / "main.c", tmp / "w1", str(prefix), "orig")
        exe_pat = build(pat_dir / "main.c", tmp / "w2", str(prefix), "patched")

        backport_src = f"{prefix}/data/homebrew/backports/{TITLE}"
        own_src = f"{prefix}/mnt/sandbox/{TITLE}_000/app0/fakelib"
        target = f"{prefix}/mnt/sandbox/{TITLE}_000/{RANDOM_DIR}/common/lib"

        print("== patched BackPork ==")
        r = run(exe_pat, prefix, backport=True, own_fakelib=False)
        check(r["nmount"] == 1 and r["from"] == backport_src
              and r["to"] == target and r["type"] == "unionfs",
              "1. only backport folder -> unionfs mount from "
              "/data/homebrew/backports/<title> onto common/lib")
        check(r["notify"] == 0, "   no console notification")
        r = run(exe_pat, prefix, backport=True, own_fakelib=True)
        check(r["nmount"] == 1 and r["from"] == backport_src,
              "2. both present -> backport folder preferred")
        r = run(exe_pat, prefix, backport=False, own_fakelib=True)
        check(r["nmount"] == 1 and r["from"] == own_src,
              "3. only the game's own fakelib -> upstream behaviour")
        check(r["notify"] == 0, "   no console notification")
        r = run(exe_pat, prefix, backport=False, own_fakelib=False)
        check(r["nmount"] == 0, "4. nothing available -> nothing mounted")

        print("== original BackPork (harness sanity check) ==")
        r = run(exe_orig, prefix, backport=True, own_fakelib=False)
        check(r["nmount"] == 0,
              "original ignores the backport folder (so the harness does "
              "see the difference)")
        r = run(exe_orig, prefix, backport=False, own_fakelib=True)
        check(r["nmount"] == 1 and r["from"] == own_src,
              "original mounts the game's own fakelib")
        check(r["notify"] > 0,
              "original sends console notifications (patched one does not)")
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
