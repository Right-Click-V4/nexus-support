#!/usr/bin/env python3
"""ASSIST_UNLOCK_V9:
1) Reliable unlock after Accept (message + multi-id match + forced state)
2) Banner becomes green accepted text for assistants
3) Show Assisting: Name next to Claimed by
4) Customer portal Agent: name stable = claimer only
"""
from pathlib import Path
import re


def patch_livechat() -> None:
    p = Path("src/components/LiveChatPage.tsx")
    if not p.exists() or p.stat().st_size < 8000:
        print("skip LC")
        return
    s = p.read_text()
    if "ASSIST_UNLOCK_V9" in s:
        print("LC already")
        return
    s = "/* ASSIST_UNLOCK_V9 */\n" + s

    m = re.search(
        r"  const selected = conversations\.find\(\(c\) => c\.id === selectedId\) \|\| null;\n"
        r"  const myId = currentAgent\?\.id \|\| '';\n"
        r"  const ownerId = \(selected as \{ agent_id\?: string \} \| null\)\?\.agent_id \|\| '';\n"
        r"  const assistantIds = Array\.from\(\n"
        r"    new Set\(\[[\s\S]*?\]\),\n"
        r"  \);",
        s,
    )
    new_block = """  const selected = conversations.find((c) => c.id === selectedId) || null;
  // ASSIST_UNLOCK_V9 — match agent by id OR email (claim/assist ids can differ across sessions)
  const myId = currentAgent?.id || '';
  const myEmail = (currentAgent?.email || '').toLowerCase().trim();
  const myKeys = [myId, myEmail].filter(Boolean);
  const ownerId = (selected as { agent_id?: string } | null)?.agent_id || '';
  const idsMatch = (a?: string | null, b?: string | null) => {
    if (!a || !b) return false;
    if (a === b) return true;
    return a.toLowerCase().trim() === b.toLowerCase().trim();
  };
  const meIn = (list: string[]) =>
    list.some((x) => myKeys.some((k) => idsMatch(x, k)));
  const assistantIds = Array.from(
    new Set([
      ...(((selected as { assistant_ids?: string[] } | null)?.assistant_ids) || []),
      ...(() => {
        try {
          if (typeof assistRev !== 'undefined') void assistRev;
        } catch {}
        try {
          if (!selected) return [] as string[];
          const raw = localStorage.getItem('nexus-chat-assist-' + selected.id);
          if (!raw) return [] as string[];
          return (JSON.parse(raw) as { assistants?: string[] }).assistants || [];
        } catch {
          return [] as string[];
        }
      })(),
      // durable unlock from system messages (works across browsers)
      ...(() => {
        const out: string[] = [];
        for (const m of selected?.messages || []) {
          const t = String(m.text || '');
          if (t.startsWith('__ASSIST_OK__:')) {
            const aid = t.slice('__ASSIST_OK__:'.length).trim();
            if (aid) out.push(aid);
          }
        }
        return out;
      })(),
    ]),
  );"""
    if m:
        s = s[: m.start()] + new_block + s[m.end() :]
        print("replaced identity block")
    else:
        print("WARN identity block miss")

    s = s.replace(
        "const isOwner = Boolean(myId && ownerId && myId === ownerId);\n  const isAssistant = Boolean(myId && assistantIds.includes(myId));",
        "const isOwner = Boolean(myId && ownerId && idsMatch(myId, ownerId));\n  const isAssistant = Boolean(meIn(assistantIds));",
        1,
    )
    if "const canSendAsAgent = canSendAsAgentForced;" in s:
        s = s.replace(
            "const canSendAsAgent = canSendAsAgentForced;",
            "const canSendAsAgent = Boolean(canSendAsAgentForced || isAssistant || meIn(assistantIds));",
            1,
        )
        print("canSend forced with isAssistant")

    s = s.replace(
        "const hasPendingMine = Boolean(myId && pendingRequests.includes(myId));",
        "const hasPendingMine = Boolean(meIn(pendingRequests)) && !isAssistant;",
        1,
    )

    if "ASSIST_CHIP_V9" not in s and "const canSendAsAgent = Boolean(canSendAsAgentForced || isAssistant || meIn(assistantIds));" in s:
        insert = """
  // ASSIST_CHIP_V9
  const ownerAgent = (agents || []).find((a) => idsMatch(a.id, ownerId) || (a.email && idsMatch(a.email, ownerId)));
  const ownerName = ownerAgent?.name || (ownerId ? 'Agent' : '');
  const assistingNames = assistantIds
    .map((id) => {
      const a = (agents || []).find((x) => idsMatch(x.id, id) || (x.email && idsMatch(x.email, id)));
      return a?.name || null;
    })
    .filter(Boolean) as string[];
"""
        s = s.replace(
            "const canSendAsAgent = Boolean(canSendAsAgentForced || isAssistant || meIn(assistantIds));",
            "const canSendAsAgent = Boolean(canSendAsAgentForced || isAssistant || meIn(assistantIds));" + insert,
            1,
        )
        print("owner/assist names")

    if "Request Accepted. You can now assist" not in s:
        idx = s.find("{!canSendAsAgent && !isAssistant && as === 'agent'")
        if idx < 0:
            idx = s.find("{!canSendAsAgent && as === 'agent'")
        if idx >= 0:
            end = s.find(") : null}", idx)
            if end > idx:
                new_snip = """{as === 'agent' && isAssistant ? (
                <div className=\"mx-4 mb-2 rounded-xl border border-emerald-400/40 bg-emerald-500/15 px-3 py-2 text-xs text-emerald-100\">
                  Request Accepted. You can now assist Agent <strong>{ownerName || 'the claimer'}</strong> regarding this ticket concern.
                </div>
              ) : as === 'agent' && !canSendAsAgent ? (
                <div className=\"mx-4 mb-2 rounded-xl border border-amber-400/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-100\">
                  This chat is claimed by another agent. You can read messages but cannot reply until they accept your <strong>Request to Assist</strong>.
                </div>
              ) : null}"""
                s = s[:idx] + new_snip + s[end + len(") : null") :]
                print("banner accepted/locked")

    # Claimed by + Assisting template
    for old, new in [
        (
            "return claimed ? `Claimed by ${claimed.name}` : 'Unclaimed';",
            "return claimed ? `Claimed by ${claimed.name}${assistingNames.length ? ` · Assisting: ${assistingNames.join(', ')}` : ''}` : 'Unclaimed';",
        ),
    ]:
        if old in s and "Assisting: ${assistingNames" not in s:
            s = s.replace(old, new, 1)
            print("claimed+assisting")

    # agents in useTickets
    s = re.sub(
        r"const \{([^}]*)\} = useTickets\(\);",
        lambda m: m.group(0)
        if "agents" in m.group(1)
        else "const { agents, " + m.group(1) + "} = useTickets();",
        s,
        count=1,
    )

    # POST_FIX
    bad = "return claimed ? `Claimed by ${claimed.name}` : 'Unclaimed';{assistingNames.length ? ` · Assisting: ${assistingNames.join(', ')}` : ''}"
    good = "return claimed ? `Claimed by ${claimed.name}${assistingNames.length ? ` · Assisting: ${assistingNames.join(', ')}` : ''}` : 'Unclaimed';"
    if bad in s:
        s = s.replace(bad, good)
        print("post-fixed claimed string")

    p.write_text(s)
    print("LC braces", s.count("{") - s.count("}"))


def patch_platform_respond() -> None:
    p = Path("src/context/PlatformContext.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip PC")
        return
    s = p.read_text()
    if "ASSIST_UNLOCK_V9" in s:
        print("PC already")
        return
    s = s.replace(
        "const respondAssist = async (conversationId: string, agentId: string, accept: boolean) => {",
        """const respondAssist = async (conversationId: string, agentId: string, accept: boolean) => {
    // ASSIST_UNLOCK_V9
""",
        1,
    )
    if "await sendChatMessage(conversationId, flag + agentId" not in s:
        needle = "writeAssistLocal(conversationId, local.assistants, local.requests);"
        idx = s.find("const respondAssist")
        w = s.find(needle, idx)
        if w > 0:
            end = w + len(needle)
            s = (
                s[:end]
                + """
    try {
      const flag = accept ? '__ASSIST_OK__:' : '__ASSIST_NO__:';
      await sendChatMessage(conversationId, flag + agentId, 'agent');
    } catch (e) {
      console.warn('assist flag v9', e);
    }
"""
                + s[end:]
            )
            print("PC flag message v9")
    p.write_text(s)
    print("PC braces", s.count("{") - s.count("}"))


def patch_portal_agent_name() -> None:
    p = Path("src/components/PortalLiveChat.tsx")
    if not p.exists() or p.stat().st_size < 3000:
        print("skip portal")
        return
    s = p.read_text()
    if "STABLE_AGENT_NAME_V9" in s:
        print("portal already")
        return
    s = "/* STABLE_AGENT_NAME_V9 */\n" + s
    old = """              {(() => {
                if ((conversation?.status || '') === 'ended' || (conversation?.status || '') === 'archived') return 'Chat ended';
                const agent = (agents || []).find((a) => a.id === conversation?.agent_id);
                if (agent?.name) return `Agent: ${agent.name}`;
                if (chatViewers.length > 0) return `Connected · ${chatViewers.map((v) => v.name).join(', ')}`;
                return 'Connected with support';
              })()}"""
    new = """              {(() => {
                // STABLE_AGENT_NAME_V9 — only the claimer; never flip with viewers
                if ((conversation?.status || '') === 'ended' || (conversation?.status || '') === 'archived') return 'Chat ended';
                const claimId = conversation?.agent_id || '';
                const agent =
                  (agents || []).find((a) => a.id === claimId) ||
                  (agents || []).find((a) => (a.email || '') && claimId && a.email?.toLowerCase() === String(claimId).toLowerCase());
                if (agent?.name) return `Agent: ${agent.name}`;
                const lastAgentMsg = [...(conversation?.messages || [])]
                  .reverse()
                  .find((m) => (m.sender || '') === 'agent' && (m as { author?: string }).author);
                const author = lastAgentMsg ? (lastAgentMsg as { author?: string }).author : '';
                if (author && !String(author).startsWith('__')) return `Agent: ${author}`;
                return claimId ? 'Agent: Support' : 'Connected with support';
              })()}"""
    if old in s:
        s = s.replace(old, new, 1)
        print("portal agent name stable")
    elif "chatViewers.map((v) => v.name).join" in s:
        s = s.replace(
            "if (chatViewers.length > 0) return `Connected · ${chatViewers.map((v) => v.name).join(', ')}`;",
            "// viewers ignored for stable claimer name (STABLE_AGENT_NAME_V9)",
            1,
        )
        print("portal dropped viewers name")
    else:
        print("portal pattern miss")
    p.write_text(s)
    print("portal braces", s.count("{") - s.count("}"))


def main() -> None:
    patch_livechat()
    patch_platform_respond()
    patch_portal_agent_name()
    print("patch_assist_unlock_v9 done")


if __name__ == "__main__":
    main()
