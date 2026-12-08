#!/usr/bin/env python3
"""Restore polished LoginPage / LoginScene + glass/galaxy CSS.
Uses the denser cosmos + richer glass card version (not the simplified c07d stub).
"""
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://raw.githubusercontent.com/Right-Click-V4/nexus-support"

LOGIN_PAGE_SHAS = [
    "6a15e5bbd61dead1452de6571ce7eda6292323aa",
    "166c5df80bee860954380d452f8ef006955cf24b",
    "98403daa804373de7b00baeb57fdfd95acaa3ce5",
]
LOGIN_SCENE_SHAS = [
    "15ac9400593f7d093ee31bbbeb95e2cffc49fc29",
    "166c5df80bee860954380d452f8ef006955cf24b",
    "6a15e5bbd61dead1452de6571ce7eda6292323aa",
]
CSS_SHA = "166c5df80bee860954380d452f8ef006955cf24b"
CSS_FILES = [
    "src/login-glass.css",
    "src/login-perf.css",
    "src/login-galaxy-polish.css",
    "src/login-caps-simple.css",
]


def fetch(sha: str, rel: str):
    url = f"{BASE}/{sha}/{rel}"
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            data = r.read().decode("utf-8", errors="replace")
        if len(data) < 200 or "SEE_LOCAL_FILE" in data[:100] or "PLACEHOLDER" in data[:100]:
            return None
        return data
    except Exception as e:
        print("fail", sha, rel, str(e)[:70])
        return None


def write(rel: str, data: str) -> None:
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(data, encoding="utf-8")
    print(rel, "wrote", len(data))


def restore_component(rel: str, shas, min_size: int) -> None:
    p = ROOT / rel
    cur = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
    # Require full polished size so simplified c07d (~11KB) is never kept
    has_polish = (
        ("CosmicFallBackground" in cur or "login-glass-card" in cur)
        and p.stat().st_size >= max(min_size, 15000)
    )
    if p.exists() and has_polish and "SEE_LOCAL_FILE" not in cur[:80]:
        print(rel, "already polished", p.stat().st_size)
        return
    for sha in shas:
        data = fetch(sha, rel)
        if data and len(data) >= min_size:
            write(rel, data)
            return
    print(rel, "RESTORE FAILED")


def restore_css() -> None:
    for rel in CSS_FILES:
        p = ROOT / rel
        if p.exists() and p.stat().st_size > 300:
            print(rel, "already", p.stat().st_size)
            continue
        data = fetch(CSS_SHA, rel)
        if data:
            write(rel, data)
        else:
            print(rel, "CSS RESTORE FAILED")


def ensure_index_imports() -> None:
    p = ROOT / "src/index.css"
    if not p.exists():
        p.write_text("")
    s = p.read_text(encoding="utf-8", errors="replace")
    needed = [
        "@import './login-glass.css';",
        "@import './login-perf.css';",
        "@import './login-galaxy-polish.css';",
        "@import './login-caps-simple.css';",
    ]
    if "login-glass.css" not in s:
        good = fetch(CSS_SHA, "src/index.css")
        if good and "login-glass.css" in good:
            p.write_text(good, encoding="utf-8")
            s = good
            print("index.css restored polish imports")
    for line in needed:
        if line not in s:
            if "@tailwind base" in s:
                s = s.replace("@tailwind base", line + "\n\n@tailwind base", 1)
            else:
                s = line + "\n" + s
            print("added", line)
    p.write_text(s, encoding="utf-8")
    print("index.css login-glass", "login-glass.css" in p.read_text())


def wire_role_on_login() -> None:
    p = ROOT / "src/components/LoginPage.tsx"
    if not p.exists() or p.stat().st_size < 3000:
        return
    s = p.read_text(encoding="utf-8", errors="replace")
    if "nexus_post_login_role" in s:
        print("LoginPage role route already")
        return
    if "await signIn(email, password, role)" in s:
        s = s.replace(
            "await signIn(email, password, role);",
            """await signIn(email, password, role);
      try {
        sessionStorage.setItem('nexus_post_login_role', role === 'agent' ? 'agent' : 'customer');
        window.location.hash = role === 'customer' ? '#/portal' : '#/';
      } catch { /* ignore */ }""",
            1,
        )
        p.write_text(s, encoding="utf-8")
        print("wired role route")
    elif "await signIn(email, password)" in s:
        s = s.replace(
            "await signIn(email, password)",
            """await signIn(email, password, role);
      try {
        sessionStorage.setItem('nexus_post_login_role', role === 'agent' ? 'agent' : 'customer');
        window.location.hash = role === 'customer' ? '#/portal' : '#/';
      } catch { /* ignore */ }""",
            1,
        )
        p.write_text(s, encoding="utf-8")
        print("wired role route + arg")


def main() -> None:
    restore_component("src/components/LoginPage.tsx", LOGIN_PAGE_SHAS, 8000)
    restore_component("src/components/LoginScene.tsx", LOGIN_SCENE_SHAS, 8000)
    restore_css()
    ensure_index_imports()
    wire_role_on_login()
    print("restore_login_ui_blob done")


if __name__ == "__main__":
    main()
