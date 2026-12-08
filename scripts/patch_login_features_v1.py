#!/usr/bin/env python3
"""LOGIN_FEATURES_V1 — ensure sign-in/up/forgot work + role routing + responsive card."""
from pathlib import Path
import re

p = Path("src/components/LoginPage.tsx")
if not p.exists() or p.stat().st_size < 3000:
    print("skip LoginPage")
    raise SystemExit(0)

s = p.read_text()
if "LOGIN_FEATURES_V1" not in s:
    s = "/* LOGIN_FEATURES_V1 */\n" + s

if "await signIn(email, password);" in s and "await signIn(email, password, role)" not in s:
    s = s.replace(
        "await signIn(email, password);",
        """await signIn(email, password, role);
      try {
        sessionStorage.setItem('nexus_post_login_role', role === 'agent' ? 'agent' : 'customer');
        window.location.hash = role === 'customer' ? '#/portal' : '#/';
      } catch { /* ignore */ }""",
        1,
    )
    print("signIn role")

if "await signIn(email, password, role);" in s and "nexus_post_login_role" not in s:
    s = s.replace(
        "await signIn(email, password, role);",
        """await signIn(email, password, role);
      try {
        sessionStorage.setItem('nexus_post_login_role', role === 'agent' ? 'agent' : 'customer');
        window.location.hash = role === 'customer' ? '#/portal' : '#/';
      } catch { /* ignore */ }""",
        1,
    )
    print("route after signIn")

if "await signUp(email, password, name);" in s:
    s = s.replace(
        "await signUp(email, password, name);",
        "await signUp(email, password, name, role);",
        1,
    )
    print("signUp role")

if "markJustLoggedIn()" in s:
    s = s.replace(
        "markJustLoggedIn()",
        "markJustLoggedIn(role === 'agent' ? 'agent' : 'customer')",
    )
    print("markJustLoggedIn role")

if "resetPassword" not in s:
    print("WARN no resetPassword")
else:
    print("resetPassword present")

css = Path("src/login-glass.css")
if css.exists():
    c = css.read_text()
    if "LOGIN_FEATURES_V1" not in c:
        c += """
/* LOGIN_FEATURES_V1 — keep form interactive above cosmos */
.login-glass-card,
.login-screen-fit form,
.login-submit-btn,
.login-tab,
.login-glass-input {
  pointer-events: auto !important;
  position: relative;
  z-index: 20;
}
.login-pilot-stage,
.login-cosmos,
.login-starfield {
  pointer-events: none !important;
}
.login-screen-fit {
  min-height: 100dvh;
}
@media (max-width: 1023px) {
  .login-screen-fit .login-glass-card {
    max-width: min(100%, 400px);
    margin-inline: auto;
  }
}
"""
        css.write_text(c)
        print("glass responsive/clickable")

p.write_text(s)
print("LoginPage braces", s.count("{") - s.count("}"))
print("LOGIN_FEATURES_V1 done")
