#!/usr/bin/env python3
"""ASSIST_UNLOCK_V11
- Unlock from __ASSIST_OK__ messages (cross-browser), localStorage, assistant_ids
- Accepted banner text + Agent Assisting badge with names
- Customer portal: claimer agent name only (no flicker between two names)
Does NOT rewrite sendChatMessage (avoids v10 syntax break).
"""
from pathlib import Path
import re


def patch_livechat() -> None:
    p = Path("src/components/LiveChatPage.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip LC")
        return
    s = p.read_text()
    if "ASSIST_UNLOCK_V11" in s:
        print("LC already")
        return
    s = "/* ASSIST_UNLOCK_V11 */\n" + s

    if "function resolveChatAgent" not in s:
        fn = """
function resolveChatAgent(
  c: { agent_id?: string } | null | undefined,
  agents: Array<{ id: string; name?: string; avatar_url?: string | null; initials?: string }> = [],
) {
  const aid = c?.agent_id;
  if (!aid) return null;
  return agents.find((a) => a.id === aid) || null;
}
"""
        i = s.find("export default function LiveChatPage")
        if i > 0:
            s = s[:i] + fn + "\n" + s[i:]
            print("injected resolveChatAgent")

    m = re.search(
        r"  const myId = currentAgent\?\.id \|\| '';\n  const ownerId =[\s\S]*?\n  const canSendAsAgent = [^;]+;",
        s,
    )
    if not m:
        print("WARN myId/canSend block not found")
    else:
        replacement = r'''  const myId = currentAgent?.id || '';
  const myIds = Array.from(
    new Set(
      [myId, (currentAgent as { user_id?: string } | null)?.user_id || '']
        .map((x) => String(x || '').trim())
        .filter(Boolean),
    ),
  );
  const ownerId = (selected as { agent_id?: string } | null)?.agent_id || '';
  // ASSIST_UNLOCK_V11 — assistants from DB + localStorage + __ASSIST_OK__ messages
  const assistantIds = (() => {
    void (typeof assistRev !== 'undefined' ? assistRev : 0);
    const ids: string[] = [];
    const push = (x: unknown) => {
      const v = String(x || '').trim();
      if (v && !ids.includes(v)) ids.push(v);
    };
    for (const x of ((selected as { assistant_ids?: string[] } | null)?.assistant_ids) || []) push(x);
    try {
      if (selected?.id) {
        const raw = localStorage.getItem('nexus-chat-assist-' + selected.id);
        if (raw) {
          const data = JSON.parse(raw) as { assistants?: string[] };
          for (const x of data.assistants || []) push(x);
        }
      }
    } catch {}
    try {
      for (const msg of selected?.messages || []) {
        const t = String(msg.text || '');
        if (t.startsWith('__ASSIST_OK__:')) push(t.slice('__ASSIST_OK__:'.length).trim());
      }
    } catch {}
    return ids;
  })();
  const pendingRequests = (() => {
    void (typeof assistRev !== 'undefined' ? assistRev : 0);
    const ids: string[] = [];
    const push = (x: unknown) => {
      const v = String(x || '').trim();
      if (v && !ids.includes(v)) ids.push(v);
    };
    for (const x of ((selected as { assist_requests?: string[] } | null)?.assist_requests) || []) push(x);
    try {
      if (selected?.id) {
        const raw = localStorage.getItem('nexus-chat-assist-' + selected.id);
        if (raw) {
          const data = JSON.parse(raw) as { requests?: string[] };
          for (const x of data.requests || []) push(x);
        }
      }
    } catch {}
    try {
      for (const msg of selected?.messages || []) {
        const t = String(msg.text || '');
        if (t.startsWith('__ASSIST_REQ__:')) push(t.slice('__ASSIST_REQ__:'.length).trim());
      }
    } catch {}
    return ids.filter((id) => !assistantIds.includes(id));
  })();
  const isIdMine = (id: string) => {
    const a = String(id || '').toLowerCase();
    return myIds.some((m) => m.toLowerCase() === a);
  };
  const isOwner = Boolean(myId && ownerId && (myId === ownerId || isIdMine(ownerId)));
  const isAssistant = Boolean(assistantIds.some((id) => isIdMine(id)));
  const canSendAsAgent = Boolean(!ownerId || isOwner || isAssistant);
  const ownerAgent = (agents || []).find((a) => a.id === ownerId) || null;
  const ownerName =
    (ownerAgent && ownerAgent.name) ||
    (typeof resolveChatAgent === 'function'
      ? resolveChatAgent(selected as { agent_id?: string }, agents || [])?.name
      : null) ||
    'Agent';
  const assistingNames = assistantIds
    .map((id) => {
      const a = (agents || []).find((x) => x.id === id || String(x.id).toLowerCase() === String(id).toLowerCase());
      return a?.name || null;
    })
    .filter(Boolean) as string[];'''
        s = s[: m.start()] + replacement + s[m.end() :]
        print("replaced myId/canSend block")

    if "const [assistRev, setAssistRev]" not in s:
        if "const [liveAssistReqs, setLiveAssistReqs] = useState<string[]>([]);" in s:
            s = s.replace(
                "const [liveAssistReqs, setLiveAssistReqs] = useState<string[]>([]);",
                "const [liveAssistReqs, setLiveAssistReqs] = useState<string[]>([]);\n  const [assistRev, setAssistRev] = useState(0);",
                1,
            )
        else:
            s = s.replace(
                "const [listTab, setListTab] = useState<'live' | 'archive'>('live');",
                "const [listTab, setListTab] = useState<'live' | 'archive'>('live');\n  const [assistRev, setAssistRev] = useState(0);",
                1,
            )
        print("assistRev state")

    if "ASSIST_V11_POLL" not in s:
        poll = """
  // ASSIST_V11_POLL — re-check unlock from messages every 2s
  useEffect(() => {
    if (!selectedId || !myId) return;
    const tick = () => {
      try {
        const conv = conversations.find((c) => c.id === selectedId);
        let unlocked = false;
        for (const msg of conv?.messages || []) {
          const t = String(msg.text || '');
          if (t.startsWith('__ASSIST_OK__:')) {
            const aid = t.slice('__ASSIST_OK__:'.length).trim();
            if (aid && (aid === myId || myIds.includes(aid))) unlocked = true;
          }
        }
        try {
          const raw = localStorage.getItem('nexus-chat-assist-' + selectedId);
          if (raw) {
            const data = JSON.parse(raw) as { assistants?: string[] };
            if ((data.assistants || []).some((x) => x === myId || myIds.includes(x))) unlocked = true;
          }
        } catch {}
        if (unlocked) setAssistRev((n) => n + 1);
      } catch {}
    };
    tick();
    const id = window.setInterval(tick, 2000);
    return () => window.clearInterval(id);
  }, [selectedId, myId, conversations]);
"""
        if "const visibleMessages" in s:
            s = s.replace("  const visibleMessages", poll + "\n  const visibleMessages", 1)
            print("poll effect")
        elif "// ASSIST_FILTER_SYS_V7" in s:
            s = s.replace("// ASSIST_FILTER_SYS_V7", poll + "\n  // ASSIST_FILTER_SYS_V7", 1)
            print("poll effect alt")

    if "This chat is claimed by another agent. You can read messages but cannot reply until they accept your" in s:
        if "{!canSendAsAgent && !isAssistant && as === 'agent'" in s:
            s = s.replace(
                "{!canSendAsAgent && !isAssistant && as === 'agent' ? (",
                "{as === 'agent' && ownerId && !isOwner && !isAssistant ? (",
                1,
            )
        marker = "until they accept your <strong>Request to Assist</strong>."
        idx = s.find(marker)
        if idx > 0 and "Request Accepted. You can now assist" not in s:
            end = s.find(") : null}", idx)
            if end > 0:
                insert = """) : as === 'agent' && isAssistant && !isOwner ? (
                <div className="mx-4 mt-2 mb-0 text-xs text-emerald-100 bg-emerald-500/15 border border-emerald-400/30 rounded-xl px-3 py-2">
                  Request Accepted. You can now assist Agent <strong>{ownerName}</strong> regarding this ticket concern.
                </div>
              """
                s = s[:end] + insert + s[end:]
                print("banner accepted branch inserted")

    needle = "{selected.ticket_id ? ` · Ticket: ${selected.ticket_id}` : ''}"
    if needle in s and "Agent Assisting:" not in s:
        s = s.replace(
            needle,
            needle
            + """
                    {assistingNames.length > 0 ? (
                      <span className="ml-2 inline-flex items-center text-[11px] font-semibold text-sky-200 px-2 py-0.5 rounded-lg bg-sky-500/15 border border-sky-400/30">
                        Agent Assisting: {assistingNames.join(', ')}
                      </span>
                    ) : null}""",
            1,
        )
        print("Assisting badge near Claimed by")

    s = s.replace("nexus-assist-local:", "nexus-chat-assist-")
    p.write_text(s)
    print("LC braces", s.count("{") - s.count("}"), "parens", s.count("(") - s.count(")"))


def patch_platform() -> None:
    p = Path("src/context/PlatformContext.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip PC")
        return
    s = p.read_text()
    if "ASSIST_UNLOCK_V11" in s:
        print("PC already")
        return
    if "const respondAssist" in s:
        i = s.find("const respondAssist")
        chunk = s[i : i + 3000]
        if "sendChatMessage(conversationId, flag + agentId" not in chunk and "__ASSIST_OK__:" not in chunk:
            inject = """
    // ASSIST_UNLOCK_V11 — durable unlock for other browsers
    try {
      const flag = accept ? '__ASSIST_OK__:' : '__ASSIST_NO__:';
      await sendChatMessage(conversationId, flag + agentId, 'agent');
    } catch (e) {
      console.warn('assist flag message', e);
    }
    try { await refreshPlatform(); } catch {}
"""
            w = s.find("writeAssistLocal(conversationId, local.assistants, local.requests);", i)
            if w > 0:
                end = w + len("writeAssistLocal(conversationId, local.assistants, local.requests);")
                s = s[:end] + inject + s[end:]
                print("injected ASSIST_OK message")
        else:
            print("respondAssist already sends flag")
    if "ASSIST_UNLOCK_V11" not in s:
        s = s.replace("const respondAssist = async", "// ASSIST_UNLOCK_V11\n  const respondAssist = async", 1)
    if "ASSIST_IDS_SOFT_V11" not in s and "assistant_ids: assists" in s:
        old = """        await supabase
          .from('chat_conversations')
          .update({
            assist_requests: reqs,
            assistant_ids: assists,
            updated_at: new Date().toISOString(),
          })
          .eq('id', conversationId);"""
        new = """        // ASSIST_IDS_SOFT_V11 — column may not exist; fall back
        {
          const up = await supabase
            .from('chat_conversations')
            .update({
              assist_requests: reqs,
              assistant_ids: assists,
              updated_at: new Date().toISOString(),
            })
            .eq('id', conversationId);
          if (up.error) {
            await supabase
              .from('chat_conversations')
              .update({ updated_at: new Date().toISOString() })
              .eq('id', conversationId);
          }
        }"""
        if old in s:
            s = s.replace(old, new, 1)
            print("soft assistant_ids update")
    p.write_text(s)
    print("PC braces", s.count("{") - s.count("}"))


def patch_portal_agent_name() -> None:
    for rel in ("src/components/PortalLiveChat.tsx", "src/components/PortalLiveChatView.tsx"):
        p = Path(rel)
        if not p.exists() or p.stat().st_size < 2000:
            print("skip", rel)
            continue
        s = p.read_text()
        if "CLAIMER_AGENT_NAME_V11" in s:
            print(rel, "already")
            continue
        s = "/* CLAIMER_AGENT_NAME_V11 */\n" + s
        if "chatAgent" in s and "CLAIMER_AGENT_NAME_V11_LOGIC" not in s:
            helper = """
  // CLAIMER_AGENT_NAME_V11_LOGIC — always show claiming agent, not assisting presence flicker
  const claimerAgentName = (() => {
    try {
      const sel = (typeof selected !== 'undefined' ? selected : null) as { agent_id?: string; agent_name?: string } | null;
      const aid = sel?.agent_id;
      if (!aid) return (sel as { agent_name?: string } | null)?.agent_name || null;
      const fromDesk = (typeof deskAgents !== 'undefined' ? deskAgents : []).find(
        (a: { id?: string; name?: string }) => a.id === aid,
      );
      if (fromDesk?.name) return fromDesk.name;
      const fromAgents = (typeof agents !== 'undefined' ? agents : typeof deskAsAgents !== 'undefined' ? deskAsAgents : []).find(
        (a: { id?: string; name?: string }) => a?.id === aid,
      );
      if (fromAgents?.name) return fromAgents.name;
      return (sel as { agent_name?: string } | null)?.agent_name || null;
    } catch {
      return null;
    }
  })();
"""
            if "const chatAgent =" in s:
                s = s.replace("  const chatAgent =", helper + "\n  const chatAgent =", 1)
                s = s.replace("Agent: {chatAgent?.name || 'Agent'}", "Agent: {claimerAgentName || chatAgent?.name || 'Agent'}")
                s = s.replace("Agent: {chatAgent?.name}", "Agent: {claimerAgentName || chatAgent?.name || 'Agent'}")
                print(rel, "claimer name wired")
        p.write_text(s)
        print(rel, "braces", s.count("{") - s.count("}"))


def main() -> None:
    patch_livechat()
    patch_platform()
    patch_portal_agent_name()
    print("patch_assist_unlock_v11 done")


if __name__ == "__main__":
    main()
