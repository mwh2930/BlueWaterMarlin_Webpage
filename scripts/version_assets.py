#!/usr/bin/env python3
"""Stamp every local stylesheet and script reference in the built site with a
hash of the file's content, so a changed file always gets a new URL.

Usage: version_assets.py DIST_DIR
Fails if a reference cannot be resolved to a file in DIST_DIR.
"""
import hashlib
import re
import sys
from pathlib import Path

REF = re.compile(r'(?P<attr>\b(?:href|src))="(?P<url>[^"#?:]+\.(?:css|js))(?:\?v=[^"#]*)?"')


def main() -> int:
    dist = Path(sys.argv[1]).resolve()
    changed = 0
    for page in sorted(dist.rglob("*.html")):
        text = page.read_text(encoding="utf-8")

        def stamp(match: re.Match) -> str:
            url = match.group("url")
            target = dist / url.lstrip("/") if url.startswith("/") else (page.parent / url)
            target = target.resolve()
            if not target.is_file() or dist not in target.parents:
                raise SystemExit(f"{page.relative_to(dist)}: cannot resolve {url}")
            digest = hashlib.sha256(target.read_bytes()).hexdigest()[:10]
            return f'{match.group("attr")}="{url}?v={digest}"'

        new = REF.sub(stamp, text)
        if new != text:
            page.write_text(new, encoding="utf-8")
            changed += 1
    # Verify: no local css/js reference is left without a version.
    bare = []
    for page in dist.rglob("*.html"):
        for m in re.finditer(r'\b(?:href|src)="([^"#?:]+\.(?:css|js))"', page.read_text(encoding="utf-8")):
            bare.append(f"{page.relative_to(dist)}: {m.group(1)}")
    if bare:
        raise SystemExit("Unversioned asset references:\n" + "\n".join(bare[:10]))
    print(f"Versioned asset references in {changed} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
