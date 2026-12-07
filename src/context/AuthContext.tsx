/* auth-profile-update-v1 */
/* login-speed-auth-v1 */
/* supabase-paused-hint-v1 */
/* ROLE_RESOLVE_V3_AGENT_TAB */
/* SYNC_CUSTOMER_BRANCH_V2 */
/* signup-approve-branch-v1 */
import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import type { Session, User } from '@supabase/supabase-js';
import { getSupabaseConfigError, isSupabaseConfigured, supabase } from '../lib/supabase';

export type AccountRole = 'agent' | 'customer' | 'admin';

type AuthContextValue = {
  session: Session | null;
  user: User | null;
  loading: boolean;
  authBusy: boolean;
  accountRole: AccountRole;
  configError: string | null;
  signIn: (email: string, password: string, expectedRole?: 'agent' | 'customer') => Promise<void>;
  signUp: (
    email: string,
    password: string,
    name: string,
    role: AccountRole,
    branch?: string,
  ) => Promise<void>;
  signOut: () => Promise<void>;
  updateProfile: (data: Record<string, unknown>) => Promise<void>;
  updateEmail: (email: string) => Promise<void>;
  updatePassword: (password: string) => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

function roleFromMeta(user: User | null): AccountRole {
  const meta = (user?.user_metadata || {}) as Record<string, unknown>;
  const r = String(meta.role || meta.account_role || '').toLowerCase();
  if (r === 'admin' || r === 'agent' || r === 'customer') return r as AccountRole;
  return 'customer';
}

async function resolveAccountRole(user: User, expected?: 'agent' | 'customer'): Promise<AccountRole> {
  const metaRole = roleFromMeta(user);
  const email = (user.email || '').toLowerCase();
  try {
    if (expected === 'agent' || metaRole === 'agent' || metaRole === 'admin') {
      const { data } = await supabase
        .from('agents')
        .select('id, role, status')
        .ilike('email', email)
        .limit(1)
        .maybeSingle();
      if (data) {
        const r = String((data as { role?: string }).role || 'agent').toLowerCase();
        return r === 'admin' ? 'admin' : 'agent';
      }
      /* agents table may not exist */
      try {
        const { data: byId } = await supabase
          .from('agents')
          .select('id, role')
          .eq('id', user.id)
          .maybeSingle();
        if (byId) {
          const r = String((byId as { role?: string }).role || 'agent').toLowerCase();
          return r === 'admin' ? 'admin' : 'agent';
        }
      } catch {
        /* ignore */
      }
    }
  } catch {
    /* agents optional */
  }
  // Tab-aware: do not let a stale profiles.role=customer block agent/admin login
  if (expected === 'agent') return metaRole === 'admin' ? 'admin' : 'agent';
  if (expected === 'customer') return 'customer';
  return metaRole;
}

async function assertApproved(user: User, role: AccountRole): Promise<void> {
  const email = (user.email || '').toLowerCase();
  try {
    const { data } = await supabase
      .from('profiles')
      .select('status, approved, role')
      .eq('id', user.id)
      .maybeSingle();
    if (data) {
      if (data.status === 'pending' || data.approved === false) {
        throw new Error('Your account is pending admin approval. Please wait for approval before signing in.');
      }
    }
  } catch (e) {
    if (e instanceof Error && e.message.includes('pending')) throw e;
  }
  try {
    if (role === 'agent' || role === 'admin') {
      const { data: agent } = await supabase
        .from('agents')
        .select('status, approved')
        .ilike('email', email)
        .limit(1)
        .maybeSingle();
      if (agent) {
        const st = String((agent as { status?: string }).status || '').toLowerCase();
        const ap = (agent as { approved?: boolean }).approved;
        if (st === 'pending' || ap === false) {
          throw new Error('Your agent account is pending admin approval.');
        }
      } else {
        try {
          const { data: byId } = await supabase
            .from('agents')
            .select('status, approved')
            .eq('id', user.id)
            .maybeSingle();
          if (byId) {
            const st = String((byId as { status?: string }).status || '').toLowerCase();
            const ap = (byId as { approved?: boolean }).approved;
            if (st === 'pending' || ap === false) {
              throw new Error('Your agent account is pending admin approval.');
            }
          }
        } catch (e2) {
          if (e2 instanceof Error && e2.message.includes('pending')) throw e2;
        }
      }
    } else {
      const { data: cust } = await supabase
        .from('customers')
        .select('status, approved')
        .ilike('email', email)
        .limit(1)
        .maybeSingle();
      if (cust) {
        const st = String((cust as { status?: string }).status || '').toLowerCase();
        const ap = (cust as { approved?: boolean }).approved;
        if (st === 'pending' || ap === false) {
          throw new Error('Your customer account is pending admin approval.');
        }
      }
    }
  } catch (e) {
    if (e instanceof Error && e.message.includes('pending')) throw e;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [authBusy, setAuthBusy] = useState(false);
  const [accountRole, setAccountRole] = useState<AccountRole>('customer');
  const configError = getSupabaseConfigError();

  useEffect(() => {
    if (!isSupabaseConfigured || !supabase) {
      setLoading(false);
      return;
    }
    let mounted = true;
    (async () => {
      try {
        const { data } = await supabase.auth.getSession();
        if (!mounted) return;
        setSession(data.session);
        setUser(data.session?.user ?? null);
        if (data.session?.user) {
          const role = await resolveAccountRole(data.session.user);
          if (mounted) setAccountRole(role);
        }
      } catch {
        /* ignore */
      } finally {
        if (mounted) setLoading(false);
      }
    })();
    const { data: sub } = supabase.auth.onAuthStateChange((_event, sess) => {
      setSession(sess);
      setUser(sess?.user ?? null);
      if (sess?.user) {
        void resolveAccountRole(sess.user).then((r) => setAccountRole(r));
      } else {
        setAccountRole('customer');
      }
    });
    return () => {
      mounted = false;
      sub.subscription.unsubscribe();
    };
  }, []);

  const signIn = async (email: string, password: string, expectedRole?: 'agent' | 'customer') => {
    if (!supabase) throw new Error(configError || 'Supabase not configured');
    setAuthBusy(true);
    try {
      const { data, error } = await supabase.auth.signInWithPassword({ email, password });
      if (error) throw error;
      if (!data.user) throw new Error('Sign in failed');
      const role = await resolveAccountRole(data.user, expectedRole);
      await assertApproved(data.user, role);
      setAccountRole(role);
      setSession(data.session);
      setUser(data.user);
    } finally {
      setAuthBusy(false);
    }
  };

  const signUp = async (
    email: string,
    password: string,
    name: string,
    role: AccountRole,
    branch?: string,
  ) => {
    if (!supabase) throw new Error(configError || 'Supabase not configured');
    setAuthBusy(true);
    try {
      const emailNorm = email.trim().toLowerCase();
      const [a, c] = await Promise.all([
        supabase.from('agents').select('id').ilike('email', emailNorm).limit(1).maybeSingle(),
        supabase.from('customers').select('id').ilike('email', emailNorm).limit(1).maybeSingle(),
      ]);
      if (a.data || c.data) throw new Error('An account with this email already exists.');

      const { data, error } = await supabase.auth.signUp({
        email: emailNorm,
        password,
        options: {
          data: {
            name,
            role: role === 'admin' ? 'agent' : role,
            branch: branch || null,
          },
        },
      });
      if (error) throw error;
      const uid = data.user?.id;
      if (uid) {
        try {
          await supabase.from('profiles').upsert({
            id: uid,
            email: emailNorm,
            name,
            role: role === 'admin' ? 'agent' : role,
            status: 'pending',
            approved: false,
          });
        } catch {
          /* profiles optional */
        }
        if (role === 'agent' || role === 'admin') {
          await supabase.from('agents').insert({
            id: uid,
            email: emailNorm,
            name,
            role: role === 'admin' ? 'admin' : 'agent',
            status: 'pending',
            approved: false,
          });
        } else {
          await supabase.from('customers').insert({
            id: uid,
            email: emailNorm,
            name,
            role: 'customer',
            branch: branch || null,
            status: 'pending',
            approved: false,
          });
        }
      }
      // Sign out so they cannot use the session until approved
      try {
        await supabase.auth.signOut();
      } catch {
        /* ignore */
      }
      setSession(null);
      setUser(null);
    } finally {
      setAuthBusy(false);
    }
  };

  const signOut = async () => {
    if (!supabase) return;
    setAuthBusy(true);
    try {
      await supabase.auth.signOut();
      setSession(null);
      setUser(null);
      setAccountRole('customer');
    } finally {
      setAuthBusy(false);
    }
  };

  const updateProfile = async (data: Record<string, unknown>) => {
    if (!supabase || !user) throw new Error('Not signed in');
    const { error } = await supabase.auth.updateUser({ data });
    if (error) throw error;
    // SYNC_CUSTOMER_BRANCH_V2
    try {
      if (data.branch !== undefined || data.name !== undefined || data.avatar_url !== undefined) {
        const row: Record<string, unknown> = { id: user.id, email: user.email };
        if (data.name !== undefined) row.name = data.name;
        if (data.branch !== undefined) row.branch = data.branch;
        if (data.avatar_url !== undefined) row.avatar_url = data.avatar_url;
        const { error: upErr } = await supabase.from('customers').upsert(row);
        if (upErr) {
          await supabase.from('customers').update(row).eq('id', user.id);
        }
      }
    } catch {
      /* soft */
    }
  };

  const updateEmail = async (email: string) => {
    if (!supabase) throw new Error('Not signed in');
    const { error } = await supabase.auth.updateUser({ email });
    if (error) throw error;
  };

  const updatePassword = async (password: string) => {
    if (!supabase) throw new Error('Not signed in');
    const { error } = await supabase.auth.updateUser({ password });
    if (error) throw error;
  };

  const value = useMemo(
    () => ({
      session,
      user,
      loading,
      authBusy,
      accountRole,
      configError,
      signIn,
      signUp,
      signOut,
      updateProfile,
      updateEmail,
      updatePassword,
    }),
    [session, user, loading, authBusy, accountRole, configError],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
