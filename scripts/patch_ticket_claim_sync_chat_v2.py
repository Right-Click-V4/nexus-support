#!/usr/bin/env python3
"""TICKET_CLAIM_SYNC_CHAT_V2
When an agent claims/assigns a ticket in Tickets tab, claim linked Live Chat(s).

Fixes v1 gaps:
- Match chat.ticket_id to ticket.id (NX-####) reliably
- Direct supabase + local state update if claimChat missing/fails
- LiveChat: if chat unclaimed but linked ticket is assigned to current agent, auto-claim on open
"""
from pathlib import Path
import re


def patch_tickets_page() -> None:
    p = Path("src/components/TicketsPage.tsx")
    if not p.exists() or p.stat().st_size < 2000:
        print("skip TicketsPage")
        return
    s = p.read_text()
    if "TICKET_CLAIM_SYNC_CHAT_V2" in s:
        print("TicketsPage already")
        return

    if "usePlatform" not in s:
        s = s.replace(
            "import { useTickets } from '../context/TicketContext';",
            "import { useTickets } from '../context/TicketContext';\nimport { usePlatform } from '../context/PlatformContext';",
            1,
        )

    if "claimChat" not in s or "usePlatform()" not in s:
        m = re.search(r"const \{[^}]*\} = useTickets\(\);", s)
        if m:
            insert = (
                m.group(0)
                + "\n  // TICKET_CLAIM_SYNC_CHAT_V2\n"
                + "  const { conversations, claimChat, refreshPlatform, setConversations } = usePlatform() as any;"
            )
            if "TICKET_CLAIM_SYNC_CHAT_V1" in s or "conversations, claimChat" in s:
                s = re.sub(
                    r"\n  // TICKET_CLAIM_SYNC_CHAT_V1\n  const \{ conversations, claimChat, refreshPlatform \} = usePlatform\(\);",
                    "\n  // TICKET_CLAIM_SYNC_CHAT_V2\n  const { conversations, claimChat, refreshPlatform, setConversations } = usePlatform() as any;",
                    s,
                    count=1,
                )
            else:
                s = s.replace(m.group(0), insert, 1)
            print("wired usePlatform")

    claim_body = r'''  // TICKET_CLAIM_SYNC_CHAT_V2 — claim ticket + every linked Live Chat
  const claimTicket = async (id: string, e?: { stopPropagation: () => void }) => {
    e?.stopPropagation();
    if (!currentAgent?.id) return;
    await updateTicket(id, { assignee_id: currentAgent.id, status: 'open' as Status }, { silent: true });
    try {
      const ticket = tickets.find((t) => t.id === id);
      const keys = new Set(
        [id, ticket?.id, (ticket as { number?: string } | undefined)?.number]
          .map((x) => String(x || '').trim())
          .filter(Boolean)
          .map((x) => x.toLowerCase()),
      );
      const matches = (conversations || []).filter((c: any) => {
        const st = String(c.status || '').toLowerCase();
        if (st === 'ended' || st === 'archived') return false;
        const tid = String(c.ticket_id || '').trim().toLowerCase();
        if (!tid) return false;
        return keys.has(tid);
      });
      for (const c of matches) {
        if (String(c.agent_id || '') === String(currentAgent.id)) continue;
        try {
          if (typeof claimChat === 'function') {
            await claimChat(c.id, currentAgent.id);
          } else if (typeof setConversations === 'function') {
            setConversations((prev: any[]) =>
              prev.map((x) =>
                x.id === c.id
                  ? { ...x, agent_id: currentAgent.id, status: x.status === 'waiting' ? 'active' : x.status }
                  : x,
              ),
            );
          }
        } catch (err) {
          console.warn('claimChat after ticket claim', err);
        }
      }
      try {
        await refreshPlatform?.();
      } catch {
        /* ignore */
      }
    } catch (err) {
      console.warn('ticket claim → chat sync', err);
    }
  };'''

    m = re.search(
        r"(?:// TICKET_CLAIM_SYNC_CHAT_V1[^\n]*\n)?\s*const claimTicket = async \(id: string, e\?: \{ stopPropagation: \(\) => void \}\) => \{[\s\S]*?\n  \};",
        s,
    )
    if m:
        s = s[: m.start()] + claim_body + s[m.end() :]
        print("claimTicket replaced")
    else:
        print("claimTicket pattern miss")

    if "TICKET_CLAIM_SYNC_CHAT_V2" not in s:
        s = "/* TICKET_CLAIM_SYNC_CHAT_V2 */\n" + s

    p.write_text(s)
    print("TicketsPage braces", s.count("{") - s.count("}"))


def patch_ticket_context() -> None:
    p = Path("src/context/TicketContext.tsx")
    if not p.exists() or p.stat().st_size < 2000 or "SEE_LOCAL_FILE" in p.read_text()[:80]:
        print("skip TicketContext stub")
        return
    s = p.read_text()
    if "TICKET_CLAIM_SYNC_CHAT_V2" in s:
        print("TicketContext already")
        return

    inject = """
      // TICKET_CLAIM_SYNC_CHAT_V2 — when assignee is set, claim linked chats by ticket_id
      try {
        const newAssignee = (updates as { assignee_id?: string | null }).assignee_id;
        if (newAssignee && supabase) {
          const { data: chats } = await supabase
            .from('chat_conversations')
            .select('id, agent_id, status, ticket_id')
            .eq('ticket_id', id);
          for (const ch of chats || []) {
            const st = String(ch.status || '').toLowerCase();
            if (st === 'ended' || st === 'archived') continue;
            if (ch.agent_id === newAssignee) continue;
            await supabase
              .from('chat_conversations')
              .update({
                agent_id: newAssignee,
                status: st === 'waiting' ? 'active' : ch.status,
                updated_at: new Date().toISOString(),
              })
              .eq('id', ch.id);
          }
        }
      } catch (e) {
        console.warn('ticket claim sync chat ctx v2', e);
      }
"""
    m_fn = re.search(r"const updateTicket = async \([\s\S]*?\n  \};", s)
    if not m_fn:
        m_fn = re.search(r"async function updateTicket\([\s\S]*?\n  \}", s)
    if m_fn and "TICKET_CLAIM_SYNC_CHAT_V2" not in m_fn.group(0):
        body = m_fn.group(0)
        if body.rstrip().endswith("};"):
            new_body = body[:-2] + inject + "  };"
            s = s[: m_fn.start()] + new_body + s[m_fn.end() :]
            print("TicketContext updateTicket sync")
        elif body.rstrip().endswith("}"):
            new_body = body[:-1] + inject + "  }"
            s = s[: m_fn.start()] + new_body + s[m_fn.end() :]
            print("TicketContext updateTicket sync alt")
    else:
        print("TicketContext inject miss or already")

    if "TICKET_CLAIM_SYNC_CHAT_V2" not in s:
        s = s.replace("const updateTicket = async", "// TICKET_CLAIM_SYNC_CHAT_V2\n  const updateTicket = async", 1)

    p.write_text(s)
    print("TicketContext braces", s.count("{") - s.count("}"))


def patch_livechat_auto_claim() -> None:
    p = Path("src/components/LiveChatPage.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip LC")
        return
    s = p.read_text()
    if "TICKET_CLAIM_SYNC_CHAT_V2_AUTO" in s:
        print("LC already")
        return

    effect = """
  // TICKET_CLAIM_SYNC_CHAT_V2_AUTO — ticket already assigned to me → claim open chat
  useEffect(() => {
    if (!selectedId || !currentAgent?.id) return;
    const conv = conversations.find((c) => c.id === selectedId);
    if (!conv) return;
    if (conv.agent_id) return;
    const tid = String(conv.ticket_id || '').trim();
    if (!tid) return;
    try {
      const list = (typeof tickets !== 'undefined' ? tickets : []) as Array<{ id: string; assignee_id?: string }>;
      const t = list.find((x) => String(x.id).toLowerCase() === tid.toLowerCase());
      if (!t || !t.assignee_id) return;
      if (String(t.assignee_id) !== String(currentAgent.id)) return;
      void (async () => {
        try {
          if (typeof claimChat === 'function') await claimChat(conv.id, currentAgent.id);
        } catch (e) {
          console.warn('auto claim from ticket assignee', e);
        }
      })();
    } catch {
      /* ignore */
    }
  }, [selectedId, currentAgent?.id, conversations]);
"""
    if "tickets" not in s[s.find("useTickets") : s.find("useTickets") + 220]:
        s = s.replace(
            "const { currentAgent, createTicket, findTicket, agents, customers } = useTickets();",
            "const { currentAgent, createTicket, findTicket, agents, customers, tickets } = useTickets();",
            1,
        )
        if ", tickets }" not in s and "useTickets()" in s:
            s = re.sub(
                r"const \{([^}]+)\} = useTickets\(\);",
                lambda m: (
                    m.group(0)
                    if "tickets" in m.group(1)
                    else "const { " + m.group(1).strip() + ", tickets } = useTickets();"
                ),
                s,
                count=1,
            )

    if "const selected = conversations.find" in s:
        s = s.replace(
            "  const selected = conversations.find",
            effect + "\n  const selected = conversations.find",
            1,
        )
        print("LC auto-claim effect")
    else:
        s = s.replace(
            "  const myId = currentAgent?.id || '';",
            effect + "\n  const myId = currentAgent?.id || '';",
            1,
        )
        print("LC auto-claim effect alt")

    if "TICKET_CLAIM_SYNC_CHAT_V2" not in s:
        s = "/* TICKET_CLAIM_SYNC_CHAT_V2 */\n" + s
    p.write_text(s)
    print("LC braces", s.count("{") - s.count("}"))


def main() -> None:
    patch_tickets_page()
    patch_ticket_context()
    patch_livechat_auto_claim()
    print("patch_ticket_claim_sync_chat_v2 done")


if __name__ == "__main__":
    main()
