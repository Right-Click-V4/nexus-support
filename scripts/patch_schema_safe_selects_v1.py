#!/usr/bin/env python3
"""Force automations/profiles selects to columns that exist (stop Supabase 400s).

slow_polls and other patches re-introduce phantom columns (active, description,
condition_*, actions). This script must run AFTER those and overwrite any
automations select with a minimal safe list.
"""
from pathlib import Path
import re

SAFE_AUTO = "id, name, enabled"

def scrub_file(path: Path) -> bool:
    if not path.exists() or path.stat().st_size < 500:
        return False
    s = path.read_text()
    orig = s

    s = s.replace(".select('role, is_admin')", ".select('role')")
    s = s.replace('.select("role, is_admin")', '.select("role")')

    s = re.sub(
        r"\.from\(\s*['\"]automations['\"]\s*\)\s*\.select\(\s*['\"][^'\"]*['\"]\s*\)",
        f".from('automations').select('{SAFE_AUTO}')",
        s,
    )
    s = re.sub(
        r"\.from\(\s*['\"]automations['\"]\s*\)\s*\n\s*\.select\(\s*\n?\s*['\"][^'\"]*['\"]\s*,?\s*\n?\s*\)",
        f".from('automations').select('{SAFE_AUTO}')",
        s,
    )
    s = re.sub(
        r"\.from\(\s*['\"]automations['\"]\s*\)\s*\.select\(\s*`[^`]*`\s*\)",
        f".from('automations').select('{SAFE_AUTO}')",
        s,
    )
    s = re.sub(
        r"\.from\('automations'\)\s*\.select\(\s*'id,\s*name,\s*enabled[^']*'?\s*\)",
        f".from('automations').select('{SAFE_AUTO}')",
        s,
    )

    if s != orig:
        path.write_text(s)
        print("patched", path)
        return True
    print("unchanged", path)
    return False

changed = 0
for p in [
    Path("src/context/PlatformContext.tsx"),
    Path("src/context/TicketContext.tsx"),
    Path("src/context/AuthContext.tsx"),
]:
    if scrub_file(p):
        changed += 1

for p in Path("src").rglob("*.tsx"):
    try:
        t = p.read_text(errors="replace")
    except Exception:
        continue
    if "automations" in t and "select" in t:
        if scrub_file(p):
            changed += 1

print(f"patch_schema_safe_selects_v1 done ({changed} files)")
