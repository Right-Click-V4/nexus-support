import { supabase, isSupabaseConfigured } from './supabase';

/** Shared realtime channel for maintenance + site-404 flags (no table RLS needed). */
export const OPS_FLAGS_CHANNEL = 'nexus-ops-flags-v1';

export type OpsFlagEvent = {
  kind: 'maintenance' | 'site404';
  on: boolean;
  at: number;
};

type Handler = (ev: OpsFlagEvent) => void;

let channel: ReturnType<NonNullable<typeof supabase>['channel']> | null = null;
let handlers = new Set<Handler>();

function ensureChannel() {
  if (!isSupabaseConfigured || !supabase) return null;
  if (channel) return channel;
  channel = supabase.channel(OPS_FLAGS_CHANNEL, {
    config: { broadcast: { ack: false, self: true } },
  });
  channel.on('broadcast', { event: 'flag' }, ({ payload }) => {
    const p = payload as OpsFlagEvent;
    if (!p || (p.kind !== 'maintenance' && p.kind !== 'site404')) return;
    handlers.forEach((h) => {
      try { h(p); } catch { /* ignore */ }
    });
  });
  channel.subscribe((status) => {
    try { console.info('[NexusOps] ops-flags channel', status); } catch { /* ignore */ }
  });
  return channel;
}

export function subscribeOpsFlags(handler: Handler): () => void {
  handlers.add(handler);
  ensureChannel();
  return () => {
    handlers.delete(handler);
  };
}

export async function publishOpsFlag(kind: 'maintenance' | 'site404', on: boolean): Promise<void> {
  const ch = ensureChannel();
  const payload: OpsFlagEvent = { kind, on, at: Date.now() };
  try {
    const key = kind === 'maintenance' ? 'nexus-maintenance-on' : 'nexus-site-404-on';
    localStorage.setItem(key, on ? '1' : '0');
    localStorage.setItem(key + '-tick', String(Date.now()));
  } catch { /* ignore */ }
  try {
    const bc = new BroadcastChannel(OPS_FLAGS_CHANNEL);
    bc.postMessage(payload);
    bc.close();
  } catch { /* ignore */ }
  if (!ch) return;
  try {
    await ch.send({ type: 'broadcast', event: 'flag', payload });
  } catch (err) {
    try { console.warn('[NexusOps] publishOpsFlag failed', err); } catch { /* ignore */ }
  }
}

export function listenBrowserOpsFlags(handler: Handler): () => void {
  const onStorage = (e: StorageEvent) => {
    if (e.key === 'nexus-maintenance-on' && e.newValue != null) {
      handler({ kind: 'maintenance', on: e.newValue === '1', at: Date.now() });
    }
    if (e.key === 'nexus-site-404-on' && e.newValue != null) {
      handler({ kind: 'site404', on: e.newValue === '1', at: Date.now() });
    }
  };
  window.addEventListener('storage', onStorage);
  let bc: BroadcastChannel | null = null;
  try {
    bc = new BroadcastChannel(OPS_FLAGS_CHANNEL);
    bc.onmessage = (ev) => {
      const p = ev?.data as OpsFlagEvent;
      if (p && (p.kind === 'maintenance' || p.kind === 'site404')) handler(p);
    };
  } catch { /* ignore */ }
  return () => {
    window.removeEventListener('storage', onStorage);
    try { bc?.close(); } catch { /* ignore */ }
  };
}
