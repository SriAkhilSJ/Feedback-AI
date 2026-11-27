import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Interceptor to attach Supabase JWT or local auth token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('supabase_auth_token') || localStorage.getItem('auth_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
}, (error) => Promise.reject(error));

// Auth & Workspaces API
export const authApi = {
  login: (data) => api.post('/auth/login', data),
  register: (data) => api.post('/auth/register', data),
  getMe: () => api.get('/auth/me'),
};

export const workspaceApi = {
  list: () => api.get('/workspaces'),
  create: (data) => api.post('/workspaces', data),
};

// Upload & Dataset API
export const uploadApi = {
  uploadFiles: (formData) => api.post('/upload/files', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
  getDatasets: (workspaceId) => api.get('/upload/datasets', { params: { workspace_id: workspaceId } }),
  mapColumns: (data) => api.post('/upload/column-mapping', data),
};

// Feedback Collection & Records
export const feedbackApi = {
  submit: (data) => api.post('/feedback', data),
  list: (params) => api.get('/feedback', { params }),
};

// Analysis & Dashboard Statistics
export const analysisApi = {
  getOverview: (workspaceId, params) => api.get('/analysis/overview', { params: { workspace_id: workspaceId, ...params } }),
  getCategories: (workspaceId, params) => api.get('/analysis/categories', { params: { workspace_id: workspaceId, ...params } }),
  getSentiments: (workspaceId, params) => api.get('/analysis/sentiments', { params: { workspace_id: workspaceId, ...params } }),
};

// Trends & Historical Comparisons
export const trendsApi = {
  getMonthly: (workspaceId) => api.get('/trends/monthly', { params: { workspace_id: workspaceId } }),
  compareDatasets: (workspaceId, datasetA, datasetB) => api.get('/trends/compare', {
    params: { workspace_id: workspaceId, dataset_a: datasetA, dataset_b: datasetB },
  }),
};

// Issues & Resolution Tracking
export const issuesApi = {
  list: (workspaceId, status) => api.get('/issues', { params: { workspace_id: workspaceId, status } }),
  update: (issueId, data) => api.patch(`/issues/${issueId}`, data),
};

// Recommendations Engine
export const recommendationsApi = {
  list: (workspaceId, status) => api.get('/recommendations', { params: { workspace_id: workspaceId, status } }),
  update: (recId, data) => api.patch(`/recommendations/${recId}`, data),
};

// AI Chatbot Assistant (RAG)
export const chatbotApi = {
  query: (data) => api.post('/chatbot/query', data),
  getConversations: (workspaceId) => api.get('/chatbot/conversations', { params: { workspace_id: workspaceId } }),
};

// Integrations (URL Crawlers, Webhooks, Embedded Forms)
export const integrationsApi = {
  list: (workspaceId) => api.get('/integrations', { params: { workspace_id: workspaceId } }),
  create: (data) => api.post('/integrations', data),
};

// Reports
export const reportsApi = {
  generate: (data) => api.post('/reports/generate', data),
};

export default api;
