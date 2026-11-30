import { beforeEach, describe, expect, it, vi } from 'vitest';

const http = {
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  delete: vi.fn(),
  interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
};

vi.mock('axios', () => ({
  default: { create: () => http },
}));

vi.mock('./supabaseClient', () => ({
  supabase: { auth: { getSession: async () => ({ data: { session: { access_token: 't' } } }) } },
  isSupabaseConfigured: true,
}));

const api = await import('./api');

beforeEach(() => {
  Object.values(http).forEach((value) => value?.mockReset?.());
  http.get.mockResolvedValue({ data: { ok: true }, headers: {} });
  http.post.mockResolvedValue({ data: { ok: true } });
  http.patch.mockResolvedValue({ data: { ok: true } });
  http.delete.mockResolvedValue({ data: { ok: true } });
});

describe('the call wrappers', () => {
  it('return the axios response, so a consumer reads `.data`', async () => {
    await expect(api.authApi.getMe()).resolves.toMatchObject({ data: { ok: true } });
    await expect(api.dashboardApi.get()).resolves.toMatchObject({ data: { ok: true } });
    await expect(api.workspaceApi.list()).resolves.toMatchObject({ data: { ok: true } });
    await expect(api.memberApi.leave('ws-a')).resolves.toMatchObject({ data: { ok: true } });
  });

  it('send the delete confirmation as the query parameter U3 reads', async () => {
    await api.workspaceApi.remove('ws-a', 'alpha-coffee');
    expect(http.delete).toHaveBeenCalledWith('/workspaces/ws-a', { params: { confirm: 'alpha-coffee' } });
  });

  it('turn an API refusal into one error shape with the API sentence', async () => {
    http.get.mockRejectedValueOnce({ response: { status: 403, data: { detail: { message: 'Your role (member) may not export the records.' } } } });
    await expect(api.dashboardApi.get()).rejects.toMatchObject({
      name: 'ApiError',
      status: 403,
      message: 'Your role (member) may not export the records.',
    });
  });

  it('name the action and the status when the body carries no sentence', async () => {
    http.get.mockRejectedValueOnce({ response: { status: 503, data: {} } });
    await expect(api.dashboardApi.get()).rejects.toMatchObject({
      status: 503,
      message: 'load the dashboard failed (503). Try again.',
    });
  });
});

describe('the interceptors', () => {
  it('read the bearer from the Supabase session, never from a key this code wrote', async () => {
    const requestHandler = http.interceptors.request.use.mock.calls[0][0];
    const config = await requestHandler({ headers: {} });

    expect(config.headers.Authorization).toBe('Bearer t');
    expect(localStorage.getItem('supabase_auth_token')).toBeNull();
  });

  it('turn a failed response into the one error shape', async () => {
    const rejectHandler = http.interceptors.response.use.mock.calls[0][1];
    await expect(
      rejectHandler({ response: { status: 401, data: { detail: { message: 'Sign in to continue.' } } } }),
    ).rejects.toMatchObject({ status: 401, message: 'Sign in to continue.' });
  });
});

describe('reportApi', () => {
  it('downloads a blob and returns the server filename', async () => {
    http.get.mockResolvedValueOnce({
      data: new Blob(['%PDF']),
      headers: { 'content-disposition': 'attachment; filename="alpha-report-1a2b3c4d-2026-01-02.pdf"' },
    });

    const result = await api.reportApi.download('pdf');

    expect(http.get).toHaveBeenCalledWith('/reports/pdf', expect.objectContaining({ responseType: 'blob', timeout: 60000 }));
    expect(result.name).toBe('alpha-report-1a2b3c4d-2026-01-02.pdf');
  });

  it('falls back to a fixed name, never one the client composed', async () => {
    http.get.mockResolvedValueOnce({ data: new Blob(['x']), headers: {} });

    const result = await api.reportApi.download('csv');

    expect(result.name).toBe('report.csv');
  });
});
