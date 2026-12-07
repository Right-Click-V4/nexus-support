#!/usr/bin/env python3
"""Admin-only Announcements + Releases in agent sidebar. ADMIN_ONLY_ANNOUNCE_RELEASES_V1"""
from pathlib import Path
import re

p = Path("src/components/Sidebar.tsx")
t = p.read_text(encoding="utf-8")
if "ADMIN_ONLY_ANNOUNCE_RELEASES_V1" in t and "isAdmin" in t:
    print("sidebar already patched")
    raise SystemExit(0)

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
    p.write_text(t.replace(old, new))
    print("sidebar patched exact")
else:
    t2 = re.sub(r"\{ id: 'announcements', label: 'Announcements', icon: Megaphone \},\s*", "", t, count=1)
    t2 = re.sub(r"\{ id: 'releases', label: 'Releases', icon: Rocket \},\s*", "", t2, count=1)
    if "ADMIN_ONLY_ANNOUNCE_RELEASES_V1" not in t2:
        t2 = t2.replace(
            "const manageItems = [",
            "const manageItems = [\n    // ADMIN_ONLY_ANNOUNCE_RELEASES_V1\n    ...(isAdmin ? [{ id: 'announcements', label: 'Announcements', icon: Megaphone }, { id: 'releases', label: 'Releases', icon: Rocket }] : []),",
            1,
        )
    p.write_text(t2)
    print("sidebar regex patched")
