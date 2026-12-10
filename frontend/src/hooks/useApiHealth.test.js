import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { useApiHealth } from './useApiHealth';

function healthOk() {
  return { ok: true, json: async () => ({ status: 'healthy', database_connected: true }) };
}

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe('useApiHealth', () => {
  it('reports what /health answered', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(healthOk()));

    const { result } = renderHook(() => useApiHealth());

    expect(result.current.status).toBe('checking');
    await act(async () => {
      await Promise.resolve();
    });
    expect(result.current.status).toBe('healthy');
    expect(result.current.database).toBe(true);
  });

  it('calls a first failure "waking" and recovers when the host answers', async () => {
    vi.useFakeTimers();
    const fetchMock = vi
      .fn()
      .mockRejectedValueOnce(new Error('connection refused'))
      .mockResolvedValue(healthOk());
    vi.stubGlobal('fetch', fetchMock);

    const { result } = renderHook(() => useApiHealth());

    // A free host that is asleep is not an API that is down.
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    expect(result.current.status).toBe('waking');

    await act(async () => {
      await vi.advanceTimersByTimeAsync(2000);
    });
    expect(result.current.status).toBe('healthy');
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it('says unreachable only after every retry failed', async () => {
    vi.useFakeTimers();
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('connection refused')));

    const { result } = renderHook(() => useApiHealth());

    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    expect(result.current.status).toBe('waking');

    // The whole retry ladder: 1.5 + 4 + 8 + 15 + 30 seconds, then give up.
    await act(async () => {
      await vi.advanceTimersByTimeAsync(60000);
    });
    expect(result.current.status).toBe('offline');
    expect(result.current.database).toBeNull();
  });
});
