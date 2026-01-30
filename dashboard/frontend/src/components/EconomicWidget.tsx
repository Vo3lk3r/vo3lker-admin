import React from 'react';
import { Box, Typography, LinearProgress } from '@mui/material';
import { SF_COLORS } from './SciFiComponents';

interface EconomicWidgetProps {
    data: {
        repo_name: string;
        global_cap: number;
        total_ecosystem_spent: number;
        local_budgets: Array<{
            swarm_id: string;
            total_budget: number;
            spent: number;
            usage_pct: number;
            last_transaction: string;
        }>;
    } | null;
}

export const EconomicWidget: React.FC<EconomicWidgetProps> = ({ data }) => {
    if (!data) return null;

    const ecosystem_usage = (data.total_ecosystem_spent / data.global_cap) * 100;
    const eco_color = ecosystem_usage > 90 ? SF_COLORS.error : ecosystem_usage > 70 ? SF_COLORS.warning : SF_COLORS.success;

    return (
        <Box sx={{ p: 2, border: `1px solid ${SF_COLORS.gold}40`, bgcolor: `${SF_COLORS.gold}05` }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1, borderBottom: `1px solid ${SF_COLORS.gold}20` }}>
                <Typography variant="overline" color={SF_COLORS.gold} sx={{ fontFamily: '"Share Tech Mono"', fontWeight: 'bold' }}>
                    ECONOMIC GOVERNANCE
                </Typography>
                <Typography variant="caption" color={SF_COLORS.text} sx={{ fontFamily: '"Share Tech Mono"' }}>
                    REPO: {data.repo_name.toUpperCase()}
                </Typography>
            </Box>

            {/* Global Ecosystem Spend */}
            <Box sx={{ mb: 2 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                    <Typography variant="caption" color={SF_COLORS.text} sx={{ fontFamily: '"Share Tech Mono"' }}>
                        GLOBAL ECOSYSTEM SPEND
                    </Typography>
                    <Typography variant="caption" color={eco_color} sx={{ fontFamily: '"Share Tech Mono"', fontWeight: 'bold' }}>
                        ${data.total_ecosystem_spent.toFixed(4)} / ${data.global_cap.toFixed(0)}
                    </Typography>
                </Box>
                <LinearProgress
                    variant="determinate"
                    value={Math.min(ecosystem_usage, 100)}
                    sx={{
                        height: 6,
                        bgcolor: `${eco_color}20`,
                        '& .MuiLinearProgress-bar': { bgcolor: eco_color }
                    }}
                />
            </Box>

            {/* Local Swarm Budgets */}
            <Typography variant="caption" color={SF_COLORS.gold} sx={{ fontFamily: '"Share Tech Mono"', display: 'block', mb: 1, opacity: 0.8 }}>
                LOCAL SWARM BUDGETS
            </Typography>
            {data.local_budgets.map(budget => {
                const b_color = budget.usage_pct > 90 ? SF_COLORS.error : budget.usage_pct > 70 ? SF_COLORS.warning : SF_COLORS.cyan;
                return (
                    <Box key={budget.swarm_id} sx={{ mb: 1.5, pl: 1, borderLeft: `2px solid ${b_color}40` }}>
                        <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                            <Typography variant="caption" color={SF_COLORS.text} sx={{ fontFamily: '"Share Tech Mono"', fontSize: '0.7rem' }}>
                                {budget.swarm_id.toUpperCase()}
                            </Typography>
                            <Typography variant="caption" color={b_color} sx={{ fontFamily: '"Share Tech Mono"', fontSize: '0.7rem' }}>
                                ${budget.spent.toFixed(4)} ({budget.usage_pct.toFixed(1)}%)
                            </Typography>
                        </Box>
                        <LinearProgress
                            variant="determinate"
                            value={Math.min(budget.usage_pct, 100)}
                            sx={{
                                height: 3,
                                bgcolor: `${b_color}10`,
                                '& .MuiLinearProgress-bar': { bgcolor: b_color }
                            }}
                        />
                    </Box>
                );
            })}
        </Box>
    );
};
