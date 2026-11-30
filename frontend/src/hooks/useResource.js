import { useCallback, useEffect, useRef, useState } from 'react';
import { stateFor } from '../lib/screenState';

/**
 * One fetch, one state value, one Retry (NFR13.16, NFR13.19).
 *
 * A screen cannot forget a state, because this hook returns exactly one and
 * `StateBlock` renders exactly one. `select` turns the payload into the value the
 * screen wants and decides whether it is empty — the two things a screen would
 * otherwise each invent.
 */
export function useResource(fetcher, { select, deps = [], skip = false, action = 'load this screen' } = {}) {
  const [payload, setPayload] = useState(null);
  const [error, setError] = useState(null);
  const [pending, setPending] = useState(!skip);
  const [attempt, setAttempt] = useState(0);
  const alive = useRef(true);

  const stableSelect = useRef(select);
  stableSelect.current = select;

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  const run = useCallback(async () => {
    if (skip) return;
    setPending(true);
    setError(null);
    try {
      const data = await fetcher();
      if (!alive.current) return;
      const value = stableSelect.current ? stableSelect.current(data) : data;
      setPayload(value);
    } catch (caught) {
      if (!alive.current) return;
      setError({ message: caught.message, status: caught.status ?? 0, action });
      setPayload(null);
    } finally {
      if (alive.current) setPending(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [attempt, skip, action, ...deps]);

  useEffect(() => {
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [run]);

  const isEmpty =
    payload !== null &&
    (Array.isArray(payload) ? payload.length === 0 : payload.empty === true);

  return {
    payload,
    error,
    pending,
    retry: () => setAttempt((value) => value + 1),
    state: stateFor({ pending, error, empty: isEmpty }),
  };
}

export default useResource;
