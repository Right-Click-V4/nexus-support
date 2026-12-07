#!/usr/bin/env python3
"""Customer portal: star-X brand mark + unified nav icon colors (no rainbow tabs)."""
from pathlib import Path
import re

p = Path("src/components/CustomerPortal.tsx")
if not p.exists() or p.stat().st_size < 20000:
    print("skip CP too small")
    raise SystemExit(0)

s = p.read_text()

# --- Brand mark: orbital circle -> star-X ---
new_brand = '''function BrandMark({ className = 'w-8 h-8' }: { className?: string }) {
  return (
    <div className={`${className} rounded-xl bg-gradient-to-br from-violet-600 to-fuchsia-600 flex items-center justify-center shadow-md shadow-violet-900/40`}>
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden>
        <path d="M4 4 L20 20 M20 4 L4 20" stroke="white" strokeWidth="3.2" strokeLinecap="round" />
        <path d="M12 2 L13.6 9.6 L21 11.2 L13.6 12.8 L12 20.5 L10.4 12.8 L3 11.2 L10.4 9.6 Z" fill="white" />
        <circle cx="12" cy="11.2" r="1.4" fill="white" />
      </svg>
    </div>
  );
}'''

old_brand = re.search(
    r"function BrandMark\(\{ className = 'w-8 h-8' \}: \{ className\?: string \}\) \{[\s\S]*?\n\}",
    s,
)
if old_brand:
    s = s[: old_brand.start()] + new_brand + s[old_brand.end() :]
    print("BrandMark -> star-X")
elif "M4 4 L20 20 M20 4 L4 20" in s:
    print("BrandMark already X")
else:
    print("WARN BrandMark pattern miss")

# --- Unify nav icon colors (active = white, idle = soft violet) ---
# Replace the big inline color map on <Icon ... className=...>
old_icon_cls = re.compile(
    r"<Icon size=\{18\} className=\{\`shrink-0 \$\{\{[\s\S]*?\}\}\[item\.id\] \|\| \"text-zinc-500\"\}\`\} />"
)
new_icon = (
    '<Icon size={18} className={`shrink-0 ${active ? "text-white" : "text-violet-300/80"}`} />'
)
if old_icon_cls.search(s):
    s = old_icon_cls.sub(new_icon, s, count=1)
    print("nav icon colors unified (regex map)")
elif 'active ? "text-white" : "text-violet-300/80"' in s:
    print("nav icons already unified")
else:
    # Softer fallback: strip per-id color object if present in a simpler form
    soft = re.compile(
        r"className=\{\`shrink-0 \$\{\(\{[^}]+\}\)\[item\.id\][^`]*\`\}"
    )
    if soft.search(s):
        s = soft.sub(
            'className={`shrink-0 ${active ? "text-white" : "text-violet-300/80"}`}',
            s,
            count=1,
        )
        print("nav icon colors unified (soft)")
    else:
        # Last resort: replace known rainbow class fragments inside Icon className
        if "text-amber-600 dark:text-amber-400" in s and "navItems.map" in s:
            # Find Icon line inside navItems.map block
            m = re.search(
                r"(navItems\.map\([\s\S]{0,800}?<Icon size=\{18\} className=\{)([^}]+)(\} />)",
                s,
            )
            if m:
                s = s[: m.start(2)] + '`shrink-0 ${active ? "text-white" : "text-violet-300/80"}`' + s[m.end(2) :]
                print("nav icon colors unified (block)")
            else:
                print("WARN nav icon pattern miss")
        else:
            print("WARN nav icon pattern miss")

# VIEW_META icon colors — make them consistent violet (used in page headers)
s2, n = re.subn(
    r"iconColor: 'text-[^']+'",
    "iconColor: 'text-violet-300'",
    s,
)
if n:
    s = s2
    print(f"VIEW_META iconColor unified ({n})")

p.write_text(s)
print("patch_portal_brand_nav_v1 done", len(s))
