import { useEffect, useState } from 'react';

/**
 * The API's own answer, which is the only thing worth showing as a status.
 * Two surfaces display it (the navbar pill and the sidebar footer); before this
 * hook the sidebar simply said "Connected" whatever the API answered.
 */
export function useApiHealth() {
  const [state, setState] = useState({ status: 'checking', database: null });

  useEffect(() => {
    let alive = true;
    const base = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api').replace(
      /\/api\/?$/,
      '',
    );
    fetch(`${base}/health`, { cache: 'no-store' })
      .then(async (response) => {
        const body = await response.json().catch(() => ({}));
        if (!alive) return;
        setState({
          status: response.ok ? 'healthy' : 'degraded',
          database: body?.database_connected ?? null,
        });
      })
      .catch(() => alive && setState({ status: 'offline', database: null }));
    return () => {
      alive = false;
    };
  }, []);

  return state;
}
