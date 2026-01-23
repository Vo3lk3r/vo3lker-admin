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

export default api;
