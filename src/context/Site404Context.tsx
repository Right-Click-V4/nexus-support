/* site404-context-v1 */
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { fetchSite404, writeSite404Cache } from '../lib/site404';
import { listenBrowserOpsFlags, publishOpsFlag, subscribeOpsFlags } from '../lib/opsFlagsBroadcast';

interface Ctx {
  enabled: boolean;
  ready: boolean;
  error: string | null;
  setEnabled: (on: boolean) => Promise<void>;
}

const Site404Context = createContext<Ctx | null>(null);

export function Site404Provider({ children }: { children: ReactNode }) {
  const [enabled, setEnabledState] = useState(false);
  const [ready, setReady] = useState(false);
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
      if (document.visibilityState !== 'visible') return;
      void fetchSite404().then(apply);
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
    writeSite404Cache(on);
    try {
      publishOpsFlag({ kind: 'site404', on });
    } catch {
      /* ignore */
    }
  };

  return (
    <Site404Context.Provider value={{ enabled, ready, error, setEnabled }}>
      {children}
    </Site404Context.Provider>
  );
}

export function useSite404() {
  const ctx = useContext(Site404Context);
  if (!ctx) throw new Error('useSite404 outside provider');
  return ctx;
}
