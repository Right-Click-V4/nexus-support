#!/usr/bin/env python3
"""Live Chat claim policy + agent-desk avatars.

Rules:
- No Claim button on Live Chat — claim tickets in Tickets tab first.
- Ticket claim syncs agent_id onto linked chat_conversations (existing sync).
- Unclaimed chat OR claimed by someone else without assist → cannot send.
- Claimed by me OR assist approved → can send.
- Rejected assist → read-only.
- Agent + customer avatars on agent LiveChat bubbles.
"""
from pathlib import Path
import re

lp = Path('src/components/LiveChatPage.tsx')
if not lp.exists() or lp.stat().st_size < 5000:
    print('skip LiveChatPage')
    raise SystemExit(0)

t = lp.read_text()

# --- Remove Claim button from Live Chat header actions ---
# Common patterns injected by patch_claim_chat / claim UI patches
claim_btn_patterns = [
    re.compile(
        r"\{currentAgent && \(selected as \{ agent_id\?: string \}\)\.agent_id !== currentAgent\.id \? \([\s\S]*?Claim[\s\S]*?\) : currentAgent && \(selected as \{ agent_id\?: string \}\)\.agent_id === currentAgent\.id \? \([\s\S]*?Yours[\s\S]*?\) : null\}",
        re.M,
    ),
    re.compile(
        r"\{currentAgent &&[\s\S]{0,80}agent_id !== currentAgent\.id[\s\S]{0,400}?Claim[\s\S]{0,400}?Yours[\s\S]{0,200}?null\}",
        re.M,
    ),
]
removed = 0
for pat in claim_btn_patterns:
    t2, n = pat.subn('', t, count=2)
    if n:
        t = t2
        removed += n
# Also remove lone Claim buttons that call claimChat(selected
if 'claimChat(selected.id' in t:
    t2, n = re.subn(
        r"<button[^>]*onClick=\{\(\) => void claimChat\(selected\.id,[^\}]+\)\}[\s\S]*?>\s*Claim\s*</button>",
        '',
        t,
    )
    t = t2
    removed += n
print('removed claim buttons', removed)

# Keep a "Yours" badge when claimed by current agent; show "Unclaimed — claim in Tickets" otherwise
if 'CLAIM_TICKETS_ONLY_V1' not in t:
    badge = '''{/* CLAIM_TICKETS_ONLY_V1 */}
                      {currentAgent && (selected as { agent_id?: string }).agent_id === currentAgent.id ? (
                        <span className="text-[11px] text-emerald-400 px-1.5 py-0.5 font-medium rounded-md bg-emerald-500/10 border border-emerald-500/25">Yours</span>
                      ) : (selected as { agent_id?: string }).agent_id ? (
                        <span className="text-[11px] text-amber-300 px-1.5 py-0.5 font-medium rounded-md bg-amber-500/10 border border-amber-500/25">Claimed</span>
                      ) : (
                        <span className="text-[11px] text-zinc-400 px-1.5 py-0.5 font-medium rounded-md bg-white/5 border border-white/10" title="Claim this ticket in the Tickets tab first">Unclaimed</span>
                      )}
'''
    # Insert after ticket id chip if present, else before On Hold
    if '{/* CLAIM_TICKETS_ONLY_V1 */}' not in t:
        if re.search(r"\{isConvOnHold\(selected\)", t):
            t = re.sub(
                r"(\{isConvOnHold\(selected\))",
                badge + r"\1",
                t,
                count=1,
            )
            print('claim status badge inserted')
        else:
            print('claim badge anchor miss')

# --- Send guard: must own claim or be approved assistant ---
if 'TICKET_CLAIM_SEND_GUARD_V1' not in t:
    # Find canSend / disabled send patterns from assist unlocks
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
        const parsed = JSON.parse(raw) as { assistants?: string[]; rejected?: string[]; status?: string };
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
    !isConvOnHold(selected);
  const sendBlockedReason = !selected
    ? ''
    : assistRejected
      ? 'Assist request was rejected — view only'
      : isUnclaimedChat
        ? 'Claim this ticket in the Tickets tab before chatting'
        : !iOwnClaim && !assistApproved
          ? 'Claimed by another agent — Request Assist to join'
          : isConvOnHold(selected)
            ? 'Chat is on hold'
            : '';
'''
    # Insert before return of main component — after selected is defined
    if 'const selected =' in t or 'const selected=' in t:
        # Place after selectedId / selected memo block — search for common anchor
        anchors = [
            "const isOnHold = selected ? isConvOnHold(selected) : false;",
            "const messages = selected?.messages || [];",
            "const draftRef = useRef",
        ]
        placed = False
        for a in anchors:
            if a in t and 'TICKET_CLAIM_SEND_GUARD_V1' not in t:
                t = t.replace(a, a + "\n" + guard_helpers, 1)
                placed = True
                print('send guard via', a[:40])
                break
        if not placed:
            # fallback: before first `return (` of default export function body end — after hooks
            m = re.search(r"\n  return \(\s*\n\s*<div className=\"flex h-full",
                          t)
            if m:
                t = t[: m.start()] + "\n" + guard_helpers + t[m.start() :]
                print('send guard before return')
            else:
                print('send guard place miss')

    # Disable composer when !canSendAsAgent
    # Replace common disabled={...} on send / textarea
    if 'TICKET_CLAIM_SEND_GUARD_V1' in t:
        # Soft: if textarea has disabled= already, append condition
        if 'canSendAsAgent' in t:
            t2, n = re.subn(
                r"disabled=\{([^}]*)\}",
                lambda m: m.group(0)
                if 'canSendAsAgent' in m.group(1) or 'disabled={' not in 'x'
                else m.group(0),
                t,
            )
            # More targeted: send button onClick handlers
            if 'disabled={!draft.trim()' in t and 'canSendAsAgent' not in t[t.find('disabled={!draft.trim()'):t.find('disabled={!draft.trim()')+80]:
                t = t.replace(
                    'disabled={!draft.trim()',
                    'disabled={!canSendAsAgent || !draft.trim()',
                    1,
                )
                print('disabled send with canSendAsAgent')
            elif re.search(r'disabled=\{!draft\.trim\(\)', t):
                t = re.sub(
                    r'disabled=\{!draft\.trim\(\)',
                    'disabled={!canSendAsAgent || !draft.trim()',
                    t,
                    count=1,
                )
                print('disabled send regex')

            # Placeholder hint
            t = t.replace(
                'placeholder="Type a reply as agent..."',
                'placeholder={sendBlockedReason || "Type a reply as agent..."}',
                1,
            )
            t = t.replace(
                "placeholder={'Type a reply as agent...'}",
                'placeholder={sendBlockedReason || "Type a reply as agent..."}',
                1,
            )

            # Guard handleSend
            if 'if (!canSendAsAgent) return;' not in t:
                for sig in [
                    'const send = async () => {',
                    'const handleSend = async () => {',
                    'async function sendMessage',
                ]:
                    if sig in t:
                        t = t.replace(sig, sig + '\n    if (!canSendAsAgent) return;', 1)
                        print('handleSend guard')
                        break

# --- Avatars on agent LiveChat ---
if 'AGENT_DESK_AVATARS_V1' not in t:
    # Ensure customers + agents available
    if 'customers' not in t and "useTickets()" in t:
        t = re.sub(
            r"const \{([^}]*)\} = useTickets\(\);",
            lambda m: m.group(0)
            if 'customers' in m.group(1)
            else (
                "const { "
                + m.group(1).rstrip().rstrip(',')
                + ", agents, customers } = useTickets();"
                if 'agents' not in m.group(1)
                else "const { "
                + m.group(1).rstrip().rstrip(',')
                + ", customers } = useTickets();"
            ),
            t,
            count=1,
        )

    # Soft state for fetched customer avatars
    if 'customerAvatarMap' not in t:
        inject_state = """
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
"""
        if 'const [selectedId' in t:
            t = t.replace('const [selectedId', inject_state + '\n  const [selectedId', 1)
            print('avatar map state')
        elif 'useState' in t:
            # after first useState
            m = re.search(r"const \[[^\]]+\] = useState[^;]+;", t)
            if m:
                t = t[: m.end()] + inject_state + t[m.end() :]
                print('avatar map after useState')

    # Customer bubble avatar
    old_c = '''{!isAgent && (
                        <div className="shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-sky-500 to-indigo-600 flex items-center justify-center text-[10px] font-bold text-white ring-2 ring-white/10">
                          {customerInitials || 'C'}
                        </div>
                      )}'''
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
    if old_c in t:
        t = t.replace(old_c, new_c, 1)
        print('customer bubble avatar')
    elif 'customerInitials || \'C\'' in t or "customerInitials || 'C'" in t:
        # replace any simple customer initials-only bubble once inside !isAgent block
        t2, n = re.subn(
            r"\{!isAgent && \([\s\S]{0,400}?customerInitials \|\| 'C'[\s\S]{0,120}?\)\}",
            new_c,
            t,
            count=1,
        )
        if n:
            t = t2
            print('customer bubble avatar regex')
        else:
            print('customer bubble miss')

    # Agent bubble avatar — use claimed agent or message author match + localStorage
    old_a_variants = [
        """{isAgent && (
                        <div className="shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-violet-500 to-fuchsia-600 flex items-center justify-center text-[10px] font-bold text-white ring-2 ring-white/10 overflow-hidden">
                          {currentAgent?.avatar_url ? (
                            <img src={currentAgent.avatar_url} alt="" className="w-full h-full object-cover" />
                          ) : (
                            agentInitials || 'A'
                          )}
                        </div>
                      )}""",
    ]
    new_a = """{isAgent && (
                        <div className="shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-violet-500 to-fuchsia-600 flex items-center justify-center text-[10px] font-bold text-white ring-2 ring-white/10 overflow-hidden">
                          {(() => {
                            const author = String((m as { author?: string }).author || '').trim();
                            const claimed = resolveChatAgent(selected as { agent_id?: string }, agents || []);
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
                      )}"""
    replaced_a = False
    for ov in old_a_variants:
        if ov in t:
            t = t.replace(ov, new_a, 1)
            replaced_a = True
            print('agent bubble avatar')
            break
    if not replaced_a:
        # try replace block produced by polish patch with IIFE
        m = re.search(
            r"\{isAgent && \([\s\S]{0,80}?from-violet-500[\s\S]{0,900}?agentInitials \|\| 'A'[\s\S]{0,120}?\)\}",
            t,
        )
        if m:
            t = t[: m.start()] + new_a + t[m.end() :]
            print('agent bubble avatar regex')
        else:
            print('agent bubble miss')

lp.write_text(t)
print('LiveChatPage written', len(t), 'braces', t.count('{') - t.count('}'))
print('patch_livechat_claim_tickets_only_v1 done')
