/** Resolve display name + photo for live chat participants (no schema changes). */

export type ChatPerson = {
  name: string;
  avatar_url?: string | null;
  initials: string;
  color?: string;
  id?: string;
};

function initialsFrom(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  if (parts.length === 1 && parts[0].length >= 2) return parts[0].slice(0, 2).toUpperCase();
  return (name.slice(0, 2) || '?').toUpperCase();
}

function localAvatar(id?: string | null): string | null {
  if (!id) return null;
  try {
    return localStorage.getItem(`nexus-avatar-${id}`) || null;
  } catch {
    return null;
  }
}

export type AgentLike = {
  id: string;
  name?: string;
  initials?: string;
  color?: string;
  avatar_url?: string | null;
  user_id?: string | null;
  email?: string | null;
};

export type CustomerLike = {
  id?: string;
  name?: string;
  email?: string | null;
  avatar_url?: string | null;
};

function matchAgent(agentId: string, list: AgentLike[]): AgentLike | undefined {
  const id = String(agentId);
  return list.find(
    (a) =>
      a.id === id ||
      a.user_id === id ||
      (a.email && a.email.toLowerCase() === id.toLowerCase()) ||
      (a.name && a.name.toLowerCase() === id.toLowerCase()),
  );
}

/** Merge agents + desk presence into one lookup list (dedupe by id). */
export function mergeAgentSources(
  agents: AgentLike[] = [],
  desk: AgentLike[] = [],
): AgentLike[] {
  const map = new Map<string, AgentLike>();
  for (const a of [...desk, ...agents]) {
    if (!a?.id) continue;
    const prev = map.get(a.id);
    map.set(a.id, {
      ...prev,
      ...a,
      avatar_url: a.avatar_url || prev?.avatar_url || null,
      name: a.name || prev?.name,
      initials: a.initials || prev?.initials,
      color: a.color || prev?.color,
      user_id: a.user_id || prev?.user_id,
    });
  }
  return [...map.values()];
}

/**
 * Agent claimed on a conversation.
 * Pass desk presence as `extra` so customers still see avatars when agents RLS hides the table.
 */
export function resolveChatAgent(
  agentId: string | null | undefined,
  agents: AgentLike[] = [],
  fallback?: AgentLike | null,
  extra: AgentLike[] = [],
): ChatPerson | null {
  const pool = mergeAgentSources(agents, extra);
  if (!agentId && !fallback) return null;

  const found = (agentId && matchAgent(agentId, pool)) || fallback || null;
  if (!found) {
    if (!agentId) return null;
    return {
      id: agentId,
      name: 'Agent',
      initials: 'A',
      avatar_url: localAvatar(agentId),
      color: '#7c3aed',
    };
  }
  const name = found.name || 'Agent';
  return {
    id: found.id,
    name,
    initials: found.initials || initialsFrom(name),
    avatar_url: found.avatar_url || localAvatar(found.id) || localAvatar(found.user_id) || null,
    color: found.color || '#7c3aed',
  };
}

/** Customer on a conversation by email / name / meta. */
export function resolveChatCustomer(
  conv: { customer_name?: string; customer_email?: string } | null | undefined,
  customers: CustomerLike[] = [],
  userMeta?: { full_name?: string; name?: string; avatar_url?: string } | null,
): ChatPerson {
  const email = (conv?.customer_email || '').toLowerCase().trim();
  const byEmail = email
    ? customers.find((c) => (c.email || '').toLowerCase() === email)
    : undefined;
  const name =
    byEmail?.name ||
    conv?.customer_name ||
    userMeta?.full_name ||
    userMeta?.name ||
    (email ? email.split('@')[0] : '') ||
    'Customer';
  const avatar =
    byEmail?.avatar_url ||
    userMeta?.avatar_url ||
    localAvatar(byEmail?.id) ||
    (email ? localAvatar(`email:${email}`) : null) ||
    null;
  return {
    id: byEmail?.id,
    name,
    initials: initialsFrom(name),
    avatar_url: avatar,
    color: '#0ea5e9',
  };
}

/** Soft fetch agent row (works when RLS allows; silent fail otherwise). */
export async function fetchAgentById(agentId: string): Promise<AgentLike | null> {
  try {
    const { supabase, isSupabaseConfigured } = await import('./supabase');
    if (!isSupabaseConfigured || !supabase || !agentId) return null;
    const { data } = await supabase
      .from('agents')
      .select('id, name, initials, color, avatar_url, user_id, email')
      .or(`id.eq.${agentId},user_id.eq.${agentId}`)
      .limit(1)
      .maybeSingle();
    return (data as AgentLike) || null;
  } catch {
    return null;
  }
}

/** Soft fetch customer/profile avatar by email. */
export async function fetchCustomerAvatarByEmail(
  email: string,
): Promise<{ name?: string; avatar_url?: string } | null> {
  if (!email) return null;
  try {
    const { supabase, isSupabaseConfigured } = await import('./supabase');
    if (!isSupabaseConfigured || !supabase) return null;
    const { data: prof } = await supabase
      .from('profiles')
      .select('avatar_url, full_name, email')
      .ilike('email', email)
      .limit(1)
      .maybeSingle();
    if (prof && (prof as { avatar_url?: string }).avatar_url) {
      return {
        name: (prof as { full_name?: string }).full_name,
        avatar_url: (prof as { avatar_url?: string }).avatar_url,
      };
    }
    const { data: cust } = await supabase
      .from('customers')
      .select('name, email, avatar_url')
      .ilike('email', email)
      .limit(1)
      .maybeSingle();
    if (cust) {
      return {
        name: (cust as { name?: string }).name,
        avatar_url: (cust as { avatar_url?: string }).avatar_url || undefined,
      };
    }
  } catch {
    /* RLS / missing column */
  }
  return null;
}
