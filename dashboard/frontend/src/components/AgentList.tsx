import React, { useEffect, useState } from 'react';
import { DataGrid, GridColDef, GridRenderCellParams } from '@mui/x-data-grid';
import { Chip, Box, Typography } from '@mui/material';
import { Agent } from '../types';
import api from '../api';

const AgentList: React.FC = () => {
    const [agents, setAgents] = useState<Agent[]>([]);

    useEffect(() => {
        fetchAgents();
    }, []);

    const fetchAgents = async () => {
        try {
            const response = await api.get('/agents/');
            // Add unique ID for DataGrid if not present
            const agentsWithId = response.data.map((agent: any, index: number) => ({
                ...agent,
                id: agent.name, // Use name as ID
            }));
            setAgents(agentsWithId);
        } catch (error) {
            console.error('Error fetching agents:', error);
        }
    };

    const columns: GridColDef[] = [
        { field: 'name', headerName: 'Agent Name', width: 250 },
        {
            field: 'status',
            headerName: 'Status',
            width: 150,
            renderCell: (params: GridRenderCellParams) => (
                <Chip
                    label={params.value}
                    color={params.value === 'active' ? 'success' : 'default'}
                    variant="filled"
                    size="small"
                />
            ),
        },
        { field: 'last_active', headerName: 'Last Active', width: 200 },
    ];

    return (
        <Box sx={{ height: 400, width: '100%', mt: 4, mb: 4 }}>
            <Typography variant="h5" sx={{ mb: 2 }}>
                Agent Status
            </Typography>
            <DataGrid
                rows={agents}
                columns={columns}
                initialState={{
                    pagination: {
                        paginationModel: { page: 0, pageSize: 5 },
                    },
                }}
                pageSizeOptions={[5, 10]}
                disableRowSelectionOnClick
            />
        </Box>
    );
};

export default AgentList;
