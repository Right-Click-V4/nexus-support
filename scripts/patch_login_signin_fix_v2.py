#!/usr/bin/env python3
"""LOGIN_SIGNIN_FIX_V2 — Sign in must use authBusy (not session loading) + try/catch."""
from pathlib import Path
import re

p = Path("src/components/LoginPage.tsx")
if not p.exists() or p.stat().st_size < 3000:
    print("skip")
    raise SystemExit(0)

s = p.read_text()
if "LOGIN_SIGNIN_FIX_V2" in s:
    print("already")
    raise SystemExit(0)
s = "/* LOGIN_SIGNIN_FIX_V2 */\n" + s

if "authBusy" not in s[s.find("useAuth()") : s.find("useAuth()") + 200]:
    s = s.replace(
        "const { signIn, signUp, loading, error, clearError, resetPassword } = useAuth();",
        "const { signIn, signUp, loading, authBusy, error, clearError, resetPassword } = useAuth();",
        1,
    )
    if "authBusy" not in s[: s.find("useAuth()") + 250]:
        s = re.sub(
            r"const \{([^}]*signIn[^}]*)\} = useAuth\(\);",
            lambda m: (
                "const {" + m.group(1) + ", authBusy} = useAuth();"
                if "authBusy" not in m.group(1)
                else m.group(0)
            ),
            s,
            count=1,
        )
    print("authBusy destructure")

m = re.search(r"const onSubmit = async \(e: FormEvent\) => \{[\s\S]*?\n  \};", s)
if m:
    new_submit = """const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setLocalError(null);
    clearError?.();
    const loginRole = role === 'agent' ? 'agent' : 'customer';
    try {
      if (mode === 'signup') {
        if (password !== confirm) {
          setLocalError('Passwords do not match');
          return;
        }
        markJustLoggedIn(loginRole);
        await signUp(email, password, name, role);
        return;
      }
      markJustLoggedIn(loginRole);
      try {
        sessionStorage.setItem('nexus_post_login_role', loginRole);
      } catch { /* ignore */ }
      await signIn(email, password, loginRole);
      try {
        window.location.hash = loginRole === 'customer' ? '#/portal' : '#/';
      } catch { /* ignore */ }
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : 'Sign in failed');
    }
  };"""
    s = s[: m.start()] + new_submit + s[m.end() :]
    print("onSubmit try/catch")
else:
    print("onSubmit pattern miss")

s = s.replace(
    'disabled={loading}\n                className="login-submit-btn',
    'disabled={!!authBusy}\n                className="login-submit-btn',
)
s = s.replace(
    "{loading ? 'Signing in…' : 'Sign in'}",
    "{authBusy ? 'Signing in…' : 'Sign in'}",
)
s = s.replace(
    "{loading ? 'Creating…' : 'Create account'}",
    "{authBusy ? 'Creating…' : 'Create account'}",
)
s = s.replace(
    "{loading ? 'Sending…' : 'Send reset link'}",
    "{authBusy ? 'Sending…' : 'Send reset link'}",
)
print("button busy state")

css = Path("src/login-glass.css")
if css.exists():
    c = css.read_text()
    if "LOGIN_SIGNIN_FIX_V2" not in c:
        c += """
/* LOGIN_SIGNIN_FIX_V2 */
.login-glass-card, .login-glass-card *, .login-submit-btn, .login-tab, .login-glass-input {
  pointer-events: auto !important;
}
.login-pilot-stage, .login-cosmos, .login-starfield, .login-flybys {
  pointer-events: none !important;
}
.login-submit-btn { cursor: pointer; z-index: 30; position: relative; }
"""
        css.write_text(c)
        print("css clickable")

p.write_text(s)
print("braces", s.count("{") - s.count("}"))
print("LOGIN_SIGNIN_FIX_V2 done")
