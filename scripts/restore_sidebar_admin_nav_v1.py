#!/usr/bin/env python3
"""Restore Sidebar from known good commit + admin-only Announcements/Releases."""
from pathlib import Path
import urllib.request
import re

ROOT = Path(__file__).resolve().parents[1]
out = ROOT / "src" / "components" / "Sidebar.tsx"

def fetch(sha: str) -> str:
    url = f"https://raw.githubusercontent.com/Right-Click-V4/nexus-support/{sha}/src/components/Sidebar.tsx"
    return urllib.request.urlopen(url, timeout=45).read().decode("utf-8", errors="replace")

t = None
for sha in ("fee9a93dc6ae7a9a42f1ab55295b8f9db551c43f", "fee9a93", "9fe4d51"):
    try:
        cand = fetch(sha)
        if len(cand) > 3000 and "manageItems" in cand:
            t = cand
            print("sidebar base from", sha, len(t))
            break
    except Exception as e:
        print("fetch fail", sha, e)
if not t:
    raise SystemExit("could not fetch Sidebar base")

old = """  const manageItems = [
    { id: 'analytics', label: 'Analytics', icon: BarChart3 },
    { id: 'team', label: 'Team', icon: Users },
    { id: 'users', label: 'Users', icon: UserCog },
    { id: 'automations', label: 'Automations', icon: Zap },
    { id: 'macros', label: 'Macros', icon: MessageSquareText },
    { id: 'surveys', label: 'Surveys', icon: ClipboardList },
    { id: 'quality', label: 'Quality', icon: ShieldCheck },
    { id: 'announcements', label: 'Announcements', icon: Megaphone },
    { id: 'forms', label: 'Forms', icon: FileText },
    { id: 'releases', label: 'Releases', icon: Rocket },
  ];
"""
new = """  const manageItems = [
    { id: 'analytics', label: 'Analytics', icon: BarChart3 },
    { id: 'team', label: 'Team', icon: Users },
    { id: 'users', label: 'Users', icon: UserCog },
    { id: 'automations', label: 'Automations', icon: Zap },
    { id: 'macros', label: 'Macros', icon: MessageSquareText },
    { id: 'surveys', label: 'Surveys', icon: ClipboardList },
    { id: 'quality', label: 'Quality', icon: ShieldCheck },
    // ADMIN_ONLY_ANNOUNCE_RELEASES_V1 - agents cannot open these
    ...(isAdmin
      ? [
          { id: 'announcements', label: 'Announcements', icon: Megaphone },
          { id: 'releases', label: 'Releases', icon: Rocket },
        ]
      : []),
    { id: 'forms', label: 'Forms', icon: FileText },
  ];
"""
if old in t:
    t = t.replace(old, new)
else:
    t = re.sub(r"\{ id: 'announcements', label: 'Announcements', icon: Megaphone \},\s*", "", t, count=1)
    t = re.sub(r"\{ id: 'releases', label: 'Releases', icon: Rocket \},\s*", "", t, count=1)
    if "ADMIN_ONLY_ANNOUNCE_RELEASES_V1" not in t:
        t = t.replace(
            "const manageItems = [",
            "const manageItems = [\n    // ADMIN_ONLY_ANNOUNCE_RELEASES_V1\n    ...(isAdmin ? [{ id: 'announcements', label: 'Announcements', icon: Megaphone }, { id: 'releases', label: 'Releases', icon: Rocket }] : []),",
            1,
        )
out.write_text(t)
print("wrote Sidebar", out.stat().st_size)
