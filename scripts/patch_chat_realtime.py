#!/usr/bin/env python3
"""Chat realtime + newest-first message fetch + optimistic send."""
from pathlib import Path
import re

p = Path("src/context/PlatformContext.tsx")
if not p.exists() or p.stat().st_size < 5000:
    print("skip: no PlatformContext")
    raise SystemExit(0)
t = p.read_text()

# Normalize chat_messages select: NEWEST 800 (desc). Sort per-conversation ASC below.
t2, n = re.subn(
    r"supabase\.from\('chat_messages'\)\.select\([^)]*\)\.order\('created_at',\s*\{\s*ascending:\s*(?:true|false)\s*\}\)(?:\)\.limit\(\d+\))*(?:\.limit\(\d+\))*",
    "supabase.from('chat_messages').select('id,conversation_id,sender,text,body,created_at').order('created_at', { ascending: false }).limit(800)",
    t,
)
t = t2
print("normalized chat_messages select", n)

t = t.replace(")).limit(", ").limit(")
t = t.replace("action,action_value,actions,description", "action,action_value,description")

# Messenger-style sort in byConv (oldest first in each thread)
if "Messenger-style" not in t:
    old = """      for (const m of messages) {
        const cid = (m as ChatMessage & { conversation_id?: string }).conversation_id || '';
        if (!byConv[cid]) byConv[cid] = [];
        byConv[cid].push(m);
      }"""
    new = """      for (const m of messages) {
        const cid = (m as ChatMessage & { conversation_id?: string }).conversation_id || '';
        if (!byConv[cid]) byConv[cid] = [];
        byConv[cid].push(m);
      }
      // Messenger-style: oldest first, newest at bottom
      for (const cid of Object.keys(byConv)) {
        byConv[cid].sort((a, b) => {
          const ta = new Date(a.created_at || 0).getTime();
          const tb = new Date(b.created_at || 0).getTime();
          return ta - tb;
        });
      }"""
    if old in t:
        t = t.replace(old, new)
        print("sort ok")
    else:
        # Minified / alternate spacing — inject sort after byConv push loop if present
        alt = re.search(
            r"(for \(const m of (?:msgs|messages)\) \{[\s\S]*?byConv\[cid\]\.push\(m\);\s*\})",
            t,
        )
        if alt and "Messenger-style" not in t:
            inject = alt.group(1) + """
      // Messenger-style: oldest first, newest at bottom
      for (const cid of Object.keys(byConv)) {
        byConv[cid].sort((a, b) => {
          const ta = new Date(a.created_at || 0).getTime();
          const tb = new Date(b.created_at || 0).getTime();
          return ta - tb;
        });
      }"""
            t = t[: alt.start()] + inject + t[alt.end() :]
            print("sort ok (alt)")
        else:
            print("sort pattern miss")

# CHAT_REALTIME_V1
if "CHAT_REALTIME_V1" not in t and "nexus-chat-rt" not in t:
    markers = [
        """  useEffect(() => {
    if (!isSupabaseConfigured) return;
    const id = window.setInterval(() => { void refreshPlatform(); }, 180000);
    return () => window.clearInterval(id);
  }, [refreshPlatform]);""",
        """  useEffect(() => {
    if (!isSupabaseConfigured) return;
    const id = window.setInterval(() => { void refreshPlatform(); }, 3000);
    return () => window.clearInterval(id);
  }, [refreshPlatform]);""",
    ]
    chat_rt = """

  // CHAT_REALTIME_V1 — new chats + messages without full page refresh
  useEffect(() => {
    if (!isSupabaseConfigured || !supabase) return;
    let alive = true;
    let debounce: number | null = null;
    const kick = () => {
      if (debounce != null) window.clearTimeout(debounce);
      debounce = window.setTimeout(() => {
        if (alive) void refreshPlatform();
      }, 200);
    };
    let channel: ReturnType<NonNullable<typeof supabase>['channel']> | null = null;
    try {
      channel = supabase
        .channel('nexus-chat-rt')
        .on('postgres_changes', { event: '*', schema: 'public', table: 'chat_conversations' }, () => kick())
        .on('postgres_changes', { event: '*', schema: 'public', table: 'chat_messages' }, () => kick())
        .subscribe();
    } catch (err) {
      console.warn('chat realtime unavailable', err);
    }
    const poll = window.setInterval(() => {
      if (alive) void refreshPlatform();
    }, 5000);
    return () => {
      alive = false;
      if (debounce != null) window.clearTimeout(debounce);
      window.clearInterval(poll);
      try {
        if (channel && supabase) void supabase.removeChannel(channel);
      } catch {
        /* ignore */
      }
    };
  }, [refreshPlatform]);"""
    for marker in markers:
        if marker in t:
            t = t.replace(marker, marker + chat_rt)
            print("realtime ok")
            break
    else:
        print("realtime marker miss")

if "OPTIMISTIC_CHAT_V1" not in t:
    old_c = """      await refreshPlatform();
      return data as ChatConversation;"""
    new_c = """      // OPTIMISTIC_CHAT_V1
      setConversations((prev) => {
        const exists = prev.some((c) => c.id === (data as ChatConversation).id);
        if (exists) return prev;
        return [{ ...(data as ChatConversation), messages: [] }, ...prev];
      });
      await refreshPlatform();
      return data as ChatConversation;"""
    if old_c in t:
        t = t.replace(old_c, new_c, 1)
        print("optimistic create ok")

# Optimistic send so bubbles show immediately (before refresh)
if "OPTIMISTIC_SEND_V1" not in t:
    old_send = """    if (supabase) {
      await supabase.from('chat_messages').insert({ conversation_id: conversationId, text, sender });
      await supabase.from('chat_conversations').update({ preview: msg.text.slice(0, 120), status: 'active', unread: sender === 'customer' ? 1 : 0, updated_at: new Date().toISOString() }).eq('id', conversationId);
      await refreshPlatform();
    } else {
      setConversations((prev) => prev.map((c) => c.id === conversationId ? { ...c, messages: [...(c.messages || []), msg], preview: msg.text, status: 'active' as const, unread: sender === 'customer' ? (c.unread || 0) + 1 : 0 } : c));
    }"""
    new_send = """    // OPTIMISTIC_SEND_V1 — show bubble immediately, then sync
    setConversations((prev) =>
      prev.map((c) =>
        c.id === conversationId
          ? {
              ...c,
              messages: [...(c.messages || []), msg],
              preview: msg.text.slice(0, 120),
              status: 'active' as const,
              unread: sender === 'customer' ? (c.unread || 0) + 1 : 0,
              updated_at: new Date().toISOString(),
            }
          : c,
      ),
    );
    if (supabase) {
      try {
        await supabase.from('chat_messages').insert({ conversation_id: conversationId, text, sender });
        await supabase
          .from('chat_conversations')
          .update({
            preview: msg.text.slice(0, 120),
            status: 'active',
            unread: sender === 'customer' ? 1 : 0,
            updated_at: new Date().toISOString(),
          })
          .eq('id', conversationId);
      } catch (err) {
        console.error('sendChatMessage', err);
      }
      try {
        await refreshPlatform();
      } catch {
        /* keep optimistic */
      }
    }"""
    if old_send in t:
        t = t.replace(old_send, new_send, 1)
        print("optimistic send ok")
    else:
        print("optimistic send pattern miss")

p.write_text(t)
print("done", len(t), "has RT", "CHAT_REALTIME_V1" in t or "nexus-chat-rt" in t)
if ")).limit" in t:
    print("WARN still has )).limit")
else:
    print("clean parens")
