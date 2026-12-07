#!/usr/bin/env python3
"""ASSIST_SEND_GUARD_V12 — rewrite sendChatMessage if type-signature was corrupted
by earlier ASSIST_SEND_GUARD inject (Expected ')' found '===').
Also unlocks assistants via __ASSIST_OK__ + localStorage.
"""
from pathlib import Path
import re

NEW_FN = r'''  const sendChatMessage = async (
    conversationId: string,
    text: string,
    sender: 'agent' | 'customer',
    opts?: { agentId?: string; agentName?: string },
  ) => {
    // ASSIST_SEND_GUARD_V12
    if (sender === 'agent') {
      const conv = conversations.find((c) => c.id === conversationId);
      const aid = (opts && opts.agentId) || user?.id || '';
      if (conv?.agent_id && aid && conv.agent_id !== aid) {
        const assistants: string[] = [...(conv.assistant_ids || [])];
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
      if (!isSysAssist && cur !== 'ended' && cur !== 'archived' && cur !== 'on_hold') {
        upd.status = 'active';
        upd.unread = sender === 'customer' ? 1 : 0;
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


def main() -> None:
    p = Path("src/context/PlatformContext.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip PC")
        return
    s = p.read_text()
    broken = "opts?: {\n    // ASSIST_SEND_GUARD" in s or "opts?: {\n    // ASSIST_SEND_GUARD_V1" in s
    if "ASSIST_SEND_GUARD_V12" in s and not broken:
        print("already V12 clean")
        return
    patterns = [
        r"  const sendChatMessage = async \(conversationId: string, text: string, sender: 'agent' \| 'customer', opts\?: \{[\s\S]*?\n  \};",
        r"  const sendChatMessage = async \([\s\S]*?opts\?: \{[\s\S]*?\n  \};",
    ]
    for pat in patterns:
        m = re.search(pat, s)
        if m:
            s = s[: m.start()] + NEW_FN + s[m.end() :]
            print("rewrote sendChatMessage")
            break
    else:
        print("WARN pattern miss")
        return
    p.write_text(s)
    print("PC braces", s.count("{") - s.count("}"))
    print("patch_assist_send_guard_v12 done")


if __name__ == "__main__":
    main()
