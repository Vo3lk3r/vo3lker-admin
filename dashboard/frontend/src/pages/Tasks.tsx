import React, { useState, useEffect } from 'react';
import { Box, Typography, IconButton, Chip } from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import DeleteIcon from '@mui/icons-material/Delete';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import CancelIcon from '@mui/icons-material/Cancel';
import { GlassPanel, SF_COLORS, TechButton } from '../components/SciFiComponents';
import api from '../api';
import { Task } from '../types';

const Tasks: React.FC = () => {
    const [tasks, setTasks] = useState<Task[]>([]);
    const [loading, setLoading] = useState(false);
    const [open, setOpen] = useState(false);

    // Silence unused warnings
    useEffect(() => {
        if (open || loading) console.log("Dialog state:", open, loading);
    }, [open, loading]);

    const fetchTasks = async () => {
        setLoading(true);
        try {
            const res = await api.get('/tasks/');
            setTasks(res.data);
        } catch (e) {
            console.error(e);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchTasks();
    }, []);

    const handleDelete = async (id: number) => {
        try {
            await api.delete(`/tasks/${id}`);
            fetchTasks();
        } catch (error) {
            console.error('Error deleting task:', error);
        }
    };

    const handleApprove = async (id: number) => {
        try {
            await api.post(`/tasks/${id}/approve`);
            fetchTasks();
        } catch (error) {
            console.error('Error approving task:', error);
        }
    };

    const handleReject = async (id: number) => {
        try {
            await api.post(`/tasks/${id}/reject`);
            fetchTasks();
        } catch (error) {
            console.error('Error rejecting task:', error);
        }
    };

    return (
        <Box sx={{ p: 2, height: '100%', display: 'flex', flexDirection: 'column' }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
                <Typography variant="h4" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.gold }}>
                    MISSION CONTROL // OBJECTIVES
                </Typography>
                <TechButton
                    startIcon={<AddIcon />}
                    onClick={() => setOpen(true)}
                    color={SF_COLORS.blue}
                >
                    NEW OBJECTIVE
                </TechButton>
            </Box>

            <Box sx={{ flexGrow: 1, overflow: 'auto', display: 'flex', flexDirection: 'column', gap: 2 }}>
                {tasks.map((task) => (
                    <GlassPanel key={task.id} sx={{ flexShrink: 0 }}>
                        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 2 }}>
                            <Box sx={{ flexGrow: 1 }}>
                                <Typography variant="caption" sx={{ color: SF_COLORS.blue, display: 'block', mb: 0.5 }}>
                                    OBJ-{String(task.id).padStart(4, '0')}
                                </Typography>
                                <Typography variant="body1" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.text }}>
                                    {task.description}
                                </Typography>
                            </Box>

                            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                                <Chip
                                    label={task.status.toUpperCase()}
                                    sx={{
                                        bgcolor: task.status === 'open' ? `${SF_COLORS.warning}20` :
                                                 task.status === 'approved' ? `${SF_COLORS.success}20` :
                                                 task.status === 'waiting_approval' ? `${SF_COLORS.gold}20` :
                                                 `${SF_COLORS.error}20`,
                                        color: task.status === 'open' ? SF_COLORS.warning :
                                               task.status === 'approved' ? SF_COLORS.success :
                                               task.status === 'waiting_approval' ? SF_COLORS.gold :
                                               SF_COLORS.error,
                                        border: `1px solid ${task.status === 'open' ? SF_COLORS.warning :
                                                             task.status === 'approved' ? SF_COLORS.success :
                                                             task.status === 'waiting_approval' ? SF_COLORS.gold :
                                                             SF_COLORS.error}`,
                                        fontFamily: 'Share Tech Mono'
                                    }}
                                />

                                {task.status === 'waiting_approval' && (
                                    <>
                                        <IconButton onClick={() => handleApprove(task.id as number)} sx={{ color: SF_COLORS.success }}>
                                            <CheckCircleIcon />
                                        </IconButton>
                                        <IconButton onClick={() => handleReject(task.id as number)} sx={{ color: SF_COLORS.error }}>
                                            <CancelIcon />
                                        </IconButton>
                                    </>
                                )}

                                <Chip
                                    label={task.priority.toUpperCase()}
                                    sx={{
                                        bgcolor: `${SF_COLORS.blue}10`,
                                        color: SF_COLORS.blue,
                                        border: `1px solid ${SF_COLORS.blue}`,
                                        fontFamily: 'Share Tech Mono'
                                    }}
                                />
                                <IconButton onClick={() => handleDelete(task.id as number)} sx={{ color: SF_COLORS.error }}>
                                    <DeleteIcon />
                                </IconButton>
                            </Box>
                        </Box>
                    </GlassPanel>
                ))}
            </Box>
        </Box>
    );
}

export default Tasks;
