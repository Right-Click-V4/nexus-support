#!/usr/bin/env python3
"""Ensure PortalOrLogin/AgentOrLogin are exported and hash #/portal routes correctly."""
from pathlib import Path

p = Path("src/SystemAppCore.tsx")
if not p.exists() or p.stat().st_size < 2000:
    print("skip SystemAppCore")
    raise SystemExit(0)

s = p.read_text()
changed = False

if "export function PortalOrLogin" not in s and "function PortalOrLogin" in s:
    s = s.replace("function PortalOrLogin()", "export function PortalOrLogin()", 1)
    changed = True
    print("exported PortalOrLogin")

if "export function AgentOrLogin" not in s and "function AgentOrLogin" in s:
    s = s.replace("function AgentOrLogin()", "export function AgentOrLogin()", 1)
    changed = True
    print("exported AgentOrLogin")

if "h.startsWith('portal/')" not in s and "h === 'portal'" in s:
    s = s.replace(
        "if (p.includes('portal') || p.includes('customer') || h === 'portal') return 'portal';",
        "if (h === 'portal' || h.startsWith('portal/') || h.startsWith('portal?') || p.includes('/portal') || p.includes('customer')) return 'portal';",
        1,
    )
    changed = True
    print("hash portal mode")

sa = Path("src/SystemApp.tsx")
if sa.exists():
    t = sa.read_text()
    if "PortalOrLogin" not in t:
        sa.write_text(
            "/* egress-optimize: core lives in SystemAppCore */\n"
            "export {\n"
            "  AgentShell,\n"
            "  PortalShell,\n"
            "  Root,\n"
            "  getModeFromHash,\n"
            "  PortalOrLogin,\n"
            "  AgentOrLogin,\n"
            "} from './SystemAppCore';\n"
            "export { default } from './SystemAppCore';\n"
        )
        print("SystemApp re-exports updated")
        changed = True

if changed:
    p.write_text(s)
print("braces", s.count("{") - s.count("}"))
print("patch_portal_or_login_export_v1 done")
