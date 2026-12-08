/**
 * Remap known high-frequency setInterval delays so legacy 2s/3s/4s/5s polls
 * cannot burn Supabase egress. Also force a hard floor and pause-friendly defaults.
 */
export function installPollThrottle() {
  const w = window as Window & { __nexusPollThrottle?: boolean };
  if (w.__nexusPollThrottle) return;
  w.__nexusPollThrottle = true;

  const original = window.setInterval.bind(window);

  const remap: Record<number, number> = {
    500: 15_000,
    700: 15_000,
    1000: 30_000,
    2000: 180_000,
    2500: 180_000,
    3000: 300_000,
    4000: 180_000,
    5000: 120_000,
    8000: 90_000,
    10000: 90_000,
    15000: 120_000,
    30000: 180_000,
  };

  window.setInterval = ((handler: TimerHandler, timeout?: number, ...args: unknown[]) => {
    let ms = typeof timeout === 'number' ? timeout : 0;
    if (remap[ms] != null) ms = remap[ms];
    // Hard floor: nothing under 15s unless explicitly 0
    if (ms > 0 && ms < 15_000) ms = 30_000;
    return original(handler, ms, ...args);
  }) as typeof window.setInterval;
}
