#!/usr/bin/env python3
"""Upgrade Customer Portal Account tab to modern glass card (inline, no external panel import)."""
from pathlib import Path
import re

p = Path('src/components/CustomerPortal.tsx')
cp = p.read_text()

if 'PortalLiveChat' not in cp or len(cp) < 50000:
    print('SKIP wire: CustomerPortal missing or too small', len(cp))
    raise SystemExit(0)

# Prefer rich inline Account UI so we never depend on AccountProfilePanel compile graph
acc_pat = re.compile(r"\{view === 'account' && \([\s\S]*?\n            \)\}", re.M)
acc_new = """{view === 'account' && (
              <div className="w-full max-w-lg mx-auto">
                <section className="portal-overview-glass rounded-2xl overflow-hidden">
                  <div className="relative px-5 py-6 sm:px-7 sm:py-7">
                    <div
                      className="pointer-events-none absolute inset-0 opacity-60"
                      style={{
                        background:
                          'radial-gradient(ellipse 80% 60% at 15% 20%, rgba(192,38,211,0.22), transparent 55%), radial-gradient(ellipse 70% 50% at 85% 80%, rgba(99,102,241,0.18), transparent 50%)',
                      }}
                    />
                    <div className="relative flex flex-col sm:flex-row items-center gap-4">
                      <div className="w-16 h-16 sm:w-20 sm:h-20 rounded-full bg-gradient-to-br from-fuchsia-500 via-violet-500 to-indigo-600 flex items-center justify-center text-white text-xl font-semibold shadow-xl shadow-violet-900/40 ring-2 ring-white/20 shrink-0">
                        {initials}
                      </div>
                      <div className="text-center sm:text-left min-w-0 flex-1">
                        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-fuchsia-300/90">Your profile</p>
                        <h1 className="mt-1 text-xl sm:text-2xl font-semibold tracking-tight text-white truncate">{displayName}</h1>
                        <p className="mt-1 text-sm text-zinc-400 truncate">{user?.email}</p>
                        <p className="mt-2 text-[12px] text-zinc-500 leading-relaxed">
                          Profile details and sign-in information for this customer account.
                        </p>
                      </div>
                    </div>
                  </div>
                  {requiresAuth && (
                    <div className="px-5 pb-5 sm:px-7">
                      <button
                        type="button"
                        onClick={() => void signOut()}
                        className="flex items-center justify-center gap-2 w-full py-2.5 text-sm font-medium text-zinc-200 border border-white/15 rounded-xl hover:bg-white/10 transition"
                      >
                        <LogOut size={16} /> Sign out
                      </button>
                    </div>
                  )}
                </section>
              </div>
            )}"""

m = acc_pat.search(cp)
if m:
    # Skip if already our modern inline panel
    if 'Your profile' in m.group(0) and 'portal-overview-glass' in m.group(0):
        print('account already modern')
    else:
        cp = cp[: m.start()] + acc_new + cp[m.end() :]
        print('account panel modernized (inline)')
else:
    print('account block not found')

for v in ("view === 'submit'", "view === 'help'", "view === 'mytickets'", 'PortalLiveChat', 'HELP_ARTICLES'):
    if v not in cp:
        print('ABORT: missing', v, '— not writing')
        raise SystemExit(1)
if len(cp) < 90000:
    print('ABORT: file too small', len(cp))
    raise SystemExit(1)

p.write_text(cp)
print('CP account wire OK', len(cp))
