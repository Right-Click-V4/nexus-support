/* realtime-maintenance-v3-broadcast */
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { fetchMaintenance, readMaintenanceCache, saveMaintenance, writeMaintenanceCache } from '../lib/maintenance';
import { listenBrowserOpsFlags, publishOpsFlag, subscribeOpsFlags } from '../lib/opsFlagsBroadcast';

type MaintenanceValue = {
  enabled: boolean;
  ready: boolean;
  saving: boolean;
  error: string | null;
  setEnabled: (on: boolean) => Promise<void>;
};

const MaintenanceContext = createContext<MaintenanceValue | null>(null);

export function MaintenanceProvider({ children }: { children: ReactNode }) {
  const [enabled, setEnabledState] = useState(readMaintenanceCache);
  const [ready, setReady] = useState(false);
  const [saving, setSaving] = useState(false);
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
      void fetchMaintenance().then(apply);
    }, 2000);

    return () => {
      cancelled = true;
      window.clearInterval(poll);
      unsubRt();
      unsubBrowser();
    };
  }, []);

  const setEnabled = async (on: boolean) => {
    setSaving(true);
    setError(null);
    setEnabledState(on);
    writeMaintenanceCache(on);
    await publishOpsFlag('maintenance', on);
    try {
      await saveMaintenance(on);
      await publishOpsFlag('maintenance', on);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Saved locally; DB sync failed (others still get realtime broadcast)');
    } finally {
      setSaving(false);
    }
  };

  return (
    <MaintenanceContext.Provider value={{ enabled, ready, saving, error, setEnabled }}>
      {children}
    </MaintenanceContext.Provider>
  );
}

export function useMaintenance() {
  const ctx = useContext(MaintenanceContext);
  if (!ctx) throw new Error('useMaintenance must be used within MaintenanceProvider');
  return ctx;
}
