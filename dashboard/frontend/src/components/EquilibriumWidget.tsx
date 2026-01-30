
import React from 'react';
import { Box, Typography, Paper, Grid, Tooltip } from '@mui/material';
import TrendingUpIcon from '@mui/icons-material/TrendingUp';
import TrendingDownIcon from '@mui/icons-material/TrendingDown';
import BalanceIcon from '@mui/icons-material/Balance';

interface EquilibriumData {
    timestamp: string;
    resources: Record<string, {
        supply: number;
        demand: number;
        ratio: number;
        equilibrium_price: number;
        volatility: number;
        status: string;
    }>;
    global_index: number;
}

interface EquilibriumWidgetProps {
    data: EquilibriumData | null;
}

const EquilibriumWidget: React.FC<EquilibriumWidgetProps> = ({ data }) => {
    if (!data) return null;

    const getStatusColor = (status: string) => {
        switch (status) {
            case 'balanced': return '#00ff88';
            case 'scarcity': return '#ff4444';
            case 'surplus': return '#ffcc00';
            default: return '#00f2ff';
        }
    };

    const getTrendIcon = (ratio: number) => {
        if (ratio < 0.9) return <TrendingUpIcon sx={{ fontSize: 16, color: '#ff4444' }} />;
        if (ratio > 1.1) return <TrendingDownIcon sx={{ fontSize: 16, color: '#ffcc00' }} />;
        return <BalanceIcon sx={{ fontSize: 16, color: '#00ff88' }} />;
    };

    return (
        <Paper sx={{
            p: 1.5,
            bgcolor: 'rgba(10, 25, 41, 0.7)',
            border: '1px solid rgba(0, 242, 255, 0.2)',
            height: '100%',
            display: 'flex',
            flexDirection: 'column'
        }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1.5 }}>
                <Typography sx={{ color: '#00f2ff', fontSize: '0.8rem', fontWeight: 'bold', fontFamily: "'Share Tech Mono', monospace" }}>
                    MARKET EQUILIBRIUM (GEI: {data.global_index.toFixed(2)})
                </Typography>
            </Box>

            <Grid container spacing={1}>
                {Object.entries(data.resources).map(([res, info]) => (
                    <Grid item xs={4} key={res}>
                        <Tooltip title={`Supply: ${info.supply} | Demand: ${info.demand}`}>
                            <Box sx={{
                                p: 1,
                                bgcolor: 'rgba(0, 0, 0, 0.3)',
                                border: `1px solid ${getStatusColor(info.status)}44`,
                                borderRadius: 1
                            }}>
                                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                    <Typography sx={{ color: '#fff', fontSize: '0.6rem', textTransform: 'uppercase' }}>
                                        {res}
                                    </Typography>
                                    {getTrendIcon(info.ratio)}
                                </Box>
                                <Typography sx={{ color: getStatusColor(info.status), fontSize: '1rem', fontWeight: 'bold', my: 0.5 }}>
                                    ${info.equilibrium_price.toFixed(2)}
                                </Typography>
                                <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                                    <Typography sx={{ color: 'rgba(255,255,255,0.5)', fontSize: '0.5rem' }}>
                                        VOL: {(info.volatility * 100).toFixed(0)}%
                                    </Typography>
                                    <Typography sx={{ color: getStatusColor(info.status), fontSize: '0.5rem', fontWeight: 'bold' }}>
                                        {info.status.toUpperCase()}
                                    </Typography>
                                </Box>
                            </Box>
                        </Tooltip>
                    </Grid>
                ))}
            </Grid>
        </Paper>
    );
};

export default EquilibriumWidget;
