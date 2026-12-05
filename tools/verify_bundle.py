#!/usr/bin/env python3
"""Check that a RunGames-NG bundle really embeds the component payloads.

Usage: verify_bundle.py <bundle.elf> <kstuff.elf> <shadowmountplus.elf>

For each payload (in the order given) the script checks that

  * it is a 64-bit x86-64 ELF,
  * it appears in the bundle byte for byte, exactly once,
  * the payloads appear in the bundle in the given order (the launcher sends
    them in the order they are linked).
"""
import hashlib
import struct
import sys


def is_elf64_x86(data: bytes) -> bool:
    return (len(data) > 20 and data[:4] == b"\x7fELF" and data[4] == 2
            and struct.unpack_from("<H", data, 18)[0] == 0x3E)


def main(argv) -> int:
    if len(argv) < 3:
        print(__doc__)
        return 2
    bundle = open(argv[1], "rb").read()
    if not is_elf64_x86(bundle):
        print(f"ERROR: {argv[1]} is not a 64-bit x86-64 ELF")
        return 1
    print(f"bundle: {argv[1]} ({len(bundle)} bytes, "
          f"sha256 {hashlib.sha256(bundle).hexdigest()})")
    previous = -1
    for path in argv[2:]:
        data = open(path, "rb").read()
        if not is_elf64_x86(data):
            print(f"ERROR: payload {path} is not a 64-bit x86-64 ELF")
            return 1
        first = bundle.find(data)
        if first < 0:
            print(f"ERROR: payload {path} is NOT embedded in the bundle")
            return 1
        if bundle.find(data, first + 1) >= 0:
            print(f"ERROR: payload {path} appears more than once")
            return 1
        if first <= previous:
            print(f"ERROR: payload {path} is out of order")
            return 1
        previous = first
        print(f"ok: {path} embedded at offset {first:#x} "
              f"({len(data)} bytes, sha256 "
              f"{hashlib.sha256(data).hexdigest()[:16]}...)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
