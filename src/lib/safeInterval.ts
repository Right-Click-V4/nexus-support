/**
 * Visibility-aware timers — pause work while the tab is hidden so
 * background tabs cannot burn CPU or Supabase egress.
 */
export function safeSetInterval(
  handler: () => void,
  ms: number,
  opts?: { runWhenHidden?: boolean },
): number {
  const runWhenHidden = opts?.runWhenHidden === true;
  const wrapped = () => {
    if (!runWhenHidden && typeof document !== 'undefined' && document.visibilityState !== 'visible') {
      return;
    }
    try {
      handler();
    } catch {
      /* ignore handler errors */
    }
  };
  return window.setInterval(wrapped, ms) as unknown as number;
}

/** Prefer this for one-shot delayed work that should not fire in a hidden tab. */
export function safeSetTimeout(
  handler: () => void,
  ms: number,
  opts?: { runWhenHidden?: boolean },
): number {
  const runWhenHidden = opts?.runWhenHidden === true;
  return window.setTimeout(() => {
    if (!runWhenHidden && typeof document !== 'undefined' && document.visibilityState !== 'visible') {
      return;
    }
    try {
      handler();
    } catch {
      /* ignore */
    }
  }, ms) as unknown as number;
}
