#!/usr/bin/env python3
"""SIGNUP_MODAL_V1: centered loading + success check modal on Create Account."""
from pathlib import Path
import subprocess
import urllib.request

LOGIN_SHA = "98403daa804373de7b00baeb57fdfd95acaa3ce5"


def ensure_login_page() -> Path:
    p = Path("src/components/LoginPage.tsx")
    sz = p.stat().st_size if p.exists() else 0
    text = p.read_text() if sz else ""
    if sz < 8000 or "export default function LoginPage" not in text:
        print(f"Restoring LoginPage (was {sz})")
        ok = False
        try:
            data = subprocess.check_output(
                ["git", "show", f"{LOGIN_SHA}:src/components/LoginPage.tsx"],
                stderr=subprocess.DEVNULL,
            )
            if len(data) > 8000:
                p.write_bytes(data)
                ok = True
        except Exception:
            pass
        if not ok:
            url = (
                f"https://raw.githubusercontent.com/Right-Click-V4/nexus-support/"
                f"{LOGIN_SHA}/src/components/LoginPage.tsx"
            )
            urllib.request.urlretrieve(url, p)
        print("LoginPage after", p.stat().st_size)
    return p


def patch_auth() -> None:
    ac = Path("src/context/AuthContext.tsx")
    if not ac.exists() or ac.stat().st_size < 5000:
        print("skip AuthContext")
        return
    s = ac.read_text()
    s = s.replace(
        ") => Promise<void>;\n  signOut:",
        ") => Promise<string | void>;\n  signOut:",
        1,
    )
    if "SIGNUP_SUCCESS_NO_THROW_V1" not in s:
        if "setError(okMsg);\n      throw new Error(okMsg);" in s:
            s = s.replace(
                "setError(okMsg);\n      throw new Error(okMsg);",
                "// SIGNUP_SUCCESS_NO_THROW_V1\n      setError(null);\n      return okMsg;",
                1,
            )
            print("AuthContext signup returns success")
        else:
            print("AuthContext success pattern miss")
    s = s.replace(
        "Account created. An admin must approve your agent access before you can sign in.",
        "Account created. An admin must approve your Agent access before you can sign in.",
    )
    s = s.replace(
        "Account created. An admin must approve your customer access before you can sign in.",
        "Account created. An admin must approve your Customer access before you can sign in.",
    )
    ac.write_text(s)
    print("AuthContext braces", s.count("{") - s.count("}"))


def patch_login() -> None:
    p = ensure_login_page()
    s = p.read_text()
    if "SIGNUP_MODAL_V1" in s:
        print("LoginPage modal already")
        return

    s = s.replace(
        "const { signIn, signUp, loading, error, clearError, resetPassword } = useAuth();",
        "const { signIn, signUp, loading, authBusy, error, clearError, resetPassword } = useAuth();",
        1,
    )
    s = s.replace(
        "const [localError, setLocalError] = useState<string | null>(null);",
        """const [localError, setLocalError] = useState<string | null>(null);
  // SIGNUP_MODAL_V1
  const [signupPhase, setSignupPhase] = useState<'idle' | 'loading' | 'success'>('idle');
  const [signupSuccessMsg, setSignupSuccessMsg] = useState('');""",
        1,
    )

    old = """    if (mode === 'signup') {
      if (password !== confirm) {
        setLocalError('Passwords do not match');
        return;
      }
      if (!branch.trim()) {
        setLocalError('Please select your branch');
        return;
      }
      try {
        await signUp(email, password, name, role, branch);
      } catch (err) {
        setLocalError(err instanceof Error ? err.message : 'Could not create account');
      }
      return;
    }"""
    new = """    if (mode === 'signup') {
      if (password !== confirm) {
        setLocalError('Passwords do not match');
        return;
      }
      if (role === 'customer' && !branch.trim()) {
        setLocalError('Please select your branch');
        return;
      }
      setSignupPhase('loading');
      setLocalError(null);
      clearError?.();
      try {
        const result = await signUp(email, password, name, role, branch);
        const msg =
          (typeof result === 'string' && result) ||
          (role === 'agent'
            ? 'Account created. An admin must approve your Agent access before you can sign in.'
            : 'Account created. An admin must approve your Customer access before you can sign in.');
        setSignupSuccessMsg(msg);
        setSignupPhase('success');
        setPassword('');
        setConfirm('');
      } catch (err) {
        const msg = err instanceof Error ? err.message : 'Could not create account';
        if (/Account created/i.test(msg)) {
          setSignupSuccessMsg(msg);
          setSignupPhase('success');
          setPassword('');
          setConfirm('');
        } else {
          setSignupPhase('idle');
          setLocalError(msg);
        }
      }
      return;
    }"""
    if old in s:
        s = s.replace(old, new, 1)
        print("submit replaced")
    else:
        print("submit pattern miss")

    s = s.replace(
        "const err = localError || error;",
        "const err = localError || (error && !/Account created/i.test(String(error)) ? error : null);",
        1,
    )
    s = s.replace(
        "{loading ? 'Creating…' : 'Create account'}",
        "{authBusy || signupPhase === 'loading' ? 'Creating…' : 'Create account'}",
        1,
    )

    modal = '''
      {/* SIGNUP_MODAL_V1 */}
      {signupPhase !== 'idle' && (
        <div className="fixed inset-0 z-[200] flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-black/55 backdrop-blur-sm" aria-hidden />
          <div
            role="dialog"
            aria-modal="true"
            className="relative w-full max-w-sm rounded-2xl border border-white/15 bg-gradient-to-b from-violet-950/95 to-zinc-950/95 shadow-2xl shadow-violet-900/40 px-6 py-8 text-center"
          >
            {signupPhase === 'loading' ? (
              <>
                <div className="mx-auto mb-5 flex h-14 w-14 items-center justify-center">
                  <span className="block h-12 w-12 rounded-full border-[3px] border-violet-400/30 border-t-violet-300 animate-spin" />
                </div>
                <h3 className="text-base font-semibold text-white">Creating your account</h3>
                <p className="mt-2 text-sm text-violet-200/80">Please wait a moment…</p>
              </>
            ) : (
              <>
                <div className="mx-auto mb-5 flex h-14 w-14 items-center justify-center rounded-full bg-emerald-500/20 ring-2 ring-emerald-400/50">
                  <svg viewBox="0 0 24 24" className="h-8 w-8 text-emerald-400" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M20 6L9 17l-5-5" className="signup-check-draw" />
                  </svg>
                </div>
                <h3 className="text-base font-semibold text-white">Account created</h3>
                <p className="mt-2 text-sm text-violet-100/90 leading-relaxed">
                  {signupSuccessMsg ||
                    (role === 'agent'
                      ? 'An admin must approve your Agent access before you can sign in.'
                      : 'An admin must approve your Customer access before you can sign in.')}
                </p>
                <button
                  type="button"
                  className="mt-6 w-full rounded-xl bg-gradient-to-r from-violet-500 to-fuchsia-500 px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-violet-500/30 hover:brightness-110 transition"
                  onClick={() => {
                    setSignupPhase('idle');
                    setSignupSuccessMsg('');
                    setMode('signin');
                    clearError?.();
                    setLocalError(null);
                  }}
                >
                  Back to Sign in
                </button>
              </>
            )}
          </div>
          <style>{`
            @keyframes signup-check-pop {
              0% { stroke-dashoffset: 24; opacity: 0; }
              100% { stroke-dashoffset: 0; opacity: 1; }
            }
            .signup-check-draw {
              stroke-dasharray: 24;
              stroke-dashoffset: 24;
              animation: signup-check-pop 0.55s ease-out forwards;
            }
          `}</style>
        </div>
      )}
'''
    needle = 'return (\n    <div className="login-screen-fit relative min-h-screen w-full overflow-hidden text-violet-50">\n      <CosmicFallBackground />'
    if needle in s:
        s = s.replace(needle, needle + "\n" + modal, 1)
        print("modal inserted")
    else:
        print("modal needle miss")

    p.write_text(s)
    print("LoginPage braces", s.count("{") - s.count("}"))
    print("SIGNUP_MODAL", "SIGNUP_MODAL_V1" in s)


def main() -> None:
    patch_auth()
    patch_login()
    print("patch_signup_modal_v1 done")


if __name__ == "__main__":
    main()
