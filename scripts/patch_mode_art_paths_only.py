#!/usr/bin/env python3
"""Path-only: realMaintenance.jpg + real404.jpg. No button surgery."""
from pathlib import Path
import re

p = Path("src/components/MaintenanceScreen.tsx")
if p.exists():
    t = p.read_text(encoding="utf-8")
    t = t.replace("maintenance.jpg", "realMaintenance.jpg")
    t = t.replace(
        "`${import.meta.env.BASE_URL}realMaintenance.jpg`",
        "`${import.meta.env.BASE_URL || '/'}realMaintenance.jpg`",
    )
    p.write_text(t)
    print("MaintenanceScreen paths OK", "realMaintenance.jpg" in t)

p = Path("src/components/NotFoundScreen.tsx")
if p.exists():
    t = p.read_text(encoding="utf-8")
    t = t.replace(
        "${BASE}${encodeURIComponent('404_ Monsters Overran the Station.png')}",
        "${BASE}real404.jpg",
    )
    t = t.replace(
        '${BASE}${encodeURIComponent("404_ Monsters Overran the Station.png")}',
        "${BASE}real404.jpg",
    )
    if "real404.jpg" not in t:
        t = re.sub(r"const src = `\$\{BASE\}[^`]*`;", "const src = `${BASE}real404.jpg`;", t, count=1)
    p.write_text(t)
    print("NotFoundScreen paths OK", "real404.jpg" in t)

print("patch_mode_art_paths_only done")
