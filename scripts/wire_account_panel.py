#!/usr/bin/env python3
"""Wire full AccountProfilePanel into Customer Portal Account tab (avatar, edit profile)."""
from pathlib import Path
import re

p = Path('src/components/CustomerPortal.tsx')
if not p.exists() or p.stat().st_size < 50000:
    print('SKIP wire: CustomerPortal missing or too small')
    raise SystemExit(0)

cp = p.read_text()

# Ensure AccountProfilePanel import
if "import AccountProfilePanel" not in cp and "from './AccountProfilePanel'" not in cp:
    # Prefer after PortalAuthGate / ThemeToggle imports
    inserted = False
    for anchor in [
        "import ThemeToggle from './ThemeToggle';",
        "import PortalSpaceLoungeBg from './PortalSpaceLoungeBg';",
        "import PortalCommunityChat from './PortalCommunityChat';",
    ]:
        if anchor in cp:
            cp = cp.replace(
                anchor,
                anchor + "\nimport AccountProfilePanel from './AccountProfilePanel';",
                1,
            )
            inserted = True
            break
    if not inserted:
        cp = "import AccountProfilePanel from './AccountProfilePanel';\n" + cp
    print('import AccountProfilePanel')

# Expand useAuth destructure to include profile updaters
cp2, n = re.subn(
    r"const \{([^}]*)\} = useAuth\(\);",
    lambda m: (
        m.group(0)
        if 'updateProfile' in m.group(1)
        else "const {"
        + m.group(1).rstrip()
        + (
            ""
            if m.group(1).strip().endswith(',')
            else (", " if m.group(1).strip() else "")
        )
        + "updateProfile, updatePassword, updateEmail } = useAuth();"
        if False
        else None
    ),
    cp,
    count=1,
)
# Do explicit replace for common patterns
if 'updateProfile' not in cp:
    for old in [
        "const { user, accountRole, signOut, requiresAuth } = useAuth();",
        "const { user, accountRole, signOut, requiresAuth, } = useAuth();",
        "const { user, loading, signOut, accountRole, requiresAuth } = useAuth();",
    ]:
        if old in cp:
            cp = cp.replace(
                old,
                "const { user, accountRole, signOut, requiresAuth, updateProfile, updatePassword, updateEmail } = useAuth();",
                1,
            )
            print('useAuth expanded')
            break
    else:
        m = re.search(r"const \{([^}]*)\} = useAuth\(\);", cp)
        if m and 'updateProfile' not in m.group(1):
            inner = m.group(1).rstrip().rstrip(',')
            cp = cp[: m.start()] + f"const {{ {inner}, updateProfile, updatePassword, updateEmail }} = useAuth();" + cp[m.end() :]
            print('useAuth expanded (regex)')
else:
    print('useAuth already has updateProfile')

# Profile field helpers near displayName if missing
if 'profileMeta' not in cp and 'user_metadata?.nickname' not in cp:
    needle = "const initials = displayName.slice(0, 2).toUpperCase();"
    inject = '''const initials = displayName.slice(0, 2).toUpperCase();
  const profileMeta = (user?.user_metadata || {}) as Record<string, unknown>;
  const profileNickname = String(profileMeta.nickname || profileMeta.user_name || '').trim();
  const profilePhone = String(profileMeta.phone || profileMeta.contact || '').trim();
  const profileJob = String(profileMeta.job_title || profileMeta.jobTitle || '').trim();
  const profileBranch = String(profileMeta.branch || '').trim();
  const profileAvatar = String(profileMeta.avatar_url || profileMeta.avatarUrl || '').trim();
'''
    if needle in cp:
        cp = cp.replace(needle, inject, 1)
        print('profileMeta injected')
    else:
        print('WARN initials needle miss')

# Replace account view block with AccountProfilePanel
acc_new = """{view === 'account' && (
              <AccountProfilePanel
                legalName={displayName}
                email={user?.email || ''}
                initials={initials}
                avatarUrl={profileAvatar}
                nickname={profileNickname}
                phone={profilePhone}
                jobTitle={profileJob}
                branch={profileBranch}
                requiresAuth={!!requiresAuth}
                onSignOut={() => void signOut()}
                updateProfile={async (data) => {
                  if (!updateProfile) throw new Error('Profile update unavailable');
                  await updateProfile(data);
                }}
                updatePassword={async (pw) => {
                  if (!updatePassword) throw new Error('Password update unavailable');
                  await updatePassword(pw);
                }}
                updateEmail={updateEmail
                  ? async (em) => {
                      await updateEmail(em);
                    }
                  : undefined}
              />
            )}"""

acc_pat = re.compile(r"\{view === 'account' && \([\s\S]*?\n            \)\}", re.M)
m = acc_pat.search(cp)
if m:
    if 'AccountProfilePanel' in m.group(0) and 'Save profile' not in cp:
        # already wired component but maybe broken
        cp = cp[: m.start()] + acc_new + cp[m.end() :]
        print('account block rewired to AccountProfilePanel')
    elif 'AccountProfilePanel' in m.group(0):
        print('account already uses AccountProfilePanel')
    else:
        cp = cp[: m.start()] + acc_new + cp[m.end() :]
        print('account block -> AccountProfilePanel')
else:
    print('WARN account block not found')

# Default export of AccountProfilePanel must exist
app = Path('src/components/AccountProfilePanel.tsx')
if app.exists():
    ap = app.read_text()
    if 'export default' not in ap:
        # function AccountProfilePanel( — ensure default export
        if re.search(r'^function AccountProfilePanel\b', ap, re.M):
            ap = re.sub(
                r'^function AccountProfilePanel\b',
                'export default function AccountProfilePanel',
                ap,
                count=1,
                flags=re.M,
            )
            app.write_text(ap)
            print('AccountProfilePanel default export added')
        elif 'export function AccountProfilePanel' in ap:
            ap = ap.replace('export function AccountProfilePanel', 'export default function AccountProfilePanel', 1)
            app.write_text(ap)
            print('AccountProfilePanel switched to default export')

for v in ("view === 'submit'", "view === 'help'", "view === 'mytickets'", 'PortalLiveChat', 'HELP_ARTICLES'):
    if v not in cp:
        print('ABORT: missing', v)
        raise SystemExit(1)
if 'AccountProfilePanel' not in cp:
    print('ABORT: AccountProfilePanel not wired')
    raise SystemExit(1)
if len(cp) < 90000:
    print('ABORT: file too small', len(cp))
    raise SystemExit(1)

p.write_text(cp)
print('CP account wire OK', len(cp))
