#!/usr/bin/env python3
"""Generate the GitHub Release notes and BUILD-INFO.json for RunPKG-NG."""
import argparse
import datetime
import hashlib
import json
import pathlib
import sys


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--elf", required=True, type=pathlib.Path)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--repo", required=True, help="owner/name of this repo")
    ap.add_argument("--kstuff-repo", required=True)
    ap.add_argument("--kstuff-upstream", required=True)
    ap.add_argument("--kstuff-version", required=True)
    ap.add_argument("--kstuff-commit", required=True)
    ap.add_argument("--bp-repo", required=True)
    ap.add_argument("--bp-upstream", required=True)
    ap.add_argument("--bp-version", required=True)
    ap.add_argument("--bp-commit", required=True)
    ap.add_argument("--out-notes", required=True, type=pathlib.Path)
    ap.add_argument("--out-json", required=True, type=pathlib.Path)
    a = ap.parse_args()

    data = a.elf.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    now = datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y-%m-%d %H:%M UTC")

    info = {
        "built": now,
        "tag": a.tag,
        "file": a.elf.name,
        "size": len(data),
        "sha256": sha,
        "components": {
            "kstuff-ng": {
                "version": a.kstuff_version,
                "fork": f"https://github.com/{a.kstuff_repo}",
                "commit": a.kstuff_commit,
                "upstream": f"https://github.com/{a.kstuff_upstream}",
            },
            "BackPork": {
                "version": a.bp_version,
                "fork": f"https://github.com/{a.bp_repo}",
                "commit": a.bp_commit,
                "upstream": f"https://github.com/{a.bp_upstream}",
            },
        },
        "nonotify": True,
        "backports_dir": "/data/homebrew/backports/<TITLE_ID>",
    }
    a.out_json.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")

    k, b = info["components"]["kstuff-ng"], info["components"]["BackPork"]
    notes = f"""# RunPKG-NG: Kstuff-NG {a.kstuff_version} + BackPork {a.bp_version}

NoNotify build, generated automatically on {now}.

## Components

| Component | Version | Built from commit | Upstream project |
|---|---|---|---|
| Kstuff-NG | {a.kstuff_version} | [`{a.kstuff_commit[:7]}`]({k['fork']}/commit/{a.kstuff_commit}) | {k['upstream']} |
| BackPork | {a.bp_version} | [`{a.bp_commit[:7]}`]({b['fork']}/commit/{a.bp_commit}) | {b['upstream']} |

Both components are built from source in this repository's workflow, from
the commits listed above, and are embedded unchanged (apart from the patches
below) in a small launcher.

## Use

Send `RunPKG-NG.elf` to the console's ELF loader (port 9021). The launcher
sends Kstuff-NG first, waits one second, then sends BackPork. If Kstuff-NG
cannot be delivered, BackPork is not sent.

## Backport folders

BackPork mounts replacement libraries over a game's library folder when the
game starts. In addition to the upstream behaviour (the `fakelib` folder
inside the game's own directory), this build also looks for

    /data/homebrew/backports/<TITLE_ID>      (for example PPSA01234)

If that folder exists it is used as the source of the mount and takes
precedence. If it does not exist, the upstream behaviour is unchanged. The
folder must contain the libraries directly, exactly as a game's `fakelib`
folder would.

## What "NoNotify" means

* Kstuff-NG: console notifications are disabled, *except* the explicit
  *critical* FPKG error notifications (for example the one asking for a
  reboot), which are kept. Messages are still printed to the log.
* BackPork: its console notifications are disabled. Its log output is
  unchanged.

No other functionality of the components is removed. The patches are
`tools/nonotify.py` and `tools/backports.py` in this repository; they are
applied to a temporary checkout during the build.

## Integrity

`{a.elf.name}`: {len(data)} bytes, SHA-256 `{sha}`

## Credits and licenses

This payload bundles work by many developers. See
[CREDITS.md](https://github.com/{a.repo}/blob/main/CREDITS.md). Kstuff-NG and
BackPork are licensed under the GNU GPL v3; the license texts of the
components and of their third-party libraries are attached as
`RunPKG-NG-licenses.zip`. The corresponding source code is available at the
exact commits listed above.

Provided as is, without warranty. Use at your own risk.
"""
    a.out_notes.write_text(notes, encoding="utf-8")
    print(f"wrote {a.out_notes} and {a.out_json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
