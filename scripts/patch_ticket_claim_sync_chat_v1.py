#!/usr/bin/env python3
"""TICKET_CLAIM_SYNC_CHAT_V1:
When an agent claims a ticket in Tickets tab, auto-claim linked Live Chat
conversations (same ticket_id) for that agent.
"""
from pathlib import Path
import re


def patch_tickets_page() -> None:
    p = Path("src/components/TicketsPage.tsx")
    if not p.exists() or p.stat().st_size < 2000:
        print("skip TicketsPage")
        return
    s = p.read_text()
    if "TICKET_CLAIM_SYNC_CHAT_V1" in s:
        print("TicketsPage already")
        return

    if "usePlatform" not in s:
        s = s.replace(
            "import { useTickets } from '../context/TicketContext';",
            "import { useTickets } from '../context/TicketContext';\nimport { usePlatform } from '../context/PlatformContext';",
            1,
        )

    if "claimChat" not in s:
        s = s.replace(
            "const { tickets, loading, updateTicket, softDeleteTicket, currentAgent } = useTickets();",
            """const { tickets, loading, updateTicket, softDeleteTicket, currentAgent } = useTickets();
  // TICKET_CLAIM_SYNC_CHAT_V1
  const { conversations, claimChat, refreshPlatform } = usePlatform();""",
            1,
        )
        if "TICKET_CLAIM_SYNC_CHAT_V1" not in s:
            m = re.search(r"const \{[^}]*\} = useTickets\(\);", s)
            if m and "claimChat" not in s:
                s = s.replace(
                    m.group(0),
                    m.group(0)
                    + "\n  // TICKET_CLAIM_SYNC_CHAT_V1\n  const { conversations, claimChat, refreshPlatform } = usePlatform();",
                    1,
                )

    old_claim = """  const claimTicket = async (id: string, e?: { stopPropagation: () => void }) => {
    e?.stopPropagation();
    if (!currentAgent?.id) return;
    await updateTicket(id, { assignee_id: currentAgent.id, status: 'open' as Status }, { silent: true });
  };"""

    new_claim = """  // TICKET_CLAIM_SYNC_CHAT_V1 — claim ticket + linked Live Chat(s)
  const claimTicket = async (id: string, e?: { stopPropagation: () => void }) => {
    e?.stopPropagation();
    if (!currentAgent?.id) return;
    await updateTicket(id, { assignee_id: currentAgent.id, status: 'open' as Status }, { silent: true });
    try {
      const ticket = tickets.find((t) => t.id === id);
      const matches = (conversations || []).filter((c) => {
        const st = (c.status || '').toLowerCase();
        if (st === 'ended' || st === 'archived') return false;
        const tid = (c.ticket_id || '').toString();
        if (tid && (tid === id || tid === ticket?.id)) return true;
        if (tid && id && tid.toLowerCase() === id.toLowerCase()) return true;
        return false;
      });
      for (const c of matches) {
        if ((c.agent_id || '') === currentAgent.id) continue;
        try {
          await claimChat(c.id, currentAgent.id);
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
      console.warn('ticket claim sync chat', err);
    }
  };"""

    if old_claim in s:
        s = s.replace(old_claim, new_claim, 1)
        print("claimTicket synced")
    else:
        m = re.search(
            r"const claimTicket = async \(id: string, e\?: \{ stopPropagation: \(\) => void \}\) => \{[\s\S]*?\n  \};",
            s,
        )
        if m:
            s = s[: m.start()] + new_claim + s[m.end() :]
            print("claimTicket regex replaced")
        else:
            print("claimTicket pattern miss")

    p.write_text(s)
    print("TicketsPage braces", s.count("{") - s.count("}"))


def patch_ticket_context() -> None:
    p = Path("src/context/TicketContext.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip TicketContext")
        return
    s = p.read_text()
    if "TICKET_CLAIM_SYNC_CHAT_V1" in s:
        print("TicketContext already")
        return

    marker = "TICKET_CLAIM_SYNC_CHAT_V1"
    inject = """
      // TICKET_CLAIM_SYNC_CHAT_V1 — if assignee set, claim open chats for this ticket
      try {
        const newAssignee = (updates as { assignee_id?: string | null }).assignee_id;
        if (supabase && newAssignee) {
          const { data: chats } = await supabase
            .from('chat_conversations')
            .select('id, agent_id, status, ticket_id')
            .eq('ticket_id', id)
            .limit(20);
          for (const ch of chats || []) {
            const st = String(ch.status || '').toLowerCase();
            if (st === 'ended' || st === 'archived') continue;
            if (ch.agent_id === newAssignee) continue;
            await supabase
              .from('chat_conversations')
              .update({ agent_id: newAssignee, status: st === 'waiting' ? 'active' : ch.status, updated_at: new Date().toISOString() })
              .eq('id', ch.id);
          }
        }
      } catch (e) {
        console.warn('ticket claim sync chat ctx', e);
      }
"""

    m_fn = re.search(r"const updateTicket = async \([\s\S]*?\n  \};", s)
    if not m_fn:
        m_fn = re.search(r"async function updateTicket\([\s\S]*?\n  \}", s)
    if m_fn and marker not in m_fn.group(0):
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

    p.write_text(s)
    print("TicketContext braces", s.count("{") - s.count("}"))


def main() -> None:
    patch_tickets_page()
    patch_ticket_context()
    print("patch_ticket_claim_sync_chat_v1 done")


if __name__ == "__main__":
    main()
