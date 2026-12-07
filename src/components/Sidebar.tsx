/* Sidebar */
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
};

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
}: SidebarProps) {
  const resolvedName = displayName || userName;

  const manageItems = [
    { id: 'analytics', label: 'Analytics', icon: BarChart3 },
    { id: 'team', label: 'Team', icon: Users },
    { id: 'users', label: 'Users', icon: UserCog },
    { id: 'automations', label: 'Automations', icon: Zap },
    { id: 'macros', label: 'Macros', icon: MessageSquareText },
    { id: 'surveys', label: 'Surveys', icon: ClipboardList },
    { id: 'quality', label: 'Quality', icon: ShieldCheck },
    // ADMIN_ONLY_ANNOUNCE_RELEASES_V1 - agents cannot open these
    ...(isAdmin
      ? [
          { id: 'announcements', label: 'Announcements', icon: Megaphone },
          { id: 'releases', label: 'Releases', icon: Rocket },
        ]
      : []),
    { id: 'forms', label: 'Forms', icon: FileText },
  ];

  const statusColor =
    agentStatus === 'away'
      ? 'bg-blue-500'
      : agentStatus === 'busy'
        ? 'bg-yellow-400'
        : agentStatus === 'meeting' || agentStatus === 'in_call'
          ? 'bg-orange-500'
          : 'bg-emerald-500';

  const statusLabel =
    agentStatusMessage ||
    (agentStatus === 'away'
      ? 'Away'
      : agentStatus === 'busy'
        ? 'Busy'
        : agentStatus === 'meeting' || agentStatus === 'in_call'
          ? 'In a meeting'
          : agentStatus === 'custom'
            ? 'Custom'
            : 'Online');

  return (
    <aside className="w-60 shrink-0 border-r border-white/10 bg-[#0d1220] text-slate-200 flex flex-col">
      <div className="px-4 py-4 border-b border-white/10">
        <div className="text-sm font-semibold tracking-wide text-violet-300">Nexus Ops</div>
        <div className="text-xs text-slate-500 mt-0.5">Agent Workspace</div>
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
                    ? 'bg-violet-500/20 text-violet-200'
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
                    ? 'bg-violet-500/20 text-violet-200'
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
        <div className="flex items-center gap-2">
          <span className={clsx('w-2 h-2 rounded-full', statusColor)} />
          <div className="min-w-0 flex-1">
            <div className="text-sm font-medium truncate">{resolvedName}</div>
            <div className="text-[11px] text-slate-500 truncate">{statusLabel}</div>
          </div>
        </div>
        <select
          className="w-full rounded-md bg-white/5 border border-white/10 text-xs px-2 py-1.5 text-slate-300"
          value={agentStatus}
          onChange={(e) => onStatusChange?.(e.target.value)}
        >
          <option value="online">Online</option>
          <option value="away">Away</option>
          <option value="busy">Busy</option>
          <option value="meeting">In a meeting</option>
          <option value="custom">Custom</option>
        </select>
        {agentStatus === 'custom' && (
          <input
            className="w-full rounded-md bg-white/5 border border-white/10 text-xs px-2 py-1.5 text-slate-300"
            placeholder="Custom status…"
            value={agentStatusMessage}
            onChange={(e) => onStatusChange?.('custom', e.target.value)}
          />
        )}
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
