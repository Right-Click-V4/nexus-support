#!/usr/bin/env python3
"""Ensure public/ has maintenance.jpg and 404.jpg aliases of real* art."""
from pathlib import Path
import shutil

pub = Path("public")
pairs = [
    ("realMaintenance.jpg", "maintenance.jpg"),
    ("real404.jpg", "404.jpg"),
]
for src, dst in pairs:
    a, b = pub / src, pub / dst
    if a.exists() and (not b.exists() or b.stat().st_size != a.stat().st_size):
        shutil.copy(a, b)
        print(f"copied {src} -> {dst}")
    elif b.exists():
        print(f"ok {dst}")
    else:
        print(f"MISSING {src}")
print("ensure_mode_art_files done")
