#!/usr/bin/env python3
"""ASSIST_UNLOCK_V8:
- Fix localStorage key mismatch (nexus-assist-local vs nexus-chat-assist)
- Force UI re-render when assist approved so lock banner clears and send unlocks
- Always post __ASSIST_OK__/__ASSIST_NO__ system messages on respond
"""
from pathlib import Path


def patch_livechat() -> None:
    p = Path("src/components/LiveChatPage.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip LC")
        return
    s = p.read_text()
    if "ASSIST_UNLOCK_V8" in s:
        print("LC already")
        return

    s = "/* ASSIST_UNLOCK_V8 */\n" + s

    if "nexus-assist-local:" in s:
        s = s.replace("nexus-assist-local:", "nexus-chat-assist-")
        s = s.replace("`nexus-chat-assist-${selectedId}`", "'nexus-chat-assist-' + selectedId")
        print("fixed assist localStorage key")

    if "assistRev" not in s:
        if "const [liveAssistReqs, setLiveAssistReqs] = useState<string[]>([]);" in s:
            s = s.replace(
                "const [liveAssistReqs, setLiveAssistReqs] = useState<string[]>([]);",
                """const [liveAssistReqs, setLiveAssistReqs] = useState<string[]>([]);
  // ASSIST_UNLOCK_V8 — bump to re-read localStorage assistants after approve
  const [assistRev, setAssistRev] = useState(0);""",
                1,
            )
            print("assistRev state")
        else:
            s = s.replace(
                "const [listTab, setListTab] = useState<'live' | 'archive'>('live');",
                """const [listTab, setListTab] = useState<'live' | 'archive'>('live');
  const [assistRev, setAssistRev] = useState(0);""",
                1,
            )
            print("assistRev state alt")

    old_as = """      ...(() => {
        try {
          if (!selected) return [] as string[];
          const raw = localStorage.getItem('nexus-chat-assist-' + selected.id);
          if (!raw) return [] as string[];
          return (JSON.parse(raw) as { assistants?: string[] }).assistants || [];
        } catch {
          return [] as string[];
        }
      })(),"""
    new_as = """      ...(() => {
        void assistRev; // ASSIST_UNLOCK_V8 — re-run when assist state changes
        try {
          if (!selected) return [] as string[];
          const raw = localStorage.getItem('nexus-chat-assist-' + selected.id);
          if (!raw) return [] as string[];
          return (JSON.parse(raw) as { assistants?: string[] }).assistants || [];
        } catch {
          return [] as string[];
        }
      })(),"""
    if old_as in s:
        s = s.replace(old_as, new_as, 1)
        print("assistantIds tracks assistRev")

    old_req = """      ...(() => {
        try {
          if (!selected) return [] as string[];
          const raw = localStorage.getItem('nexus-chat-assist-' + selected.id);
          if (!raw) return [] as string[];
          return (JSON.parse(raw) as { requests?: string[] }).requests || [];
        } catch {
          return [] as string[];
        }
      })(),"""
    new_req = """      ...(() => {
        void assistRev;
        try {
          if (!selected) return [] as string[];
          const raw = localStorage.getItem('nexus-chat-assist-' + selected.id);
          if (!raw) return [] as string[];
          return (JSON.parse(raw) as { requests?: string[] }).requests || [];
        } catch {
          return [] as string[];
        }
      })(),"""
    if old_req in s:
        s = s.replace(old_req, new_req, 1)
        print("pending tracks assistRev")

    if "setAssistRev((n) => n + 1)" not in s:
        s = s.replace(
            "if (accept && aid === myId) setMsg('Your assist request was approved — you can send messages now');",
            """if (accept && aid === myId) setMsg('Your assist request was approved — you can send messages now');
        setAssistRev((n) => n + 1);""",
        )
        s = s.replace(
            "if (!accept && aid === myId) setMsg('Your assist request was declined');",
            """if (!accept && aid === myId) setMsg('Your assist request was declined');
        setAssistRev((n) => n + 1);""",
        )
        s = s.replace(
            """        if ((data.assistants || []).includes(myId)) {
          void refreshPlatform?.();
        }""",
            """        if ((data.assistants || []).includes(myId)) {
          setAssistRev((n) => n + 1);
          void refreshPlatform?.();
        }""",
        )
        if "if (changed) {" in s:
            s = s.replace(
                "if (changed) {\n        localStorage.setItem(key, JSON.stringify(data));",
                "if (changed) {\n        localStorage.setItem(key, JSON.stringify(data));\n        setAssistRev((n) => n + 1);",
                1,
            )
        print("assistRev bumps")

    s = s.replace(
        "if (typeof respondAssist === 'function') await respondAssist(selected.id, rid, true);",
        "if (typeof respondAssist === 'function') await respondAssist(selected.id, rid, true);\n                            setAssistRev((n) => n + 1);",
    )
    s = s.replace(
        "if (typeof respondAssist === 'function') await respondAssist(selected.id, rid, false);",
        "if (typeof respondAssist === 'function') await respondAssist(selected.id, rid, false);\n                            setAssistRev((n) => n + 1);",
    )

    if "{!canSendAsAgent && as === 'agent'" in s:
        s = s.replace(
            "{!canSendAsAgent && as === 'agent'",
            "{!canSendAsAgent && !isAssistant && as === 'agent'",
            1,
        )
        print("banner respects isAssistant")

    p.write_text(s)
    print("LC braces", s.count("{") - s.count("}"))


def patch_platform() -> None:
    p = Path("src/context/PlatformContext.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip PC")
        return
    s = p.read_text()
    if "ASSIST_UNLOCK_V8" in s:
        print("PC already")
        return

    if "const flag = accept ? '__ASSIST_OK__:' : '__ASSIST_NO__:';" in s:
        if "await sendChatMessage(conversationId, flag + agentId" not in s:
            s = s.replace(
                "const flag = accept ? '__ASSIST_OK__:' : '__ASSIST_NO__:';",
                """const flag = accept ? '__ASSIST_OK__:' : '__ASSIST_NO__:';
      // ASSIST_UNLOCK_V8 — durable cross-session unlock via chat message
      try {
        await sendChatMessage(conversationId, flag + agentId, 'agent');
      } catch (e) {
        console.warn('assist flag message', e);
      }""",
                1,
            )
            print("ensure ASSIST flag message")
        else:
            print("flag message already")
    else:
        inject = """
    // ASSIST_UNLOCK_V8
    try {
      const flag = accept ? '__ASSIST_OK__:' : '__ASSIST_NO__:';
      await sendChatMessage(conversationId, flag + agentId, 'agent');
    } catch (e) {
      console.warn('assist flag message', e);
    }
"""
        idx = s.find("const respondAssist = async")
        if idx > 0:
            w = s.find("writeAssistLocal(conversationId, local.assistants, local.requests);", idx)
            if w > 0:
                end = w + len("writeAssistLocal(conversationId, local.assistants, local.requests);")
                s = s[:end] + inject + s[end:]
                print("injected ASSIST flag message")

    s = s.replace("nexus-assist-local:", "nexus-chat-assist-")
    if "ASSIST_UNLOCK_V8" not in s:
        s = s.replace(
            "const writeAssistLocal = ",
            "// ASSIST_UNLOCK_V8\n  const writeAssistLocal = ",
            1,
        )

    p.write_text(s)
    print("PC braces", s.count("{") - s.count("}"))


def main() -> None:
    patch_livechat()
    patch_platform()
    print("patch_assist_unlock_v8 done")


if __name__ == "__main__":
    main()
