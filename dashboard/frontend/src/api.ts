import axios from 'axios';
import { Agent, Task, SystemStatus, ComplianceAlert, EvalMetrics, Trace, MemoryItem, EvalDetail, CostMetrics, TrainingStatus, TopologyData } from './types';

const baseURL = import.meta.env.VITE_API_URL || 'http://localhost:8005';

const api = axios.create({
    baseURL: baseURL,
});

// Basic Auth for protected backend endpoints
const DASHBOARD_USER = import.meta.env.VITE_DASHBOARD_USER || 'admin';
const DASHBOARD_PASSWORD = import.meta.env.VITE_DASHBOARD_PASSWORD || 'Vo3lk3r-2026-Secure!';

api.interceptors.request.use((config) => {
    const token = btoa(`${DASHBOARD_USER}:${DASHBOARD_PASSWORD}`);
    config.headers = config.headers ?? {};
    (config.headers as Record<string, string>)["Authorization"] = `Basic ${token}`;
    return config;
});

export const getAgents = () => api.get<Agent[]>('/agents/');
export const getTopology = () => api.get<TopologyData>('/agents/topology');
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
export const getTrainingStatus = () => api.get<TrainingStatus>('/training/status');
export const getSystemLogs = () => api.get<string[]>('/system/logs');

// Governance & Economic Endpoints
export const getEconomicStatus = () => api.get<any>('/governance/economic/status');
export const getMarketStatus = () => api.get<any>('/governance/market/status');
export const getMarketEquilibrium = () => api.get<any>('/governance/market/equilibrium');
export const getConsensusProposals = () => api.get<any>('/governance/consensus/proposals');
export const getCapabilities = () => api.get<any>('/governance/discovery/capabilities');
export const getActiveAuctions = () => api.get<any>('/governance/auctions/active');
export const getSLAAgreements = () => api.get<any>('/governance/sla/agreements');
export const getSovereigntyStatus = () => api.get<any>('/governance/sovereignty/status');
export const getNeuralStatus = () => api.get<any>('/governance/neural/status');
export const applyNeuralProposal = (id: string) => api.post(`/governance/neural/apply/${id}`);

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
