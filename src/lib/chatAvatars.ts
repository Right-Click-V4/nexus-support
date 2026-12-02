/** Resolve display name + photo for live chat participants without schema changes. */

export type ChatPerson = {
  name: string;
  avatar_url?: string | null;
  initials: string;
  color?: string;
};

function initialsFrom(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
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

type AgentLike = {
  id: string;
  name?: string;
  initials?: string;
  color?: string;
  avatar_url?: string | null;
  user_id?: string | null;
  email?: string | null;
};

type CustomerLike = {
  id?: string;
  name?: string;
  email?: string | null;
  avatar_url?: string | null;
};

/** Agent claimed on a conversation (or current viewer agent). */
export function resolveChatAgent(
  agentId: string | null | undefined,
  agents: AgentLike[],
  fallback?: AgentLike | null,
): ChatPerson | null {
  if (!agentId && !fallback) return null;
  const found =
    (agentId &&
      agents.find((a) => a.id === agentId || a.user_id === agentId || a.email === agentId)) ||
    fallback ||
    null;
  if (!found) {
    return agentId
      ? { name: 'Agent', initials: 'A', avatar_url: localAvatar(agentId), color: '#7c3aed' }
      : null;
  }
  const name = found.name || 'Agent';
  return {
    name,
    initials: found.initials || initialsFrom(name),
    avatar_url: found.avatar_url || localAvatar(found.id) || localAvatar(found.user_id) || null,
    color: found.color || '#7c3aed',
  };
}

/** Customer on a conversation by email / name. */
export function resolveChatCustomer(
  conv: { customer_name?: string; customer_email?: string } | null | undefined,
  customers: CustomerLike[],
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
    name,
    initials: initialsFrom(name),
    avatar_url: avatar,
    color: '#0ea5e9',
  };
}

/** Small circular avatar or initials badge. */
export function avatarSrc(person: ChatPerson | null | undefined): string | null {
  const u = person?.avatar_url?.trim();
  return u || null;
}
