import React, { useEffect, useState } from 'react';
import Panel from '../components/Panel';
import StateBlock from '../components/StateBlock';
import WindowedList from '../components/WindowedList';
import ErrorBoundary from '../components/ErrorBoundary';
import { dashboardApi, runApi } from '../services/api';
import { stateFromDashboard } from '../lib/screenState';
import { formatFigure, directionLabel } from '../lib/format';

const POLL_MS = 5000;
//: The key `UploadDatasets` writes when it starts a run, so the dashboard knows which
//: run it is waiting for. Cleared when the run reaches a terminal state.
const ACTIVE_RUN_KEY = 'active_run_id';
//: The states a run can be in. Anything else is still running.
const TERMINAL_STATES = ['completed', 'failed', 'completed_no_usable_records'];

function Metric({ label, value, note = null, tone = null }) {
  // The colour is the meaning: a negative NPS is not the same fact as a positive one.
  const valueTone = tone === 'pos' ? 't-pos' : tone === 'neg' ? 't-neg' : 't-ink';
  const surface =
    tone === 'pos'
      ? 'border-l-2 border-l-[color:var(--positive)] bg-[color:var(--badge-pos-bg)]'
      : tone === 'neg'
        ? 'border-l-2 border-l-[color:var(--negative)] bg-[color:var(--badge-neg-bg)]'
        : 'bg-surface';
  return (
    <div className={`rounded-lg border border-line px-3.5 py-3 ${surface}`}>
      <p className="t-muted text-[10px] font-semibold uppercase tracking-[0.12em]">{label}</p>
      <p className={`font-display mt-1.5 text-2xl font-semibold tabular-nums tracking-tight ${valueTone}`}>
        {value}
      </p>
      {note ? <p className="t-muted mt-1 text-[10px] leading-tight">{note}</p> : null}
    </div>
  );
}

function ThemeList({ items, label, tone = 'pos' }) {
  const edge = tone === 'neg' ? 'border-l-2 border-l-[color:var(--negative)]' : 'border-l-2 border-l-[color:var(--positive)]';
  const chip =
    tone === 'neg'
      ? 'chip-neg'
      : 'chip-pos';
  return (
    <WindowedList
      items={items}
      label={label}
      renderRow={(theme, index) => (
        <div className={`flex h-full items-center justify-between gap-3 border-b border-line px-2 text-sm ${edge}`}>
          <span className="flex min-w-0 items-center gap-2.5">
            <span className={`grid h-5 w-5 shrink-0 place-items-center rounded-full text-[10px] font-bold tabular-nums ${chip}`}>
              {index + 1}
            </span>
            <span className="t-ink truncate font-medium">{theme.title}</span>
          </span>
          <span className="t-muted shrink-0 tabular-nums text-xs">
            {theme.mentionCount} mentions · {formatFigure(theme.meanIntensity, { places: 2 })}
          </span>
        </div>
      )}
    />
  );
}

export default function Dashboard() {
  const [payload, setPayload] = useState(null);
  const [error, setError] = useState(null);
  const [pending, setPending] = useState(true);
  const [runId, setRunId] = useState(() => localStorage.getItem(ACTIVE_RUN_KEY));
  const [stage, setStage] = useState(null);
  const [elapsed, setElapsed] = useState(0);

  const load = React.useCallback(async () => {
    try {
      setPending(true);
      setError(null);
      setPayload((await dashboardApi.get()).data);
    } catch (caught) {
      setError(caught);
      setPayload(null);
    } finally {
      setPending(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // While a run is in flight the progress is polled and the results are hidden
  // (BR12.13/14). The first check is the one that matters: a run id left in storage by
  // an earlier session must not leave the screen saying "Analysing" for ever, so a run
  // that cannot be read — or is already finished — clears the key and shows the results.
  // The payload names the last completed run. If that is the run this screen is
  // waiting on, it has finished: the poll lost the answer (a cold host, a proxy),
  // so believe the payload instead of saying "Analysing" for ever.
  useEffect(() => {
    if (!runId || !payload) return;
    if (payload.runId === runId && payload.finishedAt) {
      localStorage.removeItem(ACTIVE_RUN_KEY);
      setRunId(null);
    }
  }, [payload, runId]);

  useEffect(() => {
    if (!runId) return undefined;
    let cancelled = false;
    let failures = 0;
    const startedAt = Date.now();

    const check = async (first) => {
      try {
        const { data: status } = await runApi.get(runId);
        if (cancelled) return;
        if (!status?.state || TERMINAL_STATES.includes(status.state)) {
          localStorage.removeItem(ACTIVE_RUN_KEY);
          setRunId(null);
          load();
          return;
        }
        failures = 0;
        setStage(status.stage || status.state);
        setElapsed(Math.round((Date.now() - startedAt) / 1000));
        if (Date.now() - startedAt > 10 * 60 * 1000) {
          // Ten minutes is longer than any analysis this product runs. A row that
          // says otherwise is stuck, and hiding the results for it is a lie.
          localStorage.removeItem(ACTIVE_RUN_KEY);
          setRunId(null);
          load();
        }
      } catch (caught) {
        if (cancelled) return;
        failures += 1;
        // A 404 means the run is gone, and a first failure means we never really
        // saw it running. Three in a row means we cannot read progress at all.
        if (first || caught?.status === 404 || failures >= 3) {
          localStorage.removeItem(ACTIVE_RUN_KEY);
          setRunId(null);
          setStage(null);
          load();
        }
      }
    };

    check(true);
    const timer = setInterval(() => check(false), POLL_MS);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [runId, load]);

  const running = Boolean(runId);
  const state = stateFromDashboard(payload, { pending, error, running });
  const metrics = payload?.metrics || {};

  return (
    <div className="space-y-4">
      <h1 className="t-ink text-lg font-semibold">Overview</h1>
      {running ? (
        <div
          className="t-accent rounded-md border border-line px-3 py-2 text-xs font-medium"
          role="status"
          aria-live="polite"
        >
          A new analysis is running{stage ? ` (${stage})` : ''}. These numbers will appear when it
          finishes.{' '}
          {elapsed >= 60 ? `It has been ${Math.floor(elapsed / 60)} min ${elapsed % 60}s.` : ''}
        </div>
      ) : null}

      {!running && payload?.counts && Number(payload.counts.rowsImported) === 0 && Number(payload.counts.duplicatesSkipped) > 0 ? (
        <div
          className="t-muted rounded-md border border-line px-3 py-2 text-xs"
          role="status"
        >
          This run imported <strong>no new rows</strong>: all {payload.counts.duplicatesSkipped} row(s)
          were already in the workspace. The figures below are the whole workspace, not this file.
          Upload a file whose text is new to see its own report.
        </div>
      ) : null}

      <StateBlock
        state={state}
        error={error}
        onRetry={load}
        loadingLabel="Loading the dashboard…"
        emptyMessage="Run analysis to see results."
        emptyAction={
          <a
            href="/dashboard/upload"
            className="rounded-md bg-brand-600 px-3 py-1.5 text-xs text-white hover:bg-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-400"
          >
            Choose a folder and run analysis
          </a>
        }
      >
        {state === 'running' ? (
          <p className="t-muted text-xs">Analysing…</p>
        ) : (
          <div className="grid gap-5 lg:grid-cols-2">
            <Panel
              eyebrow="This run"
              title="Satisfaction"
              caption="Sentiment-derived, not a surveyed rating — nothing here is a survey response."
            >
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <Metric
                  label="CSAT"
                  value={formatFigure(metrics.csat, { unit: '%', places: 1 })}
                  note="sentiment-derived proxy"
                  tone={metrics.csat == null ? null : 'pos'}
                />
                <Metric
                  label="NPS"
                  value={formatFigure(metrics.nps, { places: 1 })}
                  note="sentiment-derived proxy"
                  tone={metrics.nps == null ? null : metrics.nps >= 0 ? 'pos' : 'neg'}
                />
                <Metric
                  label="Sentiment"
                  value={formatFigure(metrics.sentiment, { places: 3 })}
                  tone={
                    metrics.sentiment == null
                      ? null
                      : metrics.sentiment > 0.05
                        ? 'pos'
                        : metrics.sentiment < -0.05
                          ? 'neg'
                          : null
                  }
                />
                <Metric label="Analysed" value={formatFigure(metrics.records)} />
              </div>
            </Panel>

            <Panel eyebrow="Praise" eyebrowTone="pos" title="What customers loved" minHeight="min-h-[12rem]">
              <ErrorBoundary>
                <ThemeList items={payload?.loved || []} label="Themes customers loved" tone="pos" />
              </ErrorBoundary>
            </Panel>

            <Panel eyebrow="Complaints" eyebrowTone="neg" title="What customers complained about" minHeight="min-h-[12rem]">
              <ErrorBoundary>
                <ThemeList items={payload?.complained || []} label="Themes customers complained about" tone="neg" />
              </ErrorBoundary>
            </Panel>

            <Panel eyebrow="Next steps" title="Recommended actions">
              <ErrorBoundary>
                {(payload?.recommendations || []).length === 0 ? (
                  <p className="t-muted text-xs">No complaints in this run, so nothing to act on.</p>
                ) : (
                  <div
                    role="list"
                    aria-label="Recommended actions"
                    className="max-h-[28rem] overflow-y-auto focus:outline-none focus:ring-2 focus:ring-brand-500"
                    tabIndex={0}
                  >
                    {(payload?.recommendations || []).map((item) => (
                      // A plain list, not WindowedList: these rows hold two lines and
                      // wrap on a phone, so a fixed 44 px window made each row collide
                      // with the next row's border. There are only a handful of them.
                      <div
                        key={item.themeId}
                        role="listitem"
                        className="border-b border-slate-100 px-1 py-2 last:border-b-0 dark:border-slate-800/60"
                      >
                        <p className="text-xs font-medium text-slate-800 dark:text-slate-200">
                          {item.action}
                        </p>
                        <p className="mt-1 text-[11px] text-slate-600 dark:text-slate-400">
                          {item.evidence}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </ErrorBoundary>
            </Panel>

            <Panel eyebrow="Movement" title="Trends since the previous run">
              <ErrorBoundary>
                {payload?.previousRunId == null ? (
                  <p className="t-muted text-xs">
                    This is the first completed run, so there is nothing to compare.
                  </p>
                ) : (payload?.trends || []).length === 0 ? (
                  <p className="t-muted text-xs">
                    No theme changed frequency against the previous run.
                  </p>
                ) : (
                  <WindowedList
                    items={payload.trends}
                    label="Trends"
                    renderRow={(trend) => (
                      <div className="flex h-full items-center justify-between gap-3 border-b border-slate-100 px-1 text-sm dark:border-slate-800/60">
                        <span className="t-ink truncate font-medium">
                          {trend.themeLabel}
                        </span>
                        <span className={`shrink-0 tabular-nums text-xs ${trend.deltaPercent > 0 ? 't-pos' : trend.deltaPercent < 0 ? 't-neg' : 't-muted'}`}>
                          {formatFigure(trend.deltaPercent, { places: 1, signed: true, unit: '%' })} ·{' '}
                          {directionLabel(trend.direction)}
                        </span>
                      </div>
                    )}
                  />
                )}
              </ErrorBoundary>
            </Panel>
          </div>
        )}
      </StateBlock>
    </div>
  );
}
