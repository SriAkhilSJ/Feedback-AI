import axios from 'axios';
import { supabase } from './supabaseClient';

// The base URL is the API host plus /api. A trailing slash here produces double
// slashes on every route, so it is normalised once, here.
const configuredBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';
const API_BASE_URL = configuredBaseUrl.replace(/\/+$/, '');

//: C1's SPA-to-API ceiling. A report download is the one call allowed longer,
//: and it passes its own value rather than this one.
export const DEFAULT_TIMEOUT_MS = 30000;
export const REPORT_TIMEOUT_MS = 60000;

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: DEFAULT_TIMEOUT_MS,
  headers: { 'Content-Type': 'application/json' },
});

/**
 * The one error the screens ever see: the API's own sentence, or a fallback that
 * names the action and the status. A screen never parses a response shape twice.
 */
export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    // The screens written before this client read `err.response.data.detail.message`,
    // and they still do. One shape, one place: the envelope is attached here so no
    // screen has to branch on which kind of error it caught.
    this.response = { status, data: { detail: { message } } };
  }
}

export function describeFailure(action, status) {
  return status === 0 || status === undefined
    ? `${action} failed. Check your connection and try again.`
    : `${action} failed (${status}). Try again.`;
}

function toApiError(error, action) {
  const status = error?.response?.status;
  const body = error?.response?.data?.detail;
  const message =
    (body && typeof body === 'object' && body.message) ||
    (typeof body === 'string' ? body : null) ||
    (error?.code === 'ECONNABORTED'
      ? 'That took too long. Try again.'
      : describeFailure(action, status));
  return new ApiError(status ?? 0, message);
}

/**
 * The bearer comes from the Supabase client's own session — never from a key this
 * code wrote (NFR13.7). The workspace comes from the session the person chose.
 */
api.interceptors.request.use(async (config) => {
  const { data } = await supabase.auth.getSession();
  const token = data?.session?.access_token;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  const workspaceId = config.workspaceId || localStorage.getItem('active_workspace_id');
  if (workspaceId) config.headers['X-Workspace-Id'] = workspaceId;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => Promise.reject(toApiError(error, error?.config?.action || 'That request')),
);

/** Every call goes through here, so every failure is one shape. */
async function call(action, request) {
  try {
    const response = await request();
    return response;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    throw toApiError(error, action);
  }
}

export const authApi = {
  getMe: () => call('load your account', () => api.get('/auth/me')),
};

export const workspaceApi = {
  list: () => call('load your workspaces', () => api.get('/workspaces')),
  create: (data) => call('create the workspace', () => api.post('/workspaces', data)),
  remove: (workspaceId, slug) =>
    call('delete the workspace', () =>
      api.delete(`/workspaces/${workspaceId}`, { params: { confirm: slug } }),
    ),
};

export const runApi = {
  start: (formData) =>
    call('start the analysis', () =>
      api.post('/feedback/run', formData, { headers: { 'Content-Type': 'multipart/form-data' } }),
    ),
  get: (runId) => call('load the run', () => api.get(`/feedback/runs/${runId}`)),
  listRecords: (params) => call('load feedback', () => api.get('/feedback', { params })),
};

export const dashboardApi = {
  get: () => call('load the dashboard', () => api.get('/dashboard')),
};

export const feedbackApi = {
  list: (params) => call('load feedback', () => api.get('/feedback', { params })),
};

export const memberApi = {
  list: (workspaceId) => call('load the team', () => api.get(`/workspaces/${workspaceId}/members`)),
  changeRole: (workspaceId, memberId, role) =>
    call('save the role', () => api.patch(`/workspaces/${workspaceId}/members/${memberId}`, { role })),
  remove: (workspaceId, memberId) =>
    call('remove the member', () => api.delete(`/workspaces/${workspaceId}/members/${memberId}`)),
  leave: (workspaceId) =>
    call('leave the workspace', () => api.delete(`/workspaces/${workspaceId}/members/me`)),
};

/** The server's filename, never one the client composed (NFR13.12). */
export function filenameFromDisposition(header, fallback = 'report') {
  if (!header) return fallback;
  const match = /filename="?([^";]+)"?/i.exec(header);
  return match ? match[1] : fallback;
}

export const reportApi = {
  download: async (format) => {
    const response = await api.get(`/reports/${format}`, {
      responseType: 'blob',
      timeout: REPORT_TIMEOUT_MS,
    });
    const name = filenameFromDisposition(
      response.headers['content-disposition'],
      `report.${format}`,
    );
    return { blob: response.data, name };
  },
};

export default api;
