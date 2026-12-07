#!/usr/bin/env python3
"""CUSTOMER_PORTAL_ROUTE_V2 + ROLE_ROUTE_GUARD
- markJustLoggedIn(role) persists nexus_post_login_role
- Customer tab login always sets hash #/portal
- AgentOrLogin never mounts AgentShell for customers
- Portal mode never keeps agent/admin on customer portal
- Auth signIn stores post-login role in sessionStorage
- NEVER inject hooks that reference user/accountRole before useAuth() runs
"""
from pathlib import Path
import re


def patch_post_login_loader() -> None:
    p = Path("src/components/PostLoginLoader.tsx")
    if not p.exists() or p.stat().st_size < 500:
        print("skip PostLoginLoader")
        return
    s = p.read_text()
    if "CUSTOMER_PORTAL_ROUTE_V2" in s and "nexus_post_login_role" in s:
        print("PostLoginLoader already")
        return
    s = "/* CUSTOMER_PORTAL_ROUTE_V2 */\n" + s

    old = """export function markJustLoggedIn() {
  try {
    sessionStorage.setItem(POST_LOGIN_KEY, String(Date.now()));
  } catch {
    /* ignore */
  }
}"""
    new = """export function markJustLoggedIn(role?: 'agent' | 'customer' | string) {
  try {
    sessionStorage.setItem(POST_LOGIN_KEY, String(Date.now()));
    // CUSTOMER_PORTAL_ROUTE_V2 — persist which tab signed in
    if (role === 'customer' || role === 'agent') {
      sessionStorage.setItem('nexus_post_login_role', role);
    }
  } catch {
    /* ignore */
  }
}"""
    if old in s:
        s = s.replace(old, new, 1)
        print("markJustLoggedIn stores role")
    elif "nexus_post_login_role" not in s:
        s = re.sub(
            r"export function markJustLoggedIn\([^)]*\) \{[\s\S]*?\n\}",
            new,
            s,
            count=1,
        )
        print("markJustLoggedIn regex")

    if "clearJustLoggedIn" in s and "nexus_post_login_role" not in s[s.find("clearJustLoggedIn") : s.find("clearJustLoggedIn") + 350]:
        s = s.replace(
            """export function clearJustLoggedIn() {
  try {
    sessionStorage.removeItem(POST_LOGIN_KEY);
  } catch {
    /* ignore */
  }
}""",
            """export function clearJustLoggedIn() {
  try {
    sessionStorage.removeItem(POST_LOGIN_KEY);
    sessionStorage.removeItem('nexus_post_login_role');
  } catch {
    /* ignore */
  }
}""",
            1,
        )
        print("clear role on clearJustLoggedIn")

    p.write_text(s)
    print("PostLoginLoader braces", s.count("{") - s.count("}"))


def patch_login_page() -> None:
    p = Path("src/components/LoginPage.tsx")
    if not p.exists() or p.stat().st_size < 2000:
        print("skip LoginPage")
        return
    s = p.read_text()
    if "CUSTOMER_PORTAL_ROUTE_V2" in s:
        print("LoginPage already")
        return
    s = "/* CUSTOMER_PORTAL_ROUTE_V2 */\n" + s

    if "ROUTE_BY_ROLE_V2" not in s:
        old_block = """    markJustLoggedIn(role === 'agent' ? 'agent' : 'customer');
    try {
      await signIn(email, password, role);
    // ROUTE_BY_ROLE_V1
    try { window.location.hash = role === 'customer' ? '#/portal' : '#/'; } catch {}
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : 'Sign in failed');
    }"""
        new_block = """    // ROUTE_BY_ROLE_V2 — tab decides destination before shell mounts
    const loginRole = role === 'agent' ? 'agent' : 'customer';
    markJustLoggedIn(loginRole);
    try {
      sessionStorage.setItem('nexus_post_login_role', loginRole);
    } catch { /* ignore */ }
    try {
      await signIn(email, password, loginRole);
      try {
        window.location.hash = loginRole === 'customer' ? '#/portal' : '#/';
      } catch { /* ignore */ }
      if (loginRole === 'customer') {
        try {
          window.location.hash = '#/portal';
        } catch { /* ignore */ }
      }
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : 'Sign in failed');
    }"""
        if old_block in s:
            s = s.replace(old_block, new_block, 1)
            print("login submit V2")
        elif "await signIn(email, password, role)" in s:
            s = s.replace(
                "markJustLoggedIn(role === 'agent' ? 'agent' : 'customer');\n    try {\n      await signIn(email, password, role);",
                """const loginRole = role === 'agent' ? 'agent' : 'customer';
    markJustLoggedIn(loginRole);
    try { sessionStorage.setItem('nexus_post_login_role', loginRole); } catch {}
    try {
      await signIn(email, password, loginRole);""",
                1,
            )
            s = s.replace(
                "window.location.hash = role === 'customer' ? '#/portal' : '#/';",
                "window.location.hash = loginRole === 'customer' ? '#/portal' : '#/';",
            )
            print("login soft V2")
        else:
            print("login submit pattern miss")

    p.write_text(s)
    print("LoginPage braces", s.count("{") - s.count("}"))


def patch_auth_context() -> None:
    p = Path("src/context/AuthContext.tsx")
    if not p.exists() or p.stat().st_size < 5000:
        print("skip Auth")
        return
    s = p.read_text()
    if "CUSTOMER_PORTAL_ROUTE_V2" not in s:
        s = s.replace(
            "const signIn = async (",
            "// CUSTOMER_PORTAL_ROUTE_V2\n  const signIn = async (",
            1,
        )

    idx = s.find("const signIn")
    if idx > 0 and "sessionStorage.setItem('nexus_post_login_role'" not in s[idx : idx + 2800]:
        pos = s.find("setAccountRole(role);", idx)
        if pos > 0:
            inject = """try {
        const r = expectedRole || (role === 'admin' ? 'agent' : role);
        if (r === 'customer' || r === 'agent') {
          sessionStorage.setItem('nexus_post_login_role', r);
        }
      } catch { /* ignore */ }
      """
            s = s[:pos] + inject + s[pos:]
            print("Auth stores post login role")
    p.write_text(s)
    print("Auth braces", s.count("{") - s.count("}"))


def ensure_boot_imports(s: str) -> str:
    if ("BootLoader" in s or "PostLoginShell" in s) and "{ PostLoginShell, BootLoader }" not in s:
        if "import PostLoginLoader from './components/PostLoginLoader';" in s:
            s = s.replace(
                "import PostLoginLoader from './components/PostLoginLoader';",
                "import PostLoginLoader, { PostLoginShell, BootLoader } from './components/PostLoginLoader';",
                1,
            )
            print("named BootLoader import")
        elif "import PostLoginLoader," in s:
            print("BootLoader import already partial")
    return s


def patch_agent_shell_force_portal(s: str) -> str:
    """Inject customer redirect AFTER useAuth declares user/accountRole (no TDZ)."""
    if "CUSTOMER_FORCE_PORTAL_V2" in s and "Cannot access" not in s:
        # Still rewrite if the known-bad pattern exists: effect before useAuth
        bad = re.search(
            r"function AgentShell\(\) \{\s*// CUSTOMER_FORCE_PORTAL_V2[\s\S]*?useEffect\([\s\S]*?\}, \[user, accountRole\]\);",
            s,
        )
        if not bad:
            # Also detect minification-source pattern: effect right after function open before const {
            bad2 = re.search(
                r"function AgentShell\(\) \{\s*\n\s*// CUSTOMER_FORCE_PORTAL",
                s,
            )
            if not bad2:
                print("AgentShell force portal already safe")
                return s

    # Remove any prior inject at the top of AgentShell (the TDZ bug)
    s = re.sub(
        r"(function AgentShell\(\) \{)\s*// CUSTOMER_FORCE_PORTAL_V2[\s\S]*?\}, \[user, accountRole\]\);\s*",
        r"\1\n",
        s,
        count=1,
    )

    inject = """
  // CUSTOMER_FORCE_PORTAL_V2 — never keep customers on the agent desk (after useAuth)
  useEffect(() => {
    if (!user) return;
    if (accountRole === 'customer') {
      try {
        window.location.hash = '#/portal';
      } catch {}
    }
  }, [user, accountRole]);
"""

    # Prefer: after a useAuth line that already includes accountRole
    patterns = [
        (
            r"(const \{[^}]*\buser\b[^}]*\baccountRole\b[^}]*\} = useAuth\(\);)",
            r"\1" + inject,
        ),
        (
            r"(const \{[^}]*\baccountRole\b[^}]*\buser\b[^}]*\} = useAuth\(\);)",
            r"\1" + inject,
        ),
        (
            r"(const \{ user, signOut \} = useAuth\(\);)",
            r"const { user, signOut, accountRole } = useAuth();" + inject,
        ),
        (
            r"(const \{ user, loading: authLoading, signOut \} = useAuth\(\);)",
            r"const { user, loading: authLoading, signOut, accountRole } = useAuth();" + inject,
        ),
        (
            r"(const \{ user, loading: authLoading, signOut, accountRole \} = useAuth\(\);)",
            r"\1" + inject,
        ),
    ]

    for pat, repl in patterns:
        if re.search(pat, s):
            s = re.sub(pat, repl, s, count=1)
            print("AgentShell force portal after useAuth")
            return s

    print("WARN: could not place AgentShell force portal safely")
    return s


def patch_system_app() -> None:
    p = Path("src/SystemAppCore.tsx")
    if not p.exists() or p.stat().st_size < 3000:
        print("skip SAC")
        return
    s = p.read_text()
    s = ensure_boot_imports(s)

    new_aol = """function AgentOrLogin() {
  // CUSTOMER_PORTAL_ROUTE_V2 + AGENT_HOOKS_SAFE_V1 + ROLE_ROUTE_GUARD
  const { user, loading: authLoading, accountRole } = useAuth();
  const [forceReady, setForceReady] = useState(false);
  useEffect(() => {
    const t = window.setTimeout(() => setForceReady(true), 2500);
    return () => window.clearTimeout(t);
  }, []);

  // Customer must never stay on agent desk — DB role wins over tab hint
  useEffect(() => {
    if (!user) return;
    if (accountRole !== 'customer') return;
    try {
      const h = (window.location.hash || '').replace(/^#\\/?/, '').toLowerCase();
      if (h !== 'portal' && !h.startsWith('portal/')) {
        window.location.hash = '#/portal';
      }
    } catch {
      /* ignore */
    }
  }, [user, accountRole]);

  if (!(forceReady || !authLoading)) {
    return <BootLoader label="Loading..." />;
  }
  if (!user) {
    return <LoginPage />;
  }

  if (accountRole === 'customer') {
    return <BootLoader label="Opening customer portal..." />;
  }

  return (
    <PostLoginShell ready={!!user} label="Opening agent workspace..." variant="agent">
      <AgentShell />
    </PostLoginShell>
  );
}
"""

    m = re.search(
        r"function AgentOrLogin\(\) \{[\s\S]*?\n\}(?=\n\nexport function Root|\nexport function Root|\nfunction PortalOrLogin|\nfunction PortalRoleGuard)",
        s,
    )
    if not m:
        m = re.search(r"function AgentOrLogin\(\) \{[\s\S]*?\n\}", s)
    if m:
        s = s[: m.start()] + new_aol + s[m.end() :]
        print("AgentOrLogin replaced V2")
    else:
        print("AgentOrLogin pattern miss")

    s = patch_agent_shell_force_portal(s)

    # Ensure portal path redirects staff away
    if "ROLE_ROUTE_GUARD_PORTAL" not in s:
        portal_guard = """
function PortalRoleGuard({ children }: { children: ReactNode }) {
  // ROLE_ROUTE_GUARD_PORTAL — agents/admins must not stay on customer portal
  const { user, loading, accountRole } = useAuth();
  useEffect(() => {
    if (loading || !user) return;
    if (accountRole === 'customer') return;
    try {
      const path = (window.location.pathname || '').toLowerCase();
      if (path.includes('portal')) {
        const origin = window.location.origin;
        const base = path.replace(/\\/portal.*$/i, '').replace(/\\/?$/, '') || '';
        window.location.replace(origin + (base || '/'));
      } else {
        window.location.hash = '#/';
      }
    } catch { /* ignore */ }
  }, [user, loading, accountRole]);
  if (loading) {
    return <BootLoader label="Loading..." />;
  }
  if (user && accountRole !== 'customer') {
    return <BootLoader label="Opening agent workspace..." />;
  }
  return <>{children}</>;
}
"""
        if "function PortalRoleGuard" not in s:
            if "export function Root()" in s:
                s = s.replace("export function Root()", portal_guard + "\nexport function Root()", 1)
                print("PortalRoleGuard inserted")
            elif "function Root()" in s:
                s = s.replace("function Root()", portal_guard + "\nfunction Root()", 1)
                print("PortalRoleGuard inserted (fn)")

        if "<PortalShell />" in s and "PortalRoleGuard" in s:
            s = s.replace("<PortalShell />", "<PortalRoleGuard><PortalShell /></PortalRoleGuard>")
            while "<PortalRoleGuard><PortalRoleGuard>" in s:
                s = s.replace("<PortalRoleGuard><PortalRoleGuard>", "<PortalRoleGuard>")
                s = s.replace("</PortalRoleGuard></PortalRoleGuard>", "</PortalRoleGuard>")
            print("PortalShell wrapped")

    s = ensure_boot_imports(s)
    p.write_text(s)
    print("SAC braces", s.count("{") - s.count("}"))


def main() -> None:
    patch_post_login_loader()
    patch_login_page()
    patch_auth_context()
    patch_system_app()
    print("patch_customer_portal_route_v2 done")


if __name__ == "__main__":
    main()
