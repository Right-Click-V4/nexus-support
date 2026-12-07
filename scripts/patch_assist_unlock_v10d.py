#!/usr/bin/env python3
"""ASSIST_UNLOCK_V10D — fix PlatformContext build break.

Root causes of deploy fail:
1) ASSIST_SEND_GUARD was injected *inside* the TypeScript opts?: { ... } type
   of sendChatMessage, producing invalid syntax (Expected ')' found '===').
2) requestAssist had an orphan } after assist-req inject (brace imbalance).

This patch rewrites sendChatMessage cleanly and removes the orphan brace.
"""
from pathlib import Path
import re


def fix_send_chat_message(s: str) -> str:
    if "ASSIST_SEND_GUARD_V1_FIXED" in s and "opts?: {\n    // ASSIST_SEND_GUARD" not in s:
        if "opts?: { agentId?: string; agentName?: string }" in s:
            print("sendChatMessage already fixed")
            return s

    new_fn = '''  const sendChatMessage = async (
    conversationId: string,
    text: string,
    sender: 'agent' | 'customer',
    opts?: { agentId?: string; agentName?: string },
  ) => {
    // ASSIST_SEND_GUARD_V1_FIXED
    if (sender === 'agent') {
      const conv = conversations.find((c) => c.id === conversationId);
      const aid = (opts && opts.agentId) || user?.id || '';
      if (conv?.agent_id && aid && conv.agent_id !== aid) {
        const assistants = [...(conv.assistant_ids || [])];
        try {
          const raw = localStorage.getItem('nexus-chat-assist-' + conversationId);
          if (raw) {
            const parsed = JSON.parse(raw) as { assistants?: string[] };
            if (parsed.assistants) assistants.push(...parsed.assistants);
          }
        } catch {}
        try {
          for (const m of conv.messages || []) {
            const t = String(m.text || '');
            if (t.startsWith('__ASSIST_OK__:')) {
              const x = t.slice('__ASSIST_OK__:'.length).trim();
              if (x) assistants.push(x);
            }
          }
        } catch {}
        const ok = assistants.some(
          (x) => x === aid || String(x).toLowerCase() === String(aid).toLowerCase(),
        );
        if (!ok) {
          throw new Error('This chat is claimed by another agent. Request to Assist to join.');
        }
      }
    }
    const isSysAssist =
      text.startsWith('__ASSIST_OK__:') ||
      text.startsWith('__ASSIST_NO__:') ||
      text.startsWith('__ASSIST_REQ__:');
    const msg: ChatMessage = {
      id: `m-${Date.now()}`,
      text,
      sender,
      created_at: new Date().toISOString(),
      author: opts?.agentName,
    };
    if (supabase) {
      await supabase.from('chat_messages').insert({
        conversation_id: conversationId,
        text,
        sender,
        author: opts?.agentName || null,
      });
      const conv = conversations.find((c) => c.id === conversationId);
      const cur = (conv?.status || '').toLowerCase();
      const upd: Record<string, unknown> = {
        preview: isSysAssist ? (conv?.preview || '') : msg.text.slice(0, 120),
        updated_at: new Date().toISOString(),
      };
      if (!isSysAssist) {
        upd.status = cur === 'ended' || cur === 'archived' ? cur : 'active';
        upd.unread = sender === 'customer' ? 1 : 0;
        if (sender === 'agent' && (opts?.agentId || user?.id)) {
          upd.agent_id = opts?.agentId || user?.id;
        }
      }
      await supabase.from('chat_conversations').update(upd).eq('id', conversationId);
      await refreshPlatform();
    } else {
      setConversations((prev) =>
        prev.map((c) =>
          c.id === conversationId
            ? {
                ...c,
                messages: [...(c.messages || []), msg],
                preview: isSysAssist ? c.preview : msg.text,
                status: (isSysAssist ? c.status : 'active') as ChatConversation['status'],
                unread: sender === 'customer' ? (c.unread || 0) + 1 : 0,
              }
            : c,
        ),
      );
    }
  };'''

    patterns = [
        r"  const sendChatMessage = async \(conversationId: string, text: string, sender: 'agent' \| 'customer', opts\?: \{[\s\S]*?\n  \};",
        r"  const sendChatMessage = async \([\s\S]*?opts\?: \{[\s\S]*?\n  \};",
    ]
    for pat in patterns:
        m = re.search(pat, s)
        if m:
            s = s[: m.start()] + new_fn + s[m.end() :]
            print("rewrote sendChatMessage")
            return s
    print("WARN sendChatMessage pattern not found")
    return s


def fix_request_assist_orphan(s: str) -> str:
    old = """    try {
      window.dispatchEvent(new CustomEvent('nexus-assist-request', { detail: { conversationId, agentId } }));
    } catch {}
    }
    setConversations((prev) =>"""
    new = """    try {
      window.dispatchEvent(new CustomEvent('nexus-assist-request', { detail: { conversationId, agentId } }));
    } catch {}
    setConversations((prev) =>"""
    if old in s:
        s = s.replace(old, new, 1)
        print("removed requestAssist orphan }")
    broken = """      writeAssistLocal(conversationId, local.assistants, local.requests);
    // ASSIST_REQ_MSG_V10
    try {
      await sendChatMessage(conversationId, '__ASSIST_REQ__:' + agentId, 'agent');
    } catch (e) {
      console.warn('assist req message', e);
    }"""
    fixed = """      writeAssistLocal(conversationId, local.assistants, local.requests);
    }
    // ASSIST_REQ_MSG_V10 / ASSIST_UNLOCK_V10D
    try {
      await sendChatMessage(conversationId, '__ASSIST_REQ__:' + agentId, 'agent');
    } catch (e) {
      console.warn('assist req message', e);
    }"""
    if broken in s:
        s = s.replace(broken, fixed, 1)
        print("closed if before ASSIST_REQ msg")
        if old in s:
            s = s.replace(old, new, 1)
            print("re-cleared orphan after close")
    return s


def main() -> None:
    p = Path("src/context/PlatformContext.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip PC")
        return
    s = p.read_text()
    if "ASSIST_UNLOCK_V10D" in s and "ASSIST_SEND_GUARD_V1_FIXED" in s:
        s2 = fix_request_assist_orphan(s)
        if s2 != s:
            p.write_text(s2)
            print("orphan fixed on already-marked file")
        print("PC braces", s2.count("{") - s2.count("}"))
        return

    s = fix_send_chat_message(s)
    s = fix_request_assist_orphan(s)
    if "ASSIST_UNLOCK_V10D" not in s:
        s = s.replace(
            "const sendChatMessage = async",
            "// ASSIST_UNLOCK_V10D\n  const sendChatMessage = async",
            1,
        )
    print("PC braces", s.count("{") - s.count("}"))
    p.write_text(s)
    print("patch_assist_unlock_v10d done")


if __name__ == "__main__":
    main()
