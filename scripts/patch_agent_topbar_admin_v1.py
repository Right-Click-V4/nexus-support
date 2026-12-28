#!/usr/bin/env python3
"""Agent top bar (notifications) + Admin features nav + main padding."""
from pathlib import Path

TOPBAR = open(__file__).read().split('TOPBAR_MARKER')[1].split('END_TOPBAR')[0] if False else None

# Embedded AgentTopBar source follows in write path below via Path write in main()

def write_topbar():
    Path('src/components/AgentTopBar.tsx').write_text(r'''/* Agent top bar — page title + notification bell (synced with portal/agent notify) */
import { useEffect, useRef, useState } from 'react';
import { Bell, ExternalLink } from 'lucide-react';
import clsx from 'clsx';
import { usePlatform } from '../context/PlatformContext';
import ThemeToggle from './ThemeToggle';
import NotificationEffects from './NotificationEffects';

const TITLES: Record<string, string> = {
  overview: 'Overview',
  dashboard: 'Overview',
  tickets: 'Tickets',
  livechat: 'Live Chat',
  chat: 'Live Chat',
  customers: 'Branches',
  knowledge: 'Knowledge',
  reports: 'Reports',
  settings: 'Settings',
  analytics: 'Analytics',
  team: 'Team',
  users: 'Users',
  automations: 'Automations',
  macros: 'Macros',
  surveys: 'Surveys',
  quality: 'Quality',
  announcements: 'Announcements',
  forms: 'Forms',
  releases: 'Releases',
  'admin-features': 'Admin features',
  profile: 'Profile',
};

type Props = {
  page: string;
  onNavigate?: (id: string) => void;
};

export default function AgentTopBar({ page, onNavigate }: Props) {
  const {
    notifications = [],
    unreadCount = 0,
    markNotificationRead,
    markAllNotificationsRead,
    deleteNotification,
    deleteAllNotifications,
  } = usePlatform() as any;

  const [open, setOpen] = useState(false);
  const panelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onDoc = (e: MouseEvent) => {
      if (!panelRef.current) return;
      if (!panelRef.current.contains(e.target as Node)) setOpen(false);
    };
    if (open) document.addEventListener('mousedown', onDoc);
    return () => document.removeEventListener('mousedown', onDoc);
  }, [open]);

  const title = TITLES[page] || page;

  const handleNotifClick = async (n: any) => {
    try {
      await markNotificationRead?.(n.id);
    } catch {
      /* ignore */
    }
    const link = String(n.link || '').toLowerCase();
    const titleL = String(n.title || '').toLowerCase();
    const bodyL = String(n.body || '').toLowerCase();
    if (
      link === 'chat' ||
      link === 'livechat' ||
      /live\s*chat|customer message|new message/.test(titleL) ||
      /live\s*chat/.test(bodyL)
    ) {
      onNavigate?.('livechat');
    } else if (
      link === 'tickets' ||
      link === 'ticket' ||
      /ticket|follow-?up|new ticket/.test(titleL)
    ) {
      onNavigate?.('tickets');
    } else if (link === 'dashboard' || link === 'overview') {
      onNavigate?.('overview');
    } else if (link && onNavigate) {
      onNavigate(link);
    }
    setOpen(false);
  };

  return (
    <>
      <NotificationEffects />
      <header className="nexus-topbar relative z-40 h-14 shrink-0 flex items-center gap-3 px-4 lg:px-6 border-b border-white/10 bg-[#0b0f1a]/80 backdrop-blur-md">
        <div className="text-sm font-semibold text-slate-100 shrink-0 min-w-0 truncate max-w-[45%]">
          {title}
        </div>
        <div className="flex-1 min-w-0" aria-hidden />
        <div className="flex items-center gap-1 sm:gap-2 shrink-0 ml-auto">
          <button
            type="button"
            onClick={() => {
              try {
                window.location.hash = '#/portal';
              } catch {
                /* ignore */
              }
            }}
            className="hidden sm:inline-flex items-center gap-1.5 text-xs font-medium text-slate-400 hover:text-violet-300 px-2.5 py-1.5 rounded-lg hover:bg-white/5"
            title="Customer portal"
          >
            <ExternalLink size={14} />
            Portal
          </button>

          <ThemeToggle />

          <div className="relative" ref={panelRef}>
            <button
              type="button"
              onClick={() => setOpen((v) => !v)}
              className={clsx(
                'relative p-2 rounded-lg text-slate-400 hover:text-violet-200 hover:bg-white/5 transition',
                open && 'bg-white/10 text-violet-200',
              )}
              aria-label="Notifications"
            >
              <Bell size={18} />
              {unreadCount > 0 && (
                <span className="absolute -top-0.5 -right-0.5 min-w-[16px] h-4 px-1 rounded-full bg-rose-500 text-[10px] font-bold text-white flex items-center justify-center">
                  {unreadCount > 99 ? '99+' : unreadCount}
                </span>
              )}
            </button>

            {open && (
              <div className="absolute right-0 mt-2 w-80 max-w-[min(20rem,calc(100vw-2rem))] rounded-xl border border-white/10 bg-[#12182a] shadow-2xl shadow-black/50 overflow-hidden z-50">
                <div className="flex items-center justify-between px-3 py-2 border-b border-white/10">
                  <span className="text-xs font-semibold text-slate-200">Notifications</span>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      className="text-[11px] text-violet-400 hover:text-violet-300"
                      onClick={() => void markAllNotificationsRead?.()}
                    >
                      Mark all read
                    </button>
                    <button
                      type="button"
                      className="text-[11px] text-slate-500 hover:text-rose-400"
                      onClick={() => void deleteAllNotifications?.()}
                    >
                      Clear
                    </button>
                  </div>
                </div>
                <div className="max-h-72 overflow-y-auto">
                  {(!notifications || notifications.length === 0) && (
                    <div className="px-3 py-6 text-center text-xs text-slate-500">No notifications yet</div>
                  )}
                  {(notifications || []).slice(0, 40).map((n: any) => (
                    <div
                      key={n.id}
                      className={clsx(
                        'flex items-start gap-2 px-3 py-2.5 border-b border-white/5 hover:bg-white/[0.04]',
                        !n.read && 'bg-violet-500/10',
                      )}
                    >
                      <button
                        type="button"
                        className="text-left flex-1 min-w-0"
                        onClick={() => void handleNotifClick(n)}
                      >
                        <div className="text-xs font-medium text-slate-100 truncate">{n.title || 'Notice'}</div>
                        {n.body && (
                          <div className="text-[11px] text-slate-400 line-clamp-2 mt-0.5">{n.body}</div>
                        )}
                        {n.created_at && (
                          <div className="text-[10px] text-slate-600 mt-1">
                            {new Date(n.created_at).toLocaleString()}
                          </div>
                        )}
                      </button>
                      <button
                        type="button"
                        className="text-slate-600 hover:text-rose-400 text-xs shrink-0"
                        onClick={() => void deleteNotification?.(n.id)}
                        title="Delete"
                      >
                        ×
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </header>
    </>
  );
}
''')
    print('AgentTopBar written')

def patch_system_app_core():
    p = Path('src/SystemAppCore.tsx')
    if not p.exists():
        return
    s = p.read_text()
    if 'AdminFeaturesPage' not in s:
        s = s.replace(
            "import ReleasesPage from './components/ReleasesPage';",
            "import ReleasesPage from './components/ReleasesPage';\nimport AdminFeaturesPage from './components/AdminFeaturesPage';",
        )
    if 'AgentTopBar' not in s:
        s = s.replace(
            "import LoginPage from './components/LoginPage';",
            "import LoginPage from './components/LoginPage';\nimport AgentTopBar from './components/AgentTopBar';",
        )
    s = s.replace("import MetricBar from './components/MetricBar';\n", '')
    start = s.find('function AgentShell')
    end = s.find('export function PortalShell', start)
    if end < 0:
        end = s.find('function PortalShell', start)
    if start < 0 or end < 0:
        p.write_text(s)
        return
    mid = s[start:end]
    mid = mid.replace('<MetricBar />\n', '').replace('<MetricBar />', '')
    if "case 'admin-features'" not in mid:
        mid = mid.replace(
            "case 'releases':\n      body = isAdmin ? <ReleasesPage /> : <Dashboard />;\n      break;",
            "case 'releases':\n      body = isAdmin ? <ReleasesPage /> : <Dashboard />;\n      break;\n"
            "    case 'admin-features':\n"
            "      body = isAdmin ? <AdminFeaturesPage /> : (\n"
            "        <div className=\"p-6 text-sm text-slate-400\">Admin access required.</div>\n"
            "      );\n"
            "      break;",
        )
    if '<AgentTopBar' not in mid:
        if '<main className="flex-1 overflow-auto">{body}</main>' in mid:
            mid = mid.replace(
                '<main className="flex-1 overflow-auto">{body}</main>',
                '<AgentTopBar page={page} onNavigate={setPage} />\n'
                '        <main className="flex-1 overflow-auto p-4 lg:p-6">{body}</main>',
            )
        elif '<main className="flex-1 overflow-auto p-4 lg:p-6">{body}</main>' in mid:
            mid = mid.replace(
                '<main className="flex-1 overflow-auto p-4 lg:p-6">{body}</main>',
                '<AgentTopBar page={page} onNavigate={setPage} />\n'
                '        <main className="flex-1 overflow-auto p-4 lg:p-6">{body}</main>',
            )
    p.write_text(s[:start] + mid + s[end:])
    print('SystemAppCore patched')

def patch_sidebar():
    p = Path('src/components/Sidebar.tsx')
    if not p.exists():
        return
    s = p.read_text()
    if 'admin-features' in s:
        print('Sidebar already has admin-features')
        return
    needle = """    ...(isAdmin
      ? [
          { id: 'announcements', label: 'Announcements', icon: Megaphone },
          { id: 'releases', label: 'Releases', icon: Rocket },
        ]
      : []),"""
    repl = """    ...(isAdmin
      ? [
          { id: 'announcements', label: 'Announcements', icon: Megaphone },
          { id: 'releases', label: 'Releases', icon: Rocket },
          { id: 'admin-features', label: 'Admin features', icon: ShieldCheck },
        ]
      : []),"""
    if needle in s:
        p.write_text(s.replace(needle, repl, 1))
        print('Sidebar admin-features added')
    else:
        print('Sidebar needle miss')

def patch_dashboard():
    p = Path('src/components/Dashboard.tsx')
    if not p.exists():
        return
    s = p.read_text()
    s2 = s.replace('className="space-y-5 p-4 md:p-5"', 'className="space-y-5"')
    if '<MetricBar' not in s2:
        s2 = (
            "import MetricBar from './MetricBar';\n"
            "import TicketPulse from './TicketPulse';\n"
            "import ChannelMix from './ChannelMix';\n"
            "import Distribution from './Distribution';\n"
            "import MyQueue from './MyQueue';\n"
            "import TeamStatus from './TeamStatus';\n\n"
            "export default function Dashboard() {\n"
            "  return (\n"
            "    <div className=\"space-y-5\">\n"
            "      <MetricBar />\n"
            "      <div className=\"grid grid-cols-1 xl:grid-cols-3 gap-5\">\n"
            "        <div className=\"xl:col-span-2 space-y-5\">\n"
            "          <TicketPulse />\n"
            "          <MyQueue />\n"
            "        </div>\n"
            "        <div className=\"space-y-5\">\n"
            "          <ChannelMix />\n"
            "          <Distribution />\n"
            "          <TeamStatus />\n"
            "        </div>\n"
            "      </div>\n"
            "    </div>\n"
            "  );\n"
            "}\n"
        )
    p.write_text(s2)
    print('Dashboard ok')

def main():
    write_topbar()
    patch_system_app_core()
    patch_sidebar()
    patch_dashboard()
    print('patch_agent_topbar_admin_v1 done')

if __name__ == '__main__':
    main()
