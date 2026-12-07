#!/usr/bin/env python3
"""ASSIST_UNLOCK_V13
- Unify agent identity (auth user id + agents.id + email) for assist lists
- Skip send guard for __ASSIST_* system messages
- On Accept: durable unlock + clear lock banner + show Agent Assisting + accepted copy
- Customer portal: stable claimer name (no flicker between agents)
"""
from pathlib import Path
import re


def patch_platform() -> None:
    p = Path("src/context/PlatformContext.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip PC")
        return
    s = p.read_text()
    if "ASSIST_UNLOCK_V13" in s:
        print("PC already")
        return
    s = s.replace(
        "const sendChatMessage = async (",
        "// ASSIST_UNLOCK_V13\n  const sendChatMessage = async (",
        1,
    )

    m = re.search(
        r"// ASSIST_SEND_GUARD_V12\n    if \(sender === 'agent'\) \{[\s\S]*?throw new Error\('This chat is claimed by another agent\. Request to Assist to join\.'\);\n        \}\n      \}\n    \}",
        s,
    )
    if not m:
        m = re.search(
            r"if \(sender === 'agent'\) \{\n      const conv = conversations\.find\(\(c\) => c\.id === conversationId\);[\s\S]{200,1200}?Request to Assist to join\.'\);[\s\S]{0,80}?\}\n      \}\n    \}",
            s,
        )
    new_guard = """// ASSIST_UNLOCK_V13 send guard
    const _isSysAssist =
      typeof text === 'string' &&
      (text.startsWith('__ASSIST_OK__:') ||
        text.startsWith('__ASSIST_NO__:') ||
        text.startsWith('__ASSIST_REQ__:'));
    if (sender === 'agent' && !_isSysAssist) {
      const conv = conversations.find((c) => c.id === conversationId);
      const aid = (opts && opts.agentId) || user?.id || '';
      const aemail = ((opts as { agentEmail?: string } | undefined)?.agentEmail || user?.email || '')
        .toLowerCase()
        .trim();
      const owner = conv?.agent_id || '';
      const same = (a?: string | null, b?: string | null) =>
        !!a && !!b && (a === b || String(a).toLowerCase().trim() === String(b).toLowerCase().trim());
      if (owner && aid && !same(owner, aid) && !same(owner, aemail)) {
        const assistants: string[] = [...(conv?.assistant_ids || [])];
        try {
          const raw = localStorage.getItem('nexus-chat-assist-' + conversationId);
          if (raw) {
            const parsed = JSON.parse(raw) as { assistants?: string[] };
            if (parsed.assistants) assistants.push(...parsed.assistants);
          }
        } catch {}
        try {
          for (const msg of conv?.messages || []) {
            const t = String(msg.text || '');
            if (t.startsWith('__ASSIST_OK__:')) {
              const x = t.slice('__ASSIST_OK__:'.length).trim();
              if (x) {
                for (const part of x.split('|')) {
                  if (part.trim()) assistants.push(part.trim());
                }
              }
            }
          }
        } catch {}
        const ok = assistants.some(
          (x) => same(x, aid) || same(x, aemail) || (aemail && String(x).toLowerCase().includes(aemail)),
        );
        if (!ok) {
          throw new Error('This chat is claimed by another agent. Request to Assist to join.');
        }
      }
    }"""
    if m:
        s = s[: m.start()] + new_guard + s[m.end() :]
        print("send guard rewritten")
    else:
        print("send guard pattern miss")

    if "ASSIST_REQ_KEYS_V13" not in s:
        if "local.requests.push(agentId);" in s:
            s = s.replace(
                "local.requests.push(agentId);",
                """local.requests.push(agentId);
      // ASSIST_REQ_KEYS_V13 — also store email so unlock works across id shapes
      try {
        const em = (user?.email || '').toLowerCase().trim();
        if (em && !local.requests.includes(em)) local.requests.push(em);
      } catch {}""",
                1,
            )
            print("request stores email")
        if "await sendChatMessage(conversationId, '__ASSIST_REQ__:' + agentId, 'agent');" in s:
            s = s.replace(
                "await sendChatMessage(conversationId, '__ASSIST_REQ__:' + agentId, 'agent');",
                """await sendChatMessage(
        conversationId,
        '__ASSIST_REQ__:' + agentId + ((user?.email && '|' + String(user.email).toLowerCase()) || ''),
        'agent',
        { agentId, agentName: user?.email || undefined },
      );""",
                1,
            )
            print("REQ marker dual id")

    if "ASSIST_OK_KEYS_V13" not in s:
        if "await sendChatMessage(conversationId, flag + agentId, 'agent')" in s:
            s = s.replace(
                "await sendChatMessage(conversationId, flag + agentId, 'agent')",
                "await sendChatMessage(conversationId, flag + agentId, 'agent', { agentId: user?.id || agentId })",
                1,
            )
            print("OK flag opts")

        if "if (accept && !local.assistants.includes(agentId)) local.assistants.push(agentId);" in s:
            s = s.replace(
                "if (accept && !local.assistants.includes(agentId)) local.assistants.push(agentId);",
                """if (accept && !local.assistants.includes(agentId)) local.assistants.push(agentId);
    // ASSIST_OK_KEYS_V13 keep all forms
    if (accept) {
      for (const part of String(agentId).split('|')) {
        const t = part.trim();
        if (t && !local.assistants.includes(t)) local.assistants.push(t);
      }
    }""",
                1,
            )
            print("accept multi keys")

    p.write_text(s)
    print("PC braces", s.count("{") - s.count("}"))


def patch_livechat() -> None:
    p = Path("src/components/LiveChatPage.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip LC")
        return
    s = p.read_text()
    if "ASSIST_UNLOCK_V13" in s:
        print("LC already")
        return
    s = "/* ASSIST_UNLOCK_V13 */\n" + s

    if "ASSIST_SPLIT_KEYS_V13" not in s:
        s = s.replace(
            """          if (t.startsWith('__ASSIST_OK__:')) {
            const aid = t.slice('__ASSIST_OK__:'.length).trim();
            if (aid) out.push(aid);
          }""",
            """          if (t.startsWith('__ASSIST_OK__:')) {
            // ASSIST_SPLIT_KEYS_V13
            const aid = t.slice('__ASSIST_OK__:'.length).trim();
            if (aid) {
              for (const part of aid.split('|')) {
                const x = part.trim();
                if (x) out.push(x);
              }
            }
          }""",
            1,
        )
        print("split keys")

    if "ASSIST_LOCAL_MIRROR_V13" not in s and "nexus-assist-respond" in s:
        needle = "if (accept && aid === myId) setMsg('Your assist request was approved — you can send messages now');"
        if needle in s:
            s = s.replace(
                needle,
                """// ASSIST_LOCAL_MIRROR_V13
        try {
          if (cid && aid) {
            const key = 'nexus-chat-assist-' + cid;
            const raw = localStorage.getItem(key);
            const data = raw ? JSON.parse(raw) : { assistants: [], requests: [] };
            data.requests = (data.requests || []).filter((id: string) => id !== aid);
            if (accept) {
              if (!data.assistants) data.assistants = [];
              if (!data.assistants.includes(aid)) data.assistants.push(aid);
              for (const k of myKeys) {
                if (k && !data.assistants.includes(k)) data.assistants.push(k);
              }
            }
            localStorage.setItem(key, JSON.stringify(data));
          }
        } catch {}
        if (accept && (aid === myId || myKeys.some((k) => k && String(aid).toLowerCase() === String(k).toLowerCase()))) {
          setMsg('Your assist request was approved — you can send messages now');
        }""",
                1,
            )
            print("local mirror on respond")

    if "const canSendAsAgent = Boolean(!ownerId || isOwner || isAssistant);" in s:
        s = s.replace(
            "const canSendAsAgent = Boolean(!ownerId || isOwner || isAssistant);",
            """const canSendAsAgent = Boolean(!ownerId || isOwner || isAssistant);
  // ASSIST_UNLOCK_V13 — if any OK marker matches me, force unlock even if lists lag
  const unlockedByMarker = (() => {
    try {
      for (const m of selected?.messages || []) {
        const t = String(m.text || '');
        if (!t.startsWith('__ASSIST_OK__:')) continue;
        const body = t.slice('__ASSIST_OK__:'.length).trim();
        for (const part of body.split('|')) {
          const x = part.trim();
          if (x && myKeys.some((k) => idsMatch(k, x))) return true;
        }
      }
    } catch {}
    return false;
  })();
  const canSendFinal = canSendAsAgent || unlockedByMarker;
  const isAssistantFinal = isAssistant || unlockedByMarker;""",
            1,
        )
        s = s.replace("disabled={as === 'agent' && !canSendAsAgent}", "disabled={as === 'agent' && !canSendFinal}")
        s = s.replace(
            "{as === 'agent' && isAssistant ? (",
            "{as === 'agent' && isAssistantFinal ? (",
        )
        s = s.replace(
            ") : as === 'agent' && !canSendAsAgent ? (",
            ") : as === 'agent' && !canSendFinal ? (",
        )
        s = s.replace(") : isAssistant ? (", ") : isAssistantFinal ? (", 1)
        print("canSendFinal wired")

    if "Agent Assisting:" in s:
        print("Agent Assisting present")

    p.write_text(s)
    print("LC braces", s.count("{") - s.count("}"))


def patch_portal_claimer() -> None:
    for rel in ("src/components/PortalLiveChat.tsx", "src/components/PortalLiveChatView.tsx"):
        p = Path(rel)
        if not p.exists() or p.stat().st_size < 2000:
            print("skip", rel)
            continue
        s = p.read_text()
        if "CLAIMER_STABLE_V13" in s:
            print(rel, "already")
            continue
        s = "/* CLAIMER_STABLE_V13 */\n" + s

        helper = """
  // CLAIMER_STABLE_V13 — show claiming agent only (no assist presence flicker)
  const claimerLabel = (() => {
    try {
      const sel = (typeof selected !== 'undefined' ? selected : null) as
        | { agent_id?: string; agent_name?: string; messages?: { sender?: string; author?: string }[] }
        | null;
      const aid = sel?.agent_id;
      if (aid) {
        const pools: Array<{ id?: string; name?: string }> = [];
        try {
          if (typeof deskAgents !== 'undefined' && Array.isArray(deskAgents)) pools.push(...deskAgents);
        } catch {}
        try {
          if (typeof agents !== 'undefined' && Array.isArray(agents)) pools.push(...agents);
        } catch {}
        try {
          if (typeof deskAsAgents !== 'undefined' && Array.isArray(deskAsAgents)) pools.push(...deskAsAgents);
        } catch {}
        const hit = pools.find((a) => a?.id && String(a.id) === String(aid));
        if (hit?.name) return hit.name;
      }
      if (sel?.agent_name) return sel.agent_name;
      const msgs = sel?.messages || [];
      for (let i = msgs.length - 1; i >= 0; i--) {
        const m = msgs[i];
        if ((m.sender || '') === 'agent' && m.author) return m.author;
      }
      return null;
    } catch {
      return null;
    }
  })();
"""
        if "const chatAgent =" in s:
            s = s.replace("  const chatAgent =", helper + "\n  const chatAgent =", 1)

        s = re.sub(
            r"Agent:\s*\{[^}]+\}",
            "Agent: {claimerLabel || (typeof chatAgent !== 'undefined' && chatAgent?.name) || 'Agent'}",
            s,
            count=3,
        )
        for old in [
            "Agent: {chatAgent?.name || 'Agent'}",
            "Agent: {chatAgent?.name}",
            "Agent: {agentName || 'Agent'}",
        ]:
            if old in s:
                s = s.replace(old, "{claimerLabel || chatAgent?.name || 'Agent'}")
                print(rel, "replaced", old)

        p.write_text(s)
        print(rel, "braces", s.count("{") - s.count("}"))


def main() -> None:
    patch_platform()
    patch_livechat()
    patch_portal_claimer()
    print("patch_assist_unlock_v13 done")


if __name__ == "__main__":
    main()
