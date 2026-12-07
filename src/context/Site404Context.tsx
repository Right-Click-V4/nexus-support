/* realtime-site404-v3-broadcast */
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { fetchSite404, readSite404Cache, saveSite404, writeSite404Cache } from '../lib/site404';
import { listenBrowserOpsFlags, publishOpsFlag, subscribeOpsFlags } from '../lib/opsFlagsBroadcast';

type Site404Value = {
  enabled: boolean;
  ready: boolean;
  saving: boolean;
  error: string | null;
  setEnabled: (on: boolean) => Promise<void>;
};

const Site404Context = createContext<Site404Value | null>(null);

export function Site404Provider({ children }: { children: ReactNode }) {
  const [enabled, setEnabledState] = useState(readSite404Cache);
  const [ready, setReady] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    const apply = (on: boolean) => {
      if (cancelled) return;
      setEnabledState(on);
      writeSite404Cache(on);
    };

    const readyTimer = window.setTimeout(() => {
      if (!cancelled) setReady(true);
    }, 1500);

    fetchSite404()
      .then(apply)
      .finally(() => {
        window.clearTimeout(readyTimer);
        if (!cancelled) setReady(true);
      });

    const unsubRt = subscribeOpsFlags((ev) => {
      if (ev.kind === 'site404') apply(ev.on);
    });
    const unsubBrowser = listenBrowserOpsFlags((ev) => {
      if (ev.kind === 'site404') apply(ev.on);
    });

    const poll = window.setInterval(() => {
      void fetchSite404().then(apply);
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
    writeSite404Cache(on);
    await publishOpsFlag('site404', on);
    try {
      await saveSite404(on);
      await publishOpsFlag('site404', on);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Saved locally; DB sync failed (others still get realtime broadcast)');
    } finally {
      setSaving(false);
    }
  };

  return (
    <Site404Context.Provider value={{ enabled, ready, saving, error, setEnabled }}>
      {children}
    </Site404Context.Provider>
  );
}

export function useSite404() {
  const ctx = useContext(Site404Context);
  if (!ctx) {
    return {
      enabled: false,
      ready: true,
      saving: false,
      error: null,
      setEnabled: async () => {},
    };
  }
  return ctx;
}
