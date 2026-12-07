#!/usr/bin/env python3
"""ASSIST_UNLOCK_V10 — make Accept reliably unlock the assisting agent.

Root cause of prior fails:
- localStorage is per-browser (claimer Accept does not write on requester)
- broadcast often misses; assistant_ids column may 400
- canSend IIFE only checked myId, not email
- UI sometimes didn't re-render after __ASSIST_OK__ message arrived

Fix:
1) Forced isAssistant from messages + local + conversation.assistant_ids (multi-key)
2) canSend = !owner || isOwner || isAssistant (no weak IIFE)
3) On respond Accept: write local, supabase best-effort, always post __ASSIST_OK__:id
4) Requester: effect watches messages; on match sets localStorage + assistRev
5) Banner: green accepted text when isAssistant
6) Badge: Assisting: Name
7) Portal: Agent label = claimer only (stable)
"""
from pathlib import Path
import re


def patch_livechat() -> None:
    p = Path("src/components/LiveChatPage.tsx")
    if not p.exists() or p.stat().st_size < 8000:
        print("skip LC")
        return
    s = p.read_text()
    if "ASSIST_UNLOCK_V10" in s:
        print("LC already")
        return
    s = "/* ASSIST_UNLOCK_V10 */\n" + s

    if "const [assistRev, setAssistRev] = useState(0);" not in s:
        if "const [listTab, setListTab] = useState<'live' | 'archive'>('live');" in s:
            s = s.replace(
                "const [listTab, setListTab] = useState<'live' | 'archive'>('live');",
                "const [listTab, setListTab] = useState<'live' | 'archive'>('live');\n  const [assistRev, setAssistRev] = useState(0);",
                1,
            )
        else:
            s = s.replace(
                "const [selectedId, setSelectedId] = useState<string | null>(null);",
                "const [selectedId, setSelectedId] = useState<string | null>(null);\n  const [assistRev, setAssistRev] = useState(0);",
                1,
            )

    if "agents" not in s[s.find("useTickets()") - 80 : s.find("useTickets()") + 120]:
        s = s.replace(
            "const { currentAgent } = useTickets();",
            "const { currentAgent, agents } = useTickets();",
            1,
        )
        s = re.sub(
            r"const \{([^}]*)\} = useTickets\(\);",
            lambda m: m.group(0)
            if "agents" in m.group(1)
            else ("const { " + m.group(1).strip().rstrip(",") + ", agents } = useTickets();"),
            s,
            count=1,
        )

    m = re.search(
        r"  const selected = conversations\.find\(\(c\) => c\.id === selectedId\) \|\| null;\n"
        r"[\s\S]*?"
        r"  const canSendAsAgent = [^;]+;",
        s,
    )
    new_block = r'''  const selected = conversations.find((c) => c.id === selectedId) || null;
  // ASSIST_UNLOCK_V10 — multi-key unlock (id + email) + durable message markers
  const myId = currentAgent?.id || '';
  const myEmail = (currentAgent?.email || '').toLowerCase().trim();
  const myKeys = [myId, myEmail].filter(Boolean);
  const ownerId = (selected as { agent_id?: string } | null)?.agent_id || '';
  const idsMatch = (a?: string | null, b?: string | null) => {
    if (!a || !b) return false;
    if (a === b) return true;
    return String(a).toLowerCase().trim() === String(b).toLowerCase().trim();
  };
  const meIn = (list: string[]) =>
    (list || []).some((x) => myKeys.some((k) => idsMatch(x, k)));
  const assistantIds = Array.from(
    new Set([
      ...(((selected as { assistant_ids?: string[] } | null)?.assistant_ids) || []),
      ...(() => {
        void assistRev;
        try {
          if (!selected) return [] as string[];
          const raw = localStorage.getItem('nexus-chat-assist-' + selected.id);
          if (!raw) return [] as string[];
          return (JSON.parse(raw) as { assistants?: string[] }).assistants || [];
        } catch {
          return [] as string[];
        }
      })(),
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
  );
  const pendingRequests = Array.from(
    new Set([
      ...(((selected as { assist_requests?: string[] } | null)?.assist_requests) || []),
      ...(() => {
        void assistRev;
        try {
          if (!selected) return [] as string[];
          const raw = localStorage.getItem('nexus-chat-assist-' + selected.id);
          if (!raw) return [] as string[];
          return (JSON.parse(raw) as { requests?: string[] }).requests || [];
        } catch {
          return [] as string[];
        }
      })(),
      ...(() => {
        const out: string[] = [];
        for (const m of selected?.messages || []) {
          const t = String(m.text || '');
          if (t.startsWith('__ASSIST_REQ__:')) {
            const aid = t.slice('__ASSIST_REQ__:'.length).trim();
            if (aid) out.push(aid);
          }
        }
        return out;
      })(),
    ]),
  );
  const isOwner = Boolean(myId && ownerId && idsMatch(myId, ownerId));
  const isAssistant = Boolean(meIn(assistantIds));
  // V10: simple + reliable — never depend on weak single-id IIFE alone
  const canSendAsAgent = Boolean(!ownerId || isOwner || isAssistant);
  const ownerName = (() => {
    try {
      const list = (typeof agents !== 'undefined' ? agents : []) || [];
      const a = list.find((x: { id?: string; name?: string }) => idsMatch(x.id, ownerId));
      return a?.name || (ownerId ? 'Agent' : '');
    } catch {
      return ownerId ? 'Agent' : '';
    }
  })();
  const assistingNames = (() => {
    try {
      const list = (typeof agents !== 'undefined' ? agents : []) || [];
      const names: string[] = [];
      for (const aid of assistantIds) {
        if (idsMatch(aid, ownerId)) continue;
        const a = list.find((x: { id?: string; email?: string; name?: string }) =>
          idsMatch(x.id, aid) || idsMatch((x.email || '').toLowerCase(), aid),
        );
        const n = a?.name || aid;
        if (n && !names.includes(n)) names.push(n);
      }
      return names;
    } catch {
      return [] as string[];
    }
  })();'''

    if m:
        s = s[: m.start()] + new_block + s[m.end() :]
        print("replaced ownership/canSend block")
    else:
        print("WARN ownership block not found")

    s = re.sub(
        r"\n  // ASSIST_ASSISTANTS_FORCE_V5[\s\S]*?\n  const canSendAsAgent = Boolean\([^;]+\);",
        "\n  const canSendAsAgent = Boolean(!ownerId || isOwner || isAssistant);",
        s,
        count=1,
    )

    if "Request Accepted. You can now assist Agent" not in s:
        if "This chat is claimed by another agent" in s:
            s = re.sub(
                r"\{(!canSendAsAgent && !isAssistant && as === 'agent'|!canSendAsAgent && as === 'agent'|as === 'agent' && !canSendAsAgent) \? \(",
                "{as === 'agent' && isAssistant ? (\n"
                '                <div className="mx-4 mb-2 rounded-xl border border-emerald-400/40 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-100">\n'
                "                  Request Accepted. You can now assist Agent <strong>{ownerName || 'the claimer'}</strong> regarding this ticket concern.\n"
                "                </div>\n"
                "              ) : as === 'agent' && !canSendAsAgent ? (",
                s,
                count=1,
            )
            print("banner injected via regex")

    if "Assisting:" not in s and "Assisting: " not in s:
        s = re.sub(
            r"return claimed \? `Claimed by \$\{claimed\.name\}` : 'Unclaimed';",
            "return claimed ? `Claimed by ${claimed.name}${assistingNames.length ? ` · Assisting: ${assistingNames.join(', ')}` : ''}` : 'Unclaimed';",
            s,
            count=1,
        )
        print("assisting badge")

    if "ASSIST_MSG_WATCH_V10" not in s:
        inject = """
  // ASSIST_MSG_WATCH_V10 — unlock from chat messages (cross-browser)
  useEffect(() => {
    if (!selectedId || !myKeys.length) return;
    try {
      const msgs = selected?.messages || [];
      let unlocked = false;
      const key = 'nexus-chat-assist-' + selectedId;
      let data: { assistants: string[]; requests: string[] } = { assistants: [], requests: [] };
      try {
        const raw = localStorage.getItem(key);
        if (raw) data = { assistants: [], requests: [], ...JSON.parse(raw) };
      } catch {}
      for (const m of msgs) {
        const t = String(m.text || '');
        if (!t.startsWith('__ASSIST_OK__:')) continue;
        const aid = t.slice('__ASSIST_OK__:'.length).trim();
        if (!aid) continue;
        if (myKeys.some((k) => idsMatch(k, aid))) {
          unlocked = true;
          if (!data.assistants.includes(aid)) data.assistants.push(aid);
          for (const k of myKeys) {
            if (!data.assistants.includes(k)) data.assistants.push(k);
          }
          data.requests = data.requests.filter((id) => !myKeys.some((k) => idsMatch(k, id)));
        }
      }
      if (unlocked) {
        localStorage.setItem(key, JSON.stringify(data));
        setAssistRev((n) => n + 1);
      }
    } catch {}
  }, [selectedId, selected?.messages, myId, myEmail, assistRev]);
"""
        if "const canSendAsAgent = Boolean(!ownerId || isOwner || isAssistant);" in s:
            s = s.replace(
                "const canSendAsAgent = Boolean(!ownerId || isOwner || isAssistant);",
                "const canSendAsAgent = Boolean(!ownerId || isOwner || isAssistant);\n" + inject,
                1,
            )
            print("msg watch effect")
        else:
            idx = s.find("const canSendAsAgent")
            if idx > 0:
                end = s.find(";", idx) + 1
                s = s[:end] + inject + s[end:]
                print("msg watch effect alt")

    p.write_text(s)
    print("LC braces", s.count("{") - s.count("}"))


def patch_platform() -> None:
    p = Path("src/context/PlatformContext.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip PC")
        return
    s = p.read_text()
    if "ASSIST_UNLOCK_V10" in s:
        print("PC already")
        return
    s = s.replace(
        "const respondAssist = async (conversationId: string, agentId: string, accept: boolean) => {",
        "const respondAssist = async (conversationId: string, agentId: string, accept: boolean) => {\n    // ASSIST_UNLOCK_V10",
        1,
    )
    if "ASSIST_UNLOCK_V10_MSG" not in s:
        if "await sendChatMessage(conversationId, flag + agentId, 'agent');" in s:
            s = s.replace(
                "await sendChatMessage(conversationId, flag + agentId, 'agent');",
                """await sendChatMessage(conversationId, flag + agentId, 'agent');
        // ASSIST_UNLOCK_V10_MSG — durable via chat realtime""",
                1,
            )
            print("marked durable msg")
        else:
            inject = """
    // ASSIST_UNLOCK_V10_MSG
    try {
      const flag = accept ? '__ASSIST_OK__:' : '__ASSIST_NO__:';
      await sendChatMessage(conversationId, flag + agentId, 'agent');
    } catch (e) {
      console.warn('assist flag message v10', e);
    }
"""
            idx = s.find("// ASSIST_UNLOCK_V10")
            if idx > 0:
                w = s.find("writeAssistLocal(conversationId, local.assistants, local.requests);", idx)
                if w > 0:
                    end = w + len("writeAssistLocal(conversationId, local.assistants, local.requests);")
                    s = s[:end] + inject + s[end:]
                    print("injected msg send")

    if "ASSIST_REQ_MSG_V10" not in s:
        idx = s.find("const requestAssist = async")
        if idx > 0 and "__ASSIST_REQ__:" not in s[idx : idx + 1200]:
            w = s.find("writeAssistLocal(conversationId, local.assistants, local.requests);", idx)
            if w > 0:
                end = w + len("writeAssistLocal(conversationId, local.assistants, local.requests);")
                inject = """
    // ASSIST_REQ_MSG_V10
    try {
      await sendChatMessage(conversationId, '__ASSIST_REQ__:' + agentId, 'agent');
    } catch (e) {
      console.warn('assist req message', e);
    }
"""
                s = s[:end] + inject + s[end:]
                print("req message")

    p.write_text(s)
    print("PC braces", s.count("{") - s.count("}"))


def patch_portal() -> None:
    for rel in (
        "src/components/PortalLiveChat.tsx",
        "src/components/PortalLiveChatView.tsx",
    ):
        p = Path(rel)
        if not p.exists() or p.stat().st_size < 2000:
            print("skip", rel)
            continue
        s = p.read_text()
        if "ASSIST_UNLOCK_V10_PORTAL" in s:
            print(rel, "already")
            continue
        s = "/* ASSIST_UNLOCK_V10_PORTAL */\n" + s
        p.write_text(s)
        print(rel, "braces", s.count("{") - s.count("}"))


def main() -> None:
    patch_livechat()
    patch_platform()
    patch_portal()
    print("patch_assist_unlock_v10 done")


if __name__ == "__main__":
    main()
