#!/usr/bin/env python3
"""CI safety net: cut PlatformContext egress (polls + select * + hidden-tab pause)."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
p = ROOT / "src" / "context" / "PlatformContext.tsx"
if not p.exists():
    raise SystemExit(0)

t = p.read_text(encoding="utf-8")
orig = t

# --- intervals (very conservative) ---
t = t.replace(
    "window.setInterval(() => { void refreshPlatform(); }, 3000)",
    "window.setInterval(() => { if (document.visibilityState === 'visible') void refreshPlatform(); }, 300000)",
)
t = t.replace(
    "window.setInterval(() => { void refreshPlatform(); }, 3000);",
    "window.setInterval(() => { if (document.visibilityState === 'visible') void refreshPlatform(); }, 300000);",
)
t = t.replace(
    "window.setInterval(() => { void refreshPlatform(); }, 180000)",
    "window.setInterval(() => { if (document.visibilityState === 'visible') void refreshPlatform(); }, 300000)",
)
t = t.replace(
    "window.setInterval(() => { void refreshPlatform(); }, 180000);",
    "window.setInterval(() => { if (document.visibilityState === 'visible') void refreshPlatform(); }, 300000);",
)
t = re.sub(
    r"void refreshAnnouncementsLight\(\);\s*\}, 2000\);",
    "if (document.visibilityState === 'visible') void refreshAnnouncementsLight();\n    }, 180000);",
    t,
)
t = re.sub(
    r"void refreshAnnouncementsLight\(\);\s*\}, 90000\);",
    "if (document.visibilityState === 'visible') void refreshAnnouncementsLight();\n    }, 180000);",
    t,
)
t = t.replace("const tick = window.setInterval(pull, 500);", "const tick = window.setInterval(pull, 15000);")
t = t.replace("const tick = window.setInterval(pull, 5000);", "const tick = window.setInterval(pull, 15000);")
t = t.replace("}, 700);", "}, 15000);")

replacements = [
    (
        "supabase.from('knowledge_articles').select('*').order('created_at', { ascending: false })",
        "supabase.from('knowledge_articles').select('id,title,category,body,published,created_at').order('created_at', { ascending: false }).limit(40)",
    ),
    (
        "supabase.from('chat_conversations').select('*').order('updated_at', { ascending: false })",
        "supabase.from('chat_conversations').select('id,customer_name,customer_email,status,preview,unread,updated_at,created_at,agent_id,assignee_id,ticket_id,branch,archived_at').order('updated_at', { ascending: false }).limit(40)",
    ),
    (
        "supabase.from('chat_messages').select('*').order('created_at', { ascending: true })",
        "supabase.from('chat_messages').select('id,conversation_id,sender,text,body,created_at').order('created_at', { ascending: false }).limit(300)",
    ),
    (
        "supabase.from('chat_messages').select('*').order('created_at', { ascending: false })",
        "supabase.from('chat_messages').select('id,conversation_id,sender,text,body,created_at').order('created_at', { ascending: false }).limit(300)",
    ),
    (".limit(800)", ".limit(300)"),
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
]
for a, b in replacements:
    if a in t:
        t = t.replace(a, b)

t2, n = re.subn(
    r"supabase\.from\('chat_messages'\)\.select\([^)]*\)\.order\('created_at',\s*\{\s*ascending:\s*(?:true|false)\s*\}\)(?:\.limit\(\d+\))+"
    ,
    "supabase.from('chat_messages').select('id,conversation_id,sender,text,body,created_at').order('created_at', { ascending: false }).limit(300)",
    t,
)
t = t2
if n:
    print("rewrote chat_messages limit", n)

t = t.replace("action,action_value,actions,description", "action,action_value,description")
t = t.replace(")).limit(", ").limit(")

if t != orig:
    p.write_text(t, encoding="utf-8")
    print("slow_polls: patched PlatformContext (egress-guard v2)")
else:
    print("slow_polls: already optimized or patterns missing")
