import React, { useState, useEffect } from 'react';
import {
    Dialog,
    DialogTitle,
    DialogContent,
    DialogActions,
    TextField,
    Button,
    MenuItem,
    Select,
    InputLabel,
    FormControl,
} from '@mui/material';
import { Task, TaskCreate, Priority } from '../types';

interface TaskFormProps {
    open: boolean;
    onClose: () => void;
    onSubmit: (task: TaskCreate) => void;
    initialData?: Task;
}

const TaskForm: React.FC<TaskFormProps> = ({ open, onClose, onSubmit, initialData }) => {
    const [description, setDescription] = useState('');
    const [status, setStatus] = useState('open');
    const [priority, setPriority] = useState<Priority>(Priority.MEDIUM);
    const [dueDate, setDueDate] = useState('');
    const [assignee, setAssignee] = useState('');

    useEffect(() => {
        if (initialData) {
            setDescription(initialData.description);
            setStatus(initialData.status);
            setPriority(initialData.priority);
            setDueDate(initialData.due_date || '');
            setAssignee(initialData.assignee || '');
        } else {
            resetForm();
        }
    }, [initialData, open]);

    const resetForm = () => {
        setDescription('');
        setStatus('open');
        setPriority(Priority.MEDIUM);
        setDueDate('');
        setAssignee('');
    };

    const handleSubmit = () => {
        onSubmit({
            description,
            status,
            priority,
            due_date: dueDate || null,
            assignee: assignee || undefined,
        });
        onClose();
    };

    return (
        <Dialog open={open} onClose={onClose}>
            <DialogTitle>{initialData ? 'Task bearbeiten' : 'Neuen Task erstellen'}</DialogTitle>
            <DialogContent>
                <TextField
                    autoFocus
                    margin="dense"
                    label="Beschreibung"
                    type="text"
                    fullWidth
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                />
                <FormControl fullWidth margin="dense">
                    <InputLabel>Status</InputLabel>
                    <Select
                        value={status}
                        label="Status"
                        onChange={(e) => setStatus(e.target.value)}
                    >
                        <MenuItem value="open">Offen</MenuItem>
                        <MenuItem value="completed">Erledigt</MenuItem>
                    </Select>
                </FormControl>
                <FormControl fullWidth margin="dense">
                    <InputLabel>Priorität</InputLabel>
                    <Select
                        value={priority}
                        label="Priorität"
                        onChange={(e) => setPriority(e.target.value as Priority)}
                    >
                        <MenuItem value={Priority.LOW}>Niedrig</MenuItem>
                        <MenuItem value={Priority.MEDIUM}>Mittel</MenuItem>
                        <MenuItem value={Priority.HIGH}>Hoch</MenuItem>
                    </Select>
                </FormControl>
                <TextField
                    margin="dense"
                    label="Fälligkeitsdatum"
                    type="date"
                    fullWidth
                    InputLabelProps={{
                        shrink: true,
                    }}
                    value={dueDate}
                    onChange={(e) => setDueDate(e.target.value)}
                />
                <TextField
                    margin="dense"
                    label="Verantwortlicher"
                    type="text"
                    fullWidth
                    value={assignee}
                    onChange={(e) => setAssignee(e.target.value)}
                />
            </DialogContent>
            <DialogActions>
                <Button onClick={onClose}>Abbrechen</Button>
                <Button onClick={handleSubmit}>Speichern</Button>
            </DialogActions>
        </Dialog>
    );
};

export default TaskForm;
