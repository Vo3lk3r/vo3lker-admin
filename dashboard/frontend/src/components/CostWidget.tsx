
import React from 'react';
import { Box, Typography, LinearProgress } from '@mui/material';
import { SF_COLORS } from './SciFiComponents';
import { CostMetrics } from '../types';

interface CostWidgetProps {
    metrics: CostMetrics | null;
}

export const CostWidget: React.FC<CostWidgetProps> = ({ metrics }) => {
    if (!metrics) return null;

    const color = metrics.is_exceeded ? SF_COLORS.error :
                  metrics.usage_pct > 80 ? SF_COLORS.warning : SF_COLORS.success;

    return (
        <Box sx={{ p: 2, border: `1px solid ${color}40`, bgcolor: `${color}10` }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="overline" color={SF_COLORS.text} sx={{ fontFamily: '"Share Tech Mono"' }}>
                    TOKEN BUDGET
                </Typography>
                <Typography variant="caption" color={color} sx={{ fontFamily: '"Share Tech Mono"' }}>
                    {metrics.is_exceeded ? 'EXCEEDED' : 'NOMINAL'}
                </Typography>
            </Box>

            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                <Typography variant="caption" color={SF_COLORS.text} sx={{ fontFamily: '"Share Tech Mono"' }}>
                    USED: {metrics.used_tokens.toLocaleString()}
                </Typography>
                <Typography variant="caption" color={SF_COLORS.text} sx={{ fontFamily: '"Share Tech Mono"' }}>
                    LIMIT: {metrics.limit_tokens.toLocaleString()}
                </Typography>
            </Box>

            <LinearProgress
                variant="determinate"
                value={Math.min(metrics.usage_pct, 100)}
                sx={{
                    height: 8,
                    bgcolor: `${color}20`,
                    '& .MuiLinearProgress-bar': { bgcolor: color }
                }}
            />

            <Typography variant="caption" color={SF_COLORS.text} sx={{ mt: 1, display: 'block', textAlign: 'right', fontFamily: '"Share Tech Mono"', opacity: 0.7 }}>
                {metrics.remaining_tokens.toLocaleString()} REMAINING
            </Typography>
        </Box>
    );
};
