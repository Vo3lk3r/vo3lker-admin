export interface Agent {
    id?: string;
    name: string;
    status: string;
    last_active: string;
}

export interface SystemStatus {
    cpu_percent: number;
    ram_percent: number;
    net_mbps: number;
    uptime_seconds: number;
    active_terminals: number;
}

export interface ComplianceAlert {
    id: string;
    rule_id: string;
    severity: 'ok' | 'warn' | 'crit';
    description: string;
    timestamp: string;
}

export interface EvalMetrics {
    pass_rate: number;
    trend_pct: number;
    mean_duration_ms: number;
    p95_latency_ms: number;
}

export interface EvalResult {
    status: string;
    score?: number;
}

export interface EvalDetail {
    query_id: string;
    timestamp: string;
    evaluators: Record<string, EvalResult>;
}

export interface Trace {
    span_id: string;
    name: string;
    duration_ms: number;
    status: 'ok' | 'error';
}

export interface CostMetrics {
    used_tokens: number;
    limit_tokens: number;
    remaining_tokens: number;
    is_exceeded: boolean;
    usage_pct: number;
}

export enum TaskPriority {
    LOW = 'low',
    MEDIUM = 'medium',
    HIGH = 'high',
}

export interface Task {
    id?: number;
    description: string;
    status: string;
    priority: TaskPriority;
    due_date?: string | null;
    assignee?: string | null;
}

export interface MemoryItem {
    id: string;
    content: string;
    metadata: Record<string, any>;
    score: number;
}

export interface TrainingStatus {
    status: 'active' | 'inactive';
    iteration: number;
    last_goal: string;
    log_tail: string[];
    swarm_metrics?: {
        evolution_speed: number;
        memory_density: number;
        alignment_score: number;
    };
}

export interface Capability {
    name: string;
    swarm_id: string;
    repo: string;
    version: string;
    last_seen: string;
    description: string;
}

export interface NeuralProposal {
    id: string;
    target: string;
    issue: string;
    change: string;
    confidence: number;
    status: 'pending' | 'applied' | 'rejected';
}

export interface TopologyNode {
    id: string;
    label: string;
    group: string;
    color?: string;
    x?: number;
    y?: number;
}

export interface TopologyLink {
    source: string;
    target: string;
}

export interface TopologyData {
    nodes: TopologyNode[];
    links: TopologyLink[];
}

export interface NeuralStatus {
    generation: number;
    global_intelligence_score: number;
    active_proposals: NeuralProposal[];
    history: string[];
}
