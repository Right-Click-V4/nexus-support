#!/usr/bin/env python3
"""Restore LoginPage / LoginScene if empty or stubbed (prevents CI build failure)."""
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "src/components/LoginPage.tsx": (
        5000,
        [
            "c07d978ccd4e1cab460d78a1cfb6e9b1b8bf2d25",
            "e3a5fd3",
            "main",
        ],
    ),
    "src/components/LoginScene.tsx": (
        5000,
        [
            "3f61c3a38d3fd3cc61a34b10a302ff455acf0da0",
            "e3a5fd3",
            "main",
        ],
    ),
    "src/components/LoginFlybys.tsx": (
        3000,
        ["main", "e3a5fd3"],
    ),
}

def ok(p: Path, min_size: int) -> bool:
    if not p.exists():
        return False
    if p.stat().st_size < min_size:
        return False
    head = p.read_text(encoding="utf-8", errors="replace")[:120]
    if "SEE_LOCAL_FILE" in head or "PLACEHOLDER" in head:
        return False
    return True

for rel, (min_size, shas) in FILES.items():
    p = ROOT / rel
    if ok(p, min_size):
        print(rel, "already good", p.stat().st_size)
        continue
    restored = False
    for sha in shas:
        url = f"https://raw.githubusercontent.com/Right-Click-V4/nexus-support/{sha}/{rel}"
        try:
            with urllib.request.urlopen(url, timeout=25) as r:
                data = r.read().decode("utf-8")
            if len(data) >= min_size and "SEE_LOCAL_FILE" not in data[:80]:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(data, encoding="utf-8")
                print(rel, "restored from", sha, len(data))
                restored = True
                break
        except Exception as e:
            print(rel, "fail", sha, str(e)[:60])
    if not restored:
        print(rel, "RESTORE FAILED")
