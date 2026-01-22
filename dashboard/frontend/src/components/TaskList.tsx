import React, { useEffect, useState } from 'react';
import { DataGrid, GridColDef, GridRenderCellParams } from '@mui/x-data-grid';
import { IconButton, Chip, TextField, Box } from '@mui/material';
import DeleteIcon from '@mui/icons-material/Delete';
import EditIcon from '@mui/icons-material/Edit';
import { Task, Priority } from '../types';
import api from '../api';

interface TaskListProps {
    onEdit: (task: Task) => void;
    refreshTrigger: number;
}

const TaskList: React.FC<TaskListProps> = ({ onEdit, refreshTrigger }) => {
    const [tasks, setTasks] = useState<Task[]>([]);
    const [searchText, setSearchText] = useState('');

    useEffect(() => {
        fetchTasks();
    }, [refreshTrigger]);

    const fetchTasks = async () => {
        try {
            const response = await api.get('/tasks/');
            setTasks(response.data);
        } catch (error) {
            console.error('Error fetching tasks:', error);
        }
    };

    const handleDelete = async (id: number) => {
        try {
            await api.delete(`/tasks/${id}`);
            fetchTasks();
        } catch (error) {
            console.error('Error deleting task:', error);
        }
    };

    const columns: GridColDef[] = [
        { field: 'id', headerName: 'ID', width: 70 },
        { field: 'description', headerName: 'Beschreibung', width: 300 },
        {
            field: 'status',
            headerName: 'Status',
            width: 130,
            renderCell: (params: GridRenderCellParams) => (
                <Chip
                    label={params.value === 'open' ? 'Offen' : 'Erledigt'}
                    color={params.value === 'open' ? 'primary' : 'success'}
                    variant="outlined"
                />
            ),
        },
        {
            field: 'priority',
            headerName: 'Priorität',
            width: 130,
            renderCell: (params: GridRenderCellParams) => {
                let color: 'default' | 'primary' | 'secondary' | 'error' | 'info' | 'success' | 'warning' = 'default';
                if (params.value === Priority.HIGH) color = 'error';
                if (params.value === Priority.MEDIUM) color = 'warning';
                if (params.value === Priority.LOW) color = 'success';
                return <Chip label={params.value} color={color} size="small" />;
            },
        },
        { field: 'due_date', headerName: 'Fälligkeit', width: 130 },
        { field: 'assignee', headerName: 'Verantwortlicher', width: 150 },
        {
            field: 'actions',
            headerName: 'Aktionen',
            width: 150,
            sortable: false,
            renderCell: (params: GridRenderCellParams) => (
                <>
                    <IconButton onClick={() => onEdit(params.row as Task)} size="small">
                        <EditIcon />
                    </IconButton>
                    <IconButton onClick={() => handleDelete(params.row.id)} size="small">
                        <DeleteIcon />
                    </IconButton>
                </>
            ),
        },
    ];

    const filteredTasks = tasks.filter((task) =>
        task.description.toLowerCase().includes(searchText.toLowerCase()) ||
        task.assignee?.toLowerCase().includes(searchText.toLowerCase())
    );

    return (
        <Box sx={{ height: 600, width: '100%' }}>
            <Box sx={{ mb: 2 }}>
                <TextField
                    label="Suchen"
                    variant="outlined"
                    size="small"
                    value={searchText}
                    onChange={(e) => setSearchText(e.target.value)}
                    fullWidth
                />
            </Box>
            <DataGrid
                rows={filteredTasks}
                columns={columns}
                initialState={{
                    pagination: {
                        paginationModel: { page: 0, pageSize: 10 },
                    },
                }}
                pageSizeOptions={[5, 10]}
                checkboxSelection
                disableRowSelectionOnClick
            />
        </Box>
    );
};

export default TaskList;
