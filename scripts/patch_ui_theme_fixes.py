#!/usr/bin/env python3
"""Safe UI-only patches: light Ops bar, critical=red, dark admin toggles."""
from pathlib import Path
import re

# --- MetricBar ---
p = Path('src/components/MetricBar.tsx')
if p.exists():
    t = p.read_text()
    if 'metric-bar' not in t:
        t2, n = re.subn(
            r'className="bg-gradient-to-r from-zinc-950 via-brand-950 to-zinc-900 text-white rounded-2xl',
            'className="metric-bar rounded-2xl bg-gradient-to-r from-white via-violet-50 to-indigo-50 text-slate-900 dark:from-zinc-950 dark:via-brand-950 dark:to-zinc-900 dark:text-white',
            t,
            count=1,
        )
        if n:
            t = t2
            print('MetricBar class patched')
        else:
            print('MetricBar pattern miss')
    else:
        print('MetricBar already has metric-bar class')
    p.write_text(t)

# --- Analytics priority colors ---
p = Path('src/components/AnalyticsPage.tsx')
if p.exists():
    t = p.read_text()
    if "critical: '#ef4444'" not in t and 'critical: "#ef4444"' not in t:
        t = t.replace(
            "const PRIORITY_COLORS = ['#f97316', '#8b5cf6', '#93c5fd'];",
            """const PRIORITY_COLORS: Record<string, string> = {
  critical: '#ef4444',
  high: '#f97316',
  medium: '#8b5cf6',
  low: '#38bdf8',
};
const PRIORITY_FALLBACK = ['#f97316', '#8b5cf6', '#38bdf8', '#ef4444'];""",
        )
        t = re.sub(
            r'\{byPriority\.map\(\(_, i\) => \(\s*<Cell key=\{i\} fill=\{PRIORITY_COLORS\[i % PRIORITY_COLORS\.length\]\} />\s*\)\)\}',
            '{byPriority.map((entry, i) => (\n                    <Cell key={entry.name || i} fill={PRIORITY_COLORS[entry.name] || PRIORITY_FALLBACK[i % PRIORITY_FALLBACK.length]} />\n                  ))}',
            t,
        )
        print('Analytics priority colors patched')
    else:
        print('Analytics already critical red')
    p.write_text(t)

# --- AdminFeatures toggles ---
p = Path('src/components/AdminFeaturesPage.tsx')
if p.exists():
    t = p.read_text()
    changed = False
    if "dark:bg-zinc-700 dark:text-zinc-100" not in t:
        t = t.replace(
            "maintOn ? 'bg-amber-500 text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'",
            "maintOn ? 'bg-amber-500 text-white shadow-md shadow-amber-500/25' : 'bg-slate-200 text-slate-800 hover:bg-slate-300 dark:bg-zinc-700 dark:text-zinc-100 dark:hover:bg-zinc-600 border border-slate-300/80 dark:border-white/20'",
        )
        t = t.replace(
            "site404On ? 'bg-rose-500 text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'",
            "site404On ? 'bg-rose-500 text-white shadow-md shadow-rose-500/25' : 'bg-slate-200 text-slate-800 hover:bg-slate-300 dark:bg-zinc-700 dark:text-zinc-100 dark:hover:bg-zinc-600 border border-slate-300/80 dark:border-white/20'",
        )
        t = t.replace(
            'className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 flex items-center justify-between gap-4"',
            'className="bg-white dark:bg-white/[0.06] rounded-xl border border-slate-200 dark:border-white/15 shadow-sm p-6 flex items-center justify-between gap-4"',
        )
        t = t.replace(
            'text-sm font-semibold text-slate-900',
            'text-sm font-semibold text-slate-900 dark:text-zinc-100',
        )
        t = t.replace(
            'text-sm text-slate-500 mt-1',
            'text-sm text-slate-500 dark:text-zinc-400 mt-1',
        )
        changed = True
    if changed:
        p.write_text(t)
        print('AdminFeatures dark toggles patched')
    else:
        print('AdminFeatures already dark-aware')

print('patch_ui_theme_fixes done')
