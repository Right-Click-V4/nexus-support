#!/usr/bin/env python3
"""Live Chat UI polish:
- Customer: "Back to inbox" button
- Customer: "Agent assisting you now: Name" (+ co-agents)
- Agent desk: show agent avatar in bubbles (local + avatar_url)
"""
from pathlib import Path
import re

# ---------- PortalLiveChat.tsx ----------
p = Path('src/components/PortalLiveChat.tsx')
if p.exists() and p.stat().st_size > 5000:
    s = p.read_text()

    # Inbox button label → Back to inbox (active chat header only)
    s2, n = re.subn(
        r"(onClick=\{goInbox\}[\s\S]{0,220}?>\s*)Inbox(\s*</button>)",
        r"\1Back to inbox\2",
        s,
        count=1,
    )
    if n:
        s = s2
        print('portal: Back to inbox')
    else:
        # looser: button children Inbox near goInbox
        if 'goInbox' in s and '>Inbox<' in s:
            s = s.replace('>Inbox</button>', '>Back to inbox</button>', 1)
            print('portal: Back to inbox (soft)')
        else:
            s = s.replace(
                """        >
          Inbox
        </button>""",
                """        >
          Back to inbox
        </button>""",
                1,
            )
            print('portal: Back to inbox try')

    # Status line under Live Chat title
    old_status = (
        "{conversation?.status === 'ended' ? 'Chat ended' : chatViewers.length > 0 "
        "? `Connected · ${chatViewers.map((v) => v.name).join(', ')}` : 'Connected with support'}"
    )
    # Also match Agent: form introduced by later patches
    status_patterns = [
        old_status,
        "{conversation?.status === 'ended' ? 'Chat ended' : chatViewers.length > 0 ? `Connected · ${chatViewers.map((v) => v.name).join(', ')}` : 'Connected with support'}",
    ]

    new_status = """{(() => {
                if (conversation?.status === 'ended') return 'Chat ended';
                const claimId = (conversation as { agent_id?: string } | null)?.agent_id;
                const claimAgent = (agents || []).find(
                  (a: { id?: string; user_id?: string; name?: string }) =>
                    a.id === claimId || (a as { user_id?: string }).user_id === claimId,
                );
                const names: string[] = [];
                if (claimAgent?.name) names.push(claimAgent.name);
                // Co-agents from assist localStorage + conversation.assistant_ids
                try {
                  const raw = localStorage.getItem('nexus-chat-assist-' + (conversation?.id || ''));
                  if (raw) {
                    const parsed = JSON.parse(raw) as { assistants?: string[]; names?: string[] };
                    if (parsed.names) {
                      for (const n of parsed.names) if (n && !names.includes(n)) names.push(n);
                    }
                    if (parsed.assistants) {
                      for (const aid of parsed.assistants) {
                        const ag = (agents || []).find(
                          (a: { id?: string; user_id?: string; name?: string }) =>
                            a.id === aid || (a as { user_id?: string }).user_id === aid,
                        );
                        if (ag?.name && !names.includes(ag.name)) names.push(ag.name);
                      }
                    }
                  }
                } catch { /* ignore */ }
                const assistIds = (conversation as { assistant_ids?: string[] } | null)?.assistant_ids || [];
                for (const aid of assistIds) {
                  const ag = (agents || []).find(
                    (a: { id?: string; user_id?: string; name?: string }) =>
                      a.id === aid || (a as { user_id?: string }).user_id === aid,
                  );
                  if (ag?.name && !names.includes(ag.name)) names.push(ag.name);
                }
                // Presence viewers as last resort for extra names
                for (const v of chatViewers || []) {
                  if (v?.name && !names.includes(v.name)) names.push(v.name);
                }
                if (names.length === 0) return 'Waiting for an agent…';
                return 'Agent assisting you now: ' + names.join(', ');
              })()}"""

    replaced = False
    for op in status_patterns:
        if op in s:
            s = s.replace(op, new_status, 1)
            replaced = True
            print('portal: agent assisting status')
            break

    if not replaced:
        # Regex fallback for Agent: ${...} forms
        m = re.search(
            r"\{conversation\?\.status === 'ended' \? 'Chat ended' :[\s\S]{0,400}?'Connected with support'\}",
            s,
        )
        if m:
            s = s[: m.start()] + new_status + s[m.end() :]
            replaced = True
            print('portal: agent assisting status (regex)')
        else:
            m2 = re.search(
                r"`Agent: \$\{[^`]+\}`",
                s,
            )
            if m2:
                # Replace a wider ternary containing Agent:
                m3 = re.search(
                    r"\{conversation\?\.status === 'ended' \? 'Chat ended' :[\s\S]{0,500}?: 'Connected with support'\}",
                    s,
                )
                if m3:
                    s = s[: m3.start()] + new_status + s[m3.end() :]
                    replaced = True
                    print('portal: agent assisting status (Agent: form)')

    # Make the subtitle more visible / bigger
    s = s.replace(
        'className="text-[11px] text-zinc-500 dark:text-zinc-400 truncate"',
        'className="text-sm sm:text-[15px] font-medium text-violet-700 dark:text-violet-200 truncate mt-0.5"',
        1,
    )
    print('portal: status style')

    p.write_text(s)
    print('PortalLiveChat polished', len(s))
else:
    print('PortalLiveChat skip')

# ---------- PortalLiveChatView.tsx (if used as main view) ----------
pv = Path('src/components/PortalLiveChatView.tsx')
if pv.exists() and pv.stat().st_size > 5000:
    t = pv.read_text()
    t2, n = re.subn(
        r"(onClick=\{goInbox\}[\s\S]{0,220}?>\s*)Inbox(\s*</button>)",
        r"\1Back to inbox\2",
        t,
        count=1,
    )
    if n:
        t = t2
        print('PLV: Back to inbox')
    t = t.replace("{assignedAgent ? 'Agent' : 'Waiting for agent'}", "{agentPresent ? 'Agent assisting you now' : 'Waiting for an agent…'}")
    # If there's a name line next to Agent
    t = re.sub(
        r"\{assignedAgent \? \(assignedAgent\.name \|\| 'Agent'\) : 'Waiting for agent'\}",
        "{assignedAgent ? ('Agent assisting you now: ' + (assignedAgent.name || 'Agent')) : 'Waiting for an agent…'}",
        t,
    )
    pv.write_text(t)
    print('PLV polished')

# ---------- LiveChatPage.tsx agent bubble avatar ----------
lc = Path('src/components/LiveChatPage.tsx')
if lc.exists() and lc.stat().st_size > 5000:
    t = lc.read_text()

    # Enrich agent avatar: currentAgent.avatar_url OR localStorage nexus-avatar-{id}
    old_av = """{isAgent && (
                        <div className="shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-violet-500 to-fuchsia-600 flex items-center justify-center text-[10px] font-bold text-white ring-2 ring-white/10 overflow-hidden">
                          {currentAgent?.avatar_url ? (
                            <img src={currentAgent.avatar_url} alt="" className="w-full h-full object-cover" />
                          ) : (
                            agentInitials || 'A'
                          )}
                        </div>
                      )}"""

    new_av = """{isAgent && (
                        <div className="shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-violet-500 to-fuchsia-600 flex items-center justify-center text-[10px] font-bold text-white ring-2 ring-white/10 overflow-hidden">
                          {(() => {
                            const aid = currentAgent?.id || (m as { author_id?: string }).author_id || '';
                            let url = (currentAgent?.avatar_url || '').trim();
                            if (!url && aid) {
                              try { url = localStorage.getItem('nexus-avatar-' + aid) || ''; } catch { /* ignore */ }
                            }
                            if (!url) {
                              try {
                                const em = (currentAgent as { email?: string } | null)?.email || '';
                                if (em) url = localStorage.getItem('nexus-avatar-email:' + em.toLowerCase()) || '';
                              } catch { /* ignore */ }
                            }
                            // Message-level author avatar if agents list has match by author name
                            if (!url && (m as { author?: string }).author) {
                              const an = String((m as { author?: string }).author || '').toLowerCase();
                              // best-effort: use current agent photo when author matches
                              if (currentAgent?.name && currentAgent.name.toLowerCase() === an) {
                                url = (currentAgent.avatar_url || url || '').trim();
                              }
                            }
                            return url ? (
                              <img src={url} alt="" className="w-full h-full object-cover" />
                            ) : (
                              agentInitials || 'A'
                            );
                          })()}
                        </div>
                      )}"""

    if old_av in t:
        t = t.replace(old_av, new_av, 1)
        print('LC: agent bubble avatar enriched')
    else:
        # Soft replace just the img condition
        soft_old = "{currentAgent?.avatar_url ? (\n                            <img src={currentAgent.avatar_url} alt=\"\" className=\"w-full h-full object-cover\" />\n                          ) : (\n                            agentInitials || 'A'\n                          )}"
        if soft_old in t:
            t = t.replace(soft_old, """{(() => {
                            const aid = currentAgent?.id || '';
                            let url = (currentAgent?.avatar_url || '').trim();
                            if (!url && aid) { try { url = localStorage.getItem('nexus-avatar-' + aid) || ''; } catch { /* ignore */ } }
                            return url ? (<img src={url} alt="" className="w-full h-full object-cover" />) : (agentInitials || 'A');
                          })()}""", 1)
            print('LC: agent bubble avatar soft')
        else:
            print('LC: agent avatar pattern miss')

    lc.write_text(t)
    print('LiveChatPage polished', len(t))
else:
    print('LiveChatPage skip')

print('patch_livechat_ui_polish_v1 done')
