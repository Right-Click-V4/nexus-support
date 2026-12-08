import { useEffect } from 'react';
import { usePlatform } from '../context/PlatformContext';
import { onAgentNotify } from '../lib/agentNotify';

/**
 * Keeps the bell in sync when notifyAgents writes or tables change.
 * Does NOT create notifications itself — TicketContext / agentNotify own that
 * (avoids duplicate "New ticket" rows).
 */
export default function NotificationEffects() {
  const { refreshPlatform } = usePlatform();

  useEffect(() => {
    return onAgentNotify(() => {
      void refreshPlatform();
    });
  }, [refreshPlatform]);

  useEffect(() => {
    // Full platform refresh is expensive — only while tab is visible, and rarely.
    // Realtime / onAgentNotify already push updates for new notifications.
    const id = window.setInterval(() => {
      if (document.visibilityState !== 'visible') return;
      void refreshPlatform();
    }, 300000);
    return () => window.clearInterval(id);
  }, [refreshPlatform]);

  return null;
}
