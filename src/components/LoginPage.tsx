import { FormEvent, useEffect, useMemo, useState } from 'react';
import { Eye, EyeOff, Loader2, ArrowLeft } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { CosmicFallBackground, NexusLogoMark, NexusWordmark } from './LoginScene';
import { markJustLoggedIn } from './PostLoginLoader';

type Audience = 'customer' | 'agent';

interface Props {
  audience?: Audience;
  onOpenPortal?: () => void;
  onOpenAgent?: () => void;
}

export default function LoginPage({ audience = 'customer', onOpenPortal, onOpenAgent }: Props) {
  const { signIn, signUp, resetPassword, loading, authBusy, configError } = useAuth();
  const [mode, setMode] = useState<'signin' | 'signup' | 'forgot'>('signin');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [roleTab, setRoleTab] = useState<Audience>(audience);

  useEffect(() => {
    setRoleTab(audience);
  }, [audience]);

  const title = useMemo(() => {
    if (mode === 'forgot') return 'Reset password';
    if (mode === 'signup') return roleTab === 'agent' ? 'Create agent account' : 'Create customer account';
    return roleTab === 'agent' ? 'Sign in to Agent Workspace' : 'Sign in to Customer Portal';
  }, [mode, roleTab]);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);
    setBusy(true);
    try {
      if (mode === 'forgot') {
        await resetPassword(email.trim());
        setInfo('If that email exists, a reset link was sent.');
        return;
      }
      if (mode === 'signup') {
        await signUp(email.trim(), password, { name: name.trim(), role: roleTab });
        markJustLoggedIn();
        setInfo('Account created. You can sign in after approval if required.');
        setMode('signin');
        return;
      }
      markJustLoggedIn();
      await signIn(email.trim(), password);
    } catch (err: any) {
      setError(err?.message || 'Something went wrong');
    } finally {
      setBusy(false);
    }
  };

  const switchAudience = (next: Audience) => {
    setRoleTab(next);
    setError(null);
    setInfo(null);
    if (next === 'agent' && onOpenAgent) {
      // stay on login; agent shell route is separate
    }
    if (next === 'customer' && onOpenPortal) {
      // stay on login
    }
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#0b0618] text-white">
      <CosmicFallBackground />
      <div className="relative z-10 min-h-screen grid lg:grid-cols-2 gap-6 lg:gap-10 items-center px-4 sm:px-8 py-10">
        <div className="hidden lg:flex flex-col justify-center max-w-xl pl-4">
          <div className="flex items-center gap-3 mb-8">
            <div className="w-11 h-11 rounded-2xl bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center shadow-lg shadow-fuchsia-500/30">
              <NexusLogoMark size={26} />
            </div>
            <div>
              <div className="text-lg font-semibold tracking-tight">Nexus Ops</div>
              <div className="text-[10px] uppercase tracking-[0.2em] text-violet-200/70">Support operations platform</div>
            </div>
          </div>
          <p className="text-[11px] uppercase tracking-[0.22em] text-violet-300/70 mb-3">Built for agent teams</p>
          <h1 className="text-4xl xl:text-5xl font-semibold leading-[1.1] mb-4">
            Get help, fast.
            <span className="block text-violet-200/90">Submit requests, chat live, and track every ticket.</span>
          </h1>
          <p className="text-sm text-violet-100/60 max-w-md mb-6">
            Open a request, talk to an agent in real time, or check the status of an existing ticket — all from one place.
          </p>
          <div className="flex flex-wrap gap-2 mb-8">
            {['Submit ticket', 'Live chat', 'Track status'].map((t) => (
              <span key={t} className="px-3 py-1.5 rounded-full text-xs bg-white/5 border border-white/10 text-violet-100/80">
                {t}
              </span>
            ))}
          </div>
          <div className="space-y-4 text-sm text-violet-100/55">
            <div>
              <div className="text-violet-100/90 font-medium">01  Submit & track</div>
              <div className="text-xs">Open a request and follow status anytime.</div>
            </div>
            <div>
              <div className="text-violet-100/90 font-medium">02  Live chat</div>
              <div className="text-xs">Reach an agent when you need a quick answer.</div>
            </div>
            <div>
              <div className="text-violet-100/90 font-medium">03  Community</div>
              <div className="text-xs">Ask other customers before opening a ticket.</div>
            </div>
          </div>
          <p className="mt-10 text-[11px] text-violet-300/40">NexusOps Agent Workspace · © 2026 Lizer & Kirzhian</p>
        </div>

        <div className="flex justify-center lg:justify-end">
          <div className="w-full max-w-[400px] rounded-3xl border border-white/10 bg-[#1a1035]/75 backdrop-blur-xl shadow-2xl shadow-black/40 p-6 sm:p-7">
            <div className="flex flex-col items-center mb-5">
              <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center mb-3 shadow-lg shadow-fuchsia-500/25">
                <NexusLogoMark size={28} />
              </div>
              <NexusWordmark className="text-xl font-semibold tracking-tight" />
              <p className="text-xs text-violet-200/55 mt-1">{title}</p>
            </div>

            {mode !== 'forgot' && (
              <div className="grid grid-cols-2 gap-1 p-1 rounded-xl bg-black/25 border border-white/10 mb-5">
                <button
                  type="button"
                  onClick={() => switchAudience('customer')}
                  className={`py-2 rounded-lg text-sm font-medium transition ${
                    roleTab === 'customer' ? 'bg-gradient-to-r from-violet-500 to-fuchsia-500 text-white' : 'text-violet-200/70 hover:text-white'
                  }`}
                >
                  Customer
                </button>
                <button
                  type="button"
                  onClick={() => switchAudience('agent')}
                  className={`py-2 rounded-lg text-sm font-medium transition ${
                    roleTab === 'agent' ? 'bg-gradient-to-r from-violet-500 to-fuchsia-500 text-white' : 'text-violet-200/70 hover:text-white'
                  }`}
                >
                  Agent
                </button>
              </div>
            )}

            {configError && (
              <div className="mb-4 text-xs text-amber-200 bg-amber-500/10 border border-amber-400/20 rounded-xl px-3 py-2">{configError}</div>
            )}
            {error && (
              <div className="mb-4 text-xs text-rose-200 bg-rose-500/10 border border-rose-400/20 rounded-xl px-3 py-2">{error}</div>
            )}
            {info && (
              <div className="mb-4 text-xs text-emerald-200 bg-emerald-500/10 border border-emerald-400/20 rounded-xl px-3 py-2">{info}</div>
            )}

            <form onSubmit={onSubmit} className="space-y-3.5">
              {mode === 'signup' && (
                <label className="block">
                  <span className="text-xs text-violet-100/70 mb-1.5 block">Name</span>
                  <input
                    className="w-full rounded-xl bg-black/35 border border-white/10 px-3 py-2.5 text-sm outline-none focus:border-fuchsia-400/50"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Your name"
                    autoComplete="name"
                  />
                </label>
              )}
              <label className="block">
                <span className="text-xs text-violet-100/70 mb-1.5 block">Email</span>
                <input
                  type="email"
                  required
                  className="w-full rounded-xl bg-black/35 border border-white/10 px-3 py-2.5 text-sm outline-none focus:border-fuchsia-400/50"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@company.com"
                  autoComplete="email"
                />
              </label>
              {mode !== 'forgot' && (
                <label className="block">
                  <span className="text-xs text-violet-100/70 mb-1.5 block">Password</span>
                  <div className="relative">
                    <input
                      type={showPw ? 'text' : 'password'}
                      required
                      minLength={6}
                      className="w-full rounded-xl bg-black/35 border border-white/10 px-3 py-2.5 pr-16 text-sm outline-none focus:border-fuchsia-400/50"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="Enter your password"
                      autoComplete={mode === 'signup' ? 'new-password' : 'current-password'}
                    />
                    <button
                      type="button"
                      className="absolute right-2 top-1/2 -translate-y-1/2 text-xs text-violet-200/60 hover:text-white px-2 py-1"
                      onClick={() => setShowPw((v) => !v)}
                    >
                      {showPw ? 'Hide' : 'Show'}
                    </button>
                  </div>
                </label>
              )}

              <button
                type="submit"
                disabled={busy || loading || authBusy}
                className="w-full rounded-xl py-2.5 text-sm font-semibold bg-gradient-to-r from-violet-500 to-fuchsia-500 hover:from-violet-400 hover:to-fuchsia-400 disabled:opacity-60 transition shadow-lg shadow-fuchsia-500/20"
              >
                {busy || authBusy ? (
                  <span className="inline-flex items-center gap-2 justify-center">
                    <Loader2 className="w-4 h-4 animate-spin" /> Working…
                  </span>
                ) : mode === 'forgot' ? (
                  'Send reset link'
                ) : mode === 'signup' ? (
                  'Create account'
                ) : (
                  'Sign in'
                )}
              </button>
            </form>

            <div className="mt-4 text-center text-xs text-violet-200/55 space-y-1.5">
              {mode === 'signin' && (
                <>
                  <p>
                    New here?{' '}
                    <button type="button" className="text-fuchsia-300 hover:text-white" onClick={() => setMode('signup')}>
                      Create a {roleTab === 'agent' ? 'agent' : 'customer'} account
                    </button>
                  </p>
                  <button type="button" className="text-violet-300/70 hover:text-white" onClick={() => setMode('forgot')}>
                    Forgot password?
                  </button>
                </>
              )}
              {mode !== 'signin' && (
                <button
                  type="button"
                  className="inline-flex items-center gap-1 text-violet-300/80 hover:text-white"
                  onClick={() => setMode('signin')}
                >
                  <ArrowLeft className="w-3.5 h-3.5" /> Back to sign in
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
