#!/usr/bin/env python3
"""ASSIST_UNLOCK_V10C — fix PlatformContext requestAssist missing } after V10 inject.

v10 inserted ASSIST_REQ_MSG inside the if { without closing the if, which breaks the build.
Also ensure LiveChat assistRev state exists.
"""
from pathlib import Path
import re


def patch_platform() -> None:
    p = Path("src/context/PlatformContext.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip PC")
        return
    s = p.read_text()
    if "ASSIST_UNLOCK_V10C" in s and "ASSIST_REQ_MSG_V10 / ASSIST_UNLOCK_V10C" in s:
        print("PC already")
        return

    broken = """      writeAssistLocal(conversationId, local.assistants, local.requests);
    // ASSIST_REQ_MSG_V10
    try {
      await sendChatMessage(conversationId, '__ASSIST_REQ__:' + agentId, 'agent');
    } catch (e) {
      console.warn('assist req message', e);
    }"""

    fixed = """      writeAssistLocal(conversationId, local.assistants, local.requests);
    }
    // ASSIST_REQ_MSG_V10 / ASSIST_UNLOCK_V10C
    try {
      await sendChatMessage(conversationId, '__ASSIST_REQ__:' + agentId, 'agent');
    } catch (e) {
      console.warn('assist req message', e);
    }"""

    if broken in s:
        s = s.replace(broken, fixed, 1)
        print("fixed missing } in requestAssist")
    else:
        if "writeAssistLocal(conversationId, local.assistants, local.requests);\n    // ASSIST_REQ_MSG_V10" in s:
            s = s.replace(
                "writeAssistLocal(conversationId, local.assistants, local.requests);\n    // ASSIST_REQ_MSG_V10",
                "writeAssistLocal(conversationId, local.assistants, local.requests);\n    }\n    // ASSIST_REQ_MSG_V10 / ASSIST_UNLOCK_V10C",
                1,
            )
            print("heuristic fix")

    if "ASSIST_UNLOCK_V10C" not in s:
        s = s.replace(
            "const requestAssist = async",
            "// ASSIST_UNLOCK_V10C\n  const requestAssist = async",
            1,
        )

    print("PC braces", s.count("{") - s.count("}"))
    p.write_text(s)


def patch_livechat() -> None:
    p = Path("src/components/LiveChatPage.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip LC")
        return
    s = p.read_text()
    if "ASSIST_UNLOCK_V10C" not in s:
        s = "/* ASSIST_UNLOCK_V10C */\n" + s

    if "const [assistRev, setAssistRev] = useState(0);" not in s:
        if "const [listTab, setListTab] = useState<'live' | 'archive'>('live');" in s:
            s = s.replace(
                "const [listTab, setListTab] = useState<'live' | 'archive'>('live');",
                "const [listTab, setListTab] = useState<'live' | 'archive'>('live');\n  const [assistRev, setAssistRev] = useState(0);",
                1,
            )
            print("restored assistRev")
        else:
            s = s.replace(
                "const [selectedId, setSelectedId] = useState<string | null>(null);",
                "const [selectedId, setSelectedId] = useState<string | null>(null);\n  const [assistRev, setAssistRev] = useState(0);",
                1,
            )
            print("restored assistRev alt")

    def keep_first(name: str, text: str) -> str:
        parts = list(re.finditer(rf"\n  const {name} = ", text))
        if len(parts) <= 1:
            return text
        second = parts[1]
        m = re.match(rf"  const {name} = [\s\S]*?;\n", text[second.start() :])
        if m:
            text = text[: second.start()] + text[second.start() + m.end() :]
            print(f"removed 2nd {name}")
        return text

    s = keep_first("ownerName", s)
    s = keep_first("assistingNames", s)
    print("LC braces", s.count("{") - s.count("}"))
    p.write_text(s)


def main() -> None:
    patch_platform()
    patch_livechat()
    print("patch_assist_unlock_v10c done")


if __name__ == "__main__":
    main()
