import { afterEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { useApiHealth } from './useApiHealth';

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('useApiHealth', () => {
  it('reports what /health answered', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({ status: 'healthy', database_connected: true }),
      }),
    );

    const { result } = renderHook(() => useApiHealth());

    expect(result.current.status).toBe('checking');
    await waitFor(() => expect(result.current.status).toBe('healthy'));
    expect(result.current.database).toBe(true);
  });

  it('says the API is unreachable rather than pretending it is connected', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('connection refused')));

    const { result } = renderHook(() => useApiHealth());

    await waitFor(() => expect(result.current.status).toBe('offline'));
    expect(result.current.database).toBeNull();
  });
});
