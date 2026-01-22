export enum Priority {
    LOW = 'low',
    MEDIUM = 'medium',
    HIGH = 'high',
}

export interface Task {
    id: number;
    description: string;
    status: string;
    priority: Priority;
    due_date?: string;
    assignee?: string;
}

export interface TaskCreate {
    description: string;
    status?: string;
    priority?: Priority;
    due_date?: string | null;
    assignee?: string;
}
