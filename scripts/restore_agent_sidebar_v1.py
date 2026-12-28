#!/usr/bin/env python3
"""Restore branded Agent Workspace Sidebar (logo BrandMark + full nav)."""
from pathlib import Path

CONTENT = r'''/* Sidebar — branded Agent Workspace nav */
import {
  LayoutDashboard,
  Ticket,
  MessageCircle,
  Users,
  BookOpen,
  BarChart3,
  Settings,
  UserCog,
  Zap,
  MessageSquareText,
  ClipboardList,
  ShieldCheck,
  Megaphone,
  FileText,
  Rocket,
  LogOut,
  Building2,
} from 'lucide-react';
import clsx from 'clsx';
import { useBranding } from '../context/BrandingContext';
import { DEFAULT_BRANDING } from '../lib/branding';

type SidebarProps = {
  page: string;
  onNavigate: (id: string) => void;
  userName?: string;
  displayName?: string;
  isAdmin?: boolean;
  agentStatus?: string;
  agentStatusMessage?: string;
  onStatusChange?: (status: string, message?: string) => void;
  onSignOut?: () => void;
  avatarUrl?: string;
};

function BrandMark({ logoUrl, className = 'w-9 h-9' }: { logoUrl?: string; className?: string }) {
  if (logoUrl) {
    return (
      <div
        className={`${className} rounded-xl overflow-hidden bg-white/10 ring-1 ring-white/15 flex items-center justify-center shrink-0`}
      >
        <img src={logoUrl} alt="" className="w-full h-full object-contain" />
      </div>
    );
  }
  return (
    <div
      className={`${className} rounded-xl bg-gradient-to-br from-violet-500 to-fuchsia-600 flex items-center justify-center shadow-md shadow-violet-500/30 shrink-0`}
    >
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden>
        <path d="M4 4 L20 20 M20 4 L4 20" stroke="white" strokeWidth="3.2" strokeLinecap="round" />
        <path
          d="M12 2 L13.6 9.6 L21 11.2 L13.6 12.8 L12 20.5 L10.4 12.8 L3 11.2 L10.4 9.6 Z"
          fill="white"
        />
        <circle cx="12" cy="11.2" r="1.4" fill="white" />
      </svg>
    </div>
  );
}

const primaryItems = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'tickets', label: 'Tickets', icon: Ticket },
  { id: 'livechat', label: 'Live Chat', icon: MessageCircle },
  { id: 'customers', label: 'Branches', icon: Building2 },
  { id: 'knowledge', label: 'Knowledge', icon: BookOpen },
  { id: 'reports', label: 'Reports', icon: BarChart3 },
  { id: 'settings', label: 'Settings', icon: Settings },
];

export default function Sidebar({
  page,
  onNavigate,
  userName = 'Agent',
  displayName,
  isAdmin = false,
  agentStatus = 'online',
  agentStatusMessage = '',
  onStatusChange,
  onSignOut,
  avatarUrl,
}: SidebarProps) {
  const { branding } = useBranding();
  const appName = (branding?.appName || '').trim() || DEFAULT_BRANDING.appName;
  const logoUrl = (branding?.logoUrl || '').trim();
  const resolvedName = displayName || userName;
  const initials =
    resolvedName
      .split(/\s+/)
      .map((p) => p[0])
      .join('')
      .slice(0, 2)
      .toUpperCase() || 'AG';

  const manageItems = [
    { id: 'analytics', label: 'Analytics', icon: BarChart3 },
    { id: 'team', label: 'Team', icon: Users },
    { id: 'users', label: 'Users', icon: UserCog },
    { id: 'automations', label: 'Automations', icon: Zap },
    { id: 'macros', label: 'Macros', icon: MessageSquareText },
    { id: 'surveys', label: 'Surveys', icon: ClipboardList },
    { id: 'quality', label: 'Quality', icon: ShieldCheck },
    ...(isAdmin
      ? [
          { id: 'announcements', label: 'Announcements', icon: Megaphone },
          { id: 'releases', label: 'Releases', icon: Rocket },
        ]
      : []),
    { id: 'forms', label: 'Forms', icon: FileText },
  ];

  const statusLabel =
    agentStatusMessage?.trim() ||
    (agentStatus === 'away'
      ? 'Away'
      : agentStatus === 'busy'
        ? 'Busy'
        : agentStatus === 'meeting' || agentStatus === 'in_call'
          ? 'In a meeting'
          : agentStatus === 'custom'
            ? 'Custom'
            : 'Online');

  const statusDot =
    agentStatus === 'away'
      ? 'bg-blue-500'
      : agentStatus === 'busy'
        ? 'bg-yellow-400'
        : agentStatus === 'meeting' || agentStatus === 'in_call'
          ? 'bg-orange-500'
          : 'bg-emerald-500';

  return (
    <aside className="w-60 shrink-0 border-r border-white/10 bg-[#0b0f1a] text-slate-200 flex flex-col min-h-screen">
      <div className="px-4 py-4 border-b border-white/10 flex items-center gap-3">
        <BrandMark logoUrl={logoUrl} />
        <div className="min-w-0">
          <div className="text-sm font-semibold tracking-tight truncate text-violet-200">{appName}</div>
          <div className="text-[11px] text-slate-500">Agent Workspace</div>
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto px-2 py-3 space-y-4">
        <div>
          <div className="px-2 text-[10px] uppercase tracking-wider text-slate-500 mb-1">Main</div>
          {primaryItems.map((item) => {
            const Icon = item.icon;
            const active = page === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onNavigate(item.id)}
                className={clsx(
                  'w-full flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm transition',
                  active
                    ? 'bg-violet-500/25 text-violet-100 ring-1 ring-violet-400/30'
                    : 'text-slate-400 hover:bg-white/5 hover:text-slate-200',
                )}
              >
                <Icon className="w-4 h-4 shrink-0" />
                {item.label}
              </button>
            );
          })}
        </div>

        <div>
          <div className="px-2 text-[10px] uppercase tracking-wider text-slate-500 mb-1">Manage</div>
          {manageItems.map((item) => {
            const Icon = item.icon;
            const active = page === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onNavigate(item.id)}
                className={clsx(
                  'w-full flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm transition',
                  active
                    ? 'bg-violet-500/25 text-violet-100 ring-1 ring-violet-400/30'
                    : 'text-slate-400 hover:bg-white/5 hover:text-slate-200',
                )}
              >
                <Icon className="w-4 h-4 shrink-0" />
                {item.label}
              </button>
            );
          })}
        </div>
      </nav>

      <div className="border-t border-white/10 p-3 space-y-2">
        <div className="flex items-center gap-2.5">
          <div className="relative shrink-0">
            {avatarUrl ? (
              <img src={avatarUrl} alt="" className="w-9 h-9 rounded-full object-cover ring-1 ring-white/20" />
            ) : (
              <div className="w-9 h-9 rounded-full bg-violet-600/40 text-violet-100 text-xs font-semibold flex items-center justify-center ring-1 ring-white/15">
                {initials}
              </div>
            )}
            <span className={clsx('absolute -bottom-0.5 -right-0.5 w-2.5 h-2.5 rounded-full ring-2 ring-[#0b0f1a]', statusDot)} />
          </div>
          <div className="min-w-0 flex-1">
            <div className="text-sm font-medium truncate text-slate-100">{resolvedName}</div>
            <div className="text-[11px] text-slate-500 truncate">{statusLabel}</div>
          </div>
        </div>

        <select
          value={agentStatus || 'online'}
          onChange={(e) => onStatusChange?.(e.target.value, agentStatusMessage)}
          className="w-full rounded-lg bg-white/5 border border-white/10 px-2 py-1.5 text-xs text-slate-300 outline-none focus:ring-1 focus:ring-violet-500/40"
        >
          <option value="online">Online</option>
          <option value="away">Away</option>
          <option value="busy">Busy</option>
          <option value="meeting">In a meeting</option>
        </select>

        <button
          type="button"
          onClick={() => onSignOut?.()}
          className="w-full flex items-center justify-center gap-2 rounded-lg px-2 py-2 text-xs text-slate-400 hover:bg-white/5 hover:text-slate-200"
        >
          <LogOut className="w-3.5 h-3.5" />
          Sign out
        </button>
      </div>
    </aside>
  );
}
'''

def main() -> None:
    p = Path("src/components/Sidebar.tsx")
    p.parent.mkdir(parents=True, exist_ok=True)
    cur = p.read_text() if p.exists() else ""
    if "function BrandMark" in cur and "useBranding" in cur and "Agent Workspace" in cur:
        print("Sidebar already branded", p.stat().st_size)
        return
    p.write_text(CONTENT)
    print("Sidebar restored branded", p.stat().st_size)


if __name__ == "__main__":
    main()
