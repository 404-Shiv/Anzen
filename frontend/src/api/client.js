/**
 * ANZEN API Client
 * ================
 * Axios-based HTTP client for communicating with the FastAPI backend.
 * All API calls go through the Vite proxy (/api → localhost:8000).
 */

import axios from 'axios';

// Base URL: empty string because Vite proxies /api to the backend
const api = axios.create({
  baseURL: '',
  timeout: 10000,
});

// ---- Live Status ----

export async function getStatus() {
  const res = await api.get('/api/status');
  return res.data;
}

// ---- Inspections ----

export async function getInspections(limit = 100, offset = 0) {
  const res = await api.get('/api/inspections', { params: { limit, offset } });
  return res.data;
}

// ---- Violations ----

export async function getViolations(limit = 100, offset = 0, ppeFilter = null) {
  const params = { limit, offset };
  if (ppeFilter) params.ppe_filter = ppeFilter;
  const res = await api.get('/api/violations', { params });
  return res.data;
}

// ---- Analytics ----

export async function getAnalytics() {
  const res = await api.get('/api/analytics');
  return res.data;
}

// ---- Config / Settings ----

export async function getConfig() {
  const res = await api.get('/api/config');
  return res.data;
}

export async function updateConfig(config) {
  const res = await api.put('/api/config', config);
  return res.data;
}

// ---- Health ----

export async function getHealth() {
  const res = await api.get('/health');
  return res.data;
}

// ---- Video Feed URL ----
// This is not an API call but a direct URL for the <img> MJPEG stream
export const VIDEO_FEED_URL = '/api/video-feed';

export default api;
