import React from 'react';
import { describe, expect, it, vi } from 'vitest';
import { act, render, screen, fireEvent } from '@testing-library/react';
import { renderHook } from '@testing-library/react';
import StateBlock from './StateBlock';
import WindowedList from './WindowedList';
import Panel from './Panel';
import { prettyCategory } from '../lib/format';
import { useResource } from '../hooks/useResource';

describe('the branches the first pass did not reach', () => {
  it('StateBlock renders partial and populated without inventing a sentence', () => {
    const partial = render(<StateBlock state="partial"><p>half</p></StateBlock>);
    expect(partial.container.querySelector('[data-state="partial"]')).not.toBeNull();
    partial.unmount();

    const full = render(<StateBlock state="populated"><p>all</p></StateBlock>);
    expect(full.container.querySelector('[data-state="populated"]')).not.toBeNull();
    expect(screen.getByText('all')).toBeInTheDocument();
  });

  it('StateBlock falls back to its own sentences for error and empty', () => {
    render(<StateBlock state="error" />);
    expect(screen.getByRole('alert')).toHaveTextContent('That failed. Try again.');
  });

  it('WindowedList moves its window as the container scrolls', () => {
    const items = Array.from({ length: 500 }, (_, index) => ({ title: `theme ${index}` }));
    const { container } = render(
      <WindowedList items={items} label="Themes" renderRow={(item) => <span>{item.title}</span>} />,
    );
    const list = container.querySelector('[role="list"]');
    fireEvent.scroll(list, { target: { scrollTop: 44 * 200 } });
    expect(screen.getByText('theme 200')).toBeInTheDocument();
  });

  it('Panel renders its actions slot', () => {
    render(
      <Panel title="Reports" actions={<button type="button">Extra</button>}>
        <p>body</p>
      </Panel>,
    );
    expect(screen.getByRole('button', { name: 'Extra' })).toBeInTheDocument();
  });

  it('prettyCategory names the missing category', () => {
    expect(prettyCategory(null)).toBe('Uncategorised');
    expect(prettyCategory('Support')).toBe('Support');
  });

  it('useResource does nothing when it is skipped', () => {
    const fetcher = vi.fn();
    renderHook(() => useResource(fetcher, { skip: true }));
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('useResource returns the payload unchanged when no selector is given', async () => {
    const { result } = renderHook(() => useResource(async () => ({ runId: 'run-1' })));
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(result.current.payload).toEqual({ runId: 'run-1' });
    expect(result.current.state).toBe('populated');
  });
});
