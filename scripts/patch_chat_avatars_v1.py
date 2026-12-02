#!/usr/bin/env python3
"""Accurate live-chat names + profile photos (agent desk + customer portal). Additive only."""
from pathlib import Path

HELPER = Path("src/lib/chatAvatars.ts")
if not HELPER.exists() or HELPER.stat().st_size < 500:
    HELPER.parent.mkdir(parents=True, exist_ok=True)
    HELPER.write_text(r'''/** Resolve display name + photo for live chat participants without schema changes. */
export type ChatPerson = {
  name: string;
  avatar_url?: string | null;
  initials: string;
  color?: string;
};
function initialsFrom(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return (name.slice(0, 2) || "?").toUpperCase();
}
function localAvatar(id?: string | null): string | null {
  if (!id) return null;
  try { return localStorage.getItem(`nexus-avatar-${id}`) || null; } catch { return null; }
}
type AgentLike = { id: string; name?: string; initials?: string; color?: string; avatar_url?: string | null; user_id?: string | null; email?: string | null };
type CustomerLike = { id?: string; name?: string; email?: string | null; avatar_url?: string | null };
export function resolveChatAgent(agentId: string | null | undefined, agents: AgentLike[], fallback?: AgentLike | null): ChatPerson | null {
  if (!agentId && !fallback) return null;
  const found = (agentId && agents.find((a) => a.id === agentId || a.user_id === agentId || a.email === agentId)) || fallback || null;
  if (!found) return agentId ? { name: "Agent", initials: "A", avatar_url: localAvatar(agentId), color: "#7c3aed" } : null;
  const name = found.name || "Agent";
  return { name, initials: found.initials || initialsFrom(name), avatar_url: found.avatar_url || localAvatar(found.id) || localAvatar(found.user_id) || null, color: found.color || "#7c3aed" };
}
export function resolveChatCustomer(conv: { customer_name?: string; customer_email?: string } | null | undefined, customers: CustomerLike[], userMeta?: { full_name?: string; name?: string; avatar_url?: string } | null): ChatPerson {
  const email = (conv?.customer_email || "").toLowerCase().trim();
  const byEmail = email ? customers.find((c) => (c.email || "").toLowerCase() === email) : undefined;
  const name = byEmail?.name || conv?.customer_name || userMeta?.full_name || userMeta?.name || (email ? email.split("@")[0] : "") || "Customer";
  const avatar = byEmail?.avatar_url || userMeta?.avatar_url || localAvatar(byEmail?.id) || (email ? localAvatar(`email:${email}`) : null) || null;
  return { name, initials: initialsFrom(name), avatar_url: avatar, color: "#0ea5e9" };
}
export function avatarSrc(person: ChatPerson | null | undefined): string | null {
  const u = person?.avatar_url?.trim();
  return u || null;
}
''')
    print("wrote chatAvatars.ts")

# --- Agent LiveChatPage ---
p = Path("src/components/LiveChatPage.tsx")
if p.exists() and p.stat().st_size > 5000:
    t = p.read_text()
    if "CHAT_AVATAR_FETCH_V1" not in t:
        if "from '../lib/chatAvatars'" not in t:
            if "import { uploadAttachment }" in t:
                t = t.replace(
                    "import { uploadAttachment } from '../lib/storage';",
                    "import { uploadAttachment } from '../lib/storage';\nimport { resolveChatAgent, resolveChatCustomer } from '../lib/chatAvatars';\nimport AgentAvatar from './AgentAvatar';",
                )
            else:
                t = t.replace(
                    "from '../lib/storage';",
                    "from '../lib/storage';\nimport { resolveChatAgent, resolveChatCustomer } from '../lib/chatAvatars';\nimport AgentAvatar from './AgentAvatar';",
                    1,
                )
        if "agents, customers" not in t:
            t = t.replace(
                "const { currentAgent, createTicket, findTicket } = useTickets();",
                "const { currentAgent, createTicket, findTicket, agents, customers } = useTickets();",
            )
        old_head = """                  const agentName = currentAgent?.name || 'Agent';
                  const agentInitials = agentName
                    .split(/\\s+/)
                    .map((x) => x[0])
                    .join('')
                    .slice(0, 2)
                    .toUpperCase();
                  const customerName = selected.customer_name || 'Customer';
                  const customerInitials = customerName
                    .split(/\\s+/)
                    .map((x) => x[0])
                    .join('')
                    .slice(0, 2)
                    .toUpperCase();"""
        new_head = """                  const claimAgent = resolveChatAgent(
                    (selected as { agent_id?: string }).agent_id || (m as { author_id?: string }).author_id,
                    agents || [],
                    currentAgent,
                  );
                  const cust = resolveChatCustomer(selected, customers || []);
                  const agentName = (m as { author?: string }).author || claimAgent?.name || currentAgent?.name || 'Agent';
                  const customerName = cust.name;
                  const customerInitials = cust.initials;
                  const agentInitials = claimAgent?.initials || 'A';"""
        if old_head in t:
            t = t.replace(old_head, new_head)
            print("LC name resolve")
        old_c = """                      {!isAgent && (
                        <div className=\"shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-sky-500 to-indigo-600 flex items-center justify-center text-[10px] font-bold text-white ring-2 ring-white/10\">
                          {customerInitials || 'C'}
                        </div>
                      )}"""
        new_c = """                      {!isAgent && (
                        <div className=\"shrink-0 w-8 h-8 rounded-full overflow-hidden bg-gradient-to-br from-sky-500 to-indigo-600 flex items-center justify-center text-[10px] font-bold text-white ring-2 ring-white/10\">
                          {cust.avatar_url ? (
                            <img src={cust.avatar_url} alt=\"\" className=\"w-full h-full object-cover\" />
                          ) : (
                            customerInitials || 'C'
                          )}
                        </div>
                      )}"""
        if old_c in t:
            t = t.replace(old_c, new_c)
            print("LC customer avatar")
        old_a = """                      {isAgent && (
                        <div className=\"shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-violet-500 to-fuchsia-600 flex items-center justify-center text-[10px] font-bold text-white ring-2 ring-white/10 overflow-hidden\">
                          {currentAgent?.avatar_url ? (
                            <img src={currentAgent.avatar_url} alt=\"\" className=\"w-full h-full object-cover\" />
                          ) : (
                            agentInitials || 'A'
                          )}
                        </div>
                      )}"""
        new_a = """                      {isAgent && (
                        <div className=\"shrink-0 w-8 h-8 rounded-full overflow-hidden ring-2 ring-white/10\">
                          <AgentAvatar
                            name={agentName}
                            avatarUrl={claimAgent?.avatar_url || currentAgent?.avatar_url}
                            agent={
                              claimAgent
                                ? {
                                    id: (selected as { agent_id?: string }).agent_id || currentAgent?.id || 'a',
                                    name: agentName,
                                    initials: claimAgent.initials,
                                    color: claimAgent.color || '#7c3aed',
                                    avatar_url: claimAgent.avatar_url,
                                  }
                                : currentAgent
                            }
                            size={32}
                          />
                        </div>
                      )}"""
        if old_a in t:
            t = t.replace(old_a, new_a)
            print("LC agent avatar")
        t = "/* CHAT_AVATAR_FETCH_V1 */\n" + t
        p.write_text(t)
        print("LiveChatPage patched")
    else:
        print("LiveChatPage already has CHAT_AVATAR_FETCH_V1")

# --- Customer portal ---
p = Path("src/components/PortalLiveChatView.tsx")
if p.exists() and p.stat().st_size > 3000:
    t = p.read_text()
    if "meCustomer" not in t:
        if "from '../lib/chatAvatars'" not in t:
            if "import AgentAvatar" in t:
                t = t.replace(
                    "import AgentAvatar from './AgentAvatar';",
                    "import AgentAvatar from './AgentAvatar';\nimport { resolveChatAgent, resolveChatCustomer } from '../lib/chatAvatars';",
                )
            else:
                t = "import AgentAvatar from './AgentAvatar';\nimport { resolveChatAgent, resolveChatCustomer } from '../lib/chatAvatars';\n" + t
        if "const claimAgent =" not in t:
            t = t.replace(
                "  const messages = conversation?.messages || [];\n  const isOnHold = (conversation?.status || '').toLowerCase() === 'on_hold';",
                """  const messages = [...(conversation?.messages || [])].sort(
    (a, b) => new Date(a.created_at || 0).getTime() - new Date(b.created_at || 0).getTime(),
  );
  const isOnHold = (conversation?.status || '').toLowerCase() === 'on_hold';
  const meta = (user as { user_metadata?: Record<string, unknown> } | null)?.user_metadata || {};
  const claimAgent = resolveChatAgent((conversation as { agent_id?: string } | null)?.agent_id, agents || []);
  const meCustomer = resolveChatCustomer(
    conversation || { customer_name: name, customer_email: email || user?.email },
    [],
    {
      full_name: String(meta.full_name || meta.name || name || ''),
      name: String(meta.name || name || ''),
      avatar_url: String(meta.avatar_url || '') || undefined,
    },
  );
""",
            )
            print("PLV resolve")
        old_map = """              <div key={m.id} className={clsx('flex', mine ? 'justify-end' : 'justify-start')}>
                <div className={clsx(
                  'max-w-[85%] rounded-2xl px-3 py-2 text-sm',
                  mine ? 'bg-violet-600 text-white' : 'bg-white/80 dark:bg-white/10 text-zinc-900 dark:text-zinc-100 border border-zinc-200/60 dark:border-white/10',
                )}>"""
        new_map = """              <div key={m.id} className={clsx('flex items-end gap-2', mine ? 'justify-end' : 'justify-start')}>
                {!mine && (
                  <div className=\"shrink-0\">
                    <AgentAvatar
                      name={(m as { author?: string }).author || claimAgent?.name || 'Support'}
                      avatarUrl={claimAgent?.avatar_url}
                      agent={
                        claimAgent
                          ? {
                              id: (conversation as { agent_id?: string })?.agent_id || 'agent',
                              name: claimAgent.name,
                              initials: claimAgent.initials,
                              color: claimAgent.color || '#7c3aed',
                              avatar_url: claimAgent.avatar_url,
                            }
                          : null
                      }
                      size={32}
                    />
                  </div>
                )}
                <div className={clsx(
                  'max-w-[75%] rounded-2xl px-3 py-2 text-sm',
                  mine ? 'bg-violet-600 text-white' : 'bg-white/80 dark:bg-white/10 text-zinc-900 dark:text-zinc-100 border border-zinc-200/60 dark:border-white/10',
                )}>
                  <div className={clsx('text-[10px] font-semibold mb-0.5', mine ? 'opacity-80' : 'opacity-60')}>
                    {mine ? meCustomer.name : ((m as { author?: string }).author || claimAgent?.name || 'Support')}
                  </div>"""
        if old_map in t:
            t = t.replace(old_map, new_map, 1)
            close = """                </div>
              </div>
            );
          })}
          <div ref={bottomRef} />"""
            close_new = """                </div>
                {mine && (
                  <div className=\"shrink-0 w-8 h-8 rounded-full overflow-hidden bg-gradient-to-br from-violet-500 to-fuchsia-600 flex items-center justify-center text-[10px] font-bold text-white ring-2 ring-white/10\">
                    {meCustomer.avatar_url ? (
                      <img src={meCustomer.avatar_url} alt=\"\" className=\"w-full h-full object-cover\" />
                    ) : (
                      meCustomer.initials || 'C'
                    )}
                  </div>
                )}
              </div>
            );
          })}
          <div ref={bottomRef} />"""
            if close in t:
                t = t.replace(close, close_new, 1)
                print("PLV bubbles")
        p.write_text(t)
        print("PortalLiveChatView patched")
    else:
        print("PortalLiveChatView already has meCustomer")

print("patch_chat_avatars_v1 done")
