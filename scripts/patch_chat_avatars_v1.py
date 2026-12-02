#!/usr/bin/env python3
"""Restore accurate chat avatars (helper + both live chat UIs). Safe if embeds missing."""
from pathlib import Path
import runpy

def safe(s: str):
    if not Path(s).exists():
        print("missing", s)
        return
    try:
        runpy.run_path(s)
    except Exception as e:
        print("WARN", s, e)

for s in (
    "scripts/restore_chat_avatars_helper.py",
    "scripts/restore_livechat_avatars_plv.py",
    "scripts/restore_livechat_avatars_lc.py",
):
    safe(s)
print("patch_chat_avatars_v1 done")
