import React from 'react';

/**
 * The five states, one sentence each (NFR13.16, NFR13.29).
 *
 * Exactly one marker renders, whatever combination a caller passes, because the
 * state is computed before this component is reached. A screen that shows two
 * states is a screen that lies about one of them.
 */
export default function StateBlock({
  state,
  children = null,
  emptyMessage = 'Nothing here yet.',
  emptyAction = null,
  error = null,
  onRetry = null,
  loadingLabel = 'Loading…',
  minHeight = 'min-h-[12rem]',
}) {
  const shell = `flex flex-col items-center justify-center gap-3 text-center px-4 py-8 ${minHeight}`;

  if (state === 'running') {
    return <div className={shell} data-state="running">{children}</div>;
  }

  if (state === 'loading') {
    return (
      <div className={shell} data-state="loading" role="status" aria-live="polite">
        <div className="h-6 w-6 animate-spin rounded-full border-2 border-brand-500 border-t-transparent" />
        <p className="t-muted text-xs">{loadingLabel}</p>
      </div>
    );
  }

  if (state === 'error') {
    return (
      <div className={shell} data-state="error" role="alert">
        <p className="t-neg text-sm">{error?.message || 'That failed. Try again.'}</p>
        {onRetry ? (
          <button
            type="button"
            onClick={onRetry}
            className="t-ink rounded-md border border-line px-3 py-1.5 text-xs font-medium hover:opacity-80 focus:outline-none focus:ring-2 focus:ring-brand-500"
          >
            Retry
          </button>
        ) : null}
      </div>
    );
  }

  if (state === 'empty') {
    return (
      <div className={shell} data-state="empty">
        <p className="t-muted text-sm">{emptyMessage}</p>
        {emptyAction}
      </div>
    );
  }

  if (state === 'partial') {
    return <div className={shell} data-state="partial">{children}</div>;
  }

  return <div data-state="populated">{children}</div>;
}
