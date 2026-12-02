#!/usr/bin/env python3
"""LIVECHAT_END_FIX_V2:
- Confirm/Reject end-request actually works
- sendChatMessage must not force status back to active for system end markers or when already ended
- Confirm ends chat (status archived/ended) on both sides
- Agent avatar on customer Live Chat bubbles (sync from agents + desk presence)
"""
from pathlib import Path
import re


def patch_platform() -> None:
    p = Path("src/context/PlatformContext.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip PlatformContext")
        return
    s = p.read_text()
    if "SEND_MSG_PRESERVE_ENDED_V2" in s:
        print("Platform already")
        return

    old = """  const sendChatMessage = async (conversationId: string, text: string, sender: 'agent' | 'customer') => {
    const msg: ChatMessage = { id: `m-${Date.now()}`, text, sender, created_at: new Date().toISOString() };
    if (supabase) {
      await supabase.from('chat_messages').insert({ conversation_id: conversationId, text, sender });
      await supabase.from('chat_conversations').update({ preview: msg.text.slice(0, 120), status: 'active', unread: sender === 'customer' ? 1 : 0, updated_at: new Date().toISOString() }).eq('id', conversationId);
      await refreshPlatform();
    } else {
      setConversations((prev) => prev.map((c) => c.id === conversationId ? { ...c, messages: [...(c.messages || []), msg], preview: msg.text, status: 'active' as const, unread: sender === 'customer' ? (c.unread || 0) + 1 : 0 } : c));
    }
  };"""

    new = """  const sendChatMessage = async (conversationId: string, text: string, sender: 'agent' | 'customer') => {
    // SEND_MSG_PRESERVE_ENDED_V2 — never reopen ended/archived chats; skip status bump for system markers
    const msg: ChatMessage = { id: `m-${Date.now()}`, text, sender, created_at: new Date().toISOString() };
    const isSystemEnd = /\\[\\[NEXUS_END_/.test(text || '');
    const prev = conversations.find((c) => c.id === conversationId);
    const prevSt = String(prev?.status || '').toLowerCase();
    const alreadyDone = prevSt === 'ended' || prevSt === 'archived';
    if (supabase) {
      const { error: insErr } = await supabase.from('chat_messages').insert({ conversation_id: conversationId, text, sender });
      if (insErr) console.warn('chat_messages insert', insErr);
      const patch: Record<string, unknown> = {
        preview: isSystemEnd ? (prev?.preview || msg.text.slice(0, 120)) : msg.text.slice(0, 120),
        unread: sender === 'customer' ? 1 : 0,
        updated_at: new Date().toISOString(),
      };
      if (!isSystemEnd && !alreadyDone) patch.status = 'active';
      const { error: upErr } = await supabase.from('chat_conversations').update(patch).eq('id', conversationId);
      if (upErr) console.warn('chat_conversations update', upErr);
      setConversations((prevList) =>
        prevList.map((c) =>
          c.id === conversationId
            ? {
                ...c,
                messages: [...(c.messages || []), msg],
                preview: (patch.preview as string) || c.preview,
                status: (patch.status as ChatConversation['status']) || c.status,
                unread: sender === 'customer' ? (c.unread || 0) + 1 : 0,
              }
            : c,
        ),
      );
      try {
        await refreshPlatform();
      } catch {
        /* ignore */
      }
    } else {
      setConversations((prevList) =>
        prevList.map((c) =>
          c.id === conversationId
            ? {
                ...c,
                messages: [...(c.messages || []), msg],
                preview: msg.text,
                status: alreadyDone || isSystemEnd ? c.status : ('active' as const),
                unread: sender === 'customer' ? (c.unread || 0) + 1 : 0,
              }
            : c,
        ),
      );
    }
  };"""

    if old in s:
        s = s.replace(old, new, 1)
        print("sendChatMessage fixed")
    else:
        if "status: 'active', unread: sender === 'customer'" in s and "SEND_MSG_PRESERVE_ENDED_V2" not in s:
            s = s.replace(
                "await supabase.from('chat_conversations').update({ preview: msg.text.slice(0, 120), status: 'active', unread: sender === 'customer' ? 1 : 0, updated_at: new Date().toISOString() }).eq('id', conversationId);",
                """// SEND_MSG_PRESERVE_ENDED_V2
      const isSystemEnd = /\\[\\[NEXUS_END_/.test(text || '');
      const prev = conversations.find((c) => c.id === conversationId);
      const prevSt = String(prev?.status || '').toLowerCase();
      const alreadyDone = prevSt === 'ended' || prevSt === 'archived';
      const patch: Record<string, unknown> = { preview: msg.text.slice(0, 120), unread: sender === 'customer' ? 1 : 0, updated_at: new Date().toISOString() };
      if (!isSystemEnd && !alreadyDone) patch.status = 'active';
      await supabase.from('chat_conversations').update(patch).eq('id', conversationId);
      setConversations((prevList) => prevList.map((c) => c.id === conversationId ? { ...c, messages: [...(c.messages || []), msg], preview: msg.text, status: (patch.status as ChatConversation['status']) || c.status } : c));""",
                1,
            )
            print("sendChatMessage soft fixed")
        else:
            print("sendChatMessage pattern miss")

    p.write_text(s)
    print("PC braces", s.count("{") - s.count("}"))


def patch_agent_handlers() -> None:
    p = Path("src/components/LiveChatPage.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip LCP")
        return
    s = p.read_text()

    old_confirm = """  const confirmEndChat = async () => {
    if (!selected) return;
    try {
      await sendChatMessage(selected.id, END_OK + ' Agent ended this chat.', 'agent');
      await setChatStatus(selected.id, 'ended');
    } catch (e) {
      console.warn(e);
    }
  };

  const rejectEndChat = async () => {
    if (!selected) return;
    try {
      await sendChatMessage(selected.id, END_REJ + ' Agent kept this chat open.', 'agent');
    } catch (e) {
      console.warn(e);
    }
  };"""

    new_confirm = """  // LIVECHAT_END_FIX_V2 — status first, then marker message; reject clears request only
  const [endActionBusy, setEndActionBusy] = useState(false);
  const confirmEndChat = async () => {
    if (!selected || endActionBusy) return;
    setEndActionBusy(true);
    const id = selected.id;
    try {
      await setChatStatus(id, 'ended');
      try {
        await sendChatMessage(id, END_OK + ' Agent ended this chat.', 'agent');
      } catch {
        /* status already ended */
      }
    } catch (e) {
      console.warn('confirmEndChat', e);
    } finally {
      setEndActionBusy(false);
    }
  };

  const rejectEndChat = async () => {
    if (!selected || endActionBusy) return;
    setEndActionBusy(true);
    const id = selected.id;
    try {
      await sendChatMessage(id, END_REJ + ' Agent kept this chat open.', 'agent');
    } catch (e) {
      console.warn('rejectEndChat', e);
    } finally {
      setEndActionBusy(false);
    }
  };"""

    if old_confirm in s:
        s = s.replace(old_confirm, new_confirm, 1)
        print("confirm/reject handlers fixed")
    elif "confirmEndChat" in s and "LIVECHAT_END_FIX_V2" not in s:
        s = re.sub(
            r"const confirmEndChat = async \(\) => \{[\s\S]*?\n  \};\n\n  const rejectEndChat = async \(\) => \{[\s\S]*?\n  \};",
            new_confirm.strip(),
            s,
            count=1,
        )
        print("confirm/reject regex fixed")
    else:
        print("confirm pattern miss or already")

    s = s.replace(
        """onClick={() => void rejectEndChat()}
                      className="text-xs font-medium px-3 py-1.5 rounded-lg border border-white/20 text-zinc-200 hover:bg-white/5"
                    >
                      Reject
                    </button>
                    <button
                      type="button"
                      onClick={() => void confirmEndChat()}
                      className="text-xs font-semibold px-3 py-1.5 rounded-lg bg-emerald-500 text-white hover:bg-emerald-400"
                    >
                      Confirm end
                    </button>""",
        """onClick={() => void rejectEndChat()}
                      disabled={endActionBusy}
                      className="text-xs font-medium px-3 py-1.5 rounded-lg border border-white/20 text-zinc-200 hover:bg-white/5 disabled:opacity-50"
                    >
                      Reject
                    </button>
                    <button
                      type="button"
                      onClick={() => void confirmEndChat()}
                      disabled={endActionBusy}
                      className="text-xs font-semibold px-3 py-1.5 rounded-lg bg-emerald-500 text-white hover:bg-emerald-400 disabled:opacity-50"
                    >
                      {endActionBusy ? 'Working…' : 'Confirm end'}
                    </button>""",
        1,
    )

    s = re.sub(
        r"import \{([^}]+)\} from 'react';",
        lambda m: (
            "import { " + m.group(1).strip().rstrip(",") + ", useState } from 'react';"
            if "useState" not in m.group(1)
            else m.group(0)
        ),
        s,
        count=1,
    )

    p.write_text(s)
    print("LCP braces", s.count("{") - s.count("}"))


def patch_portal_agent_avatar() -> None:
    p = Path("src/components/PortalLiveChat.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip PLC")
        return
    s = p.read_text()

    if "resolveChatAgentAvatar" not in s and "chatAgent" not in s:
        inject = """
  // LIVECHAT_END_FIX_V2 — agent avatar for bubbles
  const chatAgent = useMemo(() => {
    const id = conversation?.agent_id;
    if (!id) return null;
    const fromAgents = (agents || []).find((a) => a.id === id || (a as { user_id?: string }).user_id === id);
    const fromDesk = (deskAgents || []).find((a) => a.id === id);
    if (!fromAgents && !fromDesk) return null;
    const merged = {
      ...(fromAgents || {}),
      ...(fromDesk || {}),
      id: (fromAgents || fromDesk)!.id,
      name: (fromAgents || fromDesk)!.name || 'Agent',
      avatar_url: (fromAgents as { avatar_url?: string } | undefined)?.avatar_url
        || (fromDesk as { avatar_url?: string } | undefined)?.avatar_url
        || null,
      initials: (fromAgents as { initials?: string } | undefined)?.initials
        || ((fromAgents || fromDesk)!.name || 'AG').slice(0, 2).toUpperCase(),
    };
    return merged;
  }, [conversation?.agent_id, agents, deskAgents]);
"""
        if "const endRequestPending = useMemo" in s:
            s = s.replace("const endRequestPending = useMemo", inject + "\n  const endRequestPending = useMemo", 1)
            print("chatAgent memo")
        elif "const conversation =" in s:
            m = re.search(r"const conversation = [\s\S]*?\n", s)
            if m:
                s = s[: m.end()] + inject + s[m.end() :]
                print("chatAgent memo alt")

    old_ag = """              {!mine && (
                <div className="shrink-0 mb-0.5">
                  <div className="w-8 h-8 rounded-full bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center text-[10px] font-bold text-white ring-2 ring-white/20">
                    AG
                  </div>
                </div>
              )}"""

    new_ag = """              {!mine && (
                <div className="shrink-0 mb-0.5">
                  {chatAgent?.avatar_url ? (
                    <img
                      src={String(chatAgent.avatar_url)}
                      alt=""
                      className="w-8 h-8 rounded-full object-cover ring-2 ring-white/20"
                    />
                  ) : (
                    <div className="w-8 h-8 rounded-full bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center text-[10px] font-bold text-white ring-2 ring-white/20">
                      {(chatAgent?.initials || chatAgent?.name || 'AG').toString().slice(0, 2).toUpperCase()}
                    </div>
                  )}
                </div>
              )}"""

    if old_ag in s:
        s = s.replace(old_ag, new_ag, 1)
        print("agent bubble avatar")
    else:
        print("AG bubble pattern miss")

    if "deskAgents" not in s:
        if "from '../lib/deskPresence'" not in s:
            s = "import { watchDeskPresence, type DeskAgent } from '../lib/deskPresence';\n" + s
        if "const [deskAgents" not in s:
            s = s.replace(
                "const [chatId, setChatId]",
                "const [deskAgents, setDeskAgents] = useState<DeskAgent[]>([]);\n  useEffect(() => watchDeskPresence(setDeskAgents), []);\n  const [chatId, setChatId]",
                1,
            )
            print("deskAgents wired")

    p.write_text(s)
    print("PLC braces", s.count("{") - s.count("}"))


def main() -> None:
    patch_platform()
    patch_agent_handlers()
    patch_portal_agent_avatar()
    print("patch_livechat_end_fix_v2 done")


if __name__ == "__main__":
    main()
