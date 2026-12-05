#!/usr/bin/env python3
"""RunGames-NG "NoNotify" source patcher.

Applies small, explicit source patches to a *temporary checkout* of an
upstream component before it is built. The component repositories themselves
are never modified.

Design rules
------------
* Every patch must match EXACTLY once. If the upstream code changes and a
  pattern is no longer found (or is found more than once) the script exits
  with an error, so the build FAILS instead of silently shipping a build that
  still shows notifications (or that is only partially patched).
* Running the script twice is harmless (already patched files are detected).
* Console/log output of the components is left untouched; only the
  user-visible console notification is removed.

What is silenced
----------------
* kstuff-ng: every console notification sent through notify()
  (src/ldr/utils.c) EXCEPT the explicit "critical" path of the FPKG code,
  fpkg_notify_critical() (src/fpkg/a53_transport.c), which upstream uses for
  errors such as "reboot is required". Those still reach the console.
* BackPork: every console notification sent through notify() (main.c). The
  messages that also have a printf() line keep it.

Usage:
    nonotify.py kstuff-ng <path-to-kstuff-ng-checkout>
    nonotify.py backpork  <path-to-BackPork-checkout>
"""
import argparse
import pathlib
import sys

MARK = "RunPKG-NG NoNotify"


class PatchError(RuntimeError):
    pass


def replace_once(path: pathlib.Path, old: str, new: str, what: str) -> bool:
    """Replace `old` with `new` exactly once. Returns True if changed."""
    text = path.read_bytes().decode("utf-8")
    if "\r\n" in text:  # CRLF source file (BackPork)
        old, new = old.replace("\n", "\r\n"), new.replace("\n", "\r\n")
    if MARK in text and new in text:
        print(f"  [skip] {path}: {what} (already patched)")
        return False
    count = text.count(old)
    if count != 1:
        raise PatchError(
            f"{path}: expected exactly 1 occurrence of the pattern for "
            f"'{what}', found {count}. Upstream code changed - the NoNotify "
            f"patch must be updated."
        )
    path.write_bytes(text.replace(old, new).encode("utf-8"))
    print(f"  [ok]   {path}: {what}")
    return True


# --------------------------------------------------------------------------
# kstuff-ng
# --------------------------------------------------------------------------
KSTUFF_UTILS_OLD = (
    "    va_end(args);\n"
    "    sceKernelSendNotificationRequest(0, &req, sizeof(req), 0);\n"
)
KSTUFF_UTILS_NEW = (
    "    va_end(args);\n"
    "    /* " + MARK + ": console notification disabled; the message is still\n"
    "       printed below. Critical FPKG errors use kstuff_notify_critical(). */\n"
    "    (void)req;\n"
)
KSTUFF_UTILS_FUNC_MARK = "void kstuff_notify_critical(const char *message)"
KSTUFF_UTILS_FUNC = (
    "\n/* " + MARK + ": critical messages still reach the console. */\n"
    "void kstuff_notify_critical(const char *message) {\n"
    "    notify_request_t req = {};\n"
    "    snprintf(req.message, sizeof(req.message) - 1, \"%s\", message);\n"
    "    sceKernelSendNotificationRequest(0, &req, sizeof(req), 0);\n"
    "    printf(\"%s\\n\", message);\n"
    "    fflush(stdout);\n"
    "}\n"
)
KSTUFF_A53_OLD = (
    "    g_critical_notification_sent = 1;\n"
    "    notify(\"%s\", message);\n"
    "}\n"
)
KSTUFF_A53_NEW = (
    "    g_critical_notification_sent = 1;\n"
    "    /* " + MARK + ": keep critical errors visible to the user. */\n"
    "    {\n"
    "        extern void kstuff_notify_critical(const char *message);\n"
    "        kstuff_notify_critical(message);\n"
    "    }\n"
    "}\n"
)


def patch_kstuff(root: pathlib.Path) -> None:
    utils = root / "src" / "ldr" / "utils.c"
    a53 = root / "src" / "fpkg" / "a53_transport.c"
    for p in (utils, a53):
        if not p.is_file():
            raise PatchError(f"missing file: {p}")
    replace_once(utils, KSTUFF_UTILS_OLD, KSTUFF_UTILS_NEW,
                 "notify(): drop console notification (keep log)")
    text = utils.read_text(encoding="utf-8")
    if KSTUFF_UTILS_FUNC_MARK not in text:
        utils.write_text(text.rstrip("\n") + "\n" + KSTUFF_UTILS_FUNC,
                         encoding="utf-8")
        print(f"  [ok]   {utils}: add kstuff_notify_critical()")
    else:
        print(f"  [skip] {utils}: kstuff_notify_critical() (already present)")
    replace_once(a53, KSTUFF_A53_OLD, KSTUFF_A53_NEW,
                 "fpkg_notify_critical(): keep critical console notification")


# --------------------------------------------------------------------------
# BackPork
# --------------------------------------------------------------------------
BP_OLD = (
    "    va_end(args);\n"
    "    sceKernelSendNotificationRequest(0, &req, sizeof(req), 0);\n"
    "}\n"
)
BP_NEW = (
    "    va_end(args);\n"
    "    /* " + MARK + ": console notification disabled. */\n"
    "    (void)req;\n"
    "}\n"
)


def patch_backpork(root: pathlib.Path) -> None:
    main_c = root / "main.c"
    if not main_c.is_file():
        raise PatchError(f"missing file: {main_c}")
    replace_once(main_c, BP_OLD, BP_NEW,
                 "notify(): drop console notification")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("component", choices=["kstuff-ng", "backpork"])
    ap.add_argument("path", type=pathlib.Path)
    args = ap.parse_args()
    print(f"NoNotify: patching {args.component} in {args.path}")
    try:
        {"kstuff-ng": patch_kstuff, "backpork": patch_backpork}[args.component](args.path)
    except PatchError as exc:
        print(f"::error::NoNotify patch failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
