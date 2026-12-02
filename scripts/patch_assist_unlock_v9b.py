#!/usr/bin/env python3
"""ASSIST_UNLOCK_V9B — fix build break from v9:
- extra } after banner
- assistRev used before declaration (move state up)
- ensure agents from useTickets
"""
from pathlib import Path
import re


def main() -> None:
    p = Path("src/components/LiveChatPage.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip LC")
        return
    s = p.read_text()
    if "ASSIST_UNLOCK_V9B" in s and s.count("{") - s.count("}") == 0 and s.find("const [assistRev") < s.find("void assistRev"):
        print("already ok")
        return

    if "ASSIST_UNLOCK_V9B" not in s:
        s = "/* ASSIST_UNLOCK_V9B */\n" + s

    s = s.replace(
        ') : null}}\n              <div className="flex-1 overflow-y-auto',
        ') : null}\n              <div className="flex-1 overflow-y-auto',
    )
    s = s.replace(") : null}}", ") : null}")
    print("fixed extra brace", s.count("{") - s.count("}"))

    if "const [assistRev, setAssistRev] = useState(0);" in s:
        late = """  // ASSIST_UNLOCK_V8 — bump to re-read localStorage assistants after approve\n  const [assistRev, setAssistRev] = useState(0);\n"""
        s = s.replace(late, "")
        # remove any remaining late decls then re-add once early
        while s.count("const [assistRev, setAssistRev] = useState(0);") > 0:
            s = s.replace("  const [assistRev, setAssistRev] = useState(0);\n", "", 1)
        if "const [listTab, setListTab] = useState<'live' | 'archive'>('live');" in s:
            s = s.replace(
                "const [listTab, setListTab] = useState<'live' | 'archive'>('live');",
                "const [listTab, setListTab] = useState<'live' | 'archive'>('live');\n  const [assistRev, setAssistRev] = useState(0);",
                1,
            )
            print("assistRev moved early")
        else:
            s = s.replace(
                "const [selectedId, setSelectedId] = useState<string | null>(null);",
                "const [selectedId, setSelectedId] = useState<string | null>(null);\n  const [assistRev, setAssistRev] = useState(0);",
                1,
            )
            print("assistRev after selectedId")

    s = s.replace(
        """        try {
          if (typeof assistRev !== 'undefined') void assistRev;
        } catch {}""",
        "        void assistRev;",
    )

    def add_agents(m: re.Match) -> str:
        body = m.group(1)
        if "agents" in body:
            return m.group(0)
        return "const { agents, " + body + "} = useTickets();"

    s2 = re.sub(r"const \{([^}]*)\} = useTickets\(\);", add_agents, s, count=1)
    if s2 != s:
        s = s2
        print("agents added")

    if "ownerName" in s and "const ownerName" not in s:
        inject = """
  const ownerAgent = (agents || []).find((a: { id?: string; email?: string; name?: string }) => a.id === ownerId);
  const ownerName = ownerAgent?.name || (ownerId ? 'Agent' : '');
  const assistingNames = (typeof assistantIds !== 'undefined' ? assistantIds : []).map((id: string) => {
    const a = (agents || []).find((x: { id?: string; name?: string }) => x.id === id);
    return a?.name || null;
  }).filter(Boolean) as string[];
"""
        s = re.sub(r"(const canSendAsAgent = [^;]+;)", r"\1" + inject, s, count=1)
        print("injected ownerName")

    bal = s.count("{") - s.count("}")
    p.write_text(s)
    print("final braces", bal)
    print("assistRev count", s.count("const [assistRev"))
    print("patch_assist_unlock_v9b done")


if __name__ == "__main__":
    main()
