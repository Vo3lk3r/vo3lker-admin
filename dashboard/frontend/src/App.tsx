import { useState } from 'react';
import { Container, Typography, Button, Box, CssBaseline, AppBar, Toolbar } from '@mui/material';
import TaskList from './components/TaskList';
import TaskForm from './components/TaskForm';
import { Task, TaskCreate } from './types';
import api from './api';

function App() {
    const [openForm, setOpenForm] = useState(false);
    const [editingTask, setEditingTask] = useState<Task | undefined>(undefined);
    const [refreshTrigger, setRefreshTrigger] = useState(0);

    const handleCreateClick = () => {
        setEditingTask(undefined);
        setOpenForm(true);
    };

    const handleEditClick = (task: Task) => {
        setEditingTask(task);
        setOpenForm(true);
    };

    const handleSubmit = async (task: TaskCreate) => {
        try {
            if (editingTask) {
                await api.put(`/tasks/${editingTask.id}`, task);
            } else {
                await api.post('/tasks/', task);
            }
            setRefreshTrigger((prev) => prev + 1);
        } catch (error) {
            console.error('Error saving task:', error);
        }
    };

    return (
        <>
            <CssBaseline />
            <AppBar position="static">
                <Toolbar>
                    <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
                        Task Dashboard
                    </Typography>
                </Toolbar>
            </AppBar>
            <Container maxWidth="lg" sx={{ mt: 4 }}>
                <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
                    <Typography variant="h4">Meine Tasks</Typography>
                    <Button variant="contained" color="primary" onClick={handleCreateClick}>
                        Neuer Task
                    </Button>
                </Box>
                <TaskList onEdit={handleEditClick} refreshTrigger={refreshTrigger} />
                <TaskForm
                    open={openForm}
                    onClose={() => setOpenForm(false)}
                    onSubmit={handleSubmit}
                    initialData={editingTask}
                />
            </Container>
        </>
    );
}

export default App;
