#!/usr/bin/env python3
"""Point maintenance/404 screens at real*.jpg only. Do NOT inject useBranding."""
from pathlib import Path
import re

def strip_branding_hook(t: str) -> str:
    t = re.sub(r"import \{ useBranding \} from ['\"]\.\./context/BrandingContext['\"];\n?", "", t)
    t = re.sub(r"const \{ branding \} = useBranding\(\);\n?", "", t)
    t = re.sub(
        r"const src = \(branding\.(maintenanceImageUrl|site404ImageUrl)[^;]+;\n?",
        "",
        t,
    )
    return t

def ensure_art(path: str, primary: str, legacy: list[str]) -> None:
    p = Path(path)
    if not p.exists():
        print(path, "missing")
        return
    t = strip_branding_hook(p.read_text(encoding="utf-8", errors="ignore"))
    for old in legacy:
        t = t.replace(old, primary)
    # Prefer real*.jpg in any leftover src constants
    if primary not in t:
        t = t.replace("maintenance.jpg", primary).replace("404.jpg", primary)
    # Never hide image on error
    t = t.replace("el.style.display = 'none';", "/* keep visible */")
    t = t.replace('el.style.display = "none";', "/* keep visible */")
    p.write_text(t)
    print(path, "->", primary, "hasBrandingHook=", "useBranding" in t)

ensure_art(
    "src/components/MaintenanceScreen.tsx",
    "realMaintenance.jpg",
    ["maintenance.jpg", "DEFAULT_MAINT_SRC"],
)
ensure_art(
    "src/components/NotFoundScreen.tsx",
    "real404.jpg",
    [
        "404.jpg",
        "404_ Monsters Overran the Station.png",
        "DEFAULT_404_SRC",
    ],
)
print("patch_mode_images_v1 done (no branding inject)")
