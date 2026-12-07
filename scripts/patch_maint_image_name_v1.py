#!/usr/bin/env python3
"""Point maintenance art at public/realMaintenance.jpg. MAINT_IMG_NAME_V1"""
from pathlib import Path

replacements = [
    ("maintenance.jpg", "realMaintenance.jpg"),
]

for rel in (
    "src/components/MaintenanceScreen.tsx",
    "scripts/patch_mode_images_v1.py",
):
    p = Path(rel)
    if not p.exists():
        continue
    t = p.read_text(encoding="utf-8")
    orig = t
    for a, b in replacements:
        t = t.replace(a, b)
    if t != orig:
        p.write_text(t)
        print("updated", rel)
    else:
        print("ok", rel)

# Ensure MaintenanceScreen has a concrete src line
p = Path("src/components/MaintenanceScreen.tsx")
if p.exists():
    t = p.read_text(encoding="utf-8")
    if "realMaintenance.jpg" not in t:
        if "const src =" in t:
            import re
            t = re.sub(
                r"const src = `\$\{import\.meta\.env\.BASE_URL[^`]*`";",
                "const src = `${import.meta.env.BASE_URL || '/'}realMaintenance.jpg`;",
                t,
                count=1,
            )
        else:
            t = "const src = `${import.meta.env.BASE_URL || '/'}realMaintenance.jpg`;\n" + t
        p.write_text(t)
        print("forced src on MaintenanceScreen")
print("patch_maint_image_name_v1 done")
