/* SystemAppCore - presence + safe login entry */
/* postlogin-agent-v1 */
import { useEffect, useRef, useState, type ReactNode } from 'react';
import Sidebar from './components/Sidebar';
import Dashboard from './components/Dashboard';
import TicketsPage from './components/TicketsPage';
import LiveChatPage from './components/LiveChatPage';
import CustomersPage from './components/CustomersPage';
import KnowledgePage from './components/KnowledgePage';
import ReportsPage from './components/ReportsPage';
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
import { AuthProvider, useAuth } from './context/AuthContext';
import { TicketProvider, useTickets } from './context/TicketContext';
import { PlatformProvider, usePlatform } from './context/PlatformContext';
import { useIsAdmin } from './hooks/useIsAdmin';
import { startPortalPresence, stopPortalPresence } from './lib/portalPresence';

export type AppMode = 'agent' | 'portal' | 'notfound';

function readMode(): AppMode {
  try {
    const p = window.location.pathname || '';
    if (p.includes('portal') || p.includes('customer')) return 'portal';
    if (p.includes('404') || p.includes('not-found')) return 'notfound';
  } catch {
    /* ignore */
  }
  return 'agent';
}

function AgentShell({ children }: { children?: ReactNode }) {
  const { user, signOut, accountRole } = useAuth();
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
      body = <LiveChatPage />;
      break;
    case 'customers':
      body = <CustomersPage />;
      break;
    case 'knowledge':
      body = <KnowledgePage />;
      break;
    case 'reports':
      body = <ReportsPage />;
      break;
    case 'settings':
      body = <SettingsPage />;
      break;
    case 'analytics':
      body = <AnalyticsPage />;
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

function PortalShell() {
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
  // AGENT_HOOKS_SAFE_V1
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

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0b0f1a] text-slate-300">
        Loading…
      </div>
    );
  }

  if (!user) return <LoginPage />;

  if (accountRole === 'customer') {
    // route customer away from agent shell
    try {
      if (!window.location.pathname.includes('portal')) {
        window.location.replace(window.location.pathname.replace(/\/?$/, '') + '/portal');
      }
    } catch {
      /* ignore */
    }
    return <PortalShell />;
  }

  if (showLoader) {
    return (
      <PostLoginLoader
        onDone={() => setShowLoader(false)}
        role="agent"
      />
    );
  }

  return <AgentShell />;
}

export function Root() {
  const mode = readMode();
  const { user, loading } = useAuth();
  const { isAdmin, adminReady } = useIsAdmin();
  const [maintenanceOn, setMaintenanceOn] = useState(false);
  const [maintenanceReady, setMaintenanceReady] = useState(false);
  const [site404On, setSite404On] = useState(false);
  const [site404Ready, setSite404Ready] = useState(false);
  const [adminUnlock, setAdminUnlock] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        // optional remote flags — soft fail
        setMaintenanceReady(true);
        setSite404Ready(true);
      } catch {
        if (!cancelled) {
          setMaintenanceReady(true);
          setSite404Ready(true);
        }
      }
    };
    void load();
    const t = setInterval(load, 15000);
    return () => {
      cancelled = true;
      clearInterval(t);
    };
  }, []);

  useEffect(() => {
    if (user && isAdmin) {
      setAdminUnlock(true);
    }
  }, [user, isAdmin]);

  const goLogin = () => {
    try {
      window.location.href = window.location.origin + window.location.pathname.replace(/\/portal.*/, '');
    } catch {
      /* ignore */
    }
  };

  const allowAdminLogin = adminUnlock || !!(user && isAdmin);

  // GLOBAL_MAINT_404_GATE_V1 - block portal + public entry; admins can unlock login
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
            <PortalShell />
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

export default function SystemAppCore() {
  return (
    <AuthProvider>
      <Root />
    </AuthProvider>
  );
}
