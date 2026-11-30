// One run, one open connection: the API pushes a progress frame every time the
// run row changes and closes the stream on a terminal state.
//
// This uses fetch and a stream reader rather than EventSource, because the API
// authenticates with an Authorization header and EventSource cannot send one.
// A browser that cannot stream is handled by the caller, which falls back to
// polling the same payload.

import { supabase } from './supabaseClient';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api').replace(
  /\/+$/,
  '',
);

async function authHeaders() {
  // The token comes from the Supabase client's own session — this code writes no key of
  // its own, and reading one it never wrote sent the stream out unauthenticated.
  const { data } = await supabase.auth.getSession();
  const token = data?.session?.access_token;
  const workspaceId = localStorage.getItem('active_workspace_id');
  const headers = { Accept: 'text/event-stream' };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (workspaceId) headers['X-Workspace-Id'] = workspaceId;
  return headers;
}

/**
 * Open the progress stream for one run.
 *
 * Returns a function that closes it.
 *
 * Callbacks:
 * - `onEvent(payload)` — one progress frame, always a run payload with a `state`.
 * - `onClose()` — the stream ended cleanly. That is *not* success: the server only
 *   closes after a terminal state, so a clean close with no terminal frame means
 *   the connection ended early (a proxy, the 30-minute cap) and the caller must
 *   fall back to reading the run.
 * - `onError(error)` — the stream could not be opened or broke mid-flight.
 */
export function openRunStream(runId, { onEvent, onClose, onError } = {}) {
  const controller = new AbortController();
  const url = `${API_BASE_URL}/feedback/runs/${runId}/stream`;

  const consume = async () => {
    const response = await fetch(url, {
      headers: await authHeaders(),
      signal: controller.signal,
    });

    if (response.status === 401 || response.status === 403) {
      throw Object.assign(new Error('The progress stream was refused.'), {
        status: response.status,
      });
    }
    if (!response.ok || !response.body) {
      throw new Error(`The progress stream answered ${response.status}.`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    const dispatch = (frame) => {
      const lines = frame.split('\n');
      // The event name matters: the server sends `event: error` frames whose
      // payload has no run state. Handing one to onEvent would leave the caller
      // holding a "live run" that can never end.
      const nameLine = lines.find((line) => line.startsWith('event:'));
      const dataLine = lines.find((line) => line.startsWith('data:'));
      if (!dataLine) {
        return;
      }
      const name = nameLine ? nameLine.slice(6).trim() : 'message';
      let payload;
      try {
        payload = JSON.parse(dataLine.slice(5).trim());
      } catch {
        return;
      }
      if (name === 'error') {
        onError?.(new Error(payload?.message || 'The progress stream reported an error.'));
        return;
      }
      onEvent?.(payload);
    };

    for (;;) {
      const { value, done } = await reader.read();
      if (done) {
        break;
      }
      buffer += decoder.decode(value, { stream: true });

      let boundary = buffer.indexOf('\n\n');
      while (boundary !== -1) {
        dispatch(buffer.slice(0, boundary));
        buffer = buffer.slice(boundary + 2);
        boundary = buffer.indexOf('\n\n');
      }
    }
    onClose?.();
  };

  consume().catch((error) => {
    if (error?.name === 'AbortError') {
      return;
    }
    onError?.(error);
  });

  return () => controller.abort();
}

export { API_BASE_URL };
