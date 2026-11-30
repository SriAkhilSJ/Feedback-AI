import React from 'react';
import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { act, renderHook } from '@testing-library/react';
import Panel from './Panel';
import WindowedList from './WindowedList';
import { useResource } from '../hooks/useResource';

describe('Panel', () => {
  it('renders its title, caption and content', () => {
    render(
      <Panel title="Trends" caption="since the previous run">
        <p>body</p>
      </Panel>,
    );
    expect(screen.getByRole('heading', { name: 'Trends' })).toBeInTheDocument();
    expect(screen.getByText('since the previous run')).toBeInTheDocument();
    expect(screen.getByText('body')).toBeInTheDocument();
  });
});

describe('WindowedList', () => {
  const items = Array.from({ length: 500 }, (_, index) => ({ id: index, title: `theme ${index}` }));

  it('renders a bounded slice of a long list, not every row', () => {
    const { container } = render(
      <WindowedList
        items={items}
        label="Themes"
        renderRow={(item) => <span>{item.title}</span>}
      />,
    );
    expect(container.querySelectorAll('[role="listitem"]').length).toBeLessThan(80);
    expect(screen.getByRole('list')).toHaveAttribute('aria-rowcount', '500');
  });

  it('renders nothing for an empty list', () => {
    const { container } = render(<WindowedList items={[]} label="Themes" renderRow={() => null} />);
    expect(container.querySelector('[role="list"]')).toBeNull();
  });
});

describe('useResource', () => {
  it('returns one state and a retry', async () => {
    let calls = 0;
    const fetcher = async () => {
      calls += 1;
      return { value: calls };
    };

    const { result } = renderHook(() => useResource(fetcher, { select: (data) => data }));

    expect(result.current.state).toBe('loading');
    await act(async () => {
      await Promise.resolve();
    });
    expect(result.current.state).toBe('populated');
    expect(result.current.payload.value).toBe(1);

    await act(async () => {
      result.current.retry();
      await Promise.resolve();
    });
    expect(result.current.payload.value).toBe(2);
  });

  it('lands on the error state with the API sentence', async () => {
    const fetcher = async () => {
      throw { message: 'load the dashboard failed (503). Try again.', status: 503 };
    };
    const { result } = renderHook(() => useResource(fetcher));

    await act(async () => {
      await Promise.resolve();
    });
    expect(result.current.state).toBe('error');
    expect(result.current.error.message).toContain('503');
  });
});
