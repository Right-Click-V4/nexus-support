/* maintenance-context-v1 */
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { fetchMaintenance, writeMaintenanceCache } from '../lib/maintenance';
import { listenBrowserOpsFlags, publishOpsFlag, subscribeOpsFlags } from '../lib/opsFlagsBroadcast';

interface Ctx {
  enabled: boolean;
  ready: boolean;
  error: string | null;
  setEnabled: (on: boolean) => Promise<void>;
}

const MaintenanceContext = createContext<Ctx | null>(null);

export function MaintenanceProvider({ children }: { children: ReactNode }) {
  const [enabled, setEnabledState] = useState(false);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    const apply = (on: boolean) => {
      if (cancelled) return;
      setEnabledState(on);
      writeMaintenanceCache(on);
    };

    const readyTimer = window.setTimeout(() => {
      if (!cancelled) setReady(true);
    }, 1500);

    fetchMaintenance()
      .then(apply)
      .finally(() => {
        window.clearTimeout(readyTimer);
        if (!cancelled) setReady(true);
      });

    const unsubRt = subscribeOpsFlags((ev) => {
      if (ev.kind === 'maintenance') apply(ev.on);
    });
    const unsubBrowser = listenBrowserOpsFlags((ev) => {
      if (ev.kind === 'maintenance') apply(ev.on);
    });

    const poll = window.setInterval(() => {
      if (document.visibilityState !== 'visible') return;
      void fetchMaintenance().then(apply);
    }, 300000);

    return () => {
      cancelled = true;
      window.clearInterval(poll);
      unsubRt();
      unsubBrowser();
    };
  }, []);

  const setEnabled = async (on: boolean) => {
    setError(null);
    setEnabledState(on);
    writeMaintenanceCache(on);
    try {
      publishOpsFlag({ kind: 'maintenance', on });
    } catch {
      /* ignore */
    }
  };

  return (
    <MaintenanceContext.Provider value={{ enabled, ready, error, setEnabled }}>
      {children}
    </MaintenanceContext.Provider>
  );
}

export function useMaintenance() {
  const ctx = useContext(MaintenanceContext);
  if (!ctx) throw new Error('useMaintenance outside provider');
  return ctx;
}
