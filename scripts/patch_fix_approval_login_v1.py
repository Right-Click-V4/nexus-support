#!/usr/bin/env python3
"""FIX_APPROVAL_LOGIN_V1: agents/customers table is source of truth; approve syncs profiles;
signup always upserts pending rows so Users tab lists them; login uses expectedRole."""
from pathlib import Path
import re

NEW_ASSERT = r'''async function assertApproved(user: User, role: AccountRole): Promise<void> {
  if (!supabase) return;
  const email = (user.email || '').trim().toLowerCase();
  // FIX_APPROVAL_LOGIN_V1 - role table is source of truth; profiles only fallback
  const kind: 'customer' | 'agent' = role === 'customer' ? 'customer' : 'agent';

  const syncProfile = async (status: 'approved' | 'pending' | 'rejected') => {
    try {
      await supabase
        .from('profiles')
        .update({
          status,
          approved: status === 'approved',
          role: kind === 'customer' ? 'customer' : 'agent',
        })
        .eq('id', user.id);
    } catch {
      /* ignore */
    }
    if (email) {
      try {
        await supabase
          .from('profiles')
          .update({
            status,
            approved: status === 'approved',
            role: kind === 'customer' ? 'customer' : 'agent',
          })
          .ilike('email', email);
      } catch {
        /* ignore */
      }
    }
  };

  if (kind === 'agent') {
    try {
      let rows: { approval_status?: string | null }[] = [];
      const byId = await supabase
        .from('agents')
        .select('approval_status')
        .eq('user_id', user.id);
      if (byId.data && byId.data.length) rows = byId.data as typeof rows;
      if (!rows.length && email) {
        const byEmail = await supabase
          .from('agents')
          .select('approval_status')
          .ilike('email', email);
        if (byEmail.data && byEmail.data.length) rows = byEmail.data as typeof rows;
      }
      const statuses = rows.map((r) => String(r.approval_status || '').toLowerCase());
      if (rows.length > 0) {
        if (statuses.some((st) => st === 'approved') || (!statuses.includes('pending') && !statuses.includes('rejected'))) {
          await syncProfile('approved');
          return;
        }
        if (statuses.includes('rejected') && !statuses.includes('approved')) {
          throw new Error('Your agent account was rejected. Contact support.');
        }
        if (statuses.includes('pending')) {
          throw new Error('Your agent account is pending approval. Please wait for an admin.');
        }
      }
    } catch (e) {
      if (e instanceof Error && /pending|rejected/i.test(e.message)) throw e;
    }
  }

  if (kind === 'customer' && email) {
    try {
      const { data: cust } = await supabase
        .from('customers')
        .select('status')
        .ilike('email', email)
        .limit(10);
      const rows = (cust || []) as { status?: string }[];
      const statuses = rows.map((r) => String(r.status || '').toLowerCase());
      if (rows.length > 0) {
        if (statuses.some((st) => st === 'approved') || (!statuses.includes('pending') && !statuses.includes('rejected'))) {
          await syncProfile('approved');
          return;
        }
        if (statuses.includes('rejected') && !statuses.includes('approved')) {
          throw new Error('Your customer account was rejected. Contact support.');
        }
        if (statuses.includes('pending')) {
          throw new Error('Your customer account is pending approval. Please wait for an admin.');
        }
      }
    } catch (e) {
      if (e instanceof Error && /pending|rejected/i.test(e.message)) throw e;
    }
  }

  // Profiles fallback only when no agents/customers row existed
  try {
    const { data } = await supabase
      .from('profiles')
      .select('status, approved, role')
      .eq('id', user.id)
      .maybeSingle();
    if (data) {
      const st = String(data.status || '').toLowerCase();
      if (st === 'rejected') {
        throw new Error(
          kind === 'customer'
            ? 'Your customer account was rejected. Contact support.'
            : 'Your agent account was rejected. Contact support.',
        );
      }
      if (st === 'pending' || data.approved === false) {
        throw new Error(
          kind === 'customer'
            ? 'Your customer account is pending approval. Please wait for an admin.'
            : 'Your agent account is pending approval. Please wait for an admin.',
        );
      }
    }
  } catch (e) {
    if (e instanceof Error && /pending|rejected/i.test(e.message)) throw e;
  }
}'''


def replace_assert(s: str) -> str:
    m = re.search(
        r'async function assertApproved\(user: User, role: AccountRole\): Promise<void> \{',
        s,
    )
    if not m:
        print('assertApproved not found')
        return s
    start = m.start()
    i = m.end() - 1
    depth = 0
    end = None
    while i < len(s):
        ch = s[i]
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                end = i + 1
                break
        i += 1
    if end is None:
        print('could not find end of assertApproved')
        return s
    return s[:start] + NEW_ASSERT + s[end:]


def main() -> None:
    ac = Path('src/context/AuthContext.tsx')
    if not ac.exists() or ac.stat().st_size < 5000:
        print('skip AuthContext')
        return

    s = ac.read_text()
    if 'FIX_APPROVAL_LOGIN_V1' in s and 'approvalRole' in s and 'SIGNUP_UPSERT_PENDING_V1' in s:
        print('already fully patched')
        return

    s = replace_assert(s)
    print('assertApproved rewritten')

    old_assert_call = """await Promise.race([
          assertApproved(data.user, role),
          new Promise<void>((_, reject) =>
            window.setTimeout(() => reject(new Error('Approval check timed out')), 3500),
          ),
        ]);"""
    new_assert_call = """const approvalRole = (expectedRole || (role === 'admin' ? 'agent' : role)) as AccountRole;
        await Promise.race([
          assertApproved(data.user, approvalRole),
          new Promise<void>((_, reject) =>
            window.setTimeout(() => reject(new Error('Approval check timed out')), 3500),
          ),
        ]);"""
    if 'approvalRole' not in s and old_assert_call in s:
        s = s.replace(old_assert_call, new_assert_call, 1)
        print('signIn uses expectedRole for assert')
    else:
        print('signIn assert call skip', 'approvalRole' in s)

    if 'SIGNUP_UPSERT_PENDING_V1' not in s:
        agent_old = """await supabase.from('agents').insert({
            name: displayName,
            email: emailNorm,
            user_id: data.user.id,
            initials,
            role: 'agent',
            status: 'offline',
            approval_status: 'pending',
            is_admin: false,
            branch: branchNorm || null,
          });"""
        agent_new = """// SIGNUP_UPSERT_PENDING_V1
          const agentPayload = {
            name: displayName,
            email: emailNorm,
            user_id: data.user.id,
            initials,
            role: 'Agent',
            status: 'offline',
            approval_status: 'pending',
            is_admin: false,
            branch: branchNorm || null,
          };
          const insA = await supabase.from('agents').insert(agentPayload);
          if (insA.error) {
            await supabase.from('agents').upsert(agentPayload, { onConflict: 'email' });
            await supabase
              .from('agents')
              .update({ user_id: data.user.id, approval_status: 'pending', name: displayName })
              .ilike('email', emailNorm);
          }"""
        if agent_old in s:
            s = s.replace(agent_old, agent_new, 1)
            print('agent signup upsert')
        else:
            m = re.search(
                r"await supabase\.from\('agents'\)\.insert\(\{[^}]*approval_status:\s*'pending'[^}]*\}\);",
                s,
                re.S,
            )
            if m:
                s = s[: m.start()] + agent_new + s[m.end() :]
                print('agent signup upsert (regex)')
            else:
                print('agent insert pattern miss')

        cust_old = """await supabase.from('customers').insert({
            name: displayName,
            email: emailNorm,
            status: 'pending',
            branch: branchNorm || null,
          });"""
        cust_new = """// SIGNUP_UPSERT_PENDING_V1
          const custPayload = {
            name: displayName,
            email: emailNorm,
            status: 'pending',
            branch: branchNorm || null,
          };
          const insC = await supabase.from('customers').insert(custPayload);
          if (insC.error) {
            await supabase.from('customers').upsert(custPayload, { onConflict: 'email' });
            await supabase
              .from('customers')
              .update({ status: 'pending', name: displayName, branch: branchNorm || null })
              .ilike('email', emailNorm);
          }"""
        if cust_old in s:
            s = s.replace(cust_old, cust_new, 1)
            print('customer signup upsert')
        else:
            m = re.search(
                r"await supabase\.from\('customers'\)\.insert\(\{\s*name: displayName,\s*email: emailNorm,\s*status: 'pending'[^}]*\}\);",
                s,
                re.S,
            )
            if m:
                s = s[: m.start()] + cust_new + s[m.end() :]
                print('customer signup upsert (regex)')
            else:
                print('customer insert pattern miss')

    ac.write_text(s)
    print('AuthContext braces', s.count('{') - s.count('}'))
    print('FIX_APPROVAL', 'FIX_APPROVAL_LOGIN_V1' in s)
    print('approvalRole', 'approvalRole' in s)
    print('SIGNUP_UPSERT', 'SIGNUP_UPSERT_PENDING_V1' in s)

    ua = Path('src/components/UsersAdminPage.tsx')
    if ua.exists() and ua.stat().st_size > 3000:
        t = ua.read_text()
        if 'APPROVE_SYNC_PROFILES_V1' not in t:
            old_a = """const { error } = await supabase.from('agents').update({ approval_status }).eq('id', id);
      if (error) {
        setErr(error.message);
        return;
      }
      setMsg(`Agent ${approval_status}.`);
      await refresh?.();"""
            new_a = """// APPROVE_SYNC_PROFILES_V1
      const { error } = await supabase.from('agents').update({ approval_status }).eq('id', id);
      if (error) {
        setErr(error.message);
        return;
      }
      try {
        const agent = agents.find((a) => a.id === id);
        const profileStatus = approval_status === 'approved' ? 'approved' : approval_status === 'rejected' ? 'rejected' : 'pending';
        const approvedFlag = approval_status === 'approved';
        if (agent?.user_id) {
          await supabase.from('profiles').update({ status: profileStatus, approved: approvedFlag, role: agent.is_admin ? 'admin' : 'agent' }).eq('id', agent.user_id);
        }
        if (agent?.email) {
          await supabase.from('profiles').update({ status: profileStatus, approved: approvedFlag }).ilike('email', agent.email);
        }
      } catch {
        /* profiles sync non-fatal */
      }
      setMsg(`Agent ${approval_status}.`);
      await refresh?.();"""
            if old_a in t:
                t = t.replace(old_a, new_a, 1)
                print('agent approve sync injected')
            old_c = """const { error } = await supabase.from('customers').update({ status }).eq('id', id);
      if (error) {
        if (String(error.message).toLowerCase().includes('status')) {
          setErr("Add column: alter table public.customers add column if not exists status text default 'approved';");
        } else setErr(error.message);
        return;
      }
      setMsg(status === 'approved' ? 'Customer approved.' : status === 'rejected' ? 'Customer rejected.' : 'Set to pending.');
      await refresh?.();"""
            new_c = """// APPROVE_SYNC_PROFILES_V1
      const { error } = await supabase.from('customers').update({ status }).eq('id', id);
      if (error) {
        if (String(error.message).toLowerCase().includes('status')) {
          setErr("Add column: alter table public.customers add column if not exists status text default 'approved';");
        } else setErr(error.message);
        return;
      }
      try {
        const cust = customers.find((c) => c.id === id);
        const approvedFlag = status === 'approved';
        if (cust?.email) {
          await supabase.from('profiles').update({ status, approved: approvedFlag, role: 'customer' }).ilike('email', cust.email);
        }
      } catch {
        /* profiles sync non-fatal */
      }
      setMsg(status === 'approved' ? 'Customer approved.' : status === 'rejected' ? 'Customer rejected.' : 'Set to pending.');
      await refresh?.();"""
            if old_c in t:
                t = t.replace(old_c, new_c, 1)
                print('customer approve sync injected')
            ua.write_text(t)
        print('UsersAdmin braces', t.count('{') - t.count('}'))

    print('patch_fix_approval_login_v1 done')


if __name__ == '__main__':
    main()
