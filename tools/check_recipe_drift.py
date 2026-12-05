#!/usr/bin/env python3
"""Warn when an upstream component's own build workflow has changed.

The RunGames-NG workflow repeats each component's build recipe (toolchain,
dependencies, make targets). recipes.lock.json records the SHA-256 of the
upstream workflow files the recipes were copied from. If an upstream workflow
changes, this script prints a GitHub warning annotation so that the copied
recipe can be reviewed. It never fails the build by itself: if the recipe
really is outdated, the build fails with its own error.

Usage: check_recipe_drift.py --lock recipes.lock.json --key KEY --file PATH
"""
import argparse
import hashlib
import json
import pathlib
import sys


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lock", required=True, type=pathlib.Path)
    ap.add_argument("--key", required=True)
    ap.add_argument("--file", required=True, type=pathlib.Path)
    args = ap.parse_args()
    lock = json.loads(args.lock.read_text(encoding="utf-8"))
    if not args.file.is_file():
        print(f"::warning title=Upstream recipe missing::{args.file} not found")
        return 0
    digest = hashlib.sha256(args.file.read_bytes()).hexdigest()
    expected = lock.get(args.key)
    if expected is None:
        print(f"::warning title=Recipe not locked::no lock entry for "
              f"{args.key} (current sha256 {digest})")
    elif expected != digest:
        print(f"::warning title=Upstream build recipe changed::{args.key} "
              f"changed upstream (expected {expected[:12]}, found "
              f"{digest[:12]}). Review the copied build steps in "
              f".github/workflows/build.yml and update recipes.lock.json.")
    else:
        print(f"recipe unchanged: {args.key} ({digest[:12]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
