#!/usr/bin/env python3
"""Accurate chat avatars: helper + agent/customer live chat UIs."""
from pathlib import Path
import runpy
for s in (
    "scripts/restore_chat_avatars_helper.py",
    "scripts/restore_livechat_avatars_plv.py",
    "scripts/restore_livechat_avatars_lc.py",
):
    if Path(s).exists():
        runpy.run_path(s)
    else:
        print("missing", s)
print("patch_chat_avatars_v1 done")
