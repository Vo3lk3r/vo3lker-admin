import axios from 'axios';
import { Agent, Task, SystemStatus, ComplianceAlert, EvalMetrics, Trace, MemoryItem, EvalDetail, CostMetrics } from './types';

const baseURL = import.meta.env.VITE_API_URL || (typeof window !== 'undefined' ? window.location.origin : 'http://localhost:8001');

const api = axios.create({
    baseURL: baseURL,
});

// Basic Auth for protected backend endpoints
const DASHBOARD_USER = import.meta.env.VITE_DASHBOARD_USER || 'admin';
const DASHBOARD_PASSWORD = import.meta.env.VITE_DASHBOARD_PASSWORD || 'admin';

api.interceptors.request.use((config) => {
    const token = btoa(`${DASHBOARD_USER}:${DASHBOARD_PASSWORD}`);
    config.headers = config.headers ?? {};
    (config.headers as Record<string, string>)["Authorization"] = `Basic ${token}`;
    return config;
});

export const getAgents = () => api.get<Agent[]>('/agents/');
export const getTasks = () => api.get<Task[]>('/tasks/');
export const createTask = (task: Partial<Task>) => api.post<Task>('/tasks/', task);
export const updateTask = (id: number, task: Partial<Task>) => api.put<Task>(`/tasks/${id}`, task);
export const deleteTask = (id: number) => api.delete(`/tasks/${id}`);

// New Command Center Endpoints
export const getSystemStatus = () => api.get<SystemStatus>('/system/status');
export const getComplianceAlerts = () => api.get<ComplianceAlert[]>('/compliance/alerts');
export const getEvalMetrics = async (): Promise<EvalMetrics> => {
    const response = await api.get('/metrics/eval');
    return response.data;
};

export const getEvalDetails = async (): Promise<EvalDetail[]> => {
    const response = await api.get('/metrics/eval/details');
    return response.data;
};

export const getRecentTraces = async (): Promise<Trace[]> => {
    const response = await api.get('/traces/recent');
    return response.data;
};
export const getCostMetrics = async (): Promise<CostMetrics> => {
    const response = await api.get('/metrics/cost');
    return response.data;
};
export const getSystemLogs = () => api.get<string[]>('/system/logs');

// Memory endpoints
export const searchMemory = async (q: string, limit = 10): Promise<MemoryItem[]> => {
    const response = await api.get('/memory/search', { params: { q, limit } });
    return response.data;
};

export const addMemory = async (text: string): Promise<{ id: string; status: string }> => {
    const response = await api.post('/memory/add', { text });
    return response.data;
};

export default api;
