#!/usr/bin/env python3
"""Nuclear sendChatMessage fix: optimistic UI + text/body insert fallbacks.

Runs late in CI so assist patches cannot wipe it.
"""
from pathlib import Path
import re

p = Path('src/context/PlatformContext.tsx')
if not p.exists() or p.stat().st_size < 5000:
    print('skip no PlatformContext')
    raise SystemExit(0)

t = p.read_text()
orig = t

# 1) Ensure any chat_messages insert tries body if text fails (inline helper)
if 'SEND_MSG_FALLBACK_V2' not in t:
    # Replace simple single insert of text-only with multi-fallback helper near sendChatMessage
    # Match: await supabase.from('chat_messages').insert({ conversation_id: conversationId, text, sender ...})
    pat = re.compile(
        r"await supabase\.from\('chat_messages'\)\.insert\(\{\s*conversation_id:\s*conversationId,\s*text,?\s*sender[^}]*\}\);"
    )

    def repl_insert(m):
        return (
            "/* SEND_MSG_FALLBACK_V2 */\n"
            "      {\n"
            "        let _ins = await supabase.from('chat_messages').insert({\n"
            "          conversation_id: conversationId,\n"
            "          text,\n"
            "          sender,\n"
            "          author: opts?.agentName || null,\n"
            "        });\n"
            "        if (_ins.error) {\n"
            "          _ins = await supabase.from('chat_messages').insert({\n"
            "            conversation_id: conversationId, text, sender,\n"
            "          });\n"
            "        }\n"
            "        if (_ins.error) {\n"
            "          _ins = await supabase.from('chat_messages').insert({\n"
            "            conversation_id: conversationId, body: text, sender,\n"
            "          });\n"
            "        }\n"
            "        if (_ins.error) console.warn('sendChatMessage insert', _ins.error.message);\n"
            "      }\n"
        )

    t2, n = pat.subn(repl_insert, t, count=3)
    t = t2
    print('insert fallbacks', n)

# 2) Optimistic append before any supabase insert inside sendChatMessage
if 'OPTIMISTIC_SEND_V2' not in t:
    m = re.search(
        r"(const sendChatMessage = async[\s\S]{0,400}?const msg:[^=]*= \{[^}]+\};\s*)",
        t,
    )
    if m and 'setConversations((prev)' not in m.group(0):
        inject = m.group(1) + (
            "\n    // OPTIMISTIC_SEND_V2\n"
            "    setConversations((prev) =>\n"
            "      prev.map((c) =>\n"
            "        c.id === conversationId\n"
            "          ? {\n"
            "              ...c,\n"
            "              messages: [...(c.messages || []), msg],\n"
            "              preview: (msg.text || '').slice(0, 120),\n"
            "              status: 'active' as const,\n"
            "              unread: sender === 'customer' ? (c.unread || 0) + 1 : 0,\n"
            "              updated_at: new Date().toISOString(),\n"
            "            }\n"
            "          : c,\n"
            "      ),\n"
            "    );\n"
        )
        t = t[: m.start()] + inject + t[m.end() :]
        print('optimistic send injected')
    else:
        # broader: after msg = {...} inside sendChatMessage, before if (supabase)
        m2 = re.search(
            r"(const sendChatMessage = async[\s\S]{0,1200}?created_at: new Date\(\)\.toISOString\(\),?\s*author:[^\n]+\n\s*\};\s*)\n(\s*if \(supabase\))",
            t,
        )
        if m2 and 'OPTIMISTIC_SEND_V2' not in m2.group(0):
            inject = (
                m2.group(1)
                + "\n    // OPTIMISTIC_SEND_V2\n"
                + "    setConversations((prev) =>\n"
                + "      prev.map((c) =>\n"
                + "        c.id === conversationId\n"
                + "          ? {\n"
                + "              ...c,\n"
                + "              messages: [...(c.messages || []), msg],\n"
                + "              preview: (msg.text || '').slice(0, 120),\n"
                + "              status: 'active' as const,\n"
                + "              unread: sender === 'customer' ? (c.unread || 0) + 1 : 0,\n"
                + "              updated_at: new Date().toISOString(),\n"
                + "            }\n"
                + "          : c,\n"
                + "      ),\n"
                + "    );\n"
                + m2.group(2)
            )
            t = t[: m2.start()] + inject + t[m2.end() :]
            print('optimistic send injected (broad)')
        else:
            print('optimistic pattern miss')

# 3) Full rewrite if still the tiny original form
m = re.search(r"  const sendChatMessage = async[\s\S]*?\n  const setChatStatus = async", t)
if m and 'SEND_MSG_FALLBACK_V2' not in m.group(0) and 'body: text' not in m.group(0):
    fixed = '''  const sendChatMessage = async (
    conversationId: string,
    text: string,
    sender: 'agent' | 'customer',
    opts?: { agentId?: string; agentName?: string },
  ) => {
    if (sender === 'agent') {
      const conv = conversations.find((c) => c.id === conversationId);
      const aid = opts?.agentId || user?.id || '';
      const claimedBy = conv?.agent_id;
      if (claimedBy && aid && claimedBy !== aid) {
        const assistants = [...((conv as { assistant_ids?: string[] }).assistant_ids || [])];
        try {
          const raw = localStorage.getItem('nexus-chat-assist-' + conversationId);
          if (raw) {
            const parsed = JSON.parse(raw) as { assistants?: string[] };
            if (parsed.assistants) assistants.push(...parsed.assistants);
          }
        } catch {
          /* ignore */
        }
        if (!assistants.includes(aid)) {
          throw new Error('This chat is claimed by another agent. Request to Assist to join.');
        }
      }
    }

    const msg: ChatMessage = {
      id: `m-${Date.now()}`,
      text,
      sender,
      created_at: new Date().toISOString(),
      author: opts?.agentName,
    };

    // OPTIMISTIC_SEND_V2
    setConversations((prev) =>
      prev.map((c) =>
        c.id === conversationId
          ? {
              ...c,
              messages: [...(c.messages || []), msg],
              preview: (msg.text || '').slice(0, 120),
              status: 'active' as const,
              unread: sender === 'customer' ? (c.unread || 0) + 1 : 0,
              updated_at: new Date().toISOString(),
              agent_id:
                sender === 'agent' && (opts?.agentId || user?.id)
                  ? opts?.agentId || user?.id || c.agent_id
                  : c.agent_id,
            }
          : c,
      ),
    );

    if (!supabase) return;

    /* SEND_MSG_FALLBACK_V2 */
    let _ins = await supabase.from('chat_messages').insert({
      conversation_id: conversationId,
      text,
      sender,
      author: opts?.agentName || null,
    });
    if (_ins.error) {
      _ins = await supabase.from('chat_messages').insert({
        conversation_id: conversationId,
        text,
        sender,
      });
    }
    if (_ins.error) {
      _ins = await supabase.from('chat_messages').insert({
        conversation_id: conversationId,
        body: text,
        sender,
      });
    }
    if (_ins.error) console.warn('sendChatMessage insert', _ins.error.message);

    const _upd: Record<string, unknown> = {
      preview: (msg.text || '').slice(0, 120),
      status: 'active',
      unread: sender === 'customer' ? 1 : 0,
      updated_at: new Date().toISOString(),
    };
    if (sender === 'agent' && (opts?.agentId || user?.id)) {
      _upd.agent_id = opts?.agentId || user?.id;
      _upd.assignee_id = opts?.agentId || user?.id;
    }
    const { error: upErr } = await supabase.from('chat_conversations').update(_upd).eq('id', conversationId);
    if (upErr) {
      await supabase
        .from('chat_conversations')
        .update({
          preview: (msg.text || '').slice(0, 120),
          status: 'active',
          updated_at: new Date().toISOString(),
        })
        .eq('id', conversationId);
    }
  };

  const setChatStatus = async'''
    t = t[: m.start()] + fixed + t[m.end() :]
    print('full sendChatMessage rewrite')

if t != orig:
    p.write_text(t)
    print('fix_send_chat_message_v2 wrote', len(t))
else:
    print('fix_send_chat_message_v2 no change')
