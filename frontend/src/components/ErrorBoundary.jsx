import React from 'react';

/** A crash is contained: the shell survives, the panel does not (NFR13.23). */
export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { failed: false };
  }

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch(error) {
    // The type only: never the message, which can quote what the person was looking at.
    // eslint-disable-next-line no-console
    console.error(`[ui] panel failed (${error?.name || 'Error'})`);
  }

  render() {
    if (this.state.failed) {
      return (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-4 dark:border-rose-900/60 dark:bg-rose-950/40" role="alert">
          <p className="text-sm text-rose-800 dark:text-rose-200">This part of the page failed to render.</p>
          <button
            type="button"
            onClick={() => window.location.reload()}
            className="mt-2 rounded-md border border-rose-300 px-3 py-1.5 text-xs text-rose-800 focus:outline-none focus:ring-2 focus:ring-rose-500 dark:border-rose-800 dark:text-rose-100"
          >
            Reload
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
