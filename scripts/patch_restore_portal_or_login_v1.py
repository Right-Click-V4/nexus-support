#!/usr/bin/env python3
"""RESTORE PortalOrLogin if a prior patch deleted it (ReferenceError crash)."""
from pathlib import Path

p = Path("src/SystemAppCore.tsx")
if not p.exists() or p.stat().st_size < 2000:
    print("skip")
    raise SystemExit(0)

s = p.read_text()

if "function PortalOrLogin" in s or "PortalOrLogin = " in s:
    print("PortalOrLogin already defined")
    if "export function PortalOrLogin" not in s and "function PortalOrLogin" in s:
        s = s.replace("function PortalOrLogin", "export function PortalOrLogin", 1)
        p.write_text(s)
        print("exported")
    raise SystemExit(0)

has_guard = "function PortalRoleGuard" in s

if has_guard:
    fn = '''
export function PortalOrLogin() {
  const { user, loading, accountRole } = useAuth();

  useEffect(() => {
    if (loading || !user) return;
    if (accountRole === 'customer') return;
    try {
      const path = (window.location.pathname || '').toLowerCase();
      const hash = (window.location.hash || '').replace(/^#\\/?/, '').toLowerCase();
      if (path.includes('portal') || hash === 'portal' || hash.startsWith('portal/')) {
        const origin = window.location.origin;
        const base = path.replace(/\\/portal.*$/i, '').replace(/\\/?$/, '') || '';
        window.location.replace(origin + (base || '/'));
      }
    } catch {
      /* ignore */
    }
  }, [user, loading, accountRole]);

  if (loading) {
    return <BootLoader label="Loading\u2026" />;
  }

  if (!user) {
    return <LoginPage />;
  }

  if (accountRole === 'agent' || accountRole === 'admin') {
    return <BootLoader label="Opening agent workspace\u2026" />;
  }

  return (
    <PortalRoleGuard>
      <PortalShell />
    </PortalRoleGuard>
  );
}

'''
else:
    fn = '''
export function PortalOrLogin() {
  const { user, loading, accountRole } = useAuth();

  useEffect(() => {
    if (loading || !user) return;
    if (accountRole === 'customer') return;
    try {
      const path = (window.location.pathname || '').toLowerCase();
      const hash = (window.location.hash || '').replace(/^#\\/?/, '').toLowerCase();
      if (path.includes('portal') || hash === 'portal' || hash.startsWith('portal/')) {
        const origin = window.location.origin;
        const base = path.replace(/\\/portal.*$/i, '').replace(/\\/?$/, '') || '';
        window.location.replace(origin + (base || '/'));
      }
    } catch {
      /* ignore */
    }
  }, [user, loading, accountRole]);

  if (loading) {
    return <BootLoader label="Loading\u2026" />;
  }

  if (!user) {
    return <LoginPage />;
  }

  if (accountRole === 'agent' || accountRole === 'admin') {
    return <BootLoader label="Opening agent workspace\u2026" />;
  }

  return <PortalShell />;
}

'''

if "export function Root()" in s:
    s = s.replace("export function Root()", fn + "\nexport function Root()", 1)
elif "function Root()" in s:
    s = s.replace("function Root()", fn + "\nexport function Root()", 1)
else:
    print("FAIL no Root")
    raise SystemExit(1)

p.write_text(s)
print("PortalOrLogin restored", "function PortalOrLogin" in s)
print("braces", s.count("{") - s.count("}"))
