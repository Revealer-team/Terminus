#!/usr/bin/env python3
"""Let a sideloaded IPA switch modes without argv: creates nothing, just makes the
two --kaslr-only reads (krw.m) and the --auto read (main.m) also honour marker
files in Documents/:  terminus-kaslr-only , terminus-autorun"""
from __future__ import annotations
import pathlib, sys

DOC = ('[NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, '
       'NSUserDomainMask, YES).firstObject stringByAppendingPathComponent:@"{0}"]')
def marker(name: str) -> str:
    return f'[[NSFileManager defaultManager] fileExistsAtPath:{DOC.format(name)}]'

PATCHES = {
    "sources/krw/krw.m": [
        ('_kaslrOnly = [NSProcessInfo.processInfo.arguments\n            containsObject:@"--kaslr-only"];',
         '_kaslrOnly = [NSProcessInfo.processInfo.arguments\n            containsObject:@"--kaslr-only"]'
         f' || {marker("terminus-kaslr-only")};'),
    ],
    "src/main.m": [
        ('BOOL kaslrOnly = [arguments containsObject:@"--kaslr-only"];',
         'BOOL kaslrOnly = [arguments containsObject:@"--kaslr-only"]'
         f' || {marker("terminus-kaslr-only")};'),
        ('if (self.autoStarted ||\n        ![NSProcessInfo.processInfo.arguments containsObject:@"--auto"]) {',
         'if (self.autoStarted ||\n        !([NSProcessInfo.processInfo.arguments containsObject:@"--auto"]'
         f' || {marker("terminus-autorun")})) {{'),
    ],
}

def main() -> int:
    for rel, pairs in PATCHES.items():
        path = pathlib.Path(rel)
        if not path.is_file():
            print(f"error: {rel} missing (run from repo root)", file=sys.stderr); return 1
        text = path.read_text()
        if "terminus-kaslr-only" in text:
            print(f"{rel}: already patched"); continue
        for old, new in pairs:
            if text.count(old) != 1:
                print(f"error: {rel}: anchor count {text.count(old)} for {old[:70]!r}",
                      file=sys.stderr); return 1
            text = text.replace(old, new, 1)
        path.write_text(text)
        print(f"patched {rel}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
