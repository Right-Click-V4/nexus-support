#!/usr/bin/env python3
"""Avoid Supabase 400s: drop missing columns from profiles/automations selects."""
from pathlib import Path

p = Path("src/context/AuthContext.tsx")
if p.exists() and p.stat().st_size > 2000:
    t = p.read_text()
    if "select('role, is_admin')" in t:
        t = t.replace(".select('role, is_admin')", ".select('role')")
        t = t.replace('.select("role, is_admin")', '.select("role")')
        p.write_text(t)
        print("AuthContext profiles select narrowed")
    else:
        print("AuthContext profiles select already safe")

p = Path("src/context/TicketContext.tsx")
if p.exists() and p.stat().st_size > 5000:
    t = p.read_text()
    bad = "'id, name, enabled, active, trigger, condition_field, condition_op, condition_value, action, action_value, actions, description'"
    good = "'id, name, enabled, trigger, condition_field, condition_op, condition_value, action, action_value'"
    if bad in t:
        t = t.replace(bad, good)
        p.write_text(t)
        print("TicketContext automations select narrowed")
    else:
        print("TicketContext automations already safe")

p = Path("src/context/PlatformContext.tsx")
if p.exists() and p.stat().st_size > 5000:
    t = p.read_text()
    if "supabase.from('automations').select('*')" in t:
        t = t.replace(
            "supabase.from('automations').select('*')",
            "supabase.from('automations').select('id, name, enabled, trigger, condition_field, condition_op, condition_value, action, action_value')",
        )
        p.write_text(t)
        print("PlatformContext automations narrowed")
    else:
        print("PlatformContext ok")

print("patch_schema_safe_selects_v1 done")
