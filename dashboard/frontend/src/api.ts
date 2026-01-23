import axios from 'axios';
import { Agent, Task, SystemStatus, ComplianceAlert, EvalMetrics, Trace } from './types';

const baseURL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
    baseURL: baseURL,
});

export const getAgents = () => api.get<Agent[]>('/agents/');
export const getTasks = () => api.get<Task[]>('/tasks/');
export const createTask = (task: Partial<Task>) => api.post<Task>('/tasks/', task);
export const updateTask = (id: number, task: Partial<Task>) => api.put<Task>(`/tasks/${id}`, task);
export const deleteTask = (id: number) => api.delete(`/tasks/${id}`);

// New Command Center Endpoints
export const getSystemStatus = () => api.get<SystemStatus>('/system/status');
export const getComplianceAlerts = () => api.get<ComplianceAlert[]>('/compliance/alerts');
export const getEvalMetrics = () => api.get<EvalMetrics>('/metrics/eval');
export const getRecentTraces = () => api.get<Trace[]>('/traces/recent');
export const getSystemLogs = () => api.get<string[]>('/system/logs');

export default api;
