#!/usr/bin/env python3
"""Live Chat claim UX v3: no Claim buttons; Claimed by in wider sidebar; ticket sync."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
p = ROOT / "src" / "components" / "LiveChatPage.tsx"
if not p.exists() or p.stat().st_size < 5000:
    print("LiveChatPage skip")
    raise SystemExit(0)

t = p.read_text(encoding="utf-8", errors="ignore")

HELPER = r'''
/** Who owns this chat — chat.agent first, then linked ticket assignee (Tickets ↔ Live Chat sync). */
function resolveClaimedAgent(
  chat: { agent_id?: string | null; agent_name?: string | null; ticket_id?: string | null; assignee_id?: string | null } | null | undefined,
  agents: Array<{ id: string; name?: string; user_id?: string; email?: string | null }> = [],
  ticket?: { assignee_id?: string | null; assignee?: string | null } | null,
): { id: string; name: string } | null {
  if (!chat) return null;
  const agentId = String(
    chat.agent_id || (chat as { assignee_id?: string }).assignee_id || ticket?.assignee_id || '',
  ).trim();
  const ticketName = String(ticket?.assignee || '').trim();
  const chatName = String(chat.agent_name || '').trim();
  if (!agentId && !ticketName && !chatName) return null;
  const found = agentId
    ? agents.find(
        (a) =>
          a.id === agentId ||
          a.user_id === agentId ||
          (!!a.email && a.email.toLowerCase() === agentId.toLowerCase()),
      )
    : undefined;
  return {
    id: agentId || found?.id || 'unknown',
    name: (found?.name || chatName || ticketName || 'Agent').trim(),
  };
}

'''

if "function resolveClaimedAgent" not in t:
    if "import { uploadAttachment } from '../lib/storage';" in t:
        t = t.replace(
            "import { uploadAttachment } from '../lib/storage';\n",
            "import { uploadAttachment } from '../lib/storage';\n" + HELPER,
            1,
        )
    else:
        t = HELPER + "\n" + t
    print("helper")

t = re.sub(r'className="w-(72|80|64) border-r', 'className="w-[22rem] border-r', t)
t = re.sub(r"className='w-(72|80|64) border-r", "className='w-[22rem] border-r", t)

t = re.sub(
    r"<button[^>]*(?:claimChat|>Claim<)[^>]*>[\s\S]*?Claim[\s\S]*?</button>",
    "",
    t,
    flags=re.I,
)
t = re.sub(r"<button[^>]*>\s*Claim\s*</button>", "", t)

if "Claimed by {claimed.name}" not in t:
    list_pat = re.compile(r"\{list\.map\(\(c\) => \([\s\S]*?\)\)\}")
    m = list_pat.search(t)
    if m:
        new_list = r'''{list.map((c) => {
              const linked = c.ticket_id ? findTicket(c.ticket_id) : undefined;
              const claimed = resolveClaimedAgent(c as any, agents || [], linked as any);
              const isMine = !!(
                currentAgent &&
                claimed &&
                (claimed.id === currentAgent.id ||
                  claimed.id === (currentAgent as { user_id?: string }).user_id ||
                  claimed.name === currentAgent.name)
              );
              const st = (c.status || '').toLowerCase();
              return (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => setSelectedId(c.id)}
                  className={clsx(
                    'w-full text-left px-4 py-3 border-b border-slate-100 dark:border-white/5 hover:bg-slate-50 dark:hover:bg-white/5',
                    selectedId === c.id && 'bg-violet-50 dark:bg-violet-950/40',
                  )}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0 flex-1 pr-1">
                      <div className="text-sm font-medium text-slate-800 dark:text-zinc-100 truncate">
                        {c.customer_name || 'Customer'}
                      </div>
                      {claimed ? (
                        <div
                          className={clsx(
                            'text-[11px] mt-0.5 truncate font-medium',
                            isMine ? 'text-emerald-400' : 'text-violet-300',
                          )}
                        >
                          Claimed by {claimed.name}
                        </div>
                      ) : (
                        <div className="text-[11px] mt-0.5 truncate text-amber-300/90">Unclaimed</div>
                      )}
                      <div className="text-[11px] text-slate-500 dark:text-zinc-500 truncate mt-0.5">
                        {c.branch ? `Branch: ${c.branch}` : c.customer_email || '—'}
                      </div>
                    </div>
                    <span
                      className={clsx(
                        'text-[10px] px-1.5 py-0.5 rounded-full shrink-0 mt-0.5',
                        st === 'on_hold' || st === 'waiting'
                          ? 'bg-amber-500/20 text-amber-300'
                          : st === 'active'
                            ? 'bg-emerald-500/20 text-emerald-300'
                            : 'bg-zinc-500/20 text-zinc-400',
                      )}
                    >
                      {st === 'on_hold' || st === 'waiting' ? 'On Hold' : c.status || 'active'}
                    </span>
                  </div>
                </button>
              );
            })}'''
        t = t[: m.start()] + new_list + t[m.end() :]
        print("list replaced")

claim_btn = re.compile(
    r"currentAgent && !\(selected as \{ agent_id\?: string \}\)\.agent_id \? \([\s\S]*?Claim</button>\s*\) : "
    r"currentAgent && \(selected as \{ agent_id\?: string \}\)\.agent_id === currentAgent\.id \? \([\s\S]*?Yours</span>\s*\) : "
    r"\(selected as \{ agent_id\?: string \}\)\.agent_id \? \([\s\S]*?Claimed</span>\s*\) : null",
)
rep = '''(() => {
                        const linked = selected.ticket_id ? findTicket(selected.ticket_id) : undefined;
                        const claimed = resolveClaimedAgent(selected as any, agents || [], linked as any);
                        const isMine = !!(
                          currentAgent &&
                          claimed &&
                          (claimed.id === currentAgent.id ||
                            claimed.id === (currentAgent as { user_id?: string }).user_id ||
                            claimed.name === currentAgent.name)
                        );
                        if (!claimed) {
                          return (
                            <span className="text-[11px] font-semibold text-amber-200 px-2 py-1 rounded-lg bg-amber-500/15 border border-amber-400/30">
                              Unclaimed
                            </span>
                          );
                        }
                        return (
                          <span
                            className={
                              isMine
                                ? 'text-[11px] font-semibold text-emerald-300 px-2 py-1 rounded-lg bg-emerald-500/20 border border-emerald-400/40'
                                : 'text-[11px] font-semibold text-violet-200 px-2 py-1 rounded-lg bg-violet-500/20 border border-violet-400/40'
                            }
                          >
                            {isMine ? 'Yours · ' : ''}Claimed by {claimed.name}
                          </span>
                        );
                      })()'''
t2, n = claim_btn.subn(rep, t, count=1)
if n:
    t = t2
    print("header claim replaced")
else:
    t = re.sub(r"<button[^>]*>\s*Claim\s*</button>", "", t)
    print("header pattern miss, stripped Claim buttons")

if "Tickets tab ↔ Live Chat" not in t:
    sync = '''
  // Tickets tab ↔ Live Chat: if linked ticket is assigned, mirror onto chat
  useEffect(() => {
    if (!selected || !claimChat) return;
    const ticket = selected.ticket_id ? findTicket(selected.ticket_id) : undefined;
    const ticketAssignee = String(ticket?.assignee_id || '').trim();
    if (!ticketAssignee) return;
    const chatAgent = String((selected as { agent_id?: string }).agent_id || '').trim();
    if (chatAgent) return;
    const name =
      String((ticket as { assignee?: string })?.assignee || '').trim() ||
      (agents || []).find(
        (a: { id: string; user_id?: string; name?: string }) =>
          a.id === ticketAssignee || a.user_id === ticketAssignee,
      )?.name;
    void claimChat(selected.id, ticketAssignee, name);
  }, [selected?.id, selected?.ticket_id, (selected as { agent_id?: string } | null)?.agent_id]);
'''
    for anchor in [
        "const selected = conversations.find((c) => c.id === selectedId) || null;",
        "const selected = conversations.find((c) => c.id === selectedId);",
    ]:
        if anchor in t:
            t = t.replace(anchor, anchor + "\n" + sync, 1)
            print("sync effect")
            break

p.write_text(t)
print(
    "patch_livechat_claim_sidebar_v3 done",
    len(t),
    "ClaimBtns",
    len(re.findall(r">Claim</button>", t)),
    "ClaimedBy",
    t.count("Claimed by"),
    "wide",
    "w-[22rem]" in t,
)
