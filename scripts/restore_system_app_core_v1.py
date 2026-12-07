#!/usr/bin/env python3
"""Restore SystemAppCore: full Maintenance/404 screens + global gate. MAINT_404_ADMIN_NAV_V1"""
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
out = ROOT / "src" / "SystemAppCore.tsx"

def fetch(sha: str) -> str:
    url = f"https://raw.githubusercontent.com/Right-Click-V4/nexus-support/{sha}/src/SystemAppCore.tsx"
    return urllib.request.urlopen(url, timeout=45).read().decode("utf-8", errors="replace")

t = None
for sha in ("fee9a93dc6ae7a9a42f1ab55295b8f9db551c43f", "fee9a93", "9fe4d51"):
    try:
        cand = fetch(sha)
        if len(cand) > 5000 and "export function Root" in cand:
            t = cand
            print("base from", sha, len(t))
            break
    except Exception as e:
        print("fetch fail", sha, e)
if not t or len(t) < 5000:
    raise SystemExit("could not fetch SystemAppCore base")

if "import MaintenanceScreen" not in t:
    t = t.replace(
        "import NotFoundScreen from './components/NotFoundScreen';",
        "import NotFoundScreen from './components/NotFoundScreen';\nimport MaintenanceScreen from './components/MaintenanceScreen';",
    )

old_gate = """  if (maintenanceReady && maintenanceOn && !isAdmin) {
    return <BootLoader label=\"Maintenance\" />;
  }"""
new_gate = """  // MAINT_404_SCREEN_V1 - full art screens, not a text-only loader
  if (_site404Ready && _site404On && !isAdmin) {
    return (
      <NotFoundScreen
        onAdminSignIn={() => {
          try { sessionStorage.setItem('nexus-admin-login-unlock', '1'); } catch { /* ignore */ }
          window.location.hash = '';
          window.location.reload();
        }}
      />
    );
  }
  if (maintenanceReady && maintenanceOn && !isAdmin) {
    return (
      <MaintenanceScreen
        onAdminSignIn={() => {
          try { sessionStorage.setItem('nexus-admin-login-unlock', '1'); } catch { /* ignore */ }
          window.location.hash = '';
          window.location.reload();
        }}
      />
    );
  }"""
if old_gate in t:
    t = t.replace(old_gate, new_gate)
elif 'BootLoader label="Maintenance"' in t:
    t = t.replace(
        'return <BootLoader label="Maintenance" />;',
        "return (<MaintenanceScreen onAdminSignIn={() => { try { sessionStorage.setItem('nexus-admin-login-unlock', '1'); } catch {} window.location.hash=''; window.location.reload(); }} />);",
    )

t = t.replace(
    "const { enabled: _site404On, ready: _site404Ready } = useSite404();",
    "const { enabled: _site404On, ready: _site404Ready } = useSite404(); // used in MAINT_404_SCREEN_V1",
)

for key, page in [("announcements", "AnnouncementsPage"), ("releases", "ReleasesPage")]:
    old = f"case '{key}': body = <{page} />; break;"
    new = f"case '{key}': body = isAdmin ? <{page} /> : <Dashboard />; break;"
    if old in t:
        t = t.replace(old, new)

start = t.find("export function Root()")
end = t.find("export default Root")
if start < 0 or end < 0:
    raise SystemExit("Root markers missing")

new_root = """export function Root() {
  const [mode, setMode] = useState(() => getModeFromHash());
  const { enabled: maintenanceOn, ready: maintenanceReady } = useMaintenance();
  const { enabled: site404On, ready: site404Ready } = useSite404();
  const { isAdmin, adminReady } = useIsAdmin();
  const { user, loading: authLoading } = useAuth();
  const [adminUnlock, setAdminUnlock] = useState(() => {
    try { return sessionStorage.getItem('nexus-admin-login-unlock') === '1'; } catch { return false; }
  });

  useEffect(() => {
    const onHash = () => setMode(getModeFromHash());
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  }, []);

  useEffect(() => {
    if (user && isAdmin) {
      try { sessionStorage.removeItem('nexus-admin-login-unlock'); } catch { /* ignore */ }
      setAdminUnlock(false);
    }
  }, [user, isAdmin]);

  const goLogin = () => {
    try {
      localStorage.setItem('nexus-site-404-on', '0');
      localStorage.removeItem('nexus-site-404-on');
      sessionStorage.setItem('nexus-admin-login-unlock', '1');
    } catch { /* ignore */ }
    setAdminUnlock(true);
    window.location.hash = '';
    window.location.reload();
  };

  const allowAdminLogin = adminUnlock || !!(user && isAdmin);

  // GLOBAL_MAINT_404_GATE_V1 - block portal + public entry; admins can unlock login
  if (site404Ready && site404On && !(user && isAdmin) && !allowAdminLogin) {
    return <NotFoundScreen onGoHome={goLogin} onAdminSignIn={goLogin} />;
  }
  if (maintenanceReady && maintenanceOn && !(user && isAdmin) && !allowAdminLogin) {
    return (
      <MaintenanceScreen
        onAdminSignIn={() => {
          try { sessionStorage.setItem('nexus-admin-login-unlock', '1'); } catch { /* ignore */ }
          setAdminUnlock(true);
        }}
      />
    );
  }

  return (
    <TicketProvider>
      <PlatformProvider>
        {mode === 'portal' ? (
          (maintenanceReady && maintenanceOn && !(user && isAdmin)) || (site404Ready && site404On && !(user && isAdmin)) ? (
            site404On ? (
              <NotFoundScreen onGoHome={goLogin} onAdminSignIn={goLogin} />
            ) : (
              <MaintenanceScreen onAdminSignIn={goLogin} />
            )
          ) : (
            <PortalShell />
          )
        ) : mode === 'notfound' ? (
          <NotFoundScreen onGoHome={goLogin} onAdminSignIn={goLogin} />
        ) : (
          <AgentOrLogin />
        )}
      </PlatformProvider>
    </TicketProvider>
  );
}

"""
t = t[:start] + new_root + t[end:]
out.write_text(t)
print("wrote", out, out.stat().st_size, "braces", t.count("{") - t.count("}"))
