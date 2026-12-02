#!/usr/bin/env python3
"""LIVECHAT_CLEAR_ENDED_V1:
- Fix TDZ crash: chatAgent must be declared after deskAgents
- Clear agent Live Chat selection when conversation ends/archives (panel goes blank)
- Hide end-request banner after Confirm/Reject
- Don't auto-select archived/ended chats on Live tab
"""
from pathlib import Path
import re


def patch_portal_tdz() -> None:
    p = Path("src/components/PortalLiveChat.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip PLC")
        return
    s = p.read_text()

    m = re.search(
        r"\n  // LIVECHAT_END_FIX_V2 — agent avatar for bubbles\n  const chatAgent = useMemo\(\(\) => \{[\s\S]*?\n  \}, \[conversation\?\.agent_id, agents, deskAgents\]\);\n",
        s,
    )
    block = m.group(0) if m else None
    if block:
        s = s.replace(block, "\n", 1)
        print("removed early chatAgent")
    elif "const chatAgent = useMemo" in s:
        m2 = re.search(
            r"\n  const chatAgent = useMemo\(\(\) => \{[\s\S]*?\}, \[conversation\?\.agent_id, agents, deskAgents\]\);\n",
            s,
        )
        if m2:
            block = m2.group(0)
            s = s.replace(block, "\n", 1)
            print("removed early chatAgent alt")
        else:
            print("chatAgent block extract miss")
            block = None

    if not block:
        block = """
  // LIVECHAT_CLEAR_ENDED_V1 — after deskAgents (avoid TDZ)
  const chatAgent = useMemo(() => {
    const id = conversation?.agent_id;
    if (!id) return null;
    const fromAgents = (agents || []).find((a) => a.id === id || (a as { user_id?: string }).user_id === id);
    const fromDesk = (deskAgents || []).find((a) => a.id === id);
    if (!fromAgents && !fromDesk) return null;
    return {
      ...(fromAgents || {}),
      ...(fromDesk || {}),
      id: (fromAgents || fromDesk)!.id,
      name: (fromAgents || fromDesk)!.name || 'Agent',
      avatar_url:
        (fromAgents as { avatar_url?: string } | undefined)?.avatar_url ||
        (fromDesk as { avatar_url?: string } | undefined)?.avatar_url ||
        null,
      initials:
        (fromAgents as { initials?: string } | undefined)?.initials ||
        ((fromAgents || fromDesk)!.name || 'AG').slice(0, 2).toUpperCase(),
    };
  }, [conversation?.agent_id, agents, deskAgents]);
"""

    anchor = None
    for pat in [
        r"const \[deskAgents, setDeskAgents\] = useState<DeskAgent\[\]>\(\[\]\);\n  const \[presenceTick, setPresenceTick\] = useState\(0\);\n  useEffect\(\(\) => \{\n    return watchDeskPresence\(setDeskAgents\);\n  \}, \[\]\);\n",
        r"const \[deskAgents, setDeskAgents\] = useState<DeskAgent\[\]>\(\[\]\);\n  useEffect\(\(\) => \{\n    return watchDeskPresence\(setDeskAgents\);\n  \}, \[\]\);\n",
        r"const \[deskAgents, setDeskAgents\] = useState<DeskAgent\[\]>\(\[\]\);\n",
    ]:
        mm = re.search(pat, s)
        if mm:
            anchor = mm
            break

    if anchor:
        after = s[anchor.end() : anchor.end() + 400]
        if "const chatAgent = useMemo" not in s[anchor.end() :]:
            s = s[: anchor.end()] + block + s[anchor.end() :]
            print("chatAgent after deskAgents")
        else:
            ca = s.find("const chatAgent = useMemo")
            da = s.find("const [deskAgents")
            if ca >= 0 and da >= 0 and ca < da:
                m3 = re.search(
                    r"\n  const chatAgent = useMemo\(\(\) => \{[\s\S]*?\}, \[conversation\?\.agent_id, agents, deskAgents\]\);\n",
                    s,
                )
                if m3:
                    blk = m3.group(0)
                    s = s.replace(blk, "\n", 1)
                    da2 = re.search(r"const \[deskAgents, setDeskAgents\] = useState<DeskAgent\[\]>\(\[\]\);\n", s)
                    if da2:
                        s = s[: da2.end()] + blk + s[da2.end() :]
                        print("forced move")
            else:
                print("chatAgent order ok", ca, da)
    else:
        print("deskAgents anchor miss")

    if "LIVECHAT_CLEAR_ENDED_V1" not in s:
        s = s.replace("/* LIVECHAT_END_REQUEST_V1 */", "/* LIVECHAT_END_REQUEST_V1 */\n/* LIVECHAT_CLEAR_ENDED_V1 */", 1)
        if "LIVECHAT_CLEAR_ENDED_V1" not in s:
            s = "/* LIVECHAT_CLEAR_ENDED_V1 */\n" + s

    p.write_text(s)
    ca = s.find("const chatAgent = useMemo")
    da = s.find("const [deskAgents")
    print("order deskAgents", da, "chatAgent", ca, "ok", da >= 0 and ca > da)
    print("PLC braces", s.count("{") - s.count("}"))


def patch_agent_clear() -> None:
    p = Path("src/components/LiveChatPage.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip LCP")
        return
    s = p.read_text()
    if "LIVECHAT_CLEAR_ENDED_V1" in s and "LIVECHAT_CLEAR_ENDED_V1 — clear selection" in s:
        print("LCP clear already")
        return

    if "LIVECHAT_CLEAR_ENDED_V1" not in s:
        s = "/* LIVECHAT_CLEAR_ENDED_V1 */\n" + s

    old_auto = """    if (!selectedId && conversations[0]) setSelectedId(conversations[0].id);
  }, [conversations, selectedId]);"""
    new_auto = """    // LIVECHAT_CLEAR_ENDED_V1 — don't auto-open ended/archived on Live tab
    if (!selectedId) {
      const firstLive = conversations.find((c) => {
        const st = (c.status || '').toLowerCase();
        return st !== 'ended' && st !== 'archived';
      });
      if (firstLive) setSelectedId(firstLive.id);
    }
  }, [conversations, selectedId]);"""
    if old_auto in s:
        s = s.replace(old_auto, new_auto, 1)
        print("auto-select fixed")
    else:
        print("auto-select pattern miss")

    clear_effect = """
  // LIVECHAT_CLEAR_ENDED_V1 — clear selection when ended (panel goes blank)
  useEffect(() => {
    if (!selectedId) return;
    const c = conversations.find((x) => x.id === selectedId);
    if (!c) return;
    const st = (c.status || '').toLowerCase();
    if (st === 'ended' || st === 'archived') {
      if (listTab === 'live') setSelectedId(null);
    }
  }, [conversations, selectedId, listTab]);
"""
    if "LIVECHAT_CLEAR_ENDED_V1 — clear selection" not in s:
        if "const selected = conversations.find((c) => c.id === selectedId) || null;" in s:
            s = s.replace(
                "const selected = conversations.find((c) => c.id === selectedId) || null;",
                "const selected = conversations.find((c) => c.id === selectedId) || null;\n" + clear_effect,
                1,
            )
            print("clear-on-end effect")
        else:
            print("selected const miss")

    s = s.replace(
        """      await setChatStatus(id, 'ended');
      try {
        await sendChatMessage(id, END_OK + ' Agent ended this chat.', 'agent');
      } catch {
        /* status already ended */
      }""",
        """      await setChatStatus(id, 'ended');
      try {
        await sendChatMessage(id, END_OK + ' Agent ended this chat.', 'agent');
      } catch {
        /* status already ended */
      }
      setSelectedId(null);""",
        1,
    )

    empty_block = """
          {!selected ? (
            <div className="flex-1 flex items-center justify-center p-8 text-center">
              <div>
                <p className="text-sm font-medium text-zinc-500 dark:text-zinc-400">No conversation selected</p>
                <p className="text-xs text-zinc-500 mt-1">Choose a live chat from the list, or open Archive for ended chats.</p>
              </div>
            </div>
          ) : null}
"""
    if "No conversation selected" not in s:
        for detail_start in [
            '<div className="flex-1 flex flex-col min-w-0',
            '<div className="flex-1 min-w-0 flex flex-col',
            '<div className="flex flex-col flex-1 min-h-0',
        ]:
            if detail_start in s:
                idx = s.find(detail_start)
                gt = s.find(">", idx)
                if gt > 0:
                    s = s[: gt + 1] + empty_block + s[gt + 1 :]
                    print("empty state injected")
                    break
        else:
            print("detail column miss for empty state")

    p.write_text(s)
    print("LCP braces", s.count("{") - s.count("}"))


def main() -> None:
    patch_portal_tdz()
    patch_agent_clear()
    print("patch_livechat_clear_ended_v1 done")


if __name__ == "__main__":
    main()
