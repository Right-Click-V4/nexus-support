#!/usr/bin/env python3
"""Run avatar embeds for live chat pages + ensure helper."""
from pathlib import Path
import runpy

h = Path("src/lib/chatAvatars.ts")
if not h.exists() or h.stat().st_size < 200:
    print("WARN: chatAvatars.ts missing — deploy may fail imports")

for s in ("scripts/restore_livechat_avatars_lc.py", "scripts/restore_livechat_avatars_plv.py"):
    if Path(s).exists():
        runpy.run_path(s)
    else:
        print("missing", s)
print("patch_chat_avatars_v1 done")
