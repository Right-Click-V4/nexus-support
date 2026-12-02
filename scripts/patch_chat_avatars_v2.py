#!/usr/bin/env python3
"""v2: desk presence + soft profile/agent fetch for cross-party chat avatars."""
from pathlib import Path
import re

helper = Path("src/lib/chatAvatars.ts")
need = "mergeAgentSources" not in (helper.read_text() if helper.exists() else "")
if need or not helper.exists() or helper.stat().st_size < 4000:
    print("WARN: chatAvatars needs mergeAgentSources — ensure src/lib/chatAvatars.ts is current on main")

p = Path("src/components/PortalLiveChatView.tsx")
if p.exists() and p.stat().st_size > 3000:
    t = p.read_text()
    changed = False

    if "fetchAgentById" not in t and "from '../lib/chatAvatars'" in t:
        t = t.replace(
            "import { resolveChatAgent, resolveChatCustomer } from '../lib/chatAvatars';",
            "import { resolveChatAgent, resolveChatCustomer, fetchAgentById, type AgentLike } from '../lib/chatAvatars';",
        )
        changed = True

    if "agentExtra" not in t:
        m = re.search(r"const bottomRef = useRef<[^>]+>\(null\);", t)
        if m:
            t = t[: m.end()] + "\n  const [agentExtra, setAgentExtra] = useState<AgentLike | null>(null);" + t[m.end() :]
            changed = True
            print("PLV agentExtra state")

    if "deskAsAgents" not in t and "resolveChatAgent((conversation" in t:
        t = t.replace(
            "const claimAgent = resolveChatAgent((conversation as { agent_id?: string } | null)?.agent_id, agents || []);",
            """const deskAsAgents: AgentLike[] = ((typeof desk !== 'undefined' ? desk : []) || []).map((d: { id: string; name?: string; avatar_url?: string | null; initials?: string; color?: string }) => ({
    id: d.id,
    name: d.name,
    avatar_url: d.avatar_url,
    initials: d.initials,
    color: d.color,
  }));
  const claimAgent = resolveChatAgent(
    (conversation as { agent_id?: string } | null)?.agent_id,
    agents || [],
    agentExtra,
    deskAsAgents,
  );""",
        )
        changed = True
        print("PLV desk merge")

    if "SOFT_AGENT_FETCH_V1" not in t and "claimAgent" in t:
        if "const claimAgent = resolveChatAgent" in t:
            idx = t.find("const claimAgent = resolveChatAgent")
            if idx >= 0:
                end = t.find("\n  const meCustomer", idx)
                if end < 0:
                    end = t.find("\n  const chatStatus", idx)
                if end > 0:
                    effect = """
  // SOFT_AGENT_FETCH_V1
  useEffect(() => {
    const aid = (conversation as { agent_id?: string } | null)?.agent_id;
    if (!aid) return;
    if (claimAgent?.avatar_url && claimAgent.name && claimAgent.name !== 'Agent') return;
    let cancelled = false;
    void fetchAgentById(aid).then((row) => {
      if (!cancelled && row) setAgentExtra(row);
    });
    return () => { cancelled = true; };
  }, [(conversation as { agent_id?: string } | null)?.agent_id, claimAgent?.avatar_url, claimAgent?.name]);
"""
                    me = t.find("const meCustomer", end)
                    if me >= 0:
                        close = t.find(");", me)
                        if close > 0:
                            t = t[: close + 2] + effect + t[close + 2 :]
                            changed = True
                            print("PLV soft fetch")

    if changed:
        p.write_text(t)
        print("PortalLiveChatView v2 patched")
    else:
        print("PortalLiveChatView v2 no changes needed")

p = Path("src/components/LiveChatPage.tsx")
if p.exists() and p.stat().st_size > 5000:
    t = p.read_text()
    changed = False
    if "fetchCustomerAvatarByEmail" not in t and "from '../lib/chatAvatars'" in t:
        t = t.replace(
            "import { resolveChatAgent, resolveChatCustomer } from '../lib/chatAvatars';",
            "import { resolveChatAgent, resolveChatCustomer, fetchCustomerAvatarByEmail } from '../lib/chatAvatars';",
        )
        changed = True
    if "customerAvatarMap" not in t:
        t = t.replace(
            "const bottomRef = useRef<HTMLDivElement>(null);",
            "const bottomRef = useRef<HTMLDivElement>(null);\n  const [customerAvatarMap, setCustomerAvatarMap] = useState<Record<string, { avatar_url?: string; name?: string }>>({});",
        )
        changed = True
    if "SOFT_CUSTOMER_AVATAR_V1" not in t and "const selected = conversations.find" in t:
        needle = "  const selected = conversations.find((c) => c.id === selectedId) || null;"
        if needle in t:
            effect = """
  // SOFT_CUSTOMER_AVATAR_V1
  useEffect(() => {
    const email = (selected?.customer_email || '').toLowerCase().trim();
    if (!email || customerAvatarMap[email]?.avatar_url) return;
    let cancelled = false;
    void fetchCustomerAvatarByEmail(email).then((row) => {
      if (cancelled || !row) return;
      setCustomerAvatarMap((m) => ({ ...m, [email]: row }));
    });
    return () => { cancelled = true; };
  }, [selected?.customer_email, selected?.id]);
"""
            t = t.replace(needle, needle + effect, 1)
            changed = True
            print("LC soft customer")
    if "customerAvatarMap[emailKey]" not in t and "resolveChatCustomer(selected, customers || [])" in t:
        t = t.replace(
            "const cust = resolveChatCustomer(selected, customers || []);",
            """const emailKey = (selected.customer_email || '').toLowerCase().trim();
                  const cached = emailKey ? customerAvatarMap[emailKey] : undefined;
                  const cust = resolveChatCustomer(selected, customers || [], {
                    avatar_url: cached?.avatar_url,
                    full_name: cached?.name || selected.customer_name,
                  });""",
        )
        changed = True
        print("LC cache wire")
    if changed:
        p.write_text(t)
        print("LiveChatPage v2 patched")
    else:
        print("LiveChatPage v2 no changes")

print("patch_chat_avatars_v2 done")
