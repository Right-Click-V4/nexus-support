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

# --- Unify nav icon colors ---
# Source shape (restored CP):
#   <Icon size={18} className={`shrink-0 ${
#     ({ home: "text-violet-700 dark:text-violet-300", ... })[item.id] || "text-zinc-500"
#   }`} />

unified = '<Icon size={18} className={`shrink-0 ${active ? "text-white" : "text-violet-300/80"}`} />'

# Multiline template with object map
pat_map = re.compile(
    r"<Icon\s+size=\{18\}\s+className=\{\`shrink-0 \$\{\s*\(\{[\s\S]*?\}\)\[item\.id\][\s\S]*?\`\}\s*/>",
    re.M,
)
if pat_map.search(s):
    s = pat_map.sub(unified, s, count=1)
    print("nav icon colors unified (object map)")
elif 'active ? "text-white" : "text-violet-300/80"' in s:
    print("nav icons already unified")
else:
    # Fallback: any Icon size={18} inside navItems.map that still has amber/sky rainbow classes
    m = re.search(
        r"navItems\.map\([\s\S]{0,2500}?<Icon\s+size=\{18\}\s+className=\{([^}]+|\`[\s\S]*?\`)\}\s*/>",
        s,
    )
    if m and ("text-amber" in m.group(0) or "text-sky" in m.group(0) or "text-fuchsia" in m.group(0)):
        # Replace only the Icon tag within the match
        block = m.group(0)
        block2 = re.sub(
            r"<Icon\s+size=\{18\}\s+className=\{[\s\S]*?\}\s*/>",
            unified,
            block,
            count=1,
        )
        s = s[: m.start()] + block2 + s[m.end() :]
        print("nav icon colors unified (navItems block)")
    else:
        # Nuclear: replace the color object literal used for nav icons
        obj = re.compile(
            r"\(\{\s*home:\s*\"text-violet-700[\s\S]*?account:\s*\"text-pink[^\"]*\"\s*\}\)\[item\.id\]\s*\|\|\s*\"text-zinc-500\"",
        )
        if obj.search(s):
            s = obj.sub('active ? "text-white" : "text-violet-300/80"', s, count=1)
            print("nav icon colors unified (object only)")
        else:
            print("WARN nav icon pattern miss")

# VIEW_META header icon colors → consistent violet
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
