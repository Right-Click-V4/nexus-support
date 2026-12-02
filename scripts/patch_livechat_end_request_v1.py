#!/usr/bin/env python3
"""LIVECHAT_END_REQUEST_V1:
- Prominent Back to Inbox in customer active chat
- Customer can request agent to end chat
- Agent sees Confirm/Reject banner
- Confirm ends chat (both return to inbox); Reject continues conversation
"""
from pathlib import Path
import re


def patch_portal() -> None:
    p = Path("src/components/PortalLiveChat.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip PLC")
        return
    s = p.read_text()
    if "LIVECHAT_END_REQUEST_V1" in s:
        print("PLC already")
        return

    if "LIVECHAT_INBOX_V1" in s:
        s = s.replace("LIVECHAT_INBOX_V1", "LIVECHAT_INBOX_V1\n/* LIVECHAT_END_REQUEST_V1 */", 1)
    else:
        s = "/* LIVECHAT_END_REQUEST_V1 */\n" + s

    if "requestEndChat" not in s:
        inject = """
  // LIVECHAT_END_REQUEST_V1
  const END_REQ = '[[NEXUS_END_REQUEST]]';
  const END_REJ = '[[NEXUS_END_REJECT]]';
  const END_OK = '[[NEXUS_END_CONFIRM]]';

  const endRequestPending = useMemo(() => {
    const msgs = conversation?.messages || [];
    let last: string | null = null;
    for (const m of msgs) {
      const t = (m.text || (m as { body?: string }).body || '').toString();
      if (t.includes(END_REQ) || t.includes(END_REJ) || t.includes(END_OK)) last = t;
    }
    return !!(last && last.includes(END_REQ) && !last.includes(END_REJ) && !last.includes(END_OK));
  }, [conversation?.messages]);

  const requestEndChat = async () => {
    if (!chatId || endRequestPending) return;
    try {
      await sendChatMessage(
        chatId,
        END_REQ + ' Customer requested to end this chat.',
        'customer',
      );
      await refreshPlatform?.();
    } catch (e) {
      console.warn('end request failed', e);
    }
  };
"""
        m = re.search(r"const goInbox = \(\) => \{[\s\S]*?\n  \};\n", s)
        if m:
            s = s[: m.end()] + inject + s[m.end() :]
            print("end request helpers")
        else:
            print("goInbox block miss")

    old_hdr = """        <button
          type="button"
          onClick={goInbox}
          className="text-xs text-zinc-500 hover:text-rose-600 dark:hover:text-rose-400 px-2 py-1 rounded-lg hover:bg-white/40 dark:hover:bg-white/5"
        >
          Inbox
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-transparent">
        {isOnHold ? ("""

    new_hdr = """        <div className="flex items-center gap-2 shrink-0">
          {conversation?.status !== 'ended' && conversation?.status !== 'archived' ? (
            <button
              type="button"
              onClick={() => void requestEndChat()}
              disabled={endRequestPending}
              className="text-xs font-medium px-2.5 py-1.5 rounded-lg border border-amber-400/40 bg-amber-500/10 text-amber-200 hover:bg-amber-500/20 disabled:opacity-50 disabled:cursor-not-allowed"
              title="Ask the agent to end this chat"
            >
              {endRequestPending ? 'End requested…' : 'Request end chat'}
            </button>
          ) : null}
          <button
            type="button"
            onClick={goInbox}
            className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg border border-violet-400/40 bg-violet-500/15 text-violet-100 hover:bg-violet-500/25"
          >
            <Inbox size={14} />
            Back to Inbox
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-transparent">
        {endRequestPending ? (
          <div className="rounded-xl border border-amber-400/40 bg-amber-500/15 px-4 py-3 text-sm text-amber-100">
            <div className="font-semibold text-amber-50">End chat requested</div>
            <p className="text-xs mt-1 text-amber-100/90">
              Waiting for the agent to confirm or reject. You can keep messaging until they respond.
            </p>
          </div>
        ) : null}
        {isOnHold ? ("""

    if old_hdr in s:
        s = s.replace(old_hdr, new_hdr, 1)
        print("header Back + Request end")
    else:
        print("header pattern miss")

    old_map = "messages.map((m) => {"
    if old_map in s and "END_REQ" in s:
        s = s.replace(
            old_map,
            """messages.map((m) => {
          const rawSys = (m.text || (m as { body?: string }).body || '').toString();
          if (rawSys.includes('[[NEXUS_END_')) {
            const isReq = rawSys.includes(END_REQ);
            const isRej = rawSys.includes(END_REJ);
            const isOk = rawSys.includes(END_OK);
            return (
              <div key={m.id || rawSys + String(m.created_at || '')} className="flex justify-center">
                <div className={`text-[11px] px-3 py-1.5 rounded-full border ${
                  isOk
                    ? 'border-emerald-400/40 bg-emerald-500/10 text-emerald-200'
                    : isRej
                      ? 'border-zinc-400/30 bg-zinc-500/10 text-zinc-300'
                      : 'border-amber-400/40 bg-amber-500/10 text-amber-200'
                }`}>
                  {isOk
                    ? 'Chat ended by agent'
                    : isRej
                      ? 'Agent declined end request — chat continues'
                      : 'You requested to end this chat'}
                </div>
              </div>
            );
          }
""",
            1,
        )
        print("system bubbles for end markers")

    old_title = """            <div className="text-sm font-semibold text-zinc-900 dark:text-white truncate">Live Chat</div>
            <div className="text-[11px] text-zinc-500 dark:text-zinc-400 truncate">
              {conversation?.status === 'ended' ? 'Chat ended' : chatViewers.length > 0 ? `Connected · ${chatViewers.map((v) => v.name).join(', ')}` : 'Connected with support'}
            </div>"""
    new_title = """            <div className="text-sm font-semibold text-zinc-900 dark:text-white truncate">Live Chat</div>
            <div className="text-[11px] text-zinc-500 dark:text-zinc-400 truncate">
              {(() => {
                if ((conversation?.status || '') === 'ended' || (conversation?.status || '') === 'archived') return 'Chat ended';
                const agent = (agents || []).find((a) => a.id === conversation?.agent_id);
                if (agent?.name) return `Agent: ${agent.name}`;
                if (chatViewers.length > 0) return `Connected · ${chatViewers.map((v) => v.name).join(', ')}`;
                return 'Connected with support';
              })()}
            </div>"""
    if old_title in s:
        s = s.replace(old_title, new_title, 1)
        print("agent name in header")

    p.write_text(s)
    print("PLC braces", s.count("{") - s.count("}"))


def patch_agent() -> None:
    p = Path("src/components/LiveChatPage.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip LiveChatPage")
        return
    s = p.read_text()
    if "LIVECHAT_END_REQUEST_V1" in s:
        print("LCP already")
        return

    s = "/* LIVECHAT_END_REQUEST_V1 */\n" + s

    if "endRequestPending" not in s:
        inject = """
  // LIVECHAT_END_REQUEST_V1
  const END_REQ = '[[NEXUS_END_REQUEST]]';
  const END_REJ = '[[NEXUS_END_REJECT]]';
  const END_OK = '[[NEXUS_END_CONFIRM]]';
  const endRequestPending = (() => {
    if (!selected) return false;
    const msgs = selected.messages || [];
    let last: string | null = null;
    for (const m of msgs) {
      const t = (m.text || m.body || '').toString();
      if (t.includes(END_REQ) || t.includes(END_REJ) || t.includes(END_OK)) last = t;
    }
    return !!(last && last.includes(END_REQ) && !last.includes(END_REJ) && !last.includes(END_OK));
  })();

  const confirmEndChat = async () => {
    if (!selected) return;
    try {
      await sendChatMessage(selected.id, END_OK + ' Agent ended this chat.', 'agent');
      await setChatStatus(selected.id, 'ended');
    } catch (e) {
      console.warn(e);
    }
  };

  const rejectEndChat = async () => {
    if (!selected) return;
    try {
      await sendChatMessage(selected.id, END_REJ + ' Agent kept this chat open.', 'agent');
    } catch (e) {
      console.warn(e);
    }
  };
"""
        if "const list = listTab" in s:
            s = s.replace("const list = listTab", inject + "\n  const list = listTab", 1)
            print("agent end helpers")
        else:
            m2 = re.search(r"\n  return \(\n", s)
            if m2:
                s = s[: m2.start()] + "\n" + inject + s[m2.start() :]
                print("agent end helpers alt")
            else:
                print("agent inject miss")

    banner = """
              {endRequestPending ? (
                <div className="mx-4 mt-3 rounded-xl border border-amber-400/50 bg-amber-500/15 px-4 py-3 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="text-sm font-semibold text-amber-100">Customer requested to end this chat</div>
                    <p className="text-[11px] text-amber-100/80 mt-0.5">Confirm to end and archive, or reject to keep chatting.</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => void rejectEndChat()}
                      className="text-xs font-medium px-3 py-1.5 rounded-lg border border-white/20 text-zinc-200 hover:bg-white/5"
                    >
                      Reject
                    </button>
                    <button
                      type="button"
                      onClick={() => void confirmEndChat()}
                      className="text-xs font-semibold px-3 py-1.5 rounded-lg bg-emerald-500 text-white hover:bg-emerald-400"
                    >
                      Confirm end
                    </button>
                  </div>
                </div>
              ) : null}
"""
    needle = '<div className="flex-1 overflow-y-auto p-4 space-y-3">'
    if needle in s and "Customer requested to end this chat" not in s:
        s = s.replace(needle, needle + "\n" + banner, 1)
        print("agent banner")
    else:
        alt = re.search(r'<div className="flex-1 overflow-y-auto[^"]*">', s)
        if alt and "Customer requested to end this chat" not in s:
            s = s[: alt.end()] + "\n" + banner + s[alt.end() :]
            print("agent banner alt")
        else:
            print("agent banner miss", "Customer requested" in s)

    old = "(selected.messages || []).map((m, i) => {"
    if old in s:
        s = s.replace(
            old,
            """(selected.messages || []).map((m, i) => {
                  const sysBody = (m.text || m.body || '').toString();
                  if (sysBody.includes('[[NEXUS_END_')) {
                    const isReq = sysBody.includes(END_REQ);
                    const isRej = sysBody.includes(END_REJ);
                    const isOk = sysBody.includes(END_OK);
                    return (
                      <div key={m.id || i} className="flex justify-center my-1">
                        <span className={`text-[11px] px-2.5 py-1 rounded-full border ${
                          isOk ? 'border-emerald-400/40 text-emerald-300 bg-emerald-500/10'
                          : isRej ? 'border-zinc-500/40 text-zinc-300 bg-zinc-500/10'
                          : 'border-amber-400/40 text-amber-200 bg-amber-500/10'
                        }`}>
                          {isOk ? 'Chat ended' : isRej ? 'End request rejected' : 'Customer requested to end chat'}
                        </span>
                      </div>
                    );
                  }
""",
            1,
        )
        print("agent system bubbles")

    p.write_text(s)
    print("LCP braces", s.count("{") - s.count("}"))


def main() -> None:
    patch_portal()
    patch_agent()
    print("patch_livechat_end_request_v1 done")


if __name__ == "__main__":
    main()
