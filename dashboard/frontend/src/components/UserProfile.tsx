import React, { useEffect, useState } from 'react';
import {
    Avatar,
    Box,
    Card,
    CardContent,
    Chip,
    CircularProgress,
    Divider,
    Grid,
    Typography,
} from '@mui/material';
import AssignmentIcon from '@mui/icons-material/Assignment';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import PendingActionsIcon from '@mui/icons-material/PendingActions';
import SmartToyIcon from '@mui/icons-material/SmartToy';
import { UserProfile as UserProfileType } from '../types';
import api from '../api';

const StatCard: React.FC<{
    icon: React.ReactNode;
    label: string;
    value: number;
    color: string;
}> = ({ icon, label, value, color }) => (
    <Card variant="outlined" sx={{ height: '100%' }}>
        <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <Box
                sx={{
                    bgcolor: `${color}.light`,
                    color: `${color}.dark`,
                    borderRadius: 2,
                    p: 1,
                    display: 'flex',
                }}
            >
                {icon}
            </Box>
            <Box>
                <Typography variant="h5" fontWeight="bold">
                    {value}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                    {label}
                </Typography>
            </Box>
        </CardContent>
    </Card>
);

const UserProfile: React.FC = () => {
    const [profile, setProfile] = useState<UserProfileType | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        fetchProfile();
    }, []);

    const fetchProfile = async () => {
        try {
            const response = await api.get<UserProfileType>('/profile/');
            setProfile(response.data);
        } catch (err) {
            setError('Failed to load profile.');
            console.error('Error fetching profile:', err);
        } finally {
            setLoading(false);
        }
    };

    if (loading) {
        return (
            <Box sx={{ display: 'flex', justifyContent: 'center', mt: 8 }}>
                <CircularProgress />
            </Box>
        );
    }

    if (error || !profile) {
        return (
            <Box sx={{ mt: 4 }}>
                <Typography color="error">{error ?? 'Profile not available.'}</Typography>
            </Box>
        );
    }

    const parts = profile.username.split(/[-_]/);
    const initials = parts.length > 1
        ? parts.map((p) => p[0]?.toUpperCase() ?? '').join('').slice(0, 2)
        : profile.username.slice(0, 2).toUpperCase();

    return (
        <Box sx={{ mt: 4, mb: 4 }}>
            <Typography variant="h5" sx={{ mb: 3 }}>
                User Profile
            </Typography>

            {/* Profile header */}
            <Card sx={{ mb: 3 }}>
                <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 3 }}>
                    <Avatar sx={{ width: 72, height: 72, bgcolor: 'primary.main', fontSize: '1.5rem' }}>
                        {initials}
                    </Avatar>
                    <Box sx={{ flexGrow: 1 }}>
                        <Typography variant="h6" fontWeight="bold">
                            {profile.username}
                        </Typography>
                        <Typography variant="body2" color="text.secondary" gutterBottom>
                            {profile.email}
                        </Typography>
                        <Chip label={profile.role} color="primary" size="small" />
                    </Box>
                    {profile.last_login && (
                        <Box sx={{ textAlign: 'right' }}>
                            <Typography variant="caption" color="text.secondary">
                                Last login
                            </Typography>
                            <Typography variant="body2">
                                {new Date(profile.last_login).toLocaleString()}
                            </Typography>
                        </Box>
                    )}
                </CardContent>
            </Card>

            <Divider sx={{ mb: 3 }} />

            {/* Stats */}
            <Typography variant="subtitle1" fontWeight="bold" sx={{ mb: 2 }}>
                Activity Overview
            </Typography>
            <Grid container spacing={2}>
                <Grid item xs={12} sm={6} md={3}>
                    <StatCard
                        icon={<AssignmentIcon />}
                        label="Total Tasks"
                        value={profile.stats.total_tasks}
                        color="info"
                    />
                </Grid>
                <Grid item xs={12} sm={6} md={3}>
                    <StatCard
                        icon={<PendingActionsIcon />}
                        label="Open Tasks"
                        value={profile.stats.open_tasks}
                        color="warning"
                    />
                </Grid>
                <Grid item xs={12} sm={6} md={3}>
                    <StatCard
                        icon={<CheckCircleIcon />}
                        label="Completed Tasks"
                        value={profile.stats.completed_tasks}
                        color="success"
                    />
                </Grid>
                <Grid item xs={12} sm={6} md={3}>
                    <StatCard
                        icon={<SmartToyIcon />}
                        label="Active Agents"
                        value={profile.stats.active_agents}
                        color="secondary"
                    />
                </Grid>
            </Grid>
        </Box>
    );
};

export default UserProfile;
