#!/usr/bin/env python3
"""ASSIST_UNLOCK_V10B — fix deploy break:
Duplicate const ownerName / assistingNames (v9 chip block + v10 block).
Also move late useState(liveAssistReqs) is ok if always called; just dedupe names.
"""
from pathlib import Path
import re


def main() -> None:
    p = Path("src/components/LiveChatPage.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip")
        return
    s = p.read_text()
    if "ASSIST_UNLOCK_V10B" in s and s.count("const ownerName") <= 1 and s.count("const assistingNames") <= 1:
        print("already ok")
        return

    if "ASSIST_UNLOCK_V10B" not in s:
        s = "/* ASSIST_UNLOCK_V10B */\n" + s

    # Remove ASSIST_CHIP_V9 duplicate block if both exist
    chip = re.search(
        r"\n  // ASSIST_CHIP_V9\n"
        r"  const ownerAgent = \(agents \|\| \[\]\)\.find\([\s\S]*?\n"
        r"  const ownerName = ownerAgent\?\.name \|\| \(ownerId \? 'Agent' : ''\);\n"
        r"  const assistingNames = assistantIds\n"
        r"    \.map\([\s\S]*?\.filter\(Boolean\) as string\[\];\n",
        s,
    )
    if chip and s.count("const ownerName") > 1:
        s = s[: chip.start()] + "\n" + s[chip.end() :]
        print("removed ASSIST_CHIP_V9 duplicate block")

    def keep_first(name: str, text: str) -> str:
        pattern = rf"(\n  const {name} = )"
        parts = list(re.finditer(pattern, text))
        if len(parts) <= 1:
            return text
        second = parts[1]
        m = re.match(
            rf"  const {name} = [\s\S]*?;\n",
            text[second.start() :],
        )
        if m:
            text = text[: second.start()] + text[second.start() + m.end() :]
            print(f"removed 2nd const {name}")
        return text

    s = keep_first("ownerName", s)
    s = keep_first("assistingNames", s)
    s = keep_first("ownerAgent", s)

    s = s.replace(") : null}}", ") : null}")
    s = s.replace(") : null}}\n", ") : null}\n")

    print("ownerName count", s.count("const ownerName"))
    print("assistingNames count", s.count("const assistingNames"))
    print("braces", s.count("{") - s.count("}"))
    print("parens", s.count("(") - s.count(")"))

    p.write_text(s)
    print("patch_assist_unlock_v10b done")


if __name__ == "__main__":
    main()
