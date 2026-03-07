export interface Agent {
    id: string;
    name: string;
    status: string;
    last_active: string;
}

export interface UserProfileStats {
    total_tasks: number;
    open_tasks: number;
    completed_tasks: number;
    active_agents: number;
}

export interface UserProfile {
    username: string;
    email: string;
    role: string;
    last_login: string | null;
    stats: UserProfileStats;
}
