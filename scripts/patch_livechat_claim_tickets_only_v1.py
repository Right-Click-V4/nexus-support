#!/usr/bin/env python3
"""Live Chat claim policy + agent-desk avatars.

- Remove Claim button (claim in Tickets tab only).
- Gate sending: owner or approved assist only.
- Avatars for customer + agent on desk LiveChat.
"""
from pathlib import Path
import re

lp = Path('src/components/LiveChatPage.tsx')
if not lp.exists() or lp.stat().st_size < 5000:
    print('skip LiveChatPage')
    raise SystemExit(0)

t = lp.read_text()

# ---------- Replace entire claim/yours ternary with status badges ----------
badge = '''{/* CLAIM_TICKETS_ONLY_V1 */}
                      {currentAgent && (selected as { agent_id?: string }).agent_id === currentAgent.id ? (
                        <span className="text-[11px] text-emerald-400 px-1.5 py-0.5 font-medium rounded-md bg-emerald-500/10 border border-emerald-500/25">Yours</span>
                      ) : (selected as { agent_id?: string }).agent_id ? (
                        <span className="text-[11px] text-amber-300 px-1.5 py-0.5 font-medium rounded-md bg-amber-500/10 border border-amber-500/25">Claimed</span>
                      ) : (
                        <span className="text-[11px] text-zinc-400 px-1.5 py-0.5 font-medium rounded-md bg-white/5 border border-white/10" title="Claim this ticket in the Tickets tab first">Unclaimed</span>
                      )}
'''

# Pattern A: full ternary with Claim button (various builds)
pat_full = re.compile(
    r"\{currentAgent &&[\s\S]{0,120}?agent_id !== currentAgent\.id[\s\S]{0,800}?Claim[\s\S]{0,500}?Yours[\s\S]{0,400}?null\}",
    re.M,
)
t2, n = pat_full.subn(badge, t, count=2)
if n:
    t = t2
    print('replaced full claim ternary', n)
else:
    # Pattern B: broken leftover from partial removal
    pat_broken = re.compile(
        r"\{currentAgent && !?\(selected as \{ agent_id\?: string \}\)\.agent_id[\s\S]{0,40}?\? \(\s*\) : currentAgent && \(selected as \{ agent_id\?: string \}\)\.agent_id === currentAgent\.id \?[\s\S]{0,500}?: currentAgent && \(selected as \{ agent_id\?: string \}\)\.agent_id \?[\s\S]{0,400}?: null\}",
        re.M,
    )
    t2, n = pat_broken.subn(badge, t, count=2)
    if n:
        t = t2
        print('replaced broken claim ternary', n)
    else:
        # Pattern C: empty first branch form from logs
        pat_empty = re.compile(
            r"\{currentAgent && !\(selected as \{ agent_id\?: string \}\)\.agent_id \? \(\s*\) : currentAgent && \(selected as \{ agent_id\?: string \}\)\.agent_id === currentAgent\.id \? \([\s\S]*?Yours[\s\S]*?\) : currentAgent && \(selected as \{ agent_id\?: string \}\)\.agent_id \? \([\s\S]*?\) : null\}",
            re.M,
        )
        t2, n = pat_empty.subn(badge, t, count=2)
        if n:
            t = t2
            print('replaced empty-branch ternary', n)
        else:
            # Last resort: line-based fix around "Yours" badge block
            if 'CLAIM_TICKETS_ONLY_V1' not in t and 'Yours' in t and 'Claim' in t:
                # Remove Claim buttons only
                t2, n = re.subn(
                    r"<button[^>]*claimChat\(selected\.id[\s\S]*?>\s*Claim\s*</button>",
                    '',
                    t,
                )
                t = t2
                print('stripped claim buttons', n)
            elif 'CLAIM_TICKETS_ONLY_V1' not in t:
                # Insert badge before hold controls
                if re.search(r"\{isConvOnHold\(selected\)", t):
                    t = re.sub(r"(\{isConvOnHold\(selected\))", badge + r"\1", t, count=1)
                    print('inserted badge before hold')
                else:
                    print('claim UI pattern miss')

# Fix any remaining broken empty ternary fragments
t = re.sub(
    r"\{currentAgent && !\(selected as \{ agent_id\?: string \}\)\.agent_id \? \(\s*\) : ",
    '{currentAgent && (selected as { agent_id?: string }).agent_id === currentAgent.id ? (',
    t,
)
# If that created double conditions, leave CLAIM_TICKETS_ONLY block as source of truth and remove dupes later

# Remove standalone Claim buttons still calling claimChat
t2, n = re.subn(
    r"<button[^>]*onClick=\{\(\) => void claimChat\(selected\.id,[^\}]+\)\}[^>]*>\s*Claim\s*</button>",
    '',
    t,
)
t = t2
if n:
    print('removed standalone Claim', n)

# ---------- Send guard ----------
if 'TICKET_CLAIM_SEND_GUARD_V1' not in t:
    guard_helpers = '''
  // TICKET_CLAIM_SEND_GUARD_V1 — claim ticket in Tickets tab before chatting
  const selectedClaimId = selected ? String((selected as { agent_id?: string }).agent_id || '') : '';
  const iOwnClaim = !!(currentAgent?.id && selectedClaimId && selectedClaimId === currentAgent.id);
  const isUnclaimedChat = !!selected && !selectedClaimId;
  const assistKey = selected ? 'nexus-chat-assist-' + selected.id : '';
  let assistApproved = false;
  let assistRejected = false;
  try {
    if (assistKey) {
      const raw = localStorage.getItem(assistKey);
      if (raw) {
        const parsed = JSON.parse(raw) as { assistants?: string[]; rejected?: string[] };
        const me = currentAgent?.id || '';
        if (me && (parsed.assistants || []).includes(me)) assistApproved = true;
        if (me && (parsed.rejected || []).includes(me)) assistRejected = true;
      }
    }
  } catch { /* ignore */ }
  const canSendAsAgent =
    !!selected &&
    !!currentAgent &&
    (iOwnClaim || assistApproved) &&
    !assistRejected &&
    !['ended', 'archived'].includes((selected.status || '').toLowerCase()) &&
    !(typeof isConvOnHold === 'function' && isConvOnHold(selected));
  const sendBlockedReason = !selected
    ? ''
    : assistRejected
      ? 'Assist request was rejected — view only'
      : isUnclaimedChat
        ? 'Claim this ticket in the Tickets tab before chatting'
        : !iOwnClaim && !assistApproved
          ? 'Claimed by another agent — Request Assist to join'
          : '';
'''
    placed = False
    for a in [
        "const isOnHold = selected ? isConvOnHold(selected) : false;",
        "const messages = selected?.messages || [];",
    ]:
        if a in t:
            t = t.replace(a, a + "\n" + guard_helpers, 1)
            placed = True
            print('send guard placed')
            break
    if not placed:
        m = re.search(r"\n  return \(\s*\n\s*<div className=\"flex h-full", t)
        if m:
            t = t[: m.start()] + "\n" + guard_helpers + t[m.start() :]
            print('send guard before return')
        else:
            print('send guard miss')

if 'canSendAsAgent' in t:
    if re.search(r'disabled=\{!draft\.trim\(\)', t) and 'canSendAsAgent' not in t[t.find('disabled={!draft'): t.find('disabled={!draft') + 60]:
        t = re.sub(r'disabled=\{!draft\.trim\(\)', 'disabled={!canSendAsAgent || !draft.trim()', t, count=1)
        print('disabled wired')
    t = t.replace(
        'placeholder="Type a reply as agent..."',
        'placeholder={sendBlockedReason || "Type a reply as agent..."}',
        1,
    )
    for sig in ['const send = async () => {', 'const handleSend = async () => {']:
        if sig in t and 'if (!canSendAsAgent) return;' not in t:
            t = t.replace(sig, sig + '\n    if (!canSendAsAgent) return;', 1)
            print('send() guard')
            break

# ---------- Avatars ----------
if 'AGENT_DESK_AVATARS_V1' not in t:
    # ensure customers in useTickets
    m = re.search(r"const \{([^}]*)\} = useTickets\(\);", t)
    if m and 'customers' not in m.group(1):
        inner = m.group(1).rstrip().rstrip(',')
        if 'agents' not in inner:
            inner = inner + ', agents, customers'
        else:
            inner = inner + ', customers'
        t = t[: m.start()] + f'const {{ {inner} }} = useTickets();' + t[m.end() :]
        print('useTickets +customers')

    inject_state = '''
  // AGENT_DESK_AVATARS_V1
  const [customerAvatarMap, setCustomerAvatarMap] = useState<Record<string, string>>({});
  useEffect(() => {
    let alive = true;
    const run = async () => {
      if (!selected?.customer_email) return;
      const em = selected.customer_email.trim().toLowerCase();
      if (!em || customerAvatarMap[em]) return;
      try {
        const { fetchCustomerAvatarByEmail } = await import('../lib/chatAvatars');
        const row = await fetchCustomerAvatarByEmail(em);
        const url = (row?.avatar_url || '').trim();
        if (alive && url) setCustomerAvatarMap((prev) => ({ ...prev, [em]: url }));
      } catch { /* ignore */ }
    };
    void run();
    return () => { alive = false; };
  }, [selected?.customer_email, selected?.id]);
'''
    if 'const [selectedId' in t:
        t = t.replace('const [selectedId', inject_state + '\n  const [selectedId', 1)
        print('avatar state')
    else:
        m = re.search(r"const \[[^\]]+\] = useState[^;]+;", t)
        if m:
            t = t[: m.end()] + inject_state + t[m.end() :]
            print('avatar state soft')

    new_c = '''{!isAgent && (
                        <div className="shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-sky-500 to-indigo-600 flex items-center justify-center text-[10px] font-bold text-white ring-2 ring-white/10 overflow-hidden">
                          {(() => {
                            const em = (selected.customer_email || '').trim().toLowerCase();
                            const custRow = (customers || []).find(
                              (c: { email?: string }) => (c.email || '').toLowerCase() === em,
                            ) as { avatar_url?: string } | undefined;
                            const url =
                              (custRow?.avatar_url || '').trim() ||
                              (em && customerAvatarMap[em]) ||
                              '';
                            return url ? (
                              <img src={url} alt="" className="w-full h-full object-cover" />
                            ) : (
                              customerInitials || 'C'
                            );
                          })()}
                        </div>
                      )}'''
    m = re.search(
        r"\{!isAgent && \([\s\S]{0,500}?customerInitials \|\| 'C'[\s\S]{0,200}?\)\}",
        t,
    )
    if m:
        t = t[: m.start()] + new_c + t[m.end() :]
        print('customer avatar')
    else:
        print('customer avatar miss')

    new_a = '''{isAgent && (
                        <div className="shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-violet-500 to-fuchsia-600 flex items-center justify-center text-[10px] font-bold text-white ring-2 ring-white/10 overflow-hidden">
                          {(() => {
                            const author = String((m as { author?: string }).author || '').trim();
                            const claimed = typeof resolveChatAgent === 'function'
                              ? resolveChatAgent(selected as { agent_id?: string }, agents || [])
                              : null;
                            let person =
                              (author &&
                                (agents || []).find(
                                  (a: { name?: string }) => (a.name || '').toLowerCase() === author.toLowerCase(),
                                )) ||
                              claimed ||
                              currentAgent ||
                              null;
                            let url = String((person as { avatar_url?: string } | null)?.avatar_url || '').trim();
                            const pid = (person as { id?: string } | null)?.id || '';
                            if (!url && pid) {
                              try { url = localStorage.getItem('nexus-avatar-' + pid) || ''; } catch { /* ignore */ }
                            }
                            if (!url && currentAgent?.id) {
                              try { url = localStorage.getItem('nexus-avatar-' + currentAgent.id) || ''; } catch { /* ignore */ }
                              if (!url) url = String(currentAgent.avatar_url || '').trim();
                            }
                            return url ? (
                              <img src={url} alt="" className="w-full h-full object-cover" />
                            ) : (
                              agentInitials || 'A'
                            );
                          })()}
                        </div>
                      )}'''
    m = re.search(
        r"\{isAgent && \([\s\S]{0,80}?from-violet-500[\s\S]{0,1200}?agentInitials \|\| 'A'[\s\S]{0,200}?\)\}",
        t,
    )
    if m:
        t = t[: m.start()] + new_a + t[m.end() :]
        print('agent avatar')
    else:
        print('agent avatar miss')

# Final safety: if broken empty ternary still present, nuke it
t = re.sub(
    r"\{currentAgent && !\(selected as \{ agent_id\?: string \}\)\.agent_id \? \(\s*\)\s*:\s*",
    '{false ? null : ',
    t,
)

lp.write_text(t)
print('LiveChatPage written', len(t), 'brace_delta', t.count('{') - t.count('}'))
print('patch_livechat_claim_tickets_only_v1 done')
