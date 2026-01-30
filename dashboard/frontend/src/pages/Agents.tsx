import React, { useEffect, useState } from 'react';
import { Box, Typography } from '@mui/material';
import { Agent } from '../types';
import api from '../api';
import { StatusIndicator, SF_COLORS, GlassPanel } from '../components/SciFiComponents';
import TopologyGraph from '../components/TopologyGraph';

const Agents: React.FC = () => {
    const [agents, setAgents] = useState<Agent[]>([]);

    const fetchAgents = async () => {
        try {
            const response = await api.get('/agents/');
            const agentsWithId = response.data.map((agent: any) => ({
                ...agent,
                id: agent.name,
            }));
            setAgents(agentsWithId);
        } catch (error) {
            console.error('Error fetching agents:', error);
        }
    };

    useEffect(() => {
        fetchAgents();
        const interval = setInterval(fetchAgents, 5000);
        return () => clearInterval(interval);
    }, []);

    return (
        <Box sx={{ height: '100%', overflow: 'auto', p: 1 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', mb: 3, borderBottom: `1px solid ${SF_COLORS.border}`, pb: 2 }}>
                <Typography variant="h4" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.gold }}>
                    NETWORK // AGENT NODES
                </Typography>
                <Box sx={{ ml: 'auto', display: 'flex', gap: 2 }}>
                    <Typography variant="caption" color={SF_COLORS.cyan}>CONNECTED: {agents.length}</Typography>
                    <Typography variant="caption" color={SF_COLORS.success}>ONLINE: {agents.filter(a => a.status === 'active').length}</Typography>
                </Box>
            </Box>

            <Box sx={{ mb: 4 }}>
                <TopologyGraph />
            </Box>

            <Box component="div" sx={{ display: 'grid', gap: 3, gridTemplateColumns: { xs: '1fr', md: 'repeat(2, 1fr)', lg: 'repeat(3, 1fr)' } }}>
                {agents.map((agent) => (
                    <Box component="div" key={agent.name}>
                        <GlassPanel sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
                            <Box sx={{
                                display: 'flex',
                                justifyContent: 'space-between',
                                alignItems: 'center',
                                borderBottom: `1px solid ${SF_COLORS.cyan}40`,
                                pb: 1,
                                mb: 2
                            }}>
                                <Typography variant="h6" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.gold }}>
                                    UNIT: {agent.name.toUpperCase()}
                                </Typography>
                                <StatusIndicator status={agent.status === 'active' ? 'online' : 'offline'} />
                            </Box>

                            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, flex: 1 }}>
                                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                    <Typography variant="body2" color={SF_COLORS.text}>STATUS</Typography>
                                    <Box sx={{
                                        bgcolor: agent.status === 'active' ? `${SF_COLORS.success}20` : `${SF_COLORS.error}20`,
                                        px: 1,
                                        borderRadius: 0.5,
                                        border: `1px solid ${agent.status === 'active' ? SF_COLORS.success : SF_COLORS.error}`
                                    }}>
                                        <Typography variant="caption" color={agent.status === 'active' ? SF_COLORS.success : SF_COLORS.error}>
                                            {agent.status.toUpperCase()}
                                        </Typography>
                                    </Box>
                                </Box>

                                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                    <Typography variant="body2" color={SF_COLORS.text}>LAST_ACTIVE</Typography>
                                    <Typography variant="caption" color={SF_COLORS.cyan} sx={{ fontFamily: '"Share Tech Mono"' }}>
                                        {agent.last_active ? new Date(agent.last_active).toLocaleTimeString() : 'UNKNOWN'}
                                    </Typography>
                                </Box>

                                <Box sx={{ mt: 'auto', p: 1.5, bgcolor: 'rgba(0,0,0,0.3)', border: `1px solid ${SF_COLORS.border}` }}>
                                    <Typography variant="caption" sx={{ display: 'block', mb: 1, color: SF_COLORS.text, opacity: 0.7 }}>CAPABILITIES:</Typography>
                                    <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap' }}>
                                        {['READ', 'WRITE', 'EXEC'].map(cap => (
                                            <Box key={cap} sx={{
                                                px: 1, py: 0.2,
                                                fontSize: '0.6rem',
                                                color: '#000',
                                                bgcolor: SF_COLORS.cyan,
                                                fontFamily: 'Share Tech Mono',
                                                fontWeight: 'bold'
                                            }}>
                                                {cap}
                                            </Box>
                                        ))}
                                    </Box>
                                </Box>
                            </Box>
                        </GlassPanel>
                    </Box>
                ))}
            </Box>
        </Box>
    );
};

export default Agents;
