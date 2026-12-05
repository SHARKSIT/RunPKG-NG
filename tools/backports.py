#!/usr/bin/env python3
"""RunPKG-NG BackPork patch: use /data/homebrew/backports/<TITLE_ID>.

Upstream BackPork only mounts the `fakelib` folder found inside the game's own
directory (/mnt/sandbox/<TITLE>_NNN/app0/fakelib). This patch adds a second
possible source:

    /data/homebrew/backports/<TITLE_ID>        e.g. /data/homebrew/backports/PPSA01234

If that directory exists it is used as the source of the unionfs mount
(its content is what would otherwise live in the game's `fakelib` folder).
If it does not exist, behaviour is exactly the upstream one.

Like nonotify.py, every pattern must match exactly once, so that an upstream
change makes the build fail instead of producing a half-patched payload.
Both LF and CRLF source files are supported.

Usage: backports.py <path-to-BackPork-checkout>
"""
import pathlib
import sys

MARK = "RunPKG-NG backports"


class PatchError(RuntimeError):
    pass


def replace_once(text: str, old: str, new: str, what: str, crlf: bool) -> str:
    if crlf:
        old, new = old.replace("\n", "\r\n"), new.replace("\n", "\r\n")
    count = text.count(old)
    if count != 1:
        raise PatchError(f"pattern for '{what}': expected exactly 1 "
                         f"occurrence, found {count} (upstream changed?)")
    print(f"  [ok]   {what}")
    return text.replace(old, new)


# 1. helper + new parameter of mount_fakelibs() -------------------------------
OLD_MOUNT = (
    "static char *mount_fakelibs(const char *sandbox_id, const char *cwd, pid_t pid, char *random_folder) {\n"
    "    char fake_path[PATH_MAX + 1];\n"
    "    snprintf(fake_path, sizeof(fake_path), \"%s/fakelib\", cwd);\n"
)
NEW_MOUNT = (
    "/* " + MARK + ": optional source folder for the fakelibs. */\n"
    "#define BACKPORTS_DIR \"/data/homebrew/backports\"\n"
    "\n"
    "static int find_backport_dir(const char *title_id, char *out, size_t out_size) {\n"
    "    int n = snprintf(out, out_size, BACKPORTS_DIR \"/%s\", title_id);\n"
    "    if (n < 0 || (size_t)n >= out_size) {\n"
    "        return 0;\n"
    "    }\n"
    "    struct stat bst;\n"
    "    return stat(out, &bst) == 0 && S_ISDIR(bst.st_mode);\n"
    "}\n"
    "\n"
    "static char *mount_fakelibs(const char *sandbox_id, const char *cwd, pid_t pid, char *random_folder, const char *backport_src) {\n"
    "    char fake_path[PATH_MAX + 1];\n"
    "    if (backport_src) {\n"
    "        snprintf(fake_path, sizeof(fake_path), \"%s\", backport_src);\n"
    "    } else {\n"
    "        snprintf(fake_path, sizeof(fake_path), \"%s/fakelib\", cwd);\n"
    "    }\n"
)

# 2. patch_game(): accept either source ---------------------------------------
OLD_CHECK = (
    "    // Check if fakelib exists\n"
    "    char fakelib_src_path[PATH_MAX];\n"
    "    snprintf(fakelib_src_path, sizeof(fakelib_src_path), \"/mnt/sandbox/%s/app0/fakelib\", sandbox_id);\n"
    "    struct stat st;\n"
    "    if (stat(fakelib_src_path, &st) != 0) {\n"
    "        return;\n"
    "    }\n"
)
NEW_CHECK = (
    "    // " + MARK + ": prefer /data/homebrew/backports/<title_id>\n"
    "    char backport_path[PATH_MAX];\n"
    "    int use_backport = find_backport_dir(title_id, backport_path, sizeof(backport_path));\n"
    "\n"
    "    // Check if fakelib exists\n"
    "    char fakelib_src_path[PATH_MAX];\n"
    "    snprintf(fakelib_src_path, sizeof(fakelib_src_path), \"/mnt/sandbox/%s/app0/fakelib\", sandbox_id);\n"
    "    struct stat st;\n"
    "    if (!use_backport && stat(fakelib_src_path, &st) != 0) {\n"
    "        return;\n"
    "    }\n"
    "    if (use_backport) {\n"
    "        printf(\"[INFO] Using backport folder %s\\n\", backport_path);\n"
    "    }\n"
)

# 3. call site -----------------------------------------------------------------
OLD_CALL = ("    char* fake_mount_path = mount_fakelibs(sandbox_id, src_path, child_pid, random_folder);\n")
NEW_CALL = ("    char* fake_mount_path = mount_fakelibs(sandbox_id, src_path, child_pid, random_folder,\n"
            "                                           use_backport ? backport_path : NULL);\n")


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    path = pathlib.Path(sys.argv[1]) / "main.c"
    print(f"Backports: patching {path}")
    try:
        raw = path.read_bytes().decode("utf-8")
        if MARK in raw:
            print("  [skip] already patched")
            return 0
        crlf = "\r\n" in raw
        text = raw
        text = replace_once(text, OLD_MOUNT, NEW_MOUNT,
                            "mount_fakelibs(): optional source + helper", crlf)
        text = replace_once(text, OLD_CHECK, NEW_CHECK,
                            "patch_game(): accept /data/homebrew/backports/<title>", crlf)
        text = replace_once(text, OLD_CALL, NEW_CALL,
                            "patch_game(): pass the source to mount_fakelibs()", crlf)
        path.write_bytes(text.encode("utf-8"))
    except (PatchError, OSError) as exc:
        print(f"::error::backports patch failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
