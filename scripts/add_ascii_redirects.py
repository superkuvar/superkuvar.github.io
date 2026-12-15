#!/usr/bin/env python3
"""Dodaje redirect_from sa adrese bez kvačica (npr. /brza-pogaca/) na pravu
adresu sa kvačicama (/brza-pogača/) u svim receptima u _posts.

Stari linkovi i Google traže verziju bez kvačica i dobijaju 404.
Pokretanje iz korena repozitorijuma:  python3 scripts/add_ascii_redirects.py [--dry-run]
"""
import re
import sys
from pathlib import Path

TRANS = str.maketrans({
    "č": "c", "ć": "c", "š": "s", "ž": "z",
    "Č": "C", "Ć": "C", "Š": "S", "Ž": "Z",
})


def ascii_path(p: str) -> str:
    return p.replace("đ", "dj").replace("Đ", "Dj").translate(TRANS)


def front_matter(lines):
    """Vraća (start, end) indekse linija između dva '---'."""
    if not lines or lines[0].strip() != "---":
        return None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return 1, i
    return None


def main():
    dry = "--dry-run" in sys.argv
    posts = sorted(Path("_posts").glob("*.md"))
    permalinks = {}
    data = {}
    for f in posts:
        lines = f.read_bytes().decode("utf-8").split("\n")
        fm = front_matter(lines)
        if not fm:
            continue
        for i in range(*fm):
            m = re.match(r"^permalink:\s*(\S+)\s*$", lines[i])
            if m:
                permalinks[m.group(1)] = f
                data[f] = (lines, fm, i, m.group(1))
                break

    changed = skipped = 0
    for f, (lines, (s, e), pi, perm) in data.items():
        new = ascii_path(perm)
        if new == perm:
            continue
        if new in permalinks:
            print(f"PRESKOČENO (sudar sa {permalinks[new].name}): {f.name} {new}")
            skipped += 1
            continue
        cr = "\r" if lines[0].endswith("\r") else ""  # čuva CRLF fajlove
        block = lines[s:e]
        rf = next((k for k, l in enumerate(block) if l.startswith("redirect_from:")), None)
        if rf is None:
            insert = ["redirect_from:" + cr, f"  - {new}" + cr]
            lines[pi + 1:pi + 1] = insert
        else:
            idx = s + rf
            head = lines[idx]
            scalar = head[len("redirect_from:"):].strip()
            items, j = [], idx + 1
            while j < len(lines) and re.match(r"^\s+-\s", lines[j]):
                items.append(lines[j].split("-", 1)[1].strip())
                j += 1
            if scalar:
                items.insert(0, scalar)
            if new in items:
                continue
            items.append(new)
            lines[idx:j] = ["redirect_from:" + cr] + [f"  - {x}" + cr for x in items]
        changed += 1
        if not dry:
            f.write_bytes("\n".join(lines).encode("utf-8"))
    print(f"izmenjeno: {changed}, preskočeno: {skipped}{' (dry run)' if dry else ''}")


if __name__ == "__main__":
    main()
