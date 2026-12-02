#!/usr/bin/env python3
"""Avoid Supabase 400s: drop missing columns from profiles/automations selects."""
from pathlib import Path

p = Path("src/context/AuthContext.tsx")
if p.exists() and p.stat().st_size > 2000:
    t = p.read_text()
    old = """      const { data } = await supabase
        .from('profiles')
        .select('role, is_admin')
        .eq('id', user.id)
        .maybeSingle();
      prof = data as typeof prof;"""
    new = """      // profiles often has role only — avoid 400 on missing is_admin column
      const { data, error } = await supabase
        .from('profiles')
        .select('role')
        .eq('id', user.id)
        .maybeSingle();
      if (!error && data) {
        prof = { role: (data as { role?: string }).role, is_admin: null };
      }"""
    if old in t:
        t = t.replace(old, new)
        p.write_text(t)
        print("AuthContext profiles select fixed")
    elif "select('role, is_admin')" in t:
        t = t.replace(".select('role, is_admin')", ".select('role')")
        t = t.replace('.select("role, is_admin")', '.select("role")')
        p.write_text(t)
        print("AuthContext profiles select narrowed (simple)")
    else:
        print("AuthContext already ok or pattern changed")

p = Path("src/context/TicketContext.tsx")
if p.exists() and p.stat().st_size > 5000:
    t = p.read_text()
    marker = "SCHEMA_SAFE_AUTOMATIONS_V1"
    if marker in t:
        print("TicketContext already patched")
    elif "from('automations')" in t and "active, trigger" in t:
        old = """        const res = await sbTimeout(
          supabase
            .from('automations')
            .select(
              'id, name, enabled, active, trigger, condition_field, condition_op, condition_value, action, action_value, actions, description',
            )
            .limit(80),
          4000,
        );
        const data =
          res && typeof res === 'object' && 'data' in res
            ? (res as { data: Automation[] | null }).data
            : null;
        if (data?.length) {
          const byId = new Map<string, Automation>();
          for (const r of data as Automation[]) if (r?.id) byId.set(String(r.id), r);
          for (const r of local) if (r?.id && !byId.has(String(r.id))) byId.set(String(r.id), r);
          return Array.from(byId.values());
        }"""
        new = """        // SCHEMA_SAFE_AUTOMATIONS_V1 — skip columns that 400 on older schemas
        const colsPrimary =
          'id, name, enabled, trigger, condition_field, condition_op, condition_value, action, action_value';
        const colsMinimal = 'id, name, enabled, trigger, action, action_value';
        let data: Automation[] | null = null;
        for (const cols of [colsPrimary, colsMinimal, '*']):
          const res = await sbTimeout(
            supabase.from('automations').select(cols).limit(80),
            4000,
          );
          const row =
            res && typeof res === 'object' && 'data' in res
              ? (res as { data: Automation[] | null }).data
              : null;
          const err =
            res && typeof res === 'object' && 'error' in res
              ? (res as { error?: unknown }).error
              : null;
          if (err) continue;
          data = row;
          break;
        }
        if (data?.length) {
          const byId = new Map<string, Automation>();
          for (const r of data as Automation[]) if (r?.id) byId.set(String(r.id), r);
          for (const r of local) if (r?.id && !byId.has(String(r.id))) byId.set(String(r.id), r);
          return Array.from(byId.values());
        }"""
        # fix accidental python for-loop colon if I typo'd in new string
        new = new.replace("for (const cols of [colsPrimary, colsMinimal, '*']):", "for (const cols of [colsPrimary, colsMinimal, '*']) {")
        if old in t:
            t = t.replace(old, new)
            p.write_text(t)
            print("TicketContext automations fixed")
        else:
            t2 = t.replace(
                "'id, name, enabled, active, trigger, condition_field, condition_op, condition_value, action, action_value, actions, description'",
                "'id, name, enabled, trigger, condition_field, condition_op, condition_value, action, action_value'",
            )
            if t2 != t:
                p.write_text(t2)
                print("TicketContext automations select string narrowed")
            else:
                print("TicketContext pattern miss")
    else:
        print("TicketContext automations already safe or missing")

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
