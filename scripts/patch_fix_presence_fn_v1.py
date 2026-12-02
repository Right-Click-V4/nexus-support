#!/usr/bin/env python3
"""FIX_PRESENCE_FN_V1: SystemAppCore called setPresenceStatus which is not exported —
TicketContext exports updateAgentStatus. Alias on destructure to stop 'u is not a function'."""
from pathlib import Path
import re


def main() -> None:
    p = Path("src/SystemAppCore.tsx")
    if not p.exists() or p.stat().st_size < 2000:
        print("skip SAC")
        return
    s = p.read_text()
    if "FIX_PRESENCE_FN_V1" in s and "updateAgentStatus: setPresenceStatus" in s:
        print("already fixed")
        return

    if "FIX_PRESENCE_FN_V1" not in s:
        s = "/* FIX_PRESENCE_FN_V1 */\n" + s

    replacements = [
        (
            "const { currentAgent, touchPresence, setPresenceStatus } = useTickets();",
            "const { currentAgent, touchPresence, updateAgentStatus: setPresenceStatus } = useTickets();",
        ),
        (
            "const { currentAgent, setPresenceStatus, touchPresence } = useTickets();",
            "const { currentAgent, updateAgentStatus: setPresenceStatus, touchPresence } = useTickets();",
        ),
        (
            "const { tickets, usingSupabase, currentAgent, setPresenceStatus } = useTickets();",
            "const { tickets, usingSupabase, currentAgent, updateAgentStatus: setPresenceStatus } = useTickets();",
        ),
    ]
    n = 0
    for old, new in replacements:
        if old in s:
            s = s.replace(old, new)
            n += 1
            print("fixed", old[:50])

    if "setPresenceStatus" in s and "updateAgentStatus: setPresenceStatus" not in s:
        s2 = re.sub(
            r"const \{([^}]*), setPresenceStatus([^}]*)\} = useTickets\(\);",
            r"const {\1, updateAgentStatus: setPresenceStatus\2} = useTickets();",
            s,
        )
        if s2 != s:
            s = s2
            n += 1
            print("regex fixed setPresenceStatus")

    if "void setPresenceStatus('online')" in s and "typeof setPresenceStatus" not in s:
        s = s.replace(
            "void setPresenceStatus('online')",
            "typeof setPresenceStatus === 'function' && void setPresenceStatus('online')",
        )
        s = s.replace(
            "void setPresenceStatus('offline')",
            "typeof setPresenceStatus === 'function' && void setPresenceStatus('offline')",
        )
        print("guarded calls")

    p.write_text(s)
    print("replacements", n)
    print("SAC braces", s.count("{") - s.count("}"))
    print("has alias", "updateAgentStatus: setPresenceStatus" in s)
    print("patch_fix_presence_fn_v1 done")


if __name__ == "__main__":
    main()
