#!/usr/bin/env python3
"""Collect the license files of a component checkout.

Copies LICENSE/COPYING files found in the repository root and in the first
level of module/ and third_party style folders, plus a top-level licenses/
directory if present, into <out>/<component>/.

Usage: collect_licenses.py <component-name> <checkout-dir> <out-dir>
"""
import pathlib
import shutil
import sys

PATTERNS = ("LICENSE*", "LICENCE*", "COPYING*", "NOTICE*")


def main(argv) -> int:
    if len(argv) != 4:
        print(__doc__)
        return 2
    name, src, out = argv[1], pathlib.Path(argv[2]), pathlib.Path(argv[3])
    dest = out / name
    dest.mkdir(parents=True, exist_ok=True)
    found = []
    roots = [src] + [p for sub in ("module", "third_party", "extern")
                     for p in (src / sub).glob("*") if p.is_dir()]
    for root in roots:
        for pattern in PATTERNS:
            for f in root.glob(pattern):
                if f.is_file():
                    rel = f.relative_to(src)
                    target = dest / rel
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, target)
                    found.append(str(rel))
    lic_dir = src / "licenses"
    if lic_dir.is_dir():
        shutil.copytree(lic_dir, dest / "licenses", dirs_exist_ok=True)
        found.append("licenses/")
    if not found:
        print(f"::warning::no license files found for {name}")
    print(f"{name}: collected {found}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
