/* SystemAppCore - presence + safe login entry */
/* postlogin-agent-v1 */
/* role-route-guard-v1 */
import { useEffect, useRef, useState, type ReactNode } from 'react';
import Sidebar from './components/Sidebar';
import Dashboard from './components/Dashboard';
import TicketsPage from './components/TicketsPage';
import LiveChatPage from './components/LiveChatPage';
import CustomersPage from './components/CustomersPage';
import KnowledgePage from './components/KnowledgePage';
import SettingsPage from './components/SettingsPage';
import AnalyticsPage from './components/AnalyticsPage';
import TeamPage from './components/TeamPage';
import UsersAdminPage from './components/UsersAdminPage';
import AutomationsPage from './components/AutomationsPage';
import MacrosPage from './components/MacrosPage';
import SurveysPage from './components/SurveysPage';
import QualityPage from './components/QualityPage';
import AnnouncementsPage from './components/AnnouncementsPage';
import FormsPage from './components/FormsPage';
import ReleasesPage from './components/ReleasesPage';
import MetricBar from './components/MetricBar';
import LoginPage from './components/LoginPage';
import CustomerPortal from './components/CustomerPortal';
import MaintenanceScreen from './components/MaintenanceScreen';
import NotFoundScreen from './components/NotFoundScreen';
import PostLoginLoader from './components/PostLoginLoader';
import { useAuth } from './context/AuthContext';
import { TicketProvider, useTickets } from './context/TicketContext';
import { PlatformProvider } from './context/PlatformContext';
import { useIsAdmin } from './components/useIsAdmin';
import { useMaintenance } from './context/MaintenanceContext';
import { useSite404 } from './context/Site404Context';
import { startPortalPresence, stopPortalPresence } from './lib/portalPresence';

export type AppMode = 'agent' | 'portal' | 'notfound';

function agentHomeUrl(): string {
  try {
    const origin = window.location.origin;
    const path = (window.location.pathname || '/').replace(/\/portal.*$/i, '').replace(/\/?$/, '') || '';
    return origin + (path || '/') + (path.endsWith('/') ? '' : path ? '' : '');
  } catch {
    return '/';
  }
}

function portalHomeUrl(): string {
  try {
    const origin = window.location.origin;
    const path = (window.location.pathname || '/').replace(/\/portal.*$/i, '').replace(/\/?$/, '');
    const base = path || '';
    return origin + base + '/portal';
  } catch {
    return '/portal';
  }
}

function readMode(): AppMode {
  try {
    const p = window.location.pathname || '';
    const h = (window.location.hash || '').replace(/^#\/?/, '').toLowerCase();
    if (p.includes('portal') || p.includes('customer') || h === 'portal') return 'portal';
    if (p.includes('404') || p.includes('not-found') || h === '404' || h === 'notfound') return 'notfound';
  } catch {
    /* ignore */
  }
  return 'agent';
}

export function getModeFromHash(): AppMode {
  return readMode();
}

function AgentShell() {
  const { user, signOut } = useAuth();
  const { currentAgent, touchPresence, setPresenceStatus } = useTickets() as any;
  const updateAgentStatus = setPresenceStatus;
  const [page, setPage] = useState('overview');
  const [agentStatus, setAgentStatus] = useState('online');
  const [agentStatusMessage, setAgentStatusMessage] = useState('');
  const { isAdmin } = useIsAdmin();

  useEffect(() => {
    try {
      touchPresence?.();
    } catch {
      /* ignore */
    }
  }, [touchPresence]);

  useEffect(() => {
    const t = setInterval(() => {
      try {
        touchPresence?.();
      } catch {
        /* ignore */
      }
    }, 30000);
    return () => clearInterval(t);
  }, [touchPresence]);

  const displayName =
    currentAgent?.name ||
    (user?.user_metadata as any)?.name ||
    user?.email?.split('@')[0] ||
    'Agent';

  let body: ReactNode = <Dashboard />;
  switch (page) {
    case 'overview':
      body = <Dashboard />;
      break;
    case 'tickets':
      body = <TicketsPage />;
      break;
    case 'livechat':
    case 'chat':
      body = <LiveChatPage />;
      break;
    case 'customers':
      body = <CustomersPage />;
      break;
    case 'knowledge':
      body = <KnowledgePage />;
      break;
    case 'reports':
    case 'analytics':
      body = <AnalyticsPage />;
      break;
    case 'settings':
      body = <SettingsPage />;
      break;
    case 'team':
      body = <TeamPage />;
      break;
    case 'users':
      body = <UsersAdminPage />;
      break;
    case 'automations':
      body = <AutomationsPage />;
      break;
    case 'macros':
      body = <MacrosPage />;
      break;
    case 'surveys':
      body = <SurveysPage />;
      break;
    case 'quality':
      body = <QualityPage />;
      break;
    case 'announcements':
      body = isAdmin ? <AnnouncementsPage /> : <Dashboard />;
      break;
    case 'forms':
      body = <FormsPage />;
      break;
    case 'releases':
      body = isAdmin ? <ReleasesPage /> : <Dashboard />;
      break;
    default:
      body = <Dashboard />;
  }

  return (
    <div className="flex h-screen bg-slate-50 dark:bg-[#0b0f1a] text-slate-900 dark:text-slate-100">
      <Sidebar
        page={page}
        onNavigate={setPage}
        userName={displayName}
        displayName={displayName}
        isAdmin={!!isAdmin}
        agentStatus={agentStatus}
        agentStatusMessage={agentStatusMessage}
        onStatusChange={(s: string, msg?: string) => {
          setAgentStatus(s);
          setAgentStatusMessage(msg || '');
          try {
            updateAgentStatus?.(s, msg);
          } catch {
            /* ignore */
          }
        }}
        onSignOut={() => void signOut()}
      />
      <div className="flex-1 flex flex-col min-w-0">
        <MetricBar />
        <main className="flex-1 overflow-auto">{body}</main>
      </div>
    </div>
  );
}

export function PortalShell() {
  useEffect(() => {
    try {
      startPortalPresence();
    } catch {
      /* ignore */
    }
    return () => {
      try {
        stopPortalPresence();
      } catch {
        /* ignore */
      }
    };
  }, []);
  return <CustomerPortal />;
}

function AgentOrLogin() {
  const { user, loading, accountRole } = useAuth();
  const [showLoader, setShowLoader] = useState(false);
  const started = useRef(false);

  useEffect(() => {
    if (!user || loading) return;
    if (accountRole === 'customer') return;
    if (started.current) return;
    started.current = true;
    setShowLoader(true);
  }, [user, loading, accountRole]);

  // Customer on agent URL -> hard redirect to portal
  useEffect(() => {
    if (loading || !user) return;
    if (accountRole !== 'customer') return;
    try {
      if (!window.location.pathname.toLowerCase().includes('portal')) {
        window.location.replace(portalHomeUrl());
      }
    } catch {
      /* ignore */
    }
  }, [user, loading, accountRole]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0b0f1a] text-slate-300">
        Loading…
      </div>
    );
  }

  if (!user) return <LoginPage />;

  if (accountRole === 'customer') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0b0f1a] text-slate-300">
        Opening customer portal…
      </div>
    );
  }

  if (showLoader) {
    return <PostLoginLoader onDone={() => setShowLoader(false)} role="agent" />;
  }

  return <AgentShell />;
}

function PortalOrLogin() {
  const { user, loading, accountRole } = useAuth();

  // Agent/admin on portal URL -> hard redirect to agent workspace
  useEffect(() => {
    if (loading || !user) return;
    if (accountRole === 'customer') return;
    try {
      if (window.location.pathname.toLowerCase().includes('portal')) {
        window.location.replace(agentHomeUrl());
      }
    } catch {
      /* ignore */
    }
  }, [user, loading, accountRole]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0b0f1a] text-slate-300">
        Loading…
      </div>
    );
  }

  if (!user) {
    // Prefer customer-oriented login when on portal path
    return <LoginPage />;
  }

  if (accountRole === 'agent' || accountRole === 'admin') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0b0f1a] text-slate-300">
        Opening agent workspace…
      </div>
    );
  }

  return <PortalShell />;
}

export function Root() {
  const mode = readMode();
  const { user, loading } = useAuth();
  const { isAdmin } = useIsAdmin();
  const { enabled: maintenanceOn, ready: maintenanceReady } = useMaintenance();
  const { enabled: site404On, ready: site404Ready } = useSite404();
  const [adminUnlock, setAdminUnlock] = useState(false);

  useEffect(() => {
    if (user && isAdmin) setAdminUnlock(true);
  }, [user, isAdmin]);

  useEffect(() => {
    try {
      if (sessionStorage.getItem('nexus-admin-login-unlock') === '1') {
        setAdminUnlock(true);
      }
    } catch {
      /* ignore */
    }
  }, []);

  const goLogin = () => {
    try {
      window.location.href =
        window.location.origin + window.location.pathname.replace(/\/portal.*/, '');
    } catch {
      /* ignore */
    }
  };

  const allowAdminLogin = adminUnlock || !!(user && isAdmin);

  if (site404Ready && site404On && !(user && isAdmin) && !allowAdminLogin) {
    return <NotFoundScreen onGoHome={goLogin} onAdminSignIn={goLogin} />;
  }
  if (maintenanceReady && maintenanceOn && !(user && isAdmin) && !allowAdminLogin) {
    return (
      <MaintenanceScreen
        onAdminSignIn={() => {
          try {
            sessionStorage.setItem('nexus-admin-login-unlock', '1');
          } catch {
            /* ignore */
          }
          setAdminUnlock(true);
        }}
      />
    );
  }

  if (loading && mode === 'agent') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0b0f1a] text-slate-300">
        Loading…
      </div>
    );
  }

  return (
    <TicketProvider>
      <PlatformProvider>
        {mode === 'portal' ? (
          (maintenanceReady && maintenanceOn && !(user && isAdmin)) ||
          (site404Ready && site404On && !(user && isAdmin)) ? (
            site404On ? (
              <NotFoundScreen onGoHome={goLogin} onAdminSignIn={goLogin} />
            ) : (
              <MaintenanceScreen onAdminSignIn={goLogin} />
            )
          ) : (
            <PortalOrLogin />
          )
        ) : mode === 'notfound' ? (
          <NotFoundScreen onGoHome={goLogin} onAdminSignIn={goLogin} />
        ) : (
          <AgentOrLogin />
        )}
      </PlatformProvider>
    </TicketProvider>
  );
}

export function AgentShellExport() {
  return <AgentShell />;
}

export { AgentShell };

export default function SystemAppCore() {
  return <Root />;
}
