import React from 'react';
import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import StateBlock from './StateBlock';

describe('StateBlock', () => {
  it('renders exactly one state marker', () => {
    const { container } = render(
      <StateBlock state="loading" loadingLabel="Loading the dashboard…" />,
    );
    expect(container.querySelectorAll('[data-state]')).toHaveLength(1);
    expect(container.querySelector('[data-state]')).toHaveAttribute('data-state', 'loading');
    expect(screen.getByText('Loading the dashboard…')).toBeInTheDocument();
  });

  it('renders the API sentence for an error, and a Retry when one is offered', () => {
    const onRetry = vi.fn();
    render(
      <StateBlock state="error" error={{ message: 'delete the workspace failed (503). Try again.' }} onRetry={onRetry} />,
    );
    expect(screen.getByRole('alert')).toHaveTextContent('delete the workspace failed (503)');
    screen.getByRole('button', { name: 'Retry' }).click();
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it('renders the empty sentence and never a table', () => {
    const { container } = render(<StateBlock state="empty" emptyMessage="No feedback yet." />);
    expect(screen.getByText('No feedback yet.')).toBeInTheDocument();
    expect(container.querySelector('table')).toBeNull();
  });

  it('treats running as its own state, with the caller content and no spinner', () => {
    const { container } = render(
      <StateBlock state="running">
        <p>Analysing…</p>
      </StateBlock>,
    );
    expect(container.querySelector('[data-state="running"]')).not.toBeNull();
    expect(container.querySelector('[role="status"]')).toBeNull();
  });
});
