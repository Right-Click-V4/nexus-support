#!/usr/bin/env python3
"""System-wide egress / battery harden: visibility pauses, slower polls, limited selects."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def patch_file(rel: str, replacements: list, regexes=None):
    p = ROOT / rel
    if not p.exists() or p.stat().st_size < 50:
        print("skip", rel)
        return
    t = p.read_text(encoding="utf-8", errors="replace")
    orig = t
    for a, b in replacements:
        if a in t:
            t = t.replace(a, b)
    if regexes:
        for pat, rep in regexes:
            t, n = re.subn(pat, rep, t)
            if n:
                print(f"  re {rel}: {n}x")
    if t != orig:
        p.write_text(t, encoding="utf-8")
        print("patched", rel)
    else:
        print("unchanged", rel)


# PlatformContext
patch_file(
    "src/context/PlatformContext.tsx",
    [
        (
            "window.setInterval(() => { void refreshPlatform(); }, 3000)",
            "window.setInterval(() => { if (document.visibilityState === 'visible') void refreshPlatform(); }, 300000)",
        ),
        (
            "window.setInterval(() => { void refreshPlatform(); }, 3000);",
            "window.setInterval(() => { if (document.visibilityState === 'visible') void refreshPlatform(); }, 300000);",
        ),
        (
            "window.setInterval(() => { void refreshPlatform(); }, 180000)",
            "window.setInterval(() => { if (document.visibilityState === 'visible') void refreshPlatform(); }, 300000)",
        ),
        (
            "window.setInterval(() => { void refreshPlatform(); }, 180000);",
            "window.setInterval(() => { if (document.visibilityState === 'visible') void refreshPlatform(); }, 300000);",
        ),
        ("const tick = window.setInterval(pull, 500);", "const tick = window.setInterval(pull, 15000);"),
        ("const tick = window.setInterval(pull, 5000);", "const tick = window.setInterval(pull, 15000);"),
        (".limit(800)", ".limit(300)"),
        (
            "supabase.from('chat_messages').select('*').order('created_at', { ascending: true })",
            "supabase.from('chat_messages').select('id,conversation_id,sender,text,body,created_at').order('created_at', { ascending: false }).limit(300)",
        ),
        (
            "supabase.from('chat_conversations').select('*').order('updated_at', { ascending: false })",
            "supabase.from('chat_conversations').select('id,customer_name,customer_email,status,preview,unread,updated_at,created_at,agent_id,assignee_id,ticket_id,branch,archived_at').order('updated_at', { ascending: false }).limit(40)",
        ),
        (
            "supabase.from('knowledge_articles').select('*').order('created_at', { ascending: false })",
            "supabase.from('knowledge_articles').select('id,title,category,body,published,created_at').order('created_at', { ascending: false }).limit(40)",
        ),
        (
            "supabase.from('automations').select('*')",
            "supabase.from('automations').select('id, name, enabled').limit(40)",
        ),
        (
            "supabase.from('canned_responses').select('*')",
            "supabase.from('canned_responses').select('id,title,body,shortcut,category').limit(40)",
        ),
        (
            "supabase.from('survey_responses').select('*').order('created_at', { ascending: false })",
            "supabase.from('survey_responses').select('id,ticket_id,score,comment,created_at').order('created_at', { ascending: false }).limit(30)",
        ),
        (
            "supabase.from('quality_reviews').select('*').order('created_at', { ascending: false })",
            "supabase.from('quality_reviews').select('id,ticket_id,score,notes,created_at').order('created_at', { ascending: false }).limit(30)",
        ),
        (
            "supabase.from('announcements').select('*').order('created_at', { ascending: false })",
            "supabase.from('announcements').select('id,title,body,active,created_at').order('created_at', { ascending: false }).limit(20)",
        ),
        (
            "supabase.from('forms').select('*')",
            "supabase.from('forms').select('id,name,description,fields,active').limit(20)",
        ),
        (
            "supabase.from('releases').select('*').order('released_at', { ascending: false })",
            "supabase.from('releases').select('id,title,body,released_at').order('released_at', { ascending: false }).limit(20)",
        ),
    ],
    regexes=[
        (
            r"void refreshAnnouncementsLight\(\);\s*\}, (?:2000|90000|180000)\);",
            "if (document.visibilityState === 'visible') void refreshAnnouncementsLight();\n    }, 180000);",
        ),
        (
            r"supabase\.from\('chat_messages'\)\.select\([^)]*\)\.order\('created_at',\s*\{\s*ascending:\s*(?:true|false)\s*\}\)(?:\.limit\(\d+\))+"
            ,
            "supabase.from('chat_messages').select('id,conversation_id,sender,text,body,created_at').order('created_at', { ascending: false }).limit(300)",
        ),
    ],
)

# TicketContext
patch_file(
    "src/context/TicketContext.tsx",
    [
        (
            "const poll = window.setInterval(soft, 30_000);",
            "const poll = window.setInterval(() => { if (document.visibilityState === 'visible') soft(); }, 120_000);",
        ),
        (
            "const poll = window.setInterval(soft, 60_000);",
            "const poll = window.setInterval(() => { if (document.visibilityState === 'visible') soft(); }, 120_000);",
        ),
        (
            "withTimeout(supabase.from('tickets').select('*').order('created_at', { ascending: false }), 5000),",
            "withTimeout(supabase.from('tickets').select('id,title,description,priority,status,channel,assignee_id,customer_name,customer_email,branch,tags,created_at,updated_at,sla_due_at,first_response_at,deleted_at').order('created_at', { ascending: false }).limit(120), 5000),",
        ),
        (
            "withTimeout(supabase.from('agents').select('*'), 4000),",
            "withTimeout(supabase.from('agents').select('id,name,email,role,status,avatar_url,initials,color,user_id,last_seen_at,is_admin,approved').limit(80), 4000),",
        ),
        (
            "withTimeout(supabase.from('customers').select('*'), 4000),",
            "withTimeout(supabase.from('customers').select('id,name,email,branch,company,avatar_url,created_at,status,approved').limit(200), 4000),",
        ),
        (
            "sbTimeout(supabase.from('automations').select('*'), 4000)",
            "sbTimeout(supabase.from('automations').select('id,name,enabled,action,action_value,description').limit(40), 4000)",
        ),
    ],
)

# Branding
patch_file("src/context/BrandingContext.tsx", [("}, 120_000);", "}, 300_000);",), (
    "const poll = window.setInterval(() => {\n      void fetchBranding().then(apply);\n    }, 120_000);",
    "const poll = window.setInterval(() => {\n      if (document.visibilityState !== 'visible') return;\n      void fetchBranding().then(apply);\n    }, 300_000);",
)])

# CustomerPortal
patch_file("src/components/CustomerPortal.tsx", [("}, 400);", "}, 15000);",)])

# PortalCommunityChat
patch_file("src/components/PortalCommunityChat.tsx", [
    ("const t = setInterval(refresh, 2500);", "const t = setInterval(() => { if (document.visibilityState === 'visible') refresh(); }, 30000);"),
])

# chatPresence / deskPresence
patch_file("src/lib/chatPresence.ts", [
    ("const tick = window.setInterval(handler, 4000);", "const tick = window.setInterval(() => { if (document.visibilityState === 'visible') handler(); }, 30000);"),
])
patch_file("src/lib/deskPresence.ts", [
    ("const tick = window.setInterval(emit, 20_000);", "const tick = window.setInterval(() => { if (document.visibilityState === 'visible') emit(); }, 60_000);"),
])

# MetricBar
patch_file("src/components/MetricBar.tsx", [
    ("window.setInterval(() => setNow(Date.now()), 1000);", "window.setInterval(() => setNow(Date.now()), 5000);"),
])

# communityApi
patch_file("src/lib/communityApi.ts", [
    ("supabase.from('community_groups').select('*').order('created_at', { ascending: true })", "supabase.from('community_groups').select('id,name,created_at,created_by').order('created_at', { ascending: true }).limit(50)"),
    ("supabase.from('community_members').select('*')", "supabase.from('community_members').select('id,group_id,user_id,email,name,role,joined_at').limit(200)"),
])

# audit
patch_file("src/lib/audit.ts", [
    (".select('*')\n    .order('created_at', { ascending: false })\n    .limit(100)", ".select('id,action,actor,meta,created_at')\n    .order('created_at', { ascending: false })\n    .limit(50)"),
])

# SystemAppCore presence
patch_file("src/SystemAppCore.tsx", [("}, 30000);", "}, 90000);",)])

# NotificationEffects
patch_file("src/components/NotificationEffects.tsx", [
    (
        """  useEffect(() => {
    const id = window.setInterval(() => {
      void refreshPlatform();
    }, 15000);
    return () => window.clearInterval(id);
  }, [refreshPlatform]);""",
        """  useEffect(() => {
    const id = window.setInterval(() => {
      if (document.visibilityState !== 'visible') return;
      void refreshPlatform();
    }, 300000);
    return () => window.clearInterval(id);
  }, [refreshPlatform]);""",
    ),
    ("}, 15000);", "}, 300000);"),
])

# Maintenance / Site404
for rel in ("src/context/MaintenanceContext.tsx", "src/context/Site404Context.tsx"):
    patch_file(rel, [("}, 2000);", "}, 300000);",)])

print("patch_egress_harden_all done")
