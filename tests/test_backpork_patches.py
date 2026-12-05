#!/usr/bin/env python3
"""Check the BackPork patches on a checkout of the BackPork fork.

Usage: test_backpork_patches.py <BackPork-checkout>

* applies nonotify.py and backports.py to a COPY of the checkout;
* syntax-checks the original and the patched main.c with the host compiler
  (FreeBSD/PS5-only headers are replaced by the stubs in tests/stubs, so this
  verifies syntax and types, not the real PS5 build);
* checks that the patched file no longer calls the notification API and that
  it contains the /data/homebrew/backports lookup.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
STUBS = ROOT / "tests" / "stubs"
CC = ["gcc", "-std=gnu11", "-fsyntax-only", "-Wall", "-Wextra",
      "-Wno-unused-parameter", "-I", str(STUBS), "-include", "stdint.h",
      "-include", "limits.h", "-include", "errno.h",
      "-DSYS_thr_set_name=464"]


def check(cond: bool, msg: str):
    print(("  PASS  " if cond else "  FAIL  ") + msg)
    if not cond:
        raise SystemExit(1)


def compiles(main_c: pathlib.Path) -> bool:
    r = subprocess.run(CC + [str(main_c)], capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[:2000])
    return r.returncode == 0


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    src = pathlib.Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp) / "bp"
        shutil.copytree(src, work)
        orig = work / "main.c"
        check(compiles(orig), "original main.c passes the host syntax check")
        for tool, args in (("nonotify.py", ["backpork"]), ("backports.py", [])):
            r = subprocess.run([sys.executable, str(ROOT / "tools" / tool)]
                               + args + [str(work)], capture_output=True,
                               text=True)
            check(r.returncode == 0, f"{tool} applies cleanly")
        patched = orig.read_text(encoding="utf-8")
        check(compiles(orig), "patched main.c passes the host syntax check")
        calls = [l for l in patched.splitlines()
                 if "sceKernelSendNotificationRequest(" in l
                 and not l.lstrip().startswith(("extern", "/*", "//"))]
        check(not calls, "patched main.c never calls the notification API")
        check('"/data/homebrew/backports"' in patched,
              "patched main.c looks in /data/homebrew/backports")
        check("use_backport ? backport_path : NULL" in patched,
              "backport folder is passed to the mount")
        check('"%s/fakelib"' in patched,
              "fallback to the game's own fakelib is still there")
        for tool, args in (("nonotify.py", ["backpork"]), ("backports.py", [])):
            r = subprocess.run([sys.executable, str(ROOT / "tools" / tool)]
                               + args + [str(work)], capture_output=True,
                               text=True)
            check(r.returncode == 0, f"{tool} is idempotent")
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
