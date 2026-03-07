import React, { useCallback, useEffect, useState } from 'react';
import {
    Avatar,
    Box,
    Card,
    CardContent,
    Chip,
    Divider,
    Grid,
    IconButton,
    LinearProgress,
    Paper,
    Skeleton,
    Tooltip,
    Typography,
} from '@mui/material';
import AssignmentIcon from '@mui/icons-material/Assignment';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import PendingActionsIcon from '@mui/icons-material/PendingActions';
import RefreshIcon from '@mui/icons-material/Refresh';
import SmartToyIcon from '@mui/icons-material/SmartToy';
import { UserProfile as UserProfileType } from '../types';
import api from '../api';

/** Returns a human-readable relative time string (e.g. "2 hours ago"). */
function relativeTime(isoString: string): string {
    const parsed = new Date(isoString);
    if (isNaN(parsed.getTime())) return 'unknown';
    const diff = Date.now() - parsed.getTime();
    const minutes = Math.floor(diff / 60_000);
    if (minutes < 1) return 'just now';
    if (minutes < 60) return `${minutes} minute${minutes === 1 ? '' : 's'} ago`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours} hour${hours === 1 ? '' : 's'} ago`;
    const days = Math.floor(hours / 24);
    return `${days} day${days === 1 ? '' : 's'} ago`;
}

/** Derives up to two uppercase initials from a username. */
function getInitials(username: string): string {
    const parts = username.split(/[-_ ]+/);
    if (parts.length > 1) {
        return parts
            .map((p) => p[0]?.toUpperCase() ?? '')
            .join('')
            .slice(0, 2);
    }
    return username.slice(0, 2).toUpperCase();
}

const StatCard: React.FC<{
    icon: React.ReactNode;
    label: string;
    value: number;
    color: 'info' | 'warning' | 'success' | 'secondary';
    progress?: number;
}> = ({ icon, label, value, color, progress }) => (
    <Card
        variant="outlined"
        sx={{
            height: '100%',
            transition: 'box-shadow 0.2s',
            '&:hover': { boxShadow: 3 },
        }}
    >
        <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: progress !== undefined ? 1.5 : 0 }}>
                <Box
                    sx={{
                        bgcolor: `${color}.light`,
                        color: `${color}.dark`,
                        borderRadius: 2,
                        p: 1,
                        display: 'flex',
                        flexShrink: 0,
                    }}
                >
                    {icon}
                </Box>
                <Box>
                    <Typography variant="h5" fontWeight="bold" lineHeight={1.2}>
                        {value}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                        {label}
                    </Typography>
                </Box>
            </Box>
            {progress !== undefined && (
                <Tooltip title={`${progress.toFixed(0)}% of total tasks`} placement="top">
                    <LinearProgress
                        variant="determinate"
                        value={progress}
                        color={color}
                        sx={{ borderRadius: 1, height: 6 }}
                    />
                </Tooltip>
            )}
        </CardContent>
    </Card>
);

const ProfileSkeleton: React.FC = () => (
    <Box sx={{ mt: 4, mb: 4 }}>
        <Skeleton variant="text" width={180} height={36} sx={{ mb: 3 }} />
        <Card sx={{ mb: 3 }}>
            <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 3 }}>
                <Skeleton variant="circular" width={72} height={72} />
                <Box sx={{ flexGrow: 1 }}>
                    <Skeleton variant="text" width={160} height={28} />
                    <Skeleton variant="text" width={220} height={20} />
                    <Skeleton variant="rounded" width={90} height={24} sx={{ mt: 0.5 }} />
                </Box>
                <Box>
                    <Skeleton variant="text" width={80} height={16} />
                    <Skeleton variant="text" width={120} height={20} />
                </Box>
            </CardContent>
        </Card>
        <Skeleton variant="text" width={150} height={24} sx={{ mb: 2 }} />
        <Grid container spacing={2}>
            {[0, 1, 2, 3].map((i) => (
                <Grid item xs={12} sm={6} md={3} key={i}>
                    <Skeleton variant="rounded" height={96} />
                </Grid>
            ))}
        </Grid>
    </Box>
);

const UserProfile: React.FC = () => {
    const [profile, setProfile] = useState<UserProfileType | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    const fetchProfile = useCallback(async () => {
        setLoading(true);
        setError(null);
        try {
            const response = await api.get<UserProfileType>('/profile/');
            setProfile(response.data);
        } catch (err) {
            setError('Failed to load profile.');
            console.error('Error fetching profile:', err);
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        fetchProfile();
        // fetchProfile is stable (useCallback with empty deps) — listed here to satisfy exhaustive-deps lint rule.
    }, [fetchProfile]);

    if (loading) {
        return <ProfileSkeleton />;
    }

    if (error || !profile) {
        return (
            <Box sx={{ mt: 4 }}>
                <Typography color="error">{error ?? 'Profile not available.'}</Typography>
            </Box>
        );
    }

    const initials = getInitials(profile.username);
    const total = profile.stats.total_tasks;
    const openPct = total > 0 ? (profile.stats.open_tasks / total) * 100 : 0;
    const completedPct = total > 0 ? (profile.stats.completed_tasks / total) * 100 : 0;

    return (
        <Box sx={{ mt: 4, mb: 4 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 3 }}>
                <Typography variant="h5" fontWeight="bold">
                    User Profile
                </Typography>
                <Tooltip title="Refresh profile">
                    <IconButton onClick={fetchProfile} size="small" aria-label="refresh profile">
                        <RefreshIcon />
                    </IconButton>
                </Tooltip>
            </Box>

            {/* Profile header card */}
            <Paper
                elevation={2}
                sx={{
                    mb: 3,
                    background: (theme) =>
                        `linear-gradient(135deg, ${theme.palette.primary.dark} 0%, ${theme.palette.primary.main} 60%, ${theme.palette.primary.light} 100%)`,
                    color: 'primary.contrastText',
                    borderRadius: 2,
                    overflow: 'hidden',
                }}
            >
                <CardContent
                    sx={{
                        display: 'flex',
                        flexWrap: 'wrap',
                        alignItems: 'center',
                        gap: 3,
                        p: 3,
                        '&:last-child': { pb: 3 },
                    }}
                >
                    <Avatar
                        sx={{
                            width: 80,
                            height: 80,
                            bgcolor: 'rgba(255,255,255,0.2)',
                            color: 'inherit',
                            fontSize: '1.75rem',
                            fontWeight: 'bold',
                            border: '3px solid rgba(255,255,255,0.5)',
                        }}
                    >
                        {initials}
                    </Avatar>
                    <Box sx={{ flexGrow: 1 }}>
                        <Typography variant="h6" fontWeight="bold" color="inherit">
                            {profile.username}
                        </Typography>
                        <Typography variant="body2" sx={{ opacity: 0.85 }} gutterBottom>
                            {profile.email}
                        </Typography>
                        <Chip
                            label={profile.role}
                            size="small"
                            sx={{
                                bgcolor: 'rgba(255,255,255,0.25)',
                                color: 'inherit',
                                fontWeight: 'bold',
                                border: '1px solid rgba(255,255,255,0.4)',
                            }}
                        />
                    </Box>
                    {profile.last_login && (
                        <Box sx={{ textAlign: 'right', flexShrink: 0 }}>
                            <Typography variant="caption" sx={{ opacity: 0.75 }}>
                                Last login
                            </Typography>
                            <Typography variant="body2" fontWeight="medium" color="inherit">
                                {relativeTime(profile.last_login)}
                            </Typography>
                            <Typography variant="caption" sx={{ opacity: 0.65 }}>
                                {new Date(profile.last_login).toLocaleString()}
                            </Typography>
                        </Box>
                    )}
                </CardContent>
            </Paper>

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
                        progress={openPct}
                    />
                </Grid>
                <Grid item xs={12} sm={6} md={3}>
                    <StatCard
                        icon={<CheckCircleIcon />}
                        label="Completed Tasks"
                        value={profile.stats.completed_tasks}
                        color="success"
                        progress={completedPct}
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
