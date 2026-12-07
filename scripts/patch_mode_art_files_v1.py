#!/usr/bin/env python3
"""Force realMaintenance.jpg / real404.jpg and remove mode-screen buttons. MODE_ART_V1"""
from pathlib import Path
import re

def patch_maint():
    p = Path("src/components/MaintenanceScreen.tsx")
    if not p.exists():
        return
    t = p.read_text(encoding="utf-8")
    t = re.sub(
        r"const src = `\$\{import\.meta\.env\.BASE_URL[^`]*`};",
        "const src = `${import.meta.env.BASE_URL || '/'}realMaintenance.jpg`;",
        t,
        count=1,
    )
    if "realMaintenance.jpg" not in t:
        t = t.replace("maintenance.jpg", "realMaintenance.jpg")
    t = re.sub(
        r"\s*\{onAdminSignIn \? \(\s*<button[^>]*>[\s\S]*?</button>\s*\) : null\}",
        "",
        t,
    )
    p.write_text(t)
    print("MaintenanceScreen -> realMaintenance.jpg")

def patch_404():
    p = Path("src/components/NotFoundScreen.tsx")
    if not p.exists():
        return
    t = p.read_text(encoding="utf-8")
    t = re.sub(r"const src = `\$\{BASE\}[^`]*`;", "const src = `${BASE}real404.jpg`;", t, count=1)
    if "real404.jpg" not in t:
        t = t.replace(
            "const src = `${BASE}${encodeURIComponent('404_ Monsters Overran the Station.png')}`;",
            "const src = `${BASE}real404.jpg`;",
        )
    t = re.sub(r"\s*<div className=\"nf-actions\">[\s\S]*?</div>", "", t, count=1)
    t = re.sub(r"\s*\{onAdminSignIn \? \(\s*<button[\s\S]*?</button>\s*\) : null\}", "", t)
    t = re.sub(r"\s*\{onGoHome \? \(\s*<button[\s\S]*?</button>\s*\) : null\}", "", t)
    p.write_text(t)
    print("NotFoundScreen -> real404.jpg")

patch_maint()
patch_404()
print("patch_mode_art_files_v1 done")
