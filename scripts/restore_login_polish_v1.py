#!/usr/bin/env python3
"""RESTORE_LOGIN_POLISH_V1
Restore the polished LoginPage + LoginScene + glass/galaxy CSS
(the version with richer cards, LoginPilot trail, denser cosmos).
Keeps Customer/Agent role routing hooks.
"""
from pathlib import Path
import urllib.request

GOOD = "166c5df80bee860954380d452f8ef006955cf24b"
LOGIN_PAGE_SHA = "6a15e5bbd61dead1452de6571ce7eda6292323aa"
LOGIN_SCENE_SHA = "15ac9400593f7d093ee31bbbeb95e2cffc49fc29"
BASE = "https://raw.githubusercontent.com/Right-Click-V4/nexus-support"


def fetch(sha: str, path: str) -> bytes:
    url = f"{BASE}/{sha}/{path}"
    with urllib.request.urlopen(url, timeout=40) as r:
        return r.read()


def write_bytes(path: str, data: bytes) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    print(f"wrote {path} ({len(data)} bytes)")


def restore_files() -> None:
    for rel in (
        "src/login-glass.css",
        "src/login-perf.css",
        "src/login-galaxy-polish.css",
        "src/login-caps-simple.css",
    ):
        try:
            write_bytes(rel, fetch(GOOD, rel))
        except Exception as e:
            print(f"WARN {rel}: {e}")

    try:
        write_bytes("src/components/LoginPage.tsx", fetch(LOGIN_PAGE_SHA, "src/components/LoginPage.tsx"))
    except Exception as e:
        print("WARN LoginPage", e)
        try:
            write_bytes("src/components/LoginPage.tsx", fetch(GOOD, "src/components/LoginPage.tsx"))
        except Exception as e2:
            print("FAIL LoginPage", e2)

    try:
        write_bytes("src/components/LoginScene.tsx", fetch(LOGIN_SCENE_SHA, "src/components/LoginScene.tsx"))
    except Exception as e:
        print("WARN LoginScene", e)
        try:
            write_bytes("src/components/LoginScene.tsx", fetch(GOOD, "src/components/LoginScene.tsx"))
        except Exception as e2:
            print("FAIL LoginScene", e2)


def ensure_index_imports() -> None:
    p = Path("src/index.css")
    if not p.exists():
        p.write_text("")
    s = p.read_text()
    needed = [
        "@import './login-glass.css';",
        "@import './login-perf.css';",
        "@import './login-galaxy-polish.css';",
        "@import './login-caps-simple.css';",
    ]
    if s.count("@import") < 3 or "login-glass.css" not in s:
        try:
            good = fetch(GOOD, "src/index.css").decode("utf-8", errors="replace")
            if "login-glass.css" in good:
                p.write_text(good)
                s = p.read_text()
                print("index.css restored from polish SHA")
        except Exception as e:
            print("WARN index restore", e)

    for line in needed:
        if line not in s:
            if "@tailwind base" in s:
                s = s.replace("@tailwind base", line + "\n\n@tailwind base", 1)
            else:
                s = line + "\n" + s
            print("added", line)
    p.write_text(s)
    print("index.css imports ok", "login-glass" in p.read_text())


def wire_role_routing() -> None:
    p = Path("src/components/LoginPage.tsx")
    if not p.exists() or p.stat().st_size < 2000:
        return
    s = p.read_text()
    if "RESTORE_LOGIN_POLISH_V1" in s and "nexus_post_login_role" in s:
        print("LoginPage routing already")
        return
    if "RESTORE_LOGIN_POLISH_V1" not in s:
        s = "/* RESTORE_LOGIN_POLISH_V1 */\n" + s

    if "await signIn(email, password);" in s and "await signIn(email, password, role)" not in s:
        s = s.replace("await signIn(email, password);", "await signIn(email, password, role);", 1)
        print("signIn role arg")

    if "await signIn(email.trim(), password);" in s:
        s = s.replace(
            "await signIn(email.trim(), password);",
            "await signIn(email.trim(), password, role);",
            1,
        )

    if "nexus_post_login_role" not in s:
        patterns = [
            (
                "await signIn(email, password, role);",
                """await signIn(email, password, role);
      try {
        sessionStorage.setItem('nexus_post_login_role', role === 'agent' ? 'agent' : 'customer');
        window.location.hash = role === 'customer' ? '#/portal' : '#/';
      } catch { /* ignore */ }""",
            ),
            (
                "await signIn(email.trim(), password, role);",
                """await signIn(email.trim(), password, role);
      try {
        sessionStorage.setItem('nexus_post_login_role', role === 'agent' ? 'agent' : 'customer');
        window.location.hash = role === 'customer' ? '#/portal' : '#/';
      } catch { /* ignore */ }""",
            ),
        ]
        for old, new in patterns:
            if old in s and "nexus_post_login_role" not in s:
                s = s.replace(old, new, 1)
                print("wired post-login route")
                break

    if "markJustLoggedIn()" in s and "markJustLoggedIn(role" not in s:
        s = s.replace("markJustLoggedIn()", "markJustLoggedIn(role === 'agent' ? 'agent' : 'customer')")
        print("markJustLoggedIn role")

    p.write_text(s)
    print("LoginPage braces", s.count("{") - s.count("}"))


def main() -> None:
    restore_files()
    ensure_index_imports()
    wire_role_routing()
    for rel in (
        "src/components/LoginPage.tsx",
        "src/components/LoginScene.tsx",
        "src/login-glass.css",
        "src/index.css",
    ):
        p = Path(rel)
        print(rel, "ok" if p.exists() and p.stat().st_size > 200 else "MISSING", p.stat().st_size if p.exists() else 0)
    print("restore_login_polish_v1 done")


if __name__ == "__main__":
    main()
