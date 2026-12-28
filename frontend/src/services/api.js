import axios from 'axios';

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.trim() || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 25000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const getApiBaseUrl = () => API_BASE_URL;

// System & Dashboard
export const fetchHealth = async () => {
  const { data } = await api.get('/health');
  return data;
};

export const fetchSystemStatus = async () => {
  const { data } = await api.get('/status');
  return data;
};

export const fetchDashboardStats = async () => {
  const { data } = await api.get('/dashboard/stats');
  return data;
};

export const fetchAIConfig = async () => {
  const { data } = await api.get('/config');
  return data;
};

export const updateAIConfig = async (payload) => {
  const { data } = await api.post('/config', payload);
  return data;
};

// Incidents
export const fetchIncidents = async (params = {}) => {
  const { data } = await api.get('/incidents', { params });
  return data;
};

export const fetchIncidentById = async (id) => {
  const { data } = await api.get(`/incidents/${id}`);
  return data;
};

export const createIncident = async (payload) => {
  const { data } = await api.post('/incidents', payload);
  return data;
};

export const updateIncidentStatus = async (id, status) => {
  const { data } = await api.patch(`/incidents/${id}/status`, { status });
  return data;
};

export const deleteIncident = async (id) => {
  const { data } = await api.delete(`/incidents/${id}`);
  return data;
};

// Log Upload
export const uploadLogFile = async (file) => {
  const formData = new FormData();
  formData.append('file', file);
  const { data } = await api.post('/upload-log', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
};

// Local LangGraph Level 1 + Level 2 Agent Trigger (6 sequential Gemini calls)
export const investigateIncident = async (id) => {
  const { data } = await api.post(`/investigate/${id}`, undefined, {
    timeout: 180000,
  });
  return data;
};

// Reports
export const fetchReports = async (params = {}) => {
  const { data } = await api.get('/reports', { params });
  return data;
};

export const fetchReportById = async (id) => {
  const { data } = await api.get(`/reports/${id}`);
  return data;
};

export const deleteReport = async (id) => {
  const { data } = await api.delete(`/reports/${id}`);
  return data;
};

// Recommendations & Human-in-the-Loop Decisions
export const fetchRecommendations = async () => {
  const { data } = await api.get('/recommendations');
  return data;
};

export const fetchRecommendationById = async (reportId) => {
  const { data } = await api.get(`/recommendations/${reportId}`);
  return data;
};

export const generateRecommendations = async (reportId) => {
  const { data } = await api.post(`/recommendations/${reportId}/generate`, undefined, {
    timeout: 180000,
  });
  return data;
};

export const submitRecommendationDecision = async (reportId, decision, note = '') => {
  const { data } = await api.post(`/recommendations/${reportId}/decision`, {
    decision,
    note,
  });
  return data;
};

export default api;
