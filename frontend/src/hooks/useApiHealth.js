import { useEffect, useState } from 'react';

/**
 * The API's own answer, which is the only thing worth showing as a status.
 *
 * A free host sleeps when nobody asks for a while, so the first request of a
 * session can take a minute — and the old version probed once, gave up, and said
 * "API unreachable" for the rest of the session even after the API had woken.
 * This one retries with a growing wait, calls the first failures "waking", keeps
 * checking once a minute, and re-checks when the person returns to the tab.
 */

const RETRY_DELAYS_MS = [1500, 4000, 8000, 15000, 30000];
const RECHECK_MS = 60000;
const PROBE_TIMEOUT_MS = 20000;

function baseUrl() {
  return (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api').replace(/\/api\/?$/, '');
}

async function probe() {
  const response = await fetch(`${baseUrl()}/health`, {
    cache: 'no-store',
    signal:
      typeof AbortSignal !== 'undefined' && AbortSignal.timeout
        ? AbortSignal.timeout(PROBE_TIMEOUT_MS)
        : undefined,
  });
  const body = await response.json().catch(() => ({}));
  return {
    status: response.ok ? 'healthy' : 'degraded',
    database: body?.database_connected ?? null,
  };
}

export function useApiHealth() {
  const [state, setState] = useState({ status: 'checking', database: null });

  useEffect(() => {
    let alive = true;
    let timer;
    let failures = 0;

    const schedule = (delay) => {
      clearTimeout(timer);
      timer = setTimeout(run, delay);
    };

    const run = async () => {
      let nextDelay;
      try {
        const next = await probe();
        if (!alive) return;
        setState(next);
        failures = 0;
        nextDelay = RECHECK_MS;
      } catch {
        if (!alive) return;
        failures += 1;
        const exhausted = failures > RETRY_DELAYS_MS.length;
        setState({ status: exhausted ? 'offline' : 'waking', database: null });
        nextDelay = exhausted
          ? RECHECK_MS
          : RETRY_DELAYS_MS[Math.min(failures - 1, RETRY_DELAYS_MS.length - 1)];
      }
      if (alive) schedule(nextDelay);
    };

    run();

    // Returning to the tab is the moment a sleeping host is most likely awake.
    const onVisible = () => {
      if (document.visibilityState !== 'visible') return;
      failures = 0;
      clearTimeout(timer);
      setState((current) => (current.status === 'healthy' ? current : { status: 'checking', database: null }));
      run();
    };
    document.addEventListener('visibilitychange', onVisible);

    return () => {
      alive = false;
      clearTimeout(timer);
      document.removeEventListener('visibilitychange', onVisible);
    };
  }, []);

  return state;
}
