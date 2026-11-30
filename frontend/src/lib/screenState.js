/**
 * The five states, computed once, before render (BR12.3, NFR13.16).
 *
 * `running` comes first on purpose: while a run is streaming the screen shows the
 * run and nothing else. A person must never read the previous run's figures as
 * this run's — that is the rule the person gave in U3 and the one an earlier
 * version of the design had backwards (BR12.14).
 */
export function stateFor({ running = false, pending = false, error = null, empty = false, partial = false } = {}) {
  if (running) return 'running';
  if (pending) return 'loading';
  if (error) return 'error';
  if (empty) return 'empty';
  if (partial) return 'partial';
  return 'populated';
}

/** A payload with no run has nothing to show; one with data is partial when a panel is bare. */
export function stateFromDashboard(payload, { running = false, pending = false, error = null } = {}) {
  if (running || pending || error) return stateFor({ running, pending, error });
  if (!payload || payload.runId == null) return 'empty';
  const panels = [payload.loved, payload.complained, payload.recommendations, payload.trends];
  const filled = panels.filter((panel) => Array.isArray(panel) && panel.length > 0).length;
  if (filled > 0 && filled < panels.length) return 'partial';
  return 'populated';
}
